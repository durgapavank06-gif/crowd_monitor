# CrowdSense – Real-Time Crowd Monitoring & Risk Alert System

CrowdSense is a real-time crowd monitoring application that uses computer vision and deep learning to detect people, analyze crowd density, and identify potential stampede risk situations. The system processes live video feeds and generates alerts when crowd conditions become unsafe.

---

## Key Features
- Real-time person detection using **YOLOv8**
- Live webcam and video file analysis
- Crowd density–based risk level classification
- Multi-level risk system (SAFE, MODERATE, HIGH, CRITICAL)
- Automated alert generation for unsafe crowd conditions
- Alert logging in CSV format
- Excel report export for crowd analysis data
- Web-based dashboard for real-time monitoring

---

## Tech Stack
- **Language:** Python  
- **Deep Learning:** YOLOv8 (Ultralytics)  
- **Computer Vision:** OpenCV  
- **Backend:** Flask  
- **Frontend:** HTML, CSS, JavaScript  
- **Data & Reporting:** CSV, Excel (openpyxl)

---

## How It Works
1. Captures live video from webcam or uploaded video files  
2. Detects people in each frame using YOLOv8  
3. Calculates crowd density and movement patterns  
4. Determines crowd risk level based on predefined thresholds  
5. Triggers alerts and logs events when risk is high  

---

## Project Structure
```
crowd_monitor/
├── app.py
├── detector.py
├── risk_analyzer.py
├── streaming.py
├── alerting.py
├── routes.py
├── config.py
├── requirements.txt
├── templates/
├── static/
```

---

## Setup Instructions

### 1. Clone the repository
```bash
git clone https://github.com/your-username/crowd_monitor.git
cd crowd_monitor
```

### 2. Create and activate virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / Mac
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```

Open browser at: `http://localhost:5000`

---

## Use Cases
- Public safety and crowd monitoring  
- Event and festival management  
- Smart surveillance systems  
- Crowd risk analysis and prevention  

---

## Future Enhancements
- Crowd density heatmap visualization  
- Cloud-based alert notifications  
- Multi-camera support  
- Advanced analytics dashboard  

---

## Author
Durga Pavan 
GitHub: https://github.com/DurgaPavan