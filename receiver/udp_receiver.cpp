// ============================================================
//  F1 Telemetry — UDP Receiver (C++)
//  Reçoit les paquets UDP du jeu F1 2023/2024 (port 20777)
//  et les publie vers le dashboard Python via ZeroMQ.
//
//  Conformité RGPD :
//    - Aucune donnée personnelle collectée
//    - Données purement techniques (vitesse, pneus, moteur)
//    - Stockage local uniquement (pas de cloud)
// ============================================================

#include <iostream>
#include <cstring>
#include <cstdint>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <unistd.h>
#include <zmq.h>
#include "f1_packets.h"

#define UDP_PORT     20777
#define ZMQ_ENDPOINT "tcp://127.0.0.1:5555"
#define BUFFER_SIZE  2048

int main() {
    // ── Socket UDP ───────────────────────────────────────────
    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock < 0) { perror("socket"); return 1; }

    sockaddr_in addr{};
    addr.sin_family      = AF_INET;
    addr.sin_port        = htons(UDP_PORT);
    addr.sin_addr.s_addr = INADDR_ANY;

    if (bind(sock, (sockaddr*)&addr, sizeof(addr)) < 0) {
        perror("bind"); close(sock); return 1;
    }

    // ── ZeroMQ publisher → Python dashboard ─────────────────
    void* zmq_ctx = zmq_ctx_new();
    void* pub     = zmq_socket(zmq_ctx, ZMQ_PUB);
    zmq_bind(pub, ZMQ_ENDPOINT);

    std::cout << "[F1-Telemetry] UDP listener on port " << UDP_PORT << std::endl;
    std::cout << "[F1-Telemetry] ZMQ publishing on "   << ZMQ_ENDPOINT << std::endl;

    uint8_t buffer[BUFFER_SIZE];

    while (true) {
        sockaddr_in sender{};
        socklen_t sender_len = sizeof(sender);
        ssize_t len = recvfrom(sock, buffer, BUFFER_SIZE, 0,
                               (sockaddr*)&sender, &sender_len);
        if (len < 0) continue;

        // Lire l'en-tête du paquet F1
        if (len < (ssize_t)sizeof(PacketHeader)) continue;
        PacketHeader* hdr = reinterpret_cast<PacketHeader*>(buffer);

        // Filtrer et republier uniquement les paquets utiles
        switch (hdr->packetId) {
            case PACKET_CAR_TELEMETRY:   // vitesse, gaz, frein, RPM, température
            case PACKET_CAR_STATUS:      // usure pneus, carburant, ERS
            case PACKET_LAP_DATA:        // delta temps, secteurs, position
            case PACKET_SESSION:         // météo, circuit, conditions
                zmq_send(pub, buffer, len, ZMQ_NOBLOCK);
                break;
            default:
                break; // Ignorer les paquets non pertinents
        }
    }

    zmq_close(pub);
    zmq_ctx_destroy(zmq_ctx);
    close(sock);
    return 0;
}
