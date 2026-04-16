import httpx

from linkagent.sources.base import IdeaCandidate


class HackerNewsSource:
    name = "Hacker News"
    url = "https://hn.algolia.com/api/v1/search?tags=front_page"

    def collect(self) -> list[IdeaCandidate]:
        response = httpx.get(self.url, timeout=10.0)
        response.raise_for_status()
        payload = response.json()
        ideas = []

        for hit in payload.get("hits", []):
            title = hit.get("title") or ""
            source_url = hit.get("url") or ""
            if not title or not source_url:
                continue

            ideas.append(
                IdeaCandidate(
                    title=title,
                    source_url=source_url,
                    source_name=self.name,
                )
            )

        return ideas
