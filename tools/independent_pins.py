#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""independent_pins.py — 用一份不 import 任何仓内代码的实现，重算回执里的钉。

为什么要有这一支：`tools/check_evidence.py` 既是"写钉的人"又是"核钉的人"，
它的自检只喂合成样本。一个门自己核自己写下的东西，出错时两边一起错、还互相盖章。
这一支只信公开规则、不 import 那个门，做四件事：

  1) 清单双向核对：SHA256SUMS 里列的文件都在，磁盘上的文件都被列（互相不漏）
  2) 四面钉重算：tools/ reference/ corpus/ 与 SPEC*.md，按"相对路径排序、逐行 sha256 路径"取组摘要
  3) 与回执里 `measured_against.pins` 逐面比对
  4) 负控：在内存里把 tools/ 任取一个文件改一个字节，组摘要必须变（证明它真的对内容敏感，
     而不是只对"有哪些文件"敏感）

跳过规则写死在同一处，且与规格同文：`__pycache__`、`*.pyc`/`*.pyo`、`.git`、`.DS_Store`。
两台机器、两种换行都不该让摘要变——那是机器指纹，不是内容。

用法：python3 tools/independent_pins.py
退出码 0 = 三项全对。
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SUMS = os.path.join(ROOT, "SHA256SUMS")
RECEIPT = os.path.join(ROOT, "evidence", "pinned_cross_os_20261202.json")

SKIP_DIRS = {"__pycache__", ".git", ".mypy_cache", ".pytest_cache"}
SKIP_EXT = (".pyc", ".pyo")
SPEC_GLOB = ("SPEC.md", "SPEC-v6.md")  # 规格面：两个都钉，缺一个就会漂


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def walk_files(rel_dir):
    """相对路径（正斜杠）列表，按规范跳过缓存与版本库。"""
    out = []
    for dp, dns, fns in os.walk(os.path.join(ROOT, rel_dir)):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith(SKIP_EXT) or fn == ".DS_Store":
                continue
            out.append(os.path.relpath(os.path.join(dp, fn), ROOT).replace(os.sep, "/"))
    return out


def group_digest(rel_paths, override=None):
    """组摘要：路径排序后逐行 'sha  path'，再整体取 SHA-256。

    override: 供负控用，{relpath: 替换后的字节}，只影响内存中的重算，不碰磁盘。
    """
    paths = sorted(rel_paths)
    rows = []
    for p in paths:
        if override and p in override:
            h = hashlib.sha256(override[p]).hexdigest()
        else:
            h = sha(os.path.join(ROOT, p))
        rows.append("%s  %s" % (h, p))
    return hashlib.sha256(("\n".join(rows) + "\n").encode("utf-8")).hexdigest()


def main():
    problems = []

    # 1) 清单双向
    listed = {}
    with open(SUMS, "rb") as fh:
        for line in fh.read().decode("utf-8").replace("\r\n", "\n").split("\n"):
            if not line.strip():
                continue
            h, _, p = line.partition("  ")
            listed[p.strip()] = h.strip()
    on_disk = set(walk_files("."))
    on_disk.discard("SHA256SUMS")
    missing = sorted(set(listed) - on_disk)
    unlisted = sorted(on_disk - set(listed))
    if missing:
        problems.append("listed but absent: %s" % missing[:4])
    if unlisted:
        problems.append("present but unlisted: %s" % unlisted[:4])
    print("manifest: %d listed, %d on disk, %d missing, %d unlisted"
          % (len(listed), len(on_disk), len(missing), len(unlisted)))

    # 2) 四面重算
    groups = {
        "tools": walk_files("tools"),
        "reference": walk_files("reference"),
        "corpus": walk_files("corpus"),
        "spec": [p for p in SPEC_GLOB if os.path.isfile(os.path.join(ROOT, p))],
    }
    computed = {k: (group_digest(v), len(v)) for k, v in groups.items()}

    # 3) 与回执比对
    with open(RECEIPT, encoding="utf-8") as fh:
        receipt = json.load(fh)
    pins = receipt.get("measured_against", {}).get("pins", {})
    matched = 0
    for k, (dg, n) in computed.items():
        got = pins.get(k, {})
        if got.get("sha256") == dg and got.get("files") == n:
            matched += 1
            print("  %-10s %s  (%d files) match" % (k, dg[:16], n))
        else:
            print("  %-10s MISMATCH receipt=%s/%s computed=%s/%s"
                  % (k, str(got.get("sha256"))[:16], got.get("files"), dg[:16], n))
            problems.append("pin %s does not match" % k)
    print("pins: %d/%d groups match" % (matched, len(computed)))

    # 4) 负控：改一个字节，摘要必须变
    probe = sorted(groups["tools"])[0]
    with open(os.path.join(ROOT, probe), "rb") as fh:
        raw = fh.read()
    flipped = (raw[:1] or b"\x00")
    flipped = bytes([flipped[0] ^ 0x01]) + raw[1:]
    tampered = group_digest(groups["tools"], override={probe: flipped})
    detected = 1 if tampered != computed["tools"][0] else 0
    print("tamper: %d/1 detected (%s, one byte in memory only)" % (detected, probe))
    if not detected:
        problems.append("group digest is insensitive to file content")

    total_checks = len(computed) + 1
    print("\n%d/%d checks agree; %d problem(s)" % (total_checks - len(problems), total_checks, len(problems)))
    if problems:
        for p in problems:
            print("FAIL - %s" % p)
        return 1
    print("PASS - the receipt's pins recompute under an implementation that shares no code with the gate that wrote them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
