#!/usr/bin/env bash
# Post-deploy smoke gate — curl canonical live URLs; optional Telegram alert on fail.
set -euo pipefail

SITE="${1:-com}"
FAIL=0
FAILED=()

check_url() {
  local url="$1"
  local code
  # Retry transient network failures (2026-10-08: one "Connection reset by peer" on
  # sitemap.xml failed a good deploy). A real outage still fails all 3 tries.
  local try
  for try in 1 2 3; do
    code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 25 -L "$url" 2>/dev/null)" || true
    [ -n "$code" ] || code="000"
    [[ "$code" =~ ^2 ]] && break
    [ "$try" -lt 3 ] && sleep $((try * 5))
  done
  if [[ "$code" =~ ^2 ]]; then
    echo "OK  $code  $url"
  else
    echo "FAIL $code  $url" >&2
    FAIL=1
    FAILED+=("$code $url")
  fi
}

notify_telegram() {
  local body="$1"
  local token="${TELEGRAM_BOT_TOKEN:-${BOT_TOKEN:-}}"
  local chat="${TELEGRAM_CHAT_ID:-454000856}"
  [[ -n "$token" ]] || return 0
  curl -sS -X POST "https://api.telegram.org/bot${token}/sendMessage" \
    --data-urlencode "chat_id=${chat}" \
    --data-urlencode "text=${body}" >/dev/null || true
}

case "$SITE" in
  com)
    URLS=(
      "https://usmcmin.com/"
      "https://usmcmin.com/citizen.html"
      "https://usmcmin.com/citizen-table.html"
      "https://usmcmin.com/find-my-reps.html"
      "https://usmcmin.com/changelog.html"
      "https://usmcmin.com/sitemap.xml"
      "https://usmcmin.com/robots.txt"
      "https://usmcmin.com/sw.js"
      "https://usmcmin.com/assets/css/main.min.css"
      "https://usmcmin.com/assets/js/main.js"
      "https://usmcmin.com/data/index.json"
      "https://usmcmin.com/data/states/va.json"
      "https://usmcmin.com/assets/og/og-citizen.jpg"
      "https://usmcmin.com/family-captain.html"
      "https://usmcmin.com/money-mindset.html"
      "https://usmcmin.com/assets/js/money-mindset.js"
      "https://usmcmin.com/fitness/mindset.html"
      "https://usmcmin.com/credentials.html"
      "https://usmcmin.com/assets/certs/cert-symbis.jpg"
      "https://usmcmin.com/assets/certs/cert-cpr-aed.jpg"
      "https://usmcmin.com/fitness/mindset-rubric.json"
      "https://usmcmin.com/fitness/fitness-intake.html"
      "https://usmcmin.com/ai-boot-camp.html"
    )
    LABEL="usmcmin.com"
    ;;
  *)
    echo "Unknown site: $SITE (use com)" >&2
    exit 2
    ;;
esac

echo "== post-deploy smoke: $LABEL (${#URLS[@]} URLs) =="
for u in "${URLS[@]}"; do
  check_url "$u"
done

if [[ "$FAIL" -ne 0 ]]; then
  msg="Deploy smoke FAIL ($LABEL): ${#FAILED[@]} URL(s) bad. First: ${FAILED[0]}"
  notify_telegram "$msg"
  echo "$msg" >&2
  exit 1
fi

echo "PASS: all ${#URLS[@]} smoke URLs OK ($LABEL)"
