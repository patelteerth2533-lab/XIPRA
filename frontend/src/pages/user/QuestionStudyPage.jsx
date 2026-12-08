import { useCallback, useEffect, useState } from "react";
import { Bookmark, CheckCircle2, ChevronLeft, ChevronRight, Flag, Globe2, Search } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { profileApi, questionApi, taxonomyApi } from "../../api/services";
import { AlertBanner, Badge, Card, EmptyState, Spinner } from "../../components/UI";
import { useAuth } from "../../context/AuthContext";

const LANG_OPTIONS = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi / Hinglish" },
  { code: "gu", label: "Gujarati (ગુજરાતી)" },
];

export default function QuestionStudyPage() {
  const { profile, refreshProfile } = useAuth();
  const [params] = useSearchParams();
  const [questions, setQuestions] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);

  const [industries, setIndustries] = useState([]);
  const [categories, setCategories] = useState([]);
  const [languages, setLanguages] = useState([]);
  const [activeLang, setActiveLang] = useState(profile?.preferred_language_code || "en");

  const [filters, setFilters] = useState({
    search: "",
    industry: "",
    difficulty: "",
    category: "",
    technology: "",
    is_read: "",
    generation_request: params.get("generation_request") || "",
  });

  const [practiceInput, setPracticeInput] = useState("");
  const [showPractice, setShowPractice] = useState(false);
  const [reportText, setReportText] = useState("");
  const [reportOpen, setReportOpen] = useState(false);
  const [banner, setBanner] = useState({ type: "", message: "" });

  useEffect(() => {
    if (profile?.preferred_language_code) {
      setActiveLang(profile.preferred_language_code);
    }
  }, [profile?.preferred_language_code]);

  useEffect(() => {
    Promise.all([taxonomyApi.industries(), taxonomyApi.categories(), taxonomyApi.languages()]).then(
      ([indRes, catRes, langRes]) => {
        setIndustries(indRes.data || []);
        setCategories(catRes.data || []);
        setLanguages(langRes.data || []);
      }
    );
  }, []);

  const loadDetail = useCallback(async (id, langOverride) => {
    setDetailLoading(true);
    try {
      const res = await questionApi.detail(id, langOverride || activeLang);
      setSelected(res.data);
      setReportOpen(false);
      setShowPractice(false);
      setPracticeInput("");
    } finally {
      setDetailLoading(false);
    }
  }, [activeLang]);

  const fetchList = useCallback(() => {
    setLoading(true);
    const cleanParams = Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== ""));
    questionApi
      .list(cleanParams)
      .then((res) => {
        const items = res.data?.results || [];
        setQuestions(items);
        if (items.length && (!selected || !items.some((i) => i.id === selected.id))) {
          loadDetail(items[0].id, activeLang);
        } else if (!items.length) {
          setSelected(null);
        }
      })
      .finally(() => setLoading(false));
  }, [filters]);

  useEffect(() => {
    fetchList();
  }, [fetchList]);

  const handleLanguageSwitch = async (langCode) => {
    setActiveLang(langCode);
    const matched = languages.find((l) => l.code === langCode);
    if (matched) {
      try {
        await profileApi.update({ preferred_language: matched.id });
        await refreshProfile();
      } catch {
        // Still switch local question view immediately
      }
    }
    if (selected) {
      loadDetail(selected.id, langCode);
    }
  };

  const handleToggleRead = async () => {
    if (!selected) return;
    if (selected.is_read) {
      await questionApi.markUnread(selected.id);
      setSelected({ ...selected, is_read: false });
      setQuestions((prev) => prev.map((q) => (q.id === selected.id ? { ...q, is_read: false } : q)));
    } else {
      await questionApi.markRead(selected.id, 45);
      setSelected({ ...selected, is_read: true });
      setQuestions((prev) => prev.map((q) => (q.id === selected.id ? { ...q, is_read: true } : q)));
    }
  };

  const handleToggleBookmark = async () => {
    if (!selected) return;
    const res = await questionApi.toggleBookmark(selected.id);
    const nextVal = res.data.is_bookmarked;
    setSelected({ ...selected, is_bookmarked: nextVal });
    setQuestions((prev) => prev.map((q) => (q.id === selected.id ? { ...q, is_bookmarked: nextVal } : q)));
  };

  const handleReport = async (e) => {
    e.preventDefault();
    if (!selected) return;
    await questionApi.report(selected.id, reportText);
    setReportText("");
    setReportOpen(false);
    setBanner({ type: "success", message: "Report submitted to administrators for quality review." });
  };

  const currentIndex = selected ? questions.findIndex((q) => q.id === selected.id) : -1;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Question Bank &amp; Multilingual Study</h1>
          <p className="text-sm text-slate-600">
            Original questions are always in English. Explanations and simple answers adapt to your selected language.
          </p>
        </div>

        {/* Instant Language Switcher */}
        <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 shadow-sm">
          <Globe2 className="h-4 w-4 text-electric-600" aria-hidden="true" />
          <label htmlFor="study-lang-select" className="text-xs font-semibold text-slate-600">Explanation Language:</label>
          <select
            id="study-lang-select"
            value={activeLang}
            onChange={(e) => handleLanguageSwitch(e.target.value)}
            className="rounded border border-slate-200 px-2 py-1 text-xs font-semibold text-navy-900"
          >
            {LANG_OPTIONS.map((l) => (
              <option key={l.code} value={l.code}>{l.label}</option>
            ))}
          </select>
        </div>
      </div>

      <AlertBanner type={banner.type || "error"} message={banner.message} />

      {/* Search & Filters */}
      <Card className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div className="lg:col-span-2 relative">
          <label htmlFor="q-search" className="sr-only">Search questions</label>
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
          <input
            id="q-search"
            value={filters.search}
            onChange={(e) => setFilters({ ...filters, search: e.target.value })}
            placeholder="Search questions, React, Python, API..."
            className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <select aria-label="Filter by industry" value={filters.industry} onChange={(e) => setFilters({ ...filters, industry: e.target.value })} className="rounded-lg border border-slate-300 px-2.5 py-2 text-sm">
          <option value="">All Industries</option>
          {industries.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
        </select>
        <select aria-label="Filter by difficulty" value={filters.difficulty} onChange={(e) => setFilters({ ...filters, difficulty: e.target.value })} className="rounded-lg border border-slate-300 px-2.5 py-2 text-sm">
          <option value="">All Difficulties</option>
          <option value="EASY">Easy (Beginner)</option>
          <option value="MEDIUM">Medium (Practical)</option>
          <option value="HARD">Hard (Advanced)</option>
          <option value="EXPERT">Expert</option>
        </select>
        <select aria-label="Filter by category" value={filters.category} onChange={(e) => setFilters({ ...filters, category: e.target.value })} className="rounded-lg border border-slate-300 px-2.5 py-2 text-sm">
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <select aria-label="Filter by completion status" value={filters.is_read} onChange={(e) => setFilters({ ...filters, is_read: e.target.value })} className="rounded-lg border border-slate-300 px-2.5 py-2 text-sm">
          <option value="">All Questions</option>
          <option value="false">Unread Only</option>
          <option value="true">Completed Only</option>
        </select>
      </Card>

      {loading ? (
        <Spinner label="Loading question bank..." />
      ) : questions.length === 0 ? (
        <EmptyState title="No matching questions" description="Adjust your filters or generate a new personalized question batch." />
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Question List */}
          <div className="lg:col-span-4 space-y-2 max-h-[75vh] overflow-y-auto pr-1">
            {questions.map((q) => (
              <button
                key={q.id}
                type="button"
                onClick={() => loadDetail(q.id, activeLang)}
                className={`w-full rounded-xl border p-3.5 text-left transition ${
                  selected?.id === q.id ? "border-electric-600 bg-blue-50/50" : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <Badge tone={q.difficulty === "EASY" ? "green" : q.difficulty === "MEDIUM" ? "blue" : "amber"}>{q.difficulty}</Badge>
                    {q.technology && <Badge tone="slate">{q.technology}</Badge>}
                  </div>
                  <div className="flex items-center gap-1.5 text-xs">
                    {q.is_read && <CheckCircle2 className="h-4 w-4 text-emerald-600" aria-label="Completed" />}
                    {q.is_bookmarked && <Bookmark className="h-4 w-4 text-amber-500 fill-amber-500" aria-label="Bookmarked" />}
                  </div>
                </div>
                <p className="mt-2 line-clamp-2 text-sm font-semibold text-navy-900">{q.title}</p>
                <p className="mt-1 text-xs text-slate-500">{q.job_role_name} • {q.category_name}</p>
              </button>
            ))}
          </div>

          {/* Standard 9-Part Question Study Layout */}
          <div className="lg:col-span-8">
            {detailLoading || !selected ? (
              <Spinner label="Loading study guide..." />
            ) : (
              <Card className="space-y-5">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                  <div className="space-y-2">
                    <div className="flex flex-wrap gap-1.5">
                      <Badge tone="navy">{selected.industry_name}</Badge>
                      <Badge tone="blue">{selected.job_role_name}</Badge>
                      {selected.technology && <Badge tone="slate">{selected.technology}</Badge>}
                      <Badge tone={selected.difficulty === "EASY" ? "green" : "amber"}>Difficulty: {selected.difficulty}</Badge>
                    </div>
                    <div>
                      <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">1. Original Question (English)</p>
                      <h2 className="text-lg font-bold text-navy-900">{selected.title}</h2>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={handleToggleRead}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                        selected.is_read ? "bg-emerald-600 text-white" : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <CheckCircle2 className="h-4 w-4" />
                      {selected.is_read ? "Completed" : "Mark Completed"}
                    </button>
                    <button
                      type="button"
                      onClick={handleToggleBookmark}
                      className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                        selected.is_bookmarked ? "border-amber-400 bg-amber-50 text-amber-800" : "border-slate-300 bg-white text-slate-700"
                      }`}
                    >
                      <Bookmark className="h-4 w-4" />
                      {selected.is_bookmarked ? "Bookmarked" : "Bookmark"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setReportOpen(!reportOpen)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-50"
                    >
                      <Flag className="h-3.5 w-3.5" /> Report
                    </button>
                  </div>
                </div>

                {reportOpen && (
                  <form onSubmit={handleReport} className="rounded-lg border border-amber-200 bg-amber-50 p-3 space-y-2">
                    <label htmlFor="report-reason" className="block text-xs font-semibold text-amber-900">Report incorrect or unclear explanation</label>
                    <textarea id="report-reason" required minLength={5} value={reportText} onChange={(e) => setReportText(e.target.value)} className="w-full rounded border border-amber-300 p-2 text-xs" rows={2} />
                    <button type="submit" className="rounded bg-amber-700 px-3 py-1 text-xs font-semibold text-white">Submit Report</button>
                  </form>
                )}

                {selected.answer && (
                  <div className="space-y-4 text-sm text-slate-700">
                    {/* 2. Question Explanation - Selected Language */}
                    <div className="rounded-lg border border-blue-100 bg-blue-50/50 p-3.5">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-electric-600">
                        Question Explanation ({LANG_OPTIONS.find((l) => l.code === activeLang)?.label || "English"})
                      </h3>
                      <p className="mt-1 leading-relaxed text-navy-900">{selected.answer.question_explanation}</p>
                    </div>

                    {/* 3. Simple Answer - Selected Language */}
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">
                        Simple Answer ({LANG_OPTIONS.find((l) => l.code === activeLang)?.label || "English"})
                      </h3>
                      <p className="mt-1 whitespace-pre-line leading-relaxed">{selected.answer.simple_answer}</p>
                    </div>

                    {/* 4. Interview Answer - Always English */}
                    <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-3.5">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-800">
                        Interview-Ready Answer (English)
                      </h3>
                      <p className="mt-1 whitespace-pre-line leading-relaxed text-navy-900">{selected.answer.interview_answer_en}</p>
                    </div>

                    {/* 5. Real-Life Example */}
                    {selected.answer.real_world_example && (
                      <div>
                        <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">Real-Life Example</h3>
                        <p className="mt-1 leading-relaxed">{selected.answer.real_world_example}</p>
                      </div>
                    )}

                    {/* Code Example if applicable */}
                    {selected.answer.code_example && (
                      <div>
                        <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">Code Example</h3>
                        <pre className="mt-1 overflow-x-auto rounded-lg bg-navy-950 p-3 text-xs text-slate-100">{selected.answer.code_example}</pre>
                      </div>
                    )}

                    {/* 6. Important Points to Remember */}
                    {selected.answer.important_points?.length > 0 && (
                      <div>
                        <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">Important Points to Remember</h3>
                        <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-slate-700">
                          {selected.answer.important_points.map((pt, i) => <li key={i}>{pt}</li>)}
                        </ul>
                      </div>
                    )}

                    {/* 7. Related Topics */}
                    {(selected.answer.related_topics?.length > 0 || selected.related_skills_json?.length > 0) && (
                      <div>
                        <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">Related Topics</h3>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {(selected.answer.related_topics?.length ? selected.answer.related_topics : selected.related_skills_json).map((t) => (
                            <Badge key={t} tone="blue">{t}</Badge>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* 8. Practice / Self-Assessment */}
                    <div className="rounded-lg border border-slate-200 p-3.5">
                      <div className="flex items-center justify-between">
                        <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">Practice Answering in Your Own Words</h3>
                        <button type="button" onClick={() => setShowPractice(!showPractice)} className="text-xs font-semibold text-electric-600 hover:underline">
                          {showPractice ? "Hide Practice Box" : "Try Speaking / Writing Answer"}
                        </button>
                      </div>
                      {showPractice && (
                        <div className="mt-3 space-y-2">
                          <textarea
                            rows={3}
                            value={practiceInput}
                            onChange={(e) => setPracticeInput(e.target.value)}
                            placeholder="Write your practice answer in English to compare against the Interview-Ready Answer..."
                            className="w-full rounded-lg border border-slate-300 p-2.5 text-xs"
                          />
                          <div className="flex items-center justify-between text-xs text-slate-500">
                            <span>{practiceInput.trim() ? practiceInput.trim().split(/\s+/).length : 0} words practiced</span>
                            {!selected.is_read && (
                              <button type="button" onClick={handleToggleRead} className="rounded bg-emerald-600 px-3 py-1 font-semibold text-white">
                                Mark Practiced &amp; Completed
                              </button>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                <div className="flex items-center justify-between border-t border-slate-100 pt-4">
                  <button
                    type="button"
                    disabled={currentIndex <= 0}
                    onClick={() => loadDetail(questions[currentIndex - 1].id, activeLang)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
                  >
                    <ChevronLeft className="h-4 w-4" /> Previous Question
                  </button>
                  <span className="text-xs text-slate-500">Question {currentIndex + 1} of {questions.length}</span>
                  <button
                    type="button"
                    disabled={currentIndex < 0 || currentIndex >= questions.length - 1}
                    onClick={() => loadDetail(questions[currentIndex + 1].id, activeLang)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
                  >
                    Next Question <ChevronRight className="h-4 w-4" />
                  </button>
                </div>
              </Card>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
