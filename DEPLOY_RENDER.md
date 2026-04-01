## Render Deploy Guide

This project is now prepared to deploy as a single Flask web service on Render.

### What this setup does

- Serves the frontend from Flask
- Stores the SQLite database on a mounted Render disk
- Generates a production secret key automatically
- Leaves SMTP and OAuth secrets empty until you add them

### One-service deployment

1. Push this repo to GitHub.
2. In Render, create a new Blueprint deploy from the repo.
3. Render will read `render.yaml`.
4. After the first deploy, open the service URL and test:
   - `/health`
   - signup/login
   - course progress
   - settings update

### Important note about persistence

User accounts and progress are stored in SQLite. On Render, that only stays persistent because the blueprint mounts a disk at `/var/data` and points `EDULEAP_DB_PATH` there.

### Optional production setup

Add these only when you need them:

- SMTP settings for real OTP emails
- Google OAuth client ID/secret
- Microsoft OAuth client ID/secret

### Separate frontend deployment

If you later host the frontend on a different domain:

- set `EDULEAP_FRONTEND_URL`
- set `CORS_ALLOWED_ORIGINS`
- change `SESSION_COOKIE_SAMESITE=None`
- change `SESSION_COOKIE_SECURE=true`
