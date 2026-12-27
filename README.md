# Menara Préfa Global — Cockpit Exécutif DAF

Application web full-stack de pilotage financier (**CGNC v2 Maroc**, **Loi de Finances 50-25**, **Loi 69-21**, **CNSS Damancom**, **SIMPL-TVA**) dédiée à l'entité unique **Menara Préfa Global** (Marrakech, ≈700 MDH/an).

- **URL de production** : `https://cfo.tariqvps.com` *(accès privé via Tailscale)*
- **Journal des versions** : [`CHANGELOG.md`](CHANGELOG.md)
- **Procédure Pull Request, CI & Déploiement VPS** : [`docs/RELEASE_PROCEDURE.md`](docs/RELEASE_PROCEDURE.md)

## Architecture

- **Backend (`backend/`)** : Python 3.12 + **FastAPI** + **SQLite** (mode WAL, persistance complète).
  - [`backend/engine.py`](backend/engine.py) : moteur 60 mois (`2024R–2028P`), CPC, Bilan dynamique câblé sur `DSO/DIO/DPO` (`Actif − Passif = 0.00 DH`), ESG, TFR (`FR − BFG − TN = 0.00 DH`), Module IS/CSS (seuil 100 MDH `20%/35%`), Paie/CNSS/IR 2026, TVA, 20 Ratios, Trésorerie directe `13S` + 5 Stress Tests et 88 Contrôles.
  - [`backend/db.py`](backend/db.py) : schéma SQLite, authentification obligatoire (sessions `HttpOnly` 7 jours), RBAC (`DAF`, `TRESORIER`, `COMPTABLE`, `LECTURE`), piste d'audit (`audit_logs`), sauvegarde/restauration avec rétention stricte **`MENARA_MAX_SNAPSHOTS=1`**, chiffrement authentifié local de la clé API Gemini et historique Copilot borné (`5` fils / `40` messages).
  - [`backend/importers.py`](backend/importers.py) & [`backend/fixtures.py`](backend/fixtures.py) : assistant d'import guidé 3 étapes (`.csv`, `.xlsx` CGNC v2, `.pdf`) + Kit de test Maroc (4 fichiers) et garde-fous d'équilibre (`422`).
  - [`backend/exporters.py`](backend/exporters.py) : exports téléchargeables `CGNC CSV`, `SIMPL-TVA CSV`, `Loi 69-21 CSV` et `Pack Conseil` imprimable PDF.
  - [`backend/copilot.py`](backend/copilot.py) : **Copilot IA DAF** (exclusif `DAF`, `403` non-DAF) — **Cloud Gemini 3.x** (`gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite` avec repli auto `503`/`429`) **ou LLM Local Mac via Tailscale** (Ollama `/api/tags` + OpenAI-compatible LM Studio `/v1/models`, garde anti-SSRF, opt-in **Mode Privé Local**, tool calling Python exact `simulate_what_if` / `propose_action` avec repli gracieux) et mode secours hors-ligne.
  - [`backend/main.py`](backend/main.py) : API REST (`/api/*`) + hébergement de la SPA (`/`).
- **Frontend (`frontend/`)** : SPA modulaire (`index.html`, `styles.css`, `api.js`, `charts.js`, `ratios.js`, `copilot.js`, `app.js`) à **5 Piliers DAF**, **Atelier Pilotes Live**, bouton topbar **`✦ IA`** (DAF), bascule **☁ Gemini | 💻 Local**, bascule **Clair / Sombre** et compatibilité mobile (`390×844`).
- **Tests & Qualité (`tests/`, `scripts/`)** :
  - [`tests/test_mvp.py`](tests/test_mvp.py) : suite `unittest` (invariants comptables, auth, imports, backups, RBAC, zéro fuite, Gemini 3.x, repli auto `503`/`429`, LLM local / anti-SSRF / Mode Privé Local).
  - [`eslint.config.mjs`](eslint.config.mjs) : vérification JS ESLint 10 (`no-undef`, doublons, code mort).
  - [`scripts/verify.sh`](scripts/verify.sh) & [`scripts/release.sh`](scripts/release.sh) : porte qualité locale + workflow PR → CI → merge → déploiement VPS Hostinger (`960023`).

## Démarrage local & Vérification

```bash
# Lancer le serveur local (API + Frontend sur le port 8000)
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Lancer la porte qualité complète (?v=N, node --check, ESLint, unittest, smoke HTTP)
./scripts/verify.sh
```

## Contribution & Déploiement (Workflow PR)

Toute modification passe par une **branche dédiée + Pull Request documentée** sur GitHub (modèle automatique [`.github/pull_request_template.md`](.github/pull_request_template.md)) :

```bash
git checkout -b feat/ma-fonctionnalite
# ... modifications + incrément ?v=N + mise à jour CHANGELOG.md ...
PR_BODY_FILE=description_pr.md ./scripts/release.sh "feat: description claire"
```

Le script vérifie le code localement, crée la PR sur GitHub, attend le succès de **GitHub Actions CI**, effectue le *merge squash*, puis déploie le SHA exact sur le VPS Hostinger (`960023`) et vérifie l'état `running / healthy`. Voir [`docs/RELEASE_PROCEDURE.md`](docs/RELEASE_PROCEDURE.md) pour le détail complet et la procédure de rollback.
