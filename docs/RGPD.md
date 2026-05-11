# Conformité RGPD — F1 Telemetry Dashboard

## Article 5 RGPD — Principes appliqués

| Principe | Mesure technique |
|----------|-----------------|
| **Minimisation des données** | Seules les données techniques de course sont traitées (vitesse, RPM, températures). Aucun nom, email ou identifiant joueur. |
| **Limitation de la conservation** | Historique limité à 500 points (~17s) en mémoire RAM. Aucune persistance disque par défaut. |
| **Intégrité & confidentialité** | Toutes les données restent sur la machine locale. Aucune transmission réseau externe. ZMQ sur loopback uniquement (`127.0.0.1`). |
| **Transparence** | Page `/privacy` accessible depuis le dashboard. Notice en pied de page. |

## Mesures techniques détaillées

### Pseudonymisation (Art. 25)
- Le `sessionUID` (64 bits) du protocole F1 est tronqué à 32 bits dans `telemetry_parser.py`
- Résultat : non-réidentifiable même si les logs étaient partagés

### Droit à l'effacement (Art. 17)
- Bouton **"Effacer les données"** dans le dashboard
- Appelle `TelemetryStore.clear()` → suppression immédiate de tout l'historique RAM

### Privacy by Design (Art. 25)
- Pas de cookies
- Pas de connexion externe (CDN, analytics, tracking)
- Serveur Dash bound sur `127.0.0.1` uniquement (pas d'exposition réseau)
- Aucun log vers fichier (sauf activation explicite)

### Données hors scope RGPD
Les données de télémétrie pure (pression pneus, RPM, throttle) ne constituent pas
des données personnelles au sens de l'Art. 4(1) RGPD car elles ne permettent pas
d'identifier une personne physique.

## Registre des traitements (Art. 30)

| Champ | Valeur |
|-------|--------|
| Responsable du traitement | Utilisateur local |
| Finalité | Visualisation technique de performance course |
| Base légale | Intérêt légitime (Art. 6(1)(f)) |
| Données traitées | Télémétrie technique (non-personnelle) |
| Destinataires | Aucun (traitement local) |
| Transferts hors UE | Aucun |
| Durée de conservation | Session RAM uniquement (~17s glissantes) |
