import cv2
import numpy as np
from ultralytics import YOLO

import config

model = YOLO("yolov8n.pt")


# Color map shared with risk_analyzer for consistency  (BGR for OpenCV)
RISK_COLORS = {
    "SAFE":     (94, 197, 34),
    "MODERATE": (8, 179, 234),
    "HIGH":     (68, 68, 239),
    "CRITICAL": (0, 0, 255),
}


def generate_heatmap(frame, centers):
    h, w = frame.shape[:2]
    heat = np.zeros((h, w), dtype=np.float32)
    for (cx, cy) in centers:
        if 0 <= cx < w and 0 <= cy < h:
            cv2.circle(heat, (cx, cy), 60, 1.0, -1)
    heat = cv2.GaussianBlur(heat, (121, 121), 0)
    if heat.max() > 0:
        heat = heat / heat.max()
    heat_color = cv2.applyColorMap((heat * 255).astype(np.uint8), cv2.COLORMAP_JET)
    return cv2.addWeighted(frame, 0.6, heat_color, 0.4, 0)


def process_frame(frame, heatmap_mode=False, risk_label="SAFE"):
    """
    Run YOLO detection, draw bounding boxes, and overlay status.

    Parameters
    ----------
    frame : ndarray
    heatmap_mode : bool
    risk_label : str
        The overall risk level (from the risk analyzer) used for
        bounding-box and status-bar coloring.

    Returns
    -------
    (annotated_frame, person_count, centers)
        centers is a list of (cx, cy) centroid tuples.
    """
    results = model(frame, conf=0.25, imgsz=640, verbose=False)
    person_count = 0
    centers = []

    color = RISK_COLORS.get(risk_label, (255, 255, 255))

    for result in results:
        for box in result.boxes:
            cls = int(box.cls[0])
            if cls == 0:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                # Filter out tiny false-positive detections
                if (x2 - x1) * (y2 - y1) < config.MIN_BOX_AREA_PX:
                    continue
                person_count += 1
                confidence = float(box.conf[0])
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                centers.append((cx, cy))
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, f"{confidence:.2f}",
                            (x1, y1 - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)

    if heatmap_mode and centers:
        frame = generate_heatmap(frame, centers)

    # --- Status bar overlay ---
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], 60), (15, 15, 15), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    cv2.putText(frame, f"People: {person_count}",
                (15, 38), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    cv2.putText(frame, f"Status: {risk_label}",
                (frame.shape[1] - 320, 38),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)

    if risk_label in ("HIGH", "CRITICAL"):
        border_color = (0, 0, 255) if risk_label == "CRITICAL" else (68, 68, 239)
        cv2.rectangle(frame, (0, 0), (frame.shape[1]-1, frame.shape[0]-1), border_color, 6)

    return frame, person_count, centers


