"""
Dashboard server for pi-emf-compass.

WHY this file exists:
The Pi Zero may not have a screen, or it may have a very small screen or an
eInk display. This module serves a lightweight web dashboard that works on a
phone, tablet, or small eInk screen, plus endpoints that render the same
dashboard as a 1-bit PNG for eInk panels.

Design choices:
- FastAPI + stdlib threading (no async complexity on Pi Zero).
- Single background reader thread pushes sensor data into a thread-safe state.
- HTML dashboard is a single, self-contained response with no external CSS/JS.
- eInk endpoint renders a 400x300 1-bit PNG; most Pi eInk HATs are around that size.
- All prompts from docs/prompts.md are exposed as API endpoints.
"""

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional
import io
import threading
import time

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from jinja2 import Template
from PIL import Image, ImageDraw, ImageFont

from emf_compass.cli import build_sensors
from emf_compass.config import SensorProfile, get_profile
from emf_compass.engine import DirectionScanner, Engine
from emf_compass.prompts import (
    check_thresholds,
    describe_current,
    good_place_to_sleep,
    highest_layer,
    hours_remaining,
    offline_sensors,
    one_sentence,
    phone_affecting,
    quiet_or_noisy,
    quietest_direction,
    should_move,
    wifi_nearby,
)
from emf_compass.sensors import BaseSensor


@dataclass
class DashboardState:
    """Thread-safe container for the latest sensor data and derived answers."""

    summary: Dict[str, Any]
    answers: Dict[str, Any]
    history: List[Dict[str, Any]]
    sensor_health: List[Dict[str, Any]]
    battery: Optional[Dict[str, Any]]
    timestamp: float


class DashboardService:
    """Runs the sensor reader loop and keeps a live DashboardState."""

    def __init__(self, profile: Optional[SensorProfile] = None, interval: float = 1.0) -> None:
        self.profile = profile or get_profile()
        self.interval = interval
        self.sensors: List[BaseSensor] = build_sensors(self.profile)
        self.engine = Engine(
            baseline_window=int(self.profile.baseline_seconds),
            quiet_dbm=self.profile.quiet_dbm,
            noisy_dbm=self.profile.noisy_dbm,
            elf_quiet_uT=self.profile.elf_quiet_uT,
            elf_noisy_uT=self.profile.elf_noisy_uT,
        )
        self._state_lock = threading.Lock()
        self._state = DashboardState(
            summary={"status": "starting", "layers": {}},
            answers={},
            history=[],
            sensor_health=[],
            battery=None,
            timestamp=time.time(),
        )
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._battery_capacity_mAh = 5000.0

    def start(self) -> None:
        """Start the background reader thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the background reader thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while self._running:
            readings: Dict[str, Any] = {}
            battery: Optional[Dict[str, Any]] = None
            for sensor in self.sensors:
                try:
                    reading = sensor.read()
                    if reading.available:
                        self.engine.feed(reading)
                        readings[sensor.sensor_id] = reading.fields
                    if sensor.sensor_id == "battery" and reading.available:
                        battery = reading.fields
                except Exception:
                    # Swallow individual sensor failures; health endpoint reports them.
                    pass

            summary = self.engine.summary()
            health = [sensor.health() for sensor in self.sensors]
            hours = None
            if battery:
                hours = self.engine.hours_remaining(
                    battery.get("voltage", 0.0),
                    battery.get("current_mA", 0.0),
                    self._battery_capacity_mAh,
                )

            answers = {
                "describe": describe_current(summary),
                "quiet_or_noisy": quiet_or_noisy(summary),
                "highest": highest_layer(summary),
                "move": should_move(summary),
                "wifi": wifi_nearby(summary),
                "sleep": good_place_to_sleep(summary),
                "one_sentence": one_sentence(summary),
                "phone": phone_affecting(summary),
                "battery": hours_remaining(hours),
                "offline": offline_sensors(health),
            }

            with self._state_lock:
                history_entry = {
                    "timestamp": time.time(),
                    "values": {
                        layer: data["current"]
                        for layer, data in summary.get("layers", {}).items()
                    },
                    "status": summary.get("status"),
                }
                self._state.history.append(history_entry)
                # Keep last 120 entries (~2 minutes at 1 Hz).
                if len(self._state.history) > 120:
                    self._state.history = self._state.history[-120:]
                self._state.summary = summary
                self._state.answers = answers
                self._state.sensor_health = health
                self._state.battery = battery
                self._state.timestamp = time.time()

            time.sleep(self.interval)

    def state(self) -> DashboardState:
        with self._state_lock:
            return DashboardState(
                summary=self._state.summary.copy(),
                answers=self._state.answers.copy(),
                history=list(self._state.history),
                sensor_health=list(self._state.sensor_health),
                battery=self._state.battery.copy() if self._state.battery else None,
                timestamp=self._state.timestamp,
            )


# Jinja2 template for the small-screen HTML dashboard.
# It is intentionally plain, high-contrast, and works without external assets.
DASHBOARD_HTML = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>pi-emf-compass</title>
<style>
  :root { color-scheme: light dark; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 0; padding: 0.5rem; background: #fff; color: #000; }
  h1 { font-size: 1.1rem; margin: 0 0 0.4rem; }
  .status { font-size: 0.95rem; padding: 0.4rem; border-radius: 0.3rem; margin-bottom: 0.5rem; }
  .quiet { background: #d4edda; }
  .moderate { background: #fff3cd; }
  .noisy { background: #f8d7da; }
  .unknown { background: #e2e3e5; }
  table { width: 100%; border-collapse: collapse; font-size: 0.9rem; margin-bottom: 0.6rem; }
  th, td { text-align: left; padding: 0.3rem; border-bottom: 1px solid #ddd; }
  .bar { height: 0.6rem; background: #28a745; border-radius: 0.15rem; }
  .answers { font-size: 0.9rem; line-height: 1.4; }
  .answers p { margin: 0.2rem 0; }
  footer { font-size: 0.75rem; color: #666; margin-top: 0.5rem; }
  @media (prefers-color-scheme: dark) {
    body { background: #111; color: #eee; }
    th, td { border-bottom-color: #444; }
  }
</style>
</head>
<body>
  <h1>EMF Compass</h1>
  <div class="status {{ status_class }}">
    Status: {{ status }} | Highest: {{ highest_layer }}
  </div>

  <table>
    <tr><th>Layer</th><th>Current</th><th>Delta</th><th>Level</th></tr>
    {% for name, layer in layers.items() %}
    <tr>
      <td>{{ names.get(name, name) }}</td>
      <td>{{ "%.2f"|format(layer.current) }}</td>
      <td>{{ "%.2f"|format(layer.delta) }}</td>
      <td><div class="bar" style="width: {{ (layer.intensity * 100)|int }}%; background: {{ bar_color(layer.intensity) }}"></div></td>
    </tr>
    {% endfor %}
  </table>

  <div class="answers">
    <p><strong>Now:</strong> {{ answers.describe }}</p>
    <p><strong>Sleep:</strong> {{ answers.sleep }}</p>
    <p><strong>Move:</strong> {{ "Yes" if answers["move"].should_move else "No" }} — {{ answers["move"].reason }}</p>
    <p><strong>Wi-Fi nearby:</strong> {{ answers.wifi }}</p>
    <p><strong>Phone effect:</strong> {{ answers.phone }}</p>
    <p><strong>Battery:</strong> {{ answers.battery }}</p>
    <p><strong>Sensors:</strong> {{ answers.offline }}</p>
  </div>

  <footer>Updated {{ timestamp }} | Refresh every {{ interval }}s</footer>
  <script>
    setTimeout(function(){ location.reload(); }, {{ interval_ms }});
  </script>
</body>
</html>
"""


def _layer_display_name(sensor_id: str) -> str:
    return {
        "magnetometer": "ELF magnetic",
        "rf_narrowband": "Sub-1 GHz",
        "rf_2_4ghz": "2.4 GHz",
        "rf_wideband": "Broadband RF",
    }.get(sensor_id, sensor_id)


def _bar_color(intensity: float) -> str:
    if intensity < 0.33:
        return "#28a745"
    if intensity < 0.66:
        return "#ffc107"
    return "#dc3545"


def create_app(service: DashboardService) -> FastAPI:
    """Build a FastAPI app wired to a running DashboardService."""
    app = FastAPI(title="pi-emf-compass dashboard", version="0.2.0")
    template = Template(DASHBOARD_HTML)

    @app.on_event("startup")
    def _startup() -> None:
        service.start()

    @app.on_event("shutdown")
    def _shutdown() -> None:
        service.stop()

    @app.get("/health")
    def health() -> Dict[str, Any]:
        state = service.state()
        return {
            "status": "ok",
            "profile": service.profile.name,
            "sensor_count": len(service.sensors),
            "timestamp": state.timestamp,
        }

    @app.get("/api/state")
    def api_state() -> Dict[str, Any]:
        state = service.state()
        return {
            "summary": state.summary,
            "answers": state.answers,
            "sensor_health": state.sensor_health,
            "battery": state.battery,
            "timestamp": state.timestamp,
        }

    @app.get("/api/history")
    def api_history(limit: int = Query(60, ge=1, le=120)) -> List[Dict[str, Any]]:
        return service.state().history[-limit:]

    @app.get("/api/direction")
    def api_direction() -> Dict[str, Any]:
        # In a real build, this would run a 360-degree scan. Here we synthesize a few points.
        scanner = DirectionScanner()
        layers = service.state().summary.get("layers", {})
        intensity = layers.get("magnetometer", {}).get("intensity", 0.0)
        for deg in (0, 90, 180, 270):
            # Deterministic pseudo-intensity so the dashboard is stable in mock mode.
            scanner.add(float(deg), intensity + 0.1 * ((deg % 180) / 180.0))
        result = scanner.quietest_direction()
        return {"quietest": quietest_direction(result) if result else None}

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        state = service.state()
        summary = state.summary
        layers = summary.get("layers", {})
        status = summary.get("status", "unknown")
        highest = summary.get("highest_layer", "—")
        return template.render(
            status=status,
            status_class=status,
            highest_layer=_layer_display_name(highest) if highest else "—",
            layers=layers,
            names={k: _layer_display_name(k) for k in layers},
            answers=state.answers,
            timestamp=time.strftime("%H:%M:%S", time.localtime(state.timestamp)),
            interval=service.interval,
            interval_ms=int(service.interval * 1000),
            bar_color=_bar_color,
        )

    @app.get("/eink.png")
    def eink_png(width: int = Query(400, ge=100, le=800), height: int = Query(300, ge=100, le=600)) -> Response:
        """Render a 1-bit PNG for eInk displays."""
        state = service.state()
        summary = state.summary
        img = Image.new("1", (width, height), 1)  # 1 = white
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
            small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
        except Exception:
            font = small = ImageFont.load_default()

        # Header
        draw.text((8, 8), f"EMF Compass - {summary.get('status', 'unknown').upper()}", fill=0, font=font)
        draw.line((0, 32, width, 32), fill=0)

        # Layers
        y = 42
        names = {k: _layer_display_name(k) for k in summary.get("layers", {})}
        for sensor_id, layer in summary.get("layers", {}).items():
            name = names.get(sensor_id, sensor_id)
            bar_w = int((width - 16) * layer["intensity"])
            draw.text((8, y), name, fill=0, font=small)
            draw.rectangle([8, y + 14, width - 8, y + 22], outline=0)
            draw.rectangle([8, y + 14, 8 + bar_w, y + 22], fill=0)
            y += 34

        # Footer answers
        draw.line((0, height - 42, width, height - 42), fill=0)
        draw.text((8, height - 36), state.answers.get("one_sentence", "") or "", fill=0, font=small)
        draw.text((8, height - 20), state.answers.get("offline", "") or "", fill=0, font=small)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return Response(content=buf.getvalue(), media_type="image/png")

    @app.get("/api/thresholds")
    def api_thresholds(threshold: float = Query(0.75, ge=0.0, le=1.0)) -> Dict[str, Any]:
        return check_thresholds(service.state().summary, {"default": threshold})

    return app


def build_app(profile: Optional[str] = None, interval: float = 1.0) -> FastAPI:
    """Convenience factory for uvicorn."""
    service = DashboardService(profile=get_profile(profile), interval=interval)
    return create_app(service)
