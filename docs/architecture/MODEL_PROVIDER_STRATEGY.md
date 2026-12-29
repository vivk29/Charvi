# Charvi model-provider strategy

## Decision

LangGraph is Charvi's workflow orchestrator. It is not an LLM and does not replace a model provider. Specialist runtimes (OpenHands, Browser Use, Hermes and optional OpenClaw) are separate from the coordinator model.

Charvi's default coordinator provider is **Ollama**, using its native local /api/chat endpoint so Charvi can configure Ollama runtime options directly. This lets the owner run an open-weight model locally without a Claude Pro, Gemini Advanced or ChatGPT subscription. OpenAI remains an optional, separately billed API provider and is not needed for the local path.

## Local setup

1. Install Ollama on the laptop/host: https://ollama.com/download
2. Pull a model supported by the machine's memory and compute. Do not select a model size until RAM/VRAM is known.
3. Start Ollama and confirm its local API is available at http://localhost:11434.
4. Configure the Charvi API environment:
   - COORDINATOR_PROVIDER=ollama
   - OLLAMA_BASE_URL=http://host.docker.internal:11434 when the API runs in Docker and Ollama runs on the host
   - OLLAMA_MODEL=<the exact model tag pulled in Ollama>
5. Restart the API and call GET /v1/models/status. This endpoint checks the Ollama /api/tags list; it does not generate text or consume model-generation credits.
6. Confirm reachable=true and model_available=true before testing POST /v1/agent-runs.

On Linux, Docker may need an explicit host-gateway mapping (provided in the Compose API service) and Ollama must listen on an interface reachable from the Docker bridge. Restrict host firewall access to the local Docker network; do not expose port 11434 publicly. On Windows/macOS Docker Desktop, host.docker.internal is normally available.

## Ollama inference controls

The API reads the following server-side environment variables and applies them to native Ollama chat requests through the `options` object:

| Variable | Default | Purpose |
|---|---:|---|
| `OLLAMA_TEMPERATURE` | `0.2` | Lower values favour more consistent responses; higher values allow more variation. |
| `OLLAMA_TOP_P` | `0.9` | Nucleus-sampling limit. |
| `OLLAMA_MAX_TOKENS` | `2048` | Maximum generated output tokens for one response. |
| `OLLAMA_FREQUENCY_PENALTY` | `0.0` | Discourages repeated token use when supported by the model/server. |
| `OLLAMA_PRESENCE_PENALTY` | `0.0` | Encourages introducing new terms/topics when supported. |
| `OLLAMA_SEED` | blank | Optional seed for more repeatable sampling; model support varies. |
| `OLLAMA_TIMEOUT_SECONDS` | `180` | Request timeout. |
| `OLLAMA_NUM_CTX` | `4096` | Context-window size; higher values need more RAM/VRAM. |
| `OLLAMA_TOP_K` | `40` | Limits sampling to the top K candidate tokens. |
| `OLLAMA_MIN_P` | `0.0` | Minimum probability threshold for candidate tokens. |
| `OLLAMA_REPEAT_PENALTY` | `1.1` | Controls repeated-token penalty. |
| `OLLAMA_REPEAT_LAST_N` | `64` | Number of recent tokens considered for repetition penalty. |
| `OLLAMA_KEEP_ALIVE` | `5m` | How long Ollama keeps the model loaded after a request. |

These are inference controls, not learned model weights or a substitute for a capable model. Defaults are conservative starting values and should be tuned only after testing the selected model on Charvi's real tasks. The API validates numeric ranges and reports the active non-secret settings through model status.

### Context-window configuration

Context size is configured per request using `OLLAMA_NUM_CTX`. You can also bake a preferred default into a local model variant with a Modelfile:

```text
FROM <your-installed-model-tag>
PARAMETER num_ctx 8192
```

Then run `ollama create charvi-local -f Modelfile` and set `OLLAMA_MODEL=charvi-local`. Choose the context size only after checking available RAM/VRAM; larger context consumes more memory. Keep the original model tag unchanged so it remains easy to roll back.

## Provider policy

- Ollama is the default and preferred no-subscription path.
- OpenAI is optional and uses a separately billed API key; a ChatGPT subscription does not include API credits.
- Claude and Gemini are not dependencies. Add another provider only if a concrete capability or reliability gap justifies it.
- Provider status checks must not silently send prompts or generate billable tokens.
- A provider being configured does not mean it is reachable, and a successful model response does not grant permission to execute tools.
- The Charvi policy/control plane remains the authority for approvals, credentials, device access and external side effects.

## Hardware and cost

Local inference has no per-token provider bill, but it consumes laptop resources and electricity. Model size, quantization, context length and response speed depend on RAM/VRAM and CPU/GPU. Do not assume a particular model will run well until the machine specifications are known.
