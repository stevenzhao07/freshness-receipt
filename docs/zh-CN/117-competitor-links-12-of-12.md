# 117 · G7 机器核：12 条竞品引用全部直达（含限度说明）

时间：2026-12-01 07:4x CST。只读取网，未发任何东西。

## 一、读数

```
PASS 12 / 12
落点：全部 200，无一条跳登录页 / 付费墙 / 人机挑战页
内容标记：12/12 命中
通道：全部 http-direct（无翻墙、无镜像、无 api 兜底）
```

| 件 | 状态 | 落点 |
|---|---|---|
| kiliram-agent-trust-auth-framework-00 | 200 PASS | ietf.org/archive/id/…（直连） |
| somoza-atn-agent-trust-negotiation-01 | 200 PASS | 同上 |
| khera-aurora-00 | 200 PASS | 同上 |
| duda-agent-id-framework-00 | 200 PASS | 同上 |
| cui-dmsc-agent-cdi-00 | 200 PASS | 同上 |
| das-causal-semantic-handoff-diagnostics | 200 PASS | datatracker.ietf.org/doc/… |
| arxiv 2606.28733v2（html） | 200 PASS | arxiv.org/html/… |
| arxiv 2609.27814v1（abs） | 200 PASS | arxiv.org/abs/… |
| noa-scitt-ai-agent-receipt-00 | 200 PASS | ietf.org/archive/id/… |
| lemonnier-scitt-decision-provenance-00 | 200 PASS | 同上 |
| mih-scitt-agent-action-capsule-06 | 200 PASS | datatracker.ietf.org/doc/…/06/ |
| raskar-scitt-agent-provenance-00 | 200 PASS | ietf.org/archive/id/… |

回执：`外审_20261201/linkcheck_20261201.json`（逐行 `request_url / final_url / channel / status / checked_at / content_matched / snippet / sha256_16`）。

## 二、这条绿有多硬——限度必须写在旁边

1. **内容标记用的是"文档标识串"**（`draft-kiliram`、`2606.28733` 等），它证明的是"这个 URL 现在还在服务这份文档"，**不证明**"我们引用的那句话在该文档里成立"。要证后者，得逐条把被引句贴进 `snippet` 再比对——那是下一步，不是这一步。
2. **只核了竞品引用**（12 条），没核 107 号正文里我方自己的说法所依赖的链接。
3. **一次性读数**。IETF 归档、arXiv 都会变；回执里有 `checked_at`，写"截至 2026-12-01 07:4x CST 可达"，不写"永久可达"。
4. 与我方立场无关：这 12 条是**别人的文档**，核它们只证明我们抄的地址没抄错。

## 三、门号对表（v15 §十八）

- G7「引用链接直达」：要求 200 + `content_matched` + 三分法 → 本轮 **12/12 绿（自核）**，但按 §N3 还差"记 final_url 之外的 `anchor_ok`"（这 12 条无锚点，记 N/A）。
- 因为分母只有 12，且只覆盖竞品面，我记"**绿（自核）**"，不记"G7 全绿"。

## 四、十门现在是这个样子

| 门 | 判 | 变化 |
|---|---|---|
| G3 调研 | 绿（自评） | 不变；新增 12 条可达性证据 |
| G6 外部 AI | 红（有读数） | 28/94 假放行，两家模型 |
| G7 链接 | **绿（自核）** | 本轮从"未核"变成"12/12 可达" |
| G8 可视化 | 绿 | 看板随本轮更新 |
| G1/G2/G5/G10/G11 | 红 | 要人、要原话、要第三方、要分母声明 |
| G4 | 部分 | 缺 SLSA 对照 |
| G9/G12 | N/A | 无仓库无推送 |

## 五、推送仍缺凭据（第三次确认，事实未变）

`git rev-parse` → not a git repository；`gh` 未装；`GH_TOKEN` 空。四条路（A 交互登录 / B 给 PAT / C 回家机 / D 不推）你选一条，在此之前本机交付、零外发。
