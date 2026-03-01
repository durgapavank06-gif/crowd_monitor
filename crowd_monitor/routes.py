"""
CrowdSense — Route Handlers

All Flask route definitions.  Imports shared state from streaming.py
and delegates alerting to alerting.py / reporting to its own helpers.
"""

import os
import csv
import logging
from datetime import datetime

import cv2
from flask import (
    Blueprint, render_template, Response, jsonify, request, send_file,
)
from werkzeug.utils import secure_filename

import config
from streaming import (
    generate_frames, data_lock, latest_stats, count_history,
    video_lock, video_cap, source_mode, thresholds, heatmap_mode,
)

logger = logging.getLogger(__name__)

bp = Blueprint("main", __name__)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

@bp.route('/')
def index():
    return render_template('index.html')


# ---------------------------------------------------------------------------
# Live feed
# ---------------------------------------------------------------------------

@bp.route('/video_feed')
def video_feed():
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame',
    )


# ---------------------------------------------------------------------------
# JSON APIs
# ---------------------------------------------------------------------------

@bp.route('/stats')
def stats():
    with data_lock:
        return jsonify(dict(latest_stats))


@bp.route('/history')
def history():
    with data_lock:
        return jsonify(list(count_history[-30:]))


@bp.route('/toggle_heatmap')
def toggle_heatmap():
    import streaming
    with data_lock:
        streaming.heatmap_mode = not streaming.heatmap_mode
        return jsonify({"heatmap": streaming.heatmap_mode})


@bp.route('/set_threshold', methods=['POST'])
def set_threshold():
    data = request.json
    with data_lock:
        thresholds["safe"] = int(data.get("safe", thresholds["safe"]))
        thresholds["moderate"] = int(data.get("moderate", thresholds["moderate"]))
        return jsonify({"status": "updated", "thresholds": thresholds})


@bp.route('/upload_video', methods=['POST'])
def upload_video():
    import streaming
    if 'video' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    file = request.files['video']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    filename = secure_filename(file.filename)
    filepath = os.path.join(config.UPLOAD_DIR, filename)
    file.save(filepath)
    with video_lock:
        if streaming.video_cap is not None:
            streaming.video_cap.release()
        streaming.video_cap = cv2.VideoCapture(filepath)
    streaming.source_mode = "video"
    logger.info("Video uploaded: %s", filename)
    return jsonify({"status": "success", "filename": filename})


@bp.route('/switch_source', methods=['POST'])
def switch_source():
    import streaming
    data = request.json
    streaming.source_mode = data.get("source", "webcam")
    logger.info("Source switched to: %s", streaming.source_mode)
    return jsonify({"source": streaming.source_mode})


@bp.route('/export_report')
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
        if os.path.exists(config.LOG_FILE):
            with open(config.LOG_FILE, 'r') as f:
                reader = csv.reader(f)
                next(reader)
                for row in reader:
                    ws.append(row)
        ws.column_dimensions['A'].width = 22
        ws.column_dimensions['B'].width = 16
        ws.column_dimensions['C'].width = 16
        wb.save(config.REPORT_FILE)
        return send_file(
            config.REPORT_FILE,
            as_attachment=True,
            download_name=f"crowdsense_report_{datetime.now().strftime('%Y%m%d')}.xlsx",
        )
    except Exception as e:
        logger.error("Report export failed: %s", e)
        return jsonify({"error": str(e)}), 500
