# 🔐 Tanba Face Recognition

**Biometric Access Control & Workforce Time-Tracking Backend — powered by real-time facial recognition with vector similarity search.**

---

## 🎯 Speciality

Tanba Face Recognition is a **production-grade backend service** for biometric access control systems (ACS/СКУД). It solves a critical enterprise problem: **automated, contactless employee check-in/check-out** using facial recognition instead of RFID cards, fingerprint scanners, or manual sign-in.

**Core capabilities:**
- **Employee Registration** — upload a photo, extract a 512-dimensional face embedding via InsightFace, store it in PostgreSQL with pgvector.
- **Real-time Face Matching** — receive a live frame from a terminal/turnstile device, compute its embedding, and perform a cosine-distance search against all registered employees within an organization — all in a single SQL query.
- **Automatic Entry/Exit Tracking** — toggle `at_work` status and log `ENTRY`/`EXIT` events with timestamped photo evidence stored in S3.
- **Monthly Reporting & Export** — generate attendance reports per organization, exportable to spreadsheets.
- **Multi-tenant Architecture** — full data isolation per organization with JWT-protected API access.

---

## 🛠️ Tech Stack

| Category | Technology | Purpose |
|---|---|---|
| **Language** | Python 3.12 | Core runtime |
| **Framework** | FastAPI + Uvicorn | Async REST API server |
| **ORM** | SQLModel (SQLAlchemy + Pydantic) | Type-safe DB models & validation |
| **Database** | PostgreSQL 17 + pgvector 0.8 | Relational storage + vector similarity search |
| **Face Recognition** | InsightFace + OpenCV | Face detection & 512-dim embedding extraction |
| **Object Storage** | MinIO (S3-compatible) | Employee photos & activity snapshots |
| **Caching** | Redis 7 | Session/token caching |
| **Auth** | JWT (PyJWT) + bcrypt | Access & refresh token authentication |
| **Observability** | Prometheus + Loki | Metrics instrumentation + centralized logging |
| **Migrations** | Alembic | Database schema versioning |
| **CI/CD** | GitLab CI | Linting (Ruff) + Docker image builds |
| **Containerization** | Docker + Docker Compose | Single-command deployment |

---

## 🏗️ Architecture

The project follows a **Modular Layered Architecture** with strict separation of concerns:

```
Router (Controller) → Service (Business Logic) → Repository (Data Access)
```

Each domain module (`user`, `device`, `organization`, `auth`, `user_activity`, `reports`) is self-contained with its own `_router.py`, `_service.py`, and `_repository.py`.

```mermaid
graph TB
    subgraph Client["📱 Client Devices"]
        MOBILE[Mobile Terminal]
        WEB[Web Dashboard]
    end

    subgraph API["🌐 FastAPI Backend :8000"]
        ROUTER[API Router /api/v1]
        AUTH[Auth Module<br/>JWT + Captcha]
        ORG[Organization Module]
        USER[User Module<br/>+ Face Recognition]
        DEVICE[Device Module]
        ACTIVITY[UserActivity Module<br/>Entry/Exit Tracking]
        REPORT[Reports Module<br/>Monthly Export]
    end

    subgraph Services["⚙️ Core Services"]
        FACE[InsightFace Service<br/>512-dim Embedding]
        S3[MinIO Service<br/>Photo Upload]
        SEC[Security<br/>JWT + bcrypt]
    end

    subgraph Data["💾 Data Layer"]
        PG[(PostgreSQL 17<br/>+ pgvector)]
        MINIO[(MinIO S3<br/>Object Storage)]
        REDIS[(Redis 7<br/>Cache)]
    end

    MOBILE --> ROUTER
    WEB --> ROUTER
    ROUTER --> AUTH
    ROUTER --> ORG
    ROUTER --> USER
    ROUTER --> DEVICE
    ROUTER --> ACTIVITY
    ROUTER --> REPORT

    USER --> FACE
    USER --> S3
    ACTIVITY --> S3
    AUTH --> SEC

    ORG --> PG
    USER --> PG
    DEVICE --> PG
    ACTIVITY --> PG
    REPORT --> PG
    S3 --> MINIO
    AUTH --> REDIS
```

### Face Recognition Flow

```mermaid
sequenceDiagram
    participant D as Device/Terminal
    participant API as FastAPI
    participant IF as InsightFace
    participant PG as PostgreSQL + pgvector
    participant S3 as MinIO

    D->>API: POST /recognize (image)
    API->>S3: Upload snapshot
    API->>IF: Extract face embedding (512-dim)
    IF-->>API: float[512]
    API->>PG: SELECT ... ORDER BY cosine_distance(embedding) LIMIT 5
    PG-->>API: Matched user(s) where distance ≤ 0.6
    API->>PG: UPDATE user SET at_work = toggle
    API->>PG: INSERT user_activity (ENTRY/EXIT)
    API-->>D: UserWithAction {user, action: ENTRY|EXIT}
```

---

## 📁 Project Structure

```
face-recognition/
├── app/
│   ├── main.py                  # FastAPI app entry point, CORS, Prometheus
│   ├── models.py                # SQLModel ORM models (Organization, User, Device, etc.)
│   ├── schemas.py               # Pydantic request/response DTOs
│   ├── core/
│   │   ├── config.py            # Pydantic Settings (env vars)
│   │   ├── db.py                # SQLAlchemy engine setup
│   │   ├── logger.py            # Logging configuration (Loki integration)
│   │   ├── redis.py             # Redis client
│   │   ├── s3.py                # MinIO S3 client (upload/delete/bucket mgmt)
│   │   ├── security.py          # JWT create/decode, bcrypt hashing
│   │   └── messages.py          # Shared error/status messages
│   ├── services/
│   │   └── face_recognition.py  # InsightFace wrapper (embedding extraction + comparison)
│   ├── modules/
│   │   ├── auth/                # Sign-in, Sign-up, Captcha, Token Refresh
│   │   ├── organization/        # CRUD for organizations
│   │   ├── user/                # CRUD + face registration + recognition + QR validation
│   │   ├── device/              # CRUD for terminal/turnstile devices
│   │   ├── user_activity/       # Entry/Exit logging, monthly reports, export
│   │   └── reports/             # Report generation
│   └── alembic/                 # Database migrations
├── compose.yml                  # Docker Compose (DB, MinIO, Redis, Backend)
├── Dockerfile                   # Production image (Python 3.12-slim)
├── dev.Dockerfile               # Development image with hot-reload
├── requirements.txt             # Pinned Python dependencies
├── alembic.ini                  # Alembic migration config
├── ruff.toml                    # Ruff linter config
├── .gitlab-ci.yml               # CI: lint + build + push to registry
├── .env.example                 # Environment variable template
└── docs/                        # Deployment, Secrets, Nginx, Ionos, Mail guides
```

---

## 📡 API Reference

All endpoints are prefixed with **`/api/v1`**. Endpoints marked with 🔒 require a **Bearer JWT token**.

### Auth

| Method | Path | Description | Auth |
|---|---|---|---|
| `POST` | `/auth/sign-up` | Register a new organization account | ❌ |
| `POST` | `/auth/sign-in` | Authenticate and receive JWT tokens | ❌ |
| `POST` | `/auth/refresh` | Refresh an expired access token | 🔒 |
| `GET` | `/auth/me` | Get current authenticated organization | 🔒 |
| `GET` | `/auth/captcha` | Generate a CAPTCHA challenge | ❌ |

### Organization

| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/organization/` | List all organizations | ❌ |
| `GET` | `/organization/{id}` | Get organization by ID | ❌ |
| `POST` | `/organization/` | Create organization | ❌ |
| `PATCH` | `/organization/{id}` | Update organization | ❌ |
| `DELETE` | `/organization/{id}` | Delete organization | ❌ |

### User (Employee) 🔒

| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/organization/{org_id}/users/` | List all users in organization | 🔒 |
| `GET` | `/organization/{org_id}/users/{id}` | Get user by ID | 🔒 |
| `POST` | `/organization/{org_id}/users/` | Register user with photo (multipart) | 🔒 |
| `PATCH` | `/organization/{org_id}/users/{id}` | Update user info | 🔒 |
| `DELETE` | `/organization/{org_id}/users/{id}` | Delete user | 🔒 |
| `POST` | `/organization/{org_id}/users/recognize` | **Recognize face** → auto entry/exit | 🔒 |
| `POST` | `/organization/{org_id}/users/validate/{qr}` | Validate user by QR code | 🔒 |
| `POST` | `/organization/{org_id}/users/record-action/{id}` | Manually record entry/exit action | 🔒 |

### Device 🔒

| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/organization/{org_id}/device/` | List all devices | 🔒 |
| `GET` | `/organization/{org_id}/device/{id}` | Get device by ID | 🔒 |
| `GET` | `/organization/{org_id}/device/by-device-id/{device_id}` | Lookup by hardware device ID | 🔒 |
| `POST` | `/organization/{org_id}/device/` | Register a new device | 🔒 |
| `PATCH` | `/organization/{org_id}/device/{id}` | Update device info | 🔒 |
| `DELETE` | `/organization/{org_id}/device/{id}` | Remove device | 🔒 |

### User Activity 🔒

| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/organization/{org_id}/user_activity/` | List activities (filter by period `MM/YYYY`) | 🔒 |
| `GET` | `/organization/{org_id}/user_activity/{id}` | Get activity by ID | 🔒 |
| `GET` | `/organization/{org_id}/user_activity/user/{id}` | Get activities for a specific user (date range) | 🔒 |
| `POST` | `/organization/{org_id}/user_activity/` | Create activity record (multipart) | 🔒 |
| `DELETE` | `/organization/{org_id}/user_activity/{id}` | Delete activity record | 🔒 |
| `GET` | `/organization/{org_id}/user_activity/reports/monthly` | Monthly attendance report (JSON) | 🔒 |
| `GET` | `/organization/{org_id}/user_activity/monthly/export` | Export monthly report | 🔒 |
| `GET` | `/organization/{org_id}/user_activity/monthly/export-detailed` | Export detailed monthly report | 🔒 |

### Report 🔒

| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/organization/{org_id}/report/` | List reports | 🔒 |
| `GET` | `/organization/{org_id}/report/{id}` | Get report by ID | 🔒 |
| `POST` | `/organization/{org_id}/report/` | Create report | 🔒 |
| `PATCH` | `/organization/{org_id}/report/{id}` | Update report | 🔒 |
| `DELETE` | `/organization/{org_id}/report/{id}` | Delete report | 🔒 |

### Observability

| Method | Path | Description |
|---|---|---|
| `GET` | `/metrics` | Prometheus metrics endpoint |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/redoc` | ReDoc API documentation |

---

## 🚀 Getting Started

### Prerequisites

- **Docker** ≥ 24.0 and **Docker Compose** v2
- (Optional) Python 3.12+ for local development without Docker

### 1. Clone the repository

```bash
git clone <repository-url>
cd face-recognition
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your values:

| Variable | Description | Default |
|---|---|---|
| `JWT_SECRET` | Secret key for access tokens | `helloworld` |
| `JWT_REFRESH_SECRET` | Secret key for refresh tokens | `byebyeworld` |
| `POSTGRES_HOST` | Database host | `localhost` |
| `POSTGRES_USER` | Database user | `postgres` |
| `POSTGRES_PASSWORD` | Database password | `testing` |
| `POSTGRES_DB` | Database name | `tanba_db` |
| `POSTGRES_PORT` | Database port | `5432` |
| `REDIS_HOST` | Redis host | `localhost` |
| `REDIS_PORT` | Redis port | `6379` |
| `REDIS_PASSWORD` | Redis password | `password` |
| `AWS_ACCESS_KEY_ID` | MinIO access key | `user` |
| `AWS_SECRET_ACCESS_KEY` | MinIO secret key | `password` |
| `AWS_S3_ENDPOINT_URL` | MinIO endpoint | `localhost:9000` |
| `AWS_S3_PUBLIC_URL` | MinIO public URL (for image links) | `localhost:9000` |
| `AWS_S3_BUCKET_NAME` | S3 bucket for uploads | `storage` |
| `ENVIRONMENT` | `local` / `staging` / `production` | `local` |
| `LOKI_URL` | Grafana Loki push URL (optional) | — |

### 3. Start with Docker Compose

```bash
docker compose up -d
```

This spins up **4 services**:

| Service | Port | Description |
|---|---|---|
| `tanba-backend` | `8000` | FastAPI application |
| `tanba-db` | `5433` | PostgreSQL 17 + pgvector |
| `tanba-minio` | `9000` / `9090` | MinIO S3 API + Console |
| `tanba-redis` | `6379` | Redis cache |

### 4. Run database migrations

```bash
docker compose exec tanba-backend alembic upgrade head
```

### 5. Verify

- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **MinIO Console:** [http://localhost:9090](http://localhost:9090)
- **Prometheus Metrics:** [http://localhost:8000/metrics](http://localhost:8000/metrics)

---

## 🐳 Deployment

### Production Docker Build

```bash
docker build -t tanba-face-recognition:latest .
```

The production image:
- Uses **Python 3.12-slim** base
- Runs as non-root `app` user
- Installs OpenCV system dependencies (`libgl1`, `libglib2.0`)
- Exposes port **8000**
- Runs via **Uvicorn** ASGI server

### CI/CD Pipeline (GitLab)

The `.gitlab-ci.yml` defines two stages:

1. **Lint** — Runs `ruff check` on merge requests
2. **Build** — Builds and pushes Docker image to GitLab Container Registry on `staging` branch

### Production Checklist

- [ ] Set strong `JWT_SECRET` and `JWT_REFRESH_SECRET` values
- [ ] Configure `ENVIRONMENT=production`
- [ ] Use a managed PostgreSQL with pgvector extension
- [ ] Configure MinIO or AWS S3 with TLS
- [ ] Set up Nginx as reverse proxy (see `docs/NGINX.md`)
- [ ] Configure Loki for centralized logging
- [ ] Enable Prometheus scraping for `/metrics`

---

## 🤝 Contributing

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/my-feature`
3. **Lint** your code: `ruff check`
4. **Commit** with descriptive messages
5. **Push** and open a **Merge Request** against `staging`

### Code Style

- Linter: **Ruff** (configured in `ruff.toml`)
- Architecture: follow the **Router → Service → Repository** pattern
- Each new domain feature gets its own module in `app/modules/`

---

## 📄 License

This project is proprietary software developed by **Tanba**.