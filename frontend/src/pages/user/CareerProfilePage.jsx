import { useEffect, useState } from "react";
import { Award, Camera, CheckCircle2, Flame, Lock, LogOut, ShieldCheck, User as UserIcon } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { extractErrorMessage } from "../../api/client";
import { profileApi, taxonomyApi } from "../../api/services";
import { AlertBanner, Badge, Card, Spinner, StatCard } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

const splitTags = (val) =>
  String(val || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

export default function CareerProfilePage() {
  const { user, profile, refreshProfile, logout } = useAuth();
  const navigate = useNavigate();

  const [industries, setIndustries] = useState([]);
  const [fields, setFields] = useState([]);
  const [roles, setRoles] = useState([]);
  const [levels, setLevels] = useState([]);
  const [languages, setLanguages] = useState([]);

  const [editing, setEditing] = useState(true);
  const [form, setForm] = useState({
    full_name: "",
    phone_number: "",
    location: "",
    bio: "",
    education: "",
    college_university: "",
    graduation_details: "",
    experience_status: "FRESHER",
    industry: "",
    career_field: "",
    job_role: "",
    experience_level: "",
    preferred_language: "",
    career_goals: "",
    skills_text: "",
    programming_languages_text: "",
    frameworks_text: "",
    preferred_technologies_text: "",
    email_notifications: true,
    study_reminders: true,
  });

  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [status, setStatus] = useState({ type: "", message: "" });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    Promise.all([taxonomyApi.industries(), taxonomyApi.experienceLevels(), taxonomyApi.languages()]).then(
      ([indRes, expRes, langRes]) => {
        setIndustries(indRes.data || []);
        setLevels(expRes.data || []);
        setLanguages(langRes.data || []);
      }
    );
  }, []);

  useEffect(() => {
    if (!profile) return;
    const notif = profile.notification_preferences || {};
    setForm({
      full_name: profile.full_name || profile.user?.full_name || "",
      phone_number: profile.phone_number || profile.user?.phone_number || "",
      location: profile.location || "",
      bio: profile.bio || "",
      education: profile.education || "",
      college_university: profile.college_university || "",
      graduation_details: profile.graduation_details || "",
      experience_status: profile.experience_status || "FRESHER",
      industry: profile.industry || "",
      career_field: profile.career_field || "",
      job_role: profile.job_role || "",
      experience_level: profile.experience_level || "",
      preferred_language: profile.preferred_language || "",
      career_goals: profile.career_goals || "",
      skills_text: (profile.skills || []).map((s) => s.skill_name).join(", "),
      programming_languages_text: (profile.programming_languages || []).join(", "),
      frameworks_text: (profile.frameworks || []).join(", "),
      preferred_technologies_text: (profile.preferred_technologies || []).join(", "),
      email_notifications: notif.email_notifications ?? true,
      study_reminders: notif.study_reminders ?? true,
    });
    if (profile.industry) taxonomyApi.fields(profile.industry).then((r) => setFields(r.data || []));
    if (profile.career_field) taxonomyApi.roles(profile.career_field).then((r) => setRoles(r.data || []));
  }, [profile]);

  const handleIndustryChange = async (industryId) => {
    setForm((prev) => ({ ...prev, industry: industryId, career_field: "", job_role: "" }));
    setRoles([]);
    if (industryId) {
      const res = await taxonomyApi.fields(industryId);
      setFields(res.data || []);
    } else {
      setFields([]);
    }
  };

  const handleFieldChange = async (fieldId) => {
    setForm((prev) => ({ ...prev, career_field: fieldId, job_role: "" }));
    if (fieldId) {
      const res = await taxonomyApi.roles(fieldId);
      setRoles(res.data || []);
    } else {
      setRoles([]);
    }
  };

  const handleAvatarUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await profileApi.uploadAvatar(file);
      await refreshProfile();
      setStatus({ type: "success", message: "Profile photo updated." });
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setStatus({ type: "", message: "" });
    try {
      await profileApi.update({
        full_name: form.full_name,
        phone_number: form.phone_number,
        location: form.location,
        bio: form.bio,
        education: form.education,
        college_university: form.college_university,
        graduation_details: form.graduation_details,
        experience_status: form.experience_status,
        industry: form.industry || null,
        career_field: form.career_field || null,
        job_role: form.job_role || null,
        experience_level: form.experience_level || null,
        preferred_language: form.preferred_language || null,
        career_goals: form.career_goals,
        programming_languages: splitTags(form.programming_languages_text),
        frameworks: splitTags(form.frameworks_text),
        preferred_technologies: splitTags(form.preferred_technologies_text),
        notification_preferences: {
          email_notifications: form.email_notifications,
          study_reminders: form.study_reminders,
        },
      });
      const skillItems = splitTags(form.skills_text).map((name) => ({ name, proficiency: "INTERMEDIATE", source: "MANUAL" }));
      await profileApi.updateSkills(skillItems);
      await refreshProfile();
      setStatus({ type: "success", message: "Your profile and language preferences have been saved." });
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    } finally {
      setSaving(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setStatus({ type: "", message: "" });
    try {
      const res = await profileApi.changePassword(pwForm);
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
      setStatus({ type: "success", message: res.data.message });
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  if (!profile) return <Spinner />;

  const stats = profile.learning_stats || {};
  const sub = profile.subscription || {};

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      {/* Profile Header */}
      <Card className="flex flex-wrap items-center justify-between gap-4 bg-gradient-to-r from-navy-950 to-navy-900 text-white">
        <div className="flex items-center gap-4">
          <div className="relative h-16 w-16 overflow-hidden rounded-full border-2 border-electric-400 bg-navy-800 flex items-center justify-center">
            {profile.profile_picture ? (
              <img src={profile.profile_picture} alt={user?.full_name || "Profile"} className="h-full w-full object-cover" />
            ) : (
              <UserIcon className="h-8 w-8 text-slate-300" aria-hidden="true" />
            )}
            <label className="absolute bottom-0 right-0 cursor-pointer rounded-full bg-electric-600 p-1 text-white shadow" title="Upload profile photo">
              <Camera className="h-3 w-3" aria-hidden="true" />
              <input type="file" accept="image/*" onChange={handleAvatarUpload} className="sr-only" aria-label="Upload profile photo" />
            </label>
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold">{user?.full_name}</h1>
              {user?.is_email_verified && (
                <Badge tone="green">
                  <CheckCircle2 className="mr-1 h-3 w-3" /> Verified
                </Badge>
              )}
              <Badge tone="blue">{sub.plan_name || "Free Plan"}</Badge>
            </div>
            <p className="text-xs text-slate-300">{user?.email} {form.location ? `• ${form.location}` : ""}</p>
            <p className="mt-1 text-xs text-blue-200">
              {profile.job_role_name || "No target role selected"} • {profile.experience_level_name || form.experience_status} • Language: {profile.preferred_language_name || "English"}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setEditing(!editing)}
          className="rounded-lg border border-blue-400/40 bg-white/10 px-4 py-2 text-xs font-semibold text-white hover:bg-white/20"
        >
          {editing ? "Collapse Editor" : "Edit Profile"}
        </button>
      </Card>

      <AlertBanner type={status.type || "error"} message={status.message} />

      {/* Real Learning Statistics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Questions Practiced" value={stats.total_questions_practiced ?? 0} hint={`${stats.overall_learning_progress_pct ?? 0}% overall progress`} icon={Award} />
        <StatCard label="Mock Tests Completed" value={stats.mock_tests_completed ?? 0} hint={`Avg score: ${stats.average_test_score ?? 0}%`} icon={CheckCircle2} accent="text-emerald-600 bg-emerald-50" />
        <StatCard label="Learning Streak" value={`${stats.current_learning_streak ?? 0} days`} icon={Flame} accent="text-amber-600 bg-amber-50" />
        <StatCard label="Total Learning Hours" value={`${stats.total_learning_hours ?? 0} hrs`} icon={ShieldCheck} accent="text-indigo-600 bg-indigo-50" />
      </div>

      {/* Personal & Professional Information Form */}
      {editing && (
        <Card>
          <form onSubmit={handleSave} className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-navy-900">Personal Information</h2>
              <div className="mt-3 grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="prof-name" className="block text-sm font-medium text-slate-700">Full Name</label>
                  <input id="prof-name" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-phone" className="block text-sm font-medium text-slate-700">Phone Number</label>
                  <input id="prof-phone" value={form.phone_number} onChange={(e) => setForm({ ...form, phone_number: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-loc" className="block text-sm font-medium text-slate-700">Location</label>
                  <input id="prof-loc" placeholder="e.g., Ahmedabad, India" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-college" className="block text-sm font-medium text-slate-700">College / University</label>
                  <input id="prof-college" value={form.college_university} onChange={(e) => setForm({ ...form, college_university: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-edu" className="block text-sm font-medium text-slate-700">Education / Degree</label>
                  <input id="prof-edu" value={form.education} onChange={(e) => setForm({ ...form, education: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-grad" className="block text-sm font-medium text-slate-700">Graduation Details</label>
                  <input id="prof-grad" placeholder="e.g., 2026 • B.Tech CS" value={form.graduation_details} onChange={(e) => setForm({ ...form, graduation_details: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
              </div>
              <div className="mt-3">
                <label htmlFor="prof-bio" className="block text-sm font-medium text-slate-700">About Me</label>
                <textarea id="prof-bio" rows={2} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
            </div>

            <div className="border-t border-slate-100 pt-5">
              <h2 className="text-base font-bold text-navy-900">Professional &amp; Career Preferences</h2>
              <div className="mt-3 grid gap-4 sm:grid-cols-3">
                <div>
                  <label htmlFor="prof-ind" className="block text-sm font-medium text-slate-700">Industry</label>
                  <select id="prof-ind" value={form.industry} onChange={(e) => handleIndustryChange(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                    <option value="">Select Industry</option>
                    {industries.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="prof-field" className="block text-sm font-medium text-slate-700">Career Field</label>
                  <select id="prof-field" value={form.career_field} onChange={(e) => handleFieldChange(e.target.value)} disabled={!fields.length} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-100">
                    <option value="">Select Field</option>
                    {fields.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="prof-role" className="block text-sm font-medium text-slate-700">Target Job Role</label>
                  <select id="prof-role" value={form.job_role} onChange={(e) => setForm({ ...form, job_role: e.target.value })} disabled={!roles.length} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-100">
                    <option value="">Select Role</option>
                    {roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="prof-status" className="block text-sm font-medium text-slate-700">Career Status</label>
                  <select id="prof-status" value={form.experience_status} onChange={(e) => setForm({ ...form, experience_status: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                    <option value="FRESHER">Fresher / Student</option>
                    <option value="EXPERIENCED">Experienced</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="prof-exp" className="block text-sm font-medium text-slate-700">Experience Level</label>
                  <select id="prof-exp" value={form.experience_level} onChange={(e) => setForm({ ...form, experience_level: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                    <option value="">Select Level</option>
                    {levels.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="prof-lang" className="block text-sm font-medium text-slate-700">Preferred Language</label>
                  <select id="prof-lang" value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                    {languages.map((l) => <option key={l.id} value={l.id}>{l.name} ({l.native_name})</option>)}
                  </select>
                </div>
              </div>

              <div className="mt-3 grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="prof-skills" className="block text-sm font-medium text-slate-700">Technical &amp; Domain Skills</label>
                  <input id="prof-skills" value={form.skills_text} onChange={(e) => setForm({ ...form, skills_text: e.target.value })} placeholder="Python, Django, React, SQL..." className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-pl" className="block text-sm font-medium text-slate-700">Programming Languages</label>
                  <input id="prof-pl" value={form.programming_languages_text} onChange={(e) => setForm({ ...form, programming_languages_text: e.target.value })} placeholder="Python, JavaScript, Java..." className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-fw" className="block text-sm font-medium text-slate-700">Frameworks</label>
                  <input id="prof-fw" value={form.frameworks_text} onChange={(e) => setForm({ ...form, frameworks_text: e.target.value })} placeholder="React, Django, Tailwind CSS..." className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label htmlFor="prof-tech" className="block text-sm font-medium text-slate-700">Preferred Technologies</label>
                  <input id="prof-tech" value={form.preferred_technologies_text} onChange={(e) => setForm({ ...form, preferred_technologies_text: e.target.value })} placeholder="PostgreSQL, Docker, REST APIs..." className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
              </div>

              <div className="mt-3">
                <label htmlFor="prof-goals" className="block text-sm font-medium text-slate-700">Career Goals</label>
                <textarea id="prof-goals" rows={2} value={form.career_goals} onChange={(e) => setForm({ ...form, career_goals: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
            </div>

            <div className="border-t border-slate-100 pt-4 flex flex-wrap gap-6 text-sm">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={form.email_notifications} onChange={(e) => setForm({ ...form, email_notifications: e.target.checked })} className="h-4 w-4 rounded" />
                Email notifications
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={form.study_reminders} onChange={(e) => setForm({ ...form, study_reminders: e.target.checked })} className="h-4 w-4 rounded" />
                Daily study reminders
              </label>
            </div>

            <button type="submit" disabled={saving} className="rounded-lg bg-electric-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-electric-500 disabled:opacity-60">
              {saving ? "Saving..." : "Save Profile & Preferences"}
            </button>
          </form>
        </Card>
      )}

      {/* Subscription & Security Row */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900">Subscription Information</h2>
            <Badge tone={sub.plan_code === "FREE" ? "slate" : "blue"}>{sub.plan_name}</Badge>
          </div>
          <div className="space-y-1.5 text-xs text-slate-600">
            <p><strong>Practice Remaining Today:</strong> {sub.remaining?.daily_practice_remaining ?? 0} / {sub.limits?.daily_practice_limit ?? 300}</p>
            <p><strong>AI Questions Remaining Today:</strong> {sub.remaining?.daily_ai_questions_remaining ?? 0} / {sub.limits?.daily_ai_question_limit ?? 50}</p>
            <p><strong>Mock Tests Remaining This Month:</strong> {sub.remaining?.monthly_mock_tests_remaining ?? 0} / {sub.limits?.monthly_mock_test_limit ?? 30}</p>
            <p><strong>Daily Reset:</strong> {sub.daily_reset_at ? new Date(sub.daily_reset_at).toLocaleString() : "UTC Midnight"}</p>
            <p><strong>Renewal / Expiry:</strong> {sub.ends_at ? new Date(sub.ends_at).toLocaleDateString() : "Free Plan (No Expiry)"}</p>
          </div>
          <Link to="/dashboard/subscription" className="inline-block rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white">
            Manage or Upgrade Plan
          </Link>
        </Card>

        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900 flex items-center gap-1.5">
              <Lock className="h-4 w-4 text-electric-600" /> Account Security
            </h2>
            <button type="button" onClick={handleLogout} className="inline-flex items-center gap-1 text-xs font-semibold text-rose-700 hover:underline">
              <LogOut className="h-3.5 w-3.5" /> Sign Out
            </button>
          </div>
          <form onSubmit={handleChangePassword} className="space-y-2.5">
            <div>
              <label htmlFor="pw-curr" className="block text-xs font-medium text-slate-700">Current Password</label>
              <input id="pw-curr" type="password" required value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
            </div>
            <div>
              <label htmlFor="pw-new" className="block text-xs font-medium text-slate-700">New Password</label>
              <input id="pw-new" type="password" required minLength={8} value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
            </div>
            <div>
              <label htmlFor="pw-conf" className="block text-xs font-medium text-slate-700">Confirm New Password</label>
              <input id="pw-conf" type="password" required value={pwForm.confirm_password} onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
            </div>
            <button type="submit" className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50">
              Change Password
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
}
