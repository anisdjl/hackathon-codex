# Archon Graph — reference

## Canonical workflow (`graph.yaml`)

```mermaid
flowchart TD
    A[User request] --> B[Classify request type]
    B --> C[Dispatch to handler]
    C --> D[Specialized handler]
    D --> E[Merge results]
    E --> F[Final answer]
```

**Nodes:** `request`, `classify`, `dispatch`, `handler`, `merge`, `final`  
**Edges:** request→classify→dispatch→handler→merge→final

## Pattern vs loop (one line)

| Pattern | Defect | Fix |
|---------|--------|-----|
| `graph` | Wrong **path** (tool/API/intent) | classify → dispatch → specialists → merge |
| `loop` | Bad **outputs** on fixed path | draft → verify → retry / strip |

## Demo: `demo/router-agent/`

Offline, deterministic, no APIs. Broken agent misroutes:

| Request type | Broken tool | Fixed tool |
|--------------|-------------|------------|
| weather | calculator | weather |
| news | weather | news |
| math | news | calculator |

```bash
# From Archon repo root
./scripts/demo-graph.sh
# Expect recommend pattern=graph; verify red → apply fix → verify green
```

Problem phrase (must select graph, not loop):

```text
My router agent uses the wrong API and routes to the wrong tool for weather and news.
```

## Citations (safe)

1. LangGraph overview — https://docs.langchain.com/oss/python/langgraph/overview  
2. OpenClaw community: “orchestration… a graph, not a list” — https://claw.mobile/blog/openclaw-agent-orchestration  
3. OpenClaw Lobster typed runtime — https://docs.openclaw.ai/tools/lobster  
4. Research brief — `research/GRAPH_ARCHITECTURE_BRIEF.md`

**Do not invent** an OpenClaw quote “graphs are the future.”
