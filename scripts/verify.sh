#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== [1/4] Vérification cohérence cache-busting (?v=N) ==="
python3 - <<'PY'
import re
from pathlib import Path

files = ["frontend/index.html", "frontend/app.js", "frontend/ratios.js"]
versions = {}
for rel in files:
    text = Path(rel).read_text(encoding="utf-8")
    found = sorted(set(re.findall(r"\?v=(\d+)", text)))
    if not found:
        raise SystemExit(f"ERREUR: aucun paramètre ?v=N trouvé dans {rel}")
    versions[rel] = found
    print(f"  {rel}: {found}")

all_versions = {v for vals in versions.values() for v in vals}
if len(all_versions) != 1:
    raise SystemExit(f"ERREUR: versions ?v=N incohérentes : {versions}")
print(f"  OK — version unique ?v={next(iter(all_versions))}")
PY

echo "=== [2/4] Syntaxe JS & ESLint (no-undef, doublons, code mort) ==="
for f in frontend/api.js frontend/charts.js frontend/ratios.js frontend/copilot.js frontend/app.js; do
  node --check "$f"
  echo "  node --check $f: OK"
done

if command -v eslint >/dev/null 2>&1; then
  eslint frontend/*.js
  echo "  eslint frontend/*.js: OK"
else
  echo "  ATTENTION: eslint non trouvé sur PATH (recommandé : npm install -g eslint@10)"
fi

echo "=== [3/4] Tests unitaires backend (unittest) ==="
python3 -m unittest discover -s tests -v

echo "=== [4/4] Smoke test HTTP réel (uvicorn éphémère port 18099) ==="
TMPDIR_SMOKE="$(mktemp -d)"
SERVER_PID=""
cleanup() {
  if [ -n "$SERVER_PID" ] && kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  rm -rf "$TMPDIR_SMOKE"
  rm -rf "$ROOT_DIR/data/uploads/_staging"
}
trap cleanup EXIT

MENARA_DB_PATH="$TMPDIR_SMOKE/smoke.db" \
  python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 18099 \
  >"$TMPDIR_SMOKE/uvicorn.log" 2>&1 &
SERVER_PID=$!

READY=0
for _ in $(seq 1 40); do
  if curl -sf http://127.0.0.1:18099/api/health >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 0.25
done
if [ "$READY" -ne 1 ]; then
  echo "ERREUR: uvicorn n'a pas démarré à temps :"
  cat "$TMPDIR_SMOKE/uvicorn.log"
  exit 1
fi

BASE_URL="http://127.0.0.1:18099"
COOKIES="$TMPDIR_SMOKE/cookies.txt"

# 1. /api/health -> 200 & status=ok
HEALTH="$(curl -sf "$BASE_URL/api/health")"
echo "$HEALTH" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d.get("status")=="ok", d; print("  GET /api/health -> 200 OK", d)'

# 2. /api/workspace sans auth -> 401
CODE="$(curl -s -o /dev/null -w '%{http_code}' "$BASE_URL/api/workspace")"
test "$CODE" = "401" || { echo "ERREUR: /api/workspace sans auth a renvoyé $CODE (attendu 401)"; exit 1; }
echo "  GET /api/workspace (sans auth) -> 401 OK"

# 3. Login cookie HttpOnly -> 200
CODE="$(curl -s -c "$COOKIES" -o "$TMPDIR_SMOKE/login.json" -w '%{http_code}' \
  -X POST "$BASE_URL/api/auth/login" \
  -H 'Content-Type: application/json' \
  -d '{"email":"elhassani.tariq@gmail.com","password":"Menara2026!"}')"
test "$CODE" = "200" || { echo "ERREUR: login a renvoyé $CODE"; cat "$TMPDIR_SMOKE/login.json"; exit 1; }
echo "  POST /api/auth/login -> 200 OK"

# 4. /api/workspace avec cookie -> 200 & 4 jeux test_kit
curl -sf -b "$COOKIES" "$BASE_URL/api/workspace" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert len(d["test_kit"])==4, len(d["test_kit"]); print("  GET /api/workspace (cookie) -> 200 OK (4 jeux Kit Test)")'

# 5. Preview balance_2025_realiste -> équilibrée + 3 non mappés
curl -sf -b "$COOKIES" -X POST "$BASE_URL/api/import/preview" \
  -F "test_kit_id=balance_2025_realiste" -F "fiscal_year=2025" | python3 -c '
import json,sys
d = json.load(sys.stdin)
p = d["parsed"]
assert p["balanced"] is True, p
assert len(p["unmapped_accounts"]) == 3, p["unmapped_accounts"]
print("  POST /api/import/preview (2025R) -> 200 OK (équilibrée, 3 à mapper)")
'

# 6. Preview + commit balance_anomalie_test -> bloqué 422
ANOM_PID="$(curl -sf -b "$COOKIES" -X POST "$BASE_URL/api/import/preview" \
  -F "test_kit_id=balance_anomalie_test" -F "fiscal_year=2026" | python3 -c 'import json,sys; print(json.load(sys.stdin)["preview_id"])')"
CODE="$(curl -s -b "$COOKIES" -o /dev/null -w '%{http_code}' \
  -X POST "$BASE_URL/api/import/commit" \
  -H 'Content-Type: application/json' \
  -d "{\"preview_id\":\"$ANOM_PID\",\"fiscal_year\":\"2026\",\"allow_unbalanced\":false}")"
test "$CODE" = "422" || { echo "ERREUR: commit anomalie a renvoyé $CODE (attendu 422)"; exit 1; }
echo "  POST /api/import/commit (anomalie) -> 422 OK"

# 7. Backup download -> 200 & magic SQLite format 3
curl -sf -b "$COOKIES" -o "$TMPDIR_SMOKE/backup.db" "$BASE_URL/api/backups/download"
python3 - "$TMPDIR_SMOKE/backup.db" <<'PY'
import sys
data = open(sys.argv[1], "rb").read(16)
assert data.startswith(b"SQLite format 3"), f"En-tête SQLite invalide : {data!r}"
print("  GET /api/backups/download -> 200 OK (SQLite format 3)")
PY

# 7b. Copilot IA DAF (settings + mode offline)
curl -sf -b "$COOKIES" "$BASE_URL/api/copilot/settings" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["settings"]["model"]=="gemini-3.8-flash", d["settings"]; print("  GET /api/copilot/settings (DAF) -> 200 OK (gemini-3.8-flash)")'
curl -sf -b "$COOKIES" -X POST "$BASE_URL/api/copilot" \
  -H 'Content-Type: application/json' \
  -d '{"question":"Impact ciment +2%"}' | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["mode"]=="offline" and "61211" in d["reply"]; print("  POST /api/copilot (DAF offline) -> 200 OK")'

# 8. Logout -> session révoquée (401)
curl -sf -b "$COOKIES" -c "$COOKIES" -X POST "$BASE_URL/api/auth/logout" >/dev/null
CODE="$(curl -s -b "$COOKIES" -o /dev/null -w '%{http_code}' "$BASE_URL/api/workspace")"
test "$CODE" = "401" || { echo "ERREUR: /api/workspace après logout a renvoyé $CODE (attendu 401)"; exit 1; }
echo "  POST /api/auth/logout -> 200 OK (/api/workspace -> 401)"

# 9. RBAC non-DAF sur Copilot -> 403
COMPTA_COOKIES="$TMPDIR_SMOKE/compta_cookies.txt"
curl -sf -c "$COMPTA_COOKIES" -X POST "$BASE_URL/api/auth/login" \
  -H 'Content-Type: application/json' \
  -d '{"email":"compta@menaraprefa.ma","password":"Menara2026!"}' >/dev/null
CODE="$(curl -s -b "$COMPTA_COOKIES" -o /dev/null -w '%{http_code}' "$BASE_URL/api/copilot/settings")"
test "$CODE" = "403" || { echo "ERREUR: /api/copilot/settings (COMPTABLE) a renvoyé $CODE (attendu 403)"; exit 1; }
echo "  GET /api/copilot/settings (COMPTABLE) -> 403 OK"

echo "✅ VERIFY_ALL_PASSED"
