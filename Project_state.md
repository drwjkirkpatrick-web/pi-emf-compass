# Project State: pi-emf-compass

> **Last updated:** 2026-07-04
> **Current phase:** build / dashboard wired
> **Overall health:** green

---

## 1. Goal

A low-cost, battery-powered EMF awareness companion for the Raspberry Pi Zero that helps sensitive people detect nearby electromagnetic-field sources and navigate to reduce exposure. The project is **not** about proving health effects; it is about building an open, testable, privacy-first detector with lightweight sensors and a human-friendly prompt system.

## 2. Current Status

### Done
- [x] Researched lightweight sensors and frequency coverage.
- [x] Chose repo name: `pi-emf-compass`.
- [x] Created repo skeleton and Project_state.md.
- [x] Wrote research-backed sensor + frequency guide (`docs/guide.md`).
- [x] Created testable prompt suite (`docs/prompts.md`).
- [x] Scaffolded Python modules with mock-safe sensor drivers.
- [x] Added FastAPI dashboard with small-screen HTML and eInk PNG endpoints.
- [x] Wired sensors → engine → dashboard together.
- [x] Added dashboard integration tests; all tests pass.
- [x] Saved ten-improvements plan (`docs/ten_improvements.md`).
- [x] Pushed to GitHub.

### In Progress
- [ ] None.

### Not Started
- [ ] Real I2C/SPI sensor drivers behind the mock interface.
- [ ] SQLite session logging and export.
- [ ] Power management / safe shutdown.
- [ ] eInk HAT local display driver.
- [ ] Telegram alert integration.

## 3. Architecture & Key Decisions

| Decision | Rationale | Date |
|---|---|---|
| Pi Zero + battery pack | Cheap, tiny, can run for hours on a small power bank. | 2026-07-04 |
| Three sensor tiers | ELF magnetic (HMC5883L/QMC5883), RF narrowband (nRF24/CC1101/SI4732), RF wideband (AD8317). Covers the realistic low-power map. | 2026-07-04 |
| Mock-safe code | All drivers run in software simulation so contributors can test without hardware. | 2026-07-04 |
| Testable prompt suite | Prompts become unit tests for LLM/UI behavior, not just docs. | 2026-07-04 |
| FastAPI dashboard | Lightweight, phone/eInk friendly, no external assets. | 2026-07-04 |
| Background sensor thread | Keeps state live; endpoints just read locked state. | 2026-07-04 |

## 4. Blockers & Risks

- **Risk:** Some sensors have frequency gaps. Mitigation: document gaps honestly; guide users on upgrade paths.
- **Risk:** Pi Zero is slow. Mitigation: keep polling loops under 10 Hz, use SQLite, no heavy ML.
- **Risk:** Calibration drift. Mitigation: background subtraction, raw-magnetometer calibration step.

## 5. Next Step

> **Next:** Implement real I2C/SPI sensor drivers behind the mock interface (per `docs/ten_improvements.md` #1).

## 6. Environment & Tooling Notes

- Runtime: Python 3.11+
- Target hardware: Raspberry Pi Zero / Zero 2 W with 5 V USB battery pack.
- Bus: I2C for magnetometer and INA219; SPI for RF modules.
- Dashboard: FastAPI on port 8110 by default; HTML and `/eink.png` endpoints.
- Hermes skills used: project-state-management, software-development-workflows, edge-deployment-workflows.

## 7. Recent Session Log

- 2026-07-04: Project kickoff and research; scaffolded repo.
- 2026-07-04: Added FastAPI dashboard, eInk rendering, integration tests; saved ten-improvements plan; pushed to GitHub.

## 8. References

- Plan: `.hermes/plans/2026-07-04_pi-emf-compass_plan.md`
- Guide: `docs/guide.md`
- Prompts: `docs/prompts.md`
- Improvements: `docs/ten_improvements.md`
