"""
Test fixtures for the prompt test suite.

WHY this file exists:
The prompts in docs/prompts.md must be testable on every run, even without
hardware. This module builds representative sensor snapshots so tests can
check that each prompt handler produces the expected shape and content.
"""

from typing import Any, Dict


def quiet_bedroom() -> Dict[str, Any]:
    return {
        "description": "quiet bedroom at night",
        "readings": {
            "magnetometer": {"x_uT": 0.1, "y_uT": 0.1, "z_uT": 0.2, "total_uT": 0.24},
            "rf_narrowband": {"rssi_dbm": -85, "band_mhz": 433},
            "rf_2_4ghz": {"rssi_dbm": -82},
            "rf_wideband": {"power_dbm": -55},
            "battery": {"voltage": 5.05, "current_mA": 180},
        },
        "baselines": {
            "magnetometer": {"x_uT": 0.1, "y_uT": 0.1, "z_uT": 0.2, "total_uT": 0.24},
            "rf_narrowband": {"rssi_dbm": -90, "band_mhz": 433},
            "rf_2_4ghz": {"rssi_dbm": -88},
            "rf_wideband": {"power_dbm": -60},
        },
        "thresholds": {
            "magnetometer": 0.75,
            "rf_narrowband": 0.75,
            "rf_2_4ghz": 0.75,
            "rf_wideband": 0.75,
        },
        "battery_capacity_mAh": 5000,
        "expected": {
            "status": "quiet",
            "highest_layer": "rf_wideband",
            "should_move": False,
            "wifi_nearby": "Likely. I see elevated 2.4 GHz or broadband RF activity.",
            "good_place_to_sleep": "This looks like a quiet spot for sleep.",
            "one_sentence": "This spot is quiet and below the usual thresholds.",
        },
    }


def noisy_living_room() -> Dict[str, Any]:
    return {
        "description": "living room near router and TV",
        "readings": {
            "magnetometer": {"x_uT": 0.5, "y_uT": 0.6, "z_uT": 1.5, "total_uT": 1.72},
            "rf_narrowband": {"rssi_dbm": -60, "band_mhz": 433},
            "rf_2_4ghz": {"rssi_dbm": -45},
            "rf_wideband": {"power_dbm": -35},
            "battery": {"voltage": 5.0, "current_mA": 210},
        },
        "baselines": {
            "magnetometer": {"x_uT": 0.1, "y_uT": 0.1, "z_uT": 0.2, "total_uT": 0.24},
            "rf_narrowband": {"rssi_dbm": -90, "band_mhz": 433},
            "rf_2_4ghz": {"rssi_dbm": -88},
            "rf_wideband": {"power_dbm": -60},
        },
        "thresholds": {
            "magnetometer": 0.75,
            "rf_narrowband": 0.75,
            "rf_2_4ghz": 0.75,
            "rf_wideband": 0.75,
        },
        "battery_capacity_mAh": 5000,
        "expected": {
            "status": "noisy",
            "highest_layer": "rf_2_4ghz",
            "should_move": True,
            "wifi_nearby": "Likely. I see elevated 2.4 GHz or broadband RF activity.",
            "good_place_to_sleep": "It is noisy. Watch these layers: ELF magnetic field and Sub-1 GHz radio and 2.4 GHz Wi-Fi / Bluetooth and Broadband RF power.",
            "one_sentence": "This spot is noisier than baseline, so you may want to move if you are sensitive.",
        },
    }


def all_fixtures() -> Dict[str, Dict[str, Any]]:
    return {
        "quiet_bedroom": quiet_bedroom(),
        "noisy_living_room": noisy_living_room(),
    }
