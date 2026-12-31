<div align="center">

# 🔐 Enterprise IAM Service

**Centralized Identity and Access Management API**<br>
Authentication, sessions, multi-application RBAC and audit logging in one async FastAPI service.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-13%2B-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![JWT](https://img.shields.io/badge/JWT-RS256-000000?logo=jsonwebtokens&logoColor=white)

</div>

---

## 📑 Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Quick start](#-quick-start)
- [Create the first administrator](#-create-the-first-administrator)
- [API reference](#-api-reference)
- [Usage example](#-usage-example)
- [Security model](#-security-model)
- [Audit logging](#-audit-logging)
- [Data model](#-data-model)
- [Configuration](#️-configuration)
- [Project structure](#-project-structure)
- [Troubleshooting](#-troubleshooting)
- [Known limitations](#-known-limitations)

## ✨ Features

| Area | What you get |
| --- | --- |
| 👤 **Accounts** | Registration, profile lookup, Argon2 password hashing |
| 🎟️ **Tokens** | Short-lived RS256 access tokens and rotating refresh tokens |
| 🖥️ **Sessions** | Server-side sessions with logout and logout from all devices |
| 🛡️ **Protection** | Account lockout, Redis-backed login rate limiting, refresh token reuse detection |
| 🧩 **RBAC** | Roles and permissions scoped per application |
| 📜 **Audit** | Searchable audit trail with request ID, IP address and user agent |
| 💓 **Operations** | Health endpoints and a scheduled database health check |

## 🏗 Architecture

```mermaid
flowchart LR
    Client([Client]) --> MW[Request ID middleware]
    MW --> API[API routers<br/>app/api/v1]
    API --> Guard[Auth and permission<br/>dependencies]
    API --> SVC[Services<br/>business logic]
    SVC --> REPO[Repositories<br/>data access]
    Guard --> REPO
    REPO --> DB[(PostgreSQL)]
    SVC --> RL[Rate limiter]
    RL --> REDIS[(Redis)]
```

**Stack:** FastAPI · Uvicorn · SQLAlchemy 2 (async) · asyncpg · Alembic · Pydantic · PyJWT · pwdlib (Argon2) · Redis · HTTPX

## 🚀 Quick start

### Prerequisites

- Python 3.10 or newer
- PostgreSQL 13 or newer
- Redis (local or hosted)

### 1. Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS or Linux, activate with `source .venv/bin/activate`.

### 2. Configure

Create a `.env` file in the project root:

```dotenv
APP_ENV=development
DATABASE_URL=postgresql+asyncpg://<user>:<password>@localhost:5432/<database>
REDIS_URL=redis://localhost:6379/0
```

> [!IMPORTANT]
> Never commit `.env` or the `keys/` folder. Both are listed in `.gitignore`.

### 3. Generate the signing keys

```powershell
python generate_keys.py
```

This writes a 3072-bit RSA key pair to `keys/`. It refuses to overwrite existing keys.

### 4. Apply database migrations

```powershell
alembic upgrade head
```

### 5. Run

```powershell
uvicorn app.main:app --reload
```

| URL | Purpose |
| --- | --- |
| <http://127.0.0.1:8000/docs> | Swagger UI |
| <http://127.0.0.1:8000/redoc> | ReDoc |
| <http://127.0.0.1:8000/health> | Liveness check |
| <http://127.0.0.1:8000/health/db> | Database check |

## 👑 Create the first administrator

The management endpoints require the `IAM` / `RBAC_MANAGE` permission, and audit logs require `IAM` / `AUDIT_READ`. A new database has neither, so set them up once.

1. Register a user through `POST /api/v1/auth/register`.
2. Run this SQL against your database, replacing `admin@example.com` with that user's email (in lowercase):

```sql
BEGIN;

INSERT INTO applications (id, code, name)
VALUES (gen_random_uuid(), 'IAM', 'Identity and Access Management');

INSERT INTO permissions (id, application_id, code, name)
SELECT gen_random_uuid(), a.id, p.code, p.name
FROM applications a
CROSS JOIN (VALUES
    ('RBAC_MANAGE', 'Manage RBAC'),
    ('AUDIT_READ', 'Read audit logs')
) AS p(code, name)
WHERE a.code = 'IAM';

INSERT INTO roles (id, application_id, code, name)
SELECT gen_random_uuid(), id, 'IAM_ADMIN', 'IAM Administrator'
FROM applications
WHERE code = 'IAM';

INSERT INTO role_permissions (id, role_id, permission_id, application_id)
SELECT gen_random_uuid(), r.id, p.id, r.application_id
FROM roles r
JOIN applications a ON a.id = r.application_id
JOIN permissions p ON p.application_id = a.id
WHERE a.code = 'IAM' AND r.code = 'IAM_ADMIN';

INSERT INTO user_roles (id, user_id, role_id)
SELECT gen_random_uuid(), u.id, r.id
FROM users u
JOIN applications a ON a.code = 'IAM'
JOIN roles r ON r.application_id = a.id AND r.code = 'IAM_ADMIN'
WHERE u.email = 'admin@example.com';

COMMIT;
```

## 📡 API reference

🌐 Public · 🔑 Bearer token · 🛡️ `IAM/RBAC_MANAGE` · 🔍 `IAM/AUDIT_READ`

### Authentication and users

| Method | Endpoint | Access | Description |
| --- | --- | :---: | --- |
| `POST` | `/api/v1/auth/register` | 🌐 | Create an account |
| `POST` | `/api/v1/auth/login` | 🌐 | Get access and refresh tokens |
| `POST` | `/api/v1/auth/refresh` | 🌐 | Rotate the refresh token (token in the body) |
| `POST` | `/api/v1/auth/logout` | 🔑 | Revoke the current session |
| `POST` | `/api/v1/auth/logout-all` | 🔑 | Revoke all of your sessions |
| `GET` | `/api/v1/users/me` | 🔑 | Get your profile |

### Applications, roles and permissions

| Method | Endpoint | Access | Description |
| --- | --- | :---: | --- |
| `POST` | `/api/v1/applications` | 🛡️ | Create an application |
| `GET` | `/api/v1/applications` | 🛡️ | List applications |
| `GET` | `/api/v1/applications/{application_id}` | 🛡️ | Get an application |
| `POST` | `/api/v1/roles` | 🛡️ | Create a role |
| `GET` | `/api/v1/roles?application_id=` | 🛡️ | List an application's roles |
| `GET` | `/api/v1/roles/{role_id}` | 🛡️ | Get a role |
| `POST` | `/api/v1/permissions` | 🛡️ | Create a permission |
| `GET` | `/api/v1/permissions?application_id=` | 🛡️ | List an application's permissions |
| `GET` | `/api/v1/permissions/{permission_id}` | 🛡️ | Get a permission |
| `POST` | `/api/v1/roles/{role_id}/permissions` | 🛡️ | Assign a permission to a role |
| `POST` | `/api/v1/users/{user_id}/roles` | 🛡️ | Assign a role to a user |

List endpoints accept `offset` (default `0`) and `limit` (default `20`, maximum `100`).

### Audit and health

| Method | Endpoint | Access | Description |
| --- | --- | :---: | --- |
| `GET` | `/api/v1/audit/logs` | 🔍 | Search audit logs |
| `GET` | `/` | 🌐 | Service information |
| `GET` | `/health` | 🌐 | Liveness check |
| `GET` | `/health/db` | 🌐 | Database connectivity |

Audit filters: `actor_user_id`, `target_user_id`, `event_type`, `application_code`, `offset`, `limit` (default `50`, maximum `100`).

## 🧪 Usage example

PowerShell, with the server running locally:

```powershell
$base = "http://127.0.0.1:8000/api/v1"

# Register
$user = @{
    first_name = "Ada"
    last_name  = "Lovelace"
    email      = "ada@example.com"
    password   = "<choose-a-password>"
} | ConvertTo-Json
Invoke-RestMethod "$base/auth/register" -Method Post -ContentType "application/json" -Body $user

# Log in
$login = @{ email = "ada@example.com"; password = "<choose-a-password>" } | ConvertTo-Json
$tokens = Invoke-RestMethod "$base/auth/login" -Method Post -ContentType "application/json" -Body $login

# Call a protected endpoint
$headers = @{ Authorization = "Bearer $($tokens.access_token)" }
Invoke-RestMethod "$base/users/me" -Headers $headers

# Rotate tokens (keep the new refresh token; the old one is now spent)
$body = @{ refresh_token = $tokens.refresh_token } | ConvertTo-Json
$tokens = Invoke-RestMethod "$base/auth/refresh" -Method Post -ContentType "application/json" -Body $body
```

A successful login returns:

```json
{
  "access_token": "<jwt>",
  "refresh_token": "<opaque-token>",
  "token_type": "bearer",
  "expires_in": 900
}
```

## 🔒 Security model

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant A as IAM API
    participant R as Redis
    participant D as PostgreSQL

    C->>A: POST /auth/login
    A->>R: Check IP and email limits
    A->>D: Verify password, create session
    A-->>C: Access token + refresh token

    C->>A: Request with access token
    A->>D: Confirm user and session are still valid
    A-->>C: Response

    C->>A: POST /auth/refresh
    A->>D: Spend old token, issue a new one
    A-->>C: New token pair

    C->>A: Reuses a spent refresh token
    A->>D: Revoke the whole session
    A-->>C: 401 Unauthorized
```

- **Passwords** are hashed with Argon2 and never stored in plain text.
- **Access tokens** are RS256 JWTs (15 minutes by default) with `sub`, `sid`, `iss`, `aud`, `iat`, `nbf`, `exp`, `jti` and `token_type` claims.
- **Revocation is immediate:** every authenticated request checks the session in the database.
- **Refresh tokens** are random, stored only as SHA-256 hashes, single-use, and expire with their session (7 days by default).
- **Lockout:** 5 failed logins lock an account for 15 minutes. While locked, its existing tokens are rejected too.
- **Rate limits** per 60 seconds: 10 login attempts per IP and 5 per email. Exceeding either returns `429`.
- **Fail closed:** if Redis is unavailable, login returns `503`.
- **Permission checks** require an active application, role and permission.
- Every response carries an `X-Request-ID` header for tracing.

To protect your own endpoint:

```python
from fastapi import APIRouter, Depends

from app.core.authorization import require_permission

router = APIRouter()


@router.get(
    "/reports",
    dependencies=[Depends(require_permission("BILLING", "REPORT_READ"))],
)
async def list_reports():
    return []
```

## 📜 Audit logging

| Event | Recorded when |
| --- | --- |
| `LOGIN_SUCCESS` | A user logs in |
| `LOGIN_FAILED` | A wrong password is entered for an active, unlocked account |
| `TOKEN_REFRESHED` | Tokens are rotated |
| `REFRESH_TOKEN_REUSE` | A spent refresh token is presented again |
| `LOGOUT` | A user logs out of the current session |
| `ROLE_ASSIGNED` | A role is assigned to a user |
| `PERMISSION_ASSIGNED` | A permission is assigned to a role |

## 🗃 Data model

```mermaid
erDiagram
    USERS ||--o{ USER_SESSIONS : has
    USER_SESSIONS ||--o{ REFRESH_TOKENS : issues
    USERS ||--o{ USER_ROLES : receives
    ROLES ||--o{ USER_ROLES : "assigned via"
    APPLICATIONS ||--o{ ROLES : owns
    APPLICATIONS ||--o{ PERMISSIONS : owns
    ROLES ||--o{ ROLE_PERMISSIONS : grants
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : "granted via"
    AUDIT_LOGS {
        uuid id PK
        uuid actor_user_id
        uuid target_user_id
        uuid session_id
        string event_type
        string status
        jsonb metadata
    }
```

Composite foreign keys ensure a role can only hold permissions from its own application. `audit_logs` has no foreign keys.

After changing a model:

```powershell
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Review each generated migration before applying it.

## ⚙️ Configuration

Settings are read from environment variables or `.env`. See [`app/core/config.py`](app/core/config.py).

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | *required* | Async PostgreSQL URL (`postgresql+asyncpg://…`) |
| `REDIS_URL` | *set explicitly* | Redis connection URL |
| `APP_NAME` | `Enterprise IAM Service` | Application name |
| `APP_ENV` | `development` | `development` also logs all SQL statements |
| `JWT_ALGORITHM` | `RS256` | Signing algorithm |
| `JWT_ISSUER` | `enterprise-iam-service` | Token issuer |
| `JWT_AUDIENCE` | `enterprise-iam-api` | Token audience |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access token lifetime |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Session and refresh token lifetime |
| `JWT_PRIVATE_KEY_PATH` | `keys/private.pem` | Private signing key |
| `JWT_PUBLIC_KEY_PATH` | `keys/public.pem` | Public verification key |
| `MAX_FAILED_LOGIN_ATTEMPTS` | `5` | Failures before lockout |
| `ACCOUNT_LOCK_MINUTES` | `15` | Lockout duration |
| `LOGIN_IP_RATE_LIMIT` | `10` | Login attempts per IP per window |
| `LOGIN_EMAIL_RATE_LIMIT` | `5` | Login attempts per email per window |
| `LOGIN_RATE_WINDOW_SECONDS` | `60` | Rate limit window |
| `HEALTH_CHECK_SCHEDULER_ENABLED` | `true` | Run the scheduled database check |
| `HEALTH_DB_URL` | `http://127.0.0.1:8000/health/db` | URL the scheduler calls; match your port |
| `HEALTH_CHECK_INTERVAL_MINUTES` | `10` | Check interval |
| `HEALTH_CHECK_TIMEOUT_SECONDS` | `10` | Check timeout |

## 📂 Project structure

```text
enterprise-iam-service/
├── app/
│   ├── main.py            # App setup, middleware, health endpoints
│   ├── api/v1/            # HTTP routers
│   ├── core/              # Config, security, auth dependencies, scheduler
│   ├── db/                # Engine, session and declarative base
│   ├── models/            # SQLAlchemy models
│   ├── repositories/      # Database queries
│   ├── schemas/           # Pydantic request and response models
│   └── services/          # Business logic
├── alembic/               # Database migrations
├── alembic.ini
├── generate_keys.py       # RSA key pair generator
└── requirements.txt
```

## 🩺 Troubleshooting

| Symptom | Check |
| --- | --- |
| Startup fails with a `DATABASE_URL` validation error | `.env` exists in the project root and sets `DATABASE_URL` |
| `FileNotFoundError` for a `.pem` file | Run `python generate_keys.py` and start the server from the project root |
| Login returns `503` | Redis is reachable at `REDIS_URL` |
| Login returns `401` with the right password | The account may be inactive or temporarily locked |
| Management endpoints return `403` | [Create the first administrator](#-create-the-first-administrator) |

## 🚧 Known limitations

- No endpoints to update or delete applications, roles or permissions, or to revoke assignments.
- No email verification or password reset flow yet (`is_verified` stays `false`).
- Registration is not rate limited.
- Registration, account lockout and logout-all are not yet audited.
- Audit events do not yet set `application_code`, so filtering by it returns no results.
- SQLAlchemy warns about overlapping `role_permissions` relationships.
- `pytest` is listed as a dependency, but there are no tests yet.
