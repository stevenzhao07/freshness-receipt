#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""forge.py — 先证明"能放行"，再证明"放行的都是真的"。

十六件负控只能证明"该拒的都拒了"。一个全部拒绝的验证方也能 16/16。
本脚本补两件此前本仓从未公开的事：

  A. 正向对照：构造一条合规回执，必须判 FRESH_VALID。拒绝一切不算通过。
  B. 伪造攻击：从这条合规回执出发做 13 次攻击（无钥匙者 4 次、持钥匙者 9 次），
     每一次都必须被拒，且不得出现 FRESH_VALID。
  C. 一条已知上限：签发方自选陈旧窗口（本例 10 年），默认验证方会放行；
     传入 max_staleness_seconds 上限后必须判 STALE_KEY_STATUS。
     这条不记为失败，记为"已公开的边界"——它存在，就写在这里。

退出码 0 = 正向成立、13 次攻击全拒、已知上限的行为与文档一致。
零第三方依赖；只需要 python3。
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "reference"))
import revfresh

T = {
    "observed": "2026-12-01T09:00:00Z",
    "anchor": "2026-12-01T09:00:05Z",
    "checked": "2026-12-01T09:00:10Z",
    "decided": "2026-12-01T09:00:20Z",
    "at": "2026-12-01T09:02:00Z",
    "late": "2026-12-11T09:00:00Z",
}
STALE = 300


def key():
    k = json.load(open(os.path.join(ROOT, "corpus", "keys.json"), encoding="utf-8"))["keys"]["hmacTest"]
    k = dict(k)
    k["secret"] = bytes.fromhex(k.pop("secretHex"))
    return k


def ruleset():
    return revfresh.load_ruleset(os.path.join(ROOT, "reference", "RULESET.json"))


def evidence(status="valid", observed=T["observed"], anchor=T["anchor"], subject=None, k=None):
    k = k or key()
    return {"core": {"subjectKeyId": subject or k["keyId"], "status": status, "observedAt": observed},
            "anchor": {"at": anchor}}


def good(k, rs, ev):
    payload = {
        "receiptId": "rcpt-forge-0001",
        "issuer": "issuer:example-org",
        "decidedAt": T["decided"],
        "subjectKeyId": k["keyId"],
        "alg": "HMAC-SHA256",
        "rules": {"ruleVersion": rs["ruleVersion"], "skewSeconds": 300, "ruleDigest": revfresh.ruleset_digest(rs)},
        "decision": "allow",
        "keyStatus": {"resolver": "resolver:example", "status": "valid", "checkedAt": T["checked"],
                      "maxStalenessSeconds": STALE, "evidenceDigest": revfresh.evidence_digest(ev)},
    }
    return revfresh.make_receipt(payload, k)


def resign(payload, k):
    return {"schema": revfresh.SCHEMA, "payload": payload, "signature": revfresh.sign(payload, k)}


def main():
    k, rs = key(), ruleset()
    ev = evidence(k=k)
    base = good(k, rs, ev)
    fails, rows = [], []

    # A. 正向对照
    r = revfresh.verify(base, T["at"], k, ev, ruleset=rs)
    rows.append(("A. positive control (untouched receipt)", "FRESH_VALID", r["verdict"]))
    if r["verdict"] != "FRESH_VALID":
        fails.append("positive control did not pass: %s" % r)

    def attack(name, receipt, evid, at=T["at"], want=None, cap=None):
        r = revfresh.verify(receipt, at, k, evid, max_skew_seconds=300, ruleset=rs,
                            max_staleness_seconds=cap)
        got = r["verdict"]
        ok = got != "FRESH_VALID" and (want is None or got in want)
        rows.append((name, " | ".join(want) if want else "anything but FRESH_VALID", got))
        if not ok:
            fails.append("%s -> %s (%s)" % (name, got, r))

    def mutate(fn, evid=ev):
        p = json.loads(json.dumps(base["payload"]))
        fn(p)
        return resign(p, k)

    # B1–B2 无钥匙：改字节不改签名
    p = json.loads(json.dumps(base))
    p["payload"]["keyStatus"]["status"] = "revoked"
    attack("B1 flip status, keep signature", p, ev, want="REJECTED_BAD_SIGNATURE")
    p = json.loads(json.dumps(base))
    p["payload"]["keyStatus"]["checkedAt"] = T["late"]
    attack("B2 move checkedAt later, keep signature", p, ev, want="REJECTED_BAD_SIGNATURE")

    # B3–B4 无钥匙：拿自己的钥匙重签，冒充同一把
    outsider = {"alg": "HMAC-SHA256", "keyId": k["keyId"], "secret": b"\x00" * 32}
    p = json.loads(json.dumps(base["payload"]))
    attack("B3 re-sign with attacker key, same keyId", resign(p, outsider), ev, want="REJECTED_BAD_SIGNATURE")
    other = {"alg": "HMAC-SHA256", "keyId": "sha256:" + "77" * 32, "secret": b"\x11" * 32}
    attack("B4 re-sign with a different keyId", resign(p, other), ev,
           want=("REJECTED_KEY_ID_MISMATCH", "REJECTED_BAD_SIGNATURE"))

    # B5–B13 持钥匙：回执自己签的，但说的不是真的
    bad_ev = evidence(status="revoked")
    p = json.loads(json.dumps(base["payload"]))
    p["keyStatus"]["evidenceDigest"] = revfresh.evidence_digest(bad_ev)
    attack("B5 claim valid, evidence says revoked", resign(p, k), bad_ev, want="REJECTED_EVIDENCE_MISMATCH")

    late_anchor = evidence(anchor="2026-12-01T10:00:00Z")
    p = json.loads(json.dumps(base["payload"]))
    p["keyStatus"]["evidenceDigest"] = revfresh.evidence_digest(late_anchor)
    attack("B6 anchor written after the check", resign(p, k), late_anchor,
           want="INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK")

    old_ev = evidence(observed="2026-12-01T08:55:00Z")
    p = json.loads(json.dumps(base["payload"]))
    p["keyStatus"]["evidenceDigest"] = revfresh.evidence_digest(old_ev)
    attack("B7 reuse an observation older than the window", resign(p, k), old_ev,
           want="INDETERMINATE_EVIDENCE_OBSERVED_TOO_EARLY")

    attack("B8 date the check in the future",
           mutate(lambda q: q["keyStatus"].update({"checkedAt": "2026-12-01T10:00:00Z"})), ev,
           want="INDETERMINATE_FUTURE_ANCHOR")
    attack("B9 drop the keyStatus block", mutate(lambda q: q.pop("keyStatus", None)),
           ev, want="INDETERMINATE_NO_KEY_STATUS")
    attack("B10 say unknown instead of valid",
           mutate(lambda q: q["keyStatus"].update({"status": "unknown"})), ev,
           want=("INDETERMINATE_UNKNOWN_STATUS", "REJECTED_MALFORMED"))
    attack("B11 allow with a deny decision",
           mutate(lambda q: q.update({"decision": "deny"})), ev, want="REJECTED_MALFORMED")
    p = json.loads(json.dumps(base))
    p["keyStatus"] = p["payload"]["keyStatus"]
    attack("B12 put keyStatus outside the signed payload", p, ev, want="REJECTED_UNSIGNED_FIELD")
    attack("B13 sign about another key",
           mutate(lambda q: q.update({"subjectKeyId": "sha256:" + "77" * 32})), ev,
           want="REJECTED_KEY_ID_MISMATCH")

    # C. 已知上限：签发方自选窗口，默认无上限
    p = json.loads(json.dumps(base["payload"]))
    p["keyStatus"]["maxStalenessSeconds"] = 315360000  # 十年
    ten_years = resign(p, k)
    r = revfresh.verify(ten_years, T["late"], k, ev, max_skew_seconds=300, ruleset=rs)
    rows.append(("C1 issuer declares a ten-year window, default verifier", "documented: FRESH_VALID",
                 r["verdict"]))
    if r["verdict"] != "FRESH_VALID":
        print("note: default no longer accepts an issuer-chosen long window (%s)"
              % r["verdict"], file=sys.stderr)
    r = revfresh.verify(ten_years, T["late"], k, ev, max_skew_seconds=300, ruleset=rs,
                        max_staleness_seconds=3600)
    rows.append(("C2 same receipt, verifier caps the window at 1 h", "STALE_KEY_STATUS", r["verdict"]))
    if r["verdict"] != "STALE_KEY_STATUS":
        fails.append("verifier-side cap did not bite: %s" % r["verdict"])

    w = max(len(n) for n, _, _ in rows)
    print("%-*s  %-46s  %s" % (w, "attempt", "must be", "got"))
    for n, want, got in rows:
        print("%-*s  %-46s  %s" % (w, n, want, got))
    print("\npositive: %s | attacks refused: %d/%d | known limit documented: %d"
          % ("ok" if not fails else "FAILED", len(rows) - 3 - len(fails), 13, 2))

    if fails:
        print("\nFAIL:")
        for f in fails:
            print("  - " + f)
        return 1
    print("\nPASS - one real receipt is accepted, thirteen forgeries are refused by name, "
          "and the issuer-chosen window is a published limit with an opt-in ceiling")
    return 0


if __name__ == "__main__":
    sys.exit(main())
