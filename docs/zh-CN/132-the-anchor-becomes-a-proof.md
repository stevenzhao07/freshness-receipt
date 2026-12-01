# 132 中文原件：把锚变成证明——131 那个洞的封堵路径

`docs/131` 公开了我们自查出的一个洞：证据摘要只覆盖 `evidence.core`，于是"锚"——唯一主张"这份证据在检查之前就已存在"的字段——只核次序，从不核来源。这一篇是修复路径，可运行，带自己的控制。

## 构造

```
evidence.anchor = {"at": <iso>,
                   "proof": {"at", "coreDigest", "keyId", "sig"}}
```

- `coreDigest` = `sha256(canon(evidence.core))`，把锚绑到**这一份**证据，而不是绑到对它的描述；
- `sig` = **锚签发方**（不是被证明对象那把钥匙）对 `canon({at, coreDigest, keyId})` 的签名；
- 校验顺序：先跑 v5 判定，只有 `FRESH_VALID` 才继续——锚只能让结论更弱，绝不能更强；随后核四件事：证明覆盖的是这一份 core、证明时刻等于所声明的锚时刻、锚钥匙是我们持有的且被授权服务于该对象、签名能验。

正确回执返回 `FRESH_VALID_ANCHORED`，并带 `anchorProvenance: "third-party signature"`。

## 十一个控制，每一个杀掉什么

| # | 情形 | 判定 |
|---|---|---|
| A1–A3 | 锚在 09:00:05Z、09:00:01Z、用 `+08:00` 写法 | `FRESH_VALID_ANCHORED` |
| A4 | 锚落在观测与检查之间 | `FRESH_VALID_ANCHORED` |
| A5 | 锚钥匙不写对象限制 | `FRESH_VALID_ANCHORED` |
| R1 | 完全没有证明——即 v5 的行为 | `REJECTED_ANCHOR_PROOF` |
| R2 | 证明有效，但指向**另一份** core | `REJECTED_ANCHOR_PROOF` |
| R3 | 声明时刻在签名后被改写 | `REJECTED_ANCHOR_PROOF` |
| R4 | 证明由我们不持有的锚钥匙签 | `REJECTED_ANCHOR_PROOF` |
| R5 | 用被证明对象自己的钥匙自锚 | `REJECTED_ANCHOR_PROOF` |
| R6 | 签名清零 | `REJECTED_ANCHOR_PROOF` |

五条放行、六条拒绝，其中 R3 正是原先能过的那一条：把锚从 `09:00:05Z` 改成 `09:00:04Z` 以前能验，现在不能。

## 这是什么，不是什么

这是**路径**，不是默认。`reference/anchorv6.py` 是包装层；`revfresh.py` 的 v5 载荷一字未动，16 件语料未动，`SPEC.md` 仍与 v5 封存件一致；不调用 `verify_anchored` 的验证方，和昨天一样暴露。

要把它升为默认，得让锚进到被签的回执里，而不是留在调用方提供的证据里——那会重签全部语料并升版规格。在那个决定做出之前，C21 保持 NOT CLAIMED，措辞收窄为"默认模式下"。这是朝封堵走的最小诚实一步，一条命令即可复算。
