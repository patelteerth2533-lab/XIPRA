import { useEffect, useState } from "react";
import {
  BarChart3,
  Bell,
  BookOpen,
  Bookmark,
  Briefcase,
  ClipboardCheck,
  CreditCard,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from "lucide-react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { notificationApi } from "../api/services";
import { useAuth } from "../context/AuthContext";

const candidateLinks = [
  { to: "/dashboard", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/dashboard/profile", label: "My Profile", icon: Briefcase },
  { to: "/dashboard/resume", label: "Resume Analysis", icon: FileText },
  { to: "/dashboard/prepare", label: "AI Question Generator", icon: Sparkles },
  { to: "/dashboard/questions", label: "Question Study Bank", icon: BookOpen },
  { to: "/dashboard/mock-tests", label: "Mock Tests", icon: ClipboardCheck },
  { to: "/dashboard/analytics", label: "Analytics & History", icon: BarChart3 },
  { to: "/dashboard/bookmarks", label: "Bookmarks", icon: Bookmark },
  { to: "/dashboard/history", label: "Reading History", icon: History },
  { to: "/dashboard/subscription", label: "Subscription", icon: CreditCard },
];

const adminLinks = [
  { to: "/admin", label: "Admin Overview", icon: ShieldCheck, end: true },
  { to: "/admin/users", label: "User Management", icon: Users },
  { to: "/admin/content", label: "Content, Taxonomy & Plans", icon: Settings },
];

export default function DashboardLayout({ mode = "user" }) {
  const { user, profile, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [notifOpen, setNotifOpen] = useState(false);

  const links = mode === "admin" ? adminLinks : candidateLinks;

  useEffect(() => {
    notificationApi
      .list()
      .then((res) => setNotifications(res.data?.results || res.data || []))
      .catch(() => {});
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleMarkAllRead = async () => {
    await notificationApi.markAllRead();
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy-950 text-slate-200 transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-navy-800 px-5 py-4">
          <Link to="/" className="flex items-center gap-2 font-bold text-white">
            <Sparkles className="h-5 w-5 text-electric-400" aria-hidden="true" />
            <span>XIPRA Interview AI</span>
          </Link>
          <button
            type="button"
            className="rounded p-1 text-slate-400 hover:text-white lg:hidden"
            aria-label="Close navigation sidebar"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav aria-label={mode === "admin" ? "Admin Navigation" : "Candidate Navigation"} className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {links.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                    isActive ? "bg-electric-600 text-white shadow-sm" : "text-slate-300 hover:bg-navy-800 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-navy-800 p-4 space-y-2">
          {isAdmin && (
            <Link
              to={mode === "admin" ? "/dashboard" : "/admin"}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-navy-700 bg-navy-900 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-navy-800"
            >
              <ShieldCheck className="h-4 w-4 text-electric-400" aria-hidden="true" />
              {mode === "admin" ? "Switch to Candidate View" : "Open Admin Console"}
            </Link>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-slate-300 hover:bg-navy-800 hover:text-white"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg border border-slate-200 p-2 text-slate-700 lg:hidden"
              aria-label="Open navigation sidebar"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <p className="text-sm font-semibold text-navy-900">{user?.full_name}</p>
              <p className="text-xs text-slate-500">
                {profile?.job_role_name ? `${profile.job_role_name} • ${profile.preferred_language_name || "English"}` : user?.role_name}
              </p>
            </div>
          </div>

          <div className="relative flex items-center gap-3">
            <span className="hidden rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-electric-600 sm:inline-block">
              {profile?.subscription?.plan_name || "Free Plan"}
            </span>
            <button
              type="button"
              onClick={() => setNotifOpen(!notifOpen)}
              aria-label={`Notifications (${unreadCount} unread)`}
              aria-expanded={notifOpen}
              className="relative rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-600 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 z-30 w-80 rounded-xl border border-slate-200 bg-white p-3 shadow-lg">
                <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                  <span className="text-xs font-semibold text-navy-900">Notifications</span>
                  {unreadCount > 0 && (
                    <button type="button" onClick={handleMarkAllRead} className="text-xs font-medium text-electric-600 hover:underline">
                      Mark all read
                    </button>
                  )}
                </div>
                <div className="mt-2 max-h-64 space-y-2 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <p className="py-4 text-center text-xs text-slate-500">No notifications yet.</p>
                  ) : (
                    notifications.slice(0, 8).map((n) => (
                      <div key={n.id} className={`rounded-lg p-2.5 text-xs ${n.is_read ? "bg-slate-50" : "bg-blue-50/70 border border-blue-100"}`}>
                        <p className="font-semibold text-navy-900">{n.title}</p>
                        <p className="mt-0.5 text-slate-600">{n.message}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </header>

        <main id="main-content" tabIndex={-1} className="flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
