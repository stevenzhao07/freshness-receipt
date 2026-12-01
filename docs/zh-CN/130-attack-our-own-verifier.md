# 130 中文原件：我们打了自己的验证器一拳，打出一个洞

十六件负控证明"该拒的都拒对了"，此外什么都证明不了——尤其证明不了**有任何东西会被放行**：一个见谁都拒的验证器同样能拿 16/16。这和"没有规则集时拒得理由全错"是同一种假绿：看着绿，什么也没告诉你。

所以这一轮反着来：`tools/forge.py` 先构造一条合规回执，然后对它发起 13 次攻击。

## 正向对照，第一次公开

一条签名回执，`status: valid`，窗口 300 秒，观测 09:00:00Z、锚 09:00:05Z、检查 09:00:10Z、签发 09:00:20Z，在 09:02:00Z 复核，返回 **`FRESH_VALID`**，剩余 190 秒。这个数字此前在本仓从未被打印过一次。

## 十三次伪造，十三次拒绝

四类是无钥匙者，九类是持钥匙者——后者才是现实威胁，因为持钥匙的人想签什么就能签什么：

| # | 攻击 | 判定 |
|---|---|---|
| B1 | 把 `status` 改成 `revoked`，签名不动 | `REJECTED_BAD_SIGNATURE` |
| B2 | 把 `checkedAt` 往后推，窗口变宽 | `REJECTED_BAD_SIGNATURE` |
| B3 | 用自己的密钥整条重签，但保留我们的 `keyId` | `REJECTED_BAD_SIGNATURE` |
| B4 | 换一个 `keyId` 重签 | `REJECTED_KEY_ID_MISMATCH` 或 `REJECTED_BAD_SIGNATURE` |
| B5 | 签 `valid`，但附上 `revoked` 的证据 | `REJECTED_EVIDENCE_MISMATCH` |
| B6 | 锚写在依赖它的检查之后 | `INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK` |
| B7 | 复用比窗口更旧的观测 | `INDETERMINATE_EVIDENCE_OBSERVED_TOO_EARLY` |
| B8 | 把检查时刻写到未来 | `INDETERMINATE_FUTURE_ANCHOR` |
| B9 | 删掉 `keyStatus` 块 | `INDETERMINATE_NO_KEY_STATUS` |
| B10 | 说 `unknown` 却仍写 `allow` | `REJECTED_MALFORMED`（E5 先抓到矛盾） |
| B11 | 状态 `valid` 却写 `deny` | `REJECTED_MALFORMED` |
| B12 | 把 `keyStatus` 挪到签名之外 | `REJECTED_UNSIGNED_FIELD` |
| B13 | 为另一把钥匙签 | `REJECTED_KEY_ID_MISMATCH` |

零条被放行。其中两条（B4、B10）拒的理由与我们最初的预想不同，且都比预想更早被挡住——签名检查先于钥匙身份检查，决策/状态矛盾检查先于状态语义。这件事写下来而不是抹平：脚本对这两条接受任一判定词，并在输出里注明。

## 那个洞：窗口由签发方选，且没有任何上限

C1 不是一次失败的攻击。它是一次**成功的**攻击，而且是我们自己的：

> 一条声明 `maxStalenessSeconds: 315360000`（十年）的回执，九天后在默认验证器下仍然判 `FRESH_VALID`。

我们写的"验证方只能收紧、不能放宽"全都落在 `skewSeconds` 上就停了。陈旧窗口是签发方签的，于是粗心或恶意的签发方可以声明一个比钥匙寿命更长的窗口——验证方一丝不苟地检查了一个攻击者选的数字。

当天就补，且是加法：`verify(..., max_staleness_seconds=N)` 取签发窗口与验证方上限的**较小值**，与 skew 同一条方向规则。C2 用一小时上限重跑那条十年回执，在正确时刻得到 `STALE_KEY_STATUS`。默认行为不变，所以 `SPEC.md` 与 v5 封存件仍逐字节一致，16 件负控判定词一个没动。

补丁不做的事：它不在 v5 规格里、默认关闭，**不传这个参数的验证方和昨天一样暴露**。这正是 C19 这一行存在的理由——我们不声称默认就有上限。

## 这一轮改变了什么

两条新主张，一条新的"不主张"：

- **C18**——一条合规回执被放行，13 次伪造按名被拒，零放行。
- **C19**——我们**不**主张签发方的陈旧窗口默认有界；只有传了上限的验证方才拿到这个性质。
