#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_anchor.py — 锚证明的 11 项控制（5 该放行、6 该拒）。

对应 docs/131 公开的第二个洞：`evidence_digest` 只覆盖 core，锚自身的时刻没有任何签名，
所以在 v5 里"证据在检查前已被锚定"是按调用方所述采信。

本脚本证明这条加法路径能做、且自证得住：
  A1–A5 正例（不同时刻、换一个合法时区写法）必须 FRESH_VALID_ANCHORED；
  R1–R6 伪造（没有证明 / 证明指向别的 core / 时刻被改 / 换一把不认识的锚钥匙 /
        自锚 / 篡改签名）必须 REJECTED_ANCHOR_PROOF 或更早的判定。
退出码 0 = 全部符合预期。零第三方依赖。
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "reference"))
import anchorv6, revfresh, forge

T = forge.T


def setup():
    k = forge.key()
    rs = forge.ruleset()
    ak = {"alg": "HMAC-SHA256", "keyId": "sha256:" + "a1" * 32,
          "secret": b"\x5a" * 32, "anchorFor": [k["keyId"]]}
    return k, rs, ak


def build(k, rs, ak, core, anchor_at):
    ev = {"core": core, "anchor": {"at": anchor_at, "proof": anchorv6.make_proof(ak, anchor_at, core)}}
    return ev, forge.good(k, rs, ev)


def main():
    k, rs, ak = setup()
    core = forge.evidence(k=k)["core"]
    rows, fails = [], []

    def check(name, ev, receipt, want, akk=None):
        at_key = akk or ak
        r = anchorv6.verify_anchored(receipt, T["at"], k, ev, at_key, 300, rs)
        got = r["verdict"]
        ok = got in want
        rows.append((name, " | ".join(want), got))
        if not ok:
            fails.append("%s -> %s (%s)" % (name, got, r.get("why", "")))

    # A. 正例
    for label, at_a in [("anchor at 09:00:05Z", "2026-12-01T09:00:05Z"),
                        ("anchor immediately after observation", "2026-12-01T09:00:01Z"),
                        ("anchor as +08:00 offset", "2026-12-01T17:00:05+08:00")]:
        ev, r = build(k, rs, ak, core, at_a)
        check("A: " + label, ev, r, [anchorv6.ANCHORED])

    # A4 同 core，锚更早但仍合法（介于观测与检查之间）
    ev, r = build(k, rs, ak, core, "2026-12-01T09:00:02Z")
    check("A: anchor between observation and check", ev, r, [anchorv6.ANCHORED])

    # A5 另一把被授权为"别的对象"服务的锚钥匙，仍可验（证明显式绑定 subject）
    ak2 = dict(ak, keyId="sha256:" + "a2" * 32, anchorFor=None)
    ev, r = build(k, rs, ak2, core, "2026-12-01T09:00:05Z")
    check("A: anchor key without anchorFor restriction", ev, r, [anchorv6.ANCHORED], akk=ak2)

    # R. 伪造
    ev, r = build(k, rs, ak, core, "2026-12-01T09:00:05Z")
    ev1 = {"core": core, "anchor": {"at": "2026-12-01T09:00:05Z"}}
    check("R1 no proof at all", ev1, r, ["REJECTED_ANCHOR_PROOF"])

    other_core = dict(core, observedAt="2026-12-01T08:59:59Z")
    ev2 = {"core": core,
           "anchor": {"at": "2026-12-01T09:00:05Z",
                      "proof": anchorv6.make_proof(ak, "2026-12-01T09:00:05Z", other_core)}}
    check("R2 proof is about a different core", ev2, r, ["REJECTED_ANCHOR_PROOF"])

    ev3 = json.loads(json.dumps(ev))
    ev3["anchor"]["at"] = "2026-12-01T09:00:04Z"
    check("R3 claim time rewritten after signing", ev3, r, ["REJECTED_ANCHOR_PROOF"])

    stranger = {"alg": "HMAC-SHA256", "keyId": "sha256:" + "b9" * 32, "secret": b"\x77" * 32}
    ev4 = {"core": core,
           "anchor": {"at": "2026-12-01T09:00:05Z",
                      "proof": anchorv6.make_proof(stranger, "2026-12-01T09:00:05Z", core)}}
    check("R4 proof signed by an anchor key we do not hold", ev4, r, ["REJECTED_ANCHOR_PROOF"])

    selfkey = dict(k)
    selfkey["anchorFor"] = None
    ev5 = {"core": core,
           "anchor": {"at": "2026-12-01T09:00:05Z",
                      "proof": anchorv6.make_proof(k, "2026-12-01T09:00:05Z", core)}}
    check("R5 self-anchored with the subject key", ev5, r, ["REJECTED_ANCHOR_PROOF"])

    ev6 = json.loads(json.dumps(ev))
    ev6["anchor"]["proof"]["sig"] = "0" * len(ev6["anchor"]["proof"]["sig"])
    check("R6 proof signature zeroed", ev6, r, ["REJECTED_ANCHOR_PROOF"])

    w = max(len(n) for n, _, _ in rows)
    print("%-*s  %-24s  %s" % (w, "case", "must be", "got"))
    for n, want, got in rows:
        print("%-*s  %-24s  %s" % (w, n, want, got))
    waived = sum(1 for _, _, g in rows if g.startswith(("REJECTED_", "INDETERMINATE_", "STALE_")))
    print("\n%d cases: %d anchored, %d refused by the anchor layer" % (len(rows), len(rows) - waived, waived))
    if fails:
        print("\nFAIL:")
        for f in fails:
            print("  - " + f)
        return 1
    print("\nPASS - a signed anchor turns 'the anchor is a claim' into 'the anchor is a proof'; "
          "five valid receipts anchor, six forgeries are refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
