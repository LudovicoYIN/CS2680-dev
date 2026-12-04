#!/usr/bin/env bash
set -euo pipefail
name="${1:?supply a case identifier}"
root="$(cd "$(dirname "$0")" && pwd)"
test -d "$root/tasks/$name"
mounts=(-v "$root/checks.py:/grader/checks.py:ro")
if [[ -n "${2:-}" ]]; then
  candidate="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
  test -f "$candidate"
  mounts+=(-v "$candidate:/grader/candidate.diff:ro")
fi
docker run --rm --network none "${mounts[@]}" --entrypoint sh "cs2680-mytest:$name" \
  -ec 'if [ -s /grader/candidate.diff ]; then git apply /grader/candidate.diff; fi; exec python /grader/checks.py "$1"' evaluator "$name"
