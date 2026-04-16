from pydantic import BaseModel, Field, ValidationError, model_validator

from linkagent.prompts import build_drafting_prompt, build_drafting_repair_prompt


class DraftPackage(BaseModel):
    primary: str
    alternates: list[str] = Field(min_length=2)
    discussion_prompt: str
    first_comment: str | None = None

    @model_validator(mode="after")
    def validate_content(self):
        banned_phrases = {"smash the like button", "drop a comment below"}
        all_content = " ".join([self.primary, *self.alternates, self.discussion_prompt]).lower()

        if any(phrase in all_content for phrase in banned_phrases):
            raise ValueError("Draft package contains banned engagement-bait phrasing.")

        return self


class DraftingService:
    def __init__(self, llm_client):
        self.llm_client = llm_client

    def draft(self, title: str, summary: str) -> DraftPackage:
        prompt = build_drafting_prompt(title=title, summary=summary)
        response = self.llm_client.generate_json(prompt)
        try:
            return DraftPackage.model_validate(response)
        except ValidationError as exc:
            repair_prompt = build_drafting_repair_prompt(response, str(exc))
            repaired_response = self.llm_client.generate_json(repair_prompt)
            return DraftPackage.model_validate(repaired_response)
