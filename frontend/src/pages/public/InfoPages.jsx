import { useEffect, useState } from "react";
import { Check } from "lucide-react";
import { Link } from "react-router-dom";
import { subscriptionApi } from "../../api/services";
import { Card, Spinner } from "../../components/UI";

export function AboutPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-16 sm:px-6">
      <h1 className="text-3xl font-bold text-navy-900">About AI Interview Preparation Platform</h1>
      <p className="mt-4 text-slate-600 leading-relaxed">
        Most career platforms focus narrowly on software coding puzzles. We built XIPRA Interview AI so candidates in
        Healthcare, Finance, Legal Services, Hospitality, Engineering, Digital Marketing, UI/UX Design, Operations,
        and Software Development get structured, resume-grounded interview mastery in the language they think best in.
      </p>
      <div className="mt-8 grid gap-6 sm:grid-cols-2">
        <Card>
          <h2 className="text-lg font-bold text-navy-900">Commercial SaaS Rigor</h2>
          <p className="mt-2 text-sm text-slate-600">
            Immutable mock test records, backend-enforced subscription limits, private encrypted resume handling, and full
            administrator observability.
          </p>
        </Card>
        <Card>
          <h2 className="text-lg font-bold text-navy-900">Factuality First</h2>
          <p className="mt-2 text-sm text-slate-600">
            AI question generation never fabricates unverified company interview claims, and written evaluations clearly
            separate factual accuracy from writing style.
          </p>
        </Card>
      </div>
    </div>
  );
}

export function FeaturesPage() {
  const sections = [
    ["Multi-Industry Taxonomy", "25+ industries, dynamically managed career fields, job roles, and experience levels from Student to Senior."],
    ["Resume Intelligence", "PDF/DOCX upload, magic-byte validation, private access control, skill gap analysis, and project-specific questions."],
    ["Question Study Workspace", "Detailed answers, simple & technical breakdowns, code & real-world examples, common mistakes, tips, and explicit Read tracking."],
    ["MCQ & Written Mock Tests", "Timed exams with question navigators, review flags, auto-submission, and multi-rubric AI grading."],
    ["Performance Analytics", "Score trends, topic mastery, strong vs weak areas, and historical attempt comparisons."],
    ["Admin Control Plane", "Full user activity drill-down, question moderation, taxonomy CRUD, plan configuration, and CSV exports."],
  ];
  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <h1 className="text-3xl font-bold text-navy-900">Platform Features</h1>
      <p className="mt-2 text-slate-600">Every module needed to take a candidate from resume upload to offer readiness.</p>
      <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {sections.map(([title, desc]) => (
          <Card key={title}>
            <h2 className="text-base font-bold text-navy-900">{title}</h2>
            <p className="mt-2 text-sm text-slate-600">{desc}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}

export function PricingPage() {
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    subscriptionApi
      .plans()
      .then((res) => setPlans(res.data || []))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-5xl px-4 py-16 sm:px-6">
      <div className="text-center">
        <h1 className="text-3xl font-bold text-navy-900">Transparent Freemium Pricing</h1>
        <p className="mt-2 text-slate-600">Plan limits and feature entitlements are dynamically configured by platform administrators.</p>
      </div>
      {loading ? (
        <Spinner label="Loading subscription plans..." />
      ) : (
        <div className="mt-10 grid gap-6 md:grid-cols-2">
          {plans.map((plan) => (
            <Card key={plan.id} className={plan.code !== "FREE" ? "border-electric-500 ring-1 ring-electric-500" : ""}>
              <div className="flex items-baseline justify-between">
                <h2 className="text-xl font-bold text-navy-900">{plan.name}</h2>
                <span className="text-2xl font-extrabold text-navy-900">
                  ${plan.price_monthly}
                  <span className="text-xs font-normal text-slate-500">/mo</span>
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">{plan.description}</p>
              <ul className="mt-6 space-y-2.5 text-sm text-slate-700">
                <li className="flex items-center gap-2"><Check className="h-4 w-4 text-emerald-600" /> {plan.daily_practice_limit} practice questions / day</li>
                <li className="flex items-center gap-2"><Check className="h-4 w-4 text-emerald-600" /> {plan.daily_ai_question_limit} AI generated questions / day</li>
                <li className="flex items-center gap-2"><Check className="h-4 w-4 text-emerald-600" /> {plan.monthly_mock_test_limit} mock tests &amp; {plan.monthly_resume_analysis_limit} resume analyses / month</li>
                <li className="flex items-center gap-2"><Check className="h-4 w-4 text-emerald-600" /> {plan.max_bookmarks} bookmarks &amp; {plan.max_learning_roadmaps < 0 ? "Unlimited" : plan.max_learning_roadmaps} roadmaps</li>
                {plan.allow_advanced_resume_analysis && <li className="flex items-center gap-2"><Check className="h-4 w-4 text-emerald-600" /> Advanced Resume &amp; Priority AI</li>}
                {plan.allow_advanced_analytics && <li className="flex items-center gap-2"><Check className="h-4 w-4 text-emerald-600" /> Detailed Performance Analytics</li>}
              </ul>
              <Link
                to="/register"
                className="mt-6 block w-full rounded-lg bg-navy-900 py-2.5 text-center text-sm font-semibold text-white hover:bg-navy-800"
              >
                Get Started with {plan.name}
              </Link>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export function ContactPage() {
  const [sent, setSent] = useState(false);
  return (
    <div className="mx-auto max-w-xl px-4 py-16 sm:px-6">
      <h1 className="text-3xl font-bold text-navy-900">Contact Us</h1>
      <p className="mt-2 text-sm text-slate-600">Questions about enterprise licensing, university cohorts, or support? Reach out below.</p>
      <Card className="mt-6">
        {sent ? (
          <p role="status" className="text-sm font-medium text-emerald-700">Thank you! Our team has received your inquiry.</p>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setSent(true);
            }}
            className="space-y-4"
          >
            <div>
              <label htmlFor="contact-name" className="block text-sm font-medium text-slate-700">Full Name</label>
              <input id="contact-name" required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="contact-email" className="block text-sm font-medium text-slate-700">Email</label>
              <input id="contact-email" type="email" required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="contact-msg" className="block text-sm font-medium text-slate-700">Message</label>
              <textarea id="contact-msg" rows={4} required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <button type="submit" className="rounded-lg bg-electric-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-electric-500">
              Send Message
            </button>
          </form>
        )}
      </Card>
    </div>
  );
}
