"""Stage the original ten-task course runner with madsLoop pointed at a local model service."""
import argparse
import os
from pathlib import Path
import shutil
import tarfile
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="a new directory")
    parser.add_argument("--base-url", required=True, help="model API URL as seen inside a task container")
    parser.add_argument("--model", required=True, help="model identifier returned by that API")
    args = parser.parse_args()
    url = urlsplit(args.base_url)
    if url.scheme not in {"http", "https"} or not url.hostname or url.username or url.password or url.query or url.fragment:
        parser.error("Provide an HTTP(S) API base URL without credentials, a query or a fragment.")
    source = Path(__file__).resolve().parent
    archive = source.parents[2] / "doc/origin-doc/assignments/assignment2.tar.gz"
    dest = args.destination
    dest.mkdir()
    scripts = dest / "evaluation_scripts"
    scripts.mkdir()
    filenames = ("run_all.sh", "run_task.sh", "evaluate.sh", "make_patches.py",
                 "agent_task_input.json", "task_test.json")
    with tarfile.open(archive) as bundle:
        for name in filenames:
            member = bundle.getmember("assignment2/evaluation_scripts/" + name)
            with bundle.extractfile(member) as content, (scripts / name).open("xb") as writer:
                shutil.copyfileobj(content, writer)
            os.chmod(scripts / name, member.mode & 0o777)
    shutil.copy2(source / "docker_env.sh", dest)
    shutil.copy2(source / "madsLoop.py", dest / "course_agent.py")
    # The original run_task.sh forwards CS2680_API_KEY but not the custom endpoint or model.
    # The entry point is written only inside the requested local experiment.
    (dest / "madsLoop.py").write_text(
        "import os\nfrom pathlib import Path\nimport runpy\n\n"
        f"os.environ['COURSE_BASE_URL'] = {args.base_url!r}\n"
        f"os.environ['COURSE_MODEL'] = {args.model!r}\n"
        "runpy.run_path(str(Path(__file__).with_name('course_agent.py')), run_name='__main__')\n"
    )
    print(dest.resolve())


if __name__ == "__main__":
    main()
