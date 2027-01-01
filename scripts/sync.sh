#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

LIVE_URL="${MENARA_LIVE_URL:-https://cfo.tariqvps.com/api/health}"

echo "=== Sync GitHub (source de vérité) → local ==="
if [ -n "$(git status --porcelain)" ]; then
  echo "ERREUR: modifications locales non commitées détectées."
  git status -s
  echo "Commite ou stash d'abord avant de synchroniser main."
  exit 1
fi

git fetch --prune origin
CUR_BRANCH="$(git branch --show-current)"
if [ "$CUR_BRANCH" != "main" ]; then
  echo "Bascule de '$CUR_BRANCH' → 'main'…"
  git switch main
fi

git pull --ff-only origin main

LOCAL_SHA="$(git rev-parse --short HEAD)"
REMOTE_SHA="$(git rev-parse --short origin/main)"
LOCAL_ASSET="$(python3 -c 'import re,pathlib; m=re.search(r"\?v=(\d+)", pathlib.Path("frontend/index.html").read_text(encoding="utf-8")); print(m.group(1) if m else "?")')"

echo "  Local main   : $LOCAL_SHA (?v=$LOCAL_ASSET)"
echo "  GitHub main  : $REMOTE_SHA"

if [ "$LOCAL_SHA" != "$REMOTE_SHA" ]; then
  echo "ERREUR: divergence entre local ($LOCAL_SHA) et origin/main ($REMOTE_SHA)."
  exit 1
fi

if LIVE_JSON="$(curl -sf --max-time 8 "$LIVE_URL" 2>/dev/null)"; then
  LIVE_SUMMARY="$(LIVE_JSON="$LIVE_JSON" python3 - <<'PY'
import json, os
d = json.loads(os.environ["LIVE_JSON"])
print(f"v{d.get('version', '?')} | ?v={d.get('asset_version', '?')} | commit={d.get('commit', 'n/a')}")
PY
)"
  echo "  VPS live     : $LIVE_SUMMARY ($LIVE_URL)"
else
  echo "  VPS live     : injoignable ($LIVE_URL — vérifier Tailscale/réseau)"
fi

echo "✅ SYNC_OK"
