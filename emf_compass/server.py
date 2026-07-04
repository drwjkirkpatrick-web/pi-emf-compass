"""
Entry point for the dashboard server.

WHY this file exists:
Running `python -m emf_compass.server` starts the FastAPI dashboard on a
configurable port. This is the process you would start on the Pi Zero at boot
(via systemd or cron) so the dashboard is always available.
"""

import argparse

import uvicorn

from emf_compass.dashboard import build_app


def main() -> None:
    parser = argparse.ArgumentParser(description="pi-emf-compass dashboard server")
    parser.add_argument("--profile", default=None, help="Sensor profile name")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host")
    parser.add_argument("--port", type=int, default=8110, help="Bind port")
    parser.add_argument("--interval", type=float, default=1.0, help="Sensor read interval")
    args = parser.parse_args()

    app = build_app(profile=args.profile, interval=args.interval)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
