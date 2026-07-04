# pi-emf-compass

A low-cost, battery-powered EMF awareness companion for the Raspberry Pi Zero.

**Goal:** Help people who are sensitive or curious detect common electromagnetic-field sources nearby and navigate toward lower exposure.

**Scope:** Lightweight sensors, a small Python engine, and a testable set of plain-English prompts. Not a certified safety or medical instrument.

> **Important framing:** This project does **not** claim EMF causes health issues. It is an open awareness tool for people who want to see and reduce their exposure to common RF and ELF sources.

---

## What it can detect

| Layer | Sensor | Frequency / field type | Typical sources |
|---|---|---|---|
| ELF magnetic | QMC5883L / HMC5883L | ~0 Hz – 3 kHz | Wiring, appliances, transformers |
| Sub-1 GHz RF | CC1101 / Si4732 | 300–928 MHz | 433/868/915 MHz devices, cellular leakage |
| 2.4 GHz RF | nRF24L01+ | 2.400–2.525 GHz | Wi-Fi, Bluetooth, microwave ovens |
| Broadband RF | AD8317 | 1 MHz – 10 GHz | Combined RF "soup" indicator |
| Battery | INA219 | DC telemetry | USB battery-pack runtime estimate |

See [`docs/guide.md`](docs/guide.md) for the full research-backed sensor guide, frequency map, power budget, and upgrade paths.

---

## Quick start (mock mode, no hardware)

```bash
cd pi-emf-compass
python -m venv .venv
source .venv/bin/activate
pip install pytest
python -m emf_compass.cli --profile mock --duration 10
```

To run tests:

```bash
pytest -v
```

---

## Hardware starter build

- Raspberry Pi Zero / Zero 2 W
- USB battery pack (≈5000 mAh gives ~8–15 hours)
- QMC5883L 3-axis magnetometer (I2C)
- CC1101 sub-1 GHz module (SPI)
- nRF24L01+ 2.4 GHz module (SPI)
- AD8317 logarithmic RF detector + ADS1115/MCP3008 ADC
- INA219 current monitor (optional, for battery telemetry)

Set the active profile:

```bash
export EMF_COMPASS_PROFILE=starter
python -m emf_compass.cli
```

Wiring details will be added in a future spike. For now the code uses mock-safe
drivers: every sensor type can run without the physical module attached.

---

## Human-friendly prompts

The agent can answer prompts like:

- "What am I looking at right now?"
- "Is this spot quiet or noisy?"
- "Which layer is highest?"
- "Should I move?"
- "What direction has the lowest EMF?"
- "Is this a good place to sleep?"
- "How long will my battery last?"

See [`docs/prompts.md`](docs/prompts.md) for the full prompt suite and how to add new ones.

---

## Project structure

```
pi-emf-compass/
├── emf_compass/
│   ├── __init__.py
│   ├── cli.py              # terminal interface
│   ├── config.py           # hardware profiles
│   ├── engine.py           # baselines, intensity, trends
│   ├── prompts.py          # plain-English prompt handlers
│   └── sensors/
│       └── __init__.py     # sensor base + mock-safe drivers
├── tests/
│   ├── fixtures.py         # testable prompt fixtures
│   ├── test_prompts.py     # prompt + engine tests
│   └── test_sensors.py     # sensor factory tests
├── docs/
│   ├── guide.md            # sensor research and frequency map
│   └── prompts.md          # testable prompt definitions
├── Project_state.md        # living project status
└── README.md               # this file
```

---

## Roadmap

- [x] Research-backed sensor and frequency guide
- [x] Testable prompt suite
- [x] Mock-safe Python scaffold
- [ ] Real hardware drivers (I2C/SPI) behind the same interface
- [ ] Wiring diagrams for the starter build
- [ ] SQLite session logging and export
- [ ] Optional web dashboard served from the Pi Zero
- [ ] Remedy-personality voice mode for gentle guidance

---

## License

MIT — see [LICENSE](LICENSE).
