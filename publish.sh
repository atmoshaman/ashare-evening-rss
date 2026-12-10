#!/usr/bin/env bash
# Add today's brief (posts/YYYY-MM-DD.md) if a source file is given, rebuild feed, push to GitHub Pages.
# Usage: publish.sh [path-to-brief.md]
set -euo pipefail
cd "$(dirname "$0")"
git pull -q --rebase origin main || true
if [ "${1:-}" != "" ]; then
  src="$1"
  date="$(basename "$src" .md)"
  if [[ ! "$date" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    date="$(grep -oE '202[0-9]-[0-9]{2}-[0-9]{2}' "$src" | head -1)"
  fi
  cp "$src" "posts/${date}.md"
fi
python3 build_feed.py
git add -A posts feed.xml index.html build_feed.py publish.sh .nojekyll *.html
if git diff --cached --quiet; then echo "nothing to push"; exit 0; fi
git -c user.name="atmoshaman" -c user.email="atmoshaman@users.noreply.github.com" commit -qm "A股盘后简报更新 $(TZ=Asia/Shanghai date '+%Y-%m-%d %H:%M')"
git pull -q --rebase origin main
git push -q origin main
echo "pushed"
