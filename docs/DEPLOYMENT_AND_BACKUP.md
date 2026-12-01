# Production Deployment, Security Hardening & Backup Runbook

## 1. Environment Variables (`backend/.env`)
Copy [backend/.env.example](../backend/.env.example) to `backend/.env` and set strong production secrets:
- `SECRET_KEY`: Generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"` (production settings refuse to boot with a `django-insecure-` key).
- `DEBUG=False` and `DJANGO_SETTINGS_MODULE=internship_backend.settings_production`.
- `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS`: Explicitly list only your production domain(s).
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST=db`, `DB_PORT=5432`.
- `CELERY_BROKER_URL=redis://redis:6379/0`, `PORTAL_TIMEZONE=Asia/Kolkata`.
- SMTP credentials (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`).
- Attendance flags (`ATTENDANCE_ENABLED_ROLES=HR,MENTOR,INTERN,ADMIN`, `ATTENDANCE_ALLOW_MULTIPLE_SESSIONS_PER_DAY=true`).

---

## 2. Launching with Docker Compose
```bash
docker compose up -d --build
docker compose exec web python manage.py seed_data   # optional initial bootstrap
docker compose ps
```
Services started by [docker-compose.yml](../docker-compose.yml):
1. `db` — PostgreSQL 16 with persistent `postgres_data` volume & healthcheck.
2. `redis` — Redis 7 with AOF persistence & healthcheck.
3. `web` — Django 5 + Gunicorn (3 workers, non-root `appuser`), auto-runs migrations & `collectstatic`.
4. `celery_worker` — Asynchronous task worker.
5. `celery_beat` — Daily `09:00 AM` (`Asia/Kolkata`) deadline reminders + `23:55` forgotten attendance punch-out sweep.
6. `frontend` — Nginx 1.27 serving the built React SPA, reverse-proxying `/api/` to `web:8000`, enforcing security headers, and blocking direct `/media/` access to private directories (`403`).

---

## 3. Security Hardening Summary
- **Private File Storage (Rule 10)**: Nginx blocks `/media/(certificates|project_submissions|project_instructions|project_datasets)/` with `403`, and Django serves private files exclusively via authenticated RBAC endpoints (`/api/certificates/<id>/download/`, `/api/projects/<id>/instruction-pdf/`, `/api/projects/<id>/dataset/`, `/api/submissions/<id>/download/`) with `X-Content-Type-Options: nosniff`.
- **Upload Validation**: PDF magic-header (`%PDF`) verification on instruction PDFs, 25 MB size cap, executable/script extension blocklist (`.exe`, `.js`, `.html`, `.php`, `.sh`, `.bat`, `.ps1`), and unsafe `<script>` SVG rejection.
- **Transport & Cookie Security**: `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS=31536000`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `X_FRAME_OPTIONS=DENY`.
- **Rate Limiting & Password Hygiene**: 5 failed login attempts / 5-minute lockout (`429 Too Many Requests`), PBKDF2 password hashing, mandatory first-login password change.

---

## 4. Database & Private Media Backup / Restore

### Daily Automated Backup (Cron on Host)
```bash
#!/usr/bin/env bash
set -euo pipefail
STAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR=/var/backups/internship_portal
mkdir -p "$BACKUP_DIR"

# 1. PostgreSQL logical dump (compressed custom format)
docker compose exec -T db pg_dump -U "${DB_USER:-portal_user}" -Fc "${DB_NAME:-internship_portal}" \
  > "$BACKUP_DIR/pg_${STAMP}.dump"

# 2. Private media archive (certificates, submissions, project instructions & datasets)
docker run --rm -v intern_private_media:/data -v "$BACKUP_DIR":/backup alpine \
  tar czf "/backup/media_${STAMP}.tar.gz" -C /data .

# 3. Retention: keep 14 daily + 4 weekly backups
find "$BACKUP_DIR" -type f -mtime +30 -delete
```

### Point-in-Time Restore Procedure
```bash
# 1. Stop application workers to prevent writes during restore
docker compose stop web celery_worker celery_beat

# 2. Restore PostgreSQL database
cat /var/backups/internship_portal/pg_<STAMP>.dump | \
  docker compose exec -T db pg_restore -U "${DB_USER:-portal_user}" -d "${DB_NAME:-internship_portal}" --clean --if-exists

# 3. Restore private media volume
docker run --rm -v intern_private_media:/data -v /var/backups/internship_portal:/backup alpine \
  sh -c "rm -rf /data/* && tar xzf /backup/media_<STAMP>.tar.gz -C /data"

# 4. Restart services and verify health
docker compose start web celery_worker celery_beat
curl -fsS http://localhost/api/public/website-config/
```
