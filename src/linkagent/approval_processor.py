from dataclasses import dataclass
from email import message_from_bytes


@dataclass
class ReplyDecision:
    token: str
    action: str


def parse_reply_decision(subject: str, body: str) -> ReplyDecision:
    token = subject.split("[linkagent:")[1].split("]")[0]
    first_line = body.strip().splitlines()[0].strip().lower()
    return ReplyDecision(token=token, action=first_line)


class ApprovalProcessor:
    def __init__(self, imap, username: str, password: str, mailbox: str = "INBOX"):
        self.imap = imap
        self.username = username
        self.password = password
        self.mailbox = mailbox

    def fetch_reply_decisions(self) -> list[ReplyDecision]:
        self.imap.login(self.username, self.password)
        self.imap.select(self.mailbox)
        _, data = self.imap.search(None, "ALL")
        message_ids = data[0].split()
        decisions: list[ReplyDecision] = []

        for message_id in message_ids:
            _, payload = self.imap.fetch(message_id, "(RFC822)")
            raw_message = payload[0][1]
            parsed = message_from_bytes(raw_message)
            subject = parsed.get("Subject", "")
            body = parsed.get_payload()
            decisions.append(parse_reply_decision(subject, body))

        return decisions
