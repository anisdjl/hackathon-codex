# Graph Architecture Brief — ARCHON Hackathon Research

**Date:** 2026-07-18  
**Scope:** Graph / workflow DAG architectures for AI agents vs iterative loops  
**Archon context:** Decision space = `prompt` | `loop` | `goal` | `graph` | `mini-model`  
**Archon `graph` meaning (repo):** classify → dispatch → specialized handlers → merge (`src/archon/architectures/graph.yaml`)

---

## 1. Executive summary

Industry practice in 2025–2026 has **split “agent control flow” into two complementary stories**, not one winner:

1. **Loop engineering** (OpenClaw / Claude Code discourse): stop hand-prompting; design *outer* loops that prompt agents, verify, and reschedule.
2. **Graph / state-machine orchestration** (LangGraph, AutoGen GraphFlow → Microsoft Agent Framework Workflows, CrewAI Flows, Lobster): when control flow must be *explicit*—routing, branching, fan-out/fan-in, HITL gates, durable resume—model the runtime as a graph (often cyclic, not only DAG).

For Archon, this validates the product split:

| Failure mode | Prefer | Why |
|---|---|---|
| Unsupported claims / quality drift | **`loop`** | Same path, iterative verify/retry |
| Wrong tool / wrong API / mega-prompt monolith / multi-intent | **`graph`** | Different paths; router + specialized nodes |
| Format / tone / missing constraint | **`prompt`** | No structural change needed |

**Important accuracy note:** A viral literal quote *“graphs are the future”* attributed to OpenClaw was **not found** in primary sources. Closest verified OpenClaw-adjacent claims talk about orchestration as a **graph (not a list)** and about **Lobster DAG/workflow** tooling. OpenClaw’s founder discourse is stronger on **loops** than on graphs. See §2 for citations + confidence.

---

## 2. OpenClaw / “graphs are the future” / “who is using loop”

### 2.1 Confidence legend

| Level | Meaning |
|---|---|
| **High** | Official docs or primary product page; quote verified on the page |
| **Medium** | Credible third-party / community tutorial citing OpenClaw patterns; not primary |
| **Low** | Secondary summary, SEO blog, or paraphrase; treat as lead only |
| **Not found** | Searched variants; do not invent |

### 2.2 Verified quotes (with URLs)

#### A. Orchestration as graph (OpenClaw community blog) — **Medium**

> “A single agent is a loop: observe, think, act, repeat…  
> **Orchestration is different. It's a graph, not a list.** You have a coordinator agent that understands the goal, breaks it into independent sub-tasks, spawns specialized sub-agents to handle each one in parallel, and then receives their outputs to produce a final result.”

Source: [OpenClaw Agent Orchestration: Run Multiple AI Agents in Parallel (2026)](https://claw.mobile/blog/openclaw-agent-orchestration) (Alex Chen, Apr 10, 2026)

Also useful from the same page:

> “The bottleneck in AI workflows is rarely model intelligence — **it's workflow architecture.**”

**Caveat:** This is a community/content site (`claw.mobile`), not `docs.openclaw.ai` or the GitHub org. Do not present as an official OpenClaw manifesto.

#### B. Lobster: move orchestration out of the LLM loop — **High**

Official OpenClaw docs on Lobster (workflow shell):

> “Without Lobster, a multi-step job means many round-trip tool calls, with the model orchestrating every step. **Lobster moves that orchestration into a typed runtime**…  
> One call instead of many… Approvals built in… Resumable…”

Source: [Lobster — OpenClaw docs](https://docs.openclaw.ai/tools/lobster)

Workflow files are step graphs with `stdin: $step.stdout`, `condition` / `when`, and `approval: required` gates — i.e. **deterministic pipelines with human gates**, not free-form ReAct.

Related engineering notes describe Lobster workflows as **DAGs of tasks** with dependencies and parallel independent steps — see community writeups such as [OpenClaw Engineering Ch.9](https://receiptroller.co/en/technotes/p/openclaw-engineering-chapter-9-scheduling-and-deterministic-orchestration) (**Medium**).

#### C. OpenClaw “loop” discourse (founder / industry) — **High on loop, not graph**

Peter Steinberger (OpenClaw creator) is widely quoted in mid-2026 **loop engineering** coverage:

> You shouldn’t be prompting coding agents anymore. **You should be designing loops that prompt your agents.**

Summarized / quoted in: [Loop Engineering (Addy Osmani)](https://addyo.substack.com/p/loop-engineering), [Loop Engineering: Why Top Engineers Stopped Prompting Their AI](https://mindber.com/en/blog/what-is-loop-engineering), [Pragmatic Engineer — What is “loop engineering?”](https://newsletter.pragmaticengineer.com/p/what-is-loop-engineering)

Boris Cherny (Claude Code) parallel line:

> “I don’t prompt Claude anymore. **I have loops running that prompt Claude**…”

Same sources as above.

**Implication for Archon:** “Who is using loop?” in 2026 public discourse usually means *outer automation loops* (cron / schedule / verify / resume), **not** “people still stuck on ReAct while graphs won.” OpenClaw’s cultural center of gravity is **loop + gateway runtime**; graphs appear as **workflow/DAG tooling (Lobster)** and **multi-agent fan-out**, not as a single slogan replacing loops.

#### D. LangGraph / LangChain: “future of agents” + graph runtime — **High**

Official LangGraph overview:

> “**Trusted by companies shaping the future of agents**— including Klarna, Uber, J.P. Morgan, and more— LangGraph is a low-level orchestration framework and runtime for building, managing, and deploying long-running, stateful agents.”

Source: [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)

LangChain product positioning also separates:

- **LangChain** = agent framework / **agent loops**
- **LangGraph** = **orchestration runtime** (durable execution, streaming, HITL, persistence)

Same page.

Original LangGraph launch framing (still foundational):

> “…these chains are directed acyclic graphs (DAGs)…  
> One of the common patterns… is the introduction of **cycles** into the runtime…  
> This can essentially be thought of as running an LLM in a for-loop…  
> …often times **more control is needed**… we internally refer to them as ‘state machines’.  
> **LangGraph is a way to create these state machines by specifying them as graphs.**”

Source: [LangGraph blog announcement](https://www.langchain.com/blog/langgraph)

#### E. Literal “graphs are the future” — **Not found (do not invent)**

Searched variants: `graphs are the future`, OpenClaw / Open Claw / openclaw, X/Twitter threads, LangGraph marketing.

| Claim | Status |
|---|---|
| Exact OpenClaw quote “graphs are the future” | **Not found** |
| Exact Steinberger quote preferring graphs over loops | **Not found**; public line favors **loops** |
| Closest OpenClaw-adjacent: “orchestration… graph, not a list” | **Found** (community blog, Medium confidence) |
| Closest platform slogan: “shaping the future of agents” + LangGraph | **Found** (official LangChain docs) |

If a pitch deck needs a slogan, prefer **quoted** lines above rather than inventing “graphs are the future.”

### 2.3 Related OpenClaw graph *storage* (not orchestration) — clarify

**openclaw-graph** (Neo4j workspace stubs) stores SOUL/MEMORY/TOOLS as a knowledge graph. That is **context retrieval**, not agent control-flow DAGs.

Source: [openclaw-graph](https://alphaonedev.github.io/openclaw-graph/)

Do not conflate with Archon’s `graph` pattern (router/workflow).

---

## 3. When graph beats loop (evidence-backed criteria)

### 3.1 What a “loop” fixes vs what a “graph” fixes

| Dimension | Iterative **loop** | Workflow **graph** |
|---|---|---|
| Primary defect | Same path, bad *outputs* (hallucination, weak evidence, quality drift) | Wrong *path* (tool/API, intent, specialist) |
| Control locus | Verify → retry until coverage / score / tests pass | Classify → route → specialized node(s) → merge |
| Typical topology | Cycle on one pipeline | Branches, exclusive routers, optional fan-out |
| Failure mode Archon maps | `unsupported-claims`, `quality-drift` | `tool-misrouting`, `monolith-overload` |
| Classic example | Claim extract → evidence check → re-retrieve | “Billing vs search vs code” intents → different APIs |

Supporting engineering rationale (LangGraph / AgentExecutor limits) — **High** via practitioner synthesis:

Five hard limits of a generic agent loop / `AgentExecutor`-style design: **no branching, no pause/resume, no parallelism, no HITL, no crash recovery** — solved by explicit graphs.

Source: [From LangChain to LangGraph: When Agents Need State Machines](https://www.abstractalgorithms.dev/from-langchain-to-langgraph-when-agents-need-state-machines)

LangGraph docs (Graph API): workflows = **state + nodes + edges**; conditional edges and parallel super-steps enable routing and fan-out.

Source: [Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api)

### 3.2 Decision criteria (validation checklist)

Use **graph** when **≥2** of these are true:

1. **Multi-intent / distinct request types** — one mega-prompt cannot reliably pick the right skill.
2. **Tool misrouting / wrong API** — the bug is dispatch, not draft quality.
3. **Specialists need different tools/prompts/models** — shared ReAct loop overloads context and confuses tool choice.
4. **Branching on structured signals** — classifier output, schema field, policy flag (not “hope the LLM remembers”).
5. **Fan-out then merge** — N independent subtasks (research sources, file reviews) with a join node.
6. **Human gate before irreversible side effects** — send email, write prod DB, deploy.
7. **Durable pause/resume** — crash mid-workflow must not restart from zero.
8. **Observability of path** — you need to assert “fixture X took edge to handler Y.”

Prefer **loop** when:

1. Path is fixed; **outputs** fail verification (citations, tests, rubric).
2. Fix is **draft → check → targeted retry**, not a different API.
3. Adding a router would be **ceremony without new branches**.

Prefer **prompt** when:

1. Instructions alone fix format/tone/constraints.
2. No structural failure mode (Archon priority rule).

### 3.3 Failure modes graph specifically fixes

| Failure mode | How graph fixes it | Loop alone? |
|---|---|---|
| **Tool-misrouting** | Classifier + dispatch edges to handler with *scoped* tools | Weak — retries same bad tool set |
| **Monolith-overload** | Split mega-prompt into node-local prompts | Weak — loop still loads everything |
| **Wrong API** | Handler-bound client; acceptance tests on route fixtures | Weak — may retry wrong API |
| **Multi-intent routing** | Exclusive or parallel routers | Weak — one agent juggles intents |
| **Irreversible side effects** | HITL interrupt before `send`/`write` nodes | Partial — hard to place cleanly in opaque loop |
| **Parallel research / map-reduce** | Fan-out edges / `Send` API + reducers | Sequential loop is slow/noisy |

---

## 4. Best practices 2025–2026

### 4.1 Core primitives

| Primitive | Role | Practice |
|---|---|---|
| **State schema** | TypedDict / Pydantic shared snapshot | Keep lean; only fields downstream nodes need |
| **Reducers** | How parallel writes merge | Use `Annotated[list, add]` / `add_messages`; never silent overwrite in fan-out |
| **Nodes** | Functions / agents / tools | One responsibility per node; idempotent where checkpointing re-runs |
| **Normal edges** | Always A→B | Deterministic pipeline stages |
| **Conditional edges / routers** | State → next node name | Prefer routing on *structured* fields; validate path_map exhaustiveness |
| **Fan-out / fan-in** | Parallel super-step then join | Declare reducers; fan-in waits for all predecessors |
| **Dynamic map (`Send`)** | Runtime N workers | Use when cardinality unknown at compile time |
| **HITL gates** | `interrupt` / approval / pause | Place before side effects; persist checkpoint |
| **Stop conditions** | Max steps / budgets | Guard every cycle (infinite-loop risk) |

Sources: [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview), CrewAI Flows `@router` ([docs](https://docs.crewai.com/en/concepts/flows)).

### 4.2 Recommended node types (Archon-aligned)

Canonical Archon graph workflow (`graph.yaml`):

`request → classify → dispatch → handler → merge → final`

Extended production set (optional):

| Node type | Purpose |
|---|---|
| `classify` / router | Intent, domain, risk tier |
| `dispatch` | Bind tools / model / policy for handler |
| `handler_*` | Specialized workers (API A vs B) |
| `critic` / validator | Quality gate (can loop *within* a branch) |
| `human_gate` | Approval for side effects |
| `merge` / synthesize | Fan-in aggregation |
| `fallback` / escalate | Unknown intent, fail-closed |

**Pattern hybrid (allowed):** a **graph of loops** — each handler may contain a small evidence/validation loop; the *router* is still the graph.

### 4.3 Durable execution layer (graphs vs “static DAGs”)

Important 2026 nuance:

- **LangGraph / Agent Framework Workflows:** agent-native graphs (often **cyclic**).
- **Temporal:** durable workflows; LLM/tool calls as Activities; coordination as Workflow ([Temporal + Pydantic AI](https://temporal.io/blog/build-durable-ai-agents-pydantic-ai-and-temporal)).
- **Prefect:** markets against *precompiled* DAGs for agents — prefers dynamic Python control flow with pauses/retries ([Prefect AI agents](https://www.prefect.io/solutions/agents)).

**Takeaway:** “Use a graph” ≠ “use Airflow-style static DAG.” Prefer **state machines with cycles + checkpoints**. Static DAGs struggle when the next step is LLM-chosen unless you encode that as runtime branching.

### 4.4 When NOT to use graphs

1. Single-turn Q&A / format fix → **`prompt`**.
2. Fixed pipeline with verify/retry on outputs → **`loop`** (graph adds boilerplate).
3. Open-ended brainstorming / debate → conversation teams (AutoGen group chat), not rigid DiGraph.
4. You cannot name ≥2 distinct handlers — router will be fake structure.
5. Team cannot write acceptance tests for routes — graph becomes unmaintainable folklore.
6. Cost/latency budget forbids classifier + specialist hops on every request.

---

## 5. Decision matrix — Graph vs Loop vs Prompt

Aligned with Archon’s five architectures (focus on the three requested):

| Criterion | **Prompt** | **Loop** | **Graph** |
|---|---|---|---|
| Defect location | Instructions | Output quality on fixed path | Path / dispatch / specialization |
| Archon signals | format, tone, ignores instructions | unsupported claims, quality drift | wrong tool/API, mega-prompt, distinct types |
| Control flow change | None | Add verify/retry cycle | Add classify/dispatch/handlers |
| Typical tests | Snapshot / format asserts | Coverage / claim evidence / termination | Router fixtures / correct API selected |
| Complexity cost | Lowest | Medium | Highest of the three |
| Tie-break (Archon) | Least invasive first | Mid | More invasive than loop |
| OpenClaw cultural rhyme | — | Loop engineering / cron / verify | Lobster pipelines + sub-agent fan-out |
| LangChain rhyme | LCEL chain | Agent loop | LangGraph state machine |

---

## 6. Conditions where Graph wins — Archon checklist

Use this as a mechanical checklist for `archon recommend` → `graph`:

### Must-pass (any strong hit → lean graph)

- [ ] User/report mentions **wrong tool**, **wrong API**, **calls X instead of Y**
- [ ] Agent is a **mega-prompt** that “does everything” and breaks on subset of intents
- [ ] ≥2 **distinct request types** needing different tools or schemas
- [ ] Need to **assert routing** in tests (`test_classifier_routes`, `test_correct_api_selected`)

### Supporting (strengthen graph)

- [ ] Parallel independent subtasks with merge
- [ ] Human approval before side effects
- [ ] Per-intent model/tool budgets
- [ ] Fail-closed on unknown intent

### Reject graph (prefer other pattern)

- [ ] Primary issue is **citations / unsupported claims** → **`loop`**
- [ ] Primary issue is **formatting / tone** → **`prompt`**
- [ ] Primary issue is **losing the goal across many steps** → **`goal`**
- [ ] Narrow repetitive task + training data → **`mini-model`** (scaffold only in hackathon)

**Acceptance skeleton (from Archon `graph.yaml`):**

1. Classifier routes fixture requests to expected handler  
2. Wrong-API path no longer selected for known fixtures  
3. Existing suite green  
4. Scope diff clean  

---

## 7. Anti-patterns

1. **Graphwashing a loop** — drawing boxes around draft→verify→retry with no real branch. Use `loop`.
2. **Router without specialists** — classify into labels that share the same tools/prompt.
3. **Mega-state** — dumping entire tool transcripts into every node; blows checkpoints and cost.
4. **LLM inside every edge** — non-deterministic routing with no schema/tests.
5. **Fan-out without reducers** — parallel writes overwrite; silent data loss.
6. **Cycles without caps** — missing `max_iterations` / token budget (runaway).
7. **HITL nowhere / HITL everywhere** — either ships destructive actions, or stalls all flows.
8. **Static DAG for open agent reasoning** — fighting runtime branching; use cyclic state machine or dynamic orchestrator.
9. **Conflating knowledge graphs with workflow graphs** — Neo4j skill graphs ≠ control-flow routers.
10. **Replacing verify loops with more routing** — does not fix hallucination; Archon’s rejection reason for `graph` on citation bugs.

---

## 8. Concrete framework examples

### 8.1 LangGraph (reference standard)

- **Model:** `StateGraph` + nodes + edges (+ cycles)  
- **Runtime:** Pregel-style super-steps, checkpointers, interrupts  
- **Docs:** [Overview](https://docs.langchain.com/oss/python/langgraph/overview), [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), [Design blog](https://www.langchain.com/blog/building-langgraph)  
- **Fit for Archon `graph`:** classify/dispatch/handlers as nodes; conditional edges as router

### 8.2 CrewAI Flows

- Event-driven `@start` / `@listen` / `@router`, shared state, crews as subgraphs  
- **Docs:** [Flows](https://docs.crewai.com/en/concepts/flows)  
- **Fit:** business pipelines with role-based crews inside a flow

### 8.3 AutoGen GraphFlow → Microsoft Agent Framework Workflow

- AutoGen: `DiGraphBuilder` + `GraphFlow` for sequential/parallel/conditional/looping agent teams  
  - [GraphFlow docs](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/graph-flow.html)  
- Successor: **Microsoft Agent Framework** typed **Workflow** (data-flow graph, checkpointing, HITL)  
  - [Introducing Microsoft Agent Framework](https://devblogs.microsoft.com/foundry/introducing-microsoft-agent-framework-the-open-source-engine-for-agentic-ai-apps/)  
  - [Migration: Workflow vs GraphFlow](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/)

### 8.4 OpenAI Swarm / Agents SDK handoffs

- **Handoffs:** agent returns/transfers control to another agent (router-as-agent, often **stateless**)  
- Good for triage; weaker than LangGraph for durable checkpointed enterprise workflows  
- Comparison framing: [multi-agent orchestration comparison](https://github.com/RyanAlberts/best-of-Agent-Harnesses/blob/main/comparisons/multi-agent-orchestration.md)

### 8.5 OpenClaw Lobster + sub-agents

- **Lobster:** deterministic multi-step tool pipelines + approval resume tokens ([docs](https://docs.openclaw.ai/tools/lobster))  
- **Sub-agents:** coordinator fan-out patterns (community: [claw.mobile orchestration](https://claw.mobile/blog/openclaw-agent-orchestration); patterns also in [learnopenclaw multi-agent](https://learnopenclaw.org/multiagent.html) — **Medium**)

### 8.6 Temporal / Prefect (durability layer)

- **Temporal:** durable agent coordination ([blog](https://temporal.io/blog/build-durable-ai-agents-pydantic-ai-and-temporal))  
- **Prefect:** dynamic Python flows + HITL pause for agents ([AI Teams](https://www.prefect.io/solutions/agents))  
- Often **wrap** LangGraph/PydanticAI rather than replace the cognitive graph

---

## 9. Sources (URLs)

### Primary / high confidence

| Source | URL |
|---|---|
| LangGraph overview | https://docs.langchain.com/oss/python/langgraph/overview |
| LangGraph Graph API | https://docs.langchain.com/oss/python/langgraph/graph-api |
| LangGraph announcement blog | https://www.langchain.com/blog/langgraph |
| Building LangGraph (runtime principles) | https://www.langchain.com/blog/building-langgraph |
| OpenClaw Lobster docs | https://docs.openclaw.ai/tools/lobster |
| CrewAI Flows | https://docs.crewai.com/en/concepts/flows |
| AutoGen GraphFlow | https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/graph-flow.html |
| MS Agent Framework intro | https://devblogs.microsoft.com/foundry/introducing-microsoft-agent-framework-the-open-source-engine-for-agentic-ai-apps/ |
| AutoGen → Agent Framework migration | https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/ |
| Temporal + Pydantic AI agents | https://temporal.io/blog/build-durable-ai-agents-pydantic-ai-and-temporal |
| Prefect AI agents | https://www.prefect.io/solutions/agents |
| Archon graph architecture | `src/archon/architectures/graph.yaml` (repo) |

### Medium confidence / useful secondary

| Source | URL |
|---|---|
| OpenClaw orchestration (community) | https://claw.mobile/blog/openclaw-agent-orchestration |
| OpenClaw multi-agent patterns | https://learnopenclaw.org/multiagent.html |
| ECOSIRE OpenClaw patterns | https://ecosire.com/blog/openclaw-multi-agent-orchestration-patterns |
| When agents need state machines | https://www.abstractalgorithms.dev/from-langchain-to-langgraph-when-agents-need-state-machines |
| Managed agents vs LangGraph vs DIY (2026) | https://www.developersdigest.tech/blog/managed-agents-vs-langgraph-vs-diy-2026 |
| Loop engineering (Osmani) | https://addyo.substack.com/p/loop-engineering |
| Loop engineering (Pragmatic Engineer) | https://newsletter.pragmaticengineer.com/p/what-is-loop-engineering |
| openclaw-graph (Neo4j workspace) | https://alphaonedev.github.io/openclaw-graph/ |
| Framework comparison notes | https://github.com/RyanAlberts/best-of-Agent-Harnesses/blob/main/comparisons/multi-agent-orchestration.md |

---

## 10. Pitch-ready one-liners (only if you keep attribution)

**Safe (verified):**

1. LangChain: companies *“shaping the future of agents”* trust **LangGraph** as the orchestration runtime — [docs](https://docs.langchain.com/oss/python/langgraph/overview).  
2. Community OpenClaw: *“Orchestration is… a graph, not a list.”* — [claw.mobile](https://claw.mobile/blog/openclaw-agent-orchestration) (**Medium**).  
3. Official OpenClaw: Lobster *“moves that orchestration into a typed runtime”* — [docs](https://docs.openclaw.ai/tools/lobster).  
4. Steinberger/Cherny era: *design **loops** that prompt agents* — complementary to graphs, not a substitute ([Osmani](https://addyo.substack.com/p/loop-engineering)).  
5. Archon: **`graph` for misrouting/monolith; `loop` for unsupported claims; `prompt` for instruction defects.**

**Unsafe (do not use):** inventing an OpenClaw quote “graphs are the future.”
