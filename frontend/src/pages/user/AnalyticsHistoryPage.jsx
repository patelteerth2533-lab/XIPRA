import { useEffect, useState } from "react";
import { Line, LineChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link } from "react-router-dom";
import { extractErrorMessage } from "../../api/client";
import { analyticsApi, studyApi, subscriptionApi } from "../../api/services";
import { AccessibleTable, AlertBanner, Badge, Card, Spinner } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

export function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsApi
      .performance()
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-navy-900">Performance Analytics</h1>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-base font-bold text-navy-900">Score Trend Over Mock Tests (%)</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.score_trend}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Line type="monotone" dataKey="percentage" stroke="#2563eb" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card>
          <h2 className="text-base font-bold text-navy-900">Average Score by Topic (%)</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.topic_performance}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="topic" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Bar dataKey="avg_percentage" fill="#0c1836" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}

export function ReadingHistoryPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    studyApi
      .history()
      .then((res) => setRows(res.data?.results || res.data || []))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner />;

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold text-navy-900">Verified Question Reading History</h1>
      <AccessibleTable
        caption="Questions explicitly marked as read with timestamps"
        columns={[
          { key: "question_title", label: "Question" },
          { key: "job_role_name", label: "Job Role" },
          { key: "category_name", label: "Category" },
          { key: "difficulty", label: "Difficulty", render: (r) => <Badge tone="blue">{r.difficulty}</Badge> },
          { key: "read_count", label: "Read Count" },
          { key: "last_read_at", label: "Last Read", render: (r) => new Date(r.last_read_at).toLocaleString() },
        ]}
        rows={rows}
        emptyText="No questions marked as read yet."
      />
    </div>
  );
}

export function BookmarksPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    studyApi
      .bookmarks()
      .then((res) => setItems(res.data?.results || res.data || []))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner />;

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-navy-900">Bookmarked Questions</h1>
        <Link to="/dashboard/questions" className="text-sm font-semibold text-electric-600 hover:underline">Open Study Workspace &rarr;</Link>
      </div>
      <div className="space-y-3">
        {items.length === 0 ? (
          <Card className="py-10 text-center text-sm text-slate-500">No bookmarked questions yet.</Card>
        ) : (
          items.map((b) => (
            <Card key={b.id}>
              <div className="flex items-center gap-2">
                <Badge tone="blue">{b.question.job_role_name}</Badge>
                <Badge tone="amber">{b.question.difficulty}</Badge>
              </div>
              <p className="mt-2 font-semibold text-navy-900">{b.question.title}</p>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}

export function SubscriptionPage() {
  const { refreshProfile } = useAuth();
  const [plans, setPlans] = useState([]);
  const [me, setMe] = useState(null);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState({ type: "", message: "" });

  const load = () => {
    Promise.all([subscriptionApi.plans(), subscriptionApi.me()])
      .then(([pRes, mRes]) => {
        setPlans(pRes.data || []);
        setMe(mRes.data);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleSelectPlan = async (planId) => {
    try {
      const res = await subscriptionApi.upgrade(planId, "MONTHLY");
      setStatus({ type: "success", message: res.data.message });
      await refreshProfile();
      load();
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-navy-900">Subscription &amp; Quotas</h1>
      <AlertBanner type={status.type || "error"} message={status.message} />

      {me?.subscription && (
        <Card className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-4">
            <div><p className="text-xs text-slate-500">Active Plan</p><p className="font-bold text-navy-900">{me.subscription.plan_name}</p></div>
            <div><p className="text-xs text-slate-500">Practice Today (Remaining)</p><p className="font-bold">{me.subscription.remaining?.daily_practice_remaining} / {me.subscription.limits.daily_practice_limit}</p></div>
            <div><p className="text-xs text-slate-500">AI Questions Today</p><p className="font-bold">{me.subscription.usage.daily_questions_used} / {me.subscription.limits.daily_ai_question_limit}</p></div>
            <div><p className="text-xs text-slate-500">Mock Tests (Monthly)</p><p className="font-bold">{me.subscription.usage.monthly_mock_tests_used} / {me.subscription.limits.monthly_mock_test_limit}</p></div>
          </div>
          <div className="flex flex-wrap gap-6 border-t border-slate-100 pt-3 text-xs text-slate-600">
            <span><strong>Resume Analyses:</strong> {me.subscription.usage.monthly_resume_analysis_used} / {me.subscription.limits.monthly_resume_analysis_limit}</span>
            <span><strong>Bookmarks:</strong> {me.subscription.usage.bookmarks_used} / {me.subscription.limits.max_bookmarks}</span>
            <span><strong>Daily Reset:</strong> {new Date(me.subscription.daily_reset_at).toLocaleString()}</span>
            <span><strong>Monthly Reset:</strong> {new Date(me.subscription.monthly_reset_at).toLocaleString()}</span>
          </div>
        </Card>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        {plans.map((p) => {
          const isCurrent = me?.subscription?.plan_code === p.code;
          return (
            <Card key={p.id} className={isCurrent ? "border-electric-600 ring-1 ring-electric-600" : ""}>
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-navy-900">{p.name}</h2>
                <span className="text-xl font-extrabold text-navy-900">${p.price_monthly}/mo</span>
              </div>
              <p className="mt-2 text-sm text-slate-600">{p.description}</p>
              <ul className="mt-4 space-y-1 text-xs text-slate-600">
                <li>• {p.daily_practice_limit} practice questions / day</li>
                <li>• {p.daily_ai_question_limit} AI generated questions / day</li>
                <li>• {p.monthly_mock_test_limit} mock tests &amp; {p.monthly_resume_analysis_limit} resume analyses / month</li>
                <li>• {p.max_bookmarks} bookmarks &amp; {p.max_learning_roadmaps < 0 ? "Unlimited" : p.max_learning_roadmaps} roadmaps</li>
              </ul>
              <button
                type="button"
                disabled={isCurrent}
                onClick={() => handleSelectPlan(p.id)}
                className="mt-5 w-full rounded-lg bg-navy-900 py-2 text-sm font-semibold text-white disabled:bg-slate-200 disabled:text-slate-600"
              >
                {isCurrent ? "Current Plan" : p.code === "FREE" ? "Switch to Free Plan" : `Request Upgrade to ${p.name}`}
              </button>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
