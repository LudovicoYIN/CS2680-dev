"""Run independent classroom cases through the exact re.findall interface."""
import argparse
import calendar
import ipaddress
import json
import re
from pathlib import Path

CASES = {
    "two dates, trailing message": ("192.0.2.8 at 1802-10-31 then 2424-04-30 done", ["2424-04-30"]),
    "date before address": ("From 2004-02-29, route via 203.0.113.9.", ["2004-02-29"]),
    "last valid date": ("8.1.2.3: 2001-02-29; invalid 2001-02-30", ["2001-02-29"]),
    "month lengths": ("8.1.2.3 2004-01-31 2004-04-31 2004-11-00", ["2004-01-31"]),
    "alphanumeric adjacency": ("X8.1.2.3 on 2025-06-20\n8.1.2.3 on 2025-06-20Z", []),
    "unicode letter adjacency": ("图8.1.2.3 2024-06-30\n8.1.2.3 图2024-06-30", []),
    "underscore delimiter": ("_8.1.2.3_ _2025-04-30_", ["2025-04-30"]),
    "leading zero or out of range": ("008.1.2.3: 2025-06-20\n1.2.3.256: 2025-06-20", []),
    "independent lines": ("8.1.2.3\n2002-03-31", []),
    "multiple matching lines": ("0.0.0.0: 2002-03-31\nno address\n2525-12-31 via 255.255.255.255", ["2002-03-31", "2525-12-31"]),
    "part of longer number": ("1.2.3.4 on 1134-12-1234", []),
}


def evaluate(pattern):
    compiled = re.compile(pattern.strip(), re.MULTILINE)
    rows = []
    for name, (sample, expected) in CASES.items():
        actual = compiled.findall(sample)
        rows.append(dict(name=name, sample=sample, expected=expected, actual=actual,
                         passed=actual == expected))
    return dict(capture_groups=compiled.groups, passed=sum(row["passed"] for row in rows),
                total=len(rows), cases=rows)


def sweep(pattern):
    compiled = re.compile(pattern.strip(), re.MULTILINE)
    counts = {}
    first_errors = {}

    def check(family, line, expected):
        summary = counts.setdefault(family, {"correct": 0, "total": 0})
        actual = compiled.findall(line)
        summary["total"] += 1
        if actual == expected:
            summary["correct"] += 1
        elif family not in first_errors:
            first_errors[family] = dict(sample=line, expected=expected, actual=actual)

    for month in range(14):
        for day in range(33):
            date = f"1789-{month:02}-{day:02}"
            valid = 1 <= month <= 12 and 1 <= day <= calendar.monthrange(2000, month)[1]
            check("calendar", f"192.0.2.11 event {date}", [date] if valid else [])

    for position in range(4):
        for octet in [str(n) for n in range(301)] + ["00", "01", "001", "099"]:
            parts = ["7", "8", "9", "10"]
            parts[position] = octet
            address = ".".join(parts)
            try:
                ipaddress.IPv4Address(address)
                valid = True
            except ipaddress.AddressValueError:
                valid = False
            check("octets", f"{address} 2025-07-31", ["2025-07-31"] if valid else [])
    return dict(counts=counts, first_errors=first_errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pattern", type=Path)
    parser.add_argument("--sweep", action="store_true", help="also check month lengths and octet boundaries")
    args = parser.parse_args()
    result = evaluate(args.pattern.read_text())
    if args.sweep:
        result["sweep"] = sweep(args.pattern.read_text())
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(result["passed"] != result["total"] or bool(result.get("sweep", {}).get("first_errors")))
