"""
F1 Telemetry — ZMQ Listener (Python)
Reçoit les paquets depuis le receiver C++ et met à jour le store.
Tourne dans un thread daemon séparé.
"""

import threading
import zmq
import logging
from telemetry_parser import (
    parse_header, parse_car_telemetry, parse_car_status, parse_lap_data,
    PACKET_CAR_TELEMETRY, PACKET_CAR_STATUS, PACKET_LAP_DATA,
)
from data_store import store, TelemetrySnapshot

log = logging.getLogger(__name__)

ZMQ_ENDPOINT = "tcp://127.0.0.1:5555"

# Snapshot courant mutable entre les différents types de paquets
_current = TelemetrySnapshot()
_lock    = threading.Lock()


def _on_car_telemetry(data: bytes, car_idx: int):
    global _current
    t = parse_car_telemetry(data, car_idx)
    if not t:
        return
    with _lock:
        _current.speed_kmh         = t.speed
        _current.rpm               = t.engine_rpm
        _current.gear              = t.gear
        _current.throttle          = t.throttle
        _current.brake             = t.brake
        _current.drs               = t.drs
        _current.engine_temp       = t.engine_temp
        _current.tyre_pressure     = t.tyres_pressure
        _current.tyre_inner_temp   = t.tyres_inner_temp
        _current.tyre_surface_temp = t.tyres_surface_temp
        _current.brakes_temp       = t.brakes_temp


def _on_car_status(data: bytes, car_idx: int):
    global _current
    s = parse_car_status(data, car_idx)
    if not s:
        return
    with _lock:
        _current.fuel_kg          = s.fuel_in_tank
        _current.fuel_laps_left   = s.fuel_remaining_laps
        _current.ers_pct          = min(s.ers_store_energy / 4_000_000 * 100, 100)
        _current.ers_deploy_mode  = s.ers_deploy_mode
        _current.tyre_compound    = s.tyre_compound
        _current.tyres_age_laps   = s.tyres_age_laps


def _on_lap_data(data: bytes, car_idx: int):
    global _current
    lap = parse_lap_data(data, car_idx)
    if not lap:
        return
    with _lock:
        _current.lap_num         = lap.current_lap_num
        _current.last_lap_ms     = lap.last_lap_ms
        _current.current_lap_ms  = lap.current_lap_ms
        _current.sector          = lap.sector
        _current.sector1_ms      = lap.sector1_ms
        _current.sector2_ms      = lap.sector2_ms
        _current.delta_leader_ms = lap.delta_to_leader_ms
        _current.position        = lap.car_position
        _current.lap_invalid     = lap.lap_invalid
        # Publier un snapshot complet à chaque paquet lap (30Hz)
        import copy, time
        snap = copy.copy(_current)
        snap.timestamp = time.time()
    store.push(snap)


def _listen_loop():
    global _current
    ctx = zmq.Context()
    sub = ctx.socket(zmq.SUB)
    sub.connect(ZMQ_ENDPOINT)
    sub.setsockopt(zmq.SUBSCRIBE, b"")
    sub.setsockopt(zmq.RCVTIMEO, 100)
    log.info(f"ZMQ listener connected to {ZMQ_ENDPOINT}")

    while True:
        try:
            data = sub.recv()
        except zmq.Again:
            continue
        except Exception as e:
            log.error(f"ZMQ recv error: {e}")
            continue

        hdr = parse_header(data)
        if not hdr:
            continue

        if hdr.packet_id == PACKET_CAR_TELEMETRY:
            _on_car_telemetry(data, hdr.player_car_idx)
        elif hdr.packet_id == PACKET_CAR_STATUS:
            _on_car_status(data, hdr.player_car_idx)
        elif hdr.packet_id == PACKET_LAP_DATA:
            _on_lap_data(data, hdr.player_car_idx)


def start():
    """Démarre le listener ZMQ dans un thread daemon."""
    t = threading.Thread(target=_listen_loop, name="zmq-listener", daemon=True)
    t.start()
    return t
