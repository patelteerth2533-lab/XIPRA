# Database Entity Relationship Design (PostgreSQL)

This document defines the **32 normalized PostgreSQL models** required to power the **AI Interview Preparation Platform**. All primary keys use `UUID` (or `BigAutoField` where sequential ordering helps internal logs—`UUID` is used as the external public identifier on user-facing models to prevent IDOR enumeration).

---

## 1. Entity Relationship Diagrams

### 1.1 Identity, Taxonomy & Resume Domain

```mermaid
erDiagram
    User ||--|| UserProfile : has
    User }o--|| UserRole : assigned
    User ||--o{ UserSkill : possesses
    Skill ||--o{ UserSkill : tagged_in
    UserProfile }o--o| Industry : targets
    UserProfile }o--o| CareerField : targets
    UserProfile }o--o| JobRole : targets
    UserProfile }o--o| ExperienceLevel : has
    UserProfile }o--o| Language : prefers

    Industry ||--o{ CareerField : contains
    CareerField ||--o{ JobRole : contains

    User ||--o{ Resume : uploads
    Resume ||--o| ResumeAnalysis : produces
```

### 1.2 Question Bank, Study & Mock Testing Domain

```mermaid
erDiagram
    JobRole ||--o{ Question : categorizes
    QuestionCategory ||--o{ Question : classifies
    Language ||--o{ Question : written_in
    ExperienceLevel ||--o{ Question : targets
    Question ||--|| QuestionAnswer : has
    QuestionGenerationRequest ||--o{ Question : produces

    User ||--o{ PreparationSession : creates
    User ||--o{ UserQuestionProgress : tracks
    Question ||--o{ UserQuestionProgress : studied_by
    User ||--o{ BookmarkedQuestion : saves
    Question ||--o{ BookmarkedQuestion : bookmarked_in

    User ||--o{ MockTest : configures
    MockTest ||--o{ MockTestQuestion : contains
    Question ||--o{ MockTestQuestion : included_in
    MockTest ||--o{ TestAttempt : attempted_as
    User ||--o{ TestAttempt : takes
    TestAttempt ||--o{ UserTestAnswer : records
    TestAttempt ||--|| TestResult : summarizes
    UserTestAnswer ||--o{ AnswerEvaluation : graded_by
```

### 1.3 Subscriptions, Notifications & Audit Domain

```mermaid
erDiagram
    SubscriptionPlan ||--o{ UserSubscription : defines
    User ||--o{ UserSubscription : subscribes
    UserSubscription ||--o{ Payment : billed_via
    User ||--o{ ActivityLog : triggers
    User ||--o{ AIUsageLog : consumes
    User ||--o{ Notification : receives
```

---

## 2. Complete 32-Entity Schema Specification

### Group A: Users, Roles & Profiles

1. **`User`** (Custom `AbstractBaseUser` + `PermissionsMixin`)
   - `id` (UUID, PK), `email` (EmailField, unique, indexed), `full_name` (CharField 150), `phone_number` (CharField 20, nullable), `password` (hashed), `role` (FK -> `UserRole`), `account_status` (`ACTIVE`, `INACTIVE`, `SUSPENDED`, `PENDING_VERIFICATION`), `is_email_verified` (Boolean), `is_staff`, `is_superuser`, `last_login`, `created_at`, `updated_at`, `deleted_at` (soft delete).
2. **`UserRole`**
   - `id` (PK), `code` (unique: `NORMAL_USER`, `PREMIUM_USER`, `ADMIN`, `SUPER_ADMIN`), `name`, `description`, `permissions_json` (JSONB), `created_at`.
3. **`UserProfile`**
   - `id` (UUID, PK), `user` (OneToOne -> `User`), `profile_picture` (ImageField, nullable), `industry` (FK -> `Industry`, nullable), `career_field` (FK -> `CareerField`, nullable), `job_role` (FK -> `JobRole`, nullable), `experience_level` (FK -> `ExperienceLevel`, nullable), `preferred_language` (FK -> `Language`), `education` (TextField), `career_goals` (TextField), `bio` (TextField), `updated_at`.

### Group B: Industry, Career Taxonomy & Skills

4. **`Industry`**
   - `id` (UUID, PK), `name` (unique, 120), `slug` (unique), `description`, `icon`, `display_order` (Int), `is_active` (Boolean), `created_at`, `updated_at`, `deleted_at`.
5. **`CareerField`**
   - `id` (UUID, PK), `industry` (FK -> `Industry`), `name` (120), `slug`, `description`, `is_active`, `created_at`, `updated_at`, `deleted_at`.
   - *Unique constraint*: `(industry, slug)`.
6. **`JobRole`**
   - `id` (UUID, PK), `career_field` (FK -> `CareerField`), `name` (120), `slug`, `description`, `typical_skills` (JSONB), `is_active`, `created_at`, `updated_at`, `deleted_at`.
   - *Unique constraint*: `(career_field, slug)`.
7. **`ExperienceLevel`**
   - `id` (PK), `code` (`STUDENT`, `FRESHER`, `ENTRY`, `INTERMEDIATE`, `EXPERIENCED`, `SENIOR`), `name`, `min_years` (Int), `max_years` (Int, nullable), `display_order`, `is_active`.
8. **`Language`**
   - `id` (PK), `code` (`en`, `hi`, `gu`, `hinglish`), `name` (`English`, `Hindi`, `Gujarati`, `Hinglish`), `native_name`, `ai_instruction_hint` (TextField — instructs AI to keep technical keywords in English), `is_active`, `is_default`.
9. **`Skill`**
   - `id` (UUID, PK), `name` (unique, 100), `slug` (unique), `category` (`TECHNICAL`, `TOOL`, `DOMAIN`, `SOFT_SKILL`), `created_at`.
10. **`UserSkill`**
    - `id` (UUID, PK), `user` (FK -> `User`), `skill` (FK -> `Skill`), `proficiency` (`BEGINNER`, `INTERMEDIATE`, `ADVANCED`), `source` (`MANUAL`, `RESUME_EXTRACTED`), `created_at`.
    - *Unique constraint*: `(user, skill)`.

### Group C: Resume Upload & AI Analysis

11. **`Resume`**
    - `id` (UUID, PK), `user` (FK -> `User`), `original_filename` (255), `file` (FileField -> private storage path), `file_type` (`PDF`, `DOCX`), `file_size_bytes` (BigInt), `sha256_hash` (CharField 64), `is_active` (Boolean — current primary resume), `extraction_status` (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`), `raw_text` (TextField, encrypted/protected), `created_at`, `deleted_at`.
12. **`ResumeAnalysis`**
    - `id` (UUID, PK), `resume` (OneToOne -> `Resume`), `extracted_name` (150), `education_json` (JSONB), `skills_json` (JSONB), `technical_skills_json` (JSONB), `work_experience_json` (JSONB), `projects_json` (JSONB), `certifications_json` (JSONB), `achievements_json` (JSONB), `keywords_json` (JSONB), `missing_skills_json` (JSONB), `improvement_suggestions_json` (JSONB), `ai_model_used` (100), `analyzed_at`, `status` (`PENDING`, `COMPLETED`, `FAILED`), `error_message`.

### Group D: Question Bank & AI Generation

13. **`QuestionCategory`**
    - `id` (PK), `code` (`TECHNICAL`, `THEORETICAL`, `PRACTICAL`, `SCENARIO_BASED`, `PROJECT_BASED`, `PROBLEM_SOLVING`, `BEHAVIORAL`, `HR`, `COMMUNICATION`, `INDUSTRY_SPECIFIC`), `name`, `description`, `is_active`.
14. **`QuestionGenerationRequest`**
    - `id` (UUID, PK), `user` (FK -> `User`), `industry` (FK -> `Industry`), `career_field` (FK -> `CareerField`), `job_role` (FK -> `JobRole`), `experience_level` (FK -> `ExperienceLevel`), `language` (FK -> `Language`), `category` (FK -> `QuestionCategory`), `difficulty` (`EASY`, `MEDIUM`, `HARD`, `EXPERT`), `resume` (FK -> `Resume`, nullable), `requested_count` (Int), `generated_count` (Int), `status` (`PENDING`, `PROCESSING`, `COMPLETED`, `PARTIAL`, `FAILED`), `celery_task_id` (100), `error_message`, `created_at`, `completed_at`.
15. **`Question`**
    - `id` (UUID, PK), `industry` (FK -> `Industry`), `career_field` (FK -> `CareerField`), `job_role` (FK -> `JobRole`), `experience_level` (FK -> `ExperienceLevel`), `category` (FK -> `QuestionCategory`), `language` (FK -> `Language`), `difficulty` (`EASY`, `MEDIUM`, `HARD`, `EXPERT`), `title` (TextField), `normalized_hash` (CharField 64, indexed — duplicate detection), `question_type` (`STUDY`, `MCQ`, `WRITTEN`, `HYBRID`), `mcq_options_json` (JSONB, nullable — options + correct keys for MCQ mode), `related_skills_json` (JSONB), `source_type` (`AI_GENERATED`, `ADMIN_CURATED`, `RESUME_PERSONALIZED`), `generation_request` (FK -> `QuestionGenerationRequest`, nullable), `owner_user` (FK -> `User`, nullable — set if private resume-personalized question), `ai_model_used` (100, nullable), `review_status` (`PENDING_REVIEW`, `APPROVED`, `REJECTED`, `OUTDATED`, `DUPLICATE`), `reviewed_by` (FK -> `User`, nullable), `reviewed_at`, `report_count` (Int, default 0), `search_vector` (PostgreSQL `SearchVectorField`), `created_at`, `updated_at`, `deleted_at`.
    - *Indexes*: GIN on `search_vector`; B-tree on `(job_role_id, language_id, difficulty, review_status)`; `(owner_user_id, created_at DESC)`.
16. **`QuestionAnswer`**
    - `id` (UUID, PK), `question` (OneToOne -> `Question`), `detailed_answer` (TextField), `simple_explanation` (TextField), `technical_explanation` (TextField), `real_world_example` (TextField), `practical_example` (TextField), `code_example` (TextField, nullable), `common_mistakes` (TextField), `interview_tips` (TextField), `updated_at`.

### Group E: Preparation Sessions & Reading Progress

17. **`PreparationSession`**
    - `id` (UUID, PK), `user` (FK -> `User`), `title` (180), `industry` (FK -> `Industry`), `career_field` (FK -> `CareerField`), `job_role` (FK -> `JobRole`), `experience_level` (FK -> `ExperienceLevel`), `language` (FK -> `Language`), `resume` (FK -> `Resume`, nullable), `generation_request` (FK -> `QuestionGenerationRequest`, nullable), `total_questions` (Int), `created_at`, `last_accessed_at`.
18. **`UserQuestionProgress`**
    - `id` (UUID, PK), `user` (FK -> `User`), `question` (FK -> `Question`), `session` (FK -> `PreparationSession`, nullable), `is_read` (Boolean, default False), `read_count` (Int, default 0), `first_read_at` (DateTime, nullable), `last_read_at` (DateTime, nullable), `time_spent_seconds` (Int, default 0), `needs_revision` (Boolean, default False), `updated_at`.
    - *Unique constraint*: `(user, question)`.
    - *Index*: `(user_id, is_read, last_read_at DESC)`.
19. **`BookmarkedQuestion`**
    - `id` (UUID, PK), `user` (FK -> `User`), `question` (FK -> `Question`), `note` (TextField, blank=True), `created_at`.
    - *Unique constraint*: `(user, question)`.

### Group F: Mock Tests, Attempts & AI Evaluations

20. **`MockTest`**
    - `id` (UUID, PK), `user` (FK -> `User`), `title` (180), `test_type` (`MCQ`, `WRITTEN`), `industry` (FK -> `Industry`), `job_role` (FK -> `JobRole`), `language` (FK -> `Language`), `difficulty` (`EASY`, `MEDIUM`, `HARD`, `EXPERT`, `MIXED`), `categories_json` (JSONB), `question_count` (Int), `duration_minutes` (Int), `total_marks` (Decimal), `is_resume_based` (Boolean), `created_at`, `deleted_at`.
21. **`MockTestQuestion`**
    - `id` (UUID, PK), `mock_test` (FK -> `MockTest`), `question` (FK -> `Question`), `order_index` (Int), `marks` (Decimal, default 1.0).
    - *Unique constraint*: `(mock_test, question)`.
22. **`TestAttempt`** *(Immutable once `COMPLETED`)*
    - `id` (UUID, PK), `mock_test` (FK -> `MockTest`), `user` (FK -> `User`), `attempt_number` (Int), `status` (`IN_PROGRESS`, `SUBMITTED`, `EVALUATING`, `COMPLETED`, `EXPIRED`), `started_at`, `expires_at`, `submitted_at`, `time_taken_seconds` (Int), `is_auto_submitted` (Boolean).
    - *Index*: `(user_id, started_at DESC)`.
23. **`UserTestAnswer`**
    - `id` (UUID, PK), `attempt` (FK -> `TestAttempt`), `mock_test_question` (FK -> `MockTestQuestion`), `selected_options_json` (JSONB, nullable), `written_answer` (TextField, nullable), `word_count` (Int, default 0), `is_marked_for_review` (Boolean, default False), `time_spent_seconds` (Int, default 0), `is_correct` (Boolean, nullable), `marks_obtained` (Decimal, default 0), `answered_at`.
    - *Unique constraint*: `(attempt, mock_test_question)`.
24. **`TestResult`** *(Immutable summary record; corrections appended via audit/revision)*
    - `id` (UUID, PK), `attempt` (OneToOne -> `TestAttempt`), `total_questions` (Int), `correct_count` (Int), `incorrect_count` (Int), `unanswered_count` (Int), `total_marks` (Decimal), `obtained_marks` (Decimal), `percentage` (Decimal 5,2), `avg_time_per_question_seconds` (Decimal), `topic_breakdown_json` (JSONB), `difficulty_breakdown_json` (JSONB), `strong_topics_json` (JSONB), `weak_topics_json` (JSONB), `correction_note` (TextField, nullable), `calculated_at`.
25. **`AnswerEvaluation`**
    - `id` (UUID, PK), `user_test_answer` (FK -> `UserTestAnswer`), `version` (Int, default 1 — supports re-evaluation/correction without overwriting history), `accuracy_score` (Decimal 4,2), `technical_correctness_score` (Decimal 4,2), `completeness_score` (Decimal 4,2), `relevance_score` (Decimal 4,2), `clarity_score` (Decimal 4,2), `practical_understanding_score` (Decimal 4,2), `overall_score` (Decimal 5,2), `factual_vs_style_notes` (TextField), `feedback` (TextField), `suggested_improvements` (JSONB), `better_sample_answer` (TextField), `ai_model_used` (100), `evaluated_at`.

### Group G: Subscriptions, Payments, Logs & Platform Settings

26. **`SubscriptionPlan`**
    - `id` (UUID, PK), `code` (`FREE`, `PREMIUM_MONTHLY`, `PREMIUM_ANNUAL`), `name`, `description`, `price_monthly` (Decimal), `price_yearly` (Decimal), `currency` (CharField 3, default `USD`), `daily_ai_question_limit` (Int), `monthly_ai_question_limit` (Int), `max_questions_per_request` (Int), `monthly_mock_test_limit` (Int), `allow_advanced_resume_analysis` (Boolean), `allow_written_ai_evaluation` (Boolean), `allow_advanced_analytics` (Boolean), `allow_ai_interview_simulation` (Boolean), `is_active` (Boolean), `created_at`, `updated_at`.
27. **`UserSubscription`**
    - `id` (UUID, PK), `user` (FK -> `User`), `plan` (FK -> `SubscriptionPlan`), `status` (`ACTIVE`, `EXPIRED`, `CANCELLED`, `TRIAL`), `starts_at`, `ends_at` (nullable for perpetual Free), `auto_renew` (Boolean), `created_at`, `updated_at`.
28. **`Payment`**
    - `id` (UUID, PK), `user` (FK -> `User`), `subscription` (FK -> `UserSubscription`), `amount` (Decimal), `currency` (CharField 3), `provider` (`STRIPE`, `RAZORPAY`, `MANUAL_ADMIN`), `provider_transaction_id` (255, nullable), `status` (`PENDING`, `SUCCEEDED`, `FAILED`, `REFUNDED`), `metadata_json` (JSONB), `created_at`.
29. **`ActivityLog`**
    - `id` (BigAutoField, PK), `user` (FK -> `User`, nullable), `actor` (FK -> `User`, nullable — tracks Admin actions on a user), `event_type` (100, indexed — e.g., `LOGIN_SUCCESS`, `RESUME_UPLOADED`, `TEST_SUBMITTED`, `ROLE_CHANGED`), `entity_type` (80), `entity_id` (100), `ip_address` (GenericIPAddressField, nullable), `user_agent` (TextField), `metadata_json` (JSONB), `created_at` (indexed).
30. **`AIUsageLog`**
    - `id` (BigAutoField, PK), `user` (FK -> `User`, nullable), `feature` (`QUESTION_GEN`, `RESUME_ANALYSIS`, `ANSWER_EVALUATION`, `RECOMMENDATIONS`, `MOCK_INTERVIEW`), `provider` (50), `model_name` (100), `prompt_tokens` (Int), `completion_tokens` (Int), `total_tokens` (Int), `estimated_cost_usd` (Decimal 10,6), `latency_ms` (Int), `status` (`SUCCESS`, `RATE_LIMITED`, `FAILED`), `error_detail` (TextField), `created_at` (indexed).
31. **`Notification`**
    - `id` (UUID, PK), `user` (FK -> `User`), `category` (`AUTH`, `TEST_RESULT`, `SUBSCRIPTION`, `SYSTEM`, `REMINDER`), `title` (200), `message` (TextField), `action_url` (255, blank=True), `is_read` (Boolean, default False), `email_sent` (Boolean, default False), `created_at`.
32. **`SystemSetting`**
    - `id` (PK), `key` (unique, 120), `value_json` (JSONB), `description`, `is_public` (Boolean, default False), `updated_by` (FK -> `User`, nullable), `updated_at`.
