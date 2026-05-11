"""
F1 Telemetry — Parser de paquets UDP (Python)
Reçoit les paquets depuis le receiver C++ via ZeroMQ
et les désérialise en dataclasses Python.

Conformité RGPD :
  - Aucun identifiant personnel stocké
  - sessionUID tronqué à 32 bits (non-réidentifiable)
  - Logs sans données joueur
"""

import struct
from dataclasses import dataclass, field
from typing import Tuple, Optional

# ── Types de paquets ─────────────────────────────────────────
PACKET_MOTION        = 0
PACKET_SESSION       = 1
PACKET_LAP_DATA      = 2
PACKET_CAR_TELEMETRY = 6
PACKET_CAR_STATUS    = 7

# ── En-tête (24 octets) ──────────────────────────────────────
HEADER_FMT  = "<HBBBBBQfIBB"
HEADER_SIZE = struct.calcsize(HEADER_FMT)  # 24

@dataclass
class PacketHeader:
    packet_format:   int
    game_year:       int
    major_version:   int
    minor_version:   int
    packet_version:  int
    packet_id:       int
    session_uid:     int   # tronqué RGPD : on garde seulement les 32 bits bas
    session_time:    float
    frame_id:        int
    player_car_idx:  int
    secondary_idx:   int

def parse_header(data: bytes) -> Optional[PacketHeader]:
    if len(data) < HEADER_SIZE:
        return None
    fields = struct.unpack_from(HEADER_FMT, data, 0)
    return PacketHeader(
        packet_format  = fields[0],
        game_year      = fields[1],
        major_version  = fields[2],
        minor_version  = fields[3],
        packet_version = fields[4],
        packet_id      = fields[5],
        session_uid    = fields[6] & 0xFFFFFFFF,  # RGPD: troncature
        session_time   = fields[7],
        frame_id       = fields[8],
        player_car_idx = fields[9],
        secondary_idx  = fields[10],
    )

# ── Télémétrie voiture ───────────────────────────────────────
CAR_TELEM_FMT  = "<Hfffb bH BB H4H4B4BH4fB"
CAR_TELEM_SIZE = struct.calcsize("<Hfffb bH BB H4H4B4BH4fB")

@dataclass
class CarTelemetry:
    speed:                    int          # km/h
    throttle:                 float        # 0.0-1.0
    steer:                    float        # -1.0 à 1.0
    brake:                    float        # 0.0-1.0
    clutch:                   int          # 0-100
    gear:                     int          # -1=R, 0=N, 1-8
    engine_rpm:               int
    drs:                      bool
    rev_lights_pct:           int
    rev_lights_bit:           int
    brakes_temp:              Tuple[int,int,int,int]   # RL,RR,FL,FR °C
    tyres_surface_temp:       Tuple[int,int,int,int]
    tyres_inner_temp:         Tuple[int,int,int,int]
    engine_temp:              int          # °C
    tyres_pressure:           Tuple[float,float,float,float]  # PSI
    surface_type:             Tuple[int,int,int,int]

def parse_car_telemetry(data: bytes, car_idx: int) -> Optional[CarTelemetry]:
    offset = HEADER_SIZE + car_idx * CAR_TELEM_SIZE
    if len(data) < offset + CAR_TELEM_SIZE:
        return None
    f = struct.unpack_from("<Hfffb bH BB H4H4B4BH4fB", data, offset)
    return CarTelemetry(
        speed              = f[0],
        throttle           = f[1],
        steer              = f[2],
        brake              = f[3],
        clutch             = f[4],
        gear               = f[5],
        engine_rpm         = f[6],
        drs                = bool(f[7]),
        rev_lights_pct     = f[8],
        rev_lights_bit     = f[9],
        brakes_temp        = (f[10], f[11], f[12], f[13]),
        tyres_surface_temp = (f[14], f[15], f[16], f[17]),
        tyres_inner_temp   = (f[18], f[19], f[20], f[21]),
        engine_temp        = f[22],
        tyres_pressure     = (f[23], f[24], f[25], f[26]),
        surface_type       = (f[27], f[28], f[29], f[30]),
    )

# ── Statut voiture ───────────────────────────────────────────
CAR_STATUS_FMT  = "<5BfffffHHBBHBBBbffffBffB"
CAR_STATUS_SIZE = struct.calcsize(CAR_STATUS_FMT)

@dataclass
class CarStatus:
    traction_control:    int
    abs:                 bool
    fuel_mix:            int
    front_brake_bias:    int    # %
    fuel_in_tank:        float  # kg
    fuel_remaining_laps: float
    ers_store_energy:    float  # J
    ers_deploy_mode:     int
    tyre_compound:       int    # 16=C5...20=C1, 7=Inter, 8=Wet
    tyre_visual:         int
    tyres_age_laps:      int
    engine_power_ice:    float  # W
    engine_power_mguk:   float  # W

def parse_car_status(data: bytes, car_idx: int) -> Optional[CarStatus]:
    offset = HEADER_SIZE + car_idx * CAR_STATUS_SIZE
    if len(data) < offset + CAR_STATUS_SIZE:
        return None
    f = struct.unpack_from(CAR_STATUS_FMT, data, offset)
    return CarStatus(
        traction_control    = f[0],
        abs                 = bool(f[1]),
        fuel_mix            = f[2],
        front_brake_bias    = f[3],
        fuel_in_tank        = f[5],
        fuel_remaining_laps = f[7],
        ers_store_energy    = f[17],
        ers_deploy_mode     = f[18],
        tyre_compound       = f[19],
        tyre_visual         = f[20],
        tyres_age_laps      = f[21],
        engine_power_ice    = f[22],
        engine_power_mguk   = f[23],
    )

# ── Données de tour ──────────────────────────────────────────
LAP_FMT  = "<IIHBHBHHffflBBBBBBBBBBBBBBBHHB"
LAP_SIZE = struct.calcsize(LAP_FMT)

@dataclass
class LapData:
    last_lap_ms:       int
    current_lap_ms:    int
    sector1_ms:        int
    sector2_ms:        int
    delta_to_leader_ms:int
    lap_distance:      float   # m
    car_position:      int
    current_lap_num:   int
    sector:            int     # 0,1,2
    lap_invalid:       bool
    penalties_sec:     int

def parse_lap_data(data: bytes, car_idx: int) -> Optional[LapData]:
    offset = HEADER_SIZE + car_idx * LAP_SIZE
    if len(data) < offset + LAP_SIZE:
        return None
    f = struct.unpack_from(LAP_FMT, data, offset)
    return LapData(
        last_lap_ms        = f[0],
        current_lap_ms     = f[1],
        sector1_ms         = f[2],
        sector2_ms         = f[4],
        delta_to_leader_ms = f[7],
        lap_distance       = f[8],
        car_position       = f[12],
        current_lap_num    = f[13],
        sector             = f[15],
        lap_invalid        = bool(f[16]),
        penalties_sec      = f[17],
    )

def ms_to_str(ms: int) -> str:
    """Convertit des millisecondes en 'm:ss.mmm'."""
    if ms == 0:
        return "--:--.---"
    minutes = ms // 60000
    seconds = (ms % 60000) // 1000
    millis  = ms % 1000
    return f"{minutes}:{seconds:02d}.{millis:03d}"
