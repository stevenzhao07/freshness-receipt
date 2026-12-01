# 118 · 表述抽查 8/8 命中，但抽出一条"我们落后"的硬证据

时间：2026-12-01 07:5x CST。只读取网。

## 一、结果

```
peers 8，全词命中 8，有缺口 0
```

逐条：kiliram 3/3（delegation / evidence / cross-domain）、somoza 3/3（capability / session receipt / negotiation）、khera 2/2（attestation / scope）、duda 2/2（metadata / identity）、cui 2/2（revocation / domain）、das 3/3（abstention / semantic drift / diagnos）、arXiv 2606 2/2（abstain / calibrat）、arXiv 2609 3/3（conformal / calibrat / trust gate）。

**限度写在最前**：这是词面存在性，不是语义核对。命中只说明那个词出现在文中，不说明我们那句判断成立；反过来说，不命中才有提示价值。

## 二、一轮里踩到的那个坑，正好是 §十七.1 写过的

第一次跑，arXiv 2609 少一条：我写的标记是 `calibration`，原文用的是 **`Calibrated Trust Gate`**。字数形一差，机器就判"不命中"——这正是"内容标记必须抄原文"那条规矩的现场版。改成形 `calibrat` 后 3/3。

记下来：**抽查词的来源必须是原文抄来的，不是凭印象写的词形**。

## 三、抽出来的硬证据：LabourCrew 已有"假接受率上界"

原文片段（`https://arxiv.org/abs/2609.27814v1`，第 3478 字符起）：

> … and a **Calibrated Trust Gate** that replaces categorical accept/reject decisions with a trust score, thresholded via **conformal risk control** for a distribution-free bound on the **false-accept rate**.

这句话的意思是：人家已经用 conformal risk control 给**假接受率**做了**分布无关的上界**（有统计保证），而且明说是要替掉"分类式接受/拒绝"。

对照我们这一轮的 28/94：**我们有一个经验计数，人家有一个统计上界。** 这一条把我们上一轮想说的话砍掉了一半——不能再说"我们把假放行率测出来了、别人没有"。

## 四、据此收敛的对外口径（第四版，再降一格）

**能说**：

- 我们在**回执层**（receipt validity）的位置上，公开了 47 件语料上两家外部模型 94 次判定的逐件结果（56.3%/40.4% 一致，假放行 28 次），并固化成可重跑的负控门（16 件，参考实现 16/16 拒绝、JS 同判）；
- 我们的判定是**确定性**的、带 **21 个唯一 reasonCode**、可被任何第三方离线复算；**行为层**的"该不该接受这个答案"不是我们的对象。

**不能说**：

- ~~"别人没有假接受率的度量"~~ → LabourCrew 已有 conformal 上界；
- ~~"全面超越竞品"~~ → 在"统计保证"这一维我们是**落后**的，只能记"我们没有上界，只有计数"；
- 不能把 28/94 当"检测率"或"能力证明"。

**还能补的一句真话**：我们的 16 件负控可以被任何人用现成语料重跑，**不需要信任我们**；对方的上界需要读者接受它的校准假设。两种东西不是同一层，不能互相替代——这句写进对外材料时须同时给出对方链接。

## 五、门号变化

- G3「全面调研（含最好的）」：本轮由 12 条可达 → 加 8 条词面抽查全部命中，并**抽出一条对方领先的实质内容**；这满足"含最好的 + 至少一条不如"的老要求，且这次"不如"是有原文引句的。
- G7 仍是绿（自核），并新增 `snippet` 级证据（词面片段逐条落到 JSON）。

## 六、推送

`git rev-parse` 仍 not a git repository，`gh` 未装，`GH_TOKEN` 空。四条路（A/B/C/D）你选一条；在此之前零外发。
