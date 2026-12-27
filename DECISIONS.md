# Decisions

1. Django 5.2 LTS with Django REST Framework. Postgres and Redis run in Docker, and all settings come from environment variables.
2. The detection rules are a plain Python package with no Django imports, so they're tested on their own in milliseconds.
3. Rules first, not ML. I trained TF-IDF + logistic regression and set a pass rule before training (AUC of 0.70 or more on real Indian messages). It got 0.39, so it's off.
4. Scans run in the background with Celery. The API answers 202 right away, the task is queued only after the row is saved, and an atomic claim stops a retried task from running twice.
5. Domain lookups (RDAP and MX) have 3-second timeouts, never crash a scan, are cached in Redis and are limited to 3 per scan.
6. Scan ids are UUIDs, the API never returns the pasted text, and IPs and Telegram ids are stored as HMAC hashes.
7. Pasted messages are deleted after 30 days by a daily Celery Beat task, and logs never contain message text.
8. The web page is plain HTML, CSS and JavaScript, and shows user text with textContent, never innerHTML, so a message can't inject a script.
9. The Telegram bot uses long polling and gets results through a Django signal, so the core app doesn't depend on Telegram. Replies retry on their own.
10. Community reports only count after 3 different people report the same value, and an admin can reject them. Counts use F() so two reports at once can't overwrite each other.
11. Rate limits per IP (30 scans an hour) trust only the IP that Caddy adds, so a faked X-Forwarded-For header doesn't work.
12. One Docker image for web, worker, Beat and bot, on a free 1 GB Oracle VM behind Caddy for HTTPS. CI tests against real Postgres and Redis and fails if a migration is missing.

## Known limits

- New scam types need new rules. v1 caught only 1 of 5 scams it had never seen.
- Only pasted English text. No PDFs, images or links are opened.
- `check --deploy` shows 2 HSTS warnings on purpose, because the site is on a DuckDNS subdomain.