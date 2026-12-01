#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_claim_numbers.py — 主张里的数字必须是被跑出来的，不是被敲上去的。

`CLAIMS.md` 里每一条都带数字：16 件全拒、97 个变体、11 项 Anchor 控制、80 次组合检查……
这些数字此前只受"引用文件存在、工具确实被 verify_all 执行"约束——**数对不对，没人核**。
C3 就因此写作"89 blobs, 88 sums entries, identical eight steps"，而仓早已不是那个版本。

本门读 corpus/claim_numbers.json，两种探针：
  kind=tool  跑那个工具 → 在 stdout 里按正则抓数 → 与主张声明的数逐位比对
  kind=file  打开那份证据回执 → 按路径取值或取长度 → 与主张声明的数比
             （这是"回执自己的算术"：声明的计数必须等于它旁边列出的行数）
对不上就判主张错（不是工具错），退出码 1。
没有探针的主张**只报数**，绝不悄悄算作"已验证"。

本门分账：tool 探针与 file 探针分开计数，因为强度不同——前者可被别人重跑验证，
后者只能证明回执自己不自相矛盾。

自身负控：--selftest 用八组合成输入喂同一套比较逻辑，八判八对。
"""
import hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLAIMS = os.path.join(ROOT, "CLAIMS.md")
LEDGER = os.path.join(ROOT, "corpus", "claim_numbers.json")
PY = sys.executable or "python3"


def compare(text, pattern, expect):
    """正则比较。抓不到数、抓到的数与 expect 不等，都算不 ok。"""
    m = re.search(pattern, text)
    if not m:
        return False, "pattern not found in tool output"
    got = [int(g) for g in m.groups()]
    if len(got) != len(expect):
        return False, "arity mismatch: pattern yields %d numbers, claim states %d" % (len(got), len(expect))
    if got != list(expect):
        return False, "tool printed %s, claim states %s" % (got, list(expect))
    return True, "matches %s" % (got,)


def resolve(data, at):
    """沿路径取值；键名是字符串、列表下标是整数。找不到就抛 KeyError/IndexError。"""
    cur = data
    for step in at:
        if isinstance(step, int):
            cur = cur[step]
        else:
            cur = cur[step]
    return cur


def compare_file(doc, checks):
    """文件探针：每条 check 都要过。返回 (ok, why)。"""
    for c in checks:
        op = c["op"]
        try:
            val = resolve(doc, c["at"])
        except (KeyError, IndexError, TypeError) as exc:
            return False, "path %s not resolvable (%s)" % (c["at"], exc)
        if op == "len":
            if not isinstance(val, (list, dict)):
                return False, "path %s is %s, len() is meaningless" % (c["at"], type(val).__name__)
            got = len(val)
        elif op == "value":
            if isinstance(val, (list, dict)):
                return False, "path %s holds a container; use op=len" % (c["at"],)
            got = val
        else:
            return False, "unknown op %r" % op
        if got != c["expect"]:
            return False, "%s at %s is %r, claim states %r" % (op, c["at"], got, c["expect"])
    return True, "%d check(s) agree" % len(checks)


def claim_ids():
    ids = []
    with open(CLAIMS, encoding="utf-8") as fh:
        for line in fh:
            m = re.match(r"\|\s*(C\d+)\s*\|", line)
            if m:
                ids.append(m.group(1))
    return ids


def sums_digest():
    with open(os.path.join(ROOT, "SHA256SUMS"), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def harness_case_count():
    """gate_mutations.py 里真正列出的案数——从源码数，不读它打印的话。"""
    src = open(os.path.join(HERE, "gate_mutations.py"), encoding="utf-8").read()
    block = src.split("CASES = [", 1)[1].split("\n]", 1)[0]
    return len(re.findall(r'\(\s*"[A-Za-z0-9_.]+\.py"', block))


def reused_gate_log(text):
    """检查一份被复用的 gate_mutations 记录能不能当证据。

    一条记录要被复用，得同时满足三件事，缺一件就整条作废：
      · 它自报的 SHA256SUMS 摘要等于本仓此刻的摘要（否则是别的树的记录）
      · 它报的案数等于 gate_mutations.py 源码里列出的案数（否则数字是敲上去的）
      · 它走到了最后那行 PASS（否则是被截断的半截运行）
    """
    m = re.search(r"^# sums-digest ([0-9a-f]{64})$", text, re.M)
    if not m:
        return False, "no sums-digest line: this record is not marked as belonging to any tree"
    if m.group(1) != sums_digest():
        return False, "the record was produced against a different SHA256SUMS"
    n = harness_case_count()
    for pat, what in ((r"baseline: (\d+)/(\d+) gates pass before sabotage", "baseline"),
                      (r"gates: (\d+)/(\d+) failed when sabotaged", "summary")):
        mm = re.search(pat, text)
        if not mm:
            return False, "no %s line in the reused record" % what
        if [int(g) for g in mm.groups()] != [n, n]:
            return False, "the reused record's %s says %s, the harness lists %d case(s)" % (
                what, mm.groups(), n)
    if "PASS - every gate here fails when a copy of this repository is broken" not in text:
        return False, "the reused record stops before the harness's own PASS line"
    return True, "reused record agrees with the harness's %d case(s)" % n


def selftest():
    text = "16/16 refused; 0 false-accept(s)\nmutations: 97 | no-op: 6"
    tool_cases = [
        (text, r"(\d+)/16 refused", [16], True),
        (text, r"(\d+)/16 refused", [15], False),
        (text, r"mutations: (\d+)", [97], True),
        (text, r"no-op: (\d+) (\d+)", [6], False),
    ]
    doc = {"rows": [1, 2, 3], "n": 3, "sub": {"m": 2}}
    file_cases = [
        (doc, [{"at": ["rows"], "op": "len", "expect": 3}], True),
        (doc, [{"at": ["n"], "op": "value", "expect": 4}], False),
        (doc, [{"at": ["n"], "op": "value", "expect": 2}], False),
        (doc, [{"at": ["sub", "m"], "op": "value", "expect": 2}], True),
    ]
    ok = 0
    for t, p, e, want in tool_cases:
        got, _ = compare(t, p, e)
        ok += 1 if got == want else 0
    for d, ch, want in file_cases:
        got, _ = compare_file(d, ch)
        ok += 1 if got == want else 0
    total = len(tool_cases) + len(file_cases)
    print("self-test: %d/%d synthetic comparisons agree" % (ok, total))
    return ok == total


def main():
    if "--selftest" in sys.argv:
        return 0 if selftest() else 1

    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    probes = ledger["probes"]
    ids = claim_ids()

    tool_ok = tool_bad = file_ok = file_bad = 0
    claims_tool, claims_file = set(), set()
    for p in probes:
        cid = p["id"]
        kind = p.get("kind", "tool")
        if cid not in ids:
            print("FAIL - %s has a probe but no row in CLAIMS.md" % cid)
            if kind == "tool":
                tool_bad += 1
            else:
                file_bad += 1
            continue
        if kind == "tool":
            env = dict(os.environ)
            reuse = env.get("FR_GM_RUN")
            if p["tool"] == "gate_mutations.py" and reuse:
                # 同一次总验里，gate_mutations 已经被 verify_all 跑过一遍。
                # 再跑一遍是拿同一个装置同一份拷贝重演一次，买不到新证据，只买到半小时。
                # 复用它自己的记录，但先按三条规矩核这份记录（见 reused_gate_log）。
                if not os.path.exists(reuse):
                    print("FAIL %-4s %-22s reuse log %s does not exist"
                          % (cid, p["tool"], reuse))
                    tool_bad += 1
                    continue
                with open(reuse, encoding="utf-8") as fh:
                    out = fh.read()
                good, why = reused_gate_log(out)
                if not good:
                    print("FAIL %-4s %-22s reused record rejected: %s" % (cid, p["tool"], why))
                    tool_bad += 1
                    continue
                ok, why = compare(out, p["regex"], p["expect"])
                tool_ok += 1 if ok else 0
                tool_bad += 0 if ok else 1
                claims_tool.add(cid) if ok else None
                print("%-4s %-4s %-22s %s (reused, not re-run)" % ("OK" if ok else "FAIL", cid, p["tool"], why))
                continue
            if os.environ.get("FR_NO_TOOL_PROBES") == "1":
                # 嵌套运行时（gate_mutations 在丢弃式拷贝里跑门）不再重跑工具探针：
                # 其中一条探针会再启动 gate_mutations，于是无限递归——这一轮真撞上了，
                # 表现是"门跑了七分钟还没完"。只跑回执算术，足以测这一门。
                print("SKIP %-4s %-22s tool probe skipped inside a mutated copy" % (cid, p["tool"]))
                continue
            # 探针里有一条会跑 escape_hatches.py，而它的动态半段会再启动完整的 verify_all.py。
            # 探针只要那行静态计数，所以把动态半段显式关掉（这个开关本身也在台账里点名）。
            env["FR_NO_ESCAPE"] = "1"
            r = subprocess.run([PY, os.path.join(HERE, p["tool"])] + p.get("args", []), cwd=ROOT,
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               env=env)
            out = (r.stdout or "") + (r.stderr or "")
            if r.returncode != 0:
                print("FAIL %-4s %-22s exited %d (a claim cannot be measured by a failing tool)"
                      % (cid, p["tool"], r.returncode))
                tool_bad += 1
                continue
            ok, why = compare(out, p["regex"], p["expect"])
            tool_ok += 1 if ok else 0
            tool_bad += 0 if ok else 1
            claims_tool.add(cid) if ok else None
            print("%-4s %-4s %-22s %s" % ("OK" if ok else "FAIL", cid, p["tool"], why))
        else:
            path = os.path.join(ROOT, p["file"])
            if not os.path.exists(path):
                print("FAIL %-4s %-22s missing file" % (cid, p["file"]))
                file_bad += 1
                continue
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
            ok, why = compare_file(doc, p["checks"])
            file_ok += 1 if ok else 0
            file_bad += 0 if ok else 1
            claims_file.add(cid) if ok else None
            print("%-4s %-4s %-22s %s" % ("OK" if ok else "FAIL", cid, p["file"], why))

    probed = {p["id"] for p in probes}
    unmeasured = [i for i in ids if i not in probed]
    measured_ids = claims_tool | claims_file
    failed_ids = (probed - measured_ids) & set(ids)
    print("\nclaims: %d rows | probed: %d | measured: %d (%d by tool, %d by receipt arithmetic)"
          " | failed: %d | unmeasured: %d (%s)"
          % (len(ids), len(probed), len(measured_ids), len(claims_tool), len(claims_file),
             len(failed_ids), len(unmeasured), ", ".join(unmeasured) or "none"))

    if not selftest():
        print("\nFAIL - the comparator itself disagrees on known cases"); return 1
    if tool_bad or file_bad:
        print("\nFAIL - %d probe(s) disagree with the claim they measure" % (tool_bad + file_bad)); return 1
    if not measured_ids:
        print("\nFAIL - no claim is measured: the gate would be vacuous"); return 1
    print("\nPASS - every probed claim states the number its tool prints, or the count its own receipt"
          "\n       actually holds; claims with no probe are listed above, not counted as verified")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
