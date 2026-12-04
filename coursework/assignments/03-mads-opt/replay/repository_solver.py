"""Offline A3 diagnostic. Replay two of your own patches through the regular dispatcher.

Copy this file only to the src/ of a fresh single-task diagnostic checkout.
Place first.diff and second.diff beside it. The standard Agent still extracts,
evaluates, continues, selects, and (if necessary) restores the candidate.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def solve_repository(client, model, sandbox, instruction, logger, deadline=None, limit=32, start_turn=0):
    candidate = "second.diff" if start_turn else "first.diff"
    temporary = "/work/course-attempt.diff"
    if start_turn:
        # Both candidates are relative to the original base, not to one another.
        previous = (HERE / "first.diff").read_text()
        sandbox.write_text(temporary, previous)
        reversal = sandbox.exec(f"git apply --reverse {temporary}", timeout_s=30)
        if reversal["exit_code"]:
            raise RuntimeError("Cannot reverse the prior candidate: " + reversal["output"])
    sandbox.write_text(temporary, (HERE / candidate).read_text())
    applied = sandbox.exec(f"git apply {temporary}", timeout_s=30)
    if applied["exit_code"]:
        raise RuntimeError("Cannot apply the replay candidate: " + applied["output"])
    return start_turn + 1, "offline_candidate_replay"
