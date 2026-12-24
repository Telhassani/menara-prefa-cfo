# Procédure Standard de Modification, Vérification & Déploiement

**Projet** : Menara Préfa Global — Cockpit Exécutif DAF (`Telhassani/menara-prefa-cfo`)  
**VPS Hostinger** : ID `960023` (conteneur `menara-prefa-cfo`, port `127.0.0.1:8085->8000`)  
**URL Production** : `https://cfo.tariqvps.com` (privé via **Tailscale**)

---

## Vue d'ensemble (6 étapes automatisées)

Chaque modification, correction de bug ou nouvelle fonctionnalité suit obligatoirement cette séquence :

1. **Modification & incrément de cache `?v=N`**  
   Si un fichier dans `frontend/` (`index.html`, `styles.css`, `api.js`, `charts.js`, `ratios.js`, `app.js`) est modifié, **incrémenter le même numéro `?v=N`** dans :
   - `frontend/index.html` (`/styles.css?v=N` et `/app.js?v=N`)
   - `frontend/app.js` (`./api.js?v=N`, `./charts.js?v=N`, `./ratios.js?v=N`)
   - `frontend/ratios.js` (`./charts.js?v=N`)  
   *(Évite les bugs liés au cache Safari / mobile.)*

2. **Porte qualité locale (`./scripts/verify.sh`)**  
   Bloque immédiatement tout problème avant le commit :
   - Vérifie que tous les `?v=N` sont identiques dans les 3 fichiers.
   - `node --check` sur les 4 modules JS.
   - `eslint frontend/*.js` (`no-undef`, `no-dupe-keys`, `no-unreachable`, `no-redeclare` — empêche les erreurs comme `Can't find variable: testKitId`).
   - Suite complète de tests unitaires Python (`python3 -m unittest discover -s tests -v`).
   - **Smoke test HTTP réel** sur un `uvicorn` éphémère (`127.0.0.1:18099`, base SQLite temporaire isolée) : `/api/health`, `401` sans auth, login cookie `HttpOnly`, `test_kit`, preview `2025R`, blocage `422` anomalie, téléchargement `.db` (`SQLite format 3`), logout (`401`).

3. **Commit & Push sur GitHub (`main`)**  
   Effectué automatiquement par `./scripts/release.sh`, qui :
   - Refuse tout fichier sensible/runtime (`*.db`, `data/snapshots/`, `data/uploads/_staging/`, `.env`).
   - Pousse sur `origin main` et vérifie via `gh api` que le **SHA exact** existe bien sur GitHub.

4. **Pipeline GitHub Actions CI/CD**  
   À chaque `push` ou `pull_request` sur `main`, `.github/workflows/deploy-hostinger.yml` :
   - Exécute `./scripts/verify.sh` sur `ubuntu-latest` (Python 3.12, Node 22, ESLint 10).
   - Vérifie que `docker build` réussit sans erreur.
   - Déploie automatiquement sur le VPS Hostinger si le secret GitHub `HOSTINGER_API_KEY` est configuré.

5. **Déploiement VPS Hostinger (`960023`)**  
   Déclenché par `./scripts/release.sh` sur le **SHA exact** validé (`https://github.com/Telhassani/menara-prefa-cfo/blob/<SHA>/docker-compose.yml`).  
   Le script attend que l'action Hostinger atteigne `state=success`.

6. **Vérification post-déploiement & santé**  
   - `./scripts/release.sh` interroge l'API Hostinger jusqu'à confirmation que le conteneur `menara-prefa-cfo` est **`running`** ET **`healthy`** (sonde `/api/health`).
   - `./scripts/release.sh` attend et vérifie que le run **GitHub Actions CI** du même SHA termine avec `conclusion=success`.

---

## Commandes rapides

```bash
# 1. Vérifier uniquement (avant de commiter)
./scripts/verify.sh

# 2. Tout en un : vérifier + commiter + pusher + déployer VPS + contrôler healthy & CI GitHub
./scripts/release.sh "fix: description courte de la modification"

# 3. Déployer un HEAD déjà commité sur main
./scripts/release.sh
```

---

## Procédure de Rollback (retour arrière)

- **Code / Application** :
  1. Identifier le commit précédent sain (`git log -n 5 --oneline`).
  2. Exécuter `git revert <SHA_BUG>` puis `./scripts/release.sh`.
- **Données SQLite** :
  1. Dans l'application, ouvrir **Données & Audit → Sauvegardes**.
  2. Cliquer sur **Restaurer** sur le snapshot créé automatiquement avant l'import ou la mise à jour (votre session active et votre mot de passe sont conservés).

---

## Option bonus : Déploiement direct depuis GitHub Actions

Pour que même un *merge* fait directement sur GitHub.com (sans passer par `./scripts/release.sh`) déploie le VPS automatiquement, ajoutez votre token Hostinger dans :
**GitHub → `Telhassani/menara-prefa-cfo` → Settings → Secrets and variables → Actions → New repository secret** :
- Nom : `HOSTINGER_API_KEY`
- Valeur : votre token API Hostinger
