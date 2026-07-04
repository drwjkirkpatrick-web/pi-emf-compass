# Ten Improvements Plan for pi-emf-compass

> Generated: 2026-07-04
> Scope: Hardware, software, user experience, and deployment. Ordered by impact and feasibility on a Pi Zero.

---

## 1. Real I2C/SPI sensor drivers behind the mock interface

- Implement `qmc5883l` via `smbus2` for the magnetometer.
- Implement `nrf24l01` via SPI/bit-banging (or a Python wrapper around the C library).
- Implement `cc1101` and `ad8317` drivers with SPI/ADC reads.
- Keep the existing mock-safe base so tests continue to pass without hardware.
- Add a `scan_i2c_bus()` helper to detect attached sensors at startup.

## 2. SQLite session logging and export

- Store every reading and derived answer in a local SQLite database.
- Add rotation when the DB exceeds 50 MB.
- Expose `/api/export` to return JSON/CSV of the current session.
- Add a `SessionLogger` class used by both the dashboard service and CLI.

## 3. Baseline wizard and auto-calibration

- Add a `/wizard/baseline` endpoint that walks the user through a 60-second quiet-spot recording.
- Save baseline to a JSON file and reload on startup.
- Include a "re-baseline" button on the dashboard.
- Add magnetometer soft/hard-iron calibration helper.

## 4. Directional RF scanning with servo or manual rotation

- Replace the synthetic `/api/direction` with real directional samples.
- Support a servo-driven antenna rotator (PWM on Pi GPIO) or manual "point and press" mode.
- Add `DirectionScanner` integration so "Which direction is quietest?" is grounded in data.

## 5. Voice/haptic output for low-vision navigation

- Add a `voice.py` module using offline `pyttsx3` or `espeak` to read the one-sentence summary aloud.
- Add a haptic pattern for a small vibration motor or BLE band when a threshold is crossed.
- Add `/api/speak` endpoint and a dashboard toggle.
- Pair with the Aconitum (urgent) + Phosphorus (warm) remedy-personality guidance.

## 6. eInk display driver for local HATs

- Add support for common Pi eInk HATs (Waveshare 2.13" / 4.2").
- Implement `EinkDisplay` class that fetches `/eink.png` and pushes it to the panel.
- Add a `--display eink` mode to `server.py` so the dashboard also renders locally.
- Optimize PNG refresh to use partial updates when the HAT supports it.

## 7. Power management and safe shutdown

- Read battery voltage/current via INA219 and expose runtime estimates.
- Add a low-battery warning and automatic graceful shutdown below a user-set threshold.
- Add CPU governor toggling (`powersave` when on battery, `ondemand` when plugged).
- Document expected runtime for common power-bank sizes.

## 8. Threshold profiles and user tuning

- Let users choose preset profiles: "sleep", "work", "travel", "child's room".
- Expose per-layer thresholds through the dashboard UI.
- Save user thresholds to `~/.config/pi-emf-compass/thresholds.json`.
- Add a "testing" profile with deliberately sensitive thresholds for mock demos.

## 9. Telegram / remote alert integration

- Add a lightweight alert manager that sends messages when thresholds are crossed.
- Support Telegram Bot API and generic webhooks.
- Include a rich payload: location status, one-sentence summary, top layer, and timestamp.
- Add a `/api/alert/test` endpoint to verify delivery without real triggers.

## 10. Packaging and deployment for Pi Zero

- Add a `pyproject.toml` and a `requirements-pi.txt` with ARM64 wheels.
- Add systemd unit files and an install script.
- Add a Dockerfile optimized for Pi Zero (slim-bookworm base).
- Write `hardware/wiring.md` with GPIO pinout and `config.txt` settings.
- Add a cron-based daily health check script.

---

## Suggested implementation order

1. SQLite session logging (small, unlocks export and history).
2. Real sensor drivers (biggest value; keep mocks).
3. Power management (needed before long battery sessions).
4. Threshold profiles and baseline wizard (improves UX immediately).
5. Directional RF scanning (turns guidance into real navigation).
6. Voice/haptic output (accessibility and remedy-personality integration).
7. eInk HAT driver (completes the local-screen story).
8. Telegram alerts (makes it usable away from the Pi).
9. Hardware wiring docs and systemd packaging (deployment-ready).
10. Docker / ARM64 CI (repeatable builds).
