from detection.scoring import ADVICE
from apps.checks.models import Scan

WELCOME = (
    "Hi! Forward me a job offer message, email or link and I'll check it for common scam signs.\n\n"
    "I show warning signs, not a final verdict. Never pay anyone to get a job."
)
NOT_TEXT = "Please send the offer as text: forward the message or paste it."
CHECKING = "Checking… I'll reply in a few seconds."
FAILED = "Sorry, something went wrong while checking. Please try again."

VERDICT_LINE = {
    Scan.Verdict.LOW: "🟢 Low risk",
    Scan.Verdict.SUSPICIOUS: "🟠 Suspicious",
    Scan.Verdict.HIGH_RISK: "🔴 High risk",
}

SIGNAL_LABELS = {
    "FEE_REQUEST": "Asks you to pay",
    "TASK_EARNING": "Task-based earning",
    "NO_INTERVIEW": "Selection without interview",
    "UNREALISTIC_PAY": "Unrealistic pay",
    "PERSONAL_DOCS_EARLY": "Asks for personal documents",
    "URGENCY": "Pressure to act fast",
    "UPI_ID_PRESENT": "Contains a UPI ID",
    "CHAT_REDIRECT": "Moves you to WhatsApp/Telegram",
    "FAKE_DOCUMENTS": "Sells fake work documents",
    "PROXY_INTERVIEW": "Interview as someone else",
    "MONEY_MULE": "Asks you to move money for them",
    "LOOKALIKE_DOMAIN": "Look-alike website",
    "FREE_EMAIL_CLAIMS_COMPANY": "Free email claiming a company",
    "OFFICIAL_DOMAIN_MATCH": "Official company email",
    "SENDER_NAME_IMPERSONATION": "Sender uses a company's name",
    "NEW_DOMAIN": "Newly registered website",
    "NO_MX_RECORD": "Domain can't receive email",
    "BLOCKLISTED_ENTITY": "Reported by other users",
}


def format_result(scan: Scan) -> str:
    if scan.status == Scan.Status.FAILED:
        return FAILED

    lines = [f"{VERDICT_LINE[scan.verdict]} ({scan.score}/100)", ""]
    signals = list(scan.signals.all())
    if signals:
        lines.append("Why:")
        for s in signals:
            lines.append(f"• {SIGNAL_LABELS.get(s.code, s.code)} ({s.points:+d}): {s.evidence}")
    else:
        lines.append("No common warning signs found.")
    lines += ["", ADVICE[scan.verdict]]
    return "\n".join(lines)