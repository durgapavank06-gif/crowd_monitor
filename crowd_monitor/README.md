# CrowdSense — AI Crowd Monitoring System

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Then open your browser at: **http://localhost:5000**

## Project Structure

```
crowd_monitor/
├── app.py           # Flask server + video stream
├── detector.py      # YOLOv8 person detection + risk logic
├── templates/
│   └── index.html   # Live dashboard UI
└── requirements.txt
```

## Risk Levels

| People Count | Status    |
|-------------|-----------|
| 0 – 20      | SAFE      |
| 21 – 40     | MODERATE  |
| 41+         | HIGH RISK |

## Notes
- Make sure your webcam is connected (device index 0).
- For a video file instead of webcam, change `cv2.VideoCapture(0)` to `cv2.VideoCapture("your_video.mp4")` in `app.py`.
- YOLOv8n model (`yolov8n.pt`) will auto-download on first run.
