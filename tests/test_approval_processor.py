from linkagent.approval_processor import ApprovalProcessor, parse_reply_decision


class FakeIMAP:
    def login(self, username, password):
        self.logged_in = (username, password)

    def select(self, mailbox):
        self.mailbox = mailbox
        return "OK", [b"1"]

    def search(self, charset, criteria):
        return "OK", [b"1"]

    def fetch(self, message_id, parts):
        message = (
            "Subject: Re: [linkagent:abc123] Draft approval\n"
            "\n"
            "APPROVE\n\nShip this one."
        )
        return "OK", [(b"1", message.encode("utf-8"))]


def test_parse_reply_decision_extracts_token_and_action():
    subject = "Re: [linkagent:abc123] Draft approval"
    body = "APPROVE\n\nShip this one."

    decision = parse_reply_decision(subject, body)

    assert decision.token == "abc123"
    assert decision.action == "approve"


def test_approval_processor_reads_reply_decisions():
    processor = ApprovalProcessor(
        imap=FakeIMAP(),
        username="user@example.com",
        password="secret",
    )

    decisions = processor.fetch_reply_decisions()

    assert decisions[0].token == "abc123"
    assert decisions[0].action == "approve"
