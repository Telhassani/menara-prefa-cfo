# Menara Préfa Global — Cockpit Exécutif DAF (MVP Phase 2)

Application web full-stack de pilotage financier (**CGNC v2 Maroc**, **Loi de Finances 50-25**, **Loi 69-21**, **CNSS Damancom**, **SIMPL-TVA**) dédiée à l'entité unique **Menara Préfa Global** (Marrakech, ≈700 MDH/an).

## Architecture

- **Backend (`backend/`)** : Python 3.12 + **FastAPI** + **SQLite** (mode WAL, persistance complète).
  - [`backend/engine.py`](file:///home/antigravity/menara-prefa-cfo/backend/engine.py) : moteur 60 mois (`2024R–2028P`), CPC, Bilan dynamique câblé sur `DSO/DIO/DPO` (`Actif − Passif = 0.00 DH`), ESG, TFR (`FR − BFG − TN = 0.00 DH`), Module IS/CSS (seuil 100 MDH `20%/35%`), Paie/CNSS/IR 2026, TVA, 20 Ratios, Trésorerie directe `13S` + 5 Stress Tests et 88 Contrôles.
  - [`backend/db.py`](file:///home/antigravity/menara-prefa-cfo/backend/db.py) : schéma SQLite (11 tables), authentification/RBAC (`DAF`, `TRESORIER`, `COMPTABLE`, `LECTURE`), piste d'audit immuable (`audit_logs`) et données de référence Menara Préfa Global.
  - [`backend/importers.py`](file:///home/antigravity/menara-prefa-cfo/backend/importers.py) : importateurs réels `.csv` (auto-détection 2 signaux Classes 6–7 + mapping CGNC), `.xlsx` (lecture directe de `Modele-Marocain-CGNC-v2.xlsx` — 30 onglets et formules `Pilotes`) et `.pdf`.
  - [`backend/exporters.py`](file:///home/antigravity/menara-prefa-cfo/backend/exporters.py) : exports téléchargeables `CGNC CSV`, `SIMPL-TVA CSV`, `Loi 69-21 CSV` et `Pack Conseil` imprimable PDF.
  - [`backend/copilot.py`](file:///home/antigravity/menara-prefa-cfo/backend/copilot.py) : Copilot DAF connecté aux données SQLite live.
  - [`backend/main.py`](file:///home/antigravity/menara-prefa-cfo/backend/main.py) : API REST (`/api/*`) + hébergement du frontend SPA (`/`).
- **Frontend (`frontend/`)** : SPA modulaire (`index.html`, `styles.css`, `api.js`, `charts.js`, `app.js`) à **5 Piliers DAF** sans sidebar gauche, **Atelier Pilotes Live** en Split-Pane droit, bascule **Clair / Sombre**, et **RBAC**.
- **Tests (`tests/test_mvp.py`)** : suite `unittest` vérifiant invariants comptables, parsers Excel/CSV/PDF réels, persistance SQLite, RBAC HTTP 403 et exports.

## Démarrage & Tests

```bash
# Lancer le serveur (API + Frontend sur le port 8000)
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Exécuter la suite de tests automatisés
python3 -m unittest discover -s tests -v
```
