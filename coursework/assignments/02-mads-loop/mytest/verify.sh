#!/usr/bin/env bash
set -euo pipefail
name="${1:?supply a case identifier}"
root="$(cd "$(dirname "$0")" && pwd)"
test -d "$root/tasks/$name"
mounts=(-v "$root/checks.py:/grader/checks.py:ro"
        -v "$root/task_test.json:/grader/task_test.json:ro"
        -v "$root/grade_mytest.py:/grader/grade_mytest.py:ro")
if [[ -n "${2:-}" ]]; then
  candidate="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
  test -f "$candidate"
  mounts+=(-v "$candidate:/grader/candidate.diff:ro")
fi
docker run --rm --network none "${mounts[@]}" --entrypoint python "cs2680-mytest:$name" \
  /grader/grade_mytest.py "$name"
