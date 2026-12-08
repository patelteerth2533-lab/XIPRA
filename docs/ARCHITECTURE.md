# System Architecture — AI Interview Preparation Platform

## 1. Architectural Philosophy

The **AI Interview Preparation Platform** is engineered as a modular, multi-tenant-ready commercial SaaS system. Rather than coupling business logic into views or frontend state, the architecture enforces strict separation across four layers:

1. **Presentation Layer (React SPA)**: Stateless UI components, role-guarded routing, responsive Tailwind layouts, and Recharts/Chart.js visualizations communicating exclusively through versioned REST APIs.
2. **API & Domain Layer (Django + DRF)**: Thin views delegating to dedicated service modules (`services.py`), DRF serializers for strict input/output validation, and custom permission classes enforcing RBAC and subscription entitlements.
3. **Asynchronous Processing Layer (Celery + Redis)**: Offloads high-latency and CPU/I/O-heavy jobs—bulk AI question generation, resume PDF/DOCX extraction and analysis, written-answer AI grading, and transactional emails—so HTTP requests remain fast (<300 ms).
4. **Persistence & Telemetry Layer (PostgreSQL + Redis + Private Storage)**: ACID-compliant normalized relational storage, Redis caching/throttling, and isolated file storage for sensitive user resumes.

---

## 2. High-Level Component Architecture

```mermaid
flowchart TB
    User["Candidate / Admin Browser"] --> Nginx["Nginx Reverse Proxy (TLS, Gzip, Rate Limit)"]
    Nginx --> Static["React SPA Static Bundle"]
    Nginx --> API["Django + DRF API (Gunicorn)"]

    subgraph BackendCore["Backend Domain Modules"]
        Auth["accounts (JWT + RBAC)"]
        Tax["taxonomy (Industries, Roles, Languages)"]
        Res["resumes (Upload + Parsing)"]
        QGen["questions & study (Bank + Progress)"]
        Tests["mock_tests (MCQ + Written + Results)"]
        Sub["subscriptions (Plans + Quota Guard)"]
        AI["ai_engine (Provider Adapter + Validators)"]
        Admin["admin_ops & analytics (Governance + Logs)"]
    end

    API --> BackendCore
    BackendCore --> PG[("PostgreSQL 15+")]
    BackendCore --> Redis[("Redis 7+ (Cache, Throttle, Broker)")]
    BackendCore --> Storage[("Private File Storage (Resumes & Avatars)")]

    Redis --> Celery["Celery Workers"]
    Celery --> AI
    Celery --> PG
    Celery --> Email["SMTP / Transactional Email Service"]
    AI --> LLM["External AI LLM API"]
```

---

## 3. Key Architectural Decisions & Rationale

### Decision 1: Modular Django Monolith over Microservices
- **Choice**: Single Django repository structured into cohesive domain apps (`accounts`, `taxonomy`, `resumes`, `ai_engine`, `questions`, `study`, `mock_tests`, `subscriptions`, `notifications`, `analytics`, `admin_ops`).
- **Why**: Avoids distributed transaction complexity across tightly linked workflows (e.g., checking subscription quota + generating questions + linking to a preparation session + recording AI usage logs atomically in PostgreSQL). Remains cleanly separable later if `ai_engine` ever scales out independently.

### Decision 2: Asynchronous Job Pattern for AI & Resume Processing
- **Choice**: Requests like "Generate 100 Questions", "Analyze Resume", and "Evaluate Written Mock Test" return `202 Accepted` with a `job_id` / request record ID. Celery processes the task in the background while the frontend polls a lightweight status endpoint (cached in Redis) or receives an in-app notification.
- **Why**: Generating 50–200 structured multilingual questions or grading 20 essays takes 10–60 seconds. Synchronous HTTP calls would cause gateway timeouts (504) and exhaust Gunicorn worker threads.

### Decision 3: Database-Driven Dynamic Taxonomy (`Industry → CareerField → JobRole`)
- **Choice**: Store all 25+ industries, career fields, job roles, experience levels, question categories, and supported languages in PostgreSQL tables cached in Redis.
- **Why**: Admins can add new industries, localize labels, or deactivate deprecated roles from the Admin Dashboard without redeploying the React frontend.

### Decision 4: Immutable Test Attempts & Audit Logging
- **Choice**: Once a `TestAttempt` is submitted (`status = COMPLETED`), its `UserTestAnswer` snapshot and `TestResult` metrics are locked. If an admin or re-evaluation adjusts a score, a new `AnswerEvaluation` revision or `ScoreAdjustmentLog` is appended.
- **Why**: Preserves historical accuracy for longitudinal user analytics and commercial compliance.

### Decision 5: Explicit Study Tracking (`UserQuestionProgress`)
- **Choice**: Viewing a list of questions does **not** mark them as read. A dedicated `POST /api/v1/questions/{id}/read/` action (triggered when the user opens and studies the question detail or clicks "Mark as Read") records `is_read=True`, `read_count`, and `last_read_at`.
- **Why**: Ensures analytics on "Questions Actually Read" vs "Questions Generated" reflect genuine candidate study behavior.

### Decision 6: Private Resume File Security
- **Choice**: Resumes are never stored in publicly served `STATIC_URL` or unauthenticated `MEDIA_URL` directories. Downloads go through `/api/v1/resumes/{id}/download/` which validates JWT + ownership (`resume.user == request.user` or Super Admin/authorized Admin audit) before streaming via `X-Accel-Redirect` (Nginx) or pre-signed S3 URLs.
- **Why**: Resumes contain PII (phone, address, employment history) and must never be enumerable or publicly accessible.

---

## 4. Core Request & Processing Flows

### 4.1 AI Question Generation Flow

```mermaid
sequenceDiagram
    actor User
    participant React as React Frontend
    participant API as Django DRF API
    participant Sub as Quota Service
    participant DB as PostgreSQL
    participant Celery as Celery Worker
    participant AI as AI Engine + LLM

    User->>React: Configure Industry, Role, Language, Qty (e.g. 30)
    React->>API: POST /api/v1/questions/generate/
    API->>Sub: Lock subscription row & validate remaining AI quota
    alt Quota Exceeded
        Sub-->>API: 403 / 429 QuotaExceededError
        API-->>React: Show upgrade prompt & remaining limits
    else Quota Available
        API->>DB: Create QuestionGenerationRequest (PENDING) + reserve quota
        API->>Celery: Enqueue generate_questions_task(request_id)
        API-->>React: 202 Accepted { request_id, status: "PENDING" }
        Celery->>AI: Build structured prompt (Role, Language, Resume context)
        AI-->>Celery: Validated JSON array of questions + token telemetry
        Celery->>DB: Deduplicate, save Question & QuestionAnswer, log AIUsageLog
        Celery->>DB: Update request status = COMPLETED (or PARTIAL/FAILED)
        React->>API: Poll GET /api/v1/questions/generate/{request_id}/
        API-->>React: 200 OK { status: "COMPLETED", generated_count: 30 }
    end
```

### 4.2 Written Mock Test & AI Evaluation Flow

```mermaid
sequenceDiagram
    actor User
    participant React as React Frontend
    participant API as Django API
    participant DB as PostgreSQL
    participant Celery as Celery Worker
    participant AI as AI Evaluation Service

    User->>React: Submit Written Mock Test
    React->>API: POST /api/v1/mock-tests/attempts/{id}/submit/
    API->>DB: Lock attempt, mark SUBMITTED, set evaluation_status=PENDING
    API->>Celery: Enqueue evaluate_written_attempt_task(attempt_id)
    API-->>React: 202 Accepted { attempt_id, evaluation_status: "PENDING" }
    loop Each Written Answer
        Celery->>AI: Evaluate answer vs reference answer & rubric
        AI-->>Celery: Scores (Accuracy, Technical, Completeness, Clarity) + Style vs Fact feedback + Better Sample Answer
        Celery->>DB: Create AnswerEvaluation record & AIUsageLog
    end
    Celery->>DB: Compute aggregate TestResult, mark attempt COMPLETED
    Celery->>DB: Create Notification ("Your mock test results are ready")
    React->>API: GET /api/v1/mock-tests/attempts/{id}/result/
    API-->>React: 200 OK { score, topic_breakdown, per_question_feedback }
```

---

## 5. Caching & Performance Strategy

| Data | Cache Key Pattern | TTL | Invalidation Trigger |
| :--- | :--- | :--- | :--- |
| Active Industries / Fields / Roles / Languages | `taxonomy:tree:{lang}` | 1 hour | Admin updates taxonomy model |
| Subscription Plans (Public Pricing) | `plans:public` | 30 min | Admin edits `SubscriptionPlan` |
| User Dashboard Summary | `dashboard:user:{user_id}` | 2 min | Question read, test submitted, resume analyzed |
| Async Job Progress | `job:status:{request_id}` | 10 min | Celery task state transition |

### PostgreSQL Optimization
- **Full-Text Search**: `SearchVectorField` + GIN index on `Question(title, detailed_answer)` for fast search across tens of thousands of questions.
- **Composite Indexes**: `(user_id, is_read)`, `(industry_id, job_role_id, difficulty, language_id, review_status)`, `(user_id, created_at DESC)` on `ActivityLog` and `TestAttempt`.
- **N+1 Prevention**: Mandatory `select_related` and `prefetch_related` on all list serializers (`QuestionListSerializer`, `TestAttemptListSerializer`, `AdminUserDetailSerializer`).
