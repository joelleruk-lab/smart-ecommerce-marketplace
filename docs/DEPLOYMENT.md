# Deployment on cPanel with Passenger and MySQL

The application runs under Phusion Passenger using `passenger_wsgi.py`.
SQLite remains the local default; cPanel uses MySQL or MariaDB. Ask the host to
confirm that its Python/Passenger setup supports the project's Python and
Django versions, MySQL 8.4+ or MariaDB 10.11+ (required by the installed Django
version), `utf8mb4`, stored
generated columns, and installation of `mysqlclient` (C compiler, MySQL or
MariaDB development headers and `pkg-config`). These are hosting prerequisites,
not things this repository can provision.

## 1. Prepare cPanel

1. Enable HTTPS for the domain. Create a Python application in **Setup Python
   App** (or the equivalent Passenger interface). Point its application root
   at the directory containing `manage.py` and `passenger_wsgi.py`, outside
   the public document root. Select a compatible Python version and configure
   `passenger_wsgi.py` as the startup file and `application` as the callable if
   your host requests these settings.
2. Upload the project without local virtual environments, databases, `.env`
   files or secrets. Use the virtual environment created by cPanel and install
   the dependencies:

   ```bash
   /path/to/cpanel/virtualenv/bin/python -m pip install -r requirements.txt
   ```

   If `mysqlclient` fails to build, ask the host to install the prerequisites
   above or provide a compatible prebuilt package. Do not silently switch to
   SQLite.
3. In **MySQL Databases**, create the database and user, associate the user
   with the database, and grant the required privileges for migrations and
   normal application operations. The intended database name and user are
   both `destin_jojo`; verify the actual cPanel-prefixed names and database
   host with your provider. Use the password provisioned privately in cPanel.
   Ensure the database uses `utf8mb4`.
   Django's time-zone-aware MySQL reports also require populated MySQL time
   zone tables. Ask the host to verify that
   `SELECT CONVERT_TZ('2026-01-01 00:00:00', 'UTC', 'Africa/Kampala')`
   returns a non-NULL value, and enable strict SQL mode.

## 2. Configure the application environment

In the cPanel Python application's environment-variable interface, set:

| Variable | Value |
|---|---|
| `DB_ENGINE` | `mysql` |
| `DB_NAME` | Defaults to `destin_jojo`; override with the actual cPanel database name |
| `DB_USER` | Defaults to `destin_jojo`; override with the actual cPanel database user |
| `DB_PASSWORD` | Database password, entered privately |
| `DB_HOST` | Host-provided hostname; `localhost` only if applicable |
| `DB_PORT` | Host-provided port; default `3306` |
| `DJANGO_SECRET_KEY` | A new, long random secret |
| `DJANGO_DEBUG` | `False` |
| `DJANGO_ALLOWED_HOSTS` | Actual domain names, comma-separated, without schemes |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | HTTPS origins, e.g. `https://market.example.com` |
| `MOCK_GATEWAY_SECRET` | A separate random secret |
| `DJANGO_MEDIA_ROOT` | Persistent writable directory outside the public document root |

Leave `DATABASE_URL` unset or empty for MySQL. `DATABASE_URL` and `DB_ENGINE`
cannot both be set. The password must always be supplied, and explicitly empty
database names or users are rejected. `DB_CONN_MAX_AGE` defaults to 60 seconds. PostgreSQL URLs
remain supported through `DATABASE_URL`, and `SQLITE_PATH` can configure local
SQLite. `.env.example` is a reference only: Django does **not** automatically
load `.env` files.

Set `DJANGO_BEHIND_PROXY=False` if the host does not provide and sanitize
forwarded host headers. The default HTTPS proxy header is
`X-Forwarded-Proto`; confirm the proxy configuration with the host. Do not
trust client-supplied forwarding headers. Keep HTTPS redirects and secure
cookies enabled and configure HSTS only after HTTPS is working.

Passenger environment variables do not necessarily apply to SSH/Terminal
sessions. Before running management commands, set the same values in that
shell, including the secrets, without writing them to source control or shell
history. For example, enter each secret at a prompt:

```bash
read -rs -p 'Database password: ' DB_PASSWORD; echo; export DB_PASSWORD
read -rs -p 'Django secret key: ' DJANGO_SECRET_KEY; echo; export DJANGO_SECRET_KEY
read -rs -p 'Webhook secret: ' MOCK_GATEWAY_SECRET; echo; export MOCK_GATEWAY_SECRET
export DB_ENGINE=mysql DB_NAME=destin_jojo DB_USER=destin_jojo
export DB_HOST=localhost DB_PORT=3306 DJANGO_DEBUG=False
export DJANGO_ALLOWED_HOSTS=market.example.com
export DJANGO_CSRF_TRUSTED_ORIGINS=https://market.example.com
export DJANGO_MEDIA_ROOT=/path/to/private/persistent-media
```

Replace the example host, domain and paths with the actual values. Also set any
other variables configured in cPanel in the shell before running commands.
Do not paste real passwords into documentation, command history or a
`DATABASE_URL`. Because the database password was shared in chat, rotate it
before deploying and use the new password in cPanel and the terminal.

## 3. Migrate and start

In the application root, using the cPanel virtual environment and the same
environment as Passenger:

```bash
/path/to/cpanel/virtualenv/bin/python manage.py migrate --noinput
/path/to/cpanel/virtualenv/bin/python manage.py collectstatic --noinput
/path/to/cpanel/virtualenv/bin/python manage.py check --deploy
/path/to/cpanel/virtualenv/bin/python manage.py createsuperuser
```

Restart the application from cPanel. WhiteNoise serves collected static files
through Django. Uploads are stored in `DJANGO_MEDIA_ROOT` and served by Django;
the application must have write access. Back up the database and media directory
regularly. Re-run migrations and `collectstatic` and restart after updates.

## 4. Optional demonstration data

On a **disposable, non-public test database only**, after migrations and before
`collectstatic`:

```bash
/path/to/cpanel/virtualenv/bin/python manage.py seeddemodata
/path/to/cpanel/virtualenv/bin/python manage.py seed_photo_demo
/path/to/cpanel/virtualenv/bin/python manage.py collectstatic --noinput
```

This is an alias of `seed_demo`. It skips seeding when products exist. It creates
publicly documented demo passwords, fake orders and a demo administrator; do
not use it for a live marketplace. `--reset` deletes marketplace data and
non-superusers; `--force` modifies existing data and can promote an existing
`admin` account. Neither is safe on a real database. Create a separate private
superuser instead.

The optional `seed_photo_demo` command adds 10 photo-backed products after the
base seed. It requires the demo sellers and categories, outbound HTTPS access
to Wikimedia Commons, and write access to `web/images/demo-photos/`. Downloaded
photos are not tracked by Git. Existing photos are reused and existing product
names are skipped without modification. If a download fails, retry the
command; no products are created until all photos are available. Run
`collectstatic` after adding photos, then restart Passenger. Photo sources and
licenses are listed in the [README](../README.md#seed-data).

## 5. Verify and troubleshoot

Visit `https://YOUR-DOMAIN/healthz`; the response should report
`"database": true` and `"debug": false`. Check the storefront, static files,
login, image upload and a complete checkout on a test account. Inspect cPanel
and Passenger logs if startup fails. Check the hostname/origin settings for
`DisallowedHost` or CSRF errors, and re-run `collectstatic` for missing static
files.

MySQL/MariaDB do not support Django's conditional unique constraints. Migration
`0003` replaces the two affected constraints with unique stored generated
columns to preserve the one-primary-image and one-active-dispute invariants.
Back up existing databases before migrating; existing duplicate rows must be
resolved first. Confirm the hosting server supports these columns and verify
the migration against the actual host's database version before launch.

The payment gateway is a **mock**, and the default email backend writes to the
console. Configure suitable payment and email services before accepting real
transactions; see [PAYMENTS.md](PAYMENTS.md).
