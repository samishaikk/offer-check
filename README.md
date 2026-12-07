# Offer Check

Checks suspicious job offers (WhatsApp/Telegram messages, emails, links) and returns a
risk score with clear reasons, built for freshers in India.

> 🚧 Work in progress. Currently: project foundation (Django + PostgreSQL + Redis).

## Planned features
- Rule-based scam signals with evidence
- Domain checks (age, look-alike, email setup)
- Community blocklist of reported UPI IDs, phone numbers and domains
- ML model as an extra signal
- Web page, REST API and Telegram bot

## Tech stack
Python 3.12 · Django 5.2 · Django REST Framework · PostgreSQL 16 · Redis 7 · Docker

## Run locally
```bash
git clone https://github.com/samishaikk/Offer-Check.git
cd Offer-Check
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env        
docker compose up -d
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/
![Offer Check web page](docs/images/web-high-risk.png)

## Run tests
```bash
python -m pip install -r requirements-dev.txt
docker compose up -d
pytest
```

## Docs
- [Specification](docs/SPEC.md)
- [Decisions log](DECISIONS.md)

---