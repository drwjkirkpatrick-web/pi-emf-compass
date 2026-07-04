"""
Prompt handlers for plain-English EMF questions.

WHY this file exists:
Users should be able to ask questions like "Is this spot quiet?" and get a
short, non-alarmist answer. Each function below implements one prompt from
docs/prompts.md. Inputs are the Engine summary and raw readings; outputs are
dicts with a consistent shape for UI rendering and testing.

Design choices:
- No LLM is required. Every handler is deterministic so it can be unit tested.
- Responses are short and actionable.
- Health claims are avoided entirely.
"""

from typing import Any, Dict, List, Optional, Tuple


LAYER_NAMES = {
    "magnetometer": "ELF magnetic field",
    "rf_narrowband": "Sub-1 GHz radio",
    "rf_2_4ghz": "2.4 GHz Wi-Fi / Bluetooth",
    "rf_wideband": "Broadband RF power",
}


def describe_current(summary: Dict[str, Any]) -> str:
    """Prompt 1: 'What am I looking at right now?'"""
    layers = summary.get("layers", {})
    if not layers:
        return "No sensor data yet. Let me collect a baseline first."
    parts = []
    for sensor_id, layer in layers.items():
        name = LAYER_NAMES.get(sensor_id, sensor_id)
        level = _level_word(layer["intensity"])
        parts.append(f"{name} is {level} ({layer['current']:.2f})")
    return "Current EMF layers: " + "; ".join(parts) + "."


def quiet_or_noisy(summary: Dict[str, Any]) -> str:
    """Prompt 2: 'Is this spot quiet or noisy?'"""
    status = summary.get("status", "unknown")
    highest = summary.get("highest_layer")
    if highest and highest in LAYER_NAMES:
        return f"This spot is {status}; the strongest layer is {LAYER_NAMES[highest]}."
    return f"This spot is {status}."


def highest_layer(summary: Dict[str, Any]) -> Dict[str, Any]:
    """Prompt 3: 'Which layer is highest?'"""
    highest = summary.get("highest_layer")
    layers = summary.get("layers", {})
    if highest is None or highest not in layers:
        return {"layer": None, "value": None, "likely_source": "unknown"}
    layer = layers[highest]
    return {
        "layer": LAYER_NAMES.get(highest, highest),
        "value": layer["current"],
        "intensity": layer["intensity"],
        "likely_source": _likely_source(highest),
    }


def should_move(summary: Dict[str, Any], threshold: float = 0.75) -> Dict[str, Any]:
    """Prompt 4: 'Should I move?'"""
    total = summary.get("total_intensity", 0.0)
    if total >= threshold:
        return {"should_move": True, "reason": "Overall intensity is above your move threshold."}
    return {"should_move": False, "reason": "Intensity is within your comfortable range."}


def quietest_direction(direction_result: Optional[Tuple[str, float]]) -> str:
    """Prompt 5: 'What direction has the lowest EMF?'"""
    if direction_result is None:
        return "I need a directional scan first. Slowly rotate the unit."
    cardinal, heading = direction_result
    return f"The lowest reading is toward {cardinal} ({heading:.0f} degrees)."


def wifi_nearby(summary: Dict[str, Any]) -> str:
    """Prompt 6: 'Is there a Wi-Fi router near me?'"""
    layers = summary.get("layers", {})
    wifi = layers.get("rf_2_4ghz", {}).get("intensity", 0.0)
    broadband = layers.get("rf_wideband", {}).get("intensity", 0.0)
    if wifi > 0.5 or broadband > 0.6:
        return "Likely. I see elevated 2.4 GHz or broadband RF activity."
    if wifi > 0.2:
        return "Possible but not strong."
    return "Unlikely based on current 2.4 GHz levels."


def good_place_to_sleep(summary: Dict[str, Any]) -> str:
    """Prompt 7: 'Is this a good place to sleep?'"""
    status = summary.get("status", "unknown")
    layers = summary.get("layers", {})
    concerns = [
        LAYER_NAMES.get(name, name)
        for name, layer in layers.items()
        if layer["intensity"] > 0.5
    ]
    if status == "quiet":
        return "This looks like a quiet spot for sleep."
    if concerns:
        return f"It is {status}. Watch these layers: " + " and ".join(concerns) + "."
    return f"It is {status}; nothing stands out strongly."


def compare_to_baseline(summary: Dict[str, Any]) -> str:
    """Prompt 8: 'Compare this spot to my baseline.'"""
    layers = summary.get("layers", {})
    if not layers:
        return "No data to compare."
    parts = []
    for sensor_id, layer in layers.items():
        name = LAYER_NAMES.get(sensor_id, sensor_id)
        delta = layer["delta"]
        direction = "up" if delta > 0 else "down"
        parts.append(f"{name} is {abs(delta):.2f} {direction}")
    return "Compared to baseline: " + "; ".join(parts) + "."


def what_changed(layers: Dict[str, Any]) -> str:
    """Prompt 9: 'What changed in the last minute?'"""
    if not layers:
        return "No recent data."
    trends: Dict[str, str] = {name: layer["trend"] for name, layer in layers.items()}
    biggest_name: Optional[str] = None
    biggest_delta = 0.0
    for name, layer in layers.items():
        d = abs(layer["delta"])
        if d > biggest_delta:
            biggest_delta = d
            biggest_name = name
    if biggest_name is None:
        return "Readings are stable."
    return (
        f"Trends: {', '.join(f'{LAYER_NAMES.get(k, k)} {v}' for k, v in trends.items())}. "
        f"Biggest change: {LAYER_NAMES.get(biggest_name, biggest_name)} "
        f"(delta {layers[biggest_name]['delta']:.2f})."
    )


def phone_affecting(summary: Dict[str, Any]) -> str:
    """Prompt 10: 'Is my phone affecting the reading?'"""
    layers = summary.get("layers", {})
    wifi = layers.get("rf_2_4ghz", {}).get("intensity", 0.0)
    sub = layers.get("rf_narrowband", {}).get("intensity", 0.0)
    if wifi > 0.6 or sub > 0.5:
        return "Possible. Move your phone a few feet away and re-baseline to check."
    return "Probably not; RF levels are low."


def hours_remaining(hours: Optional[float]) -> str:
    """Prompt 11: 'How long will my battery last?'"""
    if hours is None:
        return "I don't have battery data. Add an INA219 or set a manual capacity."
    if hours < 1:
        return f"Less than an hour remaining ({hours:.2f} h)."
    return f"Roughly {hours:.1f} hours remaining."


def last_readings_table(history: List[Dict[str, Any]]) -> str:
    """Prompt 12: 'Show me the last 10 readings.'"""
    if not history:
        return "No readings yet."
    lines = []
    for i, row in enumerate(history[-10:]):
        t = row.get("timestamp", "?")
        vals = ", ".join(f"{k}={v:.2f}" for k, v in row.get("values", {}).items())
        lines.append(f"{i+1}. {t}: {vals}")
    return "\n".join(lines)


def check_thresholds(summary: Dict[str, Any], thresholds: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """Prompt 13: 'Alert me if any layer goes above my threshold.'"""
    thresholds = thresholds or {}
    triggered = []
    for sensor_id, layer in summary.get("layers", {}).items():
        threshold = thresholds.get(sensor_id, 0.75)
        if layer["intensity"] >= threshold:
            triggered.append(LAYER_NAMES.get(sensor_id, sensor_id))
    return {
        "alert": len(triggered) > 0,
        "reason": ", ".join(triggered) + " above threshold" if triggered else "all layers below threshold",
    }


def one_sentence(summary: Dict[str, Any]) -> str:
    """Prompt 14: 'Tell me in one sentence if I should worry.'"""
    status = summary.get("status", "unknown")
    if status == "noisy":
        return "This spot is noisier than baseline, so you may want to move if you are sensitive."
    if status == "moderate":
        return "This spot is moderately active; it is fine for most people but worth noting if you are sensitive."
    return "This spot is quiet and below the usual thresholds."


def offline_sensors(sensors: List[Dict[str, Any]]) -> str:
    """Prompt 15: 'Which sensor is offline?'"""
    offline = [s["sensor_id"] for s in sensors if not s.get("available", False)]
    mock_count = sum(1 for s in sensors if s.get("mock", False))
    if not offline:
        if mock_count:
            return f"All sensors are responding, but {mock_count} are in mock/demo mode."
        return "All sensors are online."
    return "Offline: " + ", ".join(offline) + "."


def export_session(history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Prompt 16: 'Export my session data.'"""
    return {
        "version": "0.1.0",
        "count": len(history),
        "readings": history,
    }


# ---- helpers ----


def _level_word(intensity: float) -> str:
    if intensity < 0.33:
        return "low"
    if intensity < 0.66:
        return "moderate"
    return "high"


def _likely_source(sensor_id: str) -> str:
    return {
        "magnetometer": "nearby wiring or appliances",
        "rf_narrowband": "433/868/915 MHz devices or cellular leakage",
        "rf_2_4ghz": "Wi-Fi, Bluetooth, or microwave oven leakage",
        "rf_wideband": "combined RF sources including routers and phones",
    }.get(sensor_id, "unknown source")
