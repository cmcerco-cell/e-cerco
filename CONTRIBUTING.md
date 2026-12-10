# Guide de contribution : e-cerco

Ce guide explique comment travailler sur le projet e-cerco (Django + PWA) pour que n'importe quel étudiant puisse le reprendre et le maintenir.

## 1. Mise en route

1. Clone le dépôt et suis le `README.md` (environnement virtuel, `.env`, base PostgreSQL).
2. Installe les dépendances : `pip install -r requirements/dev.txt`.
3. Vérifie que tout fonctionne : `python manage.py check` puis `pytest`.

Ne commite jamais : `.env`, le dossier du venv, `db.sqlite3`, `__pycache__/`, des clés ou des mots de passe.

## 2. Organisation du dépôt

| Dossier | Rôle |
|---|---|
| `config/` | Paramètres (base, dev, prod), URL, ASGI, Celery |
| `apps/core` | Pages visiteur, PWA, outils partagés |
| `apps/accounts` | Utilisateurs, rôles, profils |
| `apps/social` | Fil, publications, stories, explorer |
| `apps/chat` | Messagerie, appels, notifications |
| `apps/academics` | Cours, quiz, documents, carte étudiante |
| `apps/payments` | Scolarité et paiement mobile |
| `apps/admin_tools` | Discipline, modération, emailing |
| `apps/jobs` | Offres d'emploi |
| `templates/`, `static/` | Interface (HTMX, Alpine.js, Tailwind) |
| `tests/` | Tests automatisés |

Chaque app a son propre `README.md` : rôle, modèles principaux, dépendances avec les autres apps.

## 3. Branches

- `main` : la seule branche principale. Elle contient le code complet et ses tests passent toujours. Chaque version validée par CERCO y reçoit un tag, qui permet de retrouver l'état exact de ce qui a été livré.
- Branches de travail, courtes, créées depuis `main` et supprimées après leur fusion :

```
feat/<app>-<sujet>     nouvelle fonctionnalité   feat/accounts-inscription
fix/<app>-<sujet>      correction de bug         fix/chat-compteur-non-lus
chore/<sujet>          configuration, outillage  chore/configuration
docs/<sujet>           documentation             docs/readme-accounts
```

Il n'y a ni branche `develop` ni branche permanente par app : l'app se lit dans le nom de la branche et dans le message de commit. Demande à CERCO d'activer la protection de `main` (Pull Request obligatoire, CI verte) pour éviter les push directs.

## 4. Messages de commit

Format : `type(app): description à l'impératif, en français`

```
feat(accounts): ajoute l'inscription par email
fix(chat): corrige le compteur de messages non lus
chore(config): sépare les paramètres base, dev et prod
```

Types : `feat`, `fix`, `chore`, `docs`, `test`, `refactor`. Pour retrouver l'historique d'une app : `git log --grep "(chat)"`.

Un commit = un changement cohérent, qui laisse le projet fonctionnel.

## 5. Déroulement d'un travail

```bash
git switch main && git pull
git switch -c feat/accounts-inscription
# ... code, tests, commits ...
git push -u origin feat/accounts-inscription
```

1. Ouvre une Pull Request vers `main`.
2. Vérifie que la CI est verte (`check`, migrations à jour, `pytest`).
3. Fais relire la PR si possible, puis fusionne et supprime la branche.

## 6. Tests

- Tout nouveau comportement important a un test (`pytest-django`, dossier `tests/` ou `apps/<app>/tests/`).
- Un bug corrigé reçoit un test qui l'aurait détecté.
- Lance `pytest` avant chaque push.

## 7. Migrations Django

- Commite toujours la migration avec le modèle qui l'a provoquée.
- Ne modifie jamais une migration déjà appliquée ou fusionnée : crée-en une nouvelle.
- Avant de pousser : `python manage.py makemigrations --check --dry-run` ne doit rien signaler.
- Si deux branches créent chacune une migration `0002` dans la même app : `python manage.py makemigrations --merge`.
- Le modèle utilisateur est `accounts.User` (`AUTH_USER_MODEL`) : ne le remplace jamais.

## 8. Versions et livraisons

Le projet est livré par versions (1.0 à 1.5). Chaque version est validée par CERCO avant la suivante.

1. Quand une version est validée par CERCO, pose le tag sur `main` : `git tag v1.1.0 && git push --tags`.
2. Mets à jour `CHANGELOG.md`.

## 9. Suivi du travail

- Une Issue GitHub par tâche, avec une étiquette par app (`accounts`, `social`, `chat`, `academics`, `payments`, `admin_tools`, `jobs`, `core`) et par version (`v1.0`, `v1.1`...).
- Les Pull Requests citent l'Issue qu'elles résolvent (`Closes #12`).

## 10. Sécurité

- Les secrets vivent dans `.env` (modèle : `.env.example`), jamais dans le code.
- Chaque vue vérifie les droits de l'utilisateur côté serveur.
- Une faille ou une fuite de données se signale à l'administrateur du projet sans l'écrire dans une Issue publique.
