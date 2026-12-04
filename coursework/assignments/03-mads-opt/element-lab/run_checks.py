"""Apply candidate patches in an offline disposable image and run the classroom Jest checks."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile


def main():
    here = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("patches", type=Path, nargs="*")
    cli.add_argument("--archive", type=Path, default=here.parents[3] / "doc/origin-doc/assignments/assignment3.tar.gz")
    cli.add_argument("--export", type=Path, help="save the combined production diff at a new path")
    args = cli.parse_args()
    with tarfile.open(args.archive) as archive:
        task = json.load(archive.extractfile("assignment3/starter_code/evaluation_scripts/agent_task_input.json"))["4"]
    container = subprocess.check_output(["docker", "run", "-d", "--network", "none", "--cpus", "1",
                                         "--memory", "3g", "--entrypoint", "sh", task["docker_image"],
                                         "-c", "exec sleep infinity"], text=True).strip()
    try:
        def execute(*command, **options):
            return subprocess.run(["docker", "exec", "-i", "-w", "/app", container, *command], **options)

        commit = execute("git", "rev-parse", "HEAD", capture_output=True, text=True, check=True).stdout.strip()
        if commit != task["base_commit"]:
            raise RuntimeError(f"Expected {task['base_commit']}, got {commit}")
        for patch in args.patches:
            execute("git", "apply", "-", input=patch.read_bytes(), check=True)
        if args.export:
            diff = execute("git", "diff", "--no-ext-diff", capture_output=True, check=True)
            with args.export.open("xb") as stream:
                stream.write(diff.stdout)
        test = "classroom-session-test.tsx"
        subprocess.run(["docker", "cp", here / test, f"{container}:/app/test/{test}"], check=True)
        # Reuse the pinned project's recorder fixture in a separate temporary test file.
        folder = "test/voice-broadcast/models/"
        original = execute("cat", folder + "VoiceBroadcastRecording-test.ts", capture_output=True, text=True, check=True).stdout
        marker = '        it("should be in Started state",'
        if original.count(marker) != 1:
            raise ValueError("Recording fixture does not match the pinned project version")
        expanded = original.replace(marker, (here / "recording-case.ts").read_text() + marker)
        sibling = folder + "ClassroomRecording-test.ts"
        execute("sh", "-c", 'cat > "$1"', "sh", sibling, input=expanded.encode(), check=True)
        return execute("./node_modules/.bin/jest", "--runInBand", "--testNamePattern=classroom:",
                       "--runTestsByPath", f"test/{test}", sibling).returncode
    finally:
        subprocess.run(["docker", "rm", "-f", container], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    raise SystemExit(main())
