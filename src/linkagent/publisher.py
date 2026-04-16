from dataclasses import dataclass


@dataclass
class PublishResult:
    status: str
    post_url: str | None = None
    error: str | None = None


class Publisher:
    def __init__(self, browser, dry_run: bool = True):
        self.browser = browser
        self.dry_run = dry_run

    def publish(self, body: str) -> PublishResult:
        page = self.browser.new_page()
        page.goto("https://www.linkedin.com/feed/")
        page.fill("[data-test-post-editor]", body)

        if self.dry_run:
            return PublishResult(status="dry_run")

        page.click("[data-test-post-button]")
        return PublishResult(status="published")
