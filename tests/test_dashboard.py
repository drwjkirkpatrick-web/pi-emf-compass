"""
Tests for the dashboard server.

WHY this file exists:
The dashboard has endpoints for health, state, history, direction, thresholds,
HTML rendering, and eInk PNG generation. These tests use the FastAPI
TestClient so they run without starting a real server.

NOTE: We use TestClient as a context manager (`with client:`) so that FastAPI
lifespan events run and the background sensor thread starts before we query
state.
"""

import time

from fastapi.testclient import TestClient

from emf_compass.config import SensorProfile
from emf_compass.dashboard import DashboardService, create_app


def make_client():
    profile = SensorProfile(
        name="test",
        magnetometer="mock",
        rf_narrowband="mock",
        rf_2_4ghz="mock",
        rf_wideband="mock",
        battery_monitor="mock",
        sample_interval_seconds=0.05,
        baseline_seconds=1.0,
    )
    service = DashboardService(profile=profile, interval=0.05)
    app = create_app(service)
    return TestClient(app), service


def test_health_endpoint():
    with make_client()[0] as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


def test_dashboard_html_renders():
    with make_client()[0] as client:
        time.sleep(0.15)
        response = client.get("/")
        assert response.status_code == 200
        text = response.text
        assert "EMF Compass" in text
        assert "Status:" in text


def test_api_state_returns_layers():
    with make_client()[0] as client:
        time.sleep(0.2)
        response = client.get("/api/state")
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        assert "answers" in data
        assert data["answers"]


def test_api_history_returns_list():
    with make_client()[0] as client:
        response = client.get("/api/history?limit=5")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


def test_api_direction_returns_quietest():
    with make_client()[0] as client:
        response = client.get("/api/direction")
        assert response.status_code == 200
        data = response.json()
        assert "quietest" in data
        assert data["quietest"]


def test_eink_png_returns_image():
    with make_client()[0] as client:
        response = client.get("/eink.png?width=400&height=300")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert len(response.content) > 0


def test_thresholds_endpoint():
    with make_client()[0] as client:
        response = client.get("/api/thresholds?threshold=0.5")
        assert response.status_code == 200
        data = response.json()
        assert "alert" in data


def test_dashboard_state_thread_safe():
    client, service = make_client()
    with client:
        time.sleep(0.15)
        state = service.state()
        assert state.timestamp > 0
        assert isinstance(state.sensor_health, list)
        service.stop()
