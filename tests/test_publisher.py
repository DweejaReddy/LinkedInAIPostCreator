from linkagent.publisher import Publisher


class FakePage:
    def __init__(self):
        self.actions = []

    def goto(self, url):
        self.actions.append(("goto", url))

    def fill(self, selector, text):
        self.actions.append(("fill", selector, text))

    def click(self, selector):
        self.actions.append(("click", selector))


class FakeBrowser:
    def __init__(self):
        self.page = FakePage()

    def new_page(self):
        return self.page


def test_publisher_returns_dry_run_result_without_submitting():
    fake_browser = FakeBrowser()

    result = Publisher(fake_browser, dry_run=True).publish("Draft body")

    assert result.status == "dry_run"
    assert result.post_url is None
    assert ("click", "[data-test-post-button]") not in fake_browser.page.actions
