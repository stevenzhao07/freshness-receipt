#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fork_v6.py — 从 v5 参考实现派生 v6：只改五处，其余逐字节继承。

v6 的全部差别就是"锚搬进被签核心"：
  1. SCHEMA / SCHEMA_ALIASES → v6
  2. evidence 的成员白名单只剩 {"core"}（顶层 anchor 现在是不被摘要覆盖的字段，必须拒）
  3. core 的成员集合多一个 "anchor"
  4. anchor 从 core 里取，而不是从 evidence 里取

派生是机械的：脚本逐条替换并断言"恰好各命中一次"，命中数不对就停——
免得哪天 v5 改了一句话，v6 悄悄跟着变而没人知道。
"""
import io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "reference", "revfresh.py")
DST = os.path.join(ROOT, "reference", "revfresh_v6.py")

EDITS = [
    ('SCHEMA = "uibc.revocation_freshness/v5"',
     'SCHEMA = "uibc.revocation_freshness/v6"'),
    ('SCHEMA_ALIASES = (SCHEMA, "freshness_receipt/v5")',
     'SCHEMA_ALIASES = (SCHEMA, "freshness_receipt/v6")'),
    ('    unknown = set(evidence) - {"core", "anchor"}',
     '    if "anchor" in evidence:\n'
     '        return {"verdict": "REJECTED_UNSIGNED_FIELD",\n'
     '                "why": "v6: the anchor must live inside the signed core; a top-level anchor is unsigned"}\n'
     '    unknown = set(evidence) - {"core"}'),
    ('    if not isinstance(core, dict) or set(core) != {"subjectKeyId", "status", "observedAt"}:',
     '    # anchor 缺席是「没锚」而非「结构错」：留给下面的锚判定给出 INDETERMINATE，\n'
     '    # 否则 v6 会把「拒得对」降级成「拒错理由」（12 号件当场抓出这条）。\n'
     '    if not isinstance(core, dict) or set(core) - {"anchor"} != {"subjectKeyId", "status", "observedAt"}:'),
    ('    anchor = evidence.get("anchor")',
     '    anchor = core.get("anchor")'),
]


def main():
    with io.open(SRC, encoding="utf-8") as fh:
        text = fh.read()
    for old, new in EDITS:
        n = text.count(old)
        if n != 1:
            print("FAIL - expected exactly one occurrence, found %d: %r" % (n, old[:60])
                  )
            return 1
        text = text.replace(old, new)
    banner = ('\n# （v6 派生件，由 tools/fork_v6.py 从 reference/revfresh.py 机械生成。\n'
              '#  差别只有一处：时间锚在被签的核心里，不在核心旁边。除下方五处外逐字节同 v5。）\n')
    start = text.find('"""')
    end = text.find('"""', start + 3)
    if start < 0 or end < 0:
        print("FAIL - module docstring not found")
        return 1
    text = text[:end + 3] + banner + text[end + 3:]
    with io.open(DST, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote reference/revfresh_v6.py (%d edits applied exactly once)" % len(EDITS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
