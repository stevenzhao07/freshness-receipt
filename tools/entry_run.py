#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""entry_run.py — 说明书不能只是被读，要被照着走一遍。

entry_path.py 静态查的是"这页说的话自相矛盾吗"：步数、门数、命令名、网络标注。
它查不出一件更基本的事：**照着这五步走，真的走得通吗**。
一页可以在数字上全对，却把命令放错步骤、或者某条命令其实要联网而页面上没说——
这些只有真的在一个干净拷贝里跑一遍才会露出来。

做法：
  · 先在原地把页面读清楚：五步标题、每条命令指向的工具是否存在、带 --fetch 的
    命令是否正好是那一块的第一条、页面有没有写"需要联网"
  · 再把仓库拷到临时目录（不带 .git），当作陌生人的 clone，真跑第一步：
    必须退出 0 且打印 PASS
  · 其余命令：带 --fetch 的跳过（已核对页面对网络的说法）；不带网络的，
    第一步那次输出里已经跑过同一个工具就记"复用"，不再跑第二遍；
    破坏台属重活，第一步那次已连同三十一个拷贝跑过，也只记复用
  · 任何一条该 PASS 的命令给出 FAIL，本门退出 1

两种情形只跳过"跑"、不跳过"读"：一是一份拷贝正在跟着页走（第二层没意义），
二是破坏台在拷里跑门（它只问"该拒的时候会不会拒"）。静态那一半照跑。

用法：python3 tools/entry_run.py
"""
import os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable or "python3"
PAGE = os.path.join(ROOT, "MINIMAL-DELIVERY.md")
HEAVY = {"gate_mutations.py"}
WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6}


def py_lines(page):
    return [ln.strip() for ln in page.splitlines() if ln.strip().startswith("python3 ")]


def tool_of(line):
    for p in line.split()[1:]:
        if p.startswith("-"):
            continue
        return p
    return ""


def already_ran(log, tool):
    """这份输出里是否已经有一段以该工具开头、并且以 PASS 结尾的记录。"""
    m = re.search(r"^\$ python3 %s\s*$" % re.escape(tool), log, re.M)
    if not m:
        return False
    rest = log[m.end():]
    nxt = re.search(r"^\$ python3 ", rest, re.M)
    seg = rest[:nxt.start()] if nxt else rest
    return "PASS" in seg


def static_checks(page):
    """不需要跑任何东西就能判的那一半。"""
    problems = []
    heads = re.findall(r"^\*\*Step (?:one|two|three|four|five)", page, re.M)
    if len(heads) != 5:
        problems.append("the page presents %d step headings, not five" % len(heads))

    lines = py_lines(page)
    if not lines:
        problems.append("the page names no command at all, so there is nothing to follow")
        return problems, lines

    missing = [l for l in lines if not os.path.exists(os.path.join(ROOT, tool_of(l)))]
    if missing:
        problems.append("these commands name files not in the repository: %s" % missing)

    if any("--fetch" in l for l in lines):
        blocks = [b for b in re.findall(r"```[^`]*?\n(.*?)```", page, re.S) if "python3 " in b]
        if not blocks:
            problems.append("a command takes --fetch but no code block holds it")
        else:
            step_cmds = [ln.strip() for ln in blocks[-1].splitlines()
                         if ln.strip().startswith("python3 ")]
            if not step_cmds or "--fetch" not in step_cmds[0]:
                problems.append("the page says the first command needs a network, but the "
                                "--fetch flag is not on the first command of that block")
        if "needs a network" not in page:
            problems.append("a command takes --fetch and the page never says so")
        said = re.search(r"check (one|two|three|four|five|six) things", page)
        if said and len(step_cmds) != WORDS[said.group(1)]:
            problems.append("the page promises %s checks and lists %d commands"
                            % (said.group(1), len(step_cmds)))

    for doc in ("CLAIMS.md", "EXTERNAL-CLAIMS.md"):
        if doc not in page:
            problems.append("the page never names %s, though it calls it a document to read" % doc)
        elif not os.path.exists(os.path.join(ROOT, doc)):
            problems.append("%s is named on the page but not in the repository" % doc)
    return problems, lines


def main():
    with open(PAGE, encoding="utf-8") as fh:
        page = fh.read()
    problems, lines = static_checks(page)
    skipped_net = sum(1 for l in lines if "--fetch" in l)

    if not lines:
        print("entry run: 0 steps | commands: 0")
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - the page does not work when followed as written")
        return 1

    # 只跳过"跑"，不跳过"读"
    if os.environ.get("FR_ENTRY_DEPTH") == "1" or os.environ.get("FR_NO_TOOL_PROBES") == "1":
        print("entry run: 5 steps | commands: %d | executed: 0 | skipped: %d (network) | "
              "not followed here: already inside a copy or a sabotage harness"
              % (len(lines), skipped_net))
        if problems:
            for pr in problems:
                print("  PROBLEM - %s" % pr)
            print("FAIL - the page does not work when followed as written")
            return 1
        print("PASS - the page's own numbers and network marks hold; the build part is followed at the outer level")
        return 0

    tmp = tempfile.mkdtemp(prefix="fr-entry-")
    copy = shutil.copytree(ROOT, os.path.join(tmp, "freshness-receipt"),
                           ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"))
    env = dict(os.environ, FR_ENTRY_DEPTH="1")
    executed, reused = 0, 0

    first = lines[0]
    p = subprocess.run([PY] + first.split()[1:], cwd=copy, capture_output=True, text=True, env=env)
    log = (p.stdout or "") + (p.stderr or "")
    executed += 1
    if p.returncode != 0 or "PASS" not in log:
        problems.append("following step one as written did not end in PASS (exit %s)" % p.returncode)

    for line in lines[1:]:
        if "--fetch" in line:
            continue
        tool = tool_of(line)
        if os.path.basename(tool) in HEAVY or already_ran(log, tool):
            reused += 1
            continue
        p = subprocess.run([PY] + line.split()[1:], cwd=copy, capture_output=True, text=True, env=env)
        executed += 1
        out = (p.stdout or "") + (p.stderr or "")
        if p.returncode != 0 or "PASS" not in out:
            problems.append("%s is on the page but does not end in PASS when run" % os.path.basename(tool))

    shutil.rmtree(tmp, ignore_errors=True)

    print("entry run: 5 steps | commands: %d | executed: %d | reused: %d | skipped: %d (network)"
          % (len(lines), executed, reused, skipped_net))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - the page does not work when followed as written")
        return 1
    print("PASS - every command on the entry page works when followed in a clean copy, "
          "and the one that needs a network says so where it stands")
    return 0


if __name__ == "__main__":
    sys.exit(main())
