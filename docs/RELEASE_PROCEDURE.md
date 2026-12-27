# Procédure Standard de Modification, Vérification & Déploiement

**Projet** : Menara Préfa Global — Cockpit Exécutif DAF (`Telhassani/menara-prefa-cfo`)  
**VPS Hostinger** : ID `960023` (conteneur `menara-prefa-cfo`, port `127.0.0.1:8085->8000`)  
**URL Production** : `https://cfo.tariqvps.com` (privé via **Tailscale**)

---

## Vue d'ensemble (6 étapes automatisées)

Chaque modification, correction de bug ou nouvelle fonctionnalité suit obligatoirement cette séquence :

1. **Branche dédiée & incrément de cache `?v=N`**  
   Toute modification part d'une branche dédiée (`feat/...`, `fix/...`, `ux/...`, `docs/...`, `chore/...`) — jamais de push direct non documenté sur `main`.  
   Si un fichier dans `frontend/` (`index.html`, `styles.css`, `api.js`, `charts.js`, `ratios.js`, `copilot.js`, `app.js`) est modifié, **incrémenter le même numéro `?v=N`** dans :
   - `frontend/index.html` (`/styles.css?v=N` et `/app.js?v=N`)
   - `frontend/app.js` (`./api.js?v=N`, `./charts.js?v=N`, `./ratios.js?v=N`, `./copilot.js?v=N`)
   - `frontend/ratios.js` (`./charts.js?v=N`)  
   *(Évite les bugs liés au cache Safari / mobile.)*  
   Mettre à jour **`CHANGELOG.md`** à chaque release.

2. **Porte qualité locale (`./scripts/verify.sh`)**  
   Bloque immédiatement tout problème avant le commit :
   - Vérifie que tous les `?v=N` sont identiques dans les 3 fichiers.
   - `node --check` sur les 5 modules JS (`api.js`, `charts.js`, `ratios.js`, `copilot.js`, `app.js`).
   - `eslint frontend/*.js` (`no-undef`, `no-dupe-keys`, `no-unreachable`, `no-redeclare` — empêche les erreurs comme `Can't find variable: testKitId`).
   - Suite complète de tests unitaires Python (`python3 -m unittest discover -s tests -v`).
   - **Smoke test HTTP réel** sur un `uvicorn` éphémère (`127.0.0.1:18099`, base SQLite temporaire isolée) : `/api/health`, `401` sans auth, login cookie `HttpOnly`, `test_kit`, preview `2025R`, blocage `422` anomalie, téléchargement `.db` (`SQLite format 3`), Copilot DAF + `403` non-DAF, logout (`401`).

2b. **Test obligatoire sur le navigateur intégré (Desktop `1440×900` + Mobile `390×844`)**  
   Avant la release finale de toute nouvelle fonctionnalité ou modification UI :
   - Démarrer `uvicorn` localement (`IsDaemon: true`) et ouvrir `http://localhost:8000/?v=N` dans le navigateur intégré.
   - Vérifier : chargement propre des assets `?v=N`, `0` erreur JS non interceptée, rendu Clair/Sombre, et layout mobile `390×844` sans débordement horizontal.
   - *(Note : si le proxy sandbox du navigateur intégré bloque les requêtes `POST` d'authentification, toute la chaîne `POST` / écriture est confirmée par le smoke test HTTP réel de `./scripts/verify.sh`.)*

3. **Pull Request GitHub documentée & Push de la branche**  
   Effectué automatiquement par `./scripts/release.sh` depuis une branche feature :
   - Refuse tout fichier sensible/runtime (`*.db`, `data/snapshots/`, `data/uploads/_staging/`, `.env`).
   - Pousse la branche vers `origin` et crée une **Pull Request documentée** utilisant `.github/pull_request_template.md` (ou un fichier dédié via `PR_BODY_FILE`).

4. **Pipeline GitHub Actions CI/CD sur la PR puis sur `main`**  
   À chaque `pull_request` et `push` sur `main`, `.github/workflows/deploy-hostinger.yml` :
   - Exécute `./scripts/verify.sh` sur `ubuntu-latest` (Python 3.12, Node 22, ESLint 10).
   - Vérifie que `docker build` réussit sans erreur.
   - Après validation de la CI sur la PR, `./scripts/release.sh` exécute le **merge squash** vers `main` (`gh pr merge --squash --delete-branch`).
   - Déploie automatiquement sur le VPS Hostinger si le secret GitHub `HOSTINGER_API_KEY` est configuré.

5. **Déploiement VPS Hostinger (`960023`)**  
   Déclenché par `./scripts/release.sh` sur le **SHA exact** mergé sur `main` (`https://github.com/Telhassani/menara-prefa-cfo/blob/<SHA>/docker-compose.yml`).  
   Le script attend que l'action Hostinger atteigne `state=success`.

6. **Vérification post-déploiement & santé**  
   - `./scripts/release.sh` interroge l'API Hostinger jusqu'à confirmation que le conteneur `menara-prefa-cfo` est **`running`** ET **`healthy`** (sonde `/api/health`).
   - `./scripts/release.sh` attend et vérifie que le run **GitHub Actions CI** du même SHA sur `main` termine avec `conclusion=success`.

---

## Optimisation espace disque VPS (règle 1 seul fallback)

L'application est configurée pour limiter au maximum son empreinte disque sur le VPS :

- **1 seul snapshot de secours (`MENARA_MAX_SNAPSHOTS=1`)** : dès qu'un nouveau snapshot manuel ou automatique est créé (import, reset démo, sauvegarde), l'ancien snapshot est **supprimé en base et sur le disque**, ainsi que tout fichier `.db` orphelin dans `/app/data/snapshots/`.
- **Compactage SQLite WAL (`PRAGMA wal_checkpoint(TRUNCATE)`)** : exécuté automatiquement au démarrage et après chaque restauration ou réinitialisation pour empêcher le fichier `.db-wal` de grossir.
- **Purge staging automatique** : les fichiers temporaires de prévisualisation d'import (`data/uploads/_staging/`) de plus d'1 heure sont purgés automatiquement.
- **Rotation des logs Docker** (`docker-compose.yml`) : `json-file` limité à `max-size: "5m"` et `max-file: "2"` (**10 Mo maximum** de logs).
- **Build Docker allégé** (`.dockerignore` + `Dockerfile`) : exclut `docs/`, `scripts/`, `tests/`, `eslint.config.mjs`, `*.md`, `data/snapshots/`, `data/uploads/_staging/`, `.venv/` et supprime `/root/.cache/pip`.
- **Cron hebdomadaire optionnel sur le VPS** (pour nettoyer le cache des builds Docker de l'ensemble de vos stacks) :
  ```bash
  0 4 * * 0 docker image prune -f && docker builder prune -f --keep-storage=500MB
  ```

---

## Commandes rapides

```bash
# 1. Créer une branche dédiée (recommandé)
git checkout -b feat/ma-fonctionnalite

# 2. Vérifier uniquement (avant de commiter)
./scripts/verify.sh

# 3. Tout en un depuis une branche : vérifier + commiter + créer PR documentée + attendre CI PR + merger squash + déployer VPS + contrôler healthy & CI main
PR_BODY_FILE=ma_pr.md ./scripts/release.sh "feat: description courte"

# 4. Déployer directement un HEAD déjà commité sur main (compatibilité / urgence)
./scripts/release.sh
```

---

## Procédure de Rollback (retour arrière)

- **Code / Application** :
  1. Identifier le commit précédent sain (`git log -n 5 --oneline`).
  2. Créer une branche `fix/revert-...`, exécuter `git revert <SHA_BUG>` puis `./scripts/release.sh "fix: revert <SHA_BUG>"`.
- **Données SQLite** :
  1. Dans l'application, ouvrir **Données & Audit → Sauvegardes**.
  2. Cliquer sur **Restaurer** sur l'unique snapshot de secours actif (votre session active et votre mot de passe sont conservés).

---

## Option bonus : Déploiement direct depuis GitHub Actions

Pour que même un *merge* fait directement sur GitHub.com (sans passer par `./scripts/release.sh`) déploie le VPS automatiquement, ajoutez votre token Hostinger dans :
**GitHub → `Telhassani/menara-prefa-cfo` → Settings → Secrets and variables → Actions → New repository secret** :
- Nom : `HOSTINGER_API_KEY`
- Valeur : votre token API Hostinger
