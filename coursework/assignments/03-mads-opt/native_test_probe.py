"""Find up to two matching test modules from the original checkout and run them before retrying."""
from pathlib import Path
import subprocess
import sys
import tempfile


def git_paths(arguments):
    data = subprocess.check_output(["git", *arguments], stderr=subprocess.DEVNULL)
    return [Path(value.decode(errors="surrogateescape")) for value in data.split(b"\0") if value]


def choose_tests():
    changes = git_paths(["diff", "--name-only", "--diff-filter=AM", "-z", "HEAD", "--", "*.py"])
    original = git_paths(["ls-tree", "-r", "-z", "--name-only", "HEAD"])
    by_name = {}
    for path in original:
        if path.name.startswith("test_") or path.name.endswith("_test.py"):
            by_name.setdefault(path.name, []).append(path)
    selected = []
    root = Path.cwd().resolve()
    for path in changes:
        candidates = [*by_name.get(f"test_{path.name}", []), *by_name.get(f"{path.stem}_test.py", [])]
        candidates = [p for p in candidates if (root / p).resolve().is_relative_to(root) and (root / p).is_file()]
        if candidates:
            # Nearby tests win over unrelated modules that happen to have the same name.
            def distance(test):
                common = 0
                for a, b in zip(path.parent.parts, test.parent.parts):
                    if a != b:
                        break
                    common += 1
                return len(path.parent.parts) + len(test.parent.parts) - 2 * common, str(test)
            best = min(candidates, key=distance)
            if best not in selected:
                selected.append(best)
        if len(selected) == 2:
            break
    return selected


def main():
    tests = choose_tests()
    if not tests:
        print("No matching pre-existing Python test module was found.")
        return
    targets = [str(p) for p in tests]
    print("Pre-existing workspace tests: " + ", ".join(targets), flush=True)
    arguments = ["-q", "--tb=short", "--disable-warnings", "-p", "no:cacheprovider", *targets]
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", prefix=".course-check-", dir=Path.cwd()) as probe:
        probe.write("import pytest\n" + f"raise SystemExit(pytest.main({arguments!r}))\n")
        probe.flush()
        try:
            run = subprocess.run([sys.executable, "-I", "-B", "-c", sys.argv[1], probe.name],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, errors="replace", timeout=26)
        except subprocess.TimeoutExpired:
            print("Workspace pytest exceeded the 26-second diagnostic limit.")
            return
    print(f"Workspace pytest exit {run.returncode}.")
    print(run.stdout[-4000:])


if __name__ == "__main__":
    main()
