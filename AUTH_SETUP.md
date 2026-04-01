## EduLeap Auth Setup

EduLeap now supports:

- Email/password login with database-backed users
- Email OTP verification for sign-up
- Email OTP verification for password reset
- Optional OAuth login with Google and Microsoft

### Local development

Run:

```powershell
python app.py
```

By default, OTP delivery runs in `preview` mode locally. The OTP is returned to the frontend so the flow can be tested without SMTP.

### Real email OTP

Set these environment variables to send OTP codes to real inboxes:

```text
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=your-email@gmail.com
SMTP_FROM_NAME=EduLeap
EDULEAP_EMAIL_DELIVERY_MODE=smtp
```

### Google OAuth

```text
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

Authorized redirect URI:

```text
http://127.0.0.1:5000/api/auth/oauth/google/callback
```

### Microsoft OAuth

```text
MICROSOFT_CLIENT_ID=your-microsoft-client-id
MICROSOFT_CLIENT_SECRET=your-microsoft-client-secret
```

Authorized redirect URI:

```text
http://127.0.0.1:5000/api/auth/oauth/microsoft/callback
```

### Cross-domain frontend deployments

If the frontend and backend are on different domains, also set:

```text
EDULEAP_FRONTEND_URL=https://your-frontend-domain.example
SESSION_COOKIE_SAMESITE=None
SESSION_COOKIE_SECURE=true
```
