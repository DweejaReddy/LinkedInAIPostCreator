import httpx

from linkagent.sources import build_source
from linkagent.sources.base import IdeaCandidate


class ResearchService:
    def collect(self, sources: list[str]) -> list[IdeaCandidate]:
        ideas: list[IdeaCandidate] = []
        seen: set[tuple[str, str]] = set()

        for source_key in sources:
            source = build_source(source_key)
            try:
                source_ideas = source.collect()
            except httpx.HTTPError:
                continue

            for idea in source_ideas:
                dedupe_key = (idea.title.strip().lower(), idea.source_url.strip().lower())
                if dedupe_key in seen:
                    continue

                seen.add(dedupe_key)
                ideas.append(idea)

        return ideas
