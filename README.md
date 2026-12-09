# e-cerco

Réseau social et plateforme académique du Groupe CERCO. Django 5.2 + PWA, livré par versions (1.0 à 1.5).

## Démarrage rapide (Docker)

```bash
cp .env.example .env
docker compose up --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

Application : http://localhost:8000 · Santé : /health/ · Administration : /admin/

## Démarrage local (sans Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py runserver
pytest
```

## Organisation

| Dossier | Rôle |
|---|---|
| `config/` | Paramètres (base, dev, prod), URL, ASGI, Celery |
| `apps/accounts` | Utilisateurs, rôles, profils |
| `apps/social` | Fil, publications, stories, explorer |
| `apps/chat` | Messagerie, appels, notifications |
| `apps/academics` | Cours, quiz, documents, carte, scolarité |
| `apps/admin_tools` | Discipline, modération, emailing |
| `apps/payments` | Paiements mobiles |
| `apps/jobs` | Offres d'emploi, pharmacies de garde |
| `templates/`, `static/` | Interface (HTMX, Alpine.js, Tailwind) |
| `tests/` | Tests automatisés |

## Méthode de travail

- Branches : `main` (stable, une version validée = un tag `v1.0.0`, `v1.1.0`, …), `develop` (intégration), `feature/<nom>`.
- Chaque version est un livrable validé par CERCO avant de commencer la suivante (voir `CHANGELOG.md`).
- La CI (GitHub Actions) lance `check`, la vérification des migrations et `pytest` à chaque push.
