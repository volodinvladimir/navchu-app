#!/usr/bin/env bash
# Конфіг Firebase для push (kabinet/docs/push.md): кладе файл платформи з секрету сховища перед збіркою.
#   android — GOOGLE_SERVICES_JSON       → android/app/google-services.json
#   ios     — GOOGLE_SERVICE_INFO_PLIST  → ios/App/App/GoogleService-Info.plist
# Секрету немає, а файл уже на місці (локальна збірка; у git він у .gitignore) — беремо його. Немає ні того, ні того — збірка йде як до push, з чітким
# попередженням у лозі (застосунок працює без сповіщень). Секрет є, але зіпсований — зупиняємось: тиха збірка без push гірша.
# Вміст файлів у лог не виводимо.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  android) VAR=GOOGLE_SERVICES_JSON; OUT=android/app/google-services.json ;;
  ios) VAR=GOOGLE_SERVICE_INFO_PLIST; OUT=ios/App/App/GoogleService-Info.plist ;;
  *) echo "Вкажіть платформу: android або ios"; exit 2 ;;
esac
VAL="${!VAR:-}"
if [ -n "$VAL" ]; then
  printf '%s' "$VAL" > "$OUT"
  if [ "$1" = android ]; then
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert any(c["client_info"]["android_client_info"]["package_name"]=="online.navchu.app" for c in d["client"])' "$OUT" \
      || { echo "::error title=Конфіг Firebase::$VAR — не google-services.json для online.navchu.app"; exit 1; }
  else
    plutil -lint "$OUT" >/dev/null && [ "$(plutil -extract BUNDLE_ID raw "$OUT")" = online.navchu.app ] \
      || { echo "::error title=Конфіг Firebase::$VAR — не GoogleService-Info.plist для online.navchu.app"; exit 1; }
  fi
  echo "Конфіг Firebase ($1): із секрету $VAR"
elif [ -f "$OUT" ]; then
  echo "Конфіг Firebase ($1): наявний файл"
else
  echo "::warning title=Push вимкнено::Немає секрету $VAR — $1 збирається БЕЗ push-сповіщень (решта застосунку як була)"
fi
