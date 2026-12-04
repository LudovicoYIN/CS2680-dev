"""Remove overfull lines by testing approved single-word substitutions with pdflatex."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile


OVERFULL = re.compile(r"Overfull \\hbox \(([\d.]+)pt too wide\) in paragraph at lines (\d+)--(\d+)")
WORD = re.compile(r"(?<![A-Za-z'-])[A-Za-z]+(?![A-Za-z'-])")


def alternatives(dictionary):
    by_word = defaultdict(set)
    for family in dictionary.splitlines():
        words = {w.strip().lower() for w in family.split(",") if w.strip().isalpha()}
        for word in words:
            by_word[word].update(words - {word})
    return by_word


def measure(work, body):
    (work / "input.tex").write_bytes(body.encode())
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape",
                             "main.tex"], cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.STDOUT, timeout=30)
    text = (work / "main.log").read_text(errors="replace")
    if result.returncode:
        raise RuntimeError("pdflatex failed:\n" + text[-1600:])
    warnings = [(int(start), float(width)) for width, start, _ in OVERFULL.findall(text)]
    if text.count(r"Overfull \hbox") != len(warnings):
        raise ValueError("An overfull warning did not identify its source paragraph")
    return warnings


def search(directory, limit=800):
    original = (directory / "input.tex").read_bytes().decode()
    groups = alternatives((directory / "synonyms.txt").read_text())
    tokens = []
    for match in WORD.finditer(original):
        word = match.group()
        choices = groups.get(word.lower(), ())
        if not choices or not (word.islower() or word.istitle()):
            continue
        line = original.count("\n", 0, match.start()) + 1
        forms = sorted(w.capitalize() if word.istitle() else w for w in choices)
        tokens.append((match.start(), match.end(), line, word, forms))

    def render(edits):
        text = original
        for index in sorted(edits, reverse=True):
            start, end, *_ = tokens[index]
            text = text[:start] + edits[index] + text[end:]
        return text

    rng = random.Random(2680)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copyfile(directory / "main.tex", work / "main.tex")
        initial = measure(work, original)
        evaluations = 1
        current = {}
        warnings = initial
        while warnings:
            line, _ = max(warnings, key=lambda warning: warning[1])
            relevant = [i for i, token in enumerate(tokens) if token[2] == line]
            choices = [(i, word) for i in relevant for word in [tokens[i][3], *tokens[i][4]]
                       if word != current.get(i, tokens[i][3])]
            if not choices:
                raise RuntimeError(f"No permitted substitution on paragraph line {line}")
            rng.shuffle(choices)
            best = (len(warnings), sum(w for _, w in warnings), len(current))
            best_state = None
            for attempt in range(len(choices) + 120):
                changes = ([choices[attempt]] if attempt < len(choices)
                           else rng.sample(choices, min(3, len(choices))))
                trial = dict(current)
                for i, word in changes:
                    if word == tokens[i][3]:
                        trial.pop(i, None)
                    else:
                        trial[i] = word
                if evaluations >= limit:
                    raise RuntimeError(f"Search budget exhausted with {len(warnings)} warnings left")
                observed = measure(work, render(trial))
                evaluations += 1
                score = (len(observed), sum(w for _, w in observed), len(trial))
                if score < best:
                    best, best_state = score, (trial, observed)
                    if len(observed) < len(warnings) or not any(n == line for n, _ in observed):
                        break
                if attempt + 1 == len(choices) and best_state is not None:
                    break
            if best_state is None:
                raise RuntimeError(f"No improving replacement found on paragraph line {line}")
            current, warnings = best_state
        final = render(current)
        edits = [{"line": tokens[i][2], "original": tokens[i][3], "new": word}
                 for i, word in sorted(current.items())]
        return final, {"initial_overflow_pt": initial, "final_overfull": len(warnings),
                       "compilations": evaluations, "substitutions": edits}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("/app"))
    parser.add_argument("--limit", type=int, default=800)
    args = parser.parse_args()
    result, record = search(args.directory, args.limit)
    (args.directory / "input.tex").write_bytes(result.encode())
    print(json.dumps(record, indent=2))
