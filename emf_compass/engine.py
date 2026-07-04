"""
EMF processing engine.

WHY this file exists:
Raw sensor readings are only useful after baseline subtraction and trend tracking.
This module turns per-sensor values into a single, comparable "relative intensity"
map that the prompt handler can reason about in plain English.

Design choices:
- Rolling baseline: median over the last N seconds. Robust to outliers.
- Layer normalization: each sensor type maps to a 0-1 intensity scale so you can
  compare "how elevated" each layer is, even though units differ.
- Trend: short EMA vs. longer EMA to detect rising/falling/steady.
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional, Tuple
import math
import statistics
import time


@dataclass
class LayerState:
    """Processed state for one EMF layer."""

    name: str
    current: float
    baseline: Optional[float]
    delta: float
    intensity: float  # 0.0 = at/under baseline, 1.0 = at or over noisy threshold
    trend: str  # 'rising' | 'falling' | 'stable'


class Engine:
    """Compute baselines, deltas, intensities, and trends from sensor readings."""

    def __init__(
        self,
        baseline_window: int = 60,
        quiet_dbm: float = -80.0,
        noisy_dbm: float = -55.0,
        elf_quiet_uT: float = 0.5,
        elf_noisy_uT: float = 2.0,
    ) -> None:
        # baseline_window is a count of samples; assume ~1 sample/sec in normal use.
        self.baseline_window = baseline_window
        self.quiet_dbm = quiet_dbm
        self.noisy_dbm = noisy_dbm
        self.elf_quiet_uT = elf_quiet_uT
        self.elf_noisy_uT = elf_noisy_uT
        self._buffers: Dict[str, Deque[float]] = {}
        self._baselines: Dict[str, Optional[float]] = {}
        self._last_values: Dict[str, float] = {}

    def feed(self, reading: Any) -> None:
        """Accept a sensor reading and update internal state."""
        sensor_id = reading.sensor_id
        fields = reading.fields

        if not fields:
            return

        # Extract the single scalar we care about per sensor type.
        if "total_uT" in fields:
            value = float(fields["total_uT"])
        elif "rssi_dbm" in fields:
            value = float(fields["rssi_dbm"])
        elif "power_dbm" in fields:
            value = float(fields["power_dbm"])
        else:
            return

        buffer = self._buffers.setdefault(sensor_id, deque(maxlen=self.baseline_window))
        buffer.append(value)
        self._last_values[sensor_id] = value

        if len(buffer) >= 3:
            self._baselines[sensor_id] = statistics.median(buffer)

    def layer_state(self, sensor_id: str) -> Optional[LayerState]:
        """Return processed state for a sensor."""
        current = self._last_values.get(sensor_id)
        if current is None:
            return None
        baseline = self._baselines.get(sensor_id, None)
        delta = current - baseline if baseline is not None else 0.0

        if sensor_id == "magnetometer":
            intensity = self._normalize_linear(current, self.elf_quiet_uT, self.elf_noisy_uT)
        else:
            intensity = self._normalize_dbm(current, self.quiet_dbm, self.noisy_dbm)

        trend = self._trend(sensor_id)
        return LayerState(
            name=sensor_id,
            current=current,
            baseline=baseline,
            delta=delta,
            intensity=round(max(0.0, min(1.0, intensity)), 3),
            trend=trend,
        )

    def all_layers(self) -> Dict[str, LayerState]:
        """Return processed state for every sensor seen so far."""
        return {
            sensor_id: state
            for sensor_id in self._last_values
            if (state := self.layer_state(sensor_id)) is not None
        }

    def summary(self) -> Dict[str, Any]:
        """High-level summary suitable for prompt handlers."""
        layers = self.all_layers()
        if not layers:
            return {"status": "no_data", "layers": {}}

        highest = max(layers.values(), key=lambda s: s.intensity)
        total_intensity = sum(s.intensity for s in layers.values()) / len(layers)
        status = "quiet"
        if total_intensity > 0.66:
            status = "noisy"
        elif total_intensity > 0.33:
            status = "moderate"

        return {
            "status": status,
            "total_intensity": round(total_intensity, 3),
            "highest_layer": highest.name,
            "highest_intensity": highest.intensity,
            "layers": {name: self._layer_dict(state) for name, state in layers.items()},
        }

    def _layer_dict(self, state: LayerState) -> Dict[str, Any]:
        return {
            "current": state.current,
            "baseline": state.baseline,
            "delta": round(state.delta, 3),
            "intensity": state.intensity,
            "trend": state.trend,
        }

    @staticmethod
    def _normalize_linear(value: float, quiet: float, noisy: float) -> float:
        """Map a linear sensor to 0-1 intensity."""
        if noisy <= quiet:
            return 0.0
        return (value - quiet) / (noisy - quiet)

    @staticmethod
    def _normalize_dbm(value: float, quiet: float, noisy: float) -> float:
        """Map a dBm-like sensor (louder = higher number) to 0-1 intensity."""
        # For dBm, value is negative. quiet=-80, noisy=-55 means -80 is quiet, -55 is noisy.
        if noisy <= quiet:
            return 0.0
        return (value - quiet) / (noisy - quiet)

    def _trend(self, sensor_id: str) -> str:
        buffer = self._buffers.get(sensor_id, deque())
        if len(buffer) < 4:
            return "stable"
        recent = list(buffer)[-4:]
        first_half = statistics.mean(recent[:2])
        second_half = statistics.mean(recent[2:])
        diff = second_half - first_half
        if abs(diff) < 0.05 * abs(first_half) if first_half else 0.05:
            return "stable"
        return "rising" if diff > 0 else "falling"

    def hours_remaining(self, voltage: float, current_mA: float, capacity_mAh: float) -> Optional[float]:
        """Rough battery runtime estimate."""
        if current_mA <= 0 or capacity_mAh <= 0:
            return None
        return round(capacity_mAh / current_mA, 2)


class DirectionScanner:
    """Very simple directional scan using magnetometer or rotating antenna."""

    def __init__(self) -> None:
        self.samples: List[Tuple[float, float]] = []  # (heading_degrees, intensity)

    def add(self, heading: float, intensity: float) -> None:
        self.samples.append((heading % 360.0, intensity))

    def quietest_direction(self) -> Optional[Tuple[str, float]]:
        """Return compass direction and heading for the lowest intensity sample."""
        if not self.samples:
            return None
        heading, intensity = min(self.samples, key=lambda s: s[1])
        return (self._heading_to_cardinal(heading), heading)

    @staticmethod
    def _heading_to_cardinal(heading: float) -> str:
        """Map a 0-360 degree heading to 8 compass points."""
        cardinals = ["N", "NE", "E", "SE", "S", "SW", "W", "NW", "N"]
        index = int((heading + 22.5) / 45.0)
        return cardinals[min(index, 8)]
