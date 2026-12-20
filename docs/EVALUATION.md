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

## Live check with domain lookups (2026-12-06)
Message: "Selected! Complete registration at tcs-careers.in within 24 hours"

| Signal | Points | Evidence |
|---|---|---|
| URGENCY | 10 | within 24 hours |
| LOOKALIKE_DOMAIN | 30 | tcs-careers.in imitates TCS (tcs.com) |
| NO_MX_RECORD | 10 | tcs-careers.in has no mail server |

- Result: 50 / suspicious, processed in ~0.9 s end to end (API → Redis → worker → Postgres),
  including live DNS and RDAP lookups.
- NEW_DOMAIN did not fire: RDAP returned no registration date.
- Cached domain lookup: 1.891s → 0.002s 
- Note: "no MX" is also returned when the domain does not exist at all (NXDOMAIN);
  the evidence text does not yet distinguish the two.

## ML model v2026.12.1 (TF-IDF + logistic regression)
Trained on EMSCAD (Kaggle "Real or Fake Job Posting Prediction": 17,880 postings, 866 fake),
80/20 stratified split. The golden set was used only for evaluation, never for training.

| | Precision (fake) | Recall (fake) | F1 | AUC |
|---|---|---|---|---|
| EMSCAD held-out split | 0.824 | 0.919 | 0.869 | X |
| Golden set (real Indian messages) | — | — | — | X |

- Golden at threshold 0.5: scams caught 0/20, genuine flagged 0/10.
  The highest-scored golden message (0.44) was genuine.
- Top words towards fake: below link, apply using, data entry, administrative assistant,
  receptionist, hospital, 000. These are habits of the dataset's US postings
  (template phrases, job categories, salary digits), not scam language.
- Top words towards real: our, team, clients, software, i.e. "the posting had a company
  description".

### Decision
The acceptance rule was set before training: golden AUC >= 0.70. The model scored below it,
so it is NOT used by the engine. The rule-based engine stays the decision-maker.

### Interpretation
Strong results on the source dataset did not transfer to real Indian scam messages (domain
shift). The model learned dataset artefacts (spurious correlations) instead of scam
patterns. A useful model would need labelled Indian messages, far more than the 30 in the
golden set, which must stay test-only.

## Fresh test set (unseen), v1 rules

17 messages (5 scam, 12 genuine) collected after the rules were frozen. Labels and a reason for each were
committed before the first run. Run once, offline (text rules only; live RDAP/MX domain checks not included).

| | Result |
|---|---|
| Scams caught | **1 / 5** |
| Genuine messages flagged (false alarms) | **0 / 12** |

What was missed and why:
- fresh-scam-01 (pay-to-intern): the fee was worded in a way FEE_REQUEST didn't match; only CHAT_REDIRECT fired (10).
- fresh-scam-02 (sells fake experience letters): no rule for selling fake documents.
- fresh-scam-04 (proxy interviews using other people's identity): no rule for identity-fraud recruitment.
- fresh-scam-05 (look-alike domain of a US company): the company list covers only Indian IT employers; domain checks are not part of this offline run.
- fresh-scam-03 (enrollment fee) was caught as suspicious (35).

Lesson: the dev-set catch rate (9/20) was optimistic. The rules generalise poorly to scam types they were
not written for, while staying precise (no genuine message flagged in either set).