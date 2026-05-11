// ============================================================
//  F1 Telemetry — Packet Structures (C++)
//  Conforme au protocole UDP officiel F1 2023/2024
//  Source : https://answers.ea.com/t5/General-Discussion/F1-23-UDP-Specification/td-p/12632888
// ============================================================
#pragma once
#include <cstdint>

// ── IDs de paquets ───────────────────────────────────────────
enum PacketID : uint8_t {
    PACKET_MOTION         = 0,
    PACKET_SESSION        = 1,
    PACKET_LAP_DATA       = 2,
    PACKET_EVENT          = 3,
    PACKET_PARTICIPANTS   = 4,
    PACKET_CAR_SETUPS     = 5,
    PACKET_CAR_TELEMETRY  = 6,
    PACKET_CAR_STATUS     = 7,
    PACKET_FINAL_CLASS    = 8,
    PACKET_CAR_DAMAGE     = 10,
    PACKET_SESSION_HIST   = 11,
};

#pragma pack(push, 1)

// ── En-tête commune à tous les paquets ──────────────────────
struct PacketHeader {
    uint16_t packetFormat;      // ex: 2023
    uint8_t  gameYear;
    uint8_t  gameMajorVersion;
    uint8_t  gameMinorVersion;
    uint8_t  packetVersion;
    uint8_t  packetId;          // voir PacketID
    uint64_t sessionUID;
    float    sessionTime;
    uint32_t frameIdentifier;
    uint8_t  playerCarIndex;
    uint8_t  secondaryPlayerCarIndex;
};

// ── Télémétrie voiture (PACKET_CAR_TELEMETRY) ───────────────
struct CarTelemetryData {
    uint16_t speed;                     // km/h
    float    throttle;                  // 0.0 - 1.0
    float    steer;                     // -1.0 (gauche) à 1.0 (droite)
    float    brake;                     // 0.0 - 1.0
    uint8_t  clutch;                    // 0 - 100
    int8_t   gear;                      // -1=R, 0=N, 1-8
    uint16_t engineRPM;
    uint8_t  drs;                       // 0=off, 1=on
    uint8_t  revLightsPercent;
    uint16_t revLightsBitValue;
    uint16_t brakesTemperature[4];      // RL, RR, FL, FR (°C)
    uint8_t  tyresSurfaceTemperature[4];
    uint8_t  tyresInnerTemperature[4];
    uint16_t engineTemperature;
    float    tyresPressure[4];          // PSI — RL, RR, FL, FR
    uint8_t  surfaceType[4];
};

struct PacketCarTelemetryData {
    PacketHeader      header;
    CarTelemetryData  carTelemetryData[22];
    uint8_t           mfdPanelIndex;
    uint8_t           mfdPanelIndexSecondaryPlayer;
    int8_t            suggestedGear;
};

// ── Statut voiture (PACKET_CAR_STATUS) ──────────────────────
struct CarStatusData {
    uint8_t  tractionControl;           // 0=off, 1=medium, 2=full
    uint8_t  antiLockBrakes;
    uint8_t  fuelMix;
    uint8_t  frontBrakeBias;            // %
    uint8_t  pitLimiterStatus;
    float    fuelInTank;                // kg
    float    fuelCapacity;
    float    fuelRemainingLaps;
    uint16_t maxRPM;
    uint16_t idleRPM;
    uint8_t  maxGears;
    uint8_t  drsAllowed;
    uint16_t drsActivationDistance;
    uint8_t  actualTyreCompound;
    uint8_t  visualTyreCompound;
    uint8_t  tyresAgeLaps;
    int8_t   vehicleFiaFlags;
    float    enginePowerICE;
    float    enginePowerMGUK;
    float    ersStoreEnergy;
    uint8_t  ersDeployMode;
    float    ersHarvestedThisLapMGUK;
    float    ersHarvestedThisLapMGUH;
    float    ersDeployedThisLap;
    uint8_t  networkPaused;
};

struct PacketCarStatusData {
    PacketHeader   header;
    CarStatusData  carStatusData[22];
};

// ── Données de tour (PACKET_LAP_DATA) ───────────────────────
struct LapData {
    uint32_t lastLapTimeInMS;
    uint32_t currentLapTimeInMS;
    uint16_t sector1TimeInMS;
    uint8_t  sector1TimeMinutes;
    uint16_t sector2TimeInMS;
    uint8_t  sector2TimeMinutes;
    uint16_t deltaToCarInFrontInMS;
    uint16_t deltaToRaceLeaderInMS;
    float    lapDistance;               // m
    float    totalDistance;
    float    safetyCarDelta;
    uint8_t  carPosition;
    uint8_t  currentLapNum;
    uint8_t  pitStatus;
    uint8_t  numPitStops;
    uint8_t  sector;
    uint8_t  currentLapInvalid;
    uint8_t  penalties;
    uint8_t  totalWarnings;
    uint8_t  cornerCuttingWarnings;
    uint8_t  numUnservedDriveThroughPens;
    uint8_t  numUnservedStopGoPens;
    uint8_t  gridPosition;
    uint8_t  driverStatus;
    uint8_t  resultStatus;
    uint8_t  pitLaneTimerActive;
    uint16_t pitLaneTimeInLaneInMS;
    uint16_t pitStopTimerInMS;
    uint8_t  pitStopShouldServePen;
};

struct PacketLapData {
    PacketHeader header;
    LapData      lapData[22];
    uint8_t      timeTrialPBCarIdx;
    uint8_t      timeTrialRivalCarIdx;
};

#pragma pack(pop)
