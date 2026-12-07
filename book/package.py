"""Package the reading edition, keeping the exercises runnable offline."""

import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

BOOK = Path(__file__).resolve().parent
ROOT = BOOK.parent
LAB = ROOT / "coursework/assignments/01-mads-lens"
ARCHIVE_URL = "https://github.com/LudovicoYIN/CS2680-dev/blob/v0.1.0/"
LINK = re.compile(r"\]\(([^)]+)\)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output.resolve()
    files = set()
    for pattern in ("README.md", "index.html", "print.html", "chapter-*/README.md",
                    "chapter-*/index.html", "tryout/README.md", "tryout/index.html", "chapter-*/assets/*",
                    "practice/*.py", "build.cjs", "evidence.cjs", "evidence.js", "reader.css"):
        files.update(BOOK.glob(pattern))
    for directory in ("latency-exercise", "vendor"):
        files.update(p for p in (LAB / directory).iterdir() if p.is_file())

    workshop = BOOK / "chapter-01/workshop"
    for name in ("observe.py", "work.py", "reference.py", "report.css", "preview.html", "tree.html"):
        files.add(workshop / name)

    slides = ROOT / "doc/zh-doc/slides"
    files.update(slides.glob("*.html"))
    files.update(p for p in (slides / "assets").rglob("*") if p.is_file() and not p.name.startswith("."))
    for name in ("slides.js", "course.css", "assignment-slides.css", "seas-logo.png"):
        files.add(slides.parent / "_template" / name)
    for deck in slides.glob("*.html"):
        files.add(ROOT / "doc/origin-doc/slides" / deck.with_suffix(".pdf").name)

    markdown = {}
    for doc in sorted(p for p in files if p.suffix == ".md"):
        def packaged_link(match):
            href = match[1]
            if href.startswith(("http://", "https://", "#")):
                return match[0]
            target = (doc.parent / href.partition("#")[0]).resolve()
            relative = target.relative_to(ROOT)
            if not target.is_file():
                raise FileNotFoundError(target)
            if "results" in relative.parts:
                files.add(target)
            if target in files:
                return match[0]
            if relative.match("coursework/assignments/*/README.md"):
                return "](https://github.com/LudovicoYIN/CS2680-dev/blob/main/" + relative.as_posix() + ")"
            return "](" + ARCHIVE_URL + relative.as_posix() + ")"

        markdown[doc] = LINK.sub(packaged_link, doc.read_text(encoding="utf-8"))

    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for file in sorted(files):
            name = file.relative_to(ROOT).as_posix()
            if file in markdown:
                archive.writestr(name, markdown[file])
            else:
                archive.write(file, name)


if __name__ == "__main__":
    main()
