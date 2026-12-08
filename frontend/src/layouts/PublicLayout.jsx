import { useState } from "react";
import { Menu, Sparkles, X } from "lucide-react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const navItems = [
  { to: "/", label: "Home" },
  { to: "/features", label: "Features" },
  { to: "/pricing", label: "Pricing" },
  { to: "/about", label: "About" },
  { to: "/contact", label: "Contact" },
];

export default function PublicLayout() {
  const { user, isAdmin } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5 text-navy-900 font-bold text-lg">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-navy-900 text-white" aria-hidden="true">
              <Sparkles className="h-5 w-5 text-electric-400" />
            </span>
            <span>XIPRA Interview AI</span>
          </Link>

          <nav aria-label="Primary" className="hidden items-center gap-6 md:flex">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `text-sm font-medium transition ${
                    isActive ? "text-electric-600 underline decoration-2 underline-offset-8" : "text-slate-600 hover:text-navy-900"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            {user ? (
              <>
                {isAdmin && (
                  <Link to="/admin" className="rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-navy-900 hover:bg-slate-100">
                    Admin Console
                  </Link>
                )}
                <Link to="/dashboard" className="rounded-lg bg-electric-600 px-4 py-2 text-sm font-semibold text-white hover:bg-electric-500">
                  Go to Dashboard
                </Link>
              </>
            ) : (
              <>
                <Link to="/login" className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100">
                  Log in
                </Link>
                <Link to="/register" className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800">
                  Start Free
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            className="rounded-lg border border-slate-200 p-2 text-slate-700 md:hidden"
            aria-label="Toggle navigation menu"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            {open ? <X className="h-5 w-5" aria-hidden="true" /> : <Menu className="h-5 w-5" aria-hidden="true" />}
          </button>
        </div>

        {open && (
          <nav aria-label="Mobile Primary" className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
            <ul className="space-y-2">
              {navItems.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setOpen(false)}
                    className={({ isActive }) =>
                      `block rounded-lg px-3 py-2 text-sm font-medium ${
                        isActive ? "bg-blue-50 text-electric-600" : "text-slate-700"
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
              <li className="pt-2 border-t border-slate-100 flex gap-2">
                {user ? (
                  <Link to="/dashboard" onClick={() => setOpen(false)} className="w-full rounded-lg bg-electric-600 px-4 py-2 text-center text-sm font-semibold text-white">
                    Dashboard
                  </Link>
                ) : (
                  <>
                    <Link to="/login" onClick={() => setOpen(false)} className="w-1/2 rounded-lg border border-slate-300 px-3 py-2 text-center text-sm font-medium">
                      Log in
                    </Link>
                    <Link to="/register" onClick={() => setOpen(false)} className="w-1/2 rounded-lg bg-navy-900 px-3 py-2 text-center text-sm font-semibold text-white">
                      Register
                    </Link>
                  </>
                )}
              </li>
            </ul>
          </nav>
        )}
      </header>

      <main id="main-content" tabIndex={-1} className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-navy-950 text-slate-300">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <p className="font-semibold text-white">AI Interview Preparation Platform</p>
            <p className="text-xs text-slate-400">One Platform. Every Career. Every Industry. Smarter Interview Preparation.</p>
          </div>
          <div className="flex flex-wrap gap-5 text-xs">
            <Link to="/features" className="hover:text-white">Features</Link>
            <Link to="/pricing" className="hover:text-white">Pricing</Link>
            <Link to="/about" className="hover:text-white">About</Link>
            <Link to="/contact" className="hover:text-white">Contact</Link>
            <Link to="/admin/login" className="hover:text-white">Admin Portal</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
