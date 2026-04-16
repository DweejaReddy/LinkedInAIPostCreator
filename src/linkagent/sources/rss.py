import feedparser
import httpx

from linkagent.sources.base import IdeaCandidate


class RSSSource:
    def __init__(self, feed_url: str):
        self.feed_url = feed_url

    def collect(self) -> list[IdeaCandidate]:
        response = httpx.get(self.feed_url, timeout=10.0, follow_redirects=True)
        response.raise_for_status()
        parsed = feedparser.parse(response.text)
        ideas = []

        for entry in parsed.entries:
            title = getattr(entry, "title", "")
            source_url = getattr(entry, "link", "")
            if not title or not source_url:
                continue

            ideas.append(
                IdeaCandidate(
                    title=title,
                    source_url=source_url,
                    source_name=self.feed_url,
                    summary=getattr(entry, "summary", ""),
                )
            )

        return ideas
