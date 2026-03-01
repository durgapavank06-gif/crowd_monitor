"""
CrowdSense — Multi-Factor Stampede Risk Analyzer

Combines three rule-based signals into a single risk level:

1. DENSITY  — How tightly packed are people?
   Metric: average nearest-neighbor distance between centroids.
   Lower distance → higher packing → higher score (0-1).

2. SURGE   — Is the crowd size growing rapidly?
   Metric: rate of change of person count over a sliding window.
   Faster increase → higher score (0-1).

3. FLOW CHAOS — Are people moving erratically?
   Metric: variance in frame-to-frame centroid displacement directions.
   High directional variance → more chaotic → higher score (0-1).
   Uses simple nearest-centroid matching (no persistent IDs).

Final risk = weighted sum of the three scores.

Risk Levels
-----------
| Score Range | Level    |
|-------------|----------|
| 0.00 – 0.25 | SAFE     |
| 0.25 – 0.50 | MODERATE |
| 0.50 – 0.75 | HIGH     |
| 0.75 – 1.00 | CRITICAL |
"""

import math
import logging
from collections import deque

import config

logger = logging.getLogger(__name__)


# ╔═══════════════════════════════════════════════════════════════════════════╗
# ║  CONFIGURATION                                                          ║
# ╚═══════════════════════════════════════════════════════════════════════════╝

# Weights for combining factor scores (must sum to 1.0)
W_DENSITY = config.RISK_WEIGHT_DENSITY       # 0.40
W_SURGE   = config.RISK_WEIGHT_SURGE         # 0.30
W_CHAOS   = config.RISK_WEIGHT_CHAOS         # 0.30

# Density scoring
DENSITY_CLOSE_PX   = config.DENSITY_CLOSE_PX     # px distance = score 1.0
DENSITY_FAR_PX     = config.DENSITY_FAR_PX        # px distance = score 0.0
DENSITY_MIN_PEOPLE = config.DENSITY_MIN_PEOPLE    # need at least N people

# Surge scoring
SURGE_WINDOW       = config.SURGE_WINDOW_FRAMES   # sliding window size
SURGE_MAX_RATE     = config.SURGE_MAX_RATE         # people/frame for score 1.0

# Flow chaos scoring
CHAOS_HIGH_VAR     = config.CHAOS_HIGH_VARIANCE    # radians² for score 1.0
CHAOS_MATCH_RADIUS = config.CHAOS_MATCH_RADIUS_PX  # max px to pair centroids

# Risk thresholds
RISK_THRESHOLDS = config.RISK_SCORE_THRESHOLDS  # (safe, moderate, high)


# ╔═══════════════════════════════════════════════════════════════════════════╗
# ║  ANALYZER STATE                                                         ║
# ╚═══════════════════════════════════════════════════════════════════════════╝

class RiskAnalyzer:
    """Stateful analyzer that accumulates frame-over-frame context."""

    def __init__(self):
        self._prev_centers = []            # centroids from previous frame
        self._count_window = deque(maxlen=SURGE_WINDOW)  # recent counts

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(self, centers, person_count, frame_shape):
        """
        Compute a multi-factor risk assessment.

        Parameters
        ----------
        centers : list[(cx, cy)]
            Bounding-box centroids for all detected persons.
        person_count : int
            Total detected persons.
        frame_shape : tuple (h, w, ...)
            Shape of the current video frame.

        Returns
        -------
        dict with keys:
            risk       – "SAFE" | "MODERATE" | "HIGH" | "CRITICAL"
            risk_score – float 0..1
            density    – float 0..1
            surge      – float 0..1
            chaos      – float 0..1
            risk_color – (B, G, R) tuple for OpenCV rendering
        """
        # 1. Density
        density_score = self._density_score(centers, person_count)

        # 2. Surge
        self._count_window.append(person_count)
        surge_score = self._surge_score()

        # 3. Flow chaos
        chaos_score = self._chaos_score(centers)
        self._prev_centers = list(centers)

        # 4. Combine
        risk_score = (
            W_DENSITY * density_score
            + W_SURGE * surge_score
            + W_CHAOS * chaos_score
        )
        risk_score = min(max(risk_score, 0.0), 1.0)

        risk_label = self._label_from_score(risk_score)
        risk_color = self._color_from_label(risk_label)

        return {
            "risk": risk_label,
            "risk_score": round(risk_score, 3),
            "density": round(density_score, 3),
            "surge": round(surge_score, 3),
            "chaos": round(chaos_score, 3),
            "risk_color": risk_color,
        }

    # ------------------------------------------------------------------
    # Factor 1 — Density (average nearest-neighbor distance)
    # ------------------------------------------------------------------

    def _density_score(self, centers, count):
        """
        Score 0..1 based on how close people are to each other.

        Algorithm:
          - For each centroid, find the distance to its nearest neighbor.
          - Average all nearest-neighbor distances.
          - Map that average to [0, 1] using linear interpolation:
            avg_nn ≤ DENSITY_CLOSE_PX  →  1.0  (very packed)
            avg_nn ≥ DENSITY_FAR_PX    →  0.0  (well spread out)

        If fewer than DENSITY_MIN_PEOPLE are detected, returns 0.
        """
        if count < DENSITY_MIN_PEOPLE or len(centers) < 2:
            return 0.0

        nn_distances = []
        for i, (cx1, cy1) in enumerate(centers):
            min_dist = float('inf')
            for j, (cx2, cy2) in enumerate(centers):
                if i == j:
                    continue
                d = math.hypot(cx2 - cx1, cy2 - cy1)
                if d < min_dist:
                    min_dist = d
            nn_distances.append(min_dist)

        avg_nn = sum(nn_distances) / len(nn_distances)

        # Linear map: close→1, far→0
        if avg_nn <= DENSITY_CLOSE_PX:
            return 1.0
        if avg_nn >= DENSITY_FAR_PX:
            return 0.0
        return 1.0 - (avg_nn - DENSITY_CLOSE_PX) / (DENSITY_FAR_PX - DENSITY_CLOSE_PX)

    # ------------------------------------------------------------------
    # Factor 2 — Surge (count rate-of-change)
    # ------------------------------------------------------------------

    def _surge_score(self):
        """
        Score 0..1 based on how fast the crowd is growing.

        Algorithm:
          - surge_rate = (newest_count − oldest_count) / window_size
          - Clamp to [0, SURGE_MAX_RATE]  (only care about increases)
          - Normalize to [0, 1]
        """
        window = self._count_window
        if len(window) < 2:
            return 0.0

        rate = (window[-1] - window[0]) / len(window)
        if rate <= 0:
            return 0.0
        return min(rate / SURGE_MAX_RATE, 1.0)

    # ------------------------------------------------------------------
    # Factor 3 — Flow Chaos (directional variance of movement)
    # ------------------------------------------------------------------

    def _chaos_score(self, centers):
        """
        Score 0..1 based on how chaotic the crowd movement is.

        Algorithm (no persistent tracking):
          - Greedily match each current centroid to the nearest
            previous-frame centroid within CHAOS_MATCH_RADIUS.
          - For each matched pair, compute the displacement angle.
          - Compute the circular variance of all angles:
              circular_var = 1 − |mean(unit_vectors)|
            Range: 0 (all same direction) to 1 (perfectly scattered).
          - Map to [0, 1] using CHAOS_HIGH_VAR as the ceiling.

        Falls back to 0 when there are fewer than 2 matched pairs.
        """
        if not self._prev_centers or len(centers) < 2:
            return 0.0

        # Greedy nearest-neighbor matching
        used = set()
        angles = []
        for (cx, cy) in centers:
            best_idx = -1
            best_dist = float('inf')
            for j, (px, py) in enumerate(self._prev_centers):
                if j in used:
                    continue
                d = math.hypot(cx - px, cy - py)
                if d < best_dist:
                    best_dist = d
                    best_idx = j
            if best_idx >= 0 and best_dist <= CHAOS_MATCH_RADIUS and best_dist > 1:
                used.add(best_idx)
                px, py = self._prev_centers[best_idx]
                angle = math.atan2(cy - py, cx - px)
                angles.append(angle)

        if len(angles) < 2:
            return 0.0

        # Circular variance:  1 − R̄  where R̄ = |mean of unit vectors|
        sum_cos = sum(math.cos(a) for a in angles)
        sum_sin = sum(math.sin(a) for a in angles)
        r_bar = math.hypot(sum_cos, sum_sin) / len(angles)
        circular_var = 1.0 - r_bar   # 0 = uniform direction, 1 = max chaos

        return min(circular_var / CHAOS_HIGH_VAR, 1.0)

    # ------------------------------------------------------------------
    # Risk level mapping
    # ------------------------------------------------------------------

    @staticmethod
    def _label_from_score(score):
        safe_t, mod_t, high_t = RISK_THRESHOLDS
        if score < safe_t:
            return "SAFE"
        elif score < mod_t:
            return "MODERATE"
        elif score < high_t:
            return "HIGH"
        else:
            return "CRITICAL"

    @staticmethod
    def _color_from_label(label):
        """Return a BGR color tuple for OpenCV."""
        return {
            "SAFE":     (94, 197, 34),     # green
            "MODERATE": (8, 179, 234),      # amber
            "HIGH":     (68, 68, 239),      # red-orange
            "CRITICAL": (0, 0, 255),        # pure red
        }.get(label, (255, 255, 255))
