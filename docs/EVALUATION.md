# Evaluation

## Golden set (2026-12-05)
- 20 scam messages: my own inbox (fake recruiter alerts, paid-internship funnels),
  TCS's published fake-offer examples, and public fake-offer letters.
- 10 genuine messages: real recruiter emails from my inbox (Infosys, TCS, Accenture,
  Deloitte, Virtusa, Alboriss, WCS).
- Personal details replaced with placeholders; tracking links and legal footers removed;
  scammer phone numbers, domains and links kept as received.
- Every scam has a note explaining why it is labelled scam. One label is borderline (paid
  training programme using Wipro interviews as bait).

## Results
| | Before | After |
|---|---|---|
| Scams caught (verdict above low) | 3/20 | 9/20 |
| Genuine flagged (false alarms) | 0/10 | 0/10 |

The first run showed 4/20, but one of those was inflated by a bug (`chat_redirect`
registered twice, so the same signal counted twice). True baseline: 3/20.

## What I changed
- Fixed the duplicated rule and added tests so a rule can't be registered twice.
- New rule SENDER_NAME_IMPERSONATION: big-company name in the sender's display name on an
  unrelated domain. Known hiring platforms (Workday etc.) are allowlisted because real
  companies send through them; without that, a genuine Accenture email was flagged.
- Extended fee, no-interview and urgency patterns with phrasing found in real messages.

## Holdout check
Two impersonation emails from my inbox that were NOT in the golden set: 1 of 2 caught.
The missed one has no company name in the sender's display name.

## Known misses (11)
Listed with reasons in tests/detection/test_golden.py. Main groups:
- no sender line in the pasted text, so impersonation is invisible
- company named only in the subject line
- WhatsApp-funnel internships with too few structural signals
These are candidates for the ML model (Phase 5).

## Caveats
- 30 messages is a small sample: the numbers show direction, not real-world accuracy.
- Fixes were limited to general patterns to avoid overfitting to these 30 messages.