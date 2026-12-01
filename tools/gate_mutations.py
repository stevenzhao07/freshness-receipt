#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gate_mutations.py — 谁来核这个门？门自己。

每个检查器都有一个"它该失败的时候会不会失败"的问题。十六件负控测的是**被检主体**，
这个脚本测的是**检查器**：在仓库的一份临时拷贝里，对每个门施加一处它必须拒绝的破坏，
然后看它是不是真的退出 1。

做法刻意保守：
  · 只在临时目录里的拷贝上动刀，真仓一个字节都不碰
  · 每种破坏都是文本级的、看得见的一行改动，不搞"语义级"花活
  · 先跑一遍未破坏的基线，确认这些门在拷贝里本来就 PASS——
    否则"破坏后失败"可能只是拷贝本身的毛病，那就不是证据

两种结局都算数：
  门在破坏后仍然 PASS → FAIL（这正是要找的东西，门的假绿）
  门在基线下就已经 FAIL → 这份拷贝不能用来测这个门，直接报出来，不硬算

用法：python3 tools/gate_mutations.py
退出码 0 = 全部基线 PASS 且全部破坏后都被拒。
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable or "python3"


def copy_repo(dst):
    shutil.copytree(ROOT, dst,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"))
    return dst


def edit_text(path, old, new):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if old not in text:
        raise SystemExit("sabotage anchor not found in %s" % os.path.basename(path))
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text.replace(old, new, 1))


def flip_pin(path, group):
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    d = doc["measured_against"]["pins"][group]["sha256"]
    doc["measured_against"]["pins"][group]["sha256"] = ("0" if d[0] != "0" else "1") + d[1:]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def bump_file_probe(path):
    """改一份回执算术里的期望数，而不是工具探针的期望数。

    原因：工具探针里有一条会启动 gate_mutations 自己，拷贝里再跑就成了无限递归
    （第一次接入时把门跑成七分钟不返回）。改 file 探针既不需要跑任何工具，又能测到
    "回执里的数与自己列的行对不上"这条规则。
    """
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    for p in doc["probes"]:
        if p.get("kind") == "file":
            for chk in p["checks"]:
                if chk.get("op") == "value" and chk.get("expect"):
                    chk["expect"] = chk["expect"] + 1
                    with open(path, "w", encoding="utf-8", newline="\n") as fh:
                        json.dump(doc, fh, indent=2, ensure_ascii=False)
                        fh.write("\n")
                    return
    raise SystemExit("no file probe with a value check to sabotage")


def pop_list_item(path, key):
    """从一份 JSON 语料里删掉一条记录，不做别的改动。"""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    try:
        doc[key].pop(0)
    except (KeyError, IndexError):
        raise SystemExit("no list at %r to pop from" % key)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def pop_dict_key(path, keys):
    """删掉一份 JSON 语料里某个具体键。"""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    cur = doc
    for k in keys[:-1]:
        cur = cur[k]
    cur.pop(keys[-1], None)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def set_json_path(path, keys, value):
    """改一份 JSON 语料里某个具体字段的值（keys 是路径）。"""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    cur = doc
    for k in keys[:-1]:
        cur = cur[k]
    cur[keys[-1]] = value
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def shorten_marker(path, index):
    """把一条重扫记录的引话截短，仍留在窗口里：形状全对，只是不再是当初那句话。"""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    row = doc["results"][index]
    marker = row["marker"]
    cut = marker[: max(4, len(marker) // 2)].strip()
    if cut not in row["window"] or cut == marker:
        raise SystemExit("no shorter prefix of the marker stays inside its window")
    row["marker"] = cut
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def append_text(path, text):
    with open(path, encoding="utf-8") as fh:
        body = fh.read()
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body + text)


def drop_file(path, text):
    """在拷贝里新建一个文件——清单从没见过它。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def first_zh_page(root):
    zhd = os.path.join(root, "docs", "zh-CN")
    return os.path.join(zhd, sorted(f for f in os.listdir(zhd) if f.endswith(".md"))[0])


def forge_reuse_log(root):
    """伪造一份"gate_mutations 已经跑过"的记录：摘要对得上本仓，数字却是敲上去的。

    这是复用这条路唯一的真实风险——总验不再重跑那一门，就必须自己核那份记录。
    伪造的数字比真案数少，若被当成证据收下，主张里的门数就成了自说自话。
    """
    with open(os.path.join(root, "SHA256SUMS"), "rb") as fh:
        d = hashlib.sha256(fh.read()).hexdigest()
    p = os.path.join(root, "_forged_gate_log.txt")
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# sums-digest %s\n" % d)
        fh.write("baseline: 3/3 gates pass before sabotage\n")
        fh.write("gates: 3/3 failed when sabotaged\n")
        fh.write("PASS - every gate here fails when a copy of this repository is broken "
                 "in the way that gate is responsible for\n")
    return p


CASES = [
    ("check_docs.py", "delete one zh-CN counterpart, leaving the English page unpaired",
     lambda r: os.remove(first_zh_page(r))),
    ("check_claims.py", "add a claim row whose check points at a file that does not exist",
     lambda r: edit_text(os.path.join(r, "CLAIMS.md"),
                         "| C27 |", "| C99 | A claim nobody can check | `tools/does_not_exist.py` | AUTHOR-RUN |\n| C27 |")),
    ("check_evidence.py", "flip one hex digit in a pinned group digest",
     lambda r: flip_pin(os.path.join(r, "evidence", "pinned_cross_os_20261202.json"), "tools")),
    ("independent_pins.py", "the same flip, seen by the second implementation",
     lambda r: flip_pin(os.path.join(r, "evidence", "pinned_cross_os_20261202.json"), "corpus")),
    ("check_claim_numbers.py", "raise one receipt-arithmetic expectation by one (a file probe: no tool is run)",
     lambda r: bump_file_probe(os.path.join(r, "corpus", "claim_numbers.json"))),
    ("check_registry.py", "drop one term from the semantic registry: a term no case exercises",
     lambda r: pop_list_item(os.path.join(r, "corpus", "semantic_registry.json"), "entries")),
    ("check_translation.py", "let an outbound target turn REFUSE into VALID: a refusal that arrives as a yes",
     lambda r: set_json_path(os.path.join(r, "corpus", "equivalence.json"),
                             ["targets", "three_word", "map", "REFUSE"], "VALID")),
    ("check_policy.py", "let a read-only tier turn REFUSE into proceed, i.e. a refusal that turns into action",
     lambda r: set_json_path(os.path.join(r, "corpus", "action_policy.json"),
                             ["tiers", 0, "on", "REFUSE"], "proceed")),
    ("check_composition.py", "declare the unanchored-evidence trap itself to be FRESH_VALID in the corpus",
     lambda r: set_json_path(os.path.join(r, "corpus", "traps.json"),
                             ["cases", 0, "expected"], "FRESH_VALID")),
    ("runner_controls.py", "make the ledger claim a control that the runner never prints",
     lambda r: set_json_path(os.path.join(r, "corpus", "runner_controls.json"),
                             ["runners", "forge.py", "accepts"], "positive: never printed"),
     ),
    ("positive_controls.py", "remove the test key from the corpus, so nothing can be signed and the control cannot pass",
     lambda r: pop_dict_key(os.path.join(r, "corpus", "keys.json"), ["keys", "hmacTest"]),
     ),
    ("escape_hatches.py", "delete one declared door from the ledger, leaving an environment read nobody owns",
     lambda r: pop_list_item(os.path.join(r, "corpus", "escape_hatches.json"), "hatches"),
     ),
    ("verdict_coverage.py", "delete the one case that speaks for INDETERMINATE_SUSPENDED, leaving a word the code can say and no case says",
     lambda r: os.remove(os.path.join(r, "corpus", "profile", "20_suspended.json")),
     ),
    ("number_audit.py", "write a page sentence that states a gate count the repository does not have",
     lambda r: append_text(os.path.join(r, "docs", "130-attack-our-own-verifier.md"),
                           "\nThere are 99 gates in this repository.\n"),
     ),
    ("determinism.py", "make one tool print a random number, so two identical copies print two different records",
     lambda r: append_text(os.path.join(r, "tools", "number_audit.py"),
                           "\nprint(__import__('random').random())\n"),
     ),
    ("quickstart.py", "add a command to the quickstart block that nothing in the repository declares",
     lambda r: append_text(os.path.join(r, "README.md"),
                           "\n```bash\npython3 tools/not_a_tool.py\n```\n"),
     ),
    ("grade_controls.py", "make the grading path a rubber stamp: every verdict counts as refused",
     lambda r: edit_text(os.path.join(r, "tools", "run_traps.py"),
                         "        ok = v is not None and v != \"FRESH_VALID\"",
                         "        ok = True"),
     ),
    ("check_claim_numbers.py", "hand the gate a reused gate_mutations record whose numbers were typed in, not counted"
     " (the reuse path verify_all now takes instead of running that gate twice)",
     lambda r: {"FR_GM_RUN": forge_reuse_log(r)},
     ),
    ("manifest_coverage.py", "drop a file into the tree that the manifest never heard of: bytes on disk, outside every check",
     lambda r: drop_file(os.path.join(r, "docs", "stray_note.md"),
                         "A page nobody listed. It exists on disk and is in no manifest.\n"),
     ),
    ("link_audit.py", "point one index entry at a page that is not there: a link that reads fine and lands on nothing",
     lambda r: append_text(os.path.join(r, "docs", "README.md"),
                           "\n| drifted | [read](zh-CN/does-not-exist.md) |\n"),
     ),
    ("reachability.py", "turn the only link to CLAIMS.md into plain text: the page still exists, and no reader can arrive at it",
     lambda r: edit_text(os.path.join(r, "README.md"),
                         "| [CLAIMS.md](CLAIMS.md) |",
                         "| `CLAIMS.md` |"),
     ),
    ("tool_coverage.py", "drop a script into tools/ that nothing runs, nothing breaks, nothing imports, and no ledger names: a tool that looks like evidence",
     lambda r: drop_file(os.path.join(r, "tools", "stray_tool.py"),
                         "print('this tool is not part of the build')\n"),
     ),
    ("evidence_coverage.py", "drop a receipt into evidence/ that no gate opens, no page cites and no ledger declares: a record that looks like a measurement",
     lambda r: drop_file(os.path.join(r, "evidence", "stray_record.json"),
                         '{"score": 1.0, "note": "nobody reads this"}\n'),
     ),
    ("citation_rescan.py", "swap one rescan quote for a shorter string that is still inside the stored window: the citation still resolves, and it is no longer the sentence that was recorded first",
     lambda r: shorten_marker(os.path.join(r, "evidence", "citation_rescan_20261202.json"), 3),
     ),
    ("citation_rescan.py", "report a marker as found when the stored window is empty: a citation that says it was seen and kept nothing to show",
     lambda r: set_json_path(os.path.join(r, "evidence", "citation_rescan_20261202.json"),
                             ["results", 0, "marker_found"], False),
     ),
    ("external_claims.py", "mark a public sentence THIRD-PARTY while the third-party folder is empty: the strongest word in the vocabulary, used with nothing behind it",
     lambda r: edit_text(os.path.join(r, "EXTERNAL-CLAIMS.md"),
                         "| C17 | Eleven further competitor and standards citations were machine-fetched on 2026-12-02 and marker-checked, eleven of eleven | AUTHOR-RUN |",
                         "| C17 | Eleven further competitor and standards citations were machine-fetched on 2026-12-02 and marker-checked, eleven of eleven | THIRD-PARTY |"),
     ),
    ("external_claims.py", "quote a sentence that CLAIMS.md never made: a public list that has grown a claim of its own",
     lambda r: append_text(os.path.join(r, "EXTERNAL-CLAIMS.md"),
                           "\n| C99 | This sentence has no row in CLAIMS.md | AUTHOR-RUN |\n"),
     ),
    ("entry_path.py", "drop one step from the entry page while the prose still promises five: a newcomer arrives at step four and thinks it is the end",
     lambda r: edit_text(os.path.join(r, "MINIMAL-DELIVERY.md"),
                         "**Step five — check three things a stranger can check alone.**",
                         "Check three things a stranger can check alone."),
     ),
    ("entry_path.py", "shrink the gate count in the entry page by one while the build still runs the full set: the first number a reader meets is off by one",
     lambda r: edit_text(os.path.join(r, "MINIMAL-DELIVERY.md"),
                         "One command runs forty-two gates.",
                         "One command runs forty-one gates."),
     ),
    ("entry_run.py", "follow the page with a command that needs a network and a page that never says so",
     lambda r: edit_text(os.path.join(r, "MINIMAL-DELIVERY.md"),
                         "The first needs a network; the other two do not.",
                         "None of these three needs anything from outside."),
     ),
    ("entry_run.py", "the page promises three checks and lists only two: the promise and the list part ways",
     lambda r: edit_text(os.path.join(r, "MINIMAL-DELIVERY.md"),
                         "python3 tools/independent_pins.py",
                         "")     ),
    ("offline_build.py", "teach a tool the build runs to reach the network: a step that quietly goes online while the page promises none of it",
     lambda r: edit_text(os.path.join(r, "tools", "check_docs.py"),
                         "import os, re, sys",
                         "import os, re, sys\nimport urllib.request"),
     ),
    ("offline_build.py", "leave a key path inside a tool the build runs: a secret-shaped literal in a project that promises none",
     lambda r: edit_text(os.path.join(r, "tools", "check_claims.py"),
                         "import json, os, re, sys",
                         "import json, os, re, sys\nSECRET = '.secrets/gh_token.txt'"),
     ),
    ("unmeasured_claims.py", "delete the explanation of a claim nobody measures: the gap stays and the reason goes",
     lambda r: pop_dict_key(os.path.join(r, "corpus", "claim_reasons.json"), ["reasons", "C16"]),
     ),
    ("unmeasured_claims.py", "keep an explanation for a claim that already carries a probe: a reason outliving its gap",
     lambda r: set_json_path(os.path.join(r, "corpus", "claim_reasons.json"),
                             ["reasons", "C20"],
                             "This reason is stale by construction: the claim already carries a probe, so an "
                             "explanation for it is no longer true."),
     ),
    ("reason_grounds.py", "strip the address off a reason: the sentence stays, the place to check it goes",
     lambda r: pop_dict_key(os.path.join(r, "corpus", "claim_reasons.json"), ["reasons", "C16", "where"]),
     ),
    ("reason_grounds.py", "let a third party write back and leave the reason saying nobody ever has",
     lambda r: drop_file(os.path.join(r, "evidence", "third_party", "someone_else.json"),
                         '{"who": "an outsider", "what": "ran verify_all and it passed"}\n'),
     ),
    ("evidence_shelf.py", "leave an old record on the shelf past its own expiry date",
     lambda r: edit_text(os.path.join(r, "corpus", "evidence_shelf.json"),
                         '{"file": "_dryrun_rows.json", "produced": "2026-12-01"',
                         '{"file": "_dryrun_rows.json", "produced": "2025-01-01"'),
     ),
    ("evidence_shelf.py", "stretch the shelf so that nothing can ever expire",
     lambda r: edit_text(os.path.join(r, "corpus", "evidence_shelf.json"),
                         '"shelf_days": 120',
                         '"shelf_days": 99999'),
     ),
    ("chronology.py", "pin the receipt a day before the evidence it pins",
     lambda r: set_json_path(os.path.join(r, "evidence", "pinned_cross_os_20261202.json"),
                             ["stamp"], "2026-11-30T00:00+08:00"),
     ),
    ("chronology.py", "date a superseding record on the same day as the record it supersedes",
     lambda r: edit_text(os.path.join(r, "corpus", "evidence_shelf.json"),
                         '{"file": "linkcheck_20261202.json", "produced": "2026-12-02"',
                         '{"file": "linkcheck_20261202.json", "produced": "2026-12-01"'),
     ),
    ("number_quotes.py", "declare a gate silent when a claim already quotes its number",
     lambda r: set_json_path(os.path.join(r, "corpus", "number_roles.json"), ["silent", "chronology.py"],
                             "This declaration is stale by construction: the probe table already quotes "
                             "this gate, so saying nobody quotes it is no longer true."),
     ),
    ("number_quotes.py", "declare a gate silent that the build never runs",
     lambda r: set_json_path(os.path.join(r, "corpus", "number_roles.json"), ["silent", "nowhere_gate.py"],
                             "This gate does not exist anywhere in the repository, and declaring it silent "
                             "would hide the fact that nothing here was ever measured."),
     ),
    ("external_numbers.py", "quote a gate count in public that the claim table stopped saying",
     lambda r: edit_text(os.path.join(r, "EXTERNAL-CLAIMS.md"),
                         "forty-five gates, forty-five refusals",
                         "twenty-five gates, twenty-five refusals"),
     ),
    ("external_numbers.py", "let a page count drift by one in the public list",
     lambda r: edit_text(os.path.join(r, "EXTERNAL-CLAIMS.md"),
                         "seventy-two pages, zero orphans",
                         "seventy-three pages, zero orphans"),
     ),
]

HATCH_ENV = {"FR_NO_TOOL_PROBES": "1", "FR_NO_ESCAPE": "1"}


def run_gate(gate, root, env_extra=None):
    env = dict(os.environ)
    # 拷贝里的门只跑回执算术：工具探针中有一条会再启动本脚本，嵌套下去就是无限递归。
    # FR_NO_ESCAPE 同理：escape_hatches.py 的动态半段会再启动一遍完整的 verify_all.py，
    # 而在拷贝里要测的只是它的静态半段。两个开关都在 corpus/escape_hatches.json 里点名。
    env.update(HATCH_ENV)
    if env_extra:
        env.update(env_extra)
    r = subprocess.run([PY, os.path.join(root, "tools", gate)], cwd=root,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return r.returncode


def main():
    # 一个空的破坏清单会让下面两行计数都成立（0/0 等于 0 个），从而打印 PASS。
    # "没有用例的装置"与"抓不到东西的装置"看不出区别，所以先设下限。
    MIN_CASES = 5
    if len(CASES) < MIN_CASES:
        print("FAIL - only %d sabotage case(s); fewer than %d means the harness is measuring too little"
              " to be worth its PASS line" % (len(CASES), MIN_CASES))
        return 1
    tmp = tempfile.mkdtemp(prefix="fr-gates-")
    try:
        base = copy_repo(os.path.join(tmp, "base"))
        print("baseline (nothing sabotaged, a copy of this repository):")
        base_ok = 0
        for case in CASES:
            gate = case[0]
            rc = run_gate(gate, base)
            print("  %-24s rc=%d %s" % (gate, rc, "PASS" if rc == 0 else "ALREADY FAILING"))
            base_ok += 1 if rc == 0 else 0
        print("baseline: %d/%d gates pass before sabotage" % (base_ok, len(CASES)))
        if base_ok != len(CASES):
            print("\nFAIL - a gate already fails on an untouched copy: this harness cannot measure it")
            return 1

        print("\nnow sabotage, one at a time, each in its own copy:")
        refused = 0
        for i, case in enumerate(CASES):
            gate, desc, mutate = case[0], case[1], case[2]
            work = copy_repo(os.path.join(tmp, "case%d" % i))
            ret = mutate(work)
            env_extra = ret if isinstance(ret, dict) else None
            rc = run_gate(gate, work, env_extra)
            ok = rc != 0
            refused += 1 if ok else 0
            print("  %-24s rc=%d  %-8s %s" % (gate, rc, "refused" if ok else "ACCEPTED", desc))
        print("\ngates: %d/%d failed when sabotaged" % (refused, len(CASES)))
        if refused != len(CASES):
            print("\nFAIL - a gate accepted the sabotage it exists to catch")
            return 1

        # 顶层的门：verify_all.py 自己也没被破坏过。
        # 只在最外层跑（嵌套时（FR_NO_TOOL_PROBES）跳过，否则 verify_all 里跑本脚本、
        # 本脚本里再跑 verify_all，就是第 27 版那场递归事故的同一个形状）。
        top_line = ""
        if os.environ.get("FR_NO_TOOL_PROBES") != "1":
            work = copy_repo(os.path.join(tmp, "top"))
            os.remove(first_zh_page(work))
            env = dict(os.environ)
            env["FR_NO_TOOL_PROBES"] = "1"
            r = subprocess.run([PY, os.path.join(work, "tools", "verify_all.py")], cwd=work,
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", env=env)
            out = (r.stdout or "") + (r.stderr or "")
            pass_lines = out.count("PASS - repository verifies")
            top_line = "top: rc=%d, remaining_pass_lines=%d" % (r.returncode, pass_lines)
            print("\ntop: the entry command itself, on the same broken copy")
            print("  " + top_line)
            if r.returncode == 0 or pass_lines:
                print("\nFAIL - verify_all.py still reported success on a broken copy:"
                      " the entry command cannot fail, so nothing above it means anything")
                return 1

            # 两个元用例：装置自己的 PASS 也不能是空话。
            # ① 把 CASES 清空 → 本脚本必须拒（0/0 曾经可以打印 PASS）；
            # ② 往 verify_all.py 里插一条指向不存在门的步骤 → gate_coverage.py 必须拒。
            meta = {}
            w1 = copy_repo(os.path.join(tmp, "meta-empty"))
            mut_path = os.path.join(w1, "tools", "gate_mutations.py")
            src = open(mut_path, encoding="utf-8").read()
            start = src.index("CASES = [")
            end = src.index("\n]", start)
            open(mut_path, "w", encoding="utf-8", newline="\n").write(
                src[:start] + "CASES = [\n" + src[end + 2:])
            r = subprocess.run([PY, os.path.join(w1, "tools", "gate_mutations.py")], cwd=w1,
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", env=env)
            meta["empty_case_list"] = r.returncode

            w2 = copy_repo(os.path.join(tmp, "meta-unnamed"))
            edit_text(os.path.join(w2, "tools", "verify_all.py"),
                      '    ok = run_script("gate_coverage.py") and ok',
                      '    ok = run_script("gate_coverage.py") and ok\n'
                      '    ok = run_script("does_not_exist.py") and ok')
            r = subprocess.run([PY, os.path.join(w2, "tools", "gate_coverage.py")], cwd=w2,
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", env=env)
            meta["unnamed_step"] = r.returncode

            print("\nmeta: the harness on itself")
            print("  meta: empty_case_list rc=%d, unnamed_step rc=%d"
                  % (meta["empty_case_list"], meta["unnamed_step"]))
            if meta["empty_case_list"] == 0 or meta["unnamed_step"] == 0:
                print("\nFAIL - the harness or the coverage gate accepted a sabotage of itself:"
                      " an empty case list and an unnamed step must both be refused")
                return 1

        print("\nPASS - every gate here fails when a copy of this repository is broken in the way "
              "that gate is responsible for; none of it touched the repository itself")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
