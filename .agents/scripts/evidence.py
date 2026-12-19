#!/usr/bin/env python3
"""按任务卡记录验证进程的原始退出码、日志和源码摘要，供执行方生成交付索引。"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time


def read_fields(path):
    text = Path(path).read_text()
    fields = dict(re.findall(r"^- \*\*([^*]+)\*\*: `([^`\n]+)`", text, re.M))
    fields.setdefault("Step", "single")
    return fields


def read_card():
    fields = read_fields(".agents/TASK.md")
    patterns = {
        "Task ID": r"T-\d+",
        "Dispatch": r"\d{8}T\d{6}Z",
        "Round": r"[1-9]\d*",
        "Status": r"READY|NEEDS_FIX",
        "Checks": r"[a-zA-Z0-9_-]+(?: [a-zA-Z0-9_-]+)*",
    }
    for key, pattern in patterns.items():
        if not re.fullmatch(pattern, fields.get(key, "")):
            raise ValueError(f"任务卡字段缺失或不可执行 {key}")
    return fields


def git(*args):
    return subprocess.check_output(["git", *args])


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def snapshot(paths):
    # HEAD 加最终工作树差异同时覆盖暂存与未暂存变更。新增文件要读内容，不能只看文件名。
    sha = hashlib.sha256(git("rev-parse", "HEAD"))
    sha.update(git("diff", "--no-ext-diff", "--no-textconv", "--binary", "HEAD", "--", *paths))
    others = git("ls-files", "-zo", "--exclude-standard", "--", *paths)
    for raw in sorted(others.split(b"\0")[:-1]):
        path = Path(os.fsdecode(raw))
        sha.update(raw + b"\0" + str(path.lstat().st_mode).encode() + b"\0")
        if path.is_symlink():
            sha.update(os.readlink(raw))
        elif path.is_file():
            sha.update(digest(path).encode())
        else:
            raise ValueError(f"无法记录未跟踪路径 {path}")
    return sha.hexdigest()


def save(path, record):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def run(card, folder, key, paths, command):
    if key not in card["Checks"].split() or not command:
        raise ValueError("请使用任务卡 Checks 中的名称，后接 -- 和命令")
    if any(not Path(p).exists() or Path(p).is_absolute() or ".." in Path(p).parts
           or p.startswith(":") for p in paths):
        raise ValueError("范围必须是仓库内存在的相对路径")
    (folder / "summary.md").unlink(missing_ok=True)
    stamp = time.time_ns()
    item = folder / f"{stamp}-{key}.json"
    log = item.with_suffix(".log")
    record = {
        "task": card["Task ID"], "dispatch": card["Dispatch"], "round": int(card["Round"]),
        "check": key, "command": command, "paths": paths, "before": snapshot(paths),
        "head": git("rev-parse", "HEAD").decode().strip(),
        "start": datetime.now(timezone.utc).isoformat(), "exit": None,
    }
    # 中断时保留未完成记录，防止汇总回退到上次成功。
    save(item, record)
    print(f"记录 {key} → {log}", flush=True)
    with log.open("xb") as stream:
        try:
            code = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT).returncode
        except OSError as error:
            stream.write(f"{error}\n".encode())
            code = 127
    record.update(exit=code, end=datetime.now(timezone.utc).isoformat(),
                  after=snapshot(paths), log_sha256=digest(log))
    save(item, record)
    with log.open("rb") as stream:
        stream.seek(max(0, log.stat().st_size - 8192))
        print(stream.read().decode(errors="replace"))
    print(f"{key} exit={code} 记录 {item}")
    if code:
        return code if code > 0 else 128 - code
    if record["before"] != record["after"]:
        print("执行期间源码变化，证据已过期")
        return 1
    return 0


def summarize(card, folder):
    summary = folder / "summary.md"
    summary.unlink(missing_ok=True)
    latest = {}
    for item in sorted(folder.glob("*.json")):
        record = json.loads(item.read_text())
        latest[record["check"]] = (item, record)
    lines = [f'# {card["Task ID"]} / {card["Dispatch"]} / 第 {card["Round"]} 轮']
    passed = True
    cache = {}
    for key in card["Checks"].split():
        if key not in latest:
            lines.append(f"- {key} 缺失")
            passed = False
            continue
        item, record = latest[key]
        log = item.with_suffix(".log")
        paths = tuple(record["paths"])
        if paths not in cache:
            cache[paths] = snapshot(paths)
        number = record["round"]
        current = int(card["Round"])
        if (record["dispatch"] != card["Dispatch"] or record["task"] != card["Task ID"]
                or number > current):
            result = "任务不符"
        elif record["exit"] is None:
            result = "中断"
        elif record["exit"] != 0:
            result = "失败"
        elif not log.is_file() or digest(log) != record["log_sha256"]:
            result = "日志缺失或变化"
        elif not record["before"] == record["after"] == cache[paths]:
            result = "过期"
        else:
            result = "本轮通过" if current == number else "沿用通过"
        passed &= result.endswith("通过")
        lines.extend([
            f'- {key} {result}（第 {number} 轮，exit={record["exit"]}）',
            f'  - `{shlex.join(record["command"])}`',
            f'  - {record["start"]}，范围 `{", ".join(paths)}`，摘要 `{record["before"]}`',
            f"  - `{item}` / `{log}`",
        ])
    summary.write_text("\n".join(lines) + "\n")
    print(summary.read_text(), summary)
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", action="append", help="限定相关源码，可重复，默认整个仓库")
    parser.add_argument("action", choices=["run", "summary"])
    parser.add_argument("key", nargs="?")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    card = read_card()
    folder = Path("log/verify/evidence") / card["Task ID"] / card["Dispatch"]
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.action == "summary":
        return summarize(card, folder)
    return run(card, folder, args.key, args.path or ["."], args.command)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"记录失败 {exc}")
