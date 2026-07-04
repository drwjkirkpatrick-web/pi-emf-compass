# Plan: pi-emf-compass

**Goal:** Build an open, battery-friendly EMF awareness companion on Raspberry Pi Zero that uses lightweight sensors to map nearby EMF sources and a prompt-driven interface to help sensitive users navigate toward lower exposure.

**Scope:** Research-backed sensor guide + testable prompt suite + mock-safe Python scaffold + README. No health claims.

---

## Step-by-Step Plan

### Step 1: Sensor research and guide
- Summarize frequency ranges the Pi Zero can realistically monitor with low-power sensors.
- Document three sensor tiers (ELF magnetic, RF narrowband, RF wideband).
- Note coverage gaps and upgrade paths.

### Step 2: Testable prompt suite
- Draft 12–20 human-friendly prompts that an agent could answer using live sensor data.
- Turn each prompt into a testable behavior: expected input, expected output shape, and a mock data fixture.

### Step 3: Python scaffold
- Create `emf_compass/` package.
- Add `sensors/` with abstract base and mock drivers for each tier.
- Add `engine.py` for background-subtracted baselines and trend detection.
- Add `cli.py` for a simple terminal output mode.
- Add `config.py` for hardware profiles.

### Step 4: Tests and verification
- Write pytest tests for sensor base, mock drivers, engine behavior, and prompt fixture generation.
- Run `python -m py_compile` on all modules.
- Run pytest and fix failures.

### Step 5: Documentation
- Write `README.md` with repo purpose, sensor table, wiring hints, and how to run.
- Write `LICENSE` (MIT).
- Keep tone neutral, non-alarmist, and educational.

### Step 6: Commit and push
- Review `git status`.
- Commit with clear messages per logical step.
- Push to GitHub remote `drwjkirkpatrick-web/pi-emf-compass`.

---

## Risks, Tradeoffs, and Open Questions

| Risk / Question | Mitigation |
|---|---|
| Sensor accuracy | Document as "relative indicator," not calibrated meter. Suggest professional meters for compliance. |
| Pi Zero CPU limits | Run at low polling rates; use simple threshold logic instead of ML. |
| Health framing | Avoid causal claims. Focus on "awareness" and "minimize exposure." |
| Frequency gaps | Be explicit about what each sensor cannot see. |

## Files Likely to Change

- `README.md`
- `LICENSE`
- `docs/guide.md`
- `docs/prompts.md`
- `emf_compass/__init__.py`
- `emf_compass/config.py`
- `emf_compass/sensors/base.py`
- `emf_compass/sensors/magnetometer.py`
- `emf_compass/sensors/rf_narrowband.py`
- `emf_compass/sensors/rf_wideband.py`
- `emf_compass/engine.py`
- `emf_compass/cli.py`
- `tests/test_sensors.py`
- `tests/test_engine.py`
- `tests/test_prompts.py`
- `Project_state.md`

## Tests / Validation

- `python -m py_compile emf_compass/**/*.py tests/**/*.py`
- `pytest -v`
- Manual CLI smoke test in mock mode.
