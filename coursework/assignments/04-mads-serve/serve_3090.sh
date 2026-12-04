#!/usr/bin/env bash
set -euo pipefail
profile="${1:-baseline}"
server="${LLAMA_SERVER:-llama-server}"
model="${MODEL:?set MODEL to the target GGUF path}"
args=(--host 127.0.0.1 --port "${PORT:-18309}" --alias course-local --jinja -m "$model" -ngl 99)
case "$profile" in
  baseline) args+=(-c 16384 -np 1) ;;
  parallel2) args+=(-c 32768 -np 2) ;;
  draft)
    args+=(-c 16384 -np 1 --spec-type draft-dflash --spec-draft-model "${DRAFT_MODEL:?set DRAFT_MODEL to the compatible draft GGUF}" --spec-draft-ngl 99)
    ;;
  *) echo "usage: $0 {baseline|parallel2|draft}" >&2; exit 2 ;;
esac
exec "$server" "${args[@]}"
