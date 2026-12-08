import { useEffect, useState } from "react";
import { extractErrorMessage } from "../../api/client";
import { adminApi } from "../../api/services";
import { AccessibleTable, AlertBanner, Badge, Card, Spinner } from "../../components/UI";

export default function AdminContentPage() {
  const [tab, setTab] = useState("industries");
  const [industries, setIndustries] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [plans, setPlans] = useState([]);
  const [logs, setLogs] = useState([]);
  const [aiLogs, setAiLogs] = useState([]);
  const [newIndName, setNewIndName] = useState("");
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState({ type: "", message: "" });

  const loadAll = () => {
    setLoading(true);
    Promise.all([
      adminApi.industries(),
      adminApi.questions(),
      adminApi.plans(),
      adminApi.activityLogs(),
      adminApi.aiUsageLogs(),
    ])
      .then(([indRes, qRes, planRes, logRes, aiRes]) => {
        setIndustries(indRes.data?.results || indRes.data || []);
        setQuestions(qRes.data?.results || qRes.data || []);
        setPlans(planRes.data?.results || planRes.data || []);
        setLogs(logRes.data?.results || logRes.data || []);
        setAiLogs(aiRes.data?.results || aiRes.data || []);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAddIndustry = async (e) => {
    e.preventDefault();
    try {
      const slug = newIndName.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
      await adminApi.createIndustry({ name: newIndName, slug, is_active: true });
      setNewIndName("");
      setBanner({ type: "success", message: "Industry added to taxonomy." });
      loadAll();
    } catch (err) {
      setBanner({ type: "error", message: extractErrorMessage(err) });
    }
  };

  const handleModerate = async (qId, reviewStatus) => {
    await adminApi.moderateQuestion(qId, reviewStatus);
    setBanner({ type: "success", message: `Question marked ${reviewStatus}.` });
    loadAll();
  };

  const handleScanDuplicates = async () => {
    const res = await adminApi.scanDuplicates();
    setBanner({ type: "success", message: `Duplicate scan complete: ${res.data.flagged_duplicates} duplicate(s) flagged safely.` });
    loadAll();
  };

  const handleUpdatePlanLimit = async (plan, field, value) => {
    await adminApi.updatePlan(plan.id, { [field]: Number(value) });
    setBanner({ type: "success", message: `Updated ${plan.name} limit.` });
    loadAll();
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Content, Taxonomy &amp; Subscription Governance</h1>
        <p className="text-sm text-slate-600">Manage industries, moderate AI-generated questions, tune plan quotas, and inspect system telemetry.</p>
      </div>

      <AlertBanner type={banner.type || "error"} message={banner.message} />

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          ["industries", `Industries (${industries.length})`],
          ["questions", `Questions (${questions.length})`],
          ["plans", `Subscription Plans (${plans.length})`],
          ["logs", "Activity & AI Logs"],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`rounded-lg px-4 py-2 text-xs font-semibold ${
              tab === key ? "bg-navy-900 text-white" : "bg-white text-slate-600 border border-slate-200"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "industries" && (
        <div className="space-y-4">
          <Card>
            <form onSubmit={handleAddIndustry} className="flex flex-wrap gap-3">
              <input
                required
                aria-label="New industry name"
                value={newIndName}
                onChange={(e) => setNewIndName(e.target.value)}
                placeholder="Add new industry category..."
                className="flex-1 min-w-[220px] rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button type="submit" className="rounded-lg bg-electric-600 px-4 py-2 text-sm font-semibold text-white">
                Add Industry
              </button>
            </form>
          </Card>
          <AccessibleTable
            caption="Industries catalog"
            rows={industries}
            columns={[
              { key: "name", label: "Industry Name" },
              { key: "slug", label: "Slug" },
              { key: "is_active", label: "Active", render: (r) => <Badge tone={r.is_active ? "green" : "slate"}>{r.is_active ? "Active" : "Inactive"}</Badge> },
            ]}
          />
        </div>
      )}

      {tab === "questions" && (
        <div className="space-y-3">
          <div className="flex justify-end">
            <button type="button" onClick={handleScanDuplicates} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50">
              Scan &amp; Flag Duplicates Safely
            </button>
          </div>
          <AccessibleTable
            caption="Question bank moderation"
            rows={questions}
            columns={[
              { key: "title", label: "Question (English)", render: (q) => <span className="line-clamp-2 max-w-md">{q.title}</span> },
              { key: "job_role_name", label: "Role" },
              { key: "difficulty", label: "Difficulty" },
              { key: "review_status", label: "Status", render: (q) => <Badge tone={q.review_status === "APPROVED" ? "green" : "amber"}>{q.review_status}</Badge> },
              {
                key: "moderate",
                label: "Moderate",
                render: (q) => (
                  <select
                    aria-label={`Moderate question ${q.id}`}
                    value={q.review_status}
                    onChange={(e) => handleModerate(q.id, e.target.value)}
                    className="rounded border border-slate-300 px-2 py-1 text-xs"
                  >
                    <option value="APPROVED">Approve</option>
                    <option value="PENDING_REVIEW">Pending Review</option>
                    <option value="REJECTED">Reject</option>
                    <option value="OUTDATED">Outdated</option>
                    <option value="DUPLICATE">Duplicate</option>
                  </select>
                ),
              },
            ]}
          />
        </div>
      )}

      {tab === "plans" && (
        <div className="grid gap-5 md:grid-cols-2">
          {plans.map((p) => (
            <Card key={p.id} className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-bold text-navy-900">{p.name} ({p.code})</h2>
                <Badge tone="blue">${p.price_monthly}/mo</Badge>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <label className="block font-medium text-slate-600">Daily Practice Limit</label>
                  <input
                    type="number"
                    defaultValue={p.daily_practice_limit}
                    onBlur={(e) => handleUpdatePlanLimit(p, "daily_practice_limit", e.target.value)}
                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-600">Daily AI Question Limit</label>
                  <input
                    type="number"
                    defaultValue={p.daily_ai_question_limit}
                    onBlur={(e) => handleUpdatePlanLimit(p, "daily_ai_question_limit", e.target.value)}
                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-600">Monthly Mock Test Limit</label>
                  <input
                    type="number"
                    defaultValue={p.monthly_mock_test_limit}
                    onBlur={(e) => handleUpdatePlanLimit(p, "monthly_mock_test_limit", e.target.value)}
                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-600">Monthly Resume Limit</label>
                  <input
                    type="number"
                    defaultValue={p.monthly_resume_analysis_limit}
                    onBlur={(e) => handleUpdatePlanLimit(p, "monthly_resume_analysis_limit", e.target.value)}
                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5"
                  />
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {tab === "logs" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <AccessibleTable
            caption="Recent system activity logs"
            rows={logs.slice(0, 20)}
            columns={[
              { key: "event_type", label: "Event" },
              { key: "user_email", label: "User", render: (r) => r.user_email || "System" },
              { key: "created_at", label: "Timestamp", render: (r) => new Date(r.created_at).toLocaleString() },
            ]}
          />
          <AccessibleTable
            caption="Recent AI usage telemetry"
            rows={aiLogs.slice(0, 20)}
            columns={[
              { key: "feature", label: "Feature" },
              { key: "model_name", label: "Model" },
              { key: "total_tokens", label: "Tokens" },
              { key: "status", label: "Status", render: (r) => <Badge tone={r.status === "SUCCESS" ? "green" : "red"}>{r.status}</Badge> },
            ]}
          />
        </div>
      )}
    </div>
  );
}
