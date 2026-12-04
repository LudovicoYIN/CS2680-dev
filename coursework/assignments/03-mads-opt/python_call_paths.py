"""Show possible local Python call paths near a candidate patch, without importing the project."""
import ast
from collections import defaultdict
from pathlib import Path
import re
import subprocess


def changed_lines(root, path):
    patch = subprocess.check_output(["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", path],
                                    cwd=root, text=True, errors="replace")
    return [(int(start), int(start) + max(int(count or 1), 1) - 1)
            for start, count in re.findall(r"^@@ -[\d,]+ \+(\d+)(?:,(\d+))? @@", patch, re.MULTILINE)]


def load_tree(root, path):
    src = (root / path).resolve()
    if not src.is_relative_to(root) or not src.is_file() or src.stat().st_size > 500_000:
        return None
    try:
        return ast.parse(src.read_bytes())
    except (SyntaxError, ValueError):
        return None


def call_paths(root):
    root = root.resolve()
    paths = subprocess.check_output(["git", "diff", "--name-only", "--diff-filter=AM", "-z",
                                     "HEAD", "--", "*.py"], cwd=root).decode(errors="surrogateescape")
    changed = [Path(p) for p in paths.split("\0") if p][:8]
    trees = {}
    hunks = {}
    for path in changed:
        tree = load_tree(root, path)
        if tree is None:
            continue
        trees[path] = tree
        hunks[path] = changed_lines(root, path)
        for entry in tree.body:
            if not isinstance(entry, ast.ImportFrom) or not entry.module or entry.level:
                continue
            module = Path(*entry.module.split("."))
            for candidate in (module.with_suffix(".py"), module / "__init__.py"):
                if candidate not in trees and len(trees) < 32:
                    imported = load_tree(root, candidate)
                    if imported is not None:
                        trees[candidate] = imported
    functions = {}
    by_name = defaultdict(list)
    frontier = []
    for path, tree in trees.items():
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            where = f"{path}:{node.lineno} {node.name}"
            functions[where] = node
            by_name[node.name].append(where)
            if any(a <= node.end_lineno and b >= node.lineno for a, b in hunks.get(path, [])):
                frontier.append(where)
    seen = set()
    output = []
    for depth in (1, 2):
        following = set()
        for caller in sorted(set(frontier) - seen):
            node = functions[caller]
            for expr in ast.walk(node):
                if not isinstance(expr, ast.Call):
                    continue
                name = getattr(expr.func, "id", None) or getattr(expr.func, "attr", None)
                for target in by_name.get(name, [])[:3]:
                    if target != caller:
                        following.add(target)
                        output.append(f"{depth} | {caller} -> {target}")
        seen.update(frontier)
        frontier = following
    return list(dict.fromkeys(output))


if __name__ == "__main__":
    print("\n".join(call_paths(Path.cwd())))
