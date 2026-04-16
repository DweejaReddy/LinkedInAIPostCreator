import httpx

from linkagent.research import ResearchService
from linkagent.sources.rss import RSSSource


class FakeResponse:
    def __init__(self, *, json_data=None, text=""):
        self._json_data = json_data
        self.text = text

    def json(self):
        return self._json_data

    def raise_for_status(self):
        return None


def test_research_service_normalizes_mixed_sources(monkeypatch):
    def fake_get(url, timeout=10.0, follow_redirects=False):
        if url == "https://hn.algolia.com/api/v1/search?tags=front_page":
            return FakeResponse(
                json_data={
                    "hits": [
                        {
                            "title": "Show HN: profiler for Python",
                            "url": "https://example.com/hn",
                        }
                    ]
                }
            )

        if url == "https://example.com/feed.xml":
            assert follow_redirects is True
            return FakeResponse(
                text="""<?xml version="1.0"?><rss><channel><item><title>New Rust release</title><link>https://example.com/rss</link></item></channel></rss>"""
            )

        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(httpx, "get", fake_get)

    ideas = ResearchService().collect(["hacker_news", "https://example.com/feed.xml"])

    assert [idea.title for idea in ideas] == [
        "Show HN: profiler for Python",
        "New Rust release",
    ]


def test_rss_source_follows_redirects(monkeypatch):
    def fake_get(url, timeout=10.0, follow_redirects=False):
        assert url == "https://arxiv.org/rss/cs.AI"
        assert timeout == 10.0
        assert follow_redirects is True
        return FakeResponse(
            text="""<?xml version="1.0"?><rss><channel><item><title>AI paper</title><link>https://example.com/paper</link></item></channel></rss>"""
        )

    monkeypatch.setattr(httpx, "get", fake_get)

    ideas = RSSSource("https://arxiv.org/rss/cs.AI").collect()

    assert [idea.title for idea in ideas] == ["AI paper"]


def test_research_service_skips_failing_source(monkeypatch):
    class WorkingSource:
        def collect(self):
            return [
                type(
                    "Idea",
                    (),
                    {
                        "title": "Working source idea",
                        "source_url": "https://example.com/working",
                        "source_name": "working",
                        "summary": "",
                    },
                )()
            ]

    class BrokenSource:
        def collect(self):
            raise httpx.HTTPError("boom")

    def fake_build_source(source_key):
        if source_key == "broken":
            return BrokenSource()
        if source_key == "working":
            return WorkingSource()
        raise AssertionError(f"Unexpected source: {source_key}")

    monkeypatch.setattr("linkagent.research.build_source", fake_build_source)

    ideas = ResearchService().collect(["broken", "working"])

    assert [idea.title for idea in ideas] == ["Working source idea"]
