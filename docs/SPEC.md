# Offer Check: Specification (v1)

## Problem
Freshers in India receive fake job offers on WhatsApp, Telegram and email.
Common patterns: a "registration fee", task-based earning, fake HR emails from Gmail,
look-alike company domains. Most people can't easily tell these apart from real offers.

## Goal
A user submits a suspicious message and gets back a risk score with clear reasons,
plus what to do next.

## Inputs (v1)
- `text`: pasted WhatsApp/Telegram/SMS message (max 5,000 characters)
- `email`: email body including the `From:` line
- `url`: link to a job post or career page
- PDF offer letters: planned for v1.1

## Output
- `score` (0–100), `verdict` (low / suspicious / high_risk)
- `signals`: each finding with its points and the evidence text
- `advice`: next step (e.g. report at cybercrime.gov.in or call 1930)

## Signals (v1, starting weights; to be tuned on labelled data)
| Code | Catches | Points |
|---|---|---|
| FEE_REQUEST | registration / training / deposit fee | +35 |
| TASK_EARNING | "like videos", "rate hotels", daily earning | +30 |
| LOOKALIKE_DOMAIN | domain imitating a known company | +30 |
| BLOCKLISTED_ENTITY | UPI/phone/domain confirmed by community reports | +40 |
| FREE_EMAIL_CLAIMS_COMPANY | Gmail/Yahoo sender claims a known company | +20 |
| NO_INTERVIEW | "direct selection", "no interview" | +15 |
| UNREALISTIC_PAY | very high pay for little work | +15 |
| PERSONAL_DOCS_EARLY | Aadhaar/PAN/bank details before any offer | +15 |
| NEW_DOMAIN | domain younger than 90 days | +15 |
| URGENCY | "within 24 hours", "limited seats" | +10 |
| UPI_ID_PRESENT | payment handle inside a job message | +10 |
| CHAT_REDIRECT | "join our Telegram group" | +10 |
| NO_MX_RECORD | domain can't receive email | +10 |
| OFFICIAL_DOMAIN_MATCH | sender domain matches the company's real domain | −20 |
| ML_SCORE | model probability × 25 | 0–25 |

Score is clamped to 0–100.
Bands: 0–29 low · 30–59 suspicious · 60–100 high_risk.

## Non-goals
- Not a final judgement: the system warns, it doesn't accuse.
- No scraping of job portals.
- No storing of messages beyond 30 days.

## Data model (summary)
Scan, Signal, Entity, Report, BlocklistEntry, KnownCompany, ModelVersion.
See DECISIONS.md for the reasoning behind key choices.

## Known limitations of the extractors (v1)
- Amounts written as words or shorthand ("five thousand", "5k") are not detected.
- Spaced-out UPI IDs ("hr @ ybl") are not detected.
- Landline numbers and non-Indian phone numbers are ignored.
- Bare domains are only detected for a whitelist of common TLDs (links with http/www work for any TLD).
- Numbers written in Hindi or Telugu digits are not handled yet.
- Official-domain emails are trusted from pasted text only; spoofed From addresses can't be detected without email headers (SPF/DKIM).
- Short company names (tcs, cts) are only matched as whole parts of a domain,
  so "tcsjobs.com" (no separator) is not flagged as a look-alike.
- Only companies in the KnownCompany table are protected.
- Domain age depends on RDAP; some registries (including some .in domains) may not return
  a registration date, in which case NEW_DOMAIN is skipped.
- Subdomains are trimmed with a simple rule, not the full Public Suffix List.
- A domain without an MX record can technically still receive mail via its A record;
  NO_MX_RECORD treats "no MX" as a warning sign, not proof.
- Domain reports match the exact host; "careers.scam.in" and "scam.in" are different entries.
- Without logins, "different reporters" means different IPs or Telegram chats; one person with several
  networks could still count more than once. Admin review is the backstop.

### Rule notes
- FEE_REQUEST ignores negated mentions in the same sentence
  ("we do not charge any registration fee") so real companies' warnings aren't flagged.
- UNREALISTIC_PAY thresholds (starting values): ≥ ₹2,000/day, ≥ ₹500/hour, ≥ ₹100/task.
- URGENCY deliberately excludes "immediate"/"urgent" (common in genuine job posts).
- Each rule fires at most once per scan.