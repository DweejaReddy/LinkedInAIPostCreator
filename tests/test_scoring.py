from linkagent.scoring import score_idea


def test_score_idea_prefers_timely_debatable_topics():
    strong = score_idea(
        title="Why AI code generation makes architecture more important, not less",
        summary="Trade-offs, team habits, and review quality.",
        source_name="Hacker News",
    )
    weak = score_idea(
        title="Conference swag recap",
        summary="Mostly photos and announcements.",
        source_name="Blog",
    )

    assert strong.total > weak.total
    assert "discussion" in strong.rationale.lower()


def test_score_idea_handles_missing_source_name_and_avoids_false_ai_matches():
    result = score_idea(
        title="How to maintain healthy review habits",
        summary="A practical checklist for code review quality.",
        source_name=None,
    )

    assert result.total == 0.0
    assert "limited discussion potential" in result.rationale.lower()
