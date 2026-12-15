# 竞品与最佳实践扫描：AI agent 复用开源作品时的归属

调研日期：2026-12-15（Asia/Shanghai）
范围：与 NOSAI Discussion #14 直接相关的公开工具、标准、论文与基准
方法：GitHub API + 原始文档/论文页面；星数、推送时间是 **2026-12-15 的 GitHub 快照**，会变

> 结论先行：现有生态很强，但大多回答的是另一个问题——“这一行是谁写的（人还是哪个 AI）”。
> #14 问的是“这份工作**建立在哪些早期工作之上**”。把两者混在一起谈，会高估现有工具已经解决的问题。
> 本次扫描看到的共同缺口是：现有工具擅长回答“谁写的”，对“上游来源”最多给候选。下面是一个**记录层**的补位提案：把证据的强度、缺失与观察者说清楚。它是讨论稿，不是竞品排名，也没有做过穷尽检索。

---

## 1. 先把两个常被混称的问题分开

| 问题 | 代表产物 | 今天成熟度 |
|---|---|---|
| **A. 作者归属**：这一行代码是 human、哪个 agent、哪个 model 写的？能否追到那次会话？ | Cursor Agent Trace、git-ai、agentdiff、Tellur、Semantica、Origin、Agent Blame、Copilot audit log | 2026 年出现不少工具；记录格式开始收敛（Agent Trace 0.1.0） |
| **B. 来源归属（#14）**：这份产出了解/改写了哪些**早期开源作品**、谁的原作？能否保留到改名、翻译、重写、只借设计之后？ | Copilot code referencing（仅字面匹配）、snippet matching（Black Duck / SCANOSS / JFrog / Provenire / CodeGenLink）、clone 检测（JPlag/MOSS）、学术基准（Launder-Bench 等） | 仍然只有**候选生成**；没有可信的“推导关系”自动证明。Launder-Bench 显示最强静态方法 pairwise AUROC 0.66、归因的校准信用仅 1–2% |

Agent Trace 规范把这一边界写得最直白——它的 **Non-Goals** 包括 “Training Data Provenance: We don't track what training data influenced AI outputs” 和 “Code Ownership: does not track legal ownership or copyright”。它要解决的是 A，不是 B。

**非首创声明**：W3C PROV-O 已有 `wasDerivedFrom`/`wasAttributedTo`；Tellur 已经区分 capture 机制并写出 hash chain 边界；Agent Trace 已有 `unknown` 与通用 `related`；Launder-Bench 已明确要求 abstention。本稿的增量只是把这些**组合成记录字段与负控**，不主张概念首创或优先权。

---

## 2. 竞品地图（按层）

### 2.1 作者归属 / AI 代码 provenance 工具（最热，但不是 #14 的直接答案）

| 项目（GitHub） | 快照 | 做法 | 它能establish | 缺口（对 #14） |
|---|---|---|---|---|
| **Agent Trace**（Cursor 提案，https://agent-trace.dev） | 0.1.0 RFC，2026-01；贡献名单含 Amp、Cline、Cloudflare、Cognition、git-ai、Jules、OpenCode、Tapes、Vercel | vendor-neutral JSON TraceRecord：`contributor.type` human/ai/mixed/**unknown**、文件与行区间、`content_hash`、conversation URL、model_id；存储方式不规定 | 某 revision 的哪些行由哪个 AI/会话产生；有一个 `unknown` 贡献者态 | **明确不做 training-data provenance**；无专门的检索→生成/来源归属字段（只有通用 `related` URL，不能证明影响）；`unknown` 只指“作者不明” |
| **git-ai**（git-ai-project/git-ai，最后 push 12-14） | v1.7.7（11-30） | Git 扩展 + hooks；每行 AI 代码关联 agent/model/prompt；`git ai blame` | 行级 AI 参与、prompt 历史、agent/model | 同上：没有“借鉴了谁的代码”；记录依赖 hook 覆盖；不构成独立观察 |
| **agentdiff**（codeprakhar25/agentdiff） | Rust，Apache-2.0/MIT；最后 push 06-08 | 7+ agent hooks；把 agent、model、prompt 摘要、行号写进 git history，**每条 Ed25519 签名**；可 `verify` | 具名记录“哪个 agent 写了哪些行”；记录在作者时间产生 | **仍只是 source-line authorship**；签名只证明“这条记录由该 key 签”，不能证明记录完整或由独立方观察；不答来源问题 |
| **Tellur**（sydneyvb-nl/tellur） | 最后 push 08-04 | 本地-first；行级 provenance、PR 风险、策略、tamper-evident log；支持 Agent Trace 导出、SLSA v1.0、SPDX 2.3 AI annotations | 行级 AI 使用证据、会话/完整性；它明确区分 5 种 capture 机制的强度 | 它自己的 SECURITY：**hash chain 只暴露被记录内容的修改，不能证明“所有真实动作都被捕获”**；attribution quality bounded by integration；对象是 AI 写作，不是 prior-art 来源 |
| **Semantica**（semanticash/cli） | Go/MIT；最后 push 12-14 | Git hooks + ingest agent 数据；commit lineage、PR、agent session；semantic lineage | 提交/PR 层面的 AI 参与与工作流 | 仍是作者/会话谱系，不是上游来源谱系 |
| **Origin CLI**（opsworks-co/origin-cli） | 最后 push 12-11 | 旁听 Claude Code、Cursor、Codex…；prompts/tokens/diffs 存 git notes/refs | 每一行对应哪个 agent/prompt | 同上；不解决“想法来自哪里” |
| **Agent Blame**（mesa-dot-dev/agentblame） | 最后 push 05-11 | CLI + 浏览器扩展；在 GitHub PR 里标 AI 行；squash/rebase 保留归属 | 行级 AI 标记 | 同上是 authorship 标记，不是来源归属 |
| **CodeDNA**（pavan270225/codedna） | 最后 push 12-14 | 源码内写入 `codedna:` provenance header + VS Code 扩展；把行分为 Human/AI/Ambiguous | 源码内“此段由人还是 AI 写”的提示 | 分类基于启发式（readme 明列 “Classification Heuristics”）；非来源 |
| **agent-prov**（phoenix-assistant/agent-prov） | 最后 push 05-02 | post-commit classifier + SQLite；AST-level、model tag、review depth | AI 生成比例、文件级报告 | 检测器启发式，非 prior-art 来源 |

> 这些项目不应被贬低：它们解决的是 review 与问责的真问题，且 Tellur 的 capture-guarantee 记录方式值得学。
> 但它们与 #14 的问题不是同一个；若把它们当作“已经做了 attribution”，会留下**“上游来源”这个空档**。

### 2.2 AI coding 产品内置的“代码来源引用”

**GitHub Copilot code referencing**（2026-02-18 扩到 Copilot coding agent）
- 官方说明：比较候选建议及周围约 **150 字符**，对 GitHub 上 **public** 仓库的索引匹配。
- 限制：索引**每几个月刷新**；private repo 与 GitHub 之外的代码不在检索范围；可能引用已被删除/移动的旧索引条目。
- coding agent 命中时在 session log 中高亮并给原代码链接；**不支持 “Suggestions matching public code” 的 Block 模式**，只能高亮。
- 另有 duplication-detection filter：约 65 个 lexeme（平均约 150 字符）的 public 代码匹配可被阻止/提示。
- 价值：这是已部署的“字面/近似匹配 → 给链接和可能的 license”方案。
- 边界：改写、翻译、跨语言重写、只采用设计——基本看不见；private/non-GitHub 源看不见；“没匹配”不代表独立。

### 2.3 代码片段 / 相似度匹配（涉及来源发现）

| 工具/研究 | 做法 | 能做 | 不能做 |
|---|---|---|---|
| **Black Duck Snippet Matching**（Synopsys） | 商业 snippet/fingerprint 扫描 | 大语料上找与已知开源代码片段相似的片段 | 不证明 derivation；改写/设计层弱；需商业语料与许可 |
| **SCANOSS** | 开源嗅觉式 snippet 识别（fingerprint -> 匹配） | 发现相似片段、license 候选 | 仍以片段匹配为据；非独立结论 |
| **JFrog Snippet Detection**（发布博客） | 片段检测，保护二进制/源代码中的“copied snippets”，涵盖 human/AI 生成 | 把 snippet 匹配带入其制品安全平台 | 同上；覆盖与其索引有关 |
| **Provenire**（4thIS/opensource_contest_provenire，alpha） | 把 PR 中的 AI 生成代码与开源代码指纹匹配；README 自称对改名后仍可 caught | 开放、面向 PR 的“AI license laundering”入口；是把问题讲得最接近的 OSS 尝试之一 | 作者自我描述为早期工作；本次未独立实测；相似度仍是候选，不是 derivation；措辞需回原文 |
| **CodeGenLink**（danielebifolco/CodeGenLinkTool，ASE 2025） | VS Code + Copilot Chat 扩展：给出相似代码链接与可能有帮助的 license 信息 | 将“candidate source + license”呈现给开发者 | 论文自述方法是 similarity analysis + 过滤无关链接；仍是候选；不证明 source |
| **JPlag / MOSS** | token/结构相似度，为抄袭检测而建 | 高相似度可作为调查起点 | 低分不是独立；Launder-Bench/arXiv:2611.07887 都证明这点 |

**关键量化证据（都读过摘要原文）**

1. **arXiv:2611.07887**（2026-11-05，Moumoula 等）
   - 69 次 agent 重写，来自 6 个 copyleft Python 项目（source-conditioned rewrite）。
   - ground-up rearchitecture prompt 下，**多数改写低于 25% JPlag 相似度**，但仍通过同一行为 harness。
   - **超过 1/3 的配置**中，同一配置的三次重复跨过阈值 → 单次低分不稳定。
   - 改写保留的 imports/fingerprint facts 比无关项目多，但手写独立实现也一样多 → 这些信号不比瞎猜更能分开两组。
2. **Launder-Bench，arXiv:2611.01966**（2026-11-01）
   - 282 个真实仓库；Launder-Bench-Pair 1,128 对，Attr 229 条。
   - 最强静态方法在 pairwise detection 上只到 **0.66 AUROC**。
   - repository encoders 把真源排第一的查询最多 **22%**，但“calibrated attribution credit”只有 **1–2%**。
   - 明确要求 **abstention when evidence is insufficient**；“ranking the most similar source does not establish derivation when independent implementations can be similarly close”。
3. **《Can we trust the source? A systematic review of watermarking and attribution for AI-generated code》**（Information and Software Technology，2026；31 篇 primary studies）
   - 两条路：主动（watermark 生成过程）vs 被动（authorship attribution）。
   - 被动方法在 **refactoring / variable renaming** 等常见变换下显著退化；主动水印一般保留功能与可读性，但需要改生成过程且有健壮性边界。

### 2.4 供应链 / 内容 provenance（正式、可签名，但对象不同）

| 标准/工具 | 管什么 | 为什么不是 #14 的答案 |
|---|---|---|
| **SLSA**（v1.2 已含 **Source Track** L1–L3） | 构建/来源 revision、控制过程、可验证 provenance | 记录“这个制品从哪个 revision 怎么构建出来”；前提是 source 过程被记录；不识别“来自别家项目的设计/改写” |
| **in-toto + Sigstore/Rekor** | 签署的 step attestation、透明日志、可查签名 | 是机制，不是来源发现；记录者是参与者 |
| **SCITT**（RFC 9942 / 9943） | 签名的 statement + receipt，可注册到 transparency service | 可用来承载“attribution claim”，但不产生 claim |
| **C2PA Content Credentials** | 媒体资产签名 manifest、编辑/AI 生成历史 | 面向媒体；签名者声明≠事实；对代码/设计的 derivation 不适用 |
| **W3C PROV-O** | `prov:wasDerivedFrom` / `prov:wasAttributedTo` 等泛用本体 | 词已存在；不自带可信证据；自签 PROV 仍是自述 |
| **SWHID / Software Heritage**、**SPDX**、**PURL/CPE** | 内容地址、许可证、包标识 | 是给“源”钉身份的好积木；不判断两者有无 derivation；改写后 SWHID 不同 |
| **CycloneDX / SPDX SBOM** | 声明依赖 | 覆盖 declared dependencies；不覆盖 prompt-to-code 的借用或设计采用 |

### 2.5 可观测性与会话证据（“当时到底发生了什么”）

- **OpenTelemetry GenAI semconv**（2026 年仍在 development）：覆盖 agent identity、invoke_agent、execute_tool、retrieval、messages、tools、data_source.id、evaluation。
  第三方 gap analysis（`a2a-settlement/otel-agent-provenance/docs/gap-analysis.md`）指出缺口：**source influence / retrieval→generation link / content integrity / attestation / multi-agent derivation**。其中 `gen_ai.data_source.id` 不等于“output 的来源”，重要区分：**retrieved ≠ attended/cited/ignored**。
- **Soei**（arXiv:2610.39468，2026-10-29）：45 个真实 coding-agent sessions、102,233 条记录、20,577 tool executions 的实测；提出 hash-chained local ledger + W3C PROV-aligned graph + “把 claim of completion 和 proof 分开”。它统计：编辑后无独立检查的 code-editing episodes 估计 23.4%；**57.8% 的 to-dos**（agent 编辑后标为 complete）在中间没有 proof。
  它证明可观测性空白很大，但仍是 **session 内部**的证据，非跨项目来源归属。
- **Sediment**（`sediment-ai/sediment`，self-hosted evidence store）：记录 model calls、code changes、developer decisions、check results；解决“agent 产出哪部分被保留、进到哪个 commit、是否过 CI”。同样是 authorship/session 证据。

### 2.6 “这件事为什么会悄悄出错”——与网页/论文对齐的旁证

- **arXiv:2610.28655《What Git Does Not Record》**（NeurIPS 2026 AI-Native Academia workshop）：审计两个 AI 辅助研究仓库的 provenance legibility。`Co-Authored-By` trailer 在 A 仓覆盖 121 个含 AI trailer 的提交中的 66 个；在 B 仓，39 个修改“agent 工作笔记文件”的提交里只有 1 个（**2.6%**）带该 trailer。同一仓库不同渠道给出的比例不一致，**不能把任何一个比率解读成 AI involvement rate**；作者“field-by-field 列出哪些 provenance claim 这些 trace 支持、哪些不支持、哪些回答得自信却错误”。
  对我们的启示：**没有渠道可以单独被当作完整记录；缺失 ≠ 没发生。**
- **OpenTelemetry gap analysis**（上）把“what the agent does”与“why to trust its output”分开。
- **ACM TOSEM 2026**“Does Your Neural Code Completion Model Use My Code? A Membership Inference Approach”（DOI 10.1145/3742785）：尝试检测代码补全模型是否使用了某段代码（membership inference）；是另一条“模型层”路线，现实精度/成本需单独评估，不能当实际复用证据。

---

## 3. 竞品能力对照（对 #14 的贴合度）

| 能力 / 问题 | Copilot code referencing | Agent Trace / git-ai / agentdiff / Tellur | Snippet/clone 扫描（Black Duck/SCANOSS/Provenire/JPlag） | SLSA/SCITT/PROV | 我们的 AEM v0.1 提案 |
|---|---|---|---|---|---|
| 谁写了这行（AI/agent/model/conversation） | —（code referencing 给的是 public 代码来源链接，不是作者归属） | ✅ 主打（Tellur 另分 capture 强度） | ✗ | ✗ | 不抢这个；可对接 |
| 引用/借鉴的**上游来源** | 仅字面~150 字符 public GitHub | ✗ 非目标 | 只能给 candidate | ✗ | **主张的 Core：lineage claim** |
| 改写/翻译/设计采用 | ✗ | ✗ | 弱且无 derivation 结论（Launder-Bench） | ✗ | 只说 `candidate` / `not_established`；不假装能自动判定 |
| 区分“检索到”/“实际影响” | —（有匹配≠影响，但无此层） | 部分：Tellur 分 capture 强度；多数不含影响/检索关系 | 部分：只给相似候选，不证明影响 | ✗ | **evidence class / observer** |
| 缺失/未评估与“没找到”分开 | ✗（没匹配=不显示） | Agent Trace 有 `unknown`（仅作者） | 部分（Launder-Bench survey 提出 abstention） | ✗ | **absence discipline：no_record_found / query_failed / not_assessed** |
| 有效期 / 索引快照 | 索引几个月刷新 | … | 各有索引 | 依签名/日志 | **two clocks / validity window** |
| 人审与 bot 输出分开 | 不涉及 | 不涉及 | 不涉及 | 不涉及 | **review record 是 claim；bot 只是输入** |
| negative controls / 可复跑评估 | 官方只给机制说明 | 有测试但非“来源”任务 | JPlag/Launder-Bench 有基准；多数工具无 | 有 conformance | **负控用例集 + 可复验的“能红”检查** |
| 公开参与/自述边界 | — | Tellur 明写 capture 限制 | — | — | 继承 PRINCIPLES 4/5/6；**不主张 ownership/法律结论** |

**我们建议采用的可检验判据（不是排名）**：
1. 不把 similarity / 检索命中当结论；输出是候选队列 + 理由。
2. 任何结论都带 evidence class、observer、范围、有效期；不存在“默认 PASS”。
3. 对无法确立的关系给出 `not_established` 而不是沉默/独立；对没查的给出 `not_assessed`。
4. 有能证明检查会失败的 negative controls；一个在空输入上也绿的 bot 不能算检查。
5. 允许第三方复跑；不复用被检方的验证代码。
6. 人审是独立的一层，可追溯、可反驳、可重新开启。

本次扫描（只读 README/摘要/规范页，未逐工具实跑）**没有找到一份公开材料同时做到这六条**；这不等于不存在，列为 NV。有单独做到某条的（Tellur 的 capture 分级、Launder-Bench 的 abstention 评测、SLSA 的独立复验）。此外我们自己也尚未实现/实跑一个 bot 去通过这些用例，所以不会说它们“已经能红”。

### 3.1 最佳-in-class：借什么，不借什么

| 学谁 | 值得学的一点 | 放进我们的模型 |
|---|---|---|
| Agent Trace | 极简、vendor-neutral 的 record；有 `unknown` 贡献者类型；`content_hash` 让 attribution 跨移动存活 | 记录的最小字段；不要把未知道具化；hash 是 subject 的锚，不是证据 |
| Tellur | 明说“不是所有捕获机制等价”；明说 hash chain 不证明“所有真实动作都已被捕获” | `observer` + `scope` + `not_established`；承认覆盖边界 |
| SLSA / SCITT | 把签名、receipt、transparency log 当作可复用的机制 | AEM 的 evidence record 可以挂在这些上面；但不从签名推出 claim 为真 |
| Launder-Bench | 对 source attribution 明确用 **abstention**；用 same-domain 独立仓库做校准；公开数字 | outcome 闭集；negative controls；不要把 similarity 排名当 calibrated attribution |
| arXiv:2611.07887 | 要求重复生成、用 same-task independent implementations 做对照；报告 band | “低相似度 = 独立”直接判为错误推理；测试集必须包含独立实现 |
| W3C PROV-O | 已经给了 wasDerivedFrom / wasAttributedTo 的通用关系语言 | 不重造词；AEM 补的是证据状态、observer、absence 与审查记录 |

**本次扫描的边界**：以 README、摘要、规范页面为主，没有对每个工具做独立实跑；星数/推送时间是 12-15 快照。它是一个“起点地图”，不是对这些项目的审计或排名。

---

## 4. 我们拿出来的具体增量（已写入本目录其他文件）

1. **[ATTRIBUTION-EVIDENCE-MODEL.md](ATTRIBUTION-EVIDENCE-MODEL.md)** — 证据类别、最小记录、状态机、有效期、人审分离；可直接作为 vocabulary 提案/讨论底稿。
2. **[NEGATIVE-CONTROLS.md](NEGATIVE-CONTROLS.md)** — 给 attribution bot 的 14 个负控用例（包括 query failed、stale index、independent implementation、design adoption、空输入等），以及通过判据。
3. **[UIBC-PROVENANCE-INVENTORY.md](UIBC-PROVENANCE-INVENTORY.md)** — UIBC 的第一版 provenance inventory 草稿（含不能 establish 的项），是 #14 里承诺的“第二个 test case”，等 APS 的格式出来后可以对齐。

这三件的定位是**可被社区拆、改、拒的提案**，不是既成标准。凡引用都要保留各自的边界声明。

---

## 5. 主要来源

- NOSAI Discussion #14 — https://github.com/NOSAI-Federation/community/discussions/14
- Agent Trace 0.1.0 — https://agent-trace.dev/ ；InfoQ 报道（2026-02-04；URL 405 未入链接册，用本篇同一源的官网为准）
- GitHub Copilot code referencing changelog（2026-02-18）— https://github.blog/changelog/2026-02-18-copilot-coding-agent-supports-code-referencing/
- GitHub Docs, Finding public code that matches GitHub Copilot suggestions — https://docs.github.com/copilot/how-tos/get-code-suggestions/find-matching-code
- Git AI — https://github.com/git-ai-project/git-ai
- agentdiff — https://github.com/codeprakhar25/agentdiff
- Tellur — https://github.com/sydneyvb-nl/tellur
- Semantica — https://github.com/semanticash/cli
- Origin CLI — https://github.com/opsworks-co/origin-cli
- Agent Blame — https://github.com/mesa-dot-dev/agentblame
- CodeDNA — https://github.com/pavan270225/codedna
- agent-prov — https://github.com/phoenix-assistant/agent-prov
- Provenire — https://github.com/4thIS/opensource_contest_provenire
- CodeGenLink（ASE 2025）— https://api.crossref.org/works/10.1109/ASE63991.2025.00358
- JFrog Snippet Detection — https://jfrog.com/blog/introducing-code-snippet-security/
- arXiv:2611.07887 — https://arxiv.org/abs/2611.07887
- Launder-Bench (arXiv:2611.01966) — https://arxiv.org/abs/2611.01966
- “Can we trust the source?” — https://api.crossref.org/works/10.1016/j.infsof.2026.108157
- What Git Does Not Record (arXiv:2610.28655) — https://arxiv.org/abs/2610.28655
- Soei (arXiv:2610.39468) — https://arxiv.org/abs/2610.39468
- OTel agent provenance gap analysis — https://github.com/a2a-settlement/otel-agent-provenance/blob/b2fa1c5868e9e089e17f4b9ef641688311b1a697/docs/gap-analysis.md
- Sediment — https://github.com/sediment-ai/sediment
- SLSA v1.2 Source requirements — https://slsa.dev/spec/v1.2/source-requirements
- W3C PROV-O — https://www.w3.org/TR/prov-o/
- Software Heritage SWHID tutorial — https://www.softwareheritage.org/2025/06/13/software-hash-identifier-swhid-tutorial/
- C2PA — https://c2pa.org/
- ACM TOSEM membership inference DOI — https://api.crossref.org/works/10.1145/3742785

---
© 2026 Xinghua Zhao (ORCID 0009-0001-0512-1237). This is a public record of a discussion draft; you may quote and reproduce it with attribution.
