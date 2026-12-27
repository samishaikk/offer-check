# Offer Check

[![CI](https://github.com/samishaikk/Offer-Check/actions/workflows/ci.yml/badge.svg)](https://github.com/samishaikk/Offer-Check/actions/workflows/ci.yml)

**Live:** <https://offercheck.duckdns.org> · **Telegram:** @offercheck_sami_bot

Fake job offers target freshers in India: "You're selected at TCS, pay ₹2,000 registration fee to this UPI ID."
Offer Check gives a pasted message a risk score from 0 to 100 and lists the exact reasons. You can use it on the web, through a REST API, or in Telegram.

![High-risk result on the live site](docs/images/LIVE-SITE.png)

## How it works
```mermaid
flowchart LR
  U[Web page / REST API / Telegram bot] --> C[Caddy HTTPS]
  C --> W[Django + DRF on gunicorn]
  W -->|save scan, reply 202| PG[(PostgreSQL)]
  W -->|queue task| R[(Redis)]
  R --> K[Celery worker]
  K --> E[Detection engine: rules + scoring]
  K --> D[RDAP + MX lookups, cached in Redis]
  K --> PG
  K -->|scan finished| T[Telegram reply]
  B[Celery Beat] -->|daily 03:00| K
```
1. A scan is saved and the API answers **202** immediately with a status URL.
2. A Celery worker claims it atomically (a retried task never runs twice), extracts UPI IDs, phones, emails and domains, runs the rules, and saves the score and signals.
3. The web page polls the status URL, and Telegram users get the reply pushed to them.

## Detection rules (18)
| Signal | Points |
|---|---|
| UPI ID, phone or domain on the community blocklist | +40 |
| Sells fake work documents (experience letters for a "year gap", BGV support) | +40 |
| Interviews on someone else's behalf, using their identity | +40 |
| Money mule: "keep part, transfer the rest" | +40 |
| Asks for a fee / deposit (registration, training, mentor or enrollment charges…) | +35 |
| Task-based earning ("like videos", "earn ₹X daily", "welcome bonus") | +30 |
| Look-alike of a known company's domain | +30 |
| Sender name uses a known company's name on an unrelated domain | +30 |
| Free email (Gmail etc.) claiming to be a company | +20 |
| No interview / unrealistic pay / documents asked too early | +15 each |
| Domain registered recently | +15 |
| Urgency, UPI ID present, move to WhatsApp/Telegram, no mail server | +10 each |
| Sent from the company's official domain | −20 |

Bands: **low** below 30, **suspicious** 30–59, **high risk** 60 and above. The rules live in a plain Python package (`detection/`) with no Django imports, so they are tested on their own, including "should not fire" tests on normal wording.

## Evaluation (honest numbers)
| Set | Rules | Scams caught | False alarms |
|---|---|---|---|
| Dev set (the rules were tuned on it) | v1.1 | 9 / 20 | 0 / 10 |
| **Unseen set** (labelled and committed before running, run once) | **v1** | **1 / 5** | **0 / 12** |
| Same set after adding rules for its misses (no longer unseen) | v1.1 | 4 / 5 | 0 / 12 |

**What this shows:** the rules are precise (no genuine message flagged in either set), but on scams they had never seen, v1 caught only 1 of 5. The misses were scam *types* with no rule at all: selling fake documents, proxy interviews, a pay-to-intern fee worded as "mentor charges". v1.1 adds rules for those types. Its 4/5 is **not** a generalisation result, because the rules were written after reading those messages. A second unseen set is being collected to measure v1.1 properly.

I also trained a TF-IDF + logistic regression model. It scored F1 0.87 on the public EMSCAD dataset but AUC 0.39 on real Indian messages. It failed the pass rule I set before training, so it is **off**.
Details and every miss: [docs/EVALUATION.md](docs/EVALUATION.md)

## Engineering highlights
- **Background processing**: Celery + Redis, `transaction.on_commit` so a task never runs before its row exists, an atomic claim so retries are safe, late acks and time limits
- **Lookups that can't hurt the app**: 3-second timeouts, they never raise, 7-day cache (10 minutes for failures). A repeat domain check went from 1.9 s to 2 ms.
- **Abuse protection**: per-IP rate limits that trust only the address added by the proxy, so `X-Forwarded-For` can't be faked, plus a Telegram flood limit
- **Production**: one Docker image for web, worker, Beat and bot, running as a non-root user; Caddy for automatic HTTPS; `/health` checks the database and Redis; deployed on an Oracle Cloud free VM (1 GB RAM, all 7 containers) and survives a reboot
- **Tests and CI**: 240 tests against real Postgres 16 and Redis 7 in GitHub Actions, plus a Docker build and smoke test; a test fails the build if any signal is missing its label on the web page or in the bot
- Key decisions and known limits: [DECISIONS.md](DECISIONS.md)

## Problems I hit
- **pip installed into the wrong Python.** A half-failed `pip install --upgrade pip` on Windows left a broken leftover folder, and plain `pip` then pointed at my old Python 3.9. I deleted it, and now I always use `python -m pip`.
- **Django connected to the wrong database.** A Postgres installed on Windows already used port 5432, so Django hit that one and failed to log in. I moved the Docker Postgres to 5433.
- **The first Docker build failed twice.** `requirements.txt` was a 242-line `pip freeze` with TensorFlow in it, so I rewrote it with direct dependencies only. Then Celery crashed, because one of its libraries needs `packaging` without listing it, so I added it myself.
- **The live database rejected the password.** The Postgres volume had been created earlier with an old password, and Postgres only sets the password when the volume is first created. I removed only that volume and kept the HTTPS certificate volume.
- **The rules missed most new scams.** On messages it had never seen, v1 caught 1 of 5. I kept that number in the README instead of only showing the tuned score.

## Tech stack
Python 3.12 · Django 5.2 · Django REST Framework · PostgreSQL 16 · Celery · Redis 7 · Telegram Bot API · HTML/CSS/JavaScript · Docker · Caddy · GitHub Actions · Pytest · Oracle Cloud · Linux

## Run locally (Windows / PowerShell)
```powershell
git clone https://github.com/samishaikk/Offer-Check.git
cd Offer-Check
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env          # then put your own SECRET_KEY and ID_HASH_KEY in .env
docker compose up -d
python manage.py migrate
python manage.py loaddata known_companies
python manage.py runserver
```
In a second terminal, start the background worker:
```powershell
.venv\Scripts\Activate.ps1
celery -A config worker --loglevel=info --pool=solo   # --pool=solo is only needed on Windows
```
Open http://127.0.0.1:8000/

Optional, in a third terminal, the Telegram bot (needs `TELEGRAM_BOT_TOKEN` in `.env`):
```powershell
python manage.py run_telegram_bot
```

## Run tests
```powershell
python -m pip install -r requirements-dev.txt
docker compose up -d
pytest
```

## Run everything in Docker
```powershell
docker compose --profile app up -d --build
docker compose --profile app run --rm web python manage.py migrate
```
Open http://localhost:8000/ · health check: http://localhost:8000/health/

![All containers running](docs/images/docker-ps.png)

The worker log shows the scan id, score and timing, never the message itself:

![Worker log](docs/images/docker-worker.png)

## Deployment
The live site runs `docker-compose.prod.yml` on an Oracle Cloud Always Free VM: Caddy (automatic HTTPS) in front of gunicorn, with Postgres and Redis reachable only inside Docker's network. Secrets live only in `.env.prod` on the server.

## Privacy
- Pasted messages are deleted after 30 days by a daily Celery Beat task. Scores and signals are kept.
- Phone numbers, emails and IP addresses are stored only as HMAC hashes.
- Logs contain scan ids, scores and timings, never message text.

## Limitations
- **New scam types need new rules.** Like spam-filter signatures, the rules don't learn by themselves: v1 caught only 1 of 5 unseen scams. The domain checks and the community blocklist help with new wording, but not with every new type.
- Only the pasted text is analysed. Some scams hide the fee behind a link (for example a "skill assessment" that becomes a paid certification at checkout).
- Vague consultancy walk-in ads with no fee are not flagged, because they can't be labelled scam from the text alone.
- The known-company list covers 9 large Indian IT employers, so look-alikes of other companies (for example a foreign company's `.us` domain) are not detected.
- It can't read PDFs or images (offer letters are often attachments), and it supports English only.
- Hosted on a free 1 GB VM, so it is sized for a demo, not heavy traffic.

## Author
Sami Shaik · [LinkedIn](https://www.linkedin.com/in/samishaikk/)