# 26-Phase Development Roadmap

Each phase ends with automated test verification and manual API/UI validation before moving forward.

| Phase | Name | Primary Deliverables | Exit Criteria |
| :---: | :--- | :--- | :--- |
| **1** | Requirements & Architecture | `README.md`, `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_ENDPOINTS.md`, `AUTH_AND_RBAC.md`, `ROADMAP.md` | Architecture & schema reviewed and approved |
| **2** | Project Setup | `backend/` Django scaffold, `frontend/` Vite+React+Tailwind scaffold, `docker-compose.yml`, `.env.example`, `.gitignore` | Both servers boot cleanly locally |
| **3** | Frontend Foundation | Routing, layouts (`Public`, `User`, `Admin`), Axios client with JWT interceptors, UI design system | Responsive navigation & public pages shell |
| **4** | Backend Foundation | Settings split (`base/dev/prod`), Celery + Redis wiring, core base models, standard error handler, healthcheck | `/api/v1/health/` & Celery worker verified |
| **5** | Database Architecture | All 32 PostgreSQL models, migrations, indexes, initial seed commands (roles, languages, levels, categories, 25+ industries) | `migrate` & `seed_platform` pass cleanly |
| **6** | Authentication | Registration, Argon2 hashing, JWT + HttpOnly refresh rotation, email verification, password reset, throttling | Auth pytest suite passes 100% |
| **7** | User Profiles | Profile CRUD, avatar upload, skills & career target updates | User profile persisted & rendered in UI |
| **8** | Industry & Job Role Management | Dynamic `Industry -> CareerField -> JobRole` APIs & frontend cascading selectors | Zero hardcoded industries on frontend |
| **9** | Language System | English, Hindi, Gujarati, Hinglish selection & AI technical-term preservation rules | Language preference persists across API/UI |
| **10** | Resume Upload | PDF/DOCX validation, private storage, SHA-256 hash, authenticated download, delete/replace | Unauthorized access returns `403`/`404` |
| **11** | Resume Analysis | Celery PDF/DOCX text extraction, structured `ResumeAnalysis`, gap identification, UI report | Real skills/projects extracted into DB |
| **12** | Question Bank | Searchable, paginated, full-text indexed question bank with filters & detail views | Fast filtered queries across seeded data |
| **13** | AI Question Generation | `ai_engine` adapter, quota enforcement, deduplication, async generation, polling UI | Validated structured questions saved to DB |
| **14** | Question Study | Rich study view (detailed/simple/technical, examples, mistakes, tips), bookmarks, error reporting | Study actions persist per user |
| **15** | Reading History | Explicit Read/Unread tracking, timestamps, time-spent tracking, history page | Rendering list never auto-marks read |
| **16** | MCQ Mock Tests | Test builder, timed exam interface, mark-for-review, auto-submit, instant scoring | Accurate MCQ score calculation verified |
| **17** | Written Mock Tests | Written test runner, word count, draft save, question timer, submission | Written answers saved safely pre-grading |
| **18** | AI Answer Evaluation | Celery written evaluation rubric, factual vs style distinction, better sample answer | Multi-criteria scores & feedback stored |
| **19** | Result Analytics | Immutable `TestResult`, topic/difficulty breakdowns, attempt comparison, retry flow | Historical results immutable & chartable |
| **20** | User Dashboard | Unified candidate overview, KPIs, weak topics, next-step recommendations | All widgets powered by live DB queries |
| **21** | Admin Dashboard | Admin overview, user management, individual user drill-down, question moderation, taxonomy & plan CRUD | RBAC enforced (`Admin` vs `Super Admin`) |
| **22** | Subscription System | Configurable Free/Premium limits, backend quota guards, plan upgrade workflow & payment hooks | Quota bypass attempts blocked by backend |
| **23** | Notifications | Email templates + in-app notification bell for verification, test results, subscription events | Async notifications delivered & marked read |
| **24** | Security & Optimization | Security audit, N+1 query elimination, Redis caching, rate limits, upload/XSS hardening | Zero high-severity audit findings |
| **25** | Testing | Full backend pytest suite + frontend Vitest/Playwright E2E tests across failure scenarios | All CI tests passing |
| **26** | Deployment | Production `Dockerfile`, Nginx, Gunicorn, S3 media guide, backup scripts, deployment docs | Production-ready release checklist complete |
