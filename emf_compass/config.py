"""
Hardware and runtime configuration for pi-emf-compass.

WHY this file exists:
Different Pi Zero builds will use different sensors, bus pins, and power budgets.
Centralizing those choices here keeps the rest of the code hardware-agnostic.
You can switch profiles by setting EMF_COMPASS_PROFILE or by overriding values at runtime.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional
import os


@dataclass(frozen=True)
class SensorProfile:
    """Immutable description of one supported sensor build."""

    name: str
    magnetometer: str = "mock"          # 'qmc5883l' | 'hmc5883l' | 'mock'
    rf_narrowband: str = "mock"         # 'cc1101' | 'si4732' | 'mock'
    rf_2_4ghz: str = "mock"             # 'nrf24l01' | 'mock'
    rf_wideband: str = "mock"           # 'ad8317' | 'mock'
    battery_monitor: str = "mock"       # 'ina219' | 'mock'
    i2c_bus: int = 1
    spi_bus: int = 0
    sample_interval_seconds: float = 1.0
    baseline_seconds: float = 60.0
    quiet_dbm: float = -80.0            # RSSI below this is considered quiet
    noisy_dbm: float = -55.0            # RSSI above this is considered noisy
    elf_quiet_uT: float = 0.5           # ELF magnetic total below this is quiet
    elf_noisy_uT: float = 2.0           # ELF magnetic total above this is noisy


# Known hardware profiles.
# Add your own build by creating a new SensorProfile instance.
PROFILES: Dict[str, SensorProfile] = {
    "starter": SensorProfile(
        name="starter",
        magnetometer="qmc5883l",
        rf_narrowband="cc1101",
        rf_2_4ghz="nrf24l01",
        rf_wideband="ad8317",
        battery_monitor="ina219",
    ),
    "minimal": SensorProfile(
        name="minimal",
        magnetometer="qmc5883l",
        rf_2_4ghz="nrf24l01",
    ),
    "mock": SensorProfile(
        name="mock",
        magnetometer="mock",
        rf_narrowband="mock",
        rf_2_4ghz="mock",
        rf_wideband="mock",
        battery_monitor="mock",
    ),
}


def get_profile(name: Optional[str] = None) -> SensorProfile:
    """Return the active profile by environment or argument."""
    chosen = name or os.environ.get("EMF_COMPASS_PROFILE", "mock")
    if chosen not in PROFILES:
        raise ValueError(
            f"Unknown profile '{chosen}'. Choose from: {list(PROFILES.keys())}"
        )
    return PROFILES[chosen]


def is_mock(profile: Optional[SensorProfile] = None) -> bool:
    """Return True if every sensor in the profile is set to mock."""
    p = profile or get_profile()
    return all(
        getattr(p, field_name) == "mock"
        for field_name in [
            "magnetometer",
            "rf_narrowband",
            "rf_2_4ghz",
            "rf_wideband",
            "battery_monitor",
        ]
    )
