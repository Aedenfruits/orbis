#!/bin/sh
# ORBIS release with a pilot group (agreed 22 Dec 2026).
#   aedenorbis.com/        = main version, used by everyone
#   aedenorbis.com/pilot/  = next version, used by the pilot group for one day first
# Each release: yesterday's pilot version becomes the main version, and the newest
# tested work (branch next) becomes the new pilot version.
# Usage:  sh release.sh <N> "<short summary>"      (run only after the owner types "Release ORBIS vN to aedenorbis.com")
#         sh release.sh <N> "<summary>" --hotfix   (urgent: next goes to everyone AND the pilot at once, e.g. check-in broken)
set -e
N="$1"; MSG="$2"; MODE="$3"
[ -n "$N" ] && [ -n "$MSG" ] || { echo 'usage: sh release.sh <N> "<summary>" [--hotfix]'; exit 1; }
git fetch -q origin
git checkout -q -B rel origin/main
HADPILOT=0; [ -f pilot/index.html ] && HADPILOT=1 && cp pilot/index.html /tmp/orbis-prev-pilot.html
# take every file from next (tests, images, sw.js, test copy)
git checkout -q origin/next -- .
git show origin/next:index.html > /tmp/orbis-cand.html
mkdir -p pilot
cp /tmp/orbis-cand.html pilot/index.html
if [ "$MODE" = "--hotfix" ] || [ "$HADPILOT" = 0 ]; then
  cp /tmp/orbis-cand.html index.html            # everyone gets the newest version
else
  cp /tmp/orbis-prev-pilot.html index.html      # everyone gets yesterday's pilot version
fi
B=$(date +%s)000
for f in index.html test/index.html; do sed -i -E "s/(name=\"orbis-build\" content=\")[0-9]+/\1$B/" "$f"; done
sed -i -E "s/(name=\"orbis-build\" content=\")[0-9]+/\1$((B+1))/" pilot/index.html
CUR=$(grep -o "orbis-v[0-9]*" sw.js | head -1 | tr -dc 0-9); sed -i -E "s/orbis-v[0-9]+/orbis-v$((CUR+1))/" sw.js
for f in index.html pilot/index.html; do [ "$(grep -c 'name="orbis-build" content="[0-9]*"' "$f")" = 1 ] || { echo "build tag problem in $f"; exit 1; }; done
git add -A
git commit -q -m "Release v$N: $MSG

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push -q origin rel:main
# next continues from the new pilot version
git checkout -q -B next rel
cp pilot/index.html index.html
git commit -q -am "next starts from the v$N pilot version" || true
git push -q -f origin next
echo "RELEASED v$N  main build=$B  pilot build=$((B+1))  mode=${MODE:-normal}"
echo "Now: wait for the deploy (gh run list -L 1), then SQL: select public.release_ping('$((B+1))'); select public.release_ping('$B');"
