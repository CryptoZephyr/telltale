#!/usr/bin/env bash
# Usage: scripts/rename.sh <new_package_name> "<Display Name>"
# Renames the python package folder and the display name in the README.
set -e
new="$1"; disp="$2"
[ -n "$new" ] && [ -n "$disp" ] || { echo "usage: $0 <package> \"<Display Name>\""; exit 1; }
git mv canary "$new" 2>/dev/null || mv canary "$new"
grep -rl "canary" --include=*.py --include=*.md . | xargs -r sed -i "s/from canary/from $new/g; s/python3 -m canary/python3 -m $new/g; s/pytest canary/pytest $new/g"
sed -i "s/CANARY/$(echo "$disp" | tr a-z A-Z)/" "$new/demo.py"
sed -i "s/Canary/$disp/g" README.md "$new/README.md"
