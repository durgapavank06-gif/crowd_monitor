from flask import Flask, render_template, Response, jsonify, request, send_file
import cv2
import threading
import smtplib
import time
import csv
import os
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from werkzeug.utils import secure_filename
from detector import process_frame

app = Flask(__name__)

cap = cv2.VideoCapture(0)
lock = threading.Lock()

latest_stats = {"count": 0, "risk": "SAFE"}
count_history = []
heatmap_mode = False
last_frame = None

SENDER_EMAIL = "crowdsense54@gmail.com"
SENDER_PASSWORD = "wayjzmzrbqixqtmq"
RECEIVER_EMAIL = "durgapavank06@gmail.com"
LOG_FILE = "alert_log.csv"
SNAPSHOT_DIR = "snapshots"
UPLOAD_DIR = "uploads"

thresholds = {"safe": 3, "moderate": 6}

# Source mode: 'webcam' or 'video'
source_mode = "webcam"
video_cap = None
video_lock = threading.Lock()

os.makedirs(SNAPSHOT_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, 'w', newline='') as f:
        csv.writer(f).writerow(["Timestamp", "People Count", "Risk Level"])

def get_risk(count):
    if count <= thresholds["safe"]:
        return "SAFE"
    elif count <= thresholds["moderate"]:
        return "MODERATE"
    else:
        return "HIGH RISK"

def log_alert(count, risk):
    with open(LOG_FILE, 'a', newline='') as f:
        csv.writer(f).writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), count, risk])

def save_snapshot(frame):
    filename = f"{SNAPSHOT_DIR}/alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(filename, frame)
    return filename

def send_alert_email(count, risk, snapshot_path=None):
    try:
        msg = MIMEMultipart("related")
        msg["Subject"] = f"CrowdSense ALERT: {risk}!"
        msg["From"] = SENDER_EMAIL
        msg["To"] = RECEIVER_EMAIL
        body = f"""
        <html><body style="font-family:Arial;background:#0d1117;color:#c9d1d9;padding:20px;">
        <div style="max-width:500px;margin:auto;border:2px solid #ef4444;border-radius:8px;padding:24px;">
            <h2 style="color:#ef4444;">⚠️ CROWD ALERT — {risk}</h2>
            <p>High crowd density detected at <strong>CAM-01</strong>.</p>
            <p>People: <strong style="color:#ef4444;">{count}</strong></p>
            <p>Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
            {"<img src='cid:snapshot' style='width:100%;margin-top:12px;border-radius:4px;'/>" if snapshot_path else ""}
            <p style="color:#58677a;font-size:12px;margin-top:12px;">CrowdSense AI Monitoring System</p>
        </div></body></html>
        """
        msg.attach(MIMEText(body, "html"))
        if snapshot_path and os.path.exists(snapshot_path):
            with open(snapshot_path, 'rb') as f:
                img = MIMEImage(f.read())
                img.add_header('Content-ID', '<snapshot>')
                msg.attach(img)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(SENDER_EMAIL, SENDER_PASSWORD)
            s.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        print(f"[ALERT] Email sent! Count: {count}")
    except Exception as e:
        print(f"[ERROR] Email failed: {e}")

last_alert_time = 0

def generate_frames():
    global last_alert_time, heatmap_mode, last_frame, source_mode, video_cap
    while True:
        # Choose source
        if source_mode == "video" and video_cap is not None:
            with video_lock:
                ret, frame = video_cap.read()
                if not ret:
                    # Loop video
                    video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = video_cap.read()
                if not ret:
                    time.sleep(0.03)
                    continue
        else:
            with lock:
                ret, frame = cap.read()
            if not ret:
                time.sleep(0.03)
                continue

        frame, count, risk = process_frame(frame, heatmap_mode)
        last_frame = frame.copy()
        latest_stats["count"] = count
        latest_stats["risk"] = risk
        latest_stats["source"] = source_mode

        count_history.append({"time": datetime.now().strftime("%H:%M:%S"), "count": count})
        if len(count_history) > 60:
            count_history.pop(0)

        now = time.time()
        if risk == "HIGH RISK" and (now - last_alert_time > 60):
            snapshot_path = save_snapshot(frame)
            threading.Thread(target=send_alert_email, args=(count, risk, snapshot_path), daemon=True).start()
            log_alert(count, risk)
            last_alert_time = now

        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/stats')
def stats():
    return jsonify(latest_stats)

@app.route('/history')
def history():
    return jsonify(count_history[-30:])

@app.route('/toggle_heatmap')
def toggle_heatmap():
    global heatmap_mode
    heatmap_mode = not heatmap_mode
    return jsonify({"heatmap": heatmap_mode})

@app.route('/set_threshold', methods=['POST'])
def set_threshold():
    data = request.json
    thresholds["safe"] = int(data.get("safe", thresholds["safe"]))
    thresholds["moderate"] = int(data.get("moderate", thresholds["moderate"]))
    return jsonify({"status": "updated", "thresholds": thresholds})

@app.route('/upload_video', methods=['POST'])
def upload_video():
    global source_mode, video_cap
    if 'video' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    file = request.files['video']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_DIR, filename)
    file.save(filepath)
    with video_lock:
        if video_cap is not None:
            video_cap.release()
        video_cap = cv2.VideoCapture(filepath)
    source_mode = "video"
    return jsonify({"status": "success", "filename": filename})

@app.route('/switch_source', methods=['POST'])
def switch_source():
    global source_mode
    data = request.json
    source_mode = data.get("source", "webcam")
    return jsonify({"source": source_mode})

@app.route('/export_report')
def export_report():
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Alert Log"
        ws.merge_cells("A1:C1")
        ws["A1"] = "CrowdSense AI — Alert Report"
        ws["A1"].font = Font(bold=True, size=14, color="00D4FF")
        ws["A1"].fill = PatternFill("solid", fgColor="0D1117")
        ws["A1"].alignment = Alignment(horizontal="center")
        ws.append([])
        ws.append(["Timestamp", "People Count", "Risk Level"])
        for cell in ws[3]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1E2D3D")
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'r') as f:
                reader = csv.reader(f)
                next(reader)
                for row in reader:
                    ws.append(row)
        ws.column_dimensions['A'].width = 22
        ws.column_dimensions['B'].width = 16
        ws.column_dimensions['C'].width = 16
        report_path = "crowdsense_report.xlsx"
        wb.save(report_path)
        return send_file(report_path, as_attachment=True, download_name=f"crowdsense_report_{datetime.now().strftime('%Y%m%d')}.xlsx")
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=False, threaded=True, host='0.0.0.0', port=5000)
