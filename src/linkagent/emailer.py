from email.message import EmailMessage


class ApprovalMailer:
    def __init__(self, smtp, email_from: str, email_to: str):
        self.smtp = smtp
        self.email_from = email_from
        self.email_to = email_to

    def send_draft_approval(
        self,
        token: str,
        primary: str,
        alternates: list[str],
    ) -> None:
        message = EmailMessage()
        message["From"] = self.email_from
        message["To"] = self.email_to
        message["Subject"] = f"[linkagent:{token}] Draft approval"
        message.set_content(
            "\n".join(
                [
                    "Reply with APPROVE, REJECT, or REWRITE on the first line.",
                    "",
                    "Primary draft:",
                    primary,
                    "",
                    "Alternates:",
                    *alternates,
                ]
            )
        )
        self.smtp.send_message(message)
