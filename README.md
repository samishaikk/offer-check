## Tech stack
Python 3.12 · Django 5.2 · Django REST Framework · Celery · PostgreSQL 16 · Redis 7 · Docker · Telegram Bot API

## Run locally (Windows / PowerShell)
```powershell
git clone https://github.com/samishaikk/Offer-Check.git
cd Offer-Check
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env          
docker compose up -d
python manage.py migrate
python manage.py loaddata known_companies
python manage.py runserver
```

In a second terminal, start the background worker:
```powershell
.venv\Scripts\Activate.ps1
celery -A config worker --loglevel=info --pool=solo 
```

Open http://127.0.0.1:8000/

Optional, in a third terminal: the Telegram bot (needs `TELEGRAM_BOT_TOKEN` in `.env`):
```powershell
python manage.py run_telegram_bot
```
## Docs
- [Specification](docs/SPEC.md)
- [Decisions log](DECISIONS.md)
- [Evaluation](docs/EVALUATION.md)

## Run tests
```powershell
python -m pip install -r requirements-dev.txt
docker compose up -d
pytest
```

![Offer Check web page](docs/images/web-high-risk.png)