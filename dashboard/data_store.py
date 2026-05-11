"""
F1 Telemetry — Data Store (Python)
Stockage en mémoire des données de télémétrie pour le dashboard.
Utilise des deques pour limiter l'historique (pas de fuite mémoire).

Conformité RGPD :
  - Aucune donnée personnelle (pas de nom, pas d'ID joueur)
  - Rétention mémoire limitée à MAX_HISTORY points
  - Aucune persistance disque sans consentement explicite
  - Méthode clear() disponible pour le droit à l'effacement
"""

import threading
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Optional
import time

MAX_HISTORY = 500  # ~17s à 30Hz


@dataclass
class TelemetrySnapshot:
    """Un instant de télémétrie — zéro donnée personnelle."""
    timestamp:        float = field(default_factory=time.time)
    # Vitesse & moteur
    speed_kmh:        int   = 0
    rpm:              int   = 0
    gear:             int   = 0
    throttle:         float = 0.0
    brake:            float = 0.0
    drs:              bool  = False
    engine_temp:      int   = 0
    # Pneus — ordre : RL, RR, FL, FR
    tyre_pressure:    tuple = (0.0, 0.0, 0.0, 0.0)   # PSI
    tyre_inner_temp:  tuple = (0, 0, 0, 0)            # °C
    tyre_surface_temp:tuple = (0, 0, 0, 0)            # °C
    brakes_temp:      tuple = (0, 0, 0, 0)            # °C
    tyre_compound:    int   = 16                       # 16=C5..20=C1,7=Inter,8=Wet
    tyres_age_laps:   int   = 0
    # Carburant & ERS
    fuel_kg:          float = 0.0
    fuel_laps_left:   float = 0.0
    ers_pct:          float = 0.0                      # 0-100%
    ers_deploy_mode:  int   = 0
    # Tour
    lap_num:          int   = 0
    last_lap_ms:      int   = 0
    current_lap_ms:   int   = 0
    sector:           int   = 0
    sector1_ms:       int   = 0
    sector2_ms:       int   = 0
    delta_leader_ms:  int   = 0
    position:         int   = 0
    lap_invalid:      bool  = False


class TelemetryStore:
    """Thread-safe store pour les snapshots de télémétrie."""

    def __init__(self):
        self._lock    = threading.Lock()
        self._history: Deque[TelemetrySnapshot] = deque(maxlen=MAX_HISTORY)
        self._latest: Optional[TelemetrySnapshot] = None

    def push(self, snap: TelemetrySnapshot):
        with self._lock:
            self._history.append(snap)
            self._latest = snap

    def latest(self) -> Optional[TelemetrySnapshot]:
        with self._lock:
            return self._latest

    def history(self) -> list:
        with self._lock:
            return list(self._history)

    def clear(self):
        """Droit à l'effacement RGPD — supprime tout l'historique."""
        with self._lock:
            self._history.clear()
            self._latest = None

    def speed_history(self) -> list:
        with self._lock:
            return [s.speed_kmh for s in self._history]

    def rpm_history(self) -> list:
        with self._lock:
            return [s.rpm for s in self._history]

    def throttle_brake_history(self) -> tuple:
        with self._lock:
            t = [s.throttle for s in self._history]
            b = [s.brake    for s in self._history]
            return t, b

    def tyre_temp_history(self) -> dict:
        with self._lock:
            return {
                "RL": [s.tyre_inner_temp[0] for s in self._history],
                "RR": [s.tyre_inner_temp[1] for s in self._history],
                "FL": [s.tyre_inner_temp[2] for s in self._history],
                "FR": [s.tyre_inner_temp[3] for s in self._history],
            }


# Singleton partagé entre le receiver ZMQ et le dashboard Dash
store = TelemetryStore()
