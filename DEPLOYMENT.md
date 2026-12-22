# Deployment

Maintained by [Ankit kumar](https://github.com/Ankitkumar1141) for EvalTrellis. Original text by Mohammad Adnan.

## Status

| Setup | Status |
|---|---|
| Windows 11, Python 3.11 | Tested, including a clean install from `requirements.txt` |
| Docker | The image built and started on GitHub on 12 December 2026. The app has not been used for real work in it |
| GitHub Actions | First run on 12 December 2026: 475 tests passed, 3 expected failures and 1 failure. On phones, the Playground page was 5 pixels too wide with Linux fonts. A fix followed; see the Actions tab for the latest result |
| Linux | The automatic tests run on it. Not tested as a server |
| Public server, HTTPS proxy | Not tested |
| Password reset emails | Tested with a local mail server, including encrypted connections. **Not tested with a real email provider** |

## Run on one machine

Follow the quick start in [README.md](README.md). The server listens on `127.0.0.1` only. Use `serve --port 8080` for another port.

For unattended setup, set `EVALTRELLIS_ADMIN_PASSWORD` for the `create-admin` command and remove it afterwards.

## Password reset emails

"Forgot password?" works once the server can send email. Until then it says that resets are unavailable. Add these to `.env` and restart:

```
EVALTRELLIS_PUBLIC_URL=https://evaltrellis.example.com
EVALTRELLIS_SMTP_HOST=smtp.example.com
EVALTRELLIS_SMTP_FROM=EvalTrellis <no-reply@example.com>
EVALTRELLIS_SMTP_USERNAME=...
EVALTRELLIS_SMTP_PASSWORD=...
```

The default is port 587 with STARTTLS. For port 465, also set `EVALTRELLIS_SMTP_SECURITY=tls` and `EVALTRELLIS_SMTP_PORT=465`. **Settings, People** shows whether anything is missing. It cannot tell whether your provider accepts the messages, so request a reset for your own account once.

Without email, an administrator can set a password on the server:

```powershell
.venv\Scripts\python -m evaltrellis reset-password --email person@example.com
```

## Docker

```powershell
docker compose up --build --detach --wait
```

```powershell
docker compose exec evaltrellis python -m evaltrellis create-admin
```

The image holds the models, runs as an ordinary user with a read-only file system, and keeps its data in the `evaltrellis-data` volume. The health check calls `/readyz`.

## Accounts

Open the app on the same computer and choose **Create account**. The first account is the administrator. Over a network, in Docker or behind a proxy, use `create-admin` instead.

After that, people can ask for an account on the sign-in page. Approve or decline them in **Settings, People**, then give them access to a project. To turn requests off, set `EVALTRELLIS_ALLOW_SIGNUP=false`.

## Before you share it on a network

1. Put an HTTPS reverse proxy such as Caddy or nginx in front. Do not expose port 8000.
2. Set `EVALTRELLIS_SECURE_COOKIES=true`.
3. Add your domain to `EVALTRELLIS_ALLOWED_HOSTS`. Keep `127.0.0.1`, which the health check uses.
4. Set `FORWARDED_ALLOW_IPS` to the proxy's address. Otherwise every visitor shares the proxy's sign-in limit.
5. Keep `.env` readable by the service account only.
6. Run one process. Do not add workers.
7. Turn off query string logging for `/reset-password` in the proxy, because reset links carry a token.
8. Schedule backups and test a restore.

## Backup and restore

This makes a consistent copy while the app is running. Use a new file name each time.

```powershell
.venv\Scripts\python -c "import sqlite3; sqlite3.connect('data/evaltrellis.db').execute('VACUUM INTO ?', ('evaltrellis-backup.db',))"
```

To restore, stop the app, delete `evaltrellis.db-wal` and `evaltrellis.db-shm` if they exist, and replace `data/evaltrellis.db` with the copy.

## Upgrade

Back up, update the code, run `pip install -r requirements.txt`, and start the app. Database migrations run at startup.

## Monitoring

- `/healthz`: the process answers.
- `/readyz`: the database answers and the models are installed. Returns 503 otherwise.
- Set `EVALTRELLIS_LOG_FORMAT=json` for log collection. Every response has an `X-Request-ID` that also appears in the log.

## Sizing

The demo's 24 responses take about 20 seconds to evaluate on an Intel Core i5-12450H laptop with 16 GB of memory, including startup. Longer answers and more passages take longer. Load testing has not been done.
