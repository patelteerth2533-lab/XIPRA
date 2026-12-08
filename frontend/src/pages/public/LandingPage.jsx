import { useEffect, useState } from "react";
import { ArrowRight, BookOpenCheck, BrainCircuit, CheckCircle2, FileSearch, Globe2, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { taxonomyApi } from "../../api/services";

export default function LandingPage() {
  const [industries, setIndustries] = useState([]);

  useEffect(() => {
    taxonomyApi
      .industries()
      .then((res) => setIndustries(res.data || []))
      .catch(() => {});
  }, []);

  return (
    <div>
      {/* Hero */}
      <section className="bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 text-white">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:py-24">
          <div className="max-w-3xl">
            <span className="inline-flex items-center rounded-full border border-blue-400/30 bg-blue-500/10 px-3 py-1 text-xs font-semibold text-blue-200">
              One Platform. Every Career. Every Industry.
            </span>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight sm:text-5xl">
              Smarter Interview Preparation Across 25+ Global Industries
            </h1>
            <p className="mt-5 text-lg text-slate-300">
              Upload your resume, choose your career role and preferred language (English, Hindi, Gujarati, or Hinglish),
              generate structured AI interview questions, practice timed MCQ &amp; AI-evaluated written mock tests, and track measurable improvement.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                to="/register"
                className="inline-flex items-center gap-2 rounded-lg bg-electric-500 px-6 py-3 text-sm font-semibold text-white shadow hover:bg-electric-400"
              >
                Start Free Preparation
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                to="/pricing"
                className="inline-flex items-center rounded-lg border border-slate-500 px-6 py-3 text-sm font-semibold text-white hover:bg-white/10"
              >
                Compare Free &amp; Premium
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Core Pillars */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <h2 className="text-2xl font-bold text-navy-900">Built Like a Commercial SaaS Career Coach</h2>
        <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {[
            {
              icon: BrainCircuit,
              title: "Structured AI Question Generation",
              desc: "Generate 10 to 200 role-specific questions with detailed answers, simple/technical explanations, real-world examples, common mistakes, and interview tips.",
            },
            {
              icon: FileSearch,
              title: "Resume-Personalized Prep",
              desc: "Upload PDF or DOCX resumes to extract skills, projects, and missing-skill gaps, then generate targeted interview drills from your real experience.",
            },
            {
              icon: Globe2,
              title: "Multilingual Technical Accuracy",
              desc: "Study in English, Hindi, Gujarati, or Hinglish while automatically preserving essential domain and programming terminology in English.",
            },
            {
              icon: BookOpenCheck,
              title: "Verified Study & Reading Tracking",
              desc: "Mark questions as Read, Bookmark for revision, filter unread sets, and maintain a timestamped reading log.",
            },
            {
              icon: CheckCircle2,
              title: "MCQ & AI-Evaluated Written Tests",
              desc: "Attempt timed MCQ exams or written-answer mocks evaluated by AI across factual accuracy, technical depth, completeness, and clarity.",
            },
            {
              icon: ShieldCheck,
              title: "Full Admin Governance & Analytics",
              desc: "Administrators manage industries, roles, question moderation, subscription limits, and inspect complete user learning & test histories.",
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                <Icon className="h-6 w-6 text-electric-600" aria-hidden="true" />
                <h3 className="mt-4 text-base font-bold text-navy-900">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-600">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Live Industries from Backend DB */}
      <section className="border-t border-slate-200 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold text-navy-900">Supported Industries</h2>
              <p className="mt-1 text-sm text-slate-600">Dynamically loaded from the platform taxonomy database.</p>
            </div>
            <Link to="/register" className="text-sm font-semibold text-electric-600 hover:underline">
              Choose your career role &rarr;
            </Link>
          </div>
          <div className="mt-6 flex flex-wrap gap-2.5">
            {industries.map((ind) => (
              <span key={ind.id} className="rounded-full border border-slate-200 bg-slate-50 px-3.5 py-1.5 text-xs font-medium text-navy-900">
                {ind.name}
              </span>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
