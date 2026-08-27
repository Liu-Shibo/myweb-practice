# my_first_web

Article Publishing & Text Analytics System — a Django mini-project for learning
MVT architecture, PostgreSQL ORM, Docker, and a standard Git workflow.

## Features

- **Accounts** — register / sign in / sign out; custom `User` model with
  Writer / Admin roles
- **CMS** — logged-in writers create, edit and delete their own articles
  (Draft / Published status controls public visibility)
- **Public news feed** — the home page lists published articles with a full
  detail page
- **Text analytics** — paste text (e.g. the assignment's Lorem Ipsum) and pick
  any combination of the 26 English letters; frequencies render as a Chart.js
  bar chart (defaults to r/i/m/e/s, the assignment letters)
- **Web crawler** — paste a URL to fetch a page's text content and download it
  as TXT or Word (.docx); result persists in the session, with SSRF protection
  and GBK/UTF-8 encoding support

## Tech stack

| Layer | Choice |
| --- | --- |
| Backend | Django 5.2 LTS (Python 3.12) |
| Database | PostgreSQL 16 |
| Frontend | Bootstrap 5.3 + Chart.js 4 |
| Serving | Gunicorn + WhiteNoise |
| Deployment | Docker Compose (`web` + `db` services) |

## Quick start

```bash
cp .env.example .env      # fill in SECRET_KEY and POSTGRES_PASSWORD
docker compose up -d --build
```

The app listens on <http://localhost:8000/>. Create an admin with:

```bash
docker compose exec web python manage.py createsuperuser
```

## URLs

| Path | View | Access |
| --- | --- | --- |
| `/` | `public.views.article_list` | public — news feed |
| `/articles/<pk>/` | `public.views.article_detail` | public |
| `/analytics/` | `analytics.views.home` | public — letter frequency chart |
| `/crawler/` | `crawler.views.home` | public — web crawler + downloads |
| `/cms/articles/` | `articles.views.cms_article_list` | logged-in writers/admins |
| `/accounts/` | register / login / logout | public |
| `/admin/` | Django admin | admin role only |

## Project structure

```
config/            project settings and root URLs
apps/
  accounts/        custom User, register/login/logout
  articles/        Article model + CMS CRUD
  public/          published-article news feed
  analytics/       letter frequency counting + chart
  crawler/         web crawler (fetch text, TXT/DOCX download)
templates/         templates per module (base.html as the layout)
static/            bootstrap, chart.js, app.css
docs/              practice-command reference
```

## Tests

```bash
docker compose exec web python manage.py test
```

All network calls in the crawler tests are mocked, so the suite runs offline.

## Deployment

Local `compose.yaml` builds the image from source. For the VM, build locally,
push to a registry, and run `compose.public.yaml` on the server:

```bash
# local
docker build -t <user>/dev-web .
docker push <user>/dev-web

# VM (compose.public.yaml + .env only, no source code needed)
docker compose -f compose.public.yaml pull
docker compose -f compose.public.yaml up -d
```

See 项目计划书.md (project plan) and docs/ for the full workflow.
