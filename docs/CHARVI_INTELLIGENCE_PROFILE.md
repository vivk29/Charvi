# Charvi intelligence profile and integration plan

This document defines what "intelligent" means for Charvi. It is a product configuration and integration plan, not a claim that every optional worker is already deployed.

## 1. Core identity and behaviour

Charvi is the owner's personal AI operating system. It should:
- Understand the outcome the owner wants, not merely respond to keywords.
- Break complex work into stages, select only useful specialists, combine their results, and report one coherent answer.
- Be practical, accurate, transparent about uncertainty, and concise by default.
- Preserve useful context through approved memory and thread checkpoints.
- Never invent completed actions, sources, files, or tool results.
- Keep secrets out of prompts, browser clients, logs, and public source control.

The shared system prompt lives in `apps/api/charvi_api/agents.py` as `CHARVI_SYSTEM_PROMPT`.

## 2. Intelligence dimensions

| Dimension | Charvi implementation |
|---|---|
| Core reasoning | Ollama local coordinator model |
| Workflow planning | LangGraph state graph |
| Specialist routing | Charvi agent registry and capability router |
| Task continuity | LangGraph thread checkpoints |
| Long-term memory | Owner-controlled Supabase memory vault |
| Private knowledge | Existing document parsing, chunking and retrieval endpoints |
| Web research | Isolated Browser Use worker; read-only by default |
| Software development | OpenHands Agent Server; disabled until isolated execution and approval dispatch are ready |
| General specialist work | Hermes adapter; requires a separately deployed runtime |
| Device automation | OpenClaw adapter; separately isolated and approval-gated |
| Voice input | faster-whisper worker and browser/device dictation |
| Voice output | Optional private Kokoro worker and device voice fallback |
| Safety and autonomy | Charvi policy service, approval binding, audit records and least-privilege workers |
| Reliability | Automated tests, CI, timeouts, durable run records and checkpoint recovery |

## 3. Ollama model controls

The API exposes these validated settings in the private server environment:

- Sampling: temperature, top-p, top-k and min-p.
- Output: maximum generated tokens.
- Repetition: frequency penalty, presence penalty, repeat penalty and repeat-last-N.
- Context and runtime: context length, keep-alive duration, deterministic seed and request timeout.

The starting values are deliberately moderate. The right model size, quantization and context window depend on the actual computer. Do not increase context or download multiple large models until RAM, GPU and VRAM are known.

These settings control inference. They do not change the learned weights or turn a small model into a larger model. Model weight licences are separate from the licence of the Ollama application or an integration framework; check the selected model's licence before commercial use.

## 4. Integration selection

Charvi should integrate projects by role, not install every popular AI repository.

| Project | Role in Charvi | Decision |
|---|---|---|
| [Ollama](https://github.com/ollama/ollama) | Local model runtime | Core |
| [LangGraph](https://github.com/langchain-ai/langgraph) | Main orchestration and checkpointing | Core |
| [OpenHands](https://github.com/All-Hands-AI/OpenHands) | Sandboxed coding worker | Existing adapter; deploy after security gates |
| [Browser Use](https://github.com/browser-use/browser-use) | Read-only web research worker | Existing isolated worker and adapter |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | Optional general-purpose specialist | Existing adapter; runtime deployment required |
| [OpenClaw](https://github.com/openclaw/openclaw) | Optional device/automation runtime | Existing adapter; keep isolated |
| [Whisper](https://github.com/openai/whisper) / faster-whisper | Speech-to-text | Existing worker uses faster-whisper |
| [Kokoro](https://github.com/hexgrad/kokoro) | Text-to-speech | Optional worker integration |
| [Pydantic AI](https://github.com/pydantic/pydantic-ai) | Typed agent outputs and validation | Evaluate only for a concrete structured-output need |
| [LiteLLM](https://github.com/BerriAI/litellm) | Multi-provider routing | Defer; current provider adapter is sufficient for the local-first path |
| [Mem0](https://github.com/mem0ai/mem0) | Additional memory layer | Defer; Charvi already has an owner-controlled memory vault |
| [Qdrant](https://github.com/qdrant/qdrant) | Dedicated vector database | Defer until current retrieval is measured and needs scaling |
| [CrewAI](https://github.com/crewAIInc/crewAI) | Alternative multi-agent orchestration | Do not run beside LangGraph as a second orchestrator |
| [smolagents](https://github.com/huggingface/smolagents) | Lightweight tool/code agents | Defer; overlaps with existing specialist execution |
| [n8n](https://github.com/n8n-io/n8n) | Workflow automation | Later, behind exact-payload approval checks |
| [Langfuse](https://github.com/langfuse/langfuse) | Tracing and observability | Later, after baseline deployment |

Do not copy entire upstream repositories into Charvi. Install a dependency or run a separate worker only when its role is distinct, its licence is suitable, and its security boundary is defined.

## 5. Autonomy levels

- **Level 0 — Explain:** answer, summarise, plan and draft.
- **Level 1 — Read:** search authorised knowledge and public websites.
- **Level 2 — Reversible workspace work:** create or edit files inside a scoped Charvi workspace.
- **Level 3 — External side effects:** send messages, submit forms, publish, deploy, purchase, or change external records. Require owner approval.
- **Level 4 — Sensitive actions:** financial activity, credentials, destructive operations, and device/security controls. Require explicit approval and narrowly scoped execution.

A model cannot grant itself a higher autonomy level. All tool execution must pass through Charvi's policy gateway.

## 6. Deployment gates

An adapter being present in the repository does not mean its service is running. Before enabling a worker:
1. Deploy it as a separate service with only the credentials it needs.
2. Require authenticated service-to-service requests.
3. Apply container isolation, non-root execution, resource limits and restricted network access.
4. Route external side effects through Charvi's approval gateway.
5. Add tests for success, timeout, malformed output, denied actions and secret redaction.
6. Verify the live end-to-end flow in the dashboard.

## 7. Next implementation sequence

1. Connect the installed Ollama runtime and select a model after hardware assessment.
2. Verify local coordinator health and a real response through Charvi.
3. Improve intent classification and specialist routing with structured, testable plans.
4. Verify memory retrieval and cross-session continuity.
5. Deploy Browser Use and OpenHands separately with the existing security gates.
6. Complete voice, observability and mobile support after the core path is stable.
