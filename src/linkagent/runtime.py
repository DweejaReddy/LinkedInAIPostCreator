import json
import imaplib
import smtplib
from contextlib import contextmanager
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from openai import OpenAI
from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from linkagent.approval_processor import ApprovalProcessor
from linkagent.config import Settings
from linkagent.db import Base
from linkagent.drafting import DraftingService
from linkagent.emailer import ApprovalMailer
from linkagent.publisher import Publisher
from linkagent.research import ResearchService
from linkagent.scoring import score_idea


class SMTPTransport:
    def __init__(self, host: str, port: int, username: str = "", password: str = ""):
        self.host = host
        self.port = port
        self.username = username
        self.password = password

    def send_message(self, message) -> None:
        with smtplib.SMTP(self.host, self.port) as smtp:
            smtp.starttls()
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(message)


class OpenAIJSONClient:
    def __init__(self, api_key: str, model: str, api_base: str, json_mode: str = "auto"):
        self.api_key = api_key
        self.model = model
        self.api_base = api_base
        self.json_mode = json_mode
        self._client = None

    @property
    def client(self):
        if self._client is None:
            openai_kwargs = {
                "api_key": self.api_key,
                "base_url": self.api_base,
            }
            if self._should_bypass_env_proxy():
                openai_kwargs["http_client"] = httpx.Client(trust_env=False)
            self._client = OpenAI(**openai_kwargs)
        return self._client

    def generate_json(self, prompt: str) -> dict:
        use_response_format = self.json_mode in {"auto", "response_format"}

        try:
            content = self._request_content(prompt, use_response_format=use_response_format)
        except Exception as exc:
            if not (
                self.json_mode == "auto"
                and use_response_format
                and self._is_response_format_compatibility_error(exc)
            ):
                raise
            content = self._request_content(prompt, use_response_format=False)

        return self._decode_json_content(content)

    def _request_content(self, prompt: str, *, use_response_format: bool) -> str:
        request = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": self._system_prompt(use_response_format),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        }
        if use_response_format:
            request["response_format"] = {"type": "json_object"}

        response = self.client.chat.completions.create(**request)
        return response.choices[0].message.content or "{}"

    def _system_prompt(self, use_response_format: bool) -> str:
        if use_response_format:
            return "Return valid JSON only."
        return "Return only a valid JSON object with no markdown fences or extra commentary."

    def _decode_json_content(self, content: str) -> dict:
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            normalized = self._strip_markdown_fence(content.strip())
            if normalized != content.strip():
                try:
                    return json.loads(normalized)
                except json.JSONDecodeError:
                    pass

            extracted = self._extract_first_json_object(content)
            return json.loads(extracted)

    def _strip_markdown_fence(self, content: str) -> str:
        if not content.startswith("```"):
            return content

        lines = content.splitlines()
        if lines:
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip()

    def _extract_first_json_object(self, content: str) -> str:
        start = None
        depth = 0
        in_string = False
        escaping = False

        for index, char in enumerate(content):
            if start is None:
                if char == "{":
                    start = index
                    depth = 1
                continue

            if in_string:
                if escaping:
                    escaping = False
                elif char == "\\":
                    escaping = True
                elif char == '"':
                    in_string = False
                continue

            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return content[start : index + 1]

        return content

    def _is_response_format_compatibility_error(self, exc: Exception) -> bool:
        message = str(exc).lower()
        incompatibility_markers = {
            "not supported",
            "unsupported",
            "unknown",
            "invalid",
            "unrecognized",
        }
        return "response_format" in message and any(
            marker in message for marker in incompatibility_markers
        )

    def _should_bypass_env_proxy(self) -> bool:
        hostname = urlparse(self.api_base).hostname or ""
        return hostname in {"127.0.0.1", "localhost", "::1"}


class ScoringService:
    def score(self, idea) -> object:
        return score_idea(
            title=idea.title,
            summary=idea.summary,
            source_name=idea.source_name,
        )


class BrowserTransport:
    def __init__(self, profile_dir: str):
        self.profile_dir = profile_dir
        self._playwright = None
        self._context = None

    def new_page(self):
        if self._context is None:
            self._playwright = sync_playwright().start()
            self._context = self._playwright.chromium.launch_persistent_context(
                user_data_dir=self.profile_dir,
                headless=False,
            )
        return self._context.new_page()


class LazyIMAPClient:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = imaplib.IMAP4_SSL(self.host, self.port)
        return self._client

    def login(self, username, password):
        return self.client.login(username, password)

    def select(self, mailbox):
        return self.client.select(mailbox)

    def search(self, charset, criteria):
        return self.client.search(charset, criteria)

    def fetch(self, message_id, parts):
        return self.client.fetch(message_id, parts)


@dataclass
class ServiceBundle:
    research: ResearchService
    scoring: ScoringService
    drafting: DraftingService
    mailer: ApprovalMailer
    approval_processor: ApprovalProcessor
    publisher: Publisher
    sources: list[str]


@dataclass
class Runtime:
    session_factory: object
    services: ServiceBundle


def build_runtime(settings: Settings) -> Runtime:
    engine = create_engine(settings.database_url)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    smtp_transport = SMTPTransport(
        host=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_username,
        password=settings.smtp_password,
    )
    approval_processor = ApprovalProcessor(
        imap=LazyIMAPClient(settings.imap_host, settings.imap_port),
        username=settings.imap_username,
        password=settings.imap_password,
    )
    llm_client = OpenAIJSONClient(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        api_base=settings.openai_api_base,
        json_mode=settings.openai_json_mode,
    )

    @contextmanager
    def session_factory():
        session = Session()
        try:
            yield session
        finally:
            session.close()

    services = ServiceBundle(
        research=ResearchService(),
        scoring=ScoringService(),
        drafting=DraftingService(llm_client),
        mailer=ApprovalMailer(
            smtp=smtp_transport,
            email_from=settings.email_from,
            email_to=settings.email_to,
        ),
        approval_processor=approval_processor,
        publisher=Publisher(
            browser=BrowserTransport(settings.linkedin_profile_dir),
            dry_run=settings.dry_run_publish,
        ),
        sources=settings.topic_feed_urls,
    )
    return Runtime(session_factory=session_factory, services=services)
