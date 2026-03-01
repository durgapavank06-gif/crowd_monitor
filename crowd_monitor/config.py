"""
CrowdSense — Centralized Configuration

Single source of truth for all settings. Values are loaded from
environment variables (.env) with sensible defaults.
"""

import os
import logging
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Flask
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-fallback-key")

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "")
SENDER_PASSWORD = os.environ.get("SENDER_PASSWORD", "")
RECEIVER_EMAIL = os.environ.get("RECEIVER_EMAIL", "")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
LOG_FILE = "alert_log.csv"
SNAPSHOT_DIR = "snapshots"
UPLOAD_DIR = "uploads"
REPORT_FILE = "crowdsense_report.xlsx"

# ---------------------------------------------------------------------------
# Detection defaults
# ---------------------------------------------------------------------------
DEFAULT_THRESHOLDS = {"safe": 3, "moderate": 6}
CAMERA_INDEX = 0
JPEG_QUALITY = 80
ALERT_COOLDOWN_SECONDS = 60
MAX_HISTORY_LENGTH = 60
MIN_BOX_AREA_PX = 900          # reject detections smaller than ~30×30 px

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST = "0.0.0.0"
PORT = 5000

# ---------------------------------------------------------------------------
# Risk Analysis
# ---------------------------------------------------------------------------
# Factor weights (must sum to 1.0)
RISK_WEIGHT_DENSITY = 0.40
RISK_WEIGHT_SURGE   = 0.30
RISK_WEIGHT_CHAOS   = 0.30

# Density scoring — nearest-neighbor distance thresholds (pixels)
DENSITY_CLOSE_PX   = 50    # avg nn-distance at or below → score 1.0
DENSITY_FAR_PX     = 300   # avg nn-distance at or above → score 0.0
DENSITY_MIN_PEOPLE = 3     # fewer than this → density score 0

# Surge scoring
SURGE_WINDOW_FRAMES = 15   # sliding window length (frames)
SURGE_MAX_RATE      = 2.0  # people/frame increase that = score 1.0

# Flow chaos scoring
CHAOS_HIGH_VARIANCE  = 0.8  # circular variance at or above → score 1.0
CHAOS_MATCH_RADIUS_PX = 150 # max px to match centroids across frames

# Risk score → label thresholds
#   < safe  → SAFE
#   < mod   → MODERATE
#   < high  → HIGH
#   ≥ high  → CRITICAL
RISK_SCORE_THRESHOLDS = (0.25, 0.50, 0.75)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_LEVEL = logging.INFO


def setup_logging():
    """Configure the root logger for the application."""
    logging.basicConfig(format=LOG_FORMAT, level=LOG_LEVEL)
