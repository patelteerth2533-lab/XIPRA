# Authentication, RBAC & Security Architecture

## 1. Authentication Lifecycle

The platform uses stateless **JWT Access Tokens** paired with **HttpOnly Rotating Refresh Tokens** (`djangorestframework-simplejwt` + token blacklist).

### 1.1 Flows
1. **Registration (`POST /api/v1/auth/register/`)**:
   - Validates unique email, password strength (`AUTH_PASSWORD_VALIDATORS`), and password confirmation.
   - Hashes password using **Argon2** (`Argon2PasswordHasher` primary, `PBKDF2PasswordHasher` fallback).
   - Creates `User` (`account_status = PENDING_VERIFICATION`), `UserProfile`, and assigns default `FREE` `UserSubscription`.
   - Enqueues verification email with HMAC-signed time-limited token (24h expiry).
2. **Login (`POST /api/v1/auth/login/`)**:
   - Rejects `SUSPENDED` or `INACTIVE` accounts with explicit, non-leaking error codes.
   - Enforces IP + email brute-force throttling via Redis (`5/min` on login).
   - Issues short-lived **Access Token (15 min)** in JSON response and **Refresh Token (7 days)** in an `HttpOnly`, `SameSite=Lax`, `Secure` (in prod) cookie.
   - Updates `last_login` and records `LOGIN_SUCCESS` in `ActivityLog`.
3. **Token Refresh & Logout**:
   - Refresh rotates the token and blacklists the previous refresh token (`ROTATE_REFRESH_TOKENS = True`, `BLACKLIST_AFTER_ROTATION = True`).
   - Logout blacklists the active refresh token and clears the cookie.
4. **Forgot / Reset Password**:
   - Always returns `200 OK` on `/forgot-password/` regardless of email existence to prevent user enumeration.
   - Password reset invalidates all active refresh tokens for that user.

---

## 2. Role-Based Access Control (RBAC) & Object Permissions

Backend DRF permission classes are the **single source of truth**:

1. **`IsVerifiedActiveUser`**: Requires `is_authenticated`, `account_status == ACTIVE`, and `is_email_verified == True`.
2. **`IsOwnerOrAdmin`**: Enforces `obj.user_id == request.user.id` for private resources (`Resume`, `TestAttempt`, `PreparationSession`, `UserQuestionProgress`, `BookmarkedQuestion`, `Notification`).
3. **`HasSubscriptionFeature(feature_flag)`**: Queries the user's active `UserSubscription.plan` on the backend before allowing advanced resume analysis, higher question quantities, or written AI evaluations.
4. **`IsAdminUserRole`**: Grants access to `/api/v1/admin/*` only if `user.role.code in ("ADMIN", "SUPER_ADMIN")`.
5. **`IsSuperAdminRole`**: Restricts role assignment, admin account creation/suspension, and system security settings strictly to `SUPER_ADMIN`.

### Privacy Guarantees
- Private resume-generated questions (`Question.owner_user != null`) are excluded from global public question queries of other users.
- Admins inspecting a user's activity see metadata, extracted skills, and evaluations, with all administrative inspections recorded in `ActivityLog`.
- Frontend route guards (`<ProtectedRoute requiredRoles={...} />`) improve UX only; every API endpoint independently enforces permissions.

---

## 3. Application Security Controls

| Threat Vector | Mitigation Implemented |
| :--- | :--- |
| **SQL Injection** | Django ORM parameterized queries; zero raw string-interpolated SQL. |
| **XSS / Stored Script Injection** | React automatic escaping; backend input sanitization on rich fields; strict `Content-Security-Policy` headers in production. |
| **CSRF** | Cookie-based refresh endpoints validate Origin/Referer & CSRF token or SameSite policy; Bearer header auth on API calls. |
| **Malicious File Uploads** | `.pdf`/`.docx` allowlist, magic-byte inspection, 5 MB cap, UUID filenames, no executable permissions on media directory, private authenticated download endpoint. |
| **API Abuse / AI Cost Drain** | DRF `AnonRateThrottle` & `UserRateThrottle` backed by Redis + transactional subscription quota locking (`select_for_update`). |
| **Prompt Injection via Resume/Answers** | Resume text and user answers are wrapped in explicit XML/delimiter blocks inside system prompts; LLM output is validated through strict JSON schemas. |
| **Secret Leakage** | All keys (`SECRET_KEY`, `DATABASE_URL`, `AI_API_KEY`, `EMAIL_HOST_PASSWORD`) loaded via environment variables; `.env` gitignored. |
