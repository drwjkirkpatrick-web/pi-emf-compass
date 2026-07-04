# EMF Sensor Guide for Pi-emf-compass

> **Purpose:** This guide documents the electromagnetic-field sources a Raspberry Pi Zero can realistically detect with lightweight, low-cost sensors, and how to combine them into an exposure-awareness map.
>
> **Tone:** This project does **not** claim EMF causes health problems. It provides open tooling so people who are sensitive or curious can *see* common RF and ELF sources and choose where to sit, sleep, or place devices.

---

## 1. Frequency map and the sensors that cover it

| Frequency band | Typical sources | Sensor option(s) on Pi Zero | Coverage notes |
|---|---|---|---|
| **ELF magnetic** 0 Hz – ~3 kHz (often defined up to 300 Hz) | Power lines, house wiring, appliances, transformers | 3-axis magnetometer HMC5883L / QMC5883 (I2C) | Measures the **magnetic** part of ELF-EMF only. Good for locating strong 50/60 Hz fields near appliances and wiring. Not a calibrated gaussmeter, but useful for relative mapping. |
| **ELF electric** 0 Hz – ~3 kHz | Live AC wiring, ungrounded cords, lamps | Simple wire-antenna + high-impedance op-amp (MCP6002) into MCP3008 / ADS1115 | Detects AC electric-field strength. Directional; responds to live wires even when not carrying load. |
| **LF / MF / HF** 100 kHz – 30 MHz | AM broadcast, shortwave, industrial ISM, ham radio | Si4732 DSP radio receiver (I2C/SPI) with RSSI output | 0.5 – 108 MHz receive range in standard mode; reports signal strength at chosen frequencies. |
| **VHF / UHF / lower microwave** 30 MHz – ~1 GHz | FM/TV broadcast, pagers, some LoRa, 433/868/915 MHz ISM, cellular bands | CC1101 sub-1 GHz transceiver (SPI) with RSSI sweep | 300–348 MHz, 387–464 MHz, 779–928 MHz bands. Good for mapping 433/868/915 MHz traffic and some cellular downlink leakage. |
| **Microwave** 2.4 GHz and 5 GHz | Wi-Fi, Bluetooth, microwave ovens, cordless phones, some IoT | nRF24L01+ 2.4 GHz transceiver (SPI) | Detects energy in 2.400–2.525 GHz. Low-resolution "poor man's Wi-Fi scanner." |
| **Broadband RF** 1 MHz – 10 GHz | Everything above combined | AD8317 logarithmic RF power detector + small antenna | Outputs a voltage proportional to total RF power across a very wide band. No frequency discrimination, but excellent "overall RF soup" indicator. |

### What this setup cannot do

- It cannot identify exact modulation or decode signals (no SDR).
- It cannot reliably separate overlapping signals in the same band.
- It is not a certified exposimeter. Use professional calibrated equipment for compliance, workplace safety, or health studies.

---

## 2. Recommended starter tier

For a **battery-powered Pi Zero** the lowest-power, most useful starter set is:

1. **QMC5883L 3-axis magnetometer** (I2C) – ELF magnetic fields.
2. **CC1101** (SPI) – sub-1 GHz ISM and cellular downlink leakage.
3. **nRF24L01+** (SPI) – 2.4 GHz activity.
4. **AD8317 module** (analog into ADS1115 or MCP3008) – broadband RF intensity.

This combination gives you four independent "layers" of detection while staying under ~100 mA total draw when polled slowly.

---

## 3. Power budget for Pi Zero

| Component | Approx. current draw | Notes |
|---|---|---|
| Pi Zero W | ~80–150 mA active | Disable HDMI, Wi-Fi scan if not needed, lower CPU governor. |
| Pi Zero 2 W | ~120–180 mA active | Faster, slightly hungrier. |
| Magnetometer | ~1 mA | I2C, continuous low power. |
| CC1101 | ~15–40 mA during sweep | Sleep between channels to save power. |
| nRF24L01+ | ~12 mA RX | Can sleep ~900 nA between sweeps. |
| AD8317 module | ~10–20 mA | Mostly the bias/log-amp chip; negligible compared to the Pi. |
| **Total active** | **~150–250 mA** | A 5000 mAh power bank (3.7 V nominal → ~3 Wh usable after 5 V boost losses) runs roughly 8–15 hours. |

---

## 4. How the layers work together

```
┌─────────────────────────────────────────────┐
│  Pi Zero 2 W + USB battery pack             │
│  Python: emf_compass engine                 │
└────────────┬────────────────┬─────────────────┘
             │ I2C            │ SPI
        ┌────▼─────┐   ┌────▼─────┐   ┌──────────┐
        │ QMC5883L │   │ CC1101   │   │ nRF24L01+│
        │ ELF mag  │   │ 433/868/ │   │ 2.4 GHz  │
        │          │   │ 915 MHz  │   │          │
        └──────────┘   └──────────┘   └──────────┘
                              │
                        ┌─────▼──────┐
                        │ AD8317     │
                        │ broadband  │
                        │ RF power   │
                        └────────────┘
```

The engine reads each sensor at a slow cadence, subtracts a rolling baseline, and tags a "relative intensity" for each layer. It then answers human-friendly prompts like "Which direction is quieter right now?"

---

## 5. Calibration and baselines

1. **Find a quiet spot** away from appliances, power cords, and routers.
2. **Record a 60-second baseline** for every sensor.
3. **Subtract that baseline** from future readings.
4. **Re-baseline** whenever you change rooms, carry a phone near the unit, or switch batteries.

The magnetometer also needs hard-iron/soft-iron correction if you want accurate direction, but for relative field mapping a simple baseline subtraction is enough.

---

## 6. Honest limitations

- Direction: a magnetometer gives 3-axis vectors; RF sensors give strength only, not direction (unless you physically rotate a directional antenna).
- Distance: RF sensors are not true distance meters. Higher RSSI usually means closer or stronger, but walls and reflections matter.
- Frequency precision: the CC1101 and nRF24 step in fixed channels; they cannot tell you the exact frequency of an arbitrary transmitter.
- Safety framing: this is a *relative* awareness tool, not a medical or regulatory instrument.

---

## 7. Upgrade path

| Want to detect... | Add this later |
|---|---|
| 5 GHz Wi-Fi / radar | AD8317 with a 5 GHz antenna, or RTL-SDR (USB, higher power draw). |
| DC/static magnetic fields | Hall sensor (e.g., A1324) for refrigerator magnets / DC currents. |
| Directional RF | Yagi or log-periodic antenna on a servo-driven rotator. |
| Professional calibration | Rent a certified Narda, Gigahertz Solutions, or EMFields meter for comparison. |

---

## 8. References

- Rathebe PC, Kholopo M. *Instruments and Measurement Techniques to Assess Extremely Low-Frequency Electromagnetic Fields.* Sensors. 2025;25(15):4866. PMCID: PMC12349168.
- Analog Devices. AD8317 Datasheet (logarithmic RF power detector, 1 MHz–10 GHz, 60 dB dynamic range).
- Texas Instruments. INA219 Datasheet (I2C current/power monitor — optional for battery telemetry).
- Silicon Labs. Si4732 / Si4734 broadcast radio receiver datasheets.
- TI. CC1101 Datasheet (sub-1 GHz RF transceiver).
- Nordic Semiconductor. nRF24L01+ Datasheet (2.4 GHz transceiver).
