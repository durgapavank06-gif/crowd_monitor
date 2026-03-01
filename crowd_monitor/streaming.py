"""
CrowdSense — Streaming Module

Manages video sources (webcam / uploaded video) and the MJPEG frame
generator that drives the live feed.  Integrates the multi-factor
risk analyzer to produce SAFE / MODERATE / HIGH / CRITICAL levels.
"""

import time
import threading
import logging
from datetime import datetime

import cv2

import config
from detector import process_frame
from alerting import save_snapshot, send_alert_email, log_alert
from risk_analyzer import RiskAnalyzer

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Shared state (protected by data_lock)
# ---------------------------------------------------------------------------
data_lock = threading.Lock()

latest_stats = {"count": 0, "risk": "SAFE", "risk_score": 0, "density": 0, "surge": 0, "chaos": 0}
count_history = []
heatmap_mode = False
last_frame = None
last_alert_time = 0
thresholds = dict(config.DEFAULT_THRESHOLDS)

# ---------------------------------------------------------------------------
# Video sources
# ---------------------------------------------------------------------------
source_mode = "webcam"
video_cap = None
video_lock = threading.Lock()

cap = cv2.VideoCapture(config.CAMERA_INDEX)
cam_lock = threading.Lock()

# ---------------------------------------------------------------------------
# Risk analyzer instance
# ---------------------------------------------------------------------------
analyzer = RiskAnalyzer()


def generate_frames():
    """Yield MJPEG frames from the active source, running detection on each."""
    global last_alert_time, last_frame, source_mode, video_cap

    # Track the previous risk label so the detector can color boxes on next frame
    prev_risk_label = "SAFE"

    while True:
        # --- read a frame from the active source ---
        if source_mode == "video" and video_cap is not None:
            with video_lock:
                ret, frame = video_cap.read()
                if not ret:
                    video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = video_cap.read()
                if not ret:
                    time.sleep(0.03)
                    continue
        else:
            with cam_lock:
                ret, frame = cap.read()
            if not ret:
                time.sleep(0.03)
                continue

        # --- snapshot current settings under lock ---
        with data_lock:
            current_heatmap = heatmap_mode

        # --- detection (pass previous risk label for coloring) ---
        frame, count, centers = process_frame(frame, current_heatmap, prev_risk_label)
        last_frame = frame.copy()

        # --- multi-factor risk analysis ---
        risk_result = analyzer.analyze(centers, count, frame.shape)
        risk_label = risk_result["risk"]
        prev_risk_label = risk_label  # use for next frame's colors

        # --- update shared stats ---
        with data_lock:
            latest_stats["count"] = count
            latest_stats["risk"] = risk_label
            latest_stats["risk_score"] = risk_result["risk_score"]
            latest_stats["density"] = risk_result["density"]
            latest_stats["surge"] = risk_result["surge"]
            latest_stats["chaos"] = risk_result["chaos"]
            latest_stats["source"] = source_mode
            count_history.append({
                "time": datetime.now().strftime("%H:%M:%S"),
                "count": count,
            })
            if len(count_history) > config.MAX_HISTORY_LENGTH:
                count_history.pop(0)

        # --- alert on HIGH or CRITICAL ---
        now = time.time()
        with data_lock:
            should_alert = (
                risk_label in ("HIGH", "CRITICAL")
                and (now - last_alert_time > config.ALERT_COOLDOWN_SECONDS)
            )
            if should_alert:
                last_alert_time = now

        if should_alert:
            snapshot_path = save_snapshot(frame)
            threading.Thread(
                target=send_alert_email,
                args=(count, risk_label, snapshot_path),
                daemon=True,
            ).start()
            log_alert(count, risk_label)

        # --- encode & yield ---
        _, buffer = cv2.imencode(
            '.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, config.JPEG_QUALITY]
        )
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n'
        )
