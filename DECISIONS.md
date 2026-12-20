# Decisions Log

Each entry: what I decided, why, and what I gave up.

## 1. Django 5.2 LTS instead of 6.0 .
- **Why:** long-term support, stable docs, all packages support it.
- **Trade-off:** miss the newest 6.x features. Not needed for this project.

## 2. Postgres and Redis run in Docker, not installed on Windows .
- **Why:** exact versions, one command to start, the same setup works in CI and production.
- **Trade-off:** Docker Desktop must be running while developing.

## 3. All config comes from environment variables .
- **Why:** secrets stay out of Git; the same code runs locally, in CI and in production.
- `DEBUG` defaults to `False`, so a missing setting fails safe, not open.

## 4. Detection logic is a pure-Python package, separate from Django .
- **Why:** unit tests run in milliseconds without a database; logic could be reused in a CLI.
- **Trade-off:** a little extra code to pass data between Django and the engine.

## 5. UUID primary key for checks .
- **Why:** sequential IDs (/checks/1, /checks/2) would let anyone read other people's messages.

## 6. Rules first, ML as one extra signal .
- **Why:** rules are explainable and work with little data. The public fake-job dataset is
  US job postings, not Indian WhatsApp messages, so ML alone isn't trustworthy here.
- **Model choice:** TF-IDF + logistic regression: explainable, fast, suits small data.

## 7. Checks run in the background with Celery (planned, 2026-12-01)
- **Why:** domain lookups can be slow; Telegram expects a quick webhook response.
  The API returns 202 with an ID, and a worker does the slow part.

## 8. Privacy by default.
- Telegram IDs and IPs are stored hashed.
- Raw messages are deleted after 30 days; scores and signals are kept.

## 9. Store times in UTC, display in IST.
- `USE_TZ = True` with `TIME_ZONE = "Asia/Kolkata"`.

## 10. Docker Postgres on port 5433.
- **Why:** a local Windows Postgres already used 5432, so Django was connecting to the
  wrong server and failing auth.

## 11. Core model named `Scan`, not `Check` 
- **Why:** a foreign key field named `check` would shadow Django's built-in `Model.check()`
  method, which Django uses for system checks.

## 12. Only one active ML model, enforced by the database 
- Partial unique index on `is_active` where `is_active = true`.
- `Scan.model_version` uses PROTECT, so a model that scored scans can't be deleted (audit trail).

## 13. `report_count` stored on BlocklistEntry 
- **Why:** scans need the count fast; counting rows each time is slower.
- **Trade-off:** must be kept in sync; updated atomically with F() expressions.

## 14. Known companies loaded from a fixture file (2026-12-02)
- **Why:** version-controlled and reproducible after a database reset.

## 15. POST /api/scans/ returns 202, not 201 (2026-12-02)
- Processing happens in the background; 202 means "accepted, not finished".
  The response includes a status_url to poll.

## 16. Input validated with a plain Serializer, not a ModelSerializer (2026-12-02)
- Clients can only send `input_type` and `content`; they can never set status, score or verdict.
- The API never returns the original message text.

## 17. IPs stored as HMAC-SHA256 with a separate key (2026-12-02)
- A plain hash of an IP is reversible by brute force (only ~4 billion IPv4 addresses).

## 18. Regex extractors, not NLP, for structured entities 
- UPI IDs, phones, emails and URLs follow fixed formats: regex is exact, instant and testable.
- Text is NFKC-normalised and zero-width characters removed first, because scammers use
  bold/full-width Unicode and invisible characters to dodge keyword filters.

## 19. Phones stored as +91XXXXXXXXXX 
- "98765 43210", "+919876543210" and "098765-43210" are the same number;
  one format means community reports match across messages.

## 20. Rules are small independent functions in a list 
- Adding a rule = one function + one line in RULES. Each rule is testable alone.
- Text is normalised and entities extracted once (ScanContext), not once per rule.

## 21. Negation handling for fee phrases 
- Genuine offer emails often say "we do not charge any registration fee".
  Without negation handling, the real offer would be flagged as a scam.

## 22. Known companies are passed into the engine (2026-12-04)
- Dependency injection keeps the engine Django-free and lets tests use fake companies.

## 23. Official domain check uses endswith("." + domain) 
- Plain endswith() would treat "faketcs.com" as official tcs.com.

## 24. One public entry point: detection.engine.analyze()
- Callers (Celery task, Telegram bot) never touch rules directly.

## 25. Thin Celery task, logic in a service function 
- process_scan() is testable without Celery/Redis and reusable by the Telegram bot.

## 26. Idempotent processing with an atomic "claim" 
- UPDATE ... WHERE status='pending' lets only one run process a scan.
- Needed because CELERY_TASK_ACKS_LATE can redeliver a task after a worker crash.

## 27. Task queued with transaction.on_commit
- Prevents a worker from picking up a scan before its row is committed.

## 28. No Celery result backend 
- The Scan row is the result; storing it again in Redis adds nothing.

## 29. Network lookups are injected into the engine (2026-12-06)
- analyze() takes a domain_lookup function; the engine decides which domains to check.
- Tests pass a fake; the golden evaluation passes none, so it stays deterministic offline.

## 30. RDAP instead of WHOIS for domain age 
- Standard JSON over HTTPS (RFC 9083) instead of free-text WHOIS that differs per registry.

## 31. Lookups never raise; unknown is not the same as missing 
- Timeouts (3 s) and errors give None, so the signal is skipped instead of failing the scan.
- Cache 7 days for answers, 10 minutes for failures (negative caching).

## 32. At most 3 domain lookups per scan 
- A message with 50 links can't make the worker do 50 network calls.

## 33. Rule for using the ML score, decided before training 
- The model is only switched on in the engine if its AUC on the golden set is >= 0.70.
- Below that, it stays off and the result is documented as "did not transfer to Indian messages".
- Outcome: golden AUC = 0.605 (< 0.70). Model stays OFF. Kept in models/ as a documented experiment.

## 34. Plain HTML/CSS/JS page served by Django, no frontend framework (2026-12-07)
- One form and one result card don't need React or a build step.
- Uses the same public API as everyone else (POST, then poll GET /api/scans/{id}/).

## 35. User text is rendered with textContent, never innerHTML 
- Evidence comes from strangers' messages; innerHTML would allow XSS. Tested with an <img onerror> payload.

## 36. Polling a relative URL, not status_url
- status_url is absolute and can come back as http:// behind an HTTPS proxy (mixed content).

## 37. source=web comes from a client header
- Spoofable, so it's only used for statistics, never for security decisions.

## 38. Telegram bot uses long polling, run as its own process
- No public HTTPS URL needed; works on localhost. A webhook is an option after deployment.

## 39. Bot API called with requests, not a bot library 
- Only getUpdates and sendMessage are needed; easy to read and to fake in tests.

## 40. checks emits a scan_finished signal; telegram_bot listens 
- Observer pattern: the core app doesn't depend on Telegram.
- Sent in `finally`, so users get a reply even when processing fails.

## 41. Replies are sent by a separate task with retries 
- A Telegram outage retries the reply without re-running the analysis.

## 42. Telegram privacy and safety 
- Raw chat id stored only until the reply is sent, then set to null.
- Replies are plain text, so user text can't break formatting.
- Network errors never include the URL, because the URL contains the bot token.

## 43. Reports auto-confirm after 3 different reporters; admin can reject 
- One reporter counts once per value (unique constraint, not a check-then-insert).
- Confirming is a conditional UPDATE that never touches rejected entries, so an admin's rejection can't be overridden.
- Only confirmed entries affect scores.

## 44. report_count updated with F() expressions 
- The database does the +1, so simultaneous reports can't overwrite each other.

## 45. Reported values are normalised with the same extractor as scans
- "+91 98765 43210" and "9876543210" become the same entity. URLs aren't reportable, only their domains.

## 46. Rate limits: 30 scans/hour and 10 reports/hour per IP; 20 messages/hour per Telegram chat 
- DRF ScopedRateThrottle with counters in Redis; polling isn't throttled.
- Telegram uses a fixed-window counter (cache.add + atomic incr). Known weakness: bursts at window edges.
- Behind a proxy the client IP must come from X-Forwarded-For (configured at deployment).

## 47. gunicorn + WhiteNoise in production 
- runserver is development-only; gunicorn runs 2 worker processes.
- WhiteNoise serves compressed static files from the app itself, so no separate web server is needed at this scale.

## 48. Logs go to stdout, and never contain user messages 
- The platform collects stdout; files inside containers are lost on restart.
- Logs hold scan ids, scores and timings only. raw_input is never logged.

## 49. /health checks the database and Redis, returns 503 when broken 
- Plain Django view: no throttling or auth, so monitors are never rate-limited.

## 50. Pasted messages wiped after 30 days by a daily Celery Beat task 
- One UPDATE query; scores and signals are kept for statistics.
- Unsent Telegram chat ids cleared after 1 day.

## 51. One Docker image for web, worker, beat and bot 
- Dependencies installed before copying code (layer caching); runs as a non-root user.
- .dockerignore keeps secrets, tests, datasets and the unused model out of the image.
- Compose profiles: `docker compose up -d` still starts only Postgres + Redis for development.

## 52. Docker build exposed dependency problems
- requirements.txt was a pip freeze of a polluted environment (242 packages, incl. TensorFlow); bindsnet failed to build on 3.12.
- Rewrote it with direct dependencies only, pinned; dev/ML tools moved to requirements-dev.txt.
- A clean container then showed kombu needs `packaging` without declaring it; added explicitly.
- Beat runs as non-root and can't write to /app, so its schedule file goes to /tmp.

## 53. GitHub Actions CI on every push (2026-12-08)
- Tests run against real Postgres 16 + Redis 7 service containers, the same versions as Compose.
- `makemigrations --check` fails the build if a model changed without a migration.
- A separate job builds the Docker image and runs `manage.py check` plus imports inside it (would have caught the missing `packaging` dependency).
- CI uses throwaway env values; real secrets live only in .env locally and in the host's secret settings.

54. **Hosted on an Oracle Cloud Always Free VM with Docker Compose** — free PaaS plans have no free background worker and expire their databases; one VM runs the same images as local Docker.
55. **Caddy as reverse proxy** — automatic HTTPS; only Caddy publishes ports, Postgres/Redis/gunicorn stay inside Docker's network.
56. **Real client IP: trust only the hop Caddy adds (NUM_PROXIES=1)** — otherwise a client could fake X-Forwarded-For and dodge rate limits.
57. **HTTPS settings behind one flag, /health exempt from the redirect** — Docker's internal health check uses plain http.
58. **Production secrets only in .env.prod on the server** — chmod 600, not in git, not in the image.
59. **check --deploy: 2 HSTS warnings left on purpose** — includeSubDomains does nothing for a site that is itself a DuckDNS subdomain, and preload needs an owned domain plus a 1-year commitment. Revisit if the app moves to its own domain.
60. **Low-memory overrides for the 1 GB VM** (docker-compose.micro.yml: 1 gunicorn worker, Celery concurrency 1, 2 GB swap) — Oracle's free Arm shape was out of capacity in Hyderabad; all 7 containers run with ~440 MB still free.

---

# Problems I hit

## Wrong pip on Windows .
- **Symptom:** `pip install django>=5.2` failed; pip only saw Django up to 4.2.
- **Cause:** a plain `pip install --upgrade pip` half-failed on Windows, leaving a broken
  `~ip-24.0.dist-info` folder. Plain `pip` then resolved to my old Python 3.9.
- **Fix:** deleted the leftover; now always use `python -m pip`.