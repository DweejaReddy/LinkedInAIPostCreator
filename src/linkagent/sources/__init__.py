from linkagent.sources.hacker_news import HackerNewsSource
from linkagent.sources.rss import RSSSource


def build_source(source_key: str):
    if source_key == "hacker_news":
        return HackerNewsSource()

    return RSSSource(source_key)
