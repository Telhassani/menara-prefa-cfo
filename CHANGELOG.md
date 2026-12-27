# Changelog — Menara Préfa Global (Cockpit Exécutif DAF)

Toutes les modifications notables du projet sont documentées ici, par ordre chronologique décroissant (format inspiré de *Keep a Changelog*).

## [2.3.0] — 2026-12-27 (PR #1)
### Ajouté
- **Repli automatique Gemini (`503` / `429`)** dans le Copilot IA DAF :
  - Chaîne de basculement automatique `gemini-3.8-flash` → `gemini-3.6-flash` → `gemini-3.5-flash-lite` avec 1 nouvelle tentative rapide sur le modèle préféré avant repli.
  - Aucun repli aveugle sur les erreurs de configuration (`401`, `403`, `400`, `404`).
  - La préférence enregistrée en base SQLite reste intacte ; la réponse affiche clairement le modèle réellement utilisé avec un badge ambre `(repli auto · <modèle> saturé)` et trace `requested_model` / `failover_used` dans `audit_logs`.
  - Seule la réponse réussie est comptabilisée dans le plafond quotidien.
- **Workflow GitHub Pull Request documenté** :
  - Ajout de `.github/pull_request_template.md` et de ce `CHANGELOG.md`.
  - Mise à jour de `README.md`, `docs/RELEASE_PROCEDURE.md` et `scripts/release.sh` pour supporter le cycle **branche → PR documentée → CI verte → merge squash → déploiement VPS Hostinger (`960023`)**.
- **Cache-busting frontend** : passage à `?v=9`.
- **Tests unitaires** : ajout de `test_copilot_automatic_failover_on_503_and_no_failover_on_401` (`16/16`).

## [2.2.2] — 2026-12-25 (`77c6f39`)
### Corrigé
- Migration des modèles Gemini dépréciés (`2.0-flash`, `2.5-flash`, `2.5-pro`) vers les modèles actifs **`gemini-3.8-flash`**, **`gemini-3.5-flash-lite`** et **`gemini-3.6-flash`** avec migration automatique en base SQLite sans perte de la clé API chiffrée.
- Compatibilité REST Gemini 3.x : `thinkingConfig`/`thinkingLevel`, suppression de `temperature` dépréciée, `maxOutputTokens` relevé (`256` test / `4096` chat), filtrage des blocs internes `thought` et propagation exacte de `functionCall.id` → `functionResponse.id`.
- Cache-busting frontend : passage à `?v=8`.

## [2.2.1] — 2026-12-24 (`a82edcb`)
### Amélioré
- Bouton direct **`✦ IA`** dans la barre du haut (exclusif `DAF`), masquage du libellé *Menara Préfa* sous `430px` pour confort iPhone `390px`.
- Raccourcis 1-clic vers **Réglages Gemini** dans la modale de profil **`DAF`** et dans **`⌘K`**.
- En-tête Copilot sur **2 lignes** adapté au mobile avec bandeau ambre **`Configurer clé →`** tant qu'aucune clé API n'est enregistrée.
- Cache-busting frontend : passage à `?v=7`.

## [2.2.0] — 2026-12-24 (`1fb0a8a`)
### Ajouté
- **Copilot IA DAF** (exclusif rôle `DAF`, `403` pour les autres profils) :
  - Chiffrement authentifié local de la clé API Google AI Studio (`v1:<nonce>:<ct>:<mac>`, secret `0600`).
  - Contexte strictement anonymisé **zéro fuite** (agrégats et ratios uniquement : aucun nom de tiers, ICE, banque ni e-mail).
  - Tool calling exact sur le moteur Python CGNC (`simulate_what_if`, `propose_action` avec cartes `Appliquer` / `Annuler`).
  - Historique borné (`5` fils / `40` messages), suivi de quota quotidien, copie & export `.md`, mode secours hors-ligne déterministe.
- Cache-busting frontend : passage à `?v=6`.

## [2.1.1] — 2026-12-24 (`299d0a9`, `27005f9`, `8f1124b`)
### Ajouté & Optimisé
- Pipeline CI/CD GitHub Actions (`.github/workflows/deploy-hostinger.yml`), ESLint v10 (`eslint.config.mjs`), `scripts/verify.sh` (incluant smoke test HTTP réel), `scripts/release.sh` et `docs/RELEASE_PROCEDURE.md`.
- Optimisation disque VPS stricte : **`MENARA_MAX_SNAPSHOTS=1`** (1 seul fallback), purge orphelins `.db`, `PRAGMA wal_checkpoint(TRUNCATE)`, purge `_staging > 1h`, rotation logs Docker `5m × 2` et `.dockerignore` allégé.
- QA obligatoire sur navigateur intégré (Desktop `1440×900` + Mobile `390×844`).

## [2.1.0] — 2026-12-24 (`c18ce13`, `f298ec7`)
### Ajouté
- **Authentification obligatoire** avec session `HttpOnly` (7 jours), écran de connexion complet, alerte changement de mot de passe initial et modale Profil & Équipe RBAC.
- **Assistant d'import guidé 3 étapes** + Kit de test CGNC Maroc réaliste (4 fichiers) et garde-fous d'équilibre (`422`).
- **Sauvegardes & restaurations SQLite** depuis **Données & Audit**.
- Correction du bug `testKitId` dans `previewTestKit`.

## [2.0.0] — 2026-12-20–23
### Ajouté
- MVP complet **Menara Préfa Global** (CGNC v2, Loi de Finances 50-25, Loi 69-21, CNSS Damancom, SIMPL-TVA, 60 mois `2024R–2028P`, Trésorerie directe `13S` + 5 stress tests, 20 Ratios catégorisés avec comparateur & tiroir d'interprétation, 88 contrôles, Pack Conseil imprimable).
- Déploiement en production derrière Caddy + Tailscale sur `https://cfo.tariqvps.com` (VPS Hostinger `960023`).
