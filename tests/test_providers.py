import asyncio

import httpx

from charvi_api.agents import AgentSettings
from charvi_api.providers import coordinator_status


def test_ollama_status_reports_unconfigured_without_network_call() -> None:
    result = asyncio.run(coordinator_status(AgentSettings()))
    assert result["provider"] == "ollama"
    assert result["configured"] is False
    assert result["reachable"] is None
    assert result["subscription_required"] is False


def test_ollama_status_checks_model_list_without_generation(monkeypatch) -> None:
    requested = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"models": [{"name": "qwen2.5:7b"}, {"name": "llama3.2:3b"}]}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, headers):
            requested["url"] = url
            requested["headers"] = headers
            return FakeResponse()

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    settings = AgentSettings(
        ollama_base_url="http://localhost:11434/v1",
        ollama_model="qwen2.5:7b",
        ollama_api_key="local-token",
    )
    result = asyncio.run(coordinator_status(settings))
    assert requested["url"] == "http://localhost:11434/api/tags"
    assert requested["headers"]["Authorization"] == "Bearer local-token"
    assert result["reachable"] is True
    assert result["model_available"] is True
    assert result["available_models"] == ["qwen2.5:7b", "llama3.2:3b"]
    assert "local-token" not in str(result)
    assert result["generation"]["temperature"] == 0.2
    assert result["generation"]["top_p"] == 0.9
    assert result["generation"]["max_tokens"] == 2048
    assert result["generation"]["num_ctx"] == 4096


def test_ollama_status_distinguishes_missing_model(monkeypatch) -> None:
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"models": [{"name": "llama3.2:3b"}]}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, headers):
            return FakeResponse()

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    result = asyncio.run(coordinator_status(AgentSettings(
        ollama_base_url="http://localhost:11434/v1",
        ollama_model="qwen2.5:7b",
    )))
    assert result["reachable"] is True
    assert result["model_available"] is False


def test_unknown_provider_is_reported_without_fallback_to_paid_api() -> None:
    result = asyncio.run(coordinator_status(AgentSettings(
        coordinator_provider="claude",
    )))
    assert result["provider"] == "claude"
    assert result["configured"] is False
    assert result["reachable"] is None


def test_compatible_provider_status_does_not_send_a_generation_request() -> None:
    result = asyncio.run(coordinator_status(AgentSettings(
        coordinator_provider="compatible",
        compatible_base_url="https://api.groq.com/openai/v1",
        compatible_api_key="private-token",
        compatible_model="openai/gpt-oss-120b",
    )))
    assert result["provider"] == "compatible"
    assert result["configured"] is True
    assert result["reachable"] is None
    assert result["provider_controls_pricing"] is True
    assert "private-token" not in str(result)


def test_compatible_provider_uses_chat_completions_and_keeps_key_server_side(monkeypatch) -> None:
    from charvi_api.providers import build_coordinator

    requested = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "Hello from the model."}}]}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers, json):
            requested.update(url=url, headers=headers, body=json)
            return FakeResponse()

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    settings = AgentSettings(
        coordinator_provider="compatible",
        compatible_base_url="https://api.groq.com/openai/v1/",
        compatible_api_key="server-only-token",
        compatible_model="openai/gpt-oss-120b",
    )
    result = asyncio.run(build_coordinator(settings).invoke(
        task="Summarise this note", context="Reference data"
    ))
    assert result.status == "completed"
    assert result.output == "Hello from the model."
    assert requested["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert requested["headers"]["Authorization"] == "Bearer server-only-token"
    assert requested["body"]["model"] == "openai/gpt-oss-120b"
    assert requested["body"]["stream"] is False
    assert "server-only-token" not in str(result)


def test_compatible_provider_reports_missing_configuration_without_network() -> None:
    from charvi_api.providers import build_coordinator

    result = asyncio.run(build_coordinator(AgentSettings(
        coordinator_provider="compatible",
    )).invoke(task="hello", context=""))
    assert result.status == "not_configured"


def test_ollama_coordinator_sends_configured_generation_parameters(monkeypatch) -> None:
    from charvi_api.providers import build_coordinator

    requested = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"message": {"content": "Charvi is ready."}}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            requested["timeout"] = kwargs.get("timeout")

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers, json):
            requested.update(url=url, headers=headers, body=json)
            return FakeResponse()

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    settings = AgentSettings(
        ollama_base_url="http://localhost:11434/v1",
        ollama_model="local-test-model",
        ollama_temperature=0.35,
        ollama_top_p=0.85,
        ollama_max_tokens=1536,
        ollama_frequency_penalty=0.1,
        ollama_presence_penalty=0.05,
        ollama_seed=42,
        ollama_timeout_seconds=240,
    )
    result = asyncio.run(build_coordinator(settings).invoke(task="Hello", context=""))
    assert result.status == "completed"
    assert result.output == "Charvi is ready."
    assert requested["url"] == "http://localhost:11434/api/chat"
    assert requested["body"]["options"]["temperature"] == 0.35
    assert requested["body"]["options"]["top_p"] == 0.85
    assert requested["body"]["options"]["num_predict"] == 1536
    assert requested["body"]["options"]["frequency_penalty"] == 0.1
    assert requested["body"]["options"]["presence_penalty"] == 0.05
    assert requested["body"]["options"]["seed"] == 42
    assert requested["body"]["options"]["num_ctx"] == 4096
    assert requested["body"]["options"]["top_k"] == 40
    assert requested["body"]["options"]["min_p"] == 0.0
    assert requested["body"]["options"]["repeat_penalty"] == 1.1
    assert requested["body"]["options"]["repeat_last_n"] == 64
    assert requested["body"]["keep_alive"] == "5m"
    assert requested["timeout"].read == 240.0


def test_ollama_generation_settings_are_range_validated() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        AgentSettings(ollama_temperature=5.0)
    with pytest.raises(ValidationError):
        AgentSettings(ollama_top_p=1.5)
    with pytest.raises(ValidationError):
        AgentSettings(ollama_max_tokens=0)
    with pytest.raises(ValidationError):
        AgentSettings(ollama_num_ctx=128)
    with pytest.raises(ValidationError):
        AgentSettings(ollama_top_k=-1)
