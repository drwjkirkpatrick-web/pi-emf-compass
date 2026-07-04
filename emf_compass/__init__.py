"""
Pi-emf-compass: a low-cost, battery-friendly EMF awareness companion for Raspberry Pi Zero.

This package provides:
- Mock-safe sensor drivers (real hardware drivers live behind the same interface).
- A small engine that computes baselines, relative intensity, and directional hints.
- A prompt-driven interface so users can ask plain-English questions about nearby EMF sources.

NOTE: This is a relative awareness tool, not a calibrated safety or medical instrument.
"""

__version__ = "0.1.0"
__all__ = ["config", "sensors", "engine", "prompts", "cli", "dashboard", "server"]
