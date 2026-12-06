# TriNova Institute

Domain: **www.trinovainstitute.com**

**Transform People. Transform Institutions. Transform Nations.**

Website and registration system where organisations sign up and book seats on TriNova programmes. There are no prices on the site.

## Run
```bash
pip install -r requirements.txt
python run.py          # http://localhost:8900
```
On first start an admin account is created and its password is written to `admin_credentials.txt`. To choose your own, set `TRINOVA_ADMIN_EMAIL` and `TRINOVA_ADMIN_PASSWORD` before the first start.

## Pages
| URL | Purpose |
|---|---|
| `/` | Home: three spheres, programmes, how registration works, upcoming cohorts |
| `/programmes`, `/programmes/<slug>` | Catalogue and detail pages with live seat availability |
| `/register` | Four-step organisation sign-up and first booking; signed-in organisations go straight to booking |
| `/login`, `/portal` | Organisation portal: registrations, participants (with paste from a spreadsheet), cancellation, profile, password |
| `/admin` | Confirm or cancel registrations, assign cohorts, leave notes, manage cohorts, organisations (password reset), enquiries, CSV exports |
| `/about`, `/contact`, `/insights/human-capital` | Content pages and the enquiry form |

## Rules the system enforces
- Cohort capacity: a booking that would exceed the seats left is refused. Cancelled bookings release their seats.
- Programme cohort limits: up to 50, 30 or 15 participants for Tiers 1–3.
- Each organisation can only see its own registrations.
- Rate limits on sign-in, sign-up and enquiries, plus a hidden spam-trap field on the enquiry form.

## Settings
| Env var | Default | Purpose |
|---|---|---|
| `PORT` | 8900 | HTTP port |
| `TRINOVA_DB` | `./trinova.db` | SQLite file |
| `SITE_URL` | `http://localhost:8900` | Links used in emails; set to `https://www.trinovainstitute.com` in production |
| `TRINOVA_SECURE_COOKIE` | 0 | Set to 1 behind HTTPS |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `MAIL_FROM` | not set | Real email. When unset, emails are written to `outbox.log` |
| `ADMIN_NOTIFY_EMAIL` | not set | Where new registrations and enquiries are emailed |

## Edit content
- Programme text, modules and outcomes: `app/seed.py`. Changes are applied on the next restart.
- Cohort dates: manage them in `/admin` (the seed is used only once, on an empty database).

## Tests
```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests
python tests/ui_walk.py http://localhost:8900 <admin-password>   # Playwright walkthrough, screenshots in tests/shots/
```
