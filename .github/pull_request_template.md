## Résumé
<!-- Expliquez brièvement l'objectif métier / technique de cette Pull Request. -->

## Modifications principales
- <!-- Point 1 -->
- <!-- Point 2 -->

## Vérifications (Checklist)
- [ ] Cache-busting `?v=N` incrémenté si `frontend/` est modifié (identique dans `index.html`, `app.js`, `ratios.js`).
- [ ] `./scripts/verify.sh` exécuté et vert (syntaxe JS, ESLint, `unittest`, smoke test HTTP `uvicorn`).
- [ ] Test navigateur intégré effectué (`1440×900` + `390×844`, clair/sombre, `0` exception JS, zéro débordement horizontal).
- [ ] `CHANGELOG.md` mis à jour.
- [ ] GitHub Actions CI verte sur la PR avant merge.

## Impact sécurité & espace disque VPS (1 fallback max)
- [ ] Aucun secret, clé API, fichier `.db`, snapshot ou staging commité.
- [ ] Règle **`MENARA_MAX_SNAPSHOTS=1`**, rotation des logs Docker (`5m × 2`) et `.dockerignore` allégé respectés.
- [ ] Contrôles RBAC (ex. Copilot IA exclusif `DAF`, `403` non-DAF) préservés.

## Plan de rollback
- Code : `git revert <MERGE_SHA>` puis `./scripts/release.sh`.
- Données SQLite : restauration de l'unique snapshot actif dans **Données & Audit → Sauvegardes**.
