#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

REPO="Telhassani/menara-prefa-cfo"
VM_ID="960023"
PROJECT_NAME="menara-prefa-cfo"
COMMIT_MSG="${1:-}"

BRANCH="$(git branch --show-current)"
PR_BODY_FILE="${PR_BODY_FILE:-}"
PR_URL=""
IS_PR_MODE=0
if [ "$BRANCH" != "main" ]; then
  IS_PR_MODE=1
fi

echo "=== Étape 1/6 : Porte qualité locale (scripts/verify.sh) ==="
"$ROOT_DIR/scripts/verify.sh"

echo "=== Étape 2/6 : Préparation Git & Commit (branche : $BRANCH) ==="
if [ -n "$COMMIT_MSG" ]; then
  # Refuser les fichiers runtime/sensibles avant stage
  FORBIDDEN="$(git ls-files --others --exclude-standard | grep -E '(\.db$|^data/snapshots/|^data/uploads/_staging/)' || true)"
  if [ -n "$FORBIDDEN" ]; then
    echo "ERREUR: fichiers runtime interdits détectés :"
    echo "$FORBIDDEN"
    exit 1
  fi
  git add -A
  # Vérifier qu'aucun fichier interdit n'est stagé
  STAGED_FORBIDDEN="$(git diff --cached --name-only | grep -E '(\.db$|^data/snapshots/|^data/uploads/_staging/|\.env$)' || true)"
  if [ -n "$STAGED_FORBIDDEN" ]; then
    echo "ERREUR: fichiers interdits dans le staging Git :"
    echo "$STAGED_FORBIDDEN"
    git reset >/dev/null
    exit 1
  fi
  if ! git diff --cached --quiet; then
    git commit -m "$COMMIT_MSG"
  else
    echo "  Aucun changement à commiter ; utilisation du HEAD existant."
  fi
else
  if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "ERREUR: des modifications non commitées existent. Commitez d'abord ou passez un message :"
    echo '  ./scripts/release.sh "feat: ma modification"'
    git status -s
    exit 1
  fi
fi

if [ "$IS_PR_MODE" -eq 1 ]; then
  echo "=== Étape 3/6 : Pull Request documentée, CI & Merge squash vers main ==="
  git push -u origin "$BRANCH"
  PR_TITLE="${COMMIT_MSG:-$(git log -1 --pretty=%s)}"
  EXISTING_PR="$(gh pr list --repo "$REPO" --head "$BRANCH" --state open --json number,url --jq '.[0].url // empty')"
  if [ -n "$EXISTING_PR" ]; then
    PR_URL="$EXISTING_PR"
    echo "  PR existante détectée : $PR_URL"
    if [ -n "$PR_BODY_FILE" ] && [ -f "$PR_BODY_FILE" ]; then
      gh pr edit "$PR_URL" --repo "$REPO" --title "$PR_TITLE" --body-file "$PR_BODY_FILE" >/dev/null
    fi
  else
    if [ -n "$PR_BODY_FILE" ] && [ -f "$PR_BODY_FILE" ]; then
      PR_URL="$(gh pr create --repo "$REPO" --base main --head "$BRANCH" --title "$PR_TITLE" --body-file "$PR_BODY_FILE")"
    elif [ -f "$ROOT_DIR/.github/pull_request_template.md" ]; then
      PR_URL="$(gh pr create --repo "$REPO" --base main --head "$BRANCH" --title "$PR_TITLE" --body-file "$ROOT_DIR/.github/pull_request_template.md")"
    else
      PR_URL="$(gh pr create --repo "$REPO" --base main --head "$BRANCH" --title "$PR_TITLE" --fill)"
    fi
    echo "  ✅ Pull Request créée : $PR_URL"
  fi

  echo "  Attente du succès des checks GitHub Actions sur la PR…"
  PR_SHA="$(git rev-parse HEAD)"
  for i in $(seq 1 20); do
    if gh pr view "$PR_URL" --repo "$REPO" --json statusCheckRollup --jq '.statusCheckRollup | length' 2>/dev/null | grep -qv '^0$'; then
      break
    fi
    echo "  En attente de démarrage des checks PR ($i/20)…"
    sleep 5
  done
  gh pr checks "$PR_URL" --repo "$REPO" --watch --interval 5

  echo "  Merge squash de la PR dans main…"
  gh pr merge "$PR_URL" --repo "$REPO" --squash --delete-branch --subject "$PR_TITLE"
  git checkout main
  git pull --ff-only origin main
  SHA="$(git rev-parse HEAD)"
  SHORT_SHA="$(git rev-parse --short HEAD)"
  echo "  ✅ PR mergée dans main ($SHORT_SHA — basé sur branche commit ${PR_SHA:0:7})."
else
  echo "=== Étape 3/6 : Push GitHub & vérification du commit ==="
  git push origin main
  SHA="$(git rev-parse HEAD)"
  SHORT_SHA="$(git rev-parse --short HEAD)"
  echo "  SHA local : $SHA"
fi

REMOTE_SHA="$(gh api "repos/${REPO}/commits/${SHA}" --jq .sha)"
if [ "$REMOTE_SHA" != "$SHA" ]; then
  echo "ERREUR: le commit $SHA n'est pas confirmé sur GitHub ($REMOTE_SHA)."
  exit 1
fi
echo "  ✅ Commit $SHORT_SHA confirmé sur GitHub (${REPO})."

echo "=== Étape 4/6 : Déploiement Docker sur VPS Hostinger ($VM_ID) ==="
if [ -z "${HOSTINGER_API_TOKEN:-}" ]; then
  echo "ERREUR: variable HOSTINGER_API_TOKEN absente."
  exit 1
fi

RESP="$(curl -sS -X POST "https://developers.hostinger.com/api/vps/v1/virtual-machines/${VM_ID}/docker" \
  -H "Authorization: Bearer $HOSTINGER_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"project_name\":\"${PROJECT_NAME}\",\"content\":\"https://github.com/${REPO}/blob/${SHA}/docker-compose.yml\"}")"

ACTION_ID="$(echo "$RESP" | jq -r '.id // empty')"
if [ -z "$ACTION_ID" ]; then
  echo "ERREUR: réponse Hostinger inattendue :"
  echo "$RESP"
  exit 1
fi
echo "  Action Hostinger lancée : #$ACTION_ID"

DEPLOY_OK=0
for i in $(seq 1 30); do
  sleep 5
  ACT="$(curl -sS "https://developers.hostinger.com/api/vps/v1/virtual-machines/${VM_ID}/actions/${ACTION_ID}" \
    -H "Authorization: Bearer $HOSTINGER_API_TOKEN")"
  STATE="$(echo "$ACT" | jq -r '.state // "unknown"')"
  echo "  Poll $i/30 : state=$STATE"
  if [ "$STATE" = "success" ]; then
    DEPLOY_OK=1
    break
  elif [ "$STATE" = "failed" ] || [ "$STATE" = "error" ]; then
    echo "ERREUR: déploiement Hostinger échoué :"
    echo "$ACT" | jq .
    exit 1
  fi
done
if [ "$DEPLOY_OK" -ne 1 ]; then
  echo "ERREUR: timeout en attendant l'action Hostinger #$ACTION_ID."
  exit 1
fi

echo "=== Étape 5/6 : Vérification santé du conteneur VPS ==="
HEALTH_OK=0
CONTAINER_SUMMARY=""
for i in $(seq 1 18); do
  CONTAINERS="$(curl -sS "https://developers.hostinger.com/api/vps/v1/virtual-machines/${VM_ID}/docker/${PROJECT_NAME}/containers" \
    -H "Authorization: Bearer $HOSTINGER_API_TOKEN")"
  C_STATE="$(echo "$CONTAINERS" | jq -r '.[0].state // "unknown"')"
  C_HEALTH="$(echo "$CONTAINERS" | jq -r '.[0].health // "unknown"')"
  C_ID="$(echo "$CONTAINERS" | jq -r '.[0].id // "unknown"')"
  C_STATUS="$(echo "$CONTAINERS" | jq -r '.[0].status // ""')"
  CONTAINER_SUMMARY="${C_ID} (${C_STATE} / ${C_HEALTH} — ${C_STATUS})"
  echo "  Check $i/18 : $CONTAINER_SUMMARY"
  if [ "$C_STATE" = "running" ] && [ "$C_HEALTH" = "healthy" ]; then
    HEALTH_OK=1
    break
  fi
  sleep 5
done
if [ "$HEALTH_OK" -ne 1 ]; then
  echo "ERREUR: conteneur non healthy après déploiement : $CONTAINER_SUMMARY"
  exit 1
fi

echo "=== Étape 6/6 : Vérification GitHub Actions CI ==="
CI_STATUS="non détecté"
CI_URL="https://github.com/${REPO}/actions"
for i in $(seq 1 20); do
  RUN_JSON="$(gh run list --repo "$REPO" --commit "$SHA" --limit 1 --json databaseId,name,status,conclusion,url 2>/dev/null || echo '[]')"
  R_COUNT="$(echo "$RUN_JSON" | jq 'length')"
  if [ "$R_COUNT" -gt 0 ]; then
    R_STATUS="$(echo "$RUN_JSON" | jq -r '.[0].status')"
    R_CONCL="$(echo "$RUN_JSON" | jq -r '.[0].conclusion // ""')"
    CI_URL="$(echo "$RUN_JSON" | jq -r '.[0].url')"
    if [ "$R_STATUS" = "completed" ]; then
      CI_STATUS="$R_CONCL"
      echo "  Run CI terminé : conclusion=$R_CONCL ($CI_URL)"
      if [ "$R_CONCL" != "success" ]; then
        echo "ERREUR: la pipeline GitHub Actions CI a échoué ($R_CONCL) : $CI_URL"
        exit 1
      fi
      break
    else
      CI_STATUS="$R_STATUS"
      echo "  CI poll $i/20 : status=$R_STATUS ($CI_URL)"
    fi
  else
    echo "  CI poll $i/20 : en attente de démarrage du workflow…"
  fi
  sleep 5
done

echo ""
echo "================================================================"
echo "✅ RELEASE DÉPLOYÉE & VÉRIFIÉE"
if [ -n "$PR_URL" ]; then
  echo "   Pull Request: $PR_URL (mergée squash)"
fi
echo "   Commit      : $SHORT_SHA ($SHA)"
echo "   GitHub CI   : $CI_STATUS"
echo "   CI URL      : $CI_URL"
echo "   Action VPS  : #$ACTION_ID (success)"
echo "   Conteneur   : $CONTAINER_SUMMARY"
echo "   URL Live    : https://cfo.tariqvps.com (Tailscale)"
echo "================================================================"
