#!/bin/bash
# 安裝：只需要跑一次。更新程式後再跑一次也沒關係。
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="${AGENCY_DATA:-$HOME/保單資料抓取}"
umask 077
PY=""
for p in python3.13 python3.12 python3.11 python3.10 python3 /usr/bin/python3; do
  if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then PY="$p"; break; fi
done
[ -n "$PY" ] || { echo "❌ 找不到 Python 3.9 以上"; exit 1; }
if [ "$(uname)" = Darwin ] && [ ! -d "/Applications/Google Chrome.app" ]; then echo "❌ 請先安裝 Google Chrome"; exit 1; fi
mkdir -p "$DATA/設定"
VENV="$DATA/設定/python"
"$PY" -m venv "$VENV"
"$VENV/bin/pip" install -q --disable-pip-version-check -r "$HERE/requirements.txt"
CMD="$DATA/開啟選單.command"
printf '#!/bin/bash\nexec %q %q\n' "$VENV/bin/python" "$HERE/fetch.py" > "$CMD"
chmod 700 "$CMD"
echo "✅ 安裝完成。以後打開這個檔案就會出現選單：$CMD"
