from linkagent.drafting import DraftingService


class FakeLLMClient:
    def __init__(self):
        self._responses = []
        self.prompts = []

    def queue_json(self, payload):
        self._responses.append(payload)

    def generate_json(self, prompt):
        assert prompt
        self.prompts.append(prompt)
        return self._responses.pop(0)


def test_drafting_service_returns_primary_and_alternates():
    fake_llm_client = FakeLLMClient()
    fake_llm_client.queue_json(
        {
            "primary": "Hot take: AI coding tools raise the bar for architecture reviews.",
            "alternates": [
                "We talk a lot about AI speed. I think the bigger shift is review quality.",
                "AI makes it easier to ship code. It also makes weak architecture harder to hide.",
            ],
            "discussion_prompt": "What are you seeing on your team?",
        }
    )

    package = DraftingService(fake_llm_client).draft(
        title="AI architecture trade-offs",
        summary="Debatable topic",
    )

    assert package.primary.startswith("Hot take:")
    assert len(package.alternates) == 2


def test_drafting_service_repairs_payload_when_model_returns_too_few_alternates():
    fake_llm_client = FakeLLMClient()
    fake_llm_client.queue_json(
        {
            "primary": "The hardest part of AI adoption is not coding speed.",
            "alternates": [
                "Teams are learning that faster coding exposes weak review habits."
            ],
            "discussion_prompt": "What changed first on your team?",
        }
    )
    fake_llm_client.queue_json(
        {
            "primary": "The hardest part of AI adoption is not coding speed.",
            "alternates": [
                "Teams are learning that faster coding exposes weak review habits.",
                "The real shift is that architecture debt becomes visible much sooner.",
            ],
            "discussion_prompt": "What changed first on your team?",
        }
    )

    package = DraftingService(fake_llm_client).draft(
        title="AI review culture",
        summary="A local model may omit one alternate.",
    )

    assert package.primary.startswith("The hardest part")
    assert len(package.alternates) == 2
    assert len(fake_llm_client.prompts) == 2
    assert "at least 2 alternate drafts" in fake_llm_client.prompts[1].lower()
