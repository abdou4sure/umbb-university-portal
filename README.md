# UMBB – Université M’Hamed Bougara de Boumerdès Web Application

A database-driven university information and announcement portal built for **UMBB – Université M’Hamed Bougara de Boumerdès (Algeria)** as part of a Cloud Computing academic project comparing two deployment environments:

1. **Self-Managed Virtualized Infrastructure**: Oracle VirtualBox → Ubuntu Server → Docker Engine + Docker Compose (Flask/Gunicorn + PostgreSQL with named volume).
2. **Managed PaaS**: Render Web Service + Render PostgreSQL.

> **Demonstration Data Notice**: Sample departments and announcements seeded by `scripts/seed_data.py` are realistic demonstration records for software testing and deployment verification—not official UMBB institutional communications.

---

## Technology Stack

- **Backend**: Python 3, Flask, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-Login, Flask-WTF, Werkzeug, python-dotenv, Gunicorn
- **Frontend**: HTML5, CSS3, Bootstrap 5, Bootstrap Icons, Jinja2, Vanilla JavaScript
- **Database**: PostgreSQL (`psycopg` v3)
- **DevOps / Cloud**: Docker, Docker Compose, Oracle VirtualBox, Ubuntu Server, Git/GitHub, Render

---

## Quick Start (Local Development & Testing)

1. **Create and activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment variables**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` with your PostgreSQL `DATABASE_URL` and a strong `SECRET_KEY`.

3. **Run database migrations and seed data**:
   ```powershell
   flask db upgrade
   flask create-admin
   flask seed-demo
   ```

4. **Run the automated test suite**:
   ```powershell
   pytest -v
   ```

---

## Deployment Guides & Academic Deliverables

- [Deployment Guide (Docker, VirtualBox + Ubuntu, Render PaaS)](docs/DEPLOYMENT_GUIDE.md)
- [Technical Report, Cloud Analysis, Comparison & Video Script](docs/REPORT_AND_COMPARISON.md)
