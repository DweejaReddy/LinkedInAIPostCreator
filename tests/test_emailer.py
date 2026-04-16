from linkagent.emailer import ApprovalMailer


class FakeSMTP:
    def __init__(self):
        self.started_tls = False
        self.logged_in = None
        self.sent_messages = []

    def starttls(self):
        self.started_tls = True

    def login(self, username, password):
        self.logged_in = (username, password)

    def send_message(self, message):
        self.sent_messages.append(message)


def test_approval_mailer_sends_draft_email():
    smtp = FakeSMTP()
    mailer = ApprovalMailer(
        smtp=smtp,
        email_from="bot@example.com",
        email_to="user@example.com",
    )

    mailer.send_draft_approval(
        token="abc123",
        primary="Primary draft",
        alternates=["Alt one", "Alt two"],
    )

    sent = smtp.sent_messages[0]
    assert sent["Subject"] == "[linkagent:abc123] Draft approval"
    assert sent["To"] == "user@example.com"
    assert "APPROVE" in sent.get_content()
