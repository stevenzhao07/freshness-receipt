#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_all.py — 一条命令把本仓验完。

做的事，按顺序，任一步失败即退出码 1：

  1. 按 SHA256SUMS 逐件核对哈希（对 CRLF 免疫：读清单时先统一换行）
  2. 跑 16 件负控的参考模式，要求 16/16 被拒且理由与期望一致
  3. 若仓内有 evidence/node_verdicts.json，再喂一遍第二实现的判定

用法：
    python3 tools/verify_all.py
零第三方依赖，Python 3.8+。Windows / Linux / macOS 同一份代码。
"""
import hashlib, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SUMS = os.path.join(ROOT, "SHA256SUMS")
PY = sys.executable or "python3"


def files_line():
    with open(SUMS, "rb") as fh:
        text = fh.read().decode("utf-8")
    lines = [l for l in text.replace("\r\n", "\n").replace("\r", "\n").split("\n") if l.strip()]
    for l in lines:
        h, _, p = l.partition("  ")
        if not p:
            h, _, p = l.partition(" ")
        yield h.strip(), p.strip()


def check_sums():
    bad = missing = n = 0
    for h, p in files_line():
        n += 1
        f = os.path.join(ROOT, p)
        if not os.path.exists(f):
            print("MISSING  %s" % p); missing += 1; continue
        with open(f, "rb") as fh:
            got = hashlib.sha256(fh.read()).hexdigest()
        if got != h:
            print("MISMATCH %s\n  expected %s\n  got      %s" % (p, h, got)); bad += 1
    print("hashes: %d checked, %d mismatch, %d missing" % (n, bad, missing))
    return bad == 0 and missing == 0 and n > 0


def run_script(name, args=(), env_extra=None, capture=None):
    print("\n$ python3 tools/%s%s" % (name, (" " + " ".join(args)) if args else ""))
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    r = subprocess.run([PY, os.path.join(HERE, name)] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    raw = r.stdout or ""
    if capture:
        # 把这一门的完整记录留在盘上，好让后面那条会重跑它的探针去读，而不是再跑一遍。
        with open(capture, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# sums-digest %s\n" % sums_digest())
            fh.write(raw)
    out = raw.strip().splitlines()
    for line in out[-2:]:
        print("  " + line)
    if r.returncode != 0:
        print("  (rc=%d)" % r.returncode)
    return r.returncode == 0


def sums_digest():
    with open(SUMS, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def run(args):
    print("\n$ python3 tools/run_traps.py %s" % " ".join(args))
    r = subprocess.run([PY, os.path.join(HERE, "run_traps.py")] + args, cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "").strip().splitlines()
    for line in out[-2:]:
        print("  " + line)
    if r.returncode != 0:
        print("  (rc=%d)" % r.returncode)
    return r.returncode == 0


def main():
    ok = check_sums()
    ok = run_script("manifest_coverage.py") and ok
    ok = run_script("check_registry.py") and ok
    ok = run(["--reference"]) and ok
    ok = run_script("verdict_coverage.py") and ok
    ok = run_script("check_composition.py") and ok
    ok = run_script("check_translation.py") and ok
    ok = run_script("check_policy.py") and ok
    ok = run_script("check_docs.py") and ok
    ok = run_script("link_audit.py") and ok
    ok = run_script("reachability.py") and ok
    ok = run_script("check_claims.py") and ok
    ok = run_script("external_claims.py") and ok
    ok = run_script("entry_path.py") and ok
    ok = run_script("entry_run.py") and ok
    ok = run_script("offline_build.py") and ok
    ok = run_script("unmeasured_claims.py") and ok
    ok = run_script("reason_grounds.py") and ok
    ok = run_script("evidence_shelf.py") and ok
    ok = run_script("chronology.py") and ok
    ok = run_script("number_quotes.py") and ok
    ok = run_script("external_numbers.py") and ok
    ok = run_script("number_audit.py") and ok
    ok = run_script("quickstart.py") and ok
    ok = run_script("grade_controls.py") and ok
    ok = run_script("determinism.py") and ok
    ok = run_script("positive_controls.py") and ok
    ok = run_script("runner_controls.py") and ok
    ok = run_script("check_evidence.py") and ok
    ok = run_script("evidence_coverage.py") and ok
    ok = run_script("citation_rescan.py") and ok
    ok = run_script("independent_pins.py") and ok
    gm_log = os.path.join(tempfile.mkdtemp(prefix="fr-run-"), "gate_mutations.log")
    ok = run_script("gate_mutations.py", capture=gm_log) and ok
    ok = run_script("gate_coverage.py") and ok
    ok = run_script("escape_hatches.py") and ok
    ok = run_script("tool_coverage.py") and ok
    # 这一门里有一条探针原本会再跑一遍 gate_mutations（半小时）；同一次总验里已经跑过，
    # 把刚才那份记录交给它读，并由它自己核对记录与装置的案数、与本仓的摘要是否一致。
    ok = run_script("check_claim_numbers.py", env_extra={"FR_GM_RUN": gm_log}) and ok
    ok = run_script("forge.py") and ok
    ok = run_script("mutate_all.py") and ok
    ok = run_script("check_anchor.py") and ok
    ok = run_script("run_traps_v6.py") and ok
    ok = run_script("mutate_v6.py") and ok
    nv = os.path.join(ROOT, "evidence", "node_verdicts.json")
    if os.path.exists(nv):
        ok = run(["--verdicts", "evidence/node_verdicts.json"]) and ok
    print("\n%s" % ("PASS - repository verifies on this machine" if ok else "FAIL - see above"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
