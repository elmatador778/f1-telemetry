# F1 Telemetry Dashboard

Tableau de bord temps réel pour les simulations F1 (F1 2023/2024).
Affiche pneus, moteur, ERS, carburant et deltas de temps en direct.

## Architecture

```
f1-telemetry/
├── receiver/               ← C++ : réception UDP ultra-rapide
│   ├── udp_receiver.cpp    — écoute port 20777, publie via ZMQ
│   ├── f1_packets.h        — structures de paquets officielles F1
│   └── CMakeLists.txt
├── dashboard/              ← Python : parsing + interface Dash
│   ├── telemetry_parser.py — désérialisation des paquets binaires
│   ├── data_store.py       — store thread-safe (RGPD : 500 pts max)
│   ├── zmq_listener.py     — thread ZMQ → store
│   ├── app.py              — dashboard Dash (http://127.0.0.1:8050)
│   └── simulator.py        — données simulées pour dev/demo
├── tests/
│   └── test_parser.py
├── docs/
│   └── RGPD.md             — registre de traitements
└── requirements.txt
```

## Stack technique

| Couche | Technologie | Rôle |
|--------|-------------|------|
| Réception UDP | **C++17** + libzmq | Parsing paquets binaires à haute fréquence |
| Transport | **ZeroMQ** (loopback) | IPC C++ → Python sans latence |
| Parsing | **Python** + struct | Désérialisation protocole F1 officiel |
| Dashboard | **Dash** + Plotly | Interface web temps réel |
| Tests | **pytest** | Couverture parser + RGPD |

## Installation

### Prérequis
```bash
# macOS (Homebrew)
brew install cmake zeromq pkg-config

# Python
pip install -r requirements.txt
```

### Compiler le receiver C++
```bash
cd receiver
cmake -B build && cmake --build build
./build/f1_receiver
```

### Lancer le dashboard
```bash
cd dashboard
python app.py
# Ouvrir http://127.0.0.1:8050
```

### Mode demo (sans le jeu)
```bash
# Terminal 1
cd dashboard && python simulator.py

# Terminal 2
cd dashboard && python app.py
```

## Configuration du jeu F1

Dans F1 2023/2024 :
`Paramètres → Télémétrie UDP → Activé`
`IP : 127.0.0.1 · Port : 20777 · Format : 2023`

## Tests

```bash
pytest tests/ -v
```

## Conformité RGPD

Voir [docs/RGPD.md](docs/RGPD.md) — aucune donnée personnelle, traitement 100% local.
