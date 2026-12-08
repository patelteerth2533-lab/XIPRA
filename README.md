# AI Interview Preparation Platform

> **One Platform. Every Career. Every Industry. Smarter Interview Preparation.**

An enterprise-grade, multi-industry, multilingual, AI-powered SaaS web application designed to help candidates across **25+ industries** (Software, Healthcare, Finance, Legal, Design, Engineering, Marketing, Operations, Hospitality, Education, and more) prepare for job interviews with resume-grounded question generation, structured study workflows, MCQ and AI-evaluated written mock tests, deep performance analytics, freemium subscription enforcement, and a full administrative control plane.

---

## Table of Contents

1. [Project Vision & Scope](#1-project-vision--scope)
2. [Core Capabilities](#2-core-capabilities)
3. [Technology Stack & Architectural Decisions](#3-technology-stack--architectural-decisions)
4. [System Architecture](#4-system-architecture)
5. [Project Folder Structure](#5-project-folder-structure)
6. [User Roles & RBAC Matrix](#6-user-roles--rbac-matrix)
7. [Database Entity Relationship Overview](#7-database-entity-relationship-overview)
8. [Authentication & Security Architecture](#8-authentication--security-architecture)
9. [AI Service Layer Design](#9-ai-service-layer-design)
10. [API Endpoint Blueprint](#10-api-endpoint-blueprint)
11. [Development Roadmap (26 Phases)](#11-development-roadmap-26-phases)
12. [Local Environment Setup Instructions](#12-local-environment-setup-instructions)
13. [Testing & Quality Assurance Strategy](#13-testing--quality-assurance-strategy)
14. [Production Deployment Blueprint](#14-production-deployment-blueprint)
15. [Detailed Documentation Index](#15-detailed-documentation-index)

---

## 1. Project Vision & Scope

Most interview preparation tools focus narrowly on software engineering LeetCode drills. **AI Interview Preparation Platform** is built as a commercial SaaS product serving **every profession and career stage**—from a student preparing for a hospitality internship in Gujarati, to a senior healthcare administrator practicing scenario-based questions in English, to a backend developer drilling Django & PostgreSQL questions generated directly from their uploaded resume in Hinglish.

### Design Principles
- **Multi-Industry by Default**: Dynamic `Industry → CareerField → JobRole` taxonomy managed by admins—never hardcoded in React components.
- **Multilingual with Technical Fidelity**: Supports English, Hindi, Gujarati, and Hinglish (extensible via database `Language` records), preserving industry/programming keywords in English when generating explanations in regional languages.
- **Verified Activity Tracking**: Questions are only marked read through explicit user study actions (`UserQuestionProgress`), never merely because a list rendered.
- **Immutable Audit & Attempt History**: Completed `TestAttempt` and `TestResult` records are immutable; any score correction appends a versioned adjustment/audit record.
- **Backend-Enforced Freemium Model**: Every AI quota, resume analysis gate, and mock test limit is enforced on the Django REST API and Celery worker layer—never relying solely on frontend UI checks.

---

## 2. Core Capabilities

### Candidate Experience
- **Account & Career Profile**: Secure registration with email verification, password reset, profile photo upload, education, skills, career goals, experience level (`Student` through `Senior Level`), and preferred language.
- **Resume Upload & AI Analysis**: Secure upload for PDF and DOCX resumes with MIME/size/content validation, private access control, structured extraction (skills, projects, work history, certifications), missing-skill gap identification, and resume-grounded question & mock test generation.
- **AI Question Generation**: Customizable by Industry, Career Field, Job Role, Experience Level, Language, Difficulty (`Easy`, `Medium`, `Hard`, `Expert`), Category (`Technical`, `Theoretical`, `Practical`, `Scenario Based`, `Project Based`, `Problem Solving`, `Behavioral`, `HR`, `Communication`, `Industry Specific`), and Quantity (`10, 20, 30, 50, 100, 200`, or custom within plan limits).
- **Structured Question Study Module**: Detailed answers, simple explanations, technical explanations, real-world & code examples, common mistakes, answering tips, bookmarking, revision tagging, read/unread tracking, and error reporting.
- **Mock Examinations**:
  - **MCQ Mock Tests**: Single/multi-select answers, countdown timer, mark-for-review, question navigator, auto-submit on expiry.
  - **Written-Answer Mock Tests**: Word/character counters, per-question timers, draft saving, and **AI Evaluation** scoring accuracy, technical correctness, completeness, relevance, clarity, and practical understanding—explicitly separating factual correctness from writing style.
- **Analytics & History**: Topic-wise and difficulty-wise breakdowns, strong/weak topic detection, attempt comparisons, and longitudinal progress charts.

### Administrative & Governance Experience
- **Role Hierarchy**: `Normal User`, `Premium User`, `Admin`, `Super Admin`.
- **Full User & Activity Inspection**: Individual user drill-down covering profile, career target, resume history, reading timestamps, mock test attempts, written evaluations, login history, and audit events.
- **Content & Taxonomy Governance**: CRUD for industries, fields, job roles, experience levels, categories, and languages; AI-generated question review workflow (Approve, Reject, Flag Duplicate, Mark Outdated).
- **Subscription & Quota Control**: Configurable plans, feature flags, AI generation caps, mock test caps, and payment tracking hooks.
- **Platform Analytics & Logs**: Registration trends, active user metrics, AI token/cost consumption, and exportable reports.

---

## 3. Technology Stack & Architectural Decisions

| Layer | Technology | Rationale |
| :--- | :--- | :--- |
| **Frontend** | React.js (JavaScript), React Router, Tailwind CSS, Axios, Recharts / Chart.js | Fast SPA navigation, utility-first responsive SaaS UI, clean API interceptors for JWT refresh, rich interactive analytics charts. |
| **Backend** | Python, Django, Django REST Framework (DRF) | Batteries-included ORM, robust migrations, strict serializer validation, fine-grained DRF permissions, mature security defaults. |
| **Database** | PostgreSQL | ACID transactions, JSONB support for structured AI payloads & resume extractions, full-text search & GIN indexes for large question banks. |
| **Cache & Broker** | Redis | High-speed API caching (taxonomies, public catalogs), DRF throttling state, Celery message broker & result backend. |
| **Async Workers** | Celery | Non-blocking execution for bulk AI question generation (50–200 questions), PDF/DOCX parsing, written-answer batch evaluation, and email dispatch. |
| **AI Service Layer** | Dedicated Python AI Gateway (`apps/ai_engine/`) | Provider-agnostic adapter with Pydantic/JSON schema validation, retry with exponential backoff, rate-limit handling, deduplication, and `AIUsageLog` metering. |
| **File Storage** | Private Local Media (Dev) → S3-Compatible Private Bucket (Prod) | Resumes are never served directly from public static paths; served via authenticated streaming or short-lived signed URLs. |

---

## 4. System Architecture

```text
+-------------------------------------------------------------------+
|                        CLIENT TIER (Browser)                      |
|   React.js SPA  |  Tailwind CSS  |  React Router  |  Recharts     |
|   Axios Client (JWT Access Token + Refresh Interceptor)           |
+---------------------------------+---------------------------------+
                                  | HTTPS / REST JSON
                                  v
+-------------------------------------------------------------------+
|                     EDGE / REVERSE PROXY                          |
|        Nginx (TLS Termination, Rate Limiting, Static Files)       |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                  DJANGO REST FRAMEWORK API TIER                   |
|  - SimpleJWT Auth & RBAC Permissions                              |
|  - Throttling & Subscription Quota Middleware                     |
|  - Modular Apps: accounts, taxonomy, resumes, questions,          |
|    mock_tests, analytics, subscriptions, notifications, admin_ops |
+----------+----------------------+----------------------+----------+
           |                      |                      |
           v                      v                      v
+------------------+   +--------------------+   +-------------------+
|   PostgreSQL     |   |       Redis        |   |  Private Storage  |
|  32 Normalized   |   |  - Cache           |   |  - Resumes (PDF/  |
|  Tables + FTS    |   |  - Rate Limits     |   |    DOCX)          |
|  Indexes         |   |  - Celery Broker   |   |  - Avatars        |
+------------------+   +---------+----------+   +-------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
|                     CELERY ASYNC WORKER TIER                      |
|  - Bulk AI Question Generation   - Resume Parsing & Analysis      |
|  - Written Answer AI Evaluation  - Email Notifications & Reports  |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                     EXTERNAL AI PROVIDER APIs                     |
|     Structured JSON Output + Token Usage & Latency Telemetry      |
+-------------------------------------------------------------------+
```

> Deep-dive architecture diagrams, sequence flows, and non-functional trade-offs are documented in [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md).

---

## 5. Project Folder Structure

```text
XIPRA IA/
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml                  # PostgreSQL, Redis, Backend, Celery, Frontend (Phase 2)
├── docs/                               # Phase 1 Architecture & Specs
│   ├── ARCHITECTURE.md
│   ├── DATABASE_DESIGN.md
│   ├── API_ENDPOINTS.md
│   ├── AUTH_AND_RBAC.md
│   └── ROADMAP.md
├── backend/                            # Django + DRF Project
│   ├── manage.py
│   ├── Dockerfile
│   ├── pytest.ini
│   ├── requirements/
│   │   ├── base.txt
│   │   ├── dev.txt
│   │   └── prod.txt
│   ├── config/                         # Django settings, Celery, and URL routing
│   │   ├── __init__.py
│   │   ├── celery.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   ├── wsgi.py
│   │   └── settings/
│   │       ├── base.py
│   │       ├── dev.py
│   │       └── prod.py
│   ├── apps/
│   │   ├── core/                       # Base models, permissions, pagination, exceptions, seed_platform command
│   │   ├── accounts/                   # Custom User, UserProfile, Auth, Email Verification, Password Reset
│   │   ├── taxonomy/                   # Industry, CareerField, JobRole, ExperienceLevel, Language, Skill
│   │   ├── resumes/                    # Resume upload, PDF/DOCX extraction, ResumeAnalysis, gap analysis
│   │   ├── ai_engine/                  # Provider adapter, Pydantic schemas, structured fallback, AIUsageLog
│   │   ├── questions/                  # QuestionCategory, Question, QuestionAnswer, QuestionGenerationRequest
│   │   ├── study/                      # PreparationSession, UserQuestionProgress, BookmarkedQuestion, QuestionReport
│   │   ├── mock_tests/                 # MockTest, MockTestQuestion, TestAttempt, UserTestAnswer, Evaluation, Result
│   │   ├── subscriptions/              # SubscriptionPlan, UserSubscription, Payment, QuotaEnforcement
│   │   ├── notifications/              # Email dispatch + in-app Notification model
│   │   ├── analytics/                  # Candidate dashboard & longitudinal performance services
│   │   └── admin_ops/                  # Admin user/content/taxonomy management, ActivityLog, SystemSetting
│   └── tests/
│       ├── conftest.py
│       └── test_platform_e2e.py
└── frontend/                           # React + Vite + Tailwind SPA
    ├── package.json
    ├── Dockerfile
    ├── vite.config.js
    ├── tailwind.config.js
    ├── postcss.config.js
    └── src/
        ├── App.jsx                     # Role-guarded React Router routes
        ├── main.jsx
        ├── index.css
        ├── api/                        # Axios client with JWT refresh + domain API modules
        ├── context/                    # AuthContext
        ├── components/                 # Reusable accessible UI primitives & tables
        ├── layouts/                    # PublicLayout & DashboardLayout (Candidate + Admin)
        ├── pages/
        │   ├── public/                 # LandingPage, InfoPages (About, Features, Pricing, Contact), AuthPages
        │   ├── user/                   # Overview, CareerProfile, Resume, PreparationSetup, QuestionStudy, MockTests, TestResult, AnalyticsHistory
        │   └── admin/                  # AdminOverviewPage, AdminUsersPage (+ UserDetail), AdminContentPage
        └── test/
            ├── setup.js
            └── App.test.jsx
```

---

## 6. User Roles & RBAC Matrix

| Capability | Normal User | Premium User | Admin | Super Admin |
| :--- | :---: | :---: | :---: | :---: |
| Register, Login, Profile, Language, Career Setup | Yes | Yes | Yes | Yes |
| Resume Upload & Basic / Personalized Questions | Limited | Full / Advanced | Full | Full |
| AI Question Generation (within plan quota) | Basic Quota | High Quota | Unlimited / Test | Unlimited |
| Study Module (Read/Unread, Bookmark, Report) | Yes | Yes | Yes | Yes |
| MCQ & Written Mock Tests | Limited | Extended / Full | Unlimited | Unlimited |
| Advanced Analytics & AI Interview Simulation | Restricted | Configurable | Yes | Yes |
| Manage Industries, Fields, Roles, Categories | No | No | Yes | Yes |
| Review / Approve / Reject AI Questions | No | No | Yes | Yes |
| View All Users, User Activity Drill-Down, Suspend | No | No | Yes | Yes |
| Configure Subscription Plans & Feature Flags | No | No | Yes | Yes |
| Manage Admin Accounts & Security Settings | No | No | **No** | **Yes** |

---

## 7. Database Entity Relationship Overview

The PostgreSQL schema comprises **32 normalized entities** organized across 7 logical domains:

1. **Identity & Access**: `User`, `UserProfile`, `UserRole`
2. **Career Taxonomy & Localization**: `Industry`, `CareerField`, `JobRole`, `ExperienceLevel`, `Language`, `Skill`, `UserSkill`
3. **Resume Intelligence**: `Resume`, `ResumeAnalysis`
4. **Question Bank & Generation**: `QuestionCategory`, `Question`, `QuestionAnswer`, `QuestionGenerationRequest`
5. **Study & Engagement**: `PreparationSession`, `UserQuestionProgress`, `BookmarkedQuestion`
6. **Mock Testing & AI Evaluation**: `MockTest`, `MockTestQuestion`, `TestAttempt`, `UserTestAnswer`, `TestResult`, `AnswerEvaluation`
7. **SaaS Monetization, Telemetry & Governance**: `SubscriptionPlan`, `UserSubscription`, `Payment`, `ActivityLog`, `AIUsageLog`, `Notification`, `SystemSetting`

> Full field-level schemas, foreign keys, unique constraints, indexes, and Mermaid ER diagrams are available in [`docs/DATABASE_DESIGN.md`](./docs/DATABASE_DESIGN.md).

---

## 8. Authentication & Security Architecture

- **JWT Strategy (`djangorestframework-simplejwt`)**:
  - Short-lived **Access Token** (15 minutes) held in memory / secure client state.
  - **Refresh Token** (7 days) stored in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie with **token rotation and blacklisting** on logout or password change.
- **Email Verification & Password Reset**: Time-limited, single-use cryptographic signed tokens (`URLSafeTimedSerializer` / Django token generator) sent via Celery email tasks.
- **Password Security**: Argon2 / PBKDF2 hashing via Django's `PASSWORD_HASHERS`, minimum complexity validation, and lockout/throttling on repeated failed logins.
- **Object-Level Authorization**: Every private resource (`Resume`, `PreparationSession`, `TestAttempt`, `UserQuestionProgress`) enforces `obj.user == request.user` or verified Admin role—never trusting client-supplied `user_id` or `role`.
- **Upload Hardening**: Extension allowlist (`.pdf`, `.docx`), magic-byte MIME verification (`python-magic` / header inspection), max size limit (e.g., 5 MB), UUID randomized storage keys, and authenticated download endpoints.

> Full security specification is in [`docs/AUTH_AND_RBAC.md`](./docs/AUTH_AND_RBAC.md).

---

## 9. AI Service Layer Design

All AI capabilities live behind a centralized Python service layer (`apps/ai_engine/`) rather than inside views or frontend code:

1. **Prompt & Schema Registry**: Versioned system prompts enforcing language rules (e.g., Hindi/Gujarati/Hinglish explanations retaining technical terms in English) and strict JSON schemas.
2. **Anti-Fabrication Guardrail**: System prompts and output validators explicitly forbid claiming unverified real-company interview appearances.
3. **Deduplication Engine**: Computes normalized text hashes and semantic/trigram similarity against existing `Question` records for the same `(job_role, language, difficulty)` before saving.
4. **Quota & Telemetry**: Every AI call checks `UserSubscription` remaining quota inside a database transaction (`select_for_update`), executes via Celery for bulk requests, retries transient 429/5xx errors, and logs tokens, latency, model name, and status to `AIUsageLog`.

---

## 10. API Endpoint Blueprint

All endpoints are versioned under `/api/v1/` and return consistent JSON envelopes. Core namespaces:

- `/api/v1/auth/` — Registration, login, refresh, logout, email verification, password reset
- `/api/v1/profile/` — User profile, avatar upload, career & language preferences, skills
- `/api/v1/taxonomy/` — Industries, career fields, job roles, experience levels, languages, skills
- `/api/v1/resumes/` — Upload, list, download, delete, trigger/inspect AI resume analysis
- `/api/v1/questions/` — Generate (async task + polling), list/search/filter, detail, study progress, bookmark, report
- `/api/v1/mock-tests/` — Create/customize test, start attempt, save answers, submit, AI evaluation status, immutable results & comparison
- `/api/v1/analytics/` — Candidate overview, topic/difficulty performance, weak areas, learning history
- `/api/v1/subscriptions/` — Plans, current subscription, quota usage, upgrade hooks
- `/api/v1/notifications/` — In-app alerts, mark-as-read
- `/api/v1/admin/` — User management & drill-down, question moderation, taxonomy CRUD, plan configuration, system analytics, audit logs, settings

> Complete request/response contracts and status codes are documented in [`docs/API_ENDPOINTS.md`](./docs/API_ENDPOINTS.md).

---

## 11. Development Roadmap (26 Phases)

The project follows a disciplined 26-phase build sequence where each phase is verified with automated tests before advancing:

- **Phase 1**: Requirements & Architecture *(Completed in `docs/`)*
- **Phase 2–5**: Project Setup, Frontend & Backend Foundations, Database Architecture & Seeding *(Completed)*
- **Phase 6–9**: Authentication, User Profiles, Dynamic Industry/Role Taxonomy, Multilingual System *(Completed)*
- **Phase 10–15**: Resume Upload & AI Analysis, Question Bank, AI Question Generation, Question Study & Reading History *(Completed)*
- **Phase 16–19**: MCQ Mock Tests, Written Mock Tests, AI Answer Evaluation, Result Analytics *(Completed)*
- **Phase 20–23**: User Dashboard, Complete Admin Dashboard, Freemium Subscription System, Notifications *(Completed)*
- **Phase 24–26**: Security Hardening, Automated Testing Suite (`pytest` + `Vitest`), Docker Production Deployment Blueprint *(Completed)*

> Full phase-by-phase breakdown, deliverables, and exit criteria are in [`docs/ROADMAP.md`](./docs/ROADMAP.md).

---

## 12. Local Environment Setup Instructions

### Prerequisites
- **Python 3.12+** (tested environment: Python 3.14.4)
- **Node.js 20+ & npm** (tested environment: Node v24.21.0; on Windows PowerShell, use `npm.cmd` if script execution policy blocks `npm.ps1`)
- **PostgreSQL 15+**
- **Redis 7+** (or Docker Desktop for containerized Postgres + Redis)
- **Git**

### 1. Clone & Configure Environment Variables
```bash
git clone <repository-url>
cd "XIPRA IA"
cp .env.example .env
# Edit .env with your PostgreSQL credentials, Redis URL, Django SECRET_KEY, and AI API key
```

### 2. Backend Setup (Django + DRF + Celery)
```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements/dev.txt
python manage.py migrate

# Seed 4 Roles, 4 Languages, 6 Experience Levels, 10 Categories,
# 25 Industries + Career Fields + Job Roles, Subscription Plans, and Starter Questions:
python manage.py seed_platform --with-demo-accounts

# Start API server (http://localhost:8000)
python manage.py runserver
```

> **Demo Accounts (created only when `--with-demo-accounts` is passed)**:
> - **Super Admin**: `superadmin@xipra.local` / `SuperAdmin123!`
> - **Candidate**: `candidate@xipra.local` / `Candidate123!`
>
> **Local Dev Database Note**: `config/settings/dev.py` defaults to `USE_SQLITE=True` and `CELERY_TASK_ALWAYS_EAGER=True` so you can run locally without PostgreSQL/Redis installed. Set `USE_SQLITE=False` and `CELERY_TASK_ALWAYS_EAGER=False` in `.env` (or run `docker compose up --build`) for full PostgreSQL + Redis + Celery worker mode.

### 3. Celery Worker Setup (Production / Async Mode)
```bash
cd backend
.\.venv\Scripts\Activate.ps1
celery -A config worker -l info
```

### 4. Frontend Setup (React + Vite + Tailwind CSS)
```bash
cd frontend
npm.cmd install        # Use 'npm install' on macOS/Linux or Git Bash
npm.cmd run dev        # Starts Vite dev server on http://localhost:5173
```

---

## 13. Testing & Quality Assurance Strategy

### Run Automated Suites
```bash
# Backend integration & RBAC/privacy/evaluation tests
backend\.venv\Scripts\pytest.exe backend\tests

# Frontend component & routing tests
npm.cmd --prefix frontend test

# Frontend production bundle check
npm.cmd --prefix frontend run build
```

- **Backend (`pytest` + `pytest-django`)** in [`backend/tests/test_platform_e2e.py`](./backend/tests/test_platform_e2e.py):
  - Registration, email verification gating, JWT login, and profile/language updates.
  - Resume PDF/DOCX magic-byte validation, DOCX extraction, skill extraction, and cross-user privacy isolation (`403 Forbidden`).
  - Subscription quota enforcement (`429 QuotaExceededError`), AI question generation, and explicit reading progress tracking (listing never marks read).
  - Timed MCQ and Written mock tests, anti-leakage of correct answers during active attempts, attempt immutability post-submit, and AI written answer evaluation.
  - Admin RBAC enforcement (`403` for candidates), individual user activity drill-down, and subscription plan upgrades.
- **Frontend (`Vitest` + React Testing Library)** in [`frontend/src/test/App.test.jsx`](./frontend/src/test/App.test.jsx):
  - Dynamic industry rendering on landing page and unauthenticated route protection.

---

## 14. Production Deployment Blueprint

- **Settings Isolation**: `config/settings/dev.py` vs `config/settings/prod.py` controlled via `DJANGO_SETTINGS_MODULE`.
- **Application Servers**: Gunicorn / Uvicorn behind Nginx with HTTPS (Let's Encrypt / managed TLS).
- **Static & Media Assets**: Whitenoise or CDN for React build & Django static files; private S3-compatible bucket for user resumes with signed/authenticated delivery.
- **Database & Backups**: Managed PostgreSQL with automated daily snapshots, connection pooling (`pgbouncer` or `CONN_MAX_AGE`), and indexed queries.
- **Observability**: Structured JSON logs, Sentry error tracking, Celery worker monitoring, and `AIUsageLog` / `ActivityLog` dashboards.

---

## 15. Detailed Documentation Index

| Document | Purpose |
| :--- | :--- |
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | End-to-end system architecture, data flows, caching, Celery async topology, and key design trade-offs |
| [`docs/DATABASE_DESIGN.md`](./docs/DATABASE_DESIGN.md) | All 32 PostgreSQL entities, columns, relationships, indexes, constraints, and Mermaid ERDs |
| [`docs/API_ENDPOINTS.md`](./docs/API_ENDPOINTS.md) | Complete REST API specification across public, candidate, and admin endpoints |
| [`docs/AUTH_AND_RBAC.md`](./docs/AUTH_AND_RBAC.md) | JWT lifecycle, email verification, RBAC permissions, object-level checks, and security controls |
| [`docs/ROADMAP.md`](./docs/ROADMAP.md) | 26-phase execution plan with deliverables, dependencies, and verification gates |
