# Testable Prompts for EMF Navigation

This document defines a set of **human-friendly prompts** the `pi-emf-compass` agent should be able to answer using live or mock sensor data.

Each prompt is written so that it can become a unit test: a mock sensor snapshot goes in, and a specific answer shape comes out. This lets us verify the agent logic without requiring actual hardware.

---

## Prompt format

Every prompt has:

- **User text:** what the person asks.
- **Required sensor data:** the fields the engine must supply.
- **Expected answer shape:** what the response must contain.
- **Test fixture:** a JSON-like snapshot used in `tests/test_prompts.py`.

---

## Prompts

### 1. "What am I looking at right now?"

- **Required data:** all four layer readings (ELF magnetic, sub-1 GHz, 2.4 GHz, broadband RF).
- **Expected answer:** A plain-English summary of which layers are elevated and by roughly how much above baseline.
- **Fixture:** `fixtures/current_snapshot.json`

### 2. "Is this spot quiet or noisy?"

- **Required data:** baseline-subtracted intensity for each layer.
- **Expected answer:** One of `quiet / moderate / noisy` plus the dominant layer.
- **Fixture:** `fixtures/quiet_spot.json`, `fixtures/noisy_spot.json`

### 3. "Which layer is highest?"

- **Required data:** per-layer intensity.
- **Expected answer:** layer name, value, and one likely source from the guide.

### 4. "Should I move?"

- **Required data:** current intensity vs. a "move threshold" configured by the user.
- **Expected answer:** yes/no + suggested direction if yes, based on prior scan history or gradient.

### 5. "What direction has the lowest EMF?"

- **Required data:** at least three directional samples from a rotating magnetometer or directional antenna.
- **Expected answer:** compass direction (N/E/S/W) or angle + confidence.
- **Fixture:** `fixtures/direction_scan.json`

### 6. "Is there a Wi-Fi router near me?"

- **Required data:** nRF24L01+ 2.4 GHz activity level and AD8317 broadband level.
- **Expected answer:** likely / unlikely / unknown, with a brief reason.

### 7. "Is this a good place to sleep?"

- **Required data:** ELF magnetic level near bed, 2.4 GHz level, broadband RF, time-of-day.
- **Expected answer:** a gentle recommendation plus the top two layers to watch.

### 8. "Compare this spot to my baseline."

- **Required data:** current readings and saved baseline.
- **Expected answer:** per-layer delta and an overall percentage change.

### 9. "What changed in the last minute?"

- **Required data:** time-series of readings.
- **Expected answer:** rising / falling / stable per layer, with the biggest change.

### 10. "Is my phone affecting the reading?"

- **Required data:** 2.4 GHz and sub-1 GHz spikes; optional accelerometer for movement.
- **Expected answer:** possible / unlikely + suggestion to move the phone away and re-baseline.

### 11. "How long will my battery last?"

- **Required data:** INA219 current + voltage, battery capacity, average draw.
- **Expected answer:** hours remaining, rough range.
- **Fixture:** `fixtures/battery_state.json`

### 12. "Show me the last 10 readings."

- **Required data:** recent history buffer.
- **Expected answer:** a compact table or list.

### 13. "Alert me if any layer goes above my threshold."

- **Required data:** current readings, thresholds.
- **Expected answer:** a signal that can trigger an alert; output must be a boolean + reason string.

### 14. "Tell me in one sentence if I should worry."

- **Required data:** current intensity and thresholds.
- **Expected answer:** exactly one sentence, non-alarmist.

### 15. "Which sensor is offline?"

- **Required data:** health status for each sensor.
- **Expected answer:** list of offline sensors and whether mock mode is active.

### 16. "Export my session data."

- **Required data:** full history + metadata.
- **Expected answer:** a JSON or CSV string with consistent keys.

---

## Test fixture schema

Each fixture is a JSON object with these keys:

```json
{
  "description": "quiet bedroom at night",
  "readings": {
    "elf_magnetic_uT": {"x": 0.1, "y": 0.1, "z": 0.2, "total": 0.24},
    "sub_ghz_rssi_dbm": -85,
    "wifi_band_rssi_dbm": -82,
    "broadband_rf_dbm": -55
  },
  "baselines": {
    "elf_magnetic_uT": {"x": 0.1, "y": 0.1, "z": 0.2, "total": 0.24},
    "sub_ghz_rssi_dbm": -90,
    "wifi_band_rssi_dbm": -88,
    "broadband_rf_dbm": -60
  },
  "thresholds": {
    "elf_magnetic_uT_total": 1.0,
    "sub_ghz_rssi_dbm": -70,
    "wifi_band_rssi_dbm": -70,
    "broadband_rf_dbm": -45
  },
  "battery": {"voltage": 5.05, "current_mA": 180, "capacity_mAh": 5000},
  "expected": {
    "quiet_or_noisy": "quiet",
    "highest_layer": "broadband_rf",
    "should_move": false,
    "one_sentence": "This spot is quiet and below your thresholds."
  }
}
```

The test suite will feed each fixture into the `prompt_engine` and assert that `expected` fields match.

---

## Adding new prompts

1. Write the user text.
2. Decide the minimum sensor data needed.
3. Add a fixture with `expected` outputs.
4. Implement a handler in `emf_compass/prompts.py`.
5. Add a pytest case in `tests/test_prompts.py`.
