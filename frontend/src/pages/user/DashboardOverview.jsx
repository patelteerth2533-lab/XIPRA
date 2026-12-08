import { useEffect, useState } from "react";
import { BookOpen, ClipboardCheck, Flame, Sparkles, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { analyticsApi } from "../../api/services";
import { Badge, Card, Spinner, StatCard } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

export default function DashboardOverview() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsApi
      .dashboard()
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner label="Loading your preparation overview..." />;
  if (!data) return null;

  const { kpis, career, subscription, weak_topics, recommended_questions = [], recent_activities, suggested_next_steps } = data;
  const dailyPracticeLimit = subscription?.limits?.daily_practice_limit || 300;
  const dailyPct = Math.min(100, Math.round(((kpis.read_today || 0) / dailyPracticeLimit) * 100));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Welcome back, {user?.full_name}</h1>
          <p className="mt-1 text-sm text-slate-600">
            {career.job_role
              ? `${career.industry} • ${career.job_role} (${career.experience_level || "Beginner"}) • ${career.preferred_language}`
              : "Set your target job role and language in My Profile to personalize recommendations."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/dashboard/questions" className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800">
            Continue Learning
          </Link>
          <Link to="/dashboard/prepare" className="rounded-lg bg-electric-600 px-4 py-2 text-sm font-semibold text-white hover:bg-electric-500">
            Generate Questions
          </Link>
          <Link to="/dashboard/mock-tests" className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-navy-900 hover:bg-slate-50">
            Start Mock Test
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Practiced Today"
          value={`${kpis.read_today ?? 0} / ${dailyPracticeLimit}`}
          hint={`Total read: ${kpis.total_questions_read} • ${kpis.total_learning_hours ?? 0} hrs`}
          icon={BookOpen}
        />
        <StatCard
          label="Learning Streak"
          value={`${kpis.current_learning_streak ?? 0} days`}
          hint={`${kpis.preparation_progress_pct}% overall progress`}
          icon={Flame}
          accent="text-amber-600 bg-amber-50"
        />
        <StatCard
          label="Mock Tests Completed"
          value={kpis.total_mock_tests}
          hint={`Best: ${kpis.best_test_score}%`}
          icon={ClipboardCheck}
          accent="text-indigo-600 bg-indigo-50"
        />
        <StatCard
          label="Average Test Score"
          value={`${kpis.average_test_score}%`}
          hint={`${kpis.total_questions_generated} AI questions generated`}
          icon={TrendingUp}
          accent="text-emerald-600 bg-emerald-50"
        />
      </div>

      {/* Daily Progress, Subscription Usage & Recommended Questions */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2 space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900">Recommended Interview Questions</h2>
            <Link to="/dashboard/questions" className="text-xs font-semibold text-electric-600 hover:underline">Browse All &rarr;</Link>
          </div>
          {recommended_questions.length === 0 ? (
            <p className="text-sm text-slate-500">You have practiced all available recommended questions—generate a new batch to keep going!</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {recommended_questions.map((q) => (
                <li key={q.id} className="flex items-center justify-between gap-3 py-2.5">
                  <div>
                    <p className="text-sm font-semibold text-navy-900">{q.title}</p>
                    <p className="text-xs text-slate-500">{q.job_role_name} • {q.category_name}</p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <Badge tone={q.difficulty === "EASY" ? "green" : "blue"}>{q.difficulty}</Badge>
                    <Link to="/dashboard/questions" className="rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold text-navy-900 hover:bg-slate-50">
                      Study
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          )}

          <div className="grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-2">
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-600">
                <span>Daily Practice Usage</span>
                <span>{dailyPct}%</span>
              </div>
              <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                <div className="h-full rounded-full bg-electric-600" style={{ width: `${dailyPct}%` }} />
              </div>
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-600">Weak Topics to Focus</p>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {weak_topics.length ? weak_topics.map((t) => <Badge key={t} tone="amber">{t}</Badge>) : <span className="text-xs text-slate-500">No weak areas detected yet.</span>}
              </div>
            </div>
          </div>
        </Card>

        <div className="space-y-6">
          <Card>
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-navy-900">Subscription Usage</h2>
              <Badge tone="blue">{subscription.plan_name}</Badge>
            </div>
            <ul className="mt-3 space-y-2 text-xs text-slate-600">
              <li className="flex justify-between"><span>AI Questions Today</span><strong>{subscription.usage?.daily_questions_used ?? 0} / {subscription.limits?.daily_ai_question_limit}</strong></li>
              <li className="flex justify-between"><span>Mock Tests This Month</span><strong>{subscription.usage?.monthly_mock_tests_used ?? 0} / {subscription.limits?.monthly_mock_test_limit}</strong></li>
              <li className="flex justify-between"><span>Resume Analyses</span><strong>{subscription.usage?.monthly_resume_analysis_used ?? 0} / {subscription.limits?.monthly_resume_analysis_limit}</strong></li>
              <li className="flex justify-between"><span>Bookmarks Saved</span><strong>{kpis.bookmarked_questions} / {subscription.limits?.max_bookmarks}</strong></li>
            </ul>
            <Link to="/dashboard/subscription" className="mt-4 block text-center rounded-lg border border-slate-300 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50">
              View Quotas &amp; Plans
            </Link>
          </Card>

          <Card>
            <h2 className="text-base font-bold text-navy-900">Quick Next Steps</h2>
            <ul className="mt-3 space-y-2">
              {suggested_next_steps.map((step) => (
                <li key={step.title}>
                  <Link to={step.path} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-navy-900 hover:bg-blue-50/40">
                    <span>{step.title}</span>
                    <Sparkles className="h-3.5 w-3.5 text-electric-600 shrink-0" />
                  </Link>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>

      {/* Recent Activity */}
      <Card>
        <h2 className="text-base font-bold text-navy-900">Recent Activity</h2>
        <ul className="mt-3 divide-y divide-slate-100 text-sm">
          {recent_activities.length === 0 ? (
            <li className="py-4 text-slate-500">No recorded activity yet.</li>
          ) : (
            recent_activities.map((act) => (
              <li key={act.id} className="flex items-center justify-between py-2.5">
                <span className="font-medium text-slate-800">{act.event_type.replaceAll("_", " ")}</span>
                <span className="text-xs text-slate-500">{new Date(act.created_at).toLocaleString()}</span>
              </li>
            ))
          )}
        </ul>
      </Card>
    </div>
  );
}
