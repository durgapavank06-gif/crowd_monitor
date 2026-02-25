import cv2
import numpy as np
from ultralytics import YOLO

model = YOLO("yolov8n.pt")

def get_risk_level(count):
    if count <= 3:
        return "SAFE", (34, 197, 94)
    elif count <= 6:
        return "MODERATE", (234, 179, 8)
    else:
        return "HIGH RISK", (239, 68, 68)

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

def process_frame(frame, heatmap_mode=False):
    results = model(frame, verbose=False)
    person_count = 0
    centers = []

    for result in results:
        for box in result.boxes:
            cls = int(box.cls[0])
            if cls == 0:
                person_count += 1
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                confidence = float(box.conf[0])
                risk, color = get_risk_level(person_count)
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                centers.append((cx, cy))
                cv2.rectangle(frame, (x1, y1), (x2, y2), color[::-1], 2)
                cv2.putText(frame, f"{confidence:.2f}",
                            (x1, y1 - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, color[::-1], 1)

    if heatmap_mode and centers:
        frame = generate_heatmap(frame, centers)

    risk_label, color = get_risk_level(person_count)

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], 60), (15, 15, 15), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    cv2.putText(frame, f"People: {person_count}",
                (15, 38), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    cv2.putText(frame, f"Status: {risk_label}",
                (frame.shape[1] - 320, 38),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, color[::-1], 2)

    if risk_label == "HIGH RISK":
        cv2.rectangle(frame, (0, 0), (frame.shape[1]-1, frame.shape[0]-1), (0, 0, 255), 6)

    return frame, person_count, risk_label
