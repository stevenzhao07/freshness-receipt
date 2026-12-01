#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchorv6.py — 让"锚"从主张变成证明（v6 候选形态，未并入 v5 载荷）。

问题（见 docs/131）：`evidence_digest` 只覆盖 `evidence.core`，anchor 既不在摘要里、
也不在任何签名里，所以锚的时刻是按调用方所述采信。本模块给出一条加法路径：

  evidence.anchor = {"at": <iso>, "proof": {"at","coreDigest","keyId","sig"}}

  * coreDigest = sha256(canon(evidence.core)) —— 把锚绑到这一份具体证据上；
  * sig        = 锚签发方（第三方时间源/日志）对 canon({at,coreDigest,keyId}) 的签名；
  * 校验顺序：先跑 v5 判定（放行才需要证据），再核锚：四件事全对才算 FRESH_VALID_ANCHORED。

本模块不改 v5 载荷、不改 16 件语料、不改 SPEC。它是"能不能做"的证明，
不是"已经默认开启"的声明。
"""
import hashlib, hmac, json

import revfresh

ANCHORED = "FRESH_VALID_ANCHORED"


def core_digest(core: dict) -> str:
    return "sha256:" + hashlib.sha256(revfresh.canon(core)).hexdigest()


def proof_body(at: str, core: dict, key_id: str) -> dict:
    return {"at": at, "coreDigest": core_digest(core), "keyId": key_id}


def make_proof(anchor_key: dict, at: str, core: dict) -> dict:
    body = proof_body(at, core, anchor_key["keyId"])
    p = dict(body)
    p["sig"] = revfresh.sign(dict(body, alg=anchor_key.get("alg", "HMAC-SHA256")), anchor_key)
    return p


def _bad(why):
    return {"verdict": "REJECTED_ANCHOR_PROOF", "why": why, "reasonCode": "RF-A1"}


def verify_anchored(receipt: dict, at: str, key: dict, evidence: dict,
                    anchor_key: dict, max_skew_seconds: int = 300,
                    ruleset: dict | None = None, max_staleness_seconds: int | None = None) -> dict:
    base = revfresh.verify(receipt, at, key, evidence, max_skew_seconds, ruleset,
                           max_staleness_seconds=max_staleness_seconds)
    if base["verdict"] != "FRESH_VALID":
        return base  # 判定层先说话；锚只可能让结论更弱，不可能更强

    anchor = (evidence or {}).get("anchor")
    if not isinstance(anchor, dict) or "proof" not in anchor:
        return _bad("evidence carries no anchor proof; the anchor is an unsigned claim")
    proof = anchor["proof"]
    if not isinstance(proof, dict) or set(proof) != {"at", "coreDigest", "keyId", "sig"}:
        return _bad("anchor proof must carry exactly at/coreDigest/keyId/sig")

    core = (evidence or {}).get("core")
    if not isinstance(core, dict):
        return _bad("evidence.core missing")
    if proof["coreDigest"] != core_digest(core):
        return _bad("anchor proof is about a different core")
    if proof["at"] != anchor.get("at"):
        return _bad("proof time and claimed anchor time disagree")

    if anchor_key.get("keyId") is None or proof["keyId"] != anchor_key["keyId"]:
        return _bad("proof names an anchor key we do not hold")
    # 自锚：用被证明对象自己的钥匙签锚，等于没锚。
    if proof["keyId"] == (receipt.get("payload") or {}).get("subjectKeyId"):
        return _bad("self-anchored: the anchor key is the subject key")
    allowed = anchor_key.get("anchorFor")
    subject = (receipt.get("payload") or {}).get("subjectKeyId")
    if isinstance(allowed, list) and subject not in allowed:
        return _bad("anchor key is not authorized for this subject")

    body = {"at": proof["at"], "coreDigest": proof["coreDigest"], "keyId": proof["keyId"]}
    if not revfresh.signature_ok(dict(body, alg=anchor_key.get("alg", "HMAC-SHA256")), proof["sig"], anchor_key):
        return _bad("anchor proof signature does not verify")

    out = dict(base)
    out["verdict"] = ANCHORED
    out["reasonCode"] = "RF-A0"
    out["anchoredAt"] = proof["at"]
    out["anchorKeyId"] = proof["keyId"]
    out["anchorProvenance"] = "third-party signature"
    return out
