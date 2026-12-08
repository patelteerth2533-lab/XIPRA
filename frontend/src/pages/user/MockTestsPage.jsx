import { useEffect, useState } from "react";
import { Clock, Flag, Play } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { extractErrorMessage } from "../../api/client";
import { mockTestApi, taxonomyApi } from "../../api/services";
import { AlertBanner, Badge, Card, Spinner } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

export function MockTestsPage() {
  const { profile } = useAuth();
  const navigate = useNavigate();

  const [tests, setTests] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [industries, setIndustries] = useState([]);
  const [fields, setFields] = useState([]);
  const [roles, setRoles] = useState([]);
  const [languages, setLanguages] = useState([]);

  const [form, setForm] = useState({
    title: "Role Readiness Mock Test",
    test_type: "MCQ",
    industry: "",
    career_field: "",
    job_role: "",
    language: "",
    difficulty: "MIXED",
    question_count: 5,
    duration_minutes: 15,
    is_resume_based: false,
  });
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      mockTestApi.list(),
      mockTestApi.attempts(),
      taxonomyApi.industries(),
      taxonomyApi.languages(),
    ])
      .then(([tRes, aRes, indRes, langRes]) => {
        setTests(tRes.data || []);
        setAttempts(aRes.data?.results || aRes.data || []);
        setIndustries(indRes.data || []);
        setLanguages(langRes.data || []);
        setForm((prev) => ({
          ...prev,
          industry: profile?.industry || indRes.data?.[0]?.id || "",
          language: profile?.preferred_language || langRes.data?.[0]?.id || "",
        }));
      })
      .finally(() => setLoading(false));
  }, [profile]);

  useEffect(() => {
    if (!form.industry) return;
    taxonomyApi.fields(form.industry).then((res) => {
      const list = res.data || [];
      setFields(list);
      setForm((prev) => ({ ...prev, career_field: list[0]?.id || "" }));
    });
  }, [form.industry]);

  useEffect(() => {
    if (!form.career_field) return;
    taxonomyApi.roles(form.career_field).then((res) => {
      const list = res.data || [];
      setRoles(list);
      setForm((prev) => ({ ...prev, job_role: list[0]?.id || "" }));
    });
  }, [form.career_field]);

  const handleCreateAndStart = async (e) => {
    e.preventDefault();
    setError("");
    setCreating(true);
    try {
      const created = await mockTestApi.create({
        title: form.title,
        test_type: form.test_type,
        industry: form.industry,
        job_role: form.job_role,
        language: Number(form.language),
        difficulty: form.difficulty,
        question_count: Number(form.question_count),
        duration_minutes: Number(form.duration_minutes),
        is_resume_based: form.is_resume_based,
      });
      const attempt = await mockTestApi.startAttempt(created.data.id);
      navigate(`/dashboard/mock-tests/attempt/${attempt.data.id}`);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCreating(false);
    }
  };

  const handleRetry = async (testId) => {
    const attempt = await mockTestApi.startAttempt(testId);
    navigate(`/dashboard/mock-tests/attempt/${attempt.data.id}`);
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">MCQ &amp; Written Mock Examinations</h1>
        <p className="text-sm text-slate-600">Configure custom timed mock tests from your question bank or resume context.</p>
      </div>

      <AlertBanner message={error} />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="text-base font-bold text-navy-900">Create &amp; Launch Custom Mock Test</h2>
          <form onSubmit={handleCreateAndStart} className="mt-4 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="mt-title" className="block text-sm font-medium text-slate-700">Test Name</label>
                <input id="mt-title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label htmlFor="mt-type" className="block text-sm font-medium text-slate-700">Exam Format</label>
                <select id="mt-type" value={form.test_type} onChange={(e) => setForm({ ...form, test_type: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  <option value="MCQ">MCQ Mock Test (Instant Scoring)</option>
                  <option value="WRITTEN">Written Answer Mock Test (AI Evaluated)</option>
                </select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label htmlFor="mt-ind" className="block text-sm font-medium text-slate-700">Industry</label>
                <select id="mt-ind" value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {industries.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="mt-role" className="block text-sm font-medium text-slate-700">Job Role</label>
                <select id="mt-role" value={form.job_role} onChange={(e) => setForm({ ...form, job_role: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="mt-lang" className="block text-sm font-medium text-slate-700">Language</label>
                <select id="mt-lang" value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {languages.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                </select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label htmlFor="mt-diff" className="block text-sm font-medium text-slate-700">Difficulty</label>
                <select id="mt-diff" value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {["MIXED", "EASY", "MEDIUM", "HARD", "EXPERT"].map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="mt-qty" className="block text-sm font-medium text-slate-700">Questions</label>
                <input id="mt-qty" type="number" min={1} max={50} value={form.question_count} onChange={(e) => setForm({ ...form, question_count: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label htmlFor="mt-dur" className="block text-sm font-medium text-slate-700">Duration (mins)</label>
                <input id="mt-dur" type="number" min={5} max={180} value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
            </div>

            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={form.is_resume_based} onChange={(e) => setForm({ ...form, is_resume_based: e.target.checked })} className="h-4 w-4 rounded border-slate-300" />
              Focus on my Resume-Personalized questions
            </label>

            <button type="submit" disabled={creating} className="inline-flex items-center gap-2 rounded-lg bg-electric-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-electric-500 disabled:opacity-60">
              <Play className="h-4 w-4" />
              {creating ? "Preparing Exam..." : "Create & Start Mock Test"}
            </button>
          </form>
        </Card>

        <Card>
          <h2 className="text-base font-bold text-navy-900">Recent Attempts</h2>
          <ul className="mt-3 space-y-2.5 text-xs">
            {attempts.length === 0 ? (
              <li className="text-slate-500">No attempts recorded yet.</li>
            ) : (
              attempts.slice(0, 8).map((a) => (
                <li key={a.id} className="flex items-center justify-between border-b border-slate-100 pb-2">
                  <div>
                    <p className="font-semibold text-navy-900">{a.mock_test_title}</p>
                    <p className="text-slate-500">{a.test_type} • Attempt #{a.attempt_number}</p>
                  </div>
                  {a.status === "COMPLETED" ? (
                    <Link to={`/dashboard/results/${a.id}`} className="font-semibold text-electric-600 hover:underline">
                      {a.result?.percentage}% View &rarr;
                    </Link>
                  ) : (
                    <Link to={`/dashboard/mock-tests/attempt/${a.id}`} className="font-semibold text-amber-700 hover:underline">
                      Resume
                    </Link>
                  )}
                </li>
              ))
            )}
          </ul>
        </Card>
      </div>

      {tests.length > 0 && (
        <Card>
          <h2 className="text-base font-bold text-navy-900">Your Configured Mock Tests (Retry Any)</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {tests.map((t) => (
              <div key={t.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs">
                <div>
                  <p className="font-semibold text-navy-900">{t.title}</p>
                  <p className="text-slate-500">{t.test_type} • {t.question_count} Qs • {t.duration_minutes}m</p>
                </div>
                <button type="button" onClick={() => handleRetry(t.id)} className="rounded bg-navy-900 px-3 py-1.5 font-semibold text-white">
                  Retry
                </button>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

export function TestRunnerPage() {
  const { attemptId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [answers, setAnswers] = useState({});
  const [index, setIndex] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    mockTestApi.attemptDetail(attemptId).then((res) => {
      setData(res.data);
      setAnswers(res.data.saved_answers || {});
      const rem = Math.max(0, Math.floor((new Date(res.data.attempt.expires_at) - Date.now()) / 1000));
      setSecondsLeft(rem);
    });
  }, [attemptId]);

  const handleSubmit = async (auto = false) => {
    if (submitting) return;
    setSubmitting(true);
    try {
      await mockTestApi.submit(attemptId, auto);
      navigate(`/dashboard/results/${attemptId}`);
    } finally {
      setSubmitting(false);
    }
  };

  useEffect(() => {
    if (!data || data.attempt.status !== "IN_PROGRESS") return;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          handleSubmit(true);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [data]);

  if (!data) return <Spinner label="Loading exam session..." />;

  const { attempt, questions } = data;
  const current = questions[index];
  const currentAns = answers[current.id] || { selected_options: [], written_answer: "", is_marked_for_review: false };
  const isMcq = attempt.test_type === "MCQ";

  const saveAnswer = async (patch) => {
    const updated = { ...currentAns, ...patch };
    setAnswers((prev) => ({ ...prev, [current.id]: updated }));
    await mockTestApi.saveAnswer(attemptId, {
      mock_test_question_id: current.id,
      ...patch,
    });
  };

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const secs = String(secondsLeft % 60).padStart(2, "0");
  const wordCount = (currentAns.written_answer || "").trim() ? currentAns.written_answer.trim().split(/\s+/).length : 0;

  return (
    <div className="space-y-5">
      <Card className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-bold text-navy-900">{attempt.mock_test_title}</h1>
          <p className="text-xs text-slate-500">Question {index + 1} of {questions.length} • {attempt.test_type} Mode</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 rounded-lg bg-navy-950 px-3 py-1.5 text-sm font-mono font-bold text-white" aria-live="off">
            <Clock className="h-4 w-4 text-electric-400" />
            <span>{mins}:{secs}</span>
          </div>
          <button type="button" onClick={() => handleSubmit(false)} disabled={submitting} className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-500">
            {submitting ? "Submitting..." : "Submit Test"}
          </button>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-9 space-y-5">
          <div className="flex items-center justify-between">
            <div className="flex gap-2">
              <Badge tone="blue">{current.category_name}</Badge>
              <Badge tone="amber">{current.difficulty}</Badge>
            </div>
            <button
              type="button"
              onClick={() => saveAnswer({ is_marked_for_review: !currentAns.is_marked_for_review })}
              className={`inline-flex items-center gap-1 rounded-lg border px-3 py-1 text-xs font-semibold ${
                currentAns.is_marked_for_review ? "border-amber-400 bg-amber-50 text-amber-800" : "border-slate-300 text-slate-600"
              }`}
            >
              <Flag className="h-3.5 w-3.5" /> {currentAns.is_marked_for_review ? "Marked for Review" : "Mark for Review"}
            </button>
          </div>

          <h2 className="text-base font-bold text-navy-900">{current.title}</h2>
          {current.question_explanation && current.question_explanation !== current.title && (
            <p className="rounded-lg bg-blue-50/50 px-3 py-2 text-xs text-slate-700">{current.question_explanation}</p>
          )}

          {isMcq ? (
            <div className="space-y-2.5">
              {current.options.map((opt) => {
                const checked = (currentAns.selected_options || []).includes(opt.key);
                return (
                  <label
                    key={opt.key}
                    className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3.5 text-sm ${
                      checked ? "border-electric-600 bg-blue-50/50" : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <input
                      type="radio"
                      name={`q-${current.id}`}
                      checked={checked}
                      onChange={() => saveAnswer({ selected_options: [opt.key] })}
                      className="mt-1 h-4 w-4"
                    />
                    <span><strong className="mr-1.5">{opt.key}.</strong>{opt.text}</span>
                  </label>
                );
              })}
            </div>
          ) : (
            <div>
              <label htmlFor="written-ans" className="block text-xs font-semibold uppercase tracking-wider text-slate-500">Your Written Answer</label>
              <textarea
                id="written-ans"
                rows={8}
                value={currentAns.written_answer || ""}
                onChange={(e) => setAnswers((prev) => ({ ...prev, [current.id]: { ...currentAns, written_answer: e.target.value } }))}
                onBlur={() => saveAnswer({ written_answer: currentAns.written_answer || "" })}
                placeholder="Write a structured, technically accurate response with real-world examples..."
                className="mt-2 w-full rounded-lg border border-slate-300 p-3 text-sm"
              />
              <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
                <span>{wordCount} words • {(currentAns.written_answer || "").length} characters</span>
                <button type="button" onClick={() => saveAnswer({ written_answer: currentAns.written_answer || "" })} className="font-semibold text-electric-600 hover:underline">
                  Save Draft
                </button>
              </div>
            </div>
          )}

          <div className="flex justify-between border-t border-slate-100 pt-4">
            <button type="button" disabled={index === 0} onClick={() => setIndex(index - 1)} className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold disabled:opacity-40">
              Previous
            </button>
            <button type="button" disabled={index === questions.length - 1} onClick={() => setIndex(index + 1)} className="rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white disabled:opacity-40">
              Next
            </button>
          </div>
        </Card>

        <Card className="lg:col-span-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">Question Navigator</h2>
          <div className="mt-3 grid grid-cols-5 gap-2">
            {questions.map((q, idx) => {
              const a = answers[q.id];
              const answered = isMcq ? Boolean(a?.selected_options?.length) : Boolean(a?.written_answer?.trim());
              return (
                <button
                  key={q.id}
                  type="button"
                  onClick={() => setIndex(idx)}
                  className={`rounded-lg py-2 text-xs font-bold border ${
                    idx === index
                      ? "border-navy-900 bg-navy-900 text-white"
                      : a?.is_marked_for_review
                      ? "border-amber-400 bg-amber-100 text-amber-900"
                      : answered
                      ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                      : "border-slate-200 bg-white text-slate-600"
                  }`}
                >
                  {idx + 1}
                </button>
              );
            })}
          </div>
        </Card>
      </div>
    </div>
  );
}
