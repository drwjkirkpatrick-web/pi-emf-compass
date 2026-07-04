# Project State: pi-emf-compass

> **Last updated:** 2026-07-04
> **Current phase:** planning / scaffold
> **Overall health:** green

---

## 1. Goal

A low-cost, battery-powered EMF awareness companion for the Raspberry Pi Zero that helps sensitive people detect nearby electromagnetic-field sources and navigate to reduce exposure. The project is **not** about proving health effects; it is about building an open, testable, privacy-first detector with lightweight sensors and a human-friendly prompt system.

## 2. Current Status

### Done
- [x] Researched lightweight sensors and frequency coverage.
- [x] Chose repo name: `pi-emf-compass`.
- [x] Created repo skeleton and Project_state.md.

### In Progress
- [ ] Write research-backed sensor + frequency guide.
- [ ] Create testable prompt suite for EMF navigation.

### Not Started
- [ ] Scaffold Python modules with mock-safe sensor drivers.
- [ ] Add tests and run syntax / import checks.
- [ ] Push to GitHub.

## 3. Architecture & Key Decisions

| Decision | Rationale | Date |
|---|---|---|
| Pi Zero + battery pack | Cheap, tiny, can run for hours on a small power bank. | 2026-07-04 |
| Three sensor tiers | ELF magnetic (HMC5883L/QMC5883), RF narrowband (nRF24/CC1101/SI4732), RF wideband (AD8317). Covers the realistic low-power map. | 2026-07-04 |
| Mock-safe code | All drivers run in software simulation so contributors can test without hardware. | 2026-07-04 |
| Testable prompt suite | Prompts become unit tests for LLM/UI behavior, not just docs. | 2026-07-04 |

## 4. Blockers & Risks

- **Risk:** Some sensors have frequency gaps. Mitigation: document gaps honestly; guide users on upgrade paths.
- **Risk:** Pi Zero is slow. Mitigation: keep polling loops under 10 Hz, use SQLite, no heavy ML.
- **Risk:** Calibration drift. Mitigation: background subtraction, raw-magnetometer calibration step.

## 5. Next Step

> **Next:** Write `docs/guide.md` summarizing the frequency coverage and sensor choices.

## 6. Environment & Tooling Notes

- Runtime: Python 3.11+
- Target hardware: Raspberry Pi Zero / Zero 2 W with 5 V USB battery pack.
- Bus: I2C for magnetometer and INA219; SPI for RF modules.
- Hermes skills used: project-state-management, software-development-workflows, edge-deployment-workflows.

## 7. Recent Session Log

- 2026-07-04: Project kickoff and research; scaffolded repo.

## 8. References

- Plan: `.hermes/plans/2026-07-04_pi-emf-compass_plan.md`
- Guide: `docs/guide.md`
- Prompts: `docs/prompts.md`
