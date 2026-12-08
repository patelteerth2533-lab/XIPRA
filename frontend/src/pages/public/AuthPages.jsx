import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { extractErrorMessage } from "../../api/client";
import { authApi } from "../../api/services";
import { AlertBanner, Card } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

export function LoginPage({ isAdminLogin = false }) {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(email, password);
      if (isAdminLogin || user.role_code === "ADMIN" || user.role_code === "SUPER_ADMIN") {
        navigate(isAdminLogin ? "/admin" : "/dashboard");
      } else {
        navigate("/dashboard");
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Login failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <Card>
        <h1 className="text-2xl font-bold text-navy-900">{isAdminLogin ? "Administrator Sign In" : "Welcome Back"}</h1>
        <p className="mt-1 text-sm text-slate-600">Sign in to access your interview preparation workspace.</p>
        <div className="mt-4">
          <AlertBanner message={error} />
        </div>
        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="login-email" className="block text-sm font-medium text-slate-700">Email Address</label>
            <input
              id="login-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="login-password" className="block text-sm font-medium text-slate-700">Password</label>
            <input
              id="login-password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex items-center justify-between text-xs">
            <Link to="/forgot-password" className="font-medium text-electric-600 hover:underline">Forgot password?</Link>
            <Link to="/register" className="font-medium text-slate-600 hover:underline">Create account</Link>
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-navy-900 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
          >
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </Card>
    </div>
  );
}

export function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", phone_number: "", password: "", confirm_password: "" });
  const [avatar, setAvatar] = useState(null);
  const [error, setError] = useState("");
  const [devToken, setDevToken] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => fd.append(k, v));
      if (avatar) fd.append("profile_picture", avatar);
      const res = await authApi.register(fd);
      if (res.data?.dev_verification_token) {
        setDevToken(res.data.dev_verification_token);
      } else {
        navigate("/verify-email");
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Registration failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <Card>
        <h1 className="text-2xl font-bold text-navy-900">Create Candidate Account</h1>
        <p className="mt-1 text-sm text-slate-600">Start preparing across 25+ industries on our Free Plan.</p>
        <div className="mt-4">
          <AlertBanner message={error} />
        </div>
        {devToken ? (
          <div className="mt-5 space-y-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
            <p className="font-semibold">Account created! Verify your email to activate login.</p>
            <p className="text-xs break-all">Verification email dispatched (Dev token available below).</p>
            <Link
              to={`/verify-email?token=${encodeURIComponent(devToken)}`}
              className="inline-block rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white"
            >
              Verify Email Now
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
            <div>
              <label htmlFor="reg-name" className="block text-sm font-medium text-slate-700">Full Name</label>
              <input id="reg-name" required autoComplete="name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="reg-email" className="block text-sm font-medium text-slate-700">Email Address</label>
              <input id="reg-email" type="email" required autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="reg-phone" className="block text-sm font-medium text-slate-700">Phone Number (Optional)</label>
              <input id="reg-phone" type="tel" autoComplete="tel" value={form.phone_number} onChange={(e) => setForm({ ...form, phone_number: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="reg-avatar" className="block text-sm font-medium text-slate-700">Profile Picture (Optional)</label>
              <input id="reg-avatar" type="file" accept="image/*" onChange={(e) => setAvatar(e.target.files?.[0] || null)} className="mt-1 w-full text-xs text-slate-600" />
            </div>
            <div>
              <label htmlFor="reg-pass" className="block text-sm font-medium text-slate-700">Password</label>
              <span id="reg-pass-hint" className="text-xs text-slate-500">Minimum 8 characters.</span>
              <input id="reg-pass" type="password" required minLength={8} aria-describedby="reg-pass-hint" autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="reg-confirm" className="block text-sm font-medium text-slate-700">Confirm Password</label>
              <input id="reg-confirm" type="password" required autoComplete="new-password" value={form.confirm_password} onChange={(e) => setForm({ ...form, confirm_password: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <button type="submit" disabled={submitting} className="w-full rounded-lg bg-electric-600 py-2.5 text-sm font-semibold text-white hover:bg-electric-500 disabled:opacity-60">
              {submitting ? "Creating account..." : "Create Account"}
            </button>
          </form>
        )}
      </Card>
    </div>
  );
}

export function VerifyEmailPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [status, setStatus] = useState({ type: "", message: "" });

  useEffect(() => {
    const urlToken = params.get("token");
    if (urlToken) {
      authApi
        .verifyEmail(urlToken)
        .then((res) => setStatus({ type: "success", message: res.data.message }))
        .catch((err) => setStatus({ type: "error", message: extractErrorMessage(err) }));
    }
  }, [params]);

  const handleManualVerify = async (e) => {
    e.preventDefault();
    try {
      const res = await authApi.verifyEmail(token);
      setStatus({ type: "success", message: res.data.message });
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <Card>
        <h1 className="text-xl font-bold text-navy-900">Email Verification</h1>
        <div className="mt-4">
          <AlertBanner type={status.type || "error"} message={status.message} />
        </div>
        {status.type === "success" ? (
          <Link to="/login" className="mt-5 block w-full rounded-lg bg-navy-900 py-2.5 text-center text-sm font-semibold text-white">
            Proceed to Sign In
          </Link>
        ) : (
          <form onSubmit={handleManualVerify} className="mt-4 space-y-3">
            <label htmlFor="verify-token" className="block text-sm font-medium text-slate-700">Verification Token</label>
            <input id="verify-token" required value={token} onChange={(e) => setToken(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <button type="submit" className="w-full rounded-lg bg-electric-600 py-2.5 text-sm font-semibold text-white">Verify Email</button>
          </form>
        )}
      </Card>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  const [devReset, setDevReset] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    const res = await authApi.forgotPassword(email);
    setMsg(res.data.message);
    if (res.data.dev_reset_token) setDevReset(res.data.dev_reset_token);
  };

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <Card>
        <h1 className="text-xl font-bold text-navy-900">Reset Your Password</h1>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="fp-email" className="block text-sm font-medium text-slate-700">Account Email</label>
            <input id="fp-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <button type="submit" className="w-full rounded-lg bg-navy-900 py-2.5 text-sm font-semibold text-white">Send Reset Instructions</button>
        </form>
        {msg && <p role="status" className="mt-4 text-sm text-emerald-700">{msg}</p>}
        {devReset && (
          <Link to={`/reset-password?token=${encodeURIComponent(devReset)}`} className="mt-2 inline-block text-xs font-semibold text-electric-600 underline">
            Open Password Reset Form (Dev)
          </Link>
        )}
      </Card>
    </div>
  );
}

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [status, setStatus] = useState({ type: "", message: "" });

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const res = await authApi.resetPassword({ token, new_password: newPassword, confirm_password: confirmPassword });
      setStatus({ type: "success", message: res.data.message });
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <Card>
        <h1 className="text-xl font-bold text-navy-900">Set New Password</h1>
        <div className="mt-3"><AlertBanner type={status.type || "error"} message={status.message} /></div>
        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <div>
            <label htmlFor="rp-token" className="block text-sm font-medium text-slate-700">Reset Token</label>
            <input id="rp-token" required value={token} onChange={(e) => setToken(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label htmlFor="rp-new" className="block text-sm font-medium text-slate-700">New Password</label>
            <input id="rp-new" type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label htmlFor="rp-confirm" className="block text-sm font-medium text-slate-700">Confirm Password</label>
            <input id="rp-confirm" type="password" required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <button type="submit" className="w-full rounded-lg bg-electric-600 py-2.5 text-sm font-semibold text-white">Update Password</button>
        </form>
      </Card>
    </div>
  );
}
