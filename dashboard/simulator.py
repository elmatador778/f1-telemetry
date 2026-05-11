"""
F1 Telemetry — Simulateur de données (développement / demo)
Génère des données réalistes sans avoir le jeu F1.
Lancer à la place du receiver C++ pour tester le dashboard.

Usage : python simulator.py
"""

import zmq
import struct
import time
import math
import random

ZMQ_ENDPOINT = "tcp://127.0.0.1:5555"
PACKET_CAR_TELEMETRY = 6
PACKET_CAR_STATUS    = 7
PACKET_LAP_DATA      = 2

def _header(packet_id: int, player_idx: int = 0) -> bytes:
    return struct.pack(
        "<HBBBBBQfIBB",
        2023, 23, 1, 0, 1, packet_id,
        0xDEADBEEF,          # sessionUID anonyme
        time.time() % 3600,
        0, player_idx, 255,
    )

def _car_telemetry(speed, rpm, throttle, brake, gear, drs,
                   tyre_pressures, tyre_temps_inner, tyre_temps_surface,
                   brake_temps, engine_temp) -> bytes:
    hdr  = _header(PACKET_CAR_TELEMETRY)
    data = struct.pack(
        "<Hfffb bH BB H4H4B4BH4fB",
        speed, throttle, 0.0, brake, 0, gear, rpm, int(drs),
        int(min(rpm / 15000 * 100, 100)), 0,
        *brake_temps,
        *tyre_temps_surface,
        *tyre_temps_inner,
        engine_temp,
        *tyre_pressures,
        0, 0, 0, 0,
    )
    # Padding pour 22 voitures
    pad = bytes(len(data) * 21 + 3)
    return hdr + data + pad

def _car_status(fuel_kg, fuel_laps, ers_energy, tyre_compound=18, age_laps=5) -> bytes:
    hdr  = _header(PACKET_CAR_STATUS)
    data = struct.pack(
        "<5BfffffHHBBHBBBbffffBffB",
        1, 0, 0, 58,  0,
        fuel_kg, 100.0, fuel_laps, 0.0,
        15000, 3000, 8, 0, 0,
        tyre_compound, tyre_compound, age_laps,
        0, 0.0, 0.0, 0.0, 0.0,
        2,
        ers_energy, 0.0, 0,
    )
    pad = bytes(len(data) * 21)
    return hdr + data + pad

def _lap_data(lap_num, current_ms, last_ms, s1_ms, s2_ms, pos, distance) -> bytes:
    hdr  = _header(PACKET_LAP_DATA)
    data = struct.pack(
        "<IIHBHBHHffflBBBBBBBBBBBBBBBHHB",
        last_ms, current_ms,
        s1_ms, 0, s2_ms, 0,
        0, max(0, current_ms - last_ms),
        distance, distance * lap_num,
        0.0, 0.0,
        pos, lap_num, 0, 0,
        0, 0, 0, 0, 0, 0, 0,
        1, 1, 2,
        0, 0, 0,
    )
    pad = bytes(len(data) * 21 + 2)
    return hdr + data + pad


def main():
    ctx = zmq.Context()
    pub = ctx.socket(zmq.PUB)
    pub.bind(ZMQ_ENDPOINT)
    time.sleep(0.3)
    print(f"[Simulator] Publishing on {ZMQ_ENDPOINT}")

    t         = 0.0
    lap_num   = 1
    lap_start = time.time()
    last_lap  = 0
    s1_ms     = 0
    s2_ms     = 0
    circuit_len = 5000.0  # m

    while True:
        t     += 0.033
        now    = time.time()
        lap_ms = int((now - lap_start) * 1000)

        # Simulation réaliste d'un tour (accélération, freinage, virages)
        phase   = (t % 30) / 30                  # 0..1 sur 30s
        speed   = int(80 + 200 * abs(math.sin(phase * math.pi * 2)) +
                      random.gauss(0, 3))
        speed   = max(40, min(340, speed))
        rpm     = int(8000 + (speed / 340) * 7000 + random.gauss(0, 100))
        gear    = max(1, min(8, speed // 45))
        throttle= max(0.0, min(1.0, 0.4 + 0.6 * abs(math.sin(phase * math.pi * 2))
                               + random.gauss(0, 0.02)))
        brake   = max(0.0, min(1.0, 0.5 * max(0, math.cos(phase * math.pi * 4))
                               + random.gauss(0, 0.01)))
        if throttle > 0.3: brake = max(0.0, brake - 0.3)
        drs     = speed > 270 and brake < 0.05

        tyre_base_temp = 85 + (speed / 340) * 30
        tyre_temps_inner   = tuple(int(tyre_base_temp + random.gauss(0, 3)) for _ in range(4))
        tyre_temps_surface = tuple(int(t - 10 + random.gauss(0, 2)) for t in tyre_temps_inner)
        tyre_pressures     = tuple(round(23.5 + random.gauss(0, 0.2), 1) for _ in range(4))
        brake_temps        = tuple(int(200 + brake * 600 + random.gauss(0, 10)) for _ in range(4))
        engine_temp        = int(105 + random.gauss(0, 2))

        fuel_kg    = max(0.0, 110.0 - (t / 5400) * 110)
        fuel_laps  = max(0.0, fuel_kg / 2.2)
        ers_energy = abs(math.sin(t * 0.1)) * 4_000_000

        distance = (lap_ms / 1000) * (speed / 3.6)
        if distance > circuit_len:
            last_lap  = lap_ms
            lap_num  += 1
            lap_start = now
            s1_ms     = int(last_lap * 0.38 + random.gauss(0, 200))
            s2_ms     = int(last_lap * 0.33 + random.gauss(0, 200))

        pub.send(_car_telemetry(speed, rpm, throttle, brake, gear, drs,
                                tyre_pressures, tyre_temps_inner, tyre_temps_surface,
                                brake_temps, engine_temp))
        pub.send(_car_status(fuel_kg, fuel_laps, ers_energy))
        pub.send(_lap_data(lap_num, lap_ms, last_lap, s1_ms, s2_ms, 1, distance))

        time.sleep(0.033)  # ~30Hz


if __name__ == "__main__":
    main()
