from types import SimpleNamespace

from linkagent.config import Settings
from linkagent.runtime import OpenAIJSONClient, build_runtime


def test_build_runtime_defers_external_client_construction(monkeypatch, tmp_path):
    calls = []

    def fail_openai(*args, **kwargs):
        calls.append("openai")
        raise AssertionError("OpenAI client should not be built eagerly")

    def fail_imap(*args, **kwargs):
        calls.append("imap")
        raise AssertionError("IMAP client should not be built eagerly")

    monkeypatch.setattr("linkagent.runtime.OpenAI", fail_openai)
    monkeypatch.setattr("linkagent.runtime.imaplib.IMAP4_SSL", fail_imap)

    settings = Settings(
        database_url=f"sqlite:///{tmp_path}/app.db",
        smtp_host="smtp.example.com",
        imap_host="imap.example.com",
        email_from="bot@example.com",
        email_to="user@example.com",
        topic_feed_urls=["https://example.com/feed.xml"],
    )

    runtime = build_runtime(settings)

    assert runtime.services.sources == ["https://example.com/feed.xml"]
    assert calls == []


def test_openai_json_client_retries_without_response_format_for_local_compatibility_error():
    calls = []

    class BadRequestError(Exception):
        pass

    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                raise BadRequestError("response_format is not supported by this server")
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content='{"primary":"local draft"}')
                    )
                ]
            )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=FakeCompletions())
    )
    client = OpenAIJSONClient(
        api_key="local",
        model="qwen2.5:14b-instruct",
        api_base="http://localhost:11434/v1",
        json_mode="auto",
    )
    client._client = fake_client

    payload = client.generate_json("Return a draft package.")

    assert payload == {"primary": "local draft"}
    assert "response_format" in calls[0]
    assert "response_format" not in calls[1]


def test_openai_json_client_parses_fenced_json_in_prompt_only_mode():
    calls = []

    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='```json\n{"primary":"local draft"}\n```'
                        )
                    )
                ]
            )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=FakeCompletions())
    )
    client = OpenAIJSONClient(
        api_key="local",
        model="qwen2.5:14b-instruct",
        api_base="http://localhost:11434/v1",
        json_mode="prompt_only",
    )
    client._client = fake_client

    payload = client.generate_json("Return a draft package.")

    assert payload == {"primary": "local draft"}
    assert "response_format" not in calls[0]


def test_build_runtime_wires_configured_json_mode(monkeypatch, tmp_path):
    monkeypatch.setattr("linkagent.runtime.OpenAI", lambda *args, **kwargs: None)
    monkeypatch.setattr("linkagent.runtime.imaplib.IMAP4_SSL", lambda *args, **kwargs: None)

    settings = Settings(
        database_url=f"sqlite:///{tmp_path}/app.db",
        smtp_host="smtp.example.com",
        imap_host="imap.example.com",
        email_from="bot@example.com",
        email_to="user@example.com",
        topic_feed_urls=["https://example.com/feed.xml"],
        openai_json_mode="prompt_only",
    )

    runtime = build_runtime(settings)

    assert runtime.services.drafting.llm_client.json_mode == "prompt_only"


def test_openai_json_client_disables_proxy_env_for_localhost_api_base(monkeypatch):
    captured = {}

    def fake_openai(*, api_key, base_url, http_client=None):
        captured["api_key"] = api_key
        captured["base_url"] = base_url
        captured["http_client"] = http_client
        return SimpleNamespace(chat=SimpleNamespace(completions=None))

    monkeypatch.setattr("linkagent.runtime.OpenAI", fake_openai)

    client = OpenAIJSONClient(
        api_key="local",
        model="qwen2.5:14b-instruct",
        api_base="http://127.0.0.1:11434/v1",
    )

    _ = client.client

    assert captured["api_key"] == "local"
    assert captured["base_url"] == "http://127.0.0.1:11434/v1"
    assert captured["http_client"] is not None
    assert captured["http_client"]._trust_env is False


def test_openai_json_client_keeps_default_http_client_for_remote_api_base(monkeypatch):
    captured = {}

    def fake_openai(*, api_key, base_url, http_client=None):
        captured["http_client"] = http_client
        return SimpleNamespace(chat=SimpleNamespace(completions=None))

    monkeypatch.setattr("linkagent.runtime.OpenAI", fake_openai)

    client = OpenAIJSONClient(
        api_key="sk-test",
        model="gpt-5-mini",
        api_base="https://api.openai.com/v1",
    )

    _ = client.client

    assert captured["http_client"] is None
