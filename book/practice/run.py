"""在仓库根目录用 Python 3 开始练习、检查样本并生成作品集。"""

import argparse
import copy
import hashlib
import inspect
import json
import os
import runpy
import sys
from pathlib import Path
from pprint import pformat
from tempfile import NamedTemporaryFile

import examples
from cases import ROOT, samples
from chapters import CHAPTERS


def pretty(value):
    return pformat(value, width=82, sort_dicts=False)


def replace_file(path, content):
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as f:
        f.write(content)
    os.replace(f.name, path)


def create_once(path, content):
    try:
        with path.open("x", encoding="utf-8") as f:
            f.write(content)
    except FileExistsError:
        pass


def start(directory, n):
    title, contract, question = CHAPTERS[n]
    directory.mkdir(parents=True, exist_ok=True)
    code = directory / f"ch{n:02}.py"
    note = directory / f"ch{n:02}.md"
    create_once(
        code,
        f'"""{title}。{contract}"""\n\n\ndef build(data):\n'
        "    # 将下一行替换为自己的解法。\n    raise NotImplementedError\n",
    )
    create_once(note, "")
    source, value, expected = samples(n)[0]
    print(
        f"{title}\n{contract}\n样本来源　{source}\n输入\n{pretty(value)}\n预期\n{pretty(expected)}"
    )
    print(f"编辑 {code}\n学习笔记 {note}\n{question}")


def reading_hint(n):
    path = ROOT / f"book/chapter-{n:02}/README.md"
    section = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line[3:]
        if line.startswith("**卡住时**　"):
            return f"{section}　{line.split('　', 1)[1]}"
    raise ValueError(f"第 {n} 章缺少练习提示")


def same_result(actual, expected):
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(same_result(a, e) for a, e in zip(actual, expected))
        )
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and actual.keys() == expected.keys()
            and all(same_result(actual[k], v) for k, v in expected.items())
        )
    if isinstance(expected, bool) or isinstance(actual, bool):
        return type(actual) is type(expected) and actual == expected
    return actual == expected


def fingerprint(code, cases):
    digest = hashlib.sha256(code.read_bytes())
    digest.update(json.dumps(cases, ensure_ascii=False, sort_keys=True).encode())
    return digest.hexdigest()


def check(directory, n):
    code = directory / f"ch{n:02}.py"
    if not code.is_file():
        print(f"先运行 start {n:02} 创建练习文件。")
        return False
    cases = samples(n)
    results = []
    signature = fingerprint(code, cases)
    try:
        build = runpy.run_path(str(code))["build"]
        for source, value, expected in cases:
            actual = build(copy.deepcopy(value))
            if not same_result(actual, expected):
                print(
                    f"待修改　{source}\n输入\n{pretty(value)}\n预期 {pretty(expected)}\n实际 {pretty(actual)}"
                )
                print(f"复核线索　{reading_hint(n)}")
                return False
            results.append([source, actual])
            print(f"通过　{source}　{pretty(actual)}")
    except NotImplementedError:
        print(f"请先在 {code} 实现 build(data)。可用 example {n:02} 对照。")
        return False
    except Exception as error:  # noqa: BLE001 - arbitrary learner code may fail here.
        print(f"检查中断　{type(error).__name__}　{error}\n复核线索　{reading_hint(n)}")
        return False
    receipt = {"fingerprint": signature, "results": results}
    replace_file(directory / f"ch{n:02}.json", json.dumps(receipt, ensure_ascii=False, indent=2))
    print(f"已核对 {len(results)} 组输入。{CHAPTERS[n][2]}")
    return True


def report(directory):
    directory.mkdir(parents=True, exist_ok=True)
    body = []
    passed = 0
    for n, (title, contract, question) in CHAPTERS.items():
        stem = f"ch{n:02}"
        code = directory / (stem + ".py")
        receipt = directory / (stem + ".json")
        note = directory / (stem + ".md")
        body.extend([f"## {n:02}　{title}", ""])
        if not code.exists():
            body.extend(["尚未开始。", ""])
            continue
        try:
            record = json.loads(receipt.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            record = {}
        if record.get("fingerprint") == fingerprint(code, samples(n)):
            passed += 1
            body.append(f"已核对 {len(record['results'])} 组输入。[我的解法]({code.name})")
            body.append("")
            for source, result in record["results"]:
                body.append(f"- {source} → `{json.dumps(result, ensure_ascii=False)}`")
        else:
            body.append(f"待核对。运行 `python3 book/practice/run.py check {n:02}`。")
        reflection = note.read_text(encoding="utf-8").strip() if note.exists() else ""
        body.extend(["", question, "", reflection or "（我的解释待填写）", ""])
    output = directory / "作品集.md"
    header = (
        f"# 我的 CS2680 作品集\n\n已通过本章样本检查　{passed}/24 章。学习笔记由作者自行解释。\n\n"
    )
    replace_file(output, header + "\n".join(body))
    print(f"{passed}/24 章已核对。{output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT / "my-course", help="个人练习目录")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in [
        ("start", "建立工作文件并展示样本"),
        ("check", "检查自己的函数"),
        ("hint", "查看本章复核线索"),
        ("example", "显示本章参考解法"),
    ]:
        cmd = commands.add_parser(name, help=description)
        cmd.add_argument("chapter", type=int, choices=CHAPTERS, metavar="1–24")
    commands.add_parser("report", help="汇总已核对的结果与自己的解释")
    args = parser.parse_args()
    if args.command == "report":
        report(args.workspace)
    elif args.command == "start":
        start(args.workspace, args.chapter)
    elif args.command == "hint":
        print(reading_hint(args.chapter))
    elif args.command == "check":
        if check(args.workspace, args.chapter):
            return 0
        receipt = args.workspace / f"ch{args.chapter:02}.json"
        receipt.unlink(missing_ok=True)
        return 1
    else:
        function = getattr(examples, f"chapter_{args.chapter:02}")
        print(inspect.getsource(function).replace(function.__name__, "build", 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
