import os
import sys
import time
import json
import threading
import cv2
import boto3
from collections import deque
from dotenv import load_dotenv
from ultralytics import YOLO

# Add workspace root to sys.path for cross-package imports
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

load_dotenv(dotenv_path=os.path.join(PROJECT_ROOT, ".env"))

from backend.agent_runner import process_incident_telemetry

CONFIG = {
    "camera_id": os.getenv("CAMERA_ID", "CAM-TURBINE-04"),
    "facility": os.getenv("FACILITY_NAME", "Chennai Coastal Thermal Plant - Turbine 4B"),
    "lat": float(os.getenv("FACILITY_LAT", "13.0827")),
    "lng": float(os.getenv("FACILITY_LNG", "80.2707")),
    "rtsp_url": os.getenv("RTSP_URL", "0"),
    "s3_bucket": os.getenv("INCIDENT_BUCKET", "hazardwatch-incident-snapshots"),
    "aws_region": os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
    "buffer_seconds": 15,
    "fps": 10,
    "alert_cooldown": 4.0,
    "min_fire_persistence_frames": 3
}

video_source = int(CONFIG["rtsp_url"]) if CONFIG["rtsp_url"].isdigit() else CONFIG["rtsp_url"]

# AWS Clients (Mock-safe)
s3_client = boto3.client("s3", region_name=CONFIG["aws_region"])
iot_client = boto3.client("iot-data", region_name=CONFIG["aws_region"])

WEIGHTS_DIR = os.path.join(os.path.dirname(__file__), "weights")

print("🔄 Initializing specialized safety models...")
fire_model = YOLO(os.path.join(WEIGHTS_DIR, "fire_smoke.pt"))
ppe_model = YOLO(os.path.join(WEIGHTS_DIR, "ppe_safety.pt"))
machinery_model = YOLO(os.path.join(WEIGHTS_DIR, "machinery.pt"))

print(f"🔥 Active Fire Targets: ['fire', 'smoke'] (Filtered out background 'other')")
print(f"🦺 PPE Targets: {list(ppe_model.names.values())}")
print(f"🚜 Machinery Targets: ['truck', 'forklift', 'car', 'bus']")

frame_buffer = deque(maxlen=CONFIG["buffer_seconds"] * CONFIG["fps"])
fire_streak = 0

def upload_snapshot(frame, prefix="incident") -> str:
    """Encodes and uploads incident snapshot to S3 cache."""
    timestamp = int(time.time() * 1000)
    key = f"{prefix}/{CONFIG['camera_id']}_{timestamp}.jpg"
    try:
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        s3_client.put_object(
            Bucket=CONFIG["s3_bucket"],
            Key=key,
            Body=buffer.tobytes(),
            ContentType='image/jpeg'
        )
        return f"s3://{CONFIG['s3_bucket']}/{key}"
    except Exception:
        return f"mock://s3-local-cache/{key}"

def dispatch_telemetry(event_type: str, detections: list, s3_uri: str, is_fatal: bool = False):
    """Packages telemetry, notifies IoT topic, and executes AgentCore loop in a background thread."""
    payload = {
        "event_id": f"EVT-{int(time.time()*1000)}",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "camera_id": CONFIG["camera_id"],
        "facility": CONFIG["facility"],
        "location": {"lat": CONFIG["lat"], "lng": CONFIG["lng"]},
        "status": event_type,
        "is_camera_offline": is_fatal,
        "snapshot_uri": s3_uri,
        "detections": detections
    }
    
    print(f"\n🚨 [DISPATCHING EVENT -> BEDROCK AGENTCORE] Type: {event_type}")
    print(json.dumps(payload, indent=2))
    
    # 1. AWS IoT Core Telemetry Broadcast
    try:
        iot_client.publish(
            topic=f"safety/incidents/{CONFIG['camera_id']}",
            qos=1,
            payload=json.dumps(payload)
        )
    except Exception:
        pass

    # 2. Asynchronous Bedrock AgentCore Orchestration (Non-blocking)
    threading.Thread(target=process_incident_telemetry, args=(payload,), daemon=True).start()

def run():
    global fire_streak
    print(f"🎥 Connecting to stream: {CONFIG['rtsp_url']} ...")
    cap = cv2.VideoCapture(video_source)

    if not cap.isOpened():
        print(f"❌ Failed to open video source: {CONFIG['rtsp_url']}")
        return

    frame_count = 0
    last_alert_time = 0

    print("\n🟢 HazardWatch-AI Edge Monitor Active. Press 'q' to quit.\n")

    try:
        while True:
            ret, frame = cap.read()

            # CAMERA BLAST / FEED SEVERED FAILOVER
            if not ret:
                print("\n💥 [CRITICAL] Stream drop detected! Initiating last-gasp failover...")
                last_frame = frame_buffer[-1] if len(frame_buffer) > 0 else None
                s3_uri = upload_snapshot(last_frame, prefix="pre_blast") if last_frame is not None else "NONE"
                dispatch_telemetry(
                    event_type="STREAM_TERMINATED_ABRUPTLY",
                    detections=[{"hazard": "FEED_SEVERED_AFTER_BLAST", "severity": "L2_CRITICAL", "conf": 1.0}],
                    s3_uri=s3_uri,
                    is_fatal=True
                )
                break

            frame_buffer.append(frame.copy())
            frame_count += 1
            detections = []
            frame_has_fire = False

            # 1. Fire & Smoke (Filtered: conf > 0.70 & ONLY 'fire' / 'smoke')
            fire_res = fire_model(frame, verbose=False, conf=0.70)[0]
            for box in fire_res.boxes:
                label = fire_model.names[int(box.cls[0])].lower()
                conf = float(box.conf[0])
                
                if label in ["fire", "smoke"]:
                    frame_has_fire = True
                    fire_streak += 1
                    
                    if fire_streak >= CONFIG["min_fire_persistence_frames"]:
                        detections.append({"class": label, "severity": "L2_CRITICAL", "conf": conf})
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                        cv2.putText(frame, f"CRITICAL: {label.upper()} ({conf:.2f})", 
                                    (x1, max(20, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

            if not frame_has_fire:
                fire_streak = 0

            # 2. Heavy Machinery & Vehicles (Every 3rd frame)
            if frame_count % 3 == 0:
                mach_res = machinery_model(frame, verbose=False, conf=0.55)[0]
                for box in mach_res.boxes:
                    label = machinery_model.names[int(box.cls[0])].lower()
                    conf = float(box.conf[0])
                    if any(w in label for w in ["truck", "forklift", "car", "bus", "train"]):
                        detections.append({"class": label, "severity": "L1_WARNING", "conf": conf})
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 165, 255), 2)
                        cv2.putText(frame, f"EQUIPMENT: {label}", (x1, max(20, y1 - 10)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 2)

            # 3. PPE Safety Compliance (Every 6th frame)
            if frame_count % 6 == 0:
                ppe_res = ppe_model(frame, verbose=False, conf=0.65)[0]
                for box in ppe_res.boxes:
                    label = ppe_model.names[int(box.cls[0])]
                    conf = float(box.conf[0])
                    if "no-" in label.lower() or "fall" in label.lower():
                        detections.append({"class": label, "severity": "L1_WARNING", "conf": conf})
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 255), 2)
                        cv2.putText(frame, f"VIOLATION: {label}", (x1, max(20, y1 - 10)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

            # Throttle alerts based on cooldown
            if detections and (time.time() - last_alert_time > CONFIG["alert_cooldown"]):
                s3_uri = upload_snapshot(frame, prefix="hazard")
                severity = "L2_EVACUATION" if any(d["severity"] == "L2_CRITICAL" for d in detections) else "L1_WARNING"
                dispatch_telemetry(severity, detections, s3_uri)
                last_alert_time = time.time()

            # Live HUD
            cv2.putText(frame, f"HazardWatch-AI | {CONFIG['camera_id']}", (10, 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.imshow("HazardWatch-AI Edge Monitor", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("🛑 Stopping monitor.")
                break

    except KeyboardInterrupt:
        print("\n🛑 Monitor stopped via Ctrl+C.")
    finally:
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    run()