import { useEffect, useState } from "react";
import { BookOpen, Cpu, Download, FileCheck2, Users } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getAccessToken } from "../../api/client";
import { adminApi } from "../../api/services";
import { Card, Spinner, StatCard } from "../../components/UI";

export default function AdminOverviewPage() {
  const [overview, setOverview] = useState(null);
  const [reports, setReports] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([adminApi.overview(), adminApi.reports({ days: 30 })])
      .then(([ovRes, repRes]) => {
        setOverview(ovRes.data);
        setReports(repRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleExportCsv = async () => {
    const base = import.meta.env.VITE_API_BASE_URL || "/api/v1";
    const resp = await fetch(`${base}/admin/analytics/reports/?export=csv`, {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    });
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "platform_report.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <Spinner label="Loading platform governance overview..." />;
  if (!overview) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Administrator Platform Overview</h1>
          <p className="text-sm text-slate-600">Real-time operational metrics across users, learning activity, mock exams, and AI usage.</p>
        </div>
        <button
          type="button"
          onClick={handleExportCsv}
          className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800"
        >
          <Download className="h-4 w-4" aria-hidden="true" /> Export CSV Report
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total Users"
          value={overview.users.total}
          hint={`Active: ${overview.users.active} • Premium: ${overview.users.premium}`}
          icon={Users}
        />
        <StatCard
          label="Question Bank"
          value={overview.content.total_questions}
          hint={`Read events: ${overview.content.total_read_events} • Reported: ${overview.content.reported_questions}`}
          icon={BookOpen}
          accent="text-emerald-600 bg-emerald-50"
        />
        <StatCard
          label="Completed Mock Tests"
          value={overview.testing.completed_attempts}
          hint={`Platform Avg Score: ${overview.testing.average_score_pct}%`}
          icon={FileCheck2}
          accent="text-indigo-600 bg-indigo-50"
        />
        <StatCard
          label="AI Engine Usage"
          value={`${overview.ai_usage.total_calls} calls`}
          hint={`${overview.ai_usage.total_tokens} tokens • $${overview.ai_usage.estimated_cost_usd.toFixed(4)}`}
          icon={Cpu}
          accent="text-amber-600 bg-amber-50"
        />
      </div>

      {reports && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <h2 className="text-base font-bold text-navy-900">Daily Registrations (Last 30 Days)</h2>
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={reports.registrations_daily}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card>
            <h2 className="text-base font-bold text-navy-900">Subscription Distribution</h2>
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={reports.plan_distribution}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="plan__name" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0c1836" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
