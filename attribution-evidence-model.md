# Attribution Evidence Model (AEM) v0.1 — 讨论稿

日期：2026-12-15
作者：Xinghua Zhao（zhaoxinghua09-cell）
状态：**draft for discussion**。不是标准、不是采纳、不是法律意见；没有外部评审。
用途：为 NOSAI #14（“AI agent  reuse 开源作品时的归属”）提供一个可以被拆、被改、被拒的**证据框架**。

> 一句话：不要问“这个 attribution 是不是真的”，先问
> **“这是一个什么类型的 claim？由谁主张？根据什么？谁观察的？查到了哪一步？什么没有被建立？”**

---

## 1. 解决的问题与不解决的问题

**要解决**：给定一份关于“工作 A 建立在工作 B（们）之上”的说法，我们怎样记录它、评价它、复核它，
并且避免把 similarity、检索命中、一个未运行的查询或者一句自述读成“我证明了它复制”。

**不解决**：
- 不自动判断“是否构成复制/侵权”——那是法律判断，AEM 不产出。
- 不判断某段代码是否“独立创作成功”——低相似度不证明独立（arXiv:2611.07887）。
- 不评价项目/个人声誉。
- 不代替来源发现工具；AEM 是**它们输出的记录格式和证据边界**。

**与已有工作的关系**：Agent Trace、git-ai、agentdiff、Tellur 等回答“这一行是哪个 AI/会话写的”
（authorship）；AEM 回答的是 #14 的 **source lineage**（这份工作建在什么上）。
二者可以对接：Agent Trace 的 trace record 可以作为 AEM 的 `runtime_record` 类证据之一，但它不自动成为 lineage。

---

## 2. 证据来自哪里：六个 basis 类

每一条证据必须带 `basis`（来源类别）。类别本身不是“分数”；它回答 **谁可能伪造或压制它**
（对应 NOSAI PRINCIPLES 第 4 条：说明被检方能否伪造/压制证据，以及是当时观察还是事后重建）。

| basis | 是什么 | 能支持 | 通常不能支持 | 伪造/压制面 |
|---|---|---|---|---|
| `declared_by_producer` | 作者/项目自己的声明：“UIBC 借用了 X 的想法”“本项目的来源是……” | 作者如此声称；是复核的起点；是 #14 的 “inventory” | 声明不是独立观察；可以漏、可以忘、可以夸大 | 声明者可以不说、少说（沉默）；也可能把独立想到的写成“借鉴” |
| `artifact_manifest` | 依赖清单、SBOM、lockfile、imports、CITATION.cff、SPDX | 有一个**声明**的依赖/引用关系；可机读定位 | 没在清单里不等于没用过；清单里有不等于被复制到代码里 | 由项目的构建/发布流程决定；可被作者修改 |
| `runtime_record` | 工具调用/检索/文件读取日志、agent transcript、hooks | “运行时曾访问过某来源（在被记录范围内）” | 访问 ≠ 影响/复用；日志可漏（instrumentation 覆盖有限）；可以事后编辑 | 由 agent/平台记录；agent 可伪造或省略；独立网关日志更强；本身通常是事后可重建的 |
| `artifact_analysis` | 相似度、指纹、clone 检测、AST/结构比较、import 图推断 | 产生**候选**、给 review 排序/理由；发现值得看的线索 | 不能证明 derivation，低分不能证明独立（Launder-Bench；2611.07887） | 由 reviewer 计算；索引/阈值/语料决定结果；可能造假但可被复算 |
| `third_party_recheck` | 另一个独立方对**固定证据**重跑一个**明确范围**的检查 | 在范围内、该方未能伪造或压制的前提下，支持“这个结果可被他人得到” | 仍不证明范围之外；不自动证明来源；独立性要具体说明 | 取决于独立方是否真的独立、证据是否被压制、复跑是否覆盖原结论 |
| `legal_conclusion` | 律师/裁判/合规意见 | —— | **不由此模型产出** | —— |

> 规则 1：**不要用一个 basis 的结论冒充另一个 basis 的证据。**
> e.g. 一个 `artifact_analysis` 的 similarity hit 不能写成“复制成立”；一个 `declared_by_producer` 的来源清单不能写成“已验证来源”。

### 2.1 两个正交轴：carrier 与 observer

在现有 vocabulary 里有一个 **proposed** 的轴 `crosswalk_evidence_states`（见 vocabulary.yaml L789–L820）：

- `emitted` — artifact 本身带着这个值；
- `inferable` — 由消费方对 artifact 字段计算得到，issuer 没有断言；
- `referenced` — artifact 只给 pointer，指向的状态可能在 artifact 之外变化。

在 attribution 里，它仍然成立，但还要再问 **谁观察的（observer）**：

| observer | 含义 | 该记录能支持什么 |
|---|---|---|
| `producer_self` | 被评价的一方自己（或它的 agent）说的 | 只能是 self-report（与 `declared_by_producer` 配合） |
| `runtime_local` | 同一系统内部 hook/网关的日志 | “本地记录如此”；不证明完整；如果被检方控制，可被伪造/压制 |
| `platform_or_third_party` | 不受被检方单独控制的日志/平台 | 较强；仍需问“平台看到了哪一段、漏了哪一段” |
| `reviewer` | 独立 reviewer 对固定证据做了复算 | 范围与其独立性决定强度；不是 endorsement |

**要点**：`emitted` 和 `independently observed` 不是一回事；`signed` 和 `true` 也不是一回事。
一份自签来源清单说明“我声明”，不说明“我的声明被独立验证”。

---

## 3. outcome：一个闭集，并且拒绝把未查算成通过

下面是一个**建议的**状态词表（不是 canonical；欢迎改）。

| outcome | 含义 | 绝不能写成 |
|---|---|---|
| `not_assessed` | 没有查；或查询/工具失败；或超出范围。必须给 `reason`：`not_run` / `query_failed` / `out_of_scope` / `insufficient_evidence` | “没问题 / 独立 / 无来源” |
| `no_candidate` | 查询实际运行了，在当前语料/时间下没找到候选 | “已证明独立 / 没有复用” |
| `candidate_for_review` | 有候选来源；`relation` 未成立，需要人看 | “复制 / 抄袭” |
| `relation_supported` | 在明确 `scope` 与 `basis` 内，证据支持某个具体关系（例如 *author declared dependency*、*same expression*、*confirmed re-use*） | 超出 range 的“已证明”/法律结论 |
| `refuted` | 有明确的否证/复核结论，支持了“该关系不成立”（例如独立实现的有据说明） | “已证明独立/无来源”之外的任何超范围结论 |
| `disputed` | 两方记录冲突，或作者对候选提出有据的反驳但尚未判定 | 静默删除候选或者将争议写成 conclusion |

强制性规则（从 #14 的 “must recognize when origin cannot be established” 直接展开）：

1. **缺失不是清白**：`not_assessed` / `no_candidate` 不能进入任何“clean / independent”的合计。
   （我方 fgtida-contribution-discovery-evidence 的 absence discipline 和 uibc-claims-kit 的 ABSENT=不是 tick。）
2. **未知不得用默认值填补**：没有 `validity` 的 evidence 记 `unknown`，不能默认“是今天查的”。
3. **rank / similarity 不是 conclusion**：`candidate_for_review` 必须保留并列候选、理由与被排除的理由。
   不能把“最像的第一个”直接升级为 established。
4. **不推断不可观察物**：检索到不等于 attended；attended 不等于 copied；copied 不等于法律上的 obligation。
5. **不删否证**：候选被作者有理有据地反驳 → `refuted`（有明确否证）或 `disputed`（未定/冲突），
   保留理由；不是删除。

`outcome` 与人工 `review.state` 的映射（必须唯一，不允许同一记录两个不同 outcome）：

| review.state | outcome |
|---|---|
| `pending` | `candidate_for_review` |
| `accepted` | `relation_supported`（并且标明 scope/basis） |
| `rejected` | `refuted` |
| `disputed` | `disputed` |

> 与 Launder-Bench 的对应：该文对 source attribution 任务明确要求 **abstention when evidence is
> insufficient**。AEM 的 `not_assessed` 与 `candidate_for_review` 是它的记录层表达。
> 与 #14 的对应：作者说 “Any system we build must also recognize when the origin of a contribution
> cannot be established”；AEM 把这句话落成必须输出的状态。

---

## 4. 最小记录（概念字段；不是 wire format）

这不是要马上定 JSON Schema；先定“必须答什么”。如果日后要进 vocabulary，按 vocabulary 的门槛
（2+ 独立实现）走，不自己宣布 canonical。

```yaml
claim_id: "<stable id>"
subject:                 # 被评价的产出
  repo: "..."
  revision: "<commit sha / tag / swhid>"
  path: "..."            # 可选；设计层 claim 可以没有
  content_hash: "..."    # 可选；position-independent 的锚
source:                  # 主张的来源；可以多个候选，每个有自己的 relation/outcome
  - repo: "..."
    revision: "..."      # 或 swhid / pinned URL
    retrieved_at: "..."  # 若取了内容
relation:
  type: candidate | dependency | declared_source | verbatim | adaptation | translation | design_adoption | unknown
  # 让作者/评审人选择；未知就是 unknown，不强行归
assertion:
  by: "..."              # 谁主张（GitHub handle / 组织）
  at: "..."
evidence:                # 1..n；每一项都有自己的 basis/observer/scope —— 不设全局 basis
  - id: e1
    basis: declared_by_producer
    observer: producer_self
    scope: "..."         # 该证据实际覆盖的范围
    ref: "..."           # URL / commit / file / report
    as_of: "..."         # 该证据何时有效
  - id: e2
    basis: artifact_analysis
    observer: reviewer
    scope: "..."
    ref: "..."
    as_of: "..."
outcome: candidate_for_review   # §3 的闭集之一；与 review.state 按上表对应
not_established:         # 必须写：这一条没有建立的是什么
  - "..."
validity:
  as_of: "..."           # 这份记录何时有效；索引快照时间
  evidence_window: ...   # 可选；若需要两天时钟
review:                  # 人审与工具结果分开
  by: ...
  state: pending | accepted | rejected | disputed
  basis: ...
  at: ...
aggregation:             # 多条证据/多个 observer 冲突时
  rule: "any material conflict -> outcome=disputed；never average/投票抹平；逐条列出谁不同意"
```

**三个“两分”**：
- **bot output ≠ review conclusion**：`candidate_for_review` 是工具或 reviewer 找到的输入；
  人的 `review.state` 与 `basis` 是另一个对象。前者进入不了最终 provenance claim，直到后者记录结论。
- **declared ≠ confirmed**：见 §2。
- **事实层 ≠ 法律层**：license obligation 是另一个过程；AEM 不输出。

**多证据/多观察者规则**：每条 evidence 单独写 `basis`、`observer`、`scope`、`as_of`。若它们互相冲突，
`outcome = disputed`，并保留冲突双方；不得把不同 basis 的“票数”相加成一个分数。`assertion.basis`
只在确实只有一条声明时使用（即省略 `evidence` 列表的简写）；存在 evidence 列表时以各项为准。

### 4.1 “两周钟”和有效期（来自我们的 discovery evidence 贡献）

- `published_at`：来源（人/项目）何时公开发布/存在 → 关系到“能否被看见”。
- `observed_at`：agent/工具何时访问、引用或依赖它 → 关系到“是否可能影响”。
- `as_of` / index snapshot：工具结果什么时候有效。

`published_at < observed_at < subject.created_at` 只能说明**有机会**；不证明因果。
但**时间顺序不成立**（例如来源晚于产出）是一个可反驳候选的硬理由。
如果任何一项不存在：写 `unknown`，不写一个默认值。

---

## 5. “什么算好证据”：判据与反例

| 主张 | 不能用的“证据” | 可以开始谈的证据 |
|---|---|---|
| “作者说 A 受 B 影响” | “作者没说就不是” | 作者自己的声明（declared_by_producer）+ 具体出处 + 可核对的 B 的版本 |
| “A 依赖 B” | “相似” | manifest/lockfile/import + 解析到 B 的某版本；注明 declared vs lock |
| “Agent 访问过 B” | “B 在训练语料/上下文里” | 有覆盖说明的 runtime log / gateway log；注明工具/日期/缺少的段 |
| “A 与 B 相似” | “所以 A 抄了 B” | 可复算的 candidate 报告：方法、阈值、语料快照、负控、该报告的 limit |
| “B 独立实现” | “相似度低” | 不能由 similarity 证明；只能作为待审 claim + 记录支持其独立的证据（不同作者/不同过程/历史记录等） |
| “A 的作者是 AI” | “这是 AI 代码” | Agent Trace/ git-ai 的 line-level record（也只是一条记录，受 capture 覆盖限制） |
| “这不违反许可证” | “我们没找到匹配” | 法律意见；不由此模型产出 |

---

## 6. 它怎么运行（具体工作流，从一个 inventory 开始）

1. **项目自述 inventory**（self-declaration）：每个项目列“我建在什么上” + 不确定/找不到链接；
   字段见 `UIBC-PROVENANCE-INVENTORY.md`。
2. **一个 reviewer 复核**：对每个条目，选一个 basis；写 checked scope；写 not_established；
   不把 `declared` 升级成 `confirmed`，除非有 third_party_recheck 的具体复跑。
3. **bot 候选**：只产出 `candidate_for_review` 的记录 + 理由；不发布 verdict。
4. **人审**：accept / reject / disputed，带依据与日期；公开可追溯。
5. **可复审**：证据/索引/来源版本变化后按 `validity.as_of` 重查；旧记录不覆盖。

**最小试点（建议）**：先拿 `APS` 的 inventory（#14 作者承诺先做）和 UIBC 的 inventory 做 2 个样本；
然后让一个不同项目的人按同一格式复跑，观察哪些字段真的能被填上、哪些只能 unknown。
这比再发明一个“评分”更能检验模型。

---

## 7. 未解决的问题（留给 #14 / #11 一起讨论）

1. **design adoption 的证据到底是什么？** 相似度看不见；可能的只有 author declaration + 日期/版本 +
   独立 reviewer 的问答式核查。要不要单列 `design_adoption` 关系？
2. **谁算“independent”**：在不同项目里可能是同一作者/同一代码来源；AEM 需要记录
   `observer` 的独立性依据，而不是用机构名。
3. **候选被公开点名的代价**：bot 的 false positive 本身会伤害人。是否所有候选只先给作者看？
   要不要 right-of-reply？AEM 暂不解决。
4. **“attribution claim” 的存储与发现**：git note / repo file / registry / vocabulary PR？建议先按项目
   inventory 文件，等 APS 格式出来对齐。
5. **和 legal 的边界**：license 触发条件因许可证而异（署名、相同方式共享…）。AEM 只记录事实与证据边界。
6. **时间**：什么时候该重查？按 evidence class 和 claim 的 stakes（我们的 two-clock freshness）。
7. **词表进入 vocabulary 的门槛**：按 CONTRIBUTING，需要 2+ 独立实现；此前只能 `status: proposed`。
   我们可以先在 discussion / issue 里工作，不抢 canonical。

---

## 8. 与现有术语/标准的相邻关系（不重复造词）

- `crosswalk_evidence_states`（emitted / inferable / referenced）— 引用而不是重命名；AEM 加 `observer`/`outcome`。
- W3C PROV-O `wasDerivedFrom` / `wasAttributedTo` — 可做语义底层；但 PROV 不提供证据真伪或独立观察，AEM 是证据层。
- Agent Trace `contributor.type` — 作者归属（含 `unknown`）；不是来源归属。
- SLSA/SCITT — provenance 的签名/日志机制；可承载 AEM 的 evidence record，但不产生 claim。
- 我方 ITU-T FG-TIDA contribution 的 absence discipline / two-clock — 这里复用，注明“for consideration, not approved text”。
- our `uibc-claims-kit` 的 `ACCEPT | REFUSE(reason) | ABSENT` — 是 claim 形状的检验启发；AEM 的 outcome 不是它的复制。

### 8.1 What is not new here — 前身与增量边界

这个草案**不主张**下列任何概念是我们首创：

- W3C PROV-O 已有 `wasDerivedFrom` / `wasAttributedTo` 等关系词；
- Tellur 已区分多种 capture 机制并写明 hash chain 不证明“全部被捕获”；
- Agent Trace 已有 `contributor.type = unknown` 与通用 `related` URL；
- Launder-Bench 已明确要求 source attribution **abstain when evidence is insufficient**；
- 我方的 absence discipline、`uibc-claims-kit`、`crosswalk_evidence_states` 与 ITU 贡献也都先于本稿。

本稿的**增量主张**仅是：把上述要求组合成一套可逐条填写的 attribution 记录字段、统一的 outcome 闭集和
分类（record-discipline vs detection-capability）负控。这是讨论稿，不是新标准，也没有做穷尽 prior-art 检索；
“本次未见”不等于“不存在”。

---

## 9. 版本与边界

- **v0.1, 2026-12-15**：初稿，用于讨论；尚无外部评审，尚无第二个实现。
- 这是 **proposal**，不是 NOSAI 的立场；不是任何标准或组织的认可。
- 如果被采纳为 vocabulary 的一部分，必须走 vocabulary 的公开 PR/复核流程，并保留 PRINCIPLES 4/5/7 的边界：
  参与不等于同意，讨论不产生决定，列出不等于背书。
- 可以引用：`Attribution Evidence Model v0.1, zhaoxinghua09-cell, 2026-12-15 (discussion draft)`。

---
© 2026 Xinghua Zhao (ORCID 0009-0001-0512-1237). This is a public record of a discussion draft; you may quote and reproduce it with attribution.
