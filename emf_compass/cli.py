"""
Command-line interface for pi-emf-compass.

WHY this file exists:
The easiest way to run the detector without extra UI dependencies is a small
curses-free terminal loop. It prints live layers and can answer the built-in
prompts from docs/prompts.md.

Run with:
    python -m emf_compass.cli --profile mock --duration 30

On real hardware:
    EMF_COMPASS_PROFILE=starter python -m emf_compass.cli
"""

import argparse
import time
from typing import Dict, List

from emf_compass.config import SensorProfile, get_profile
from emf_compass.engine import Engine
from emf_compass.prompts import quiet_or_noisy, describe_current, one_sentence, hours_remaining
from emf_compass.sensors import BaseSensor, build_sensor


def build_sensors(profile: SensorProfile) -> List[BaseSensor]:
    """Create sensor instances according to the active profile."""
    sensors: List[BaseSensor] = []
    mapping = {
        "magnetometer": profile.magnetometer,
        "rf_narrowband": profile.rf_narrowband,
        "rf_2_4ghz": profile.rf_2_4ghz,
        "rf_wideband": profile.rf_wideband,
        "battery": profile.battery_monitor,
    }
    for sensor_id, sensor_type in mapping.items():
        if not sensor_type:
            continue
        # Use mock mode for any sensor that is not explicitly set to a real driver name.
        mock = sensor_type == "mock"
        sensor = build_sensor(sensor_type, sensor_id=sensor_id, mock=mock)
        sensor.initialize()
        sensors.append(sensor)
    return sensors


def main() -> None:
    parser = argparse.ArgumentParser(description="Pi-emf-compass CLI")
    parser.add_argument("--profile", default=None, help="Sensor profile from config.py")
    parser.add_argument("--duration", type=float, default=30.0, help="Seconds to run")
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between readings")
    args = parser.parse_args()

    profile = get_profile(args.profile)
    sensors = build_sensors(profile)
    engine = Engine(
        baseline_window=int(profile.baseline_seconds),
        quiet_dbm=profile.quiet_dbm,
        noisy_dbm=profile.noisy_dbm,
        elf_quiet_uT=profile.elf_quiet_uT,
        elf_noisy_uT=profile.elf_noisy_uT,
    )

    print(f"Profile: {profile.name}")
    print(f"Sensors: {', '.join(s.sensor_id for s in sensors)}")
    print("Collecting baseline...")

    deadline = time.time() + args.duration
    while time.time() < deadline:
        for sensor in sensors:
            reading = sensor.read()
            engine.feed(reading)

        summary = engine.summary()
        print("\n---")
        print(describe_current(summary))
        print(quiet_or_noisy(summary))
        print(one_sentence(summary))

        battery_state = _battery_reading(sensors)
        if battery_state:
            hours = engine.hours_remaining(
                battery_state["voltage"],
                battery_state["current_mA"],
                5000.0,
            )
            print(hours_remaining(hours))

        time.sleep(args.interval)


def _battery_reading(sensors: List[BaseSensor]) -> Dict[str, float]:
    for sensor in sensors:
        if sensor.sensor_id == "battery":
            reading = sensor.read()
            if reading.available:
                return reading.fields
    return {}


if __name__ == "__main__":
    main()
