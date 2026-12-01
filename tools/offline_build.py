#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""offline_build.py — "这一步不联网"也是一句话，也得有人核。

入口页第一句就写着：nothing below needs an account, a network, or a secret。
此后三十几道门没有一道问过这句：真的有工具在偷偷联网吗？真的有人在读密钥吗？
（`citation_rescan.py --fetch` 是页上明说要联网的那一条，不在本门管辖内。）

本门做四件事，全都不需要网络：
  1. 页上必须仍然写着这句"不要账号、不要网络、不要密钥"——这句话被删了，本门无从核起，也算红
  2. 对 verify_all 真正执行的每个工具做 AST 扫描：谁 import 了 urllib.request / http.client /
     socket / requests / ftplib / smtplib / telnetlib / ssl，谁就必须自己带 --fetch 旗，
     并且 verify_all 调它时必须是不带旗的（否则就是"总验默认联网"）
  3. 带网络能力的工具，在无旗条件下真跑一次：必须 PASS，证明它默认真的不出去
  4. 源码里不许出现密钥样子的路径或前缀（.secrets / gh_token / GITHUB_TOKEN / sk- 开头）

用法：python3 tools/offline_build.py
"""
import ast, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable or "python3"
PAGE = os.path.join(ROOT, "MINIMAL-DELIVERY.md")
VERIFY = os.path.join(ROOT, "tools", "verify_all.py")

NET_MODULES = {"urllib.request", "http.client", "socket", "requests",
               "ftplib", "smtplib", "telnetlib", "xmlrpc", "ssl"}
SECRET_MARKS = (".secrets", "gh_token", "GITHUB_TOKEN", "ghp_", "sk-")
# 两个文件按定义就会写出这些字样：本门自己（定义标记）和破坏台（把标记写进拷贝）。
# 它们是"提到"，不是"读"；真正的读者在别处，别处照样被扫。
EXEMPT = {"offline_build.py", "gate_mutations.py"}


def tools_run():
    """verify_all 真正执行的脚本名，按出现顺序。"""
    with open(VERIFY, encoding="utf-8") as fh:
        src = fh.read()
    names = re.findall(r'run_script\("([^"]+)"', src)
    for extra in re.findall(r'run\(\[?"([^"]+\.py)"', src):
        names.append(os.path.basename(extra))
    seen, out = set(), []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def imports_of(path):
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                mods.add(a.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module)
    return mods


def net_modules_in(path):
    mods = imports_of(path)
    hits = set()
    for m in mods:
        for n in NET_MODULES:
            if m == n or m.startswith(n + "."):
                hits.add(m)
    return hits


def main():
    problems = []
    with open(PAGE, encoding="utf-8") as fh:
        page = fh.read()
    if "needs an account, a network, or a secret" not in page:
        problems.append("the page no longer says the path needs no account, no network, no secret; "
                        "this gate has nothing to hold it to")

    names = tools_run()
    if not names:
        problems.append("no script is read out of verify_all.py, so there is nothing to scan")

    network_tools, scanned = [], 0
    for name in names:
        path = os.path.join(ROOT, "tools", name)
        if not os.path.exists(path):
            problems.append("%s is run by verify_all.py but is not in tools/" % name)
            continue
        scanned += 1
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if name not in EXEMPT:
            for mark in SECRET_MARKS:
                if mark in text:
                    problems.append("%s carries a secret-shaped literal %r" % (name, mark))
        hits = net_modules_in(path)
        if not hits:
            continue
        network_tools.append(name)
        if "--fetch" not in text:
            problems.append("%s imports %s but has no --fetch flag of its own" % (name, sorted(hits)))
            continue
        # verify_all 调它时必须不带 --fetch
        with open(VERIFY, encoding="utf-8") as fh:
            vsrc = fh.read()
        if re.search(r'run_script\("%s"[^)]*"--fetch"' % re.escape(name), vsrc):
            problems.append("verify_all.py passes --fetch to %s: the build itself would go online" % name)

    offline = ""
    for name in network_tools:
        p = subprocess.run([PY, os.path.join("tools", name)], cwd=ROOT,
                           capture_output=True, text=True)
        out = (p.stdout or "") + (p.stderr or "")
        if p.returncode != 0 or "PASS" not in out:
            problems.append("%s does not pass when run without --fetch: it cannot stay offline" % name)
        else:
            offline = "PASS"
    if network_tools and not offline:
        offline = "FAIL"

    print("offline build: %d scripts | tools scanned: %d | exempt: %d | network tools: %d%s | offline re-run: %s"
          % (len(names), scanned, len(EXEMPT), len(network_tools),
             " (" + ", ".join(network_tools) + ")" if network_tools else "", offline or "n/a"))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - the entry page promises no network, and the build does not keep that promise")
        return 1
    print("PASS - every tool the build runs either imports nothing that can reach the network, "
          "or carries a --fetch flag the build never passes; the page's promise is kept, not just written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
