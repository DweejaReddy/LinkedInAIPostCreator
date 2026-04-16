# LinkedIn Content Studio Design

## Goal

Build an agent-driven content studio that discovers interesting software-engineering topics, drafts LinkedIn posts designed to spark thoughtful discussion, requires human approval by email, and publishes approved posts to a personal LinkedIn profile.

## Product Direction

The system is intended for a software engineer who wants a mostly automated pipeline without giving up control over what gets posted. The user wants content that is interesting, timely, and discussion-oriented rather than generic personal-brand filler. Because the destination is a personal LinkedIn profile, the system must include a human approval gate and should treat publishing as a controlled browser-automation task rather than assuming a stable personal-profile publishing API.

The first version should optimize for:

- Discovering software-engineering topics that invite real debate
- Producing concise, credible, non-cringe post drafts
- Routing every draft through email approval
- Publishing only after an explicit approval event
- Capturing enough history to improve topic and draft selection over time

## High-Level Architecture

The system should be organized as a small content studio with five stages:

1. Topic discovery
   Gather candidate topics from curated inputs such as engineering blogs, Hacker News, GitHub trends, release notes, and relevant AI or developer-tool updates.
2. Idea scoring
   Rank ideas by likely engagement for a software-engineer audience based on novelty, practical relevance, opinion potential, and comment-worthiness.
3. Post drafting
   Generate multiple LinkedIn variants with a clear hook, a strong but defensible point of view, and a closing prompt that invites discussion.
4. Email approval
   Send the best draft and alternates to the user, then wait for an explicit approve, reject, or rewrite decision.
5. Publishing and tracking
   Publish only approved drafts through a controlled browser-automation flow tied to a logged-in LinkedIn session, then store the post result and later engagement signals.

## Components

### `research_worker`

This worker pulls candidate ideas from configured sources and normalizes them into idea cards. Each card should include a title, source URL, short summary, freshness signal, topic tags, and a short explanation of why it could trigger discussion among engineers.

### `scoring_worker`

This worker scores idea cards for engagement potential. The score should combine deterministic rules with LLM judgment. Useful signals include:

- Topic freshness
- Relevance to practicing software engineers
- Presence of trade-offs or disagreement
- Practical take-away value
- Likelihood of generating thoughtful comments instead of shallow reactions

### `drafting_worker`

This worker converts high-scoring ideas into post packages. A package should contain:

- One primary draft
- Two alternate drafts
- Hook style metadata
- Discussion prompt metadata
- Optional first-comment suggestions
- A short rationale explaining why the draft may perform well

### `approval_mailer`

This worker sends approval emails containing the primary draft, alternatives, and action links or tokens for:

- Approve
- Reject
- Rewrite

Nothing should be publishable until a specific draft instance has been approved.

### `publisher`

This worker is responsible for controlled posting after approval. Since the target is a personal LinkedIn profile, it should use browser automation with a persistent logged-in session on the local machine. It should log the final text, attempt the publish action, and store the resulting post URL and timestamp if successful.

### `analytics_worker`

This worker captures downstream signals and uses them to improve future selection. It should track what was approved, what was published, and later, where available, reactions, comments, and qualitative performance patterns.

## Data Model

The core stored records should be:

### `ideas`

- Source metadata
- Topic title
- Summary
- Freshness signal
- Tags
- Engagement score
- Scoring rationale

### `drafts`

- LinkedIn variants
- Hook type
- Call-to-discussion type
- Tone metadata
- Safety flags
- Approval status

### `approvals`

- Email delivery timestamp
- Draft identifier
- User decision
- Optional edits
- Approval token or action event

### `posts`

- Final text
- Publish timestamp
- LinkedIn post URL
- Publish status
- Failure details if publish fails

### `learning_signals`

- Topic category performance
- Hook performance
- Prompt style performance
- Approval rate
- Publish rate
- Comment-oriented engagement indicators

## Content Strategy

The drafting system should bias toward posts that create thoughtful discussion instead of obvious engagement bait. Good candidate topic areas include:

- Trade-offs in software architecture
- AI-assisted development and its limits
- Developer experience frustrations
- Production debugging lessons
- Reliability and scaling choices
- Hiring, growth, and engineering culture
- Tooling shifts that affect day-to-day engineering work

Each draft should generally include:

- A strong opening hook
- A concrete observation or opinion
- One or two specific supporting examples
- A question or prompt that invites disagreement, nuance, or field experience

The system should avoid:

- Repetitive hooks
- Generic “thought leader” language
- Obvious engagement bait
- Overstated claims that damage credibility
- Topics too far outside software engineering identity

## Approval Flow

The approval model must stay explicit and narrow:

1. The system discovers and drafts a post package.
2. The user receives an email containing the primary draft and alternates.
3. The user chooses approve, reject, or rewrite.
4. Only one explicitly approved draft becomes publishable.
5. If no approval is received within a defined window, the draft expires and cannot be posted.

This preserves human control while still allowing most of the content pipeline to run automatically.

## Publishing Strategy

Because the target is a personal LinkedIn profile, the system should not assume a durable backend integration for publishing. The safer practical approach is:

- Use a persistent local browser profile that is already authenticated
- Trigger the browser automation only after approval
- Display and log the final draft before publish
- Confirm success by capturing the resulting post URL
- Stop safely if the UI changes, login expires, or the compose flow cannot be completed

## Failure Handling

The system should fail safely at every stage:

- If a source feed is unavailable, continue with remaining sources
- If scoring fails for an item, mark it for retry rather than silently dropping it
- If drafting produces low-quality or repetitive results, mark for rewrite or fallback prompt variants
- If email delivery fails, do not move the draft to publishable state
- If approval is missing or ambiguous, do not publish
- If browser automation fails, keep the approved draft and surface the failure for manual retry

## Testing Strategy

The first implementation should verify the system in layers:

- Unit tests for source ingestion and normalization
- Unit tests for scoring and ranking rules
- Unit tests for draft packaging and guardrails
- Integration tests for the approval-email workflow
- Dry-run tests for publishing without a live LinkedIn submit
- End-to-end tests with publishing disabled by default until validated manually

## Success Criteria

The first usable version is successful if it can:

- Regularly identify timely engineering discussion topics
- Generate approval-worthy post drafts by email
- Wait for explicit approval before publish
- Publish an approved draft to a personal LinkedIn profile through a controlled local automation flow
- Record enough history to improve future topic and draft choices
