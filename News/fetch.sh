#!/bin/sh
# ニュースの見出しを集めて News/yyyy-mm-dd.md に書き出す。使い方: ./News/fetch.sh
# 初回だけ、ライブラリを入れる場所（News/.venv）を作る。
set -eu
cd "$(dirname "$0")/.."

VENV=News/.venv
if ! "$VENV/bin/python" -c "import feedparser" 2>/dev/null; then
  echo "初回の準備をしています..."
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install --quiet --disable-pip-version-check feedparser==6.0.11
fi

exec "$VENV/bin/python" .github/scripts/fetch_news.py
