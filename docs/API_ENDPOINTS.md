# API Endpoint Planning (`/api/v1/`)

All API endpoints follow REST conventions using Django REST Framework, enforcing JSON payloads, standard HTTP status codes, pagination (`?page=1&page_size=20`), filtering, and sorting.

---

## 1. Standard Response & Error Format

### Success Paginated Response (`200 OK`)
```json
{
  "count": 140,
  "next": "/api/v1/questions/?page=2",
  "previous": null,
  "results": []
}
```

### Error Response (`400` / `401` / `403` / `404` / `429`)
```json
{
  "error": {
    "code": "QUOTA_EXCEEDED",
    "message": "Daily AI question generation limit reached for your Free plan.",
    "details": {
      "limit": 20,
      "used": 20
    }
  }
}
```

---

## 2. Authentication & Profile Endpoints

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register/` | Public | Register candidate, assign `NORMAL_USER` + Free plan, send verification email |
| `POST` | `/api/v1/auth/verify-email/` | Public | Verify email using signed token |
| `POST` | `/api/v1/auth/resend-verification/` | Public | Throttled resend of verification link |
| `POST` | `/api/v1/auth/login/` | Public | Authenticate credentials, return Access JWT + set HttpOnly Refresh cookie |
| `POST` | `/api/v1/auth/token/refresh/` | Public (Cookie) | Rotate refresh token & issue new Access JWT |
| `POST` | `/api/v1/auth/logout/` | Authenticated | Blacklist refresh token & clear cookie |
| `POST` | `/api/v1/auth/forgot-password/` | Public | Request password reset token via email |
| `POST` | `/api/v1/auth/reset-password/` | Public | Set new password with valid reset token |
| `GET` | `/api/v1/profile/` | Authenticated | Get current user profile, career target, skills, & active subscription |
| `PATCH` | `/api/v1/profile/` | Authenticated | Update name, phone, industry, field, role, experience, language, education, goals |
| `POST` | `/api/v1/profile/avatar/` | Authenticated | Upload/replace profile picture (validated image) |
| `PUT` | `/api/v1/profile/skills/` | Authenticated | Update candidate skills list |
| `POST` | `/api/v1/profile/change-password/` | Authenticated | Change password & revoke existing refresh tokens |

---

## 3. Dynamic Taxonomy & Search Endpoints

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/taxonomy/industries/` | Public | List active industries (`?search=`) |
| `GET` | `/api/v1/taxonomy/industries/{id}/fields/` | Public | List active career fields for an industry |
| `GET` | `/api/v1/taxonomy/fields/{id}/roles/` | Public | List active job roles for a career field |
| `GET` | `/api/v1/taxonomy/experience-levels/` | Public | List experience levels |
| `GET` | `/api/v1/taxonomy/languages/` | Public | List supported preparation languages |
| `GET` | `/api/v1/taxonomy/categories/` | Public | List question categories |
| `GET` | `/api/v1/taxonomy/skills/` | Authenticated | Autocomplete/search skill catalog |

---

## 4. Resume Upload & Analysis Endpoints

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/resumes/` | Authenticated (Owner) | List user's uploaded resumes and analysis status |
| `POST` | `/api/v1/resumes/upload/` | Authenticated | Upload PDF/DOCX resume; triggers async extraction & AI analysis |
| `GET` | `/api/v1/resumes/{id}/` | Authenticated (Owner) | Resume metadata + extracted structured `ResumeAnalysis` |
| `GET` | `/api/v1/resumes/{id}/download/` | Authenticated (Owner) | Authorized private file download |
| `POST` | `/api/v1/resumes/{id}/reanalyze/` | Authenticated (Owner) | Re-run missing skill & improvement analysis (plan gated) |
| `DELETE` | `/api/v1/resumes/{id}/` | Authenticated (Owner) | Soft-delete/remove resume and revoke file |

---

## 5. Question Generation & Study Endpoints

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/questions/generate/` | Authenticated | Validate subscription quota & enqueue async AI question generation (`202 Accepted`) |
| `GET` | `/api/v1/questions/generate/{request_id}/` | Authenticated (Owner) | Poll generation status & progress |
| `GET` | `/api/v1/questions/` | Authenticated | Search & filter question bank (`industry`, `role`, `difficulty`, `category`, `language`, `is_read`, `bookmarked`, `search`) |
| `GET` | `/api/v1/questions/{id}/` | Authenticated | Full question details (detailed answer, simple/technical explanation, examples, common mistakes, tips, related questions) |
| `POST` | `/api/v1/questions/{id}/read/` | Authenticated | Explicitly mark question as Read & record timestamp/session progress |
| `POST` | `/api/v1/questions/{id}/unread/` | Authenticated | Mark question as Unread |
| `POST` | `/api/v1/questions/{id}/bookmark/` | Authenticated | Toggle bookmark / save for revision with optional note |
| `POST` | `/api/v1/questions/{id}/report/` | Authenticated | Report inaccurate or outdated answer for admin review |
| `GET` | `/api/v1/study/sessions/` | Authenticated (Owner) | List user's preparation sessions |
| `GET` | `/api/v1/study/history/` | Authenticated (Owner) | Chronological question reading history with timestamps |

---

## 6. Mock Test & Evaluation Endpoints

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/mock-tests/` | Authenticated (Owner) | List user's configured mock tests |
| `POST` | `/api/v1/mock-tests/` | Authenticated | Create custom MCQ or Written mock test (enforces plan test limits) |
| `POST` | `/api/v1/mock-tests/{id}/attempts/` | Authenticated (Owner) | Start a new timed `TestAttempt` |
| `GET` | `/api/v1/mock-tests/attempts/{attempt_id}/` | Authenticated (Owner) | Fetch test questions (without correct answers during active attempt) & timer state |
| `PATCH` | `/api/v1/mock-tests/attempts/{attempt_id}/answer/` | Authenticated (Owner) | Save/update answer (`selected_options` or `written_answer`, `is_marked_for_review`) |
| `POST` | `/api/v1/mock-tests/attempts/{attempt_id}/submit/` | Authenticated (Owner) | Submit attempt; auto-grades MCQ immediately or queues Celery AI evaluation for Written tests |
| `GET` | `/api/v1/mock-tests/attempts/{attempt_id}/result/` | Authenticated (Owner) | Immutable result breakdown, topic/difficulty analytics, and written AI feedback |
| `GET` | `/api/v1/mock-tests/attempts/` | Authenticated (Owner) | List historical attempts for comparison & retry |

---

## 7. User Dashboard, Analytics, Subscriptions & Notifications

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/analytics/dashboard/` | Authenticated | Overview KPIs (generated, read, bookmarked, mock tests, avg/best score, weak topics, next steps) |
| `GET` | `/api/v1/analytics/performance/` | Authenticated | Longitudinal score trends, topic mastery, difficulty performance |
| `GET` | `/api/v1/subscriptions/plans/` | Public | List active Free & Premium plans and feature limits |
| `GET` | `/api/v1/subscriptions/me/` | Authenticated | Current user plan, remaining AI/test quotas, billing history |
| `POST` | `/api/v1/subscriptions/upgrade/` | Authenticated | Initiate plan upgrade (configurable payment gateway hook) |
| `GET` | `/api/v1/notifications/` | Authenticated | List user's in-app notifications |
| `POST` | `/api/v1/notifications/{id}/read/` | Authenticated | Mark notification as read |

---

## 8. Admin & Super Admin Endpoints (`/api/v1/admin/`)

All `/api/v1/admin/` routes require `IsAdminUserRole` (`ADMIN` or `SUPER_ADMIN`). Role-management and security configuration routes require `IsSuperAdminRole`.

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/overview/` | Admin | Platform KPIs (users, active/inactive, free/premium, questions, tests, AI usage) |
| `GET` | `/api/v1/admin/users/` | Admin | Search, filter, sort all users |
| `GET` | `/api/v1/admin/users/{id}/` | Admin | Complete user drill-down (profile, career, resume history, reading timestamps, test attempts, activity) |
| `PATCH` | `/api/v1/admin/users/{id}/status/` | Admin | Activate, deactivate, or suspend user account |
| `PATCH` | `/api/v1/admin/users/{id}/role/` | **Super Admin** | Promote/demote user roles (`ADMIN` management restricted to Super Admin) |
| `GET/POST/PATCH/DELETE` | `/api/v1/admin/industries/` | Admin | Manage industries (`CareerField` & `JobRole` endpoints follow same pattern) |
| `GET/POST/PATCH/DELETE` | `/api/v1/admin/questions/` | Admin | Full question bank CRUD + AI review queue (`?review_status=PENDING_REVIEW`) |
| `POST` | `/api/v1/admin/questions/{id}/moderate/` | Admin | Approve, reject, mark outdated, or flag duplicate |
| `GET/POST/PATCH` | `/api/v1/admin/plans/` | Admin | Create/edit subscription plans, limits, and premium feature flags |
| `GET` | `/api/v1/admin/analytics/reports/` | Admin | Date-filtered charts & CSV/JSON export for registrations, tests, AI usage |
| `GET` | `/api/v1/admin/logs/activity/` | Admin | Searchable platform `ActivityLog` |
| `GET` | `/api/v1/admin/logs/ai-usage/` | Admin | AI token/cost/failure telemetry |
| `GET/PATCH` | `/api/v1/admin/settings/` | **Super Admin** | Manage global `SystemSetting` and security parameters |
