import { api } from "./client";

export const authApi = {
  register: (formData) => api.post("/auth/register/", formData),
  verifyEmail: (token) => api.post("/auth/verify-email/", { token }),
  resendVerification: (email) => api.post("/auth/resend-verification/", { email }),
  login: (email, password) => api.post("/auth/login/", { email, password }),
  logout: () => api.post("/auth/logout/", {}),
  forgotPassword: (email) => api.post("/auth/forgot-password/", { email }),
  resetPassword: (data) => api.post("/auth/reset-password/", data),
};

export const profileApi = {
  get: () => api.get("/profile/"),
  update: (data) => api.patch("/profile/", data),
  uploadAvatar: (file) => {
    const fd = new FormData();
    fd.append("profile_picture", file);
    return api.post("/profile/avatar/", fd);
  },
  updateSkills: (skills) => api.put("/profile/skills/", { skills }),
  changePassword: (data) => api.post("/profile/change-password/", data),
};

export const taxonomyApi = {
  industries: () => api.get("/taxonomy/industries/"),
  fields: (industryId) => api.get(`/taxonomy/industries/${industryId}/fields/`),
  roles: (fieldId) => api.get(`/taxonomy/fields/${fieldId}/roles/`),
  experienceLevels: () => api.get("/taxonomy/experience-levels/"),
  languages: () => api.get("/taxonomy/languages/"),
  categories: () => api.get("/taxonomy/categories/"),
};

export const resumeApi = {
  list: () => api.get("/resumes/"),
  upload: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return api.post("/resumes/upload/", fd);
  },
  remove: (id) => api.delete(`/resumes/${id}/`),
  reanalyze: (id) => api.post(`/resumes/${id}/reanalyze/`),
  downloadUrl: (id) => `${import.meta.env.VITE_API_BASE_URL || "/api/v1"}/resumes/${id}/download/`,
};

export const questionApi = {
  generate: (payload) => api.post("/questions/generate/", payload),
  generationRequests: () => api.get("/questions/generate/requests/"),
  list: (params) => api.get("/questions/", { params }),
  detail: (id, lang) => api.get(`/questions/${id}/`, { params: lang ? { lang } : {} }),
  markRead: (id, time_spent_seconds = 30) => api.post(`/questions/${id}/read/`, { time_spent_seconds }),
  markUnread: (id) => api.post(`/questions/${id}/unread/`),
  toggleBookmark: (id, payload = {}) => api.post(`/questions/${id}/bookmark/`, payload),
  report: (id, reason) => api.post(`/questions/${id}/report/`, { reason }),
};

export const studyApi = {
  sessions: () => api.get("/study/sessions/"),
  history: () => api.get("/study/history/"),
  bookmarks: () => api.get("/study/bookmarks/"),
};

export const mockTestApi = {
  list: () => api.get("/mock-tests/"),
  create: (payload) => api.post("/mock-tests/", payload),
  startAttempt: (testId) => api.post(`/mock-tests/${testId}/attempts/`, {}),
  attempts: () => api.get("/mock-tests/attempts/"),
  attemptDetail: (attemptId) => api.get(`/mock-tests/attempts/${attemptId}/`),
  saveAnswer: (attemptId, payload) => api.patch(`/mock-tests/attempts/${attemptId}/answer/`, payload),
  submit: (attemptId, is_auto_submitted = false) =>
    api.post(`/mock-tests/attempts/${attemptId}/submit/`, { is_auto_submitted }),
  result: (attemptId) => api.get(`/mock-tests/attempts/${attemptId}/result/`),
};

export const analyticsApi = {
  dashboard: () => api.get("/analytics/dashboard/"),
  performance: () => api.get("/analytics/performance/"),
};

export const subscriptionApi = {
  plans: () => api.get("/subscriptions/plans/"),
  me: () => api.get("/subscriptions/me/"),
  upgrade: (plan_id, billing_cycle) => api.post("/subscriptions/upgrade/", { plan_id, billing_cycle }),
};

export const notificationApi = {
  list: () => api.get("/notifications/"),
  markRead: (id) => api.post(`/notifications/${id}/read/`),
  markAllRead: () => api.post("/notifications/read-all/"),
};

export const adminApi = {
  overview: () => api.get("/admin/overview/"),
  users: (params) => api.get("/admin/users/", { params }),
  userDetail: (id) => api.get(`/admin/users/${id}/`),
  updateUserStatus: (id, account_status) => api.patch(`/admin/users/${id}/status/`, { account_status }),
  updateUserRole: (id, role_code) => api.patch(`/admin/users/${id}/role/`, { role_code }),
  industries: () => api.get("/admin/industries/"),
  createIndustry: (data) => api.post("/admin/industries/", data),
  deleteIndustry: (id) => api.delete(`/admin/industries/${id}/`),
  questions: (params) => api.get("/admin/questions/", { params }),
  moderateQuestion: (id, review_status) => api.post(`/admin/questions/${id}/moderate/`, { review_status }),
  scanDuplicates: () => api.post("/admin/questions/scan-duplicates/"),
  plans: () => api.get("/admin/plans/"),
  updatePlan: (id, data) => api.patch(`/admin/plans/${id}/`, data),
  manageSubscription: (userId, data) => api.post(`/admin/subscriptions/${userId}/manage/`, data),
  aiPrompts: () => api.get("/admin/ai/prompts/"),
  aiSettings: () => api.get("/admin/ai/settings/"),
  reports: (params) => api.get("/admin/analytics/reports/", { params }),
  activityLogs: () => api.get("/admin/logs/activity/"),
  aiUsageLogs: () => api.get("/admin/logs/ai-usage/"),
};
