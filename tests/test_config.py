from linkagent.config import Settings


def test_settings_load_required_email_and_linkedin_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("LINKAGENT_DATABASE_URL", f"sqlite:///{tmp_path}/app.db")
    monkeypatch.setenv("LINKAGENT_SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("LINKAGENT_IMAP_HOST", "imap.example.com")
    monkeypatch.setenv("LINKAGENT_EMAIL_FROM", "bot@example.com")
    monkeypatch.setenv("LINKAGENT_EMAIL_TO", "user@example.com")
    monkeypatch.setenv(
        "LINKAGENT_TOPIC_FEED_URLS",
        '["https://example.com/feed.xml", "https://example.com/extra.xml"]',
    )
    monkeypatch.setenv("LINKAGENT_DRY_RUN_PUBLISH", "false")
    monkeypatch.setenv("LINKAGENT_SCHEDULER_POLL_INTERVAL_SECONDS", "120")
    monkeypatch.setenv("LINKAGENT_OPENAI_JSON_MODE", "prompt_only")

    settings = Settings()

    assert settings.smtp_host == "smtp.example.com"
    assert settings.email_to == "user@example.com"
    assert settings.topic_feed_urls == [
        "https://example.com/feed.xml",
        "https://example.com/extra.xml",
    ]
    assert settings.dry_run_publish is False
    assert settings.scheduler_poll_interval_seconds == 120
    assert settings.openai_json_mode == "prompt_only"
