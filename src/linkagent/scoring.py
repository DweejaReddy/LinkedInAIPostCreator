from dataclasses import dataclass
import re


@dataclass
class IdeaScore:
    total: float
    rationale: str


def score_idea(title: str, summary: str, source_name: str | None) -> IdeaScore:
    score = 0.0
    text = f"{title} {summary}".lower()
    normalized_source = (source_name or "").strip().lower()

    if "trade-off" in text or "trade-offs" in text or "why" in text or "vs" in text:
        score += 2.0
    if re.search(r"\bai\b", text) or "architecture" in text or "debug" in text:
        score += 1.5
    if normalized_source == "hacker news":
        score += 0.5

    if score >= 3.0:
        rationale = "Strong discussion potential for practicing engineers."
    elif score >= 1.5:
        rationale = "Moderate discussion potential with some practical relevance."
    else:
        rationale = "Limited discussion potential for the target audience."

    return IdeaScore(total=score, rationale=rationale)
