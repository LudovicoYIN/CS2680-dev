"""Package the reading edition, keeping the exercises runnable offline."""

import argparse
import os
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

BOOK = Path(__file__).resolve().parent
ROOT = BOOK.parent
LAB = ROOT / "coursework/assignments/01-mads-lens"
REVISION = os.environ.get("COURSEBOOK_REVISION", "main")
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "LudovicoYIN/cs2680-zh")
ARCHIVE_URL = f"https://github.com/{REPOSITORY}/blob/{REVISION}/"
LINK = re.compile(r"\]\(([^)]+)\)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--release-source", action="store_true",
                        help="export a buildable textbook source tree with official links for the slides")
    args = parser.parse_args()
    output = args.output.resolve()
    files = set()
    for pattern in ("README.md", "index.html", "print.html", "chapter-*/README.md",
                    "chapter-*/index.html", "tryout/README.md", "tryout/index.html", "chapter-*/assets/*",
                    "practice/*.py", "build.cjs", "reader/*.cjs", "reader/*.js", "reader/*.css"):
        files.update(BOOK.glob(pattern))
    for directory in ("latency-exercise", "vendor"):
        files.update(p for p in (LAB / directory).iterdir() if p.is_file())

    workshop = BOOK / "chapter-01/workshop"
    for name in ("observe.py", "work.py", "reference.py", "report.css", "preview.html", "tree.html"):
        files.add(workshop / name)

    slides = ROOT / "doc/zh-doc/slides"
    if args.release_source:
        files.update(ROOT / name for name in (
            "README.md", ".gitignore", ".github/workflows/coursebook.yml",
            "book/BUILD.md", "book/package.py", "book/assets/cover.webp"))
        files.update((BOOK / "tests").glob("test_*"))
    elif slides.is_dir():
        files.update(slides.glob("*.html"))
        files.update(p for p in (slides / "assets").rglob("*") if p.is_file() and not p.name.startswith("."))
        for name in ("slides.js", "course.css", "assignment-slides.css", "seas-logo.png"):
            files.add(slides.parent / "_template" / name)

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
            fragment = href.partition("#")[2]
            return "](" + ARCHIVE_URL + relative.as_posix() + ("#" + fragment if fragment else "") + ")"

        content = doc.read_text(encoding="utf-8")
        if args.release_source:
            # Each numbered slide already has an adjacent link to the official PDF.
            content = re.sub(r"\[中文课件 · 第 [^\]]+\]\([^)]*/doc/zh-doc/slides/[^)]+\) · (?=\[原课)", "", content)
            content = re.sub(r"\[中文作业课件\]\([^)]*/doc/zh-doc/slides/([^/)]+)\.html\)",
                             r"[原课作业课件](https://cs2680.seas.harvard.edu/slides/\1.pdf)", content)
            if re.search(r"\]\([^)]*/doc/zh-doc/slides/", content):
                raise ValueError(f"Unmapped slide reference in {doc}")
        markdown[doc] = LINK.sub(packaged_link, content)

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
