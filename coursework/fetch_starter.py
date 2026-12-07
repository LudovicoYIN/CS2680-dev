"""Download the selected Harvard starter archives for the local coursework labs."""
import argparse
import hashlib
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

CACHE = Path(__file__).resolve().parents[1] / ".course-cache" / "assignments"
CHECKSUMS = {
    "2": "b3c150a27dd774133f4f2f76c656c54d1c116c54d589fe37892ce2793e6a122a",
    "3": "6da8e16187337ee631532d7a01f67a44f5ac4903f6cb85ea6ebecb120c01ae87",
    "4": "5165475e1ae37b0581bcb2b1a17acef5d8839944ea0f0f6dc6f11f1e26a12b62",
    "5": "7f7e40f159968309f5e332ac26159b4b59d65ec40d2a4c187d8335cd23ee4e21",
}


def fetch(number):
    name = f"assignment{number}.tar.gz"
    target = CACHE / name
    expected = CHECKSUMS[number]
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == expected:
        return target

    url = f"https://cs2680.seas.harvard.edu/assignments/{name}"
    data = subprocess.check_output(["curl", "-fsSL", "--max-time", "45", "--retry", "2", url])
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{name} differs from the version used in the labs")
    CACHE.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=CACHE, delete=False) as temp:
        temp.write(data)
    Path(temp.name).replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", choices=CHECKSUMS, nargs="+", metavar="2–5")
    for number in parser.parse_args().numbers:
        print(fetch(number))
