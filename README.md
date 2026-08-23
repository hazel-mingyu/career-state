# CareerState

## Stateful AI Job Search Harness

CareerState 是一个面向求职流程的本地、有状态 AI（Stateful AI）运行时。普通 AI 求职对话往往只完成一次 JD 解读；CareerState 将岗位、候选人事实、投递阶段和可复用分析结果保存为受约束的 State，使下一次交互能够基于已验证的结果继续推进。

它不是一组 JD 分析 Prompt，也不是自动投递工具。它的核心是让语义分析在需要时完成一次，并让后续决策由可验证的状态、Artifact 和确定性规则承接。

> Skill 把这一次分析好；Harness 让下一次不用重新开始。

## Problem

传统 AI 求职助手常把 JD 分析、简历匹配、投递、面试与放弃岗位视为彼此独立的对话。这会导致用户重复提供背景、已完成的分析被反复生成、不同岗位的事实容易串用，以及招聘进展无法成为可靠的后续输入。

CareerState 将这些步骤组织为一个持续更新的本地流程：分析结果有来源和版本，状态变化有合法前置条件，已有有效结果优先复用。

## Product Idea

```text
CareerState = Skill + Stateful Harness
```

| 层 | 负责什么 |
| --- | --- |
| Skill | 理解当前用户意图、提取明确提供的事实、调用 Harness，并把结果组织为用户可读反馈。 |
| Harness | 管理 State、Router、Artifact、校验与事实锚定（Grounding）、复用、状态迁移和 semantic-call contract。 |

Skill 不维护第二份状态机，也不自行决定重跑哪些语义任务；Harness 不替代用户意图理解或自然语言交互。

## Core Principles

- **Reuse before Reason**：已有有效 Artifact 时直接复用，不为同一岗位重复生成分析。
- **Deterministic before LLM**：ID、版本、状态和引用关系由程序校验，不依赖 Prompt 保证。
- **One user task, one semantic call where safe**：只有确实需要语义理解时才请求一次任务；格式化和状态反馈不额外调用模型。

## Architecture

```mermaid
flowchart TD
    U[用户] --> S[CareerState Skill]
    S --> H[Harness Router / Runner]
    H --> R{当前状态需要什么?}
    R -->|需要语义理解| T[Semantic Task]
    R -->|复用或确定性操作| D[State / Artifact Lookup]
    T --> V[Submit / Validation]
    V --> L[Local State + Artifact]
    D --> L
    L --> F[Derived View / Formatter]
    F --> O[用户反馈]
```

语义任务由外层 Codex 按 Harness 返回的结构化 Contract 执行；Python Harness 本身不调用模型。提交结果前，Harness 会验证 Schema、上下游版本、引用关系和适用的 Grounding 规则，然后才写入本地 State。

## Stateful Workflow

```mermaid
flowchart LR
    J[提供新 JD] --> B[Analyze Job Bundle]
    B --> A[JD Analysis + Evidence Match + Fit Decision]
    A --> P[明确要投]
    P --> R[preparing + Resume Suggestions]
    R --> S[确认已投递]
    S --> C[applied + Current Job Brief]
    C --> I[收到面试邀约]
    I --> IP[interviewing + Interview Prep]
    IP --> IS[Interview Session]
    IS --> QC[Question Capture]
    A --> D[暂不投]
    D --> DR[Decline Reason]
    DR --> DP[Cross-job Decline Pattern]
```

公司调研可在指定岗位上下文中执行，并按岗位、公司名称、岗位版本与新鲜度复用。后续步骤读取已保存的 Artifact，而不是从 JD 或候选人信息重新开始。

## Why a Harness Instead of Just a Prompt or Workflow?

| 方式 | 主要解决的问题 |
| --- | --- |
| Prompt / Skill | 这一次如何分析得更好。 |
| Workflow | 已知步骤如何按既定顺序执行。 |
| Stateful Harness | 用户跨岗位、跨阶段变化时应该记住什么、何时复用或失效、何时重新计算，以及哪些事实不能被模型任意改写。 |

CareerState 使用 Skill 做意图层，用 Harness 管理持续状态与事实边界。这使多岗位选择、投递阶段变化、面试问题沉淀和 Decline 聚合能够共享同一份可验证上下文。

## Grounding & Integrity

LLM 可以生成候选语义结果；确定性程序负责验证事实边界。代表性 Contract 包括：

- Candidate Evidence 必须属于该候选人的真实 Experience。
- Requirement 与 Evidence Match 必须属于当前岗位和当前 JD Analysis 版本。
- 新建 Application 必须引用真实岗位，并从合法初始状态开始。
- 面试问题的 `source_quote` 必须来自当前 Interview Session transcript；追问父问题必须属于同一 Session。
- `prepared_before` 的匹配问题必须属于当前岗位和 Application 的有效 Interview Prep。
- Company Research 的公司名必须匹配当前岗位，且不会跨岗位直接复用含岗位相关内容的 Artifact。

这些规则防止模型输出中看似合理、但跨对象引用错误或缺乏来源的事实进入 State。

## Semantic-call Efficiency

| 场景 | 语义调用 |
| --- | --- |
| 新 Job + 已初始化 Candidate | 一个 Analyze Job Bundle，产出 JD Analysis、Evidence Match 与 Fit Decision。 |
| 已有有效 Artifact | 0 次；直接复用。 |
| Resume Suggestions / Interview Prep / Company Research | 仅在当前状态确实需要且没有有效结果时请求。 |
| View / Formatter / 状态反馈 | 0 次。 |

目标不是虚构成本数据，而是避免重复推理、减少状态漂移，并让相同输入下的流程更稳定。

## Key Product Decisions

### 1. Bundle 而不是拆成多次分析

对于已初始化 Candidate 的新岗位，JD 理解、Evidence Match 和 Fit Decision 通过一个 Bundle 任务一次完成。Harness 阻止该正常路径被拆回旧的多阶段语义调用。

### 2. Artifact 有版本、依赖和复用条件

分析结果记录其实际输入版本。候选人、岗位、Application 或上游 Artifact 改变后，下游结果会按依赖失效；没有变化时则复用。

### 3. 用确定性校验约束事实，而不是只依赖 Prompt

Grounding、跨对象 ID、状态迁移和 transcript quote 都由提交层验证。失败结果不会成为持久化事实。

### 4. Skill 与 Harness 的职责边界

Skill 负责把用户请求正确交给系统；Harness 是 State、流程、有效性和 semantic-call 决策的唯一事实来源。

## Testing

冻结基线为 **76 passed**。测试覆盖 Router 与状态迁移、semantic submit contract、Grounding 与 traceability、Artifact 复用、跨对象完整性及用户输出 Contract。

```bash
python -m pytest
```

## Repository Structure

```text
career-state/
├── harness/   # Router、Runner 与 Action Contract
├── schemas/   # 领域数据结构与不变量
├── tools/     # State 读写、submit 与确定性操作
├── skills/    # 语义任务辅助逻辑与验证器
├── views/     # 从 State/Artifact 派生的用户输出
├── eval/      # 合成 fixtures 与离线测试
├── skill/     # Codex Skill 的 canonical source
└── docs/      # 架构、产品需求与当前冻结状态
```

运行时 State 保持在本地并被 Git 忽略；公开仓库只包含合成测试数据。

## Quick Start

**Requirements:** Python 3.10+。

```bash
python -m pip install -e .
python -m pytest
```

CareerState 没有伪装成一键式 CLI。它设计为由 Codex 调用的本地 Harness：将仓库中的 [`skill/SKILL.md`](skill/SKILL.md) 作为安装 source，按 Codex 的 Skill 安装方式部署后，在对话中请求使用 CareerState。Skill 会先读取本地 State，再遵循 Harness 返回的当前 Contract。

## Current Status

```text
MVP: Frozen / Ready
Tests: 76 passed
```

非阻塞的后续方向包括：更细的投递结束原因、公司级研究复用，以及 token / latency / tracing 的可观测性。它们不影响当前 MVP 的完整性。
