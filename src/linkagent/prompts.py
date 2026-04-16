import json


def build_drafting_prompt(title: str, summary: str) -> str:
    return (
        "Draft a LinkedIn post package for a software-engineer audience.\n"
        f"Topic: {title}\n"
        f"Summary: {summary}\n"
        "Return JSON with primary, alternates, discussion_prompt, and optional first_comment.\n"
        "The alternates field must contain at least 2 alternate drafts.\n"
        "Keep the tone credible, concise, and discussion-oriented."
    )


def build_drafting_repair_prompt(response: dict, validation_error: str) -> str:
    return (
        "Fix this LinkedIn draft package so it satisfies the required schema.\n"
        "Return JSON only.\n"
        "Requirements:\n"
        "- primary must be a string\n"
        "- alternates must contain at least 2 alternate drafts\n"
        "- discussion_prompt must be a string\n"
        "- optional first_comment may be omitted\n"
        f"Validation error: {validation_error}\n"
        f"Current JSON: {json.dumps(response)}"
    )
