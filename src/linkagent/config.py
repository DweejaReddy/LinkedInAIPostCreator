from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LINKAGENT_", env_file=".env")

    database_url: str
    smtp_host: str
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    imap_host: str
    imap_port: int = 993
    imap_username: str = ""
    imap_password: str = ""
    email_from: str
    email_to: str
    linkedin_profile_dir: str = ".playwright/linkedin-profile"
    dry_run_publish: bool = True
    openai_api_key: str = ""
    openai_model: str = "gpt-5-mini"
    openai_api_base: str = "https://api.openai.com/v1"
    openai_json_mode: Literal["auto", "response_format", "prompt_only"] = "auto"
    topic_feed_urls: list[str] = ["https://example.com/feed.xml"]
    scheduler_poll_interval_seconds: int = 300
