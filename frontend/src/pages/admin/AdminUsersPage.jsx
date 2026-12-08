import { useCallback, useEffect, useState } from "react";
import { Eye, Search } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { extractErrorMessage } from "../../api/client";
import { adminApi } from "../../api/services";
import { AccessibleTable, AlertBanner, Badge, Card, Spinner } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

export function AdminUsersPage() {
  const { isSuperAdmin } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [banner, setBanner] = useState({ type: "", message: "" });

  const loadUsers = useCallback(() => {
    setLoading(true);
    const params = {};
    if (search) params.search = search;
    if (statusFilter) params.account_status = statusFilter;
    adminApi
      .users(params)
      .then((res) => setUsers(res.data?.results || res.data || []))
      .finally(() => setLoading(false));
  }, [search, statusFilter]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleStatusChange = async (userId, newStatus) => {
    try {
      await adminApi.updateUserStatus(userId, newStatus);
      setBanner({ type: "success", message: `Account status updated to ${newStatus}.` });
      loadUsers();
    } catch (err) {
      setBanner({ type: "error", message: extractErrorMessage(err) });
    }
  };

  const handleRoleChange = async (userId, newRole) => {
    try {
      await adminApi.updateUserRole(userId, newRole);
      setBanner({ type: "success", message: `Role updated to ${newRole}.` });
      loadUsers();
    } catch (err) {
      setBanner({ type: "error", message: extractErrorMessage(err) });
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">User Management</h1>
        <p className="text-sm text-slate-600">Search candidates, inspect complete activity histories, manage account status, and configure roles.</p>
      </div>

      <AlertBanner type={banner.type || "error"} message={banner.message} />

      <Card className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
          <input
            aria-label="Search users"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name, email, or phone..."
            className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <select aria-label="Filter by account status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
          <option value="">All Statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="INACTIVE">Inactive</option>
          <option value="SUSPENDED">Suspended</option>
          <option value="PENDING_VERIFICATION">Pending Verification</option>
        </select>
      </Card>

      {loading ? (
        <Spinner />
      ) : (
        <AccessibleTable
          caption="Platform registered users directory"
          rows={users}
          columns={[
            {
              key: "full_name",
              label: "User",
              render: (u) => (
                <div>
                  <p className="font-semibold text-navy-900">{u.full_name}</p>
                  <p className="text-xs text-slate-500">{u.email}</p>
                </div>
              ),
            },
            { key: "role_code", label: "Role", render: (u) => <Badge tone="navy">{u.role_code}</Badge> },
            { key: "plan_name", label: "Plan", render: (u) => <Badge tone="blue">{u.plan_name}</Badge> },
            { key: "job_role_name", label: "Target Role", render: (u) => u.job_role_name || "—" },
            {
              key: "account_status",
              label: "Status",
              render: (u) => (
                <Badge tone={u.account_status === "ACTIVE" ? "green" : u.account_status === "SUSPENDED" ? "red" : "amber"}>
                  {u.account_status}
                </Badge>
              ),
            },
            {
              key: "actions",
              label: "Actions",
              render: (u) => (
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/admin/users/${u.id}`}
                    className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                  >
                    <Eye className="h-3.5 w-3.5" /> Inspect
                  </Link>
                  <select
                    aria-label={`Change status for ${u.email}`}
                    value={u.account_status}
                    onChange={(e) => handleStatusChange(u.id, e.target.value)}
                    className="rounded border border-slate-300 px-2 py-1 text-xs"
                  >
                    <option value="ACTIVE">Activate</option>
                    <option value="INACTIVE">Deactivate</option>
                    <option value="SUSPENDED">Suspend</option>
                  </select>
                  {isSuperAdmin && (
                    <select
                      aria-label={`Change role for ${u.email}`}
                      value={u.role_code}
                      onChange={(e) => handleRoleChange(u.id, e.target.value)}
                      className="rounded border border-slate-300 px-2 py-1 text-xs"
                    >
                      <option value="NORMAL_USER">Normal User</option>
                      <option value="PREMIUM_USER">Premium User</option>
                      <option value="ADMIN">Admin</option>
                      <option value="SUPER_ADMIN">Super Admin</option>
                    </select>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}
    </div>
  );
}

export function AdminUserDetailPage() {
  const { userId } = useParams();
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi
      .userDetail(userId)
      .then((res) => setDetail(res.data))
      .finally(() => setLoading(false));
  }, [userId]);

  if (loading) return <Spinner label="Loading user activity drill-down..." />;
  if (!detail) return null;

  const { profile, subscription, resumes, learning, mock_tests, activity_logs } = detail;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">User Inspection: {profile?.user?.full_name}</h1>
          <p className="text-sm text-slate-600">{profile?.user?.email} • {profile?.user?.account_status} • {subscription?.plan_name}</p>
        </div>
        <Link to="/admin/users" className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold">
          Back to Users
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <h2 className="text-xs font-bold uppercase text-slate-500">Career &amp; Language</h2>
          <div className="mt-2 space-y-1 text-sm">
            <p><strong>Industry:</strong> {profile?.industry_name || "Not set"}</p>
            <p><strong>Field:</strong> {profile?.career_field_name || "Not set"}</p>
            <p><strong>Job Role:</strong> {profile?.job_role_name || "Not set"}</p>
            <p><strong>Language:</strong> {profile?.preferred_language_name || "English"}</p>
          </div>
        </Card>
        <Card>
          <h2 className="text-xs font-bold uppercase text-slate-500">Learning Activity</h2>
          <div className="mt-2 space-y-1 text-sm">
            <p><strong>Questions Generated:</strong> {learning.questions_generated}</p>
            <p><strong>Questions Read:</strong> {learning.questions_read}</p>
            <p><strong>Bookmarked:</strong> {learning.bookmarked_questions}</p>
            <p><strong>Prep Sessions:</strong> {learning.sessions.length}</p>
          </div>
        </Card>
        <Card>
          <h2 className="text-xs font-bold uppercase text-slate-500">Resumes &amp; Mock Tests</h2>
          <div className="mt-2 space-y-1 text-sm">
            <p><strong>Resumes Uploaded:</strong> {resumes.length}</p>
            <p><strong>Mock Test Attempts:</strong> {mock_tests.total_attempts}</p>
            <p><strong>Last Login:</strong> {profile?.user?.last_login ? new Date(profile.user.last_login).toLocaleString() : "Never"}</p>
          </div>
        </Card>
      </div>

      <Card>
        <h2 className="text-base font-bold text-navy-900">Mock Test Attempt History</h2>
        <ul className="mt-3 divide-y divide-slate-100 text-sm">
          {mock_tests.attempts.length === 0 ? (
            <li className="py-3 text-slate-500">No mock test attempts recorded.</li>
          ) : (
            mock_tests.attempts.map((a) => (
              <li key={a.id} className="flex items-center justify-between py-2.5">
                <span>{a.mock_test_title} ({a.test_type})</span>
                <Badge tone="blue">{a.result ? `${a.result.percentage}%` : a.status}</Badge>
              </li>
            ))
          )}
        </ul>
      </Card>

      <Card>
        <h2 className="text-base font-bold text-navy-900">Audit &amp; Activity Log</h2>
        <ul className="mt-3 divide-y divide-slate-100 text-xs">
          {activity_logs.map((log) => (
            <li key={log.id} className="flex items-center justify-between py-2">
              <span className="font-semibold text-navy-900">{log.event_type}</span>
              <span className="text-slate-500">{new Date(log.created_at).toLocaleString()}</span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
