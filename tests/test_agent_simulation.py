"""
Tests the full Incident Dispatch Loop using the lighter fire telemetry.
"""
import os
import sys

# Ensure root workspace is available in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.agent_runner import process_incident_telemetry

sample_fire_event = {
    "event_id": "EVT-1787406549101",
    "timestamp": "2026-08-22T13:49:09Z",
    "camera_id": "CAM-TURBINE-04",
    "facility": "Chennai Coastal Thermal Plant - Turbine 4B",
    "location": {
        "lat": 13.0827,
        "lng": 80.2707
    },
    "status": "L2_EVACUATION",
    "is_camera_offline": False,
    "snapshot_uri": "s3://hazardwatch-incident-snapshots/hazard/CAM-TURBINE-04_1787406548291.jpg",
    "detections": [
        {
            "class": "fire",
            "severity": "L2_CRITICAL",
            "conf": 0.8753
        }
    ]
}

if __name__ == "__main__":
    print(" Starting End-to-End HazardWatch Incident Agent Simulation...\n")
    process_incident_telemetry(sample_fire_event)