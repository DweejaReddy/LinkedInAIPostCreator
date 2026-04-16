from dataclasses import dataclass


@dataclass
class IdeaCandidate:
    title: str
    source_url: str
    source_name: str
    summary: str = ""
