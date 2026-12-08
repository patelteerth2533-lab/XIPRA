import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { extractErrorMessage } from "../../api/client";
import { questionApi, taxonomyApi } from "../../api/services";
import { AlertBanner, Badge, Card } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

const PRESET_QUANTITIES = [10, 20, 30, 50, 100, 200];

export default function PreparationSetupPage() {
  const { profile, refreshProfile } = useAuth();
  const navigate = useNavigate();

  const [industries, setIndustries] = useState([]);
  const [fields, setFields] = useState([]);
  const [roles, setRoles] = useState([]);
  const [levels, setLevels] = useState([]);
  const [languages, setLanguages] = useState([]);
  const [categories, setCategories] = useState([]);
  const [requests, setRequests] = useState([]);

  const [form, setForm] = useState({
    industry: "",
    career_field: "",
    job_role: "",
    experience_level: "",
    language: "",
    category: "",
    difficulty: "MEDIUM",
    requested_count: 10,
    use_resume: true,
  });
  const [submitting, setSubmitting] = useState(false);
  const [status, setStatus] = useState({ type: "", message: "" });

  useEffect(() => {
    Promise.all([
      taxonomyApi.industries(),
      taxonomyApi.experienceLevels(),
      taxonomyApi.languages(),
      taxonomyApi.categories(),
      questionApi.generationRequests(),
    ]).then(([indRes, expRes, langRes, catRes, reqRes]) => {
      setIndustries(indRes.data || []);
      setLevels(expRes.data || []);
      setLanguages(langRes.data || []);
      setCategories(catRes.data || []);
      setRequests(reqRes.data?.results || reqRes.data || []);

      setForm((prev) => ({
        ...prev,
        industry: profile?.industry || indRes.data?.[0]?.id || "",
        experience_level: profile?.experience_level || expRes.data?.[2]?.id || expRes.data?.[0]?.id || "",
        language: profile?.preferred_language || langRes.data?.[0]?.id || "",
        category: catRes.data?.[0]?.id || "",
      }));
    });
  }, [profile]);

  useEffect(() => {
    if (!form.industry) return;
    taxonomyApi.fields(form.industry).then((res) => {
      const list = res.data || [];
      setFields(list);
      setForm((prev) => ({
        ...prev,
        career_field: list.some((f) => f.id === prev.career_field) ? prev.career_field : list[0]?.id || "",
      }));
    });
  }, [form.industry]);

  useEffect(() => {
    if (!form.career_field) return;
    taxonomyApi.roles(form.career_field).then((res) => {
      const list = res.data || [];
      setRoles(list);
      setForm((prev) => ({
        ...prev,
        job_role: list.some((r) => r.id === prev.job_role) ? prev.job_role : list[0]?.id || "",
      }));
    });
  }, [form.career_field]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setStatus({ type: "", message: "" });
    try {
      const res = await questionApi.generate({
        ...form,
        experience_level: Number(form.experience_level),
        language: Number(form.language),
        category: Number(form.category),
        requested_count: Number(form.requested_count),
      });
      await refreshProfile();
      setStatus({ type: "success", message: `Generated ${res.data.generated_count} questions successfully.` });
      navigate(`/dashboard/questions?generation_request=${res.data.id}`);
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">AI Interview Question Generator</h1>
        <p className="text-sm text-slate-600">Customize industry, role, difficulty, category, language, and quantity (validated against your plan quota).</p>
      </div>

      <AlertBanner type={status.type || "error"} message={status.message} />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <form onSubmit={handleGenerate} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label htmlFor="gen-ind" className="block text-sm font-medium text-slate-700">Industry</label>
                <select id="gen-ind" value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {industries.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="gen-field" className="block text-sm font-medium text-slate-700">Career Field</label>
                <select id="gen-field" value={form.career_field} onChange={(e) => setForm({ ...form, career_field: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {fields.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="gen-role" className="block text-sm font-medium text-slate-700">Job Role</label>
                <select id="gen-role" value={form.job_role} onChange={(e) => setForm({ ...form, job_role: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                </select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="gen-exp" className="block text-sm font-medium text-slate-700">Experience Level</label>
                <select id="gen-exp" value={form.experience_level} onChange={(e) => setForm({ ...form, experience_level: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {levels.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="gen-lang" className="block text-sm font-medium text-slate-700">Preparation Language</label>
                <select id="gen-lang" value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {languages.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                </select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="gen-cat" className="block text-sm font-medium text-slate-700">Question Category</label>
                <select id="gen-cat" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="gen-diff" className="block text-sm font-medium text-slate-700">Difficulty Level</label>
                <select id="gen-diff" value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {["EASY", "MEDIUM", "HARD", "EXPERT"].map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
            </div>

            <div>
              <span className="block text-sm font-medium text-slate-700">Question Quantity</span>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                {PRESET_QUANTITIES.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => setForm({ ...form, requested_count: q })}
                    className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                      Number(form.requested_count) === q ? "border-electric-600 bg-electric-600 text-white" : "border-slate-300 bg-white text-slate-700"
                    }`}
                  >
                    {q}
                  </button>
                ))}
                <label htmlFor="gen-custom-qty" className="sr-only">Custom quantity</label>
                <input
                  id="gen-custom-qty"
                  type="number"
                  min={1}
                  max={200}
                  value={form.requested_count}
                  onChange={(e) => setForm({ ...form, requested_count: e.target.value })}
                  className="w-24 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                />
              </div>
            </div>

            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={form.use_resume} onChange={(e) => setForm({ ...form, use_resume: e.target.checked })} className="h-4 w-4 rounded border-slate-300" />
              Personalize using my uploaded Resume (skills &amp; projects) if available
            </label>

            <button type="submit" disabled={submitting} className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60">
              <Sparkles className="h-4 w-4 text-electric-400" aria-hidden="true" />
              {submitting ? "Generating Structured Questions..." : "Generate Interview Questions"}
            </button>
          </form>
        </Card>

        <Card>
          <h2 className="text-base font-bold text-navy-900">Your Quota &amp; Recent Batches</h2>
          {profile?.subscription && (
            <div className="mt-3 rounded-lg bg-slate-50 p-3 text-xs space-y-1">
              <p><span className="font-semibold">Plan:</span> {profile.subscription.plan_name}</p>
              <p><span className="font-semibold">Daily Usage:</span> {profile.subscription.usage.daily_questions_used} / {profile.subscription.limits.daily_ai_question_limit}</p>
              <p><span className="font-semibold">Max Per Batch:</span> {profile.subscription.limits.max_questions_per_request}</p>
            </div>
          )}
          <ul className="mt-4 space-y-2.5 text-xs">
            {requests.slice(0, 6).map((r) => (
              <li key={r.id} className="flex items-center justify-between border-b border-slate-100 pb-2">
                <div>
                  <p className="font-semibold text-navy-900">{r.job_role_name}</p>
                  <p className="text-slate-500">{r.generated_count}/{r.requested_count} Qs • {r.language_name}</p>
                </div>
                <Badge tone={r.status === "COMPLETED" ? "green" : "amber"}>{r.status}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
