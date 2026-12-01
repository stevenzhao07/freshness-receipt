#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_evidence.py — 证据不许比它所描述的东西活得更久。

背景：本仓曾把一份"跨 OS 复验"回执留在仓里，而它记的是第 13 版（89 blob / 88 条目）
的数，仓已经到第 17 版（99 / 98）。文件在、数字在、没人核——和"锚的时刻没人签过"
是同一类毛病：关于本仓的主张，被当作自明。

做法：给证据定一个 measured_against，钉住它测量时的**代码面**：
    tools/  reference/  corpus/  （+ SPEC.md）
这四样从不包含证据文件本身，因此证据可以随时重出而不会自我失效；
一旦有人改了工具、参考实现、语料或规格，任何钉过的回执立刻变成"陈旧"，本检查器报错。
钉过的回执里**不许**写"多少件"这类数——那个数会自己过期，正是上一次出事的写法。

三种状态，只有一种算过：
  PINNED-CURRENT  钉了，四组摘要与当前逐字节一致，且不写计数        → 计入 pass
  PINNED-STALE    钉了但摘要对不上，或钉了却写了计数                → 直接失败
  UNPINNED        老回执，没钉（历史文件，不伪造补钉）              → 只报数

规则：钉过的至少一份（否则机制空转）；陈旧一份都不许；未钉的逐件列出并计数。
自身负控：--selftest 用四份合成回执喂同一个分类器，四份必须各归其位。
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EV = os.path.join(ROOT, "evidence")

GROUP_DIRS = [("tools", "tools"), ("reference", "reference"), ("corpus", "corpus")]
# 规格面不是一个文件了：v6 另立 SPEC-v6.md，而 SPEC.md 必须保持与 v5 封存件逐字节一致。
# 只钉其中一个，另一个就能悄悄漂走——所以两个都钉，按文件名排序取组摘要。
SPEC_FILES = ("SPEC.md", "SPEC-v6.md")
COUNT_KEYS = ("blobs", "sha256sums_entries", "file_count", "entries", "n_files")


IGNORE_DIRS = {"__pycache__", ".git", ".mypy_cache", ".pytest_cache"}
IGNORE_EXT = (".pyc", ".pyo")


def group_digest(rel):
    """对一组内容做规范摘要：按相对路径排序，逐行 "sha256  path"。

    跳过字节码缓存这类"跑一遍就会冒出来"的东西——否则摘要会随运行机器而变，
    那不是内容漂移而是噪声。本门第一次在第二台机器上跑时，就是被这个当场绊倒的。
    """
    if isinstance(rel, (list, tuple)):
        paths = [p for p in rel if os.path.isfile(os.path.join(ROOT, p))]
    elif os.path.isfile(os.path.join(ROOT, rel)):
        paths = [rel]
    else:
        paths = []
        base = os.path.join(ROOT, rel)
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in IGNORE_DIRS]
            for fn in fns:
                if fn.endswith(IGNORE_EXT) or fn == ".DS_Store":
                    continue
                paths.append(os.path.relpath(os.path.join(dp, fn), ROOT).replace(os.sep, "/"))
    paths.sort()
    rows = []
    for p in paths:
        with open(os.path.join(ROOT, p), "rb") as fh:
            rows.append("%s  %s" % (hashlib.sha256(fh.read()).hexdigest(), p))
    return hashlib.sha256(("\n".join(rows) + "\n").encode("utf-8")).hexdigest(), len(rows)


def current_pins():
    pins = {}
    for name, rel in GROUP_DIRS:
        d, n = group_digest(rel)
        pins[name] = {"sha256": d, "files": n}
    d, n = group_digest(SPEC_FILES)
    pins["spec"] = {"sha256": d, "files": n}
    return pins


def classify(doc, now):
    """返回 (status, why)。

    status ∈ PINNED-CURRENT / PINNED-STALE / UNPINNED / DATA。
    DATA = 不是对象（原始测点转储、行式记录），它不主张任何东西，只算数据。
    """
    if not isinstance(doc, dict):
        return "DATA", "raw array, makes no claim"
    ma = doc.get("measured_against")
    if not isinstance(ma, dict) or not isinstance(ma.get("pins"), dict):
        return "UNPINNED", "no measured_against.pins"
    claimed = ma["pins"]
    for key in COUNT_KEYS:
        if key in doc:
            return "PINNED-STALE", "states count field %r; counts belong to the gate" % key
    drift = [k for k in ("tools", "reference", "corpus", "spec")
             if not isinstance(claimed.get(k), dict)
             or claimed[k].get("sha256") != now[k]["sha256"]]
    if drift:
        return "PINNED-STALE", "pins differ on %s" % "/".join(drift)
    return "PINNED-CURRENT", "pins match"


def selftest(now):
    good = {"measured_against": {"pins": dict((k, {"sha256": now[k]["sha256"], "files": now[k]["files"]})
                                               for k in ("tools", "reference", "corpus", "spec"))}}
    stale = json.loads(json.dumps(good))
    stale["measured_against"]["pins"]["tools"]["sha256"] = "0" * 64
    counted = json.loads(json.dumps(good))
    counted["blobs"] = 99
    loose = {"runs": [{"result": "PASS"}]}
    cases = [(good, "PINNED-CURRENT"), (stale, "PINNED-STALE"), (counted, "PINNED-STALE"), (loose, "UNPINNED")]
    ok = 0
    for doc, want in cases:
        got, why = classify(doc, now)
        if got == want:
            ok += 1
        else:
            print("  SELFTEST MISS: wanted %s got %s (%s)" % (want, got, why))
    print("self-test: %d/%d synthetic receipts classed correctly" % (ok, len(cases)))
    return ok == len(cases)


def main():
    now = current_pins()
    if "--selftest" in sys.argv:
        return 0 if selftest(now) else 1

    print("current pins:")
    for k in ("tools", "reference", "corpus", "spec"):
        print("  %-10s %s  (%d file%s)" % (k, now[k]["sha256"][:16], now[k]["files"],
                                           "" if now[k]["files"] == 1 else "s"))

    if not os.path.isdir(EV):
        print("FAIL - no evidence directory"); return 1

    tally = {"PINNED-CURRENT": 0, "PINNED-STALE": 0, "UNPINNED": 0, "DATA": 0}
    bad, legacy = [], []
    for fn in sorted(os.listdir(EV)):
        p = os.path.join(EV, fn)
        if not fn.lower().endswith(".json") or not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                doc = json.load(fh)
        except Exception as exc:
            print("FAIL - %s is not valid JSON (%s)" % (fn, exc)); bad.append(fn); continue
        status, why = classify(doc, now)
        tally[status] += 1
        if status == "PINNED-STALE":
            bad.append(fn); print("FAIL - %s: %s" % (fn, why))
        elif status == "DATA":
            print("DATA      %s" % fn)

    print("evidence: %d pinned-current, %d pinned-stale, %d unpinned, %d raw-data"
          % (tally["PINNED-CURRENT"], tally["PINNED-STALE"], tally["UNPINNED"], tally["DATA"]))
    if not selftest(now):
        print("\nFAIL - the classifier itself misclasses known cases"); return 1
    if bad:
        print("\nFAIL - %d receipt(s) no longer describe this repository" % len(bad)); return 1
    if tally["PINNED-CURRENT"] == 0:
        print("\nFAIL - no pinned receipt: the gate would be vacuous"); return 1
    print("\nPASS - every pinned receipt still matches the tools, corpus and spec it was measured against;"
          "\n       %d older receipt(s) carry no pins and are reported, never silently counted as current"
          % tally["UNPINNED"])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # "python3 tools/check_evidence.py | head" is how strangers read output
        os._exit(0)
