import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { mockTestApi } from "../../api/services";
import { Badge, Card, Spinner, StatCard } from "../../components/UI";

export default function TestResultPage() {
  const { attemptId } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    mockTestApi
      .result(attemptId)
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, [attemptId]);

  if (loading) return <Spinner label="Loading test results & evaluations..." />;
  if (!data) return null;

  const { attempt, result, question_reviews } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Mock Test Result: {attempt.mock_test_title}</h1>
          <p className="text-sm text-slate-600">{attempt.test_type} • Attempt #{attempt.attempt_number} • Completed {new Date(attempt.submitted_at || attempt.started_at).toLocaleString()}</p>
        </div>
        <Link to="/dashboard/mock-tests" className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white">
          Back to Mock Tests
        </Link>
      </div>

      {result && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Final Score" value={`${result.percentage}%`} hint={`${result.obtained_marks} / ${result.total_marks} marks`} />
            <StatCard label="Correct Answers" value={result.correct_count} hint={`Out of ${result.total_questions}`} accent="text-emerald-600 bg-emerald-50" />
            <StatCard label="Incorrect / Unanswered" value={`${result.incorrect_count} / ${result.unanswered_count}`} accent="text-rose-600 bg-rose-50" />
            <StatCard label="Time Taken" value={`${attempt.time_taken_seconds}s`} hint={`Avg ${result.avg_time_per_question_seconds}s / Q`} accent="text-indigo-600 bg-indigo-50" />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <h2 className="text-base font-bold text-navy-900">Topic-Wise Performance (%)</h2>
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={result.topic_breakdown_json}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="topic" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Bar dataKey="percentage" fill="#2563eb" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
            <Card className="space-y-4">
              <h2 className="text-base font-bold text-navy-900">Strengths &amp; Weaknesses</h2>
              <div>
                <p className="text-xs font-semibold uppercase text-slate-500">Strong Topics</p>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {result.strong_topics_json.length ? result.strong_topics_json.map((t) => <Badge key={t} tone="green">{t}</Badge>) : <span className="text-xs text-slate-500">None &ge; 70% yet</span>}
                </div>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase text-slate-500">Needs Improvement</p>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {result.weak_topics_json.length ? result.weak_topics_json.map((t) => <Badge key={t} tone="amber">{t}</Badge>) : <span className="text-xs text-slate-500">All topics scored strongly!</span>}
                </div>
              </div>
            </Card>
          </div>
        </>
      )}

      {/* Question-by-Question Review */}
      <div className="space-y-4">
        <h2 className="text-lg font-bold text-navy-900">Detailed Question &amp; AI Answer Review</h2>
        {question_reviews.map((qr) => (
          <Card key={qr.question_id} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex gap-2">
                <Badge tone={qr.is_correct ? "green" : "red"}>{qr.is_correct ? "Strong / Correct" : "Needs Review"}</Badge>
                <Badge tone="slate">{qr.category}</Badge>
                <Badge tone="blue">{qr.marks_obtained} / {qr.marks} marks</Badge>
              </div>
            </div>
            <p className="font-semibold text-navy-900">{qr.order_index}. {qr.title}</p>
            {qr.question_explanation && qr.question_explanation !== qr.title && (
              <p className="text-xs text-slate-600">{qr.question_explanation}</p>
            )}

            {qr.written_answer && (
              <div className="rounded-lg bg-slate-50 p-3 text-xs">
                <p className="font-semibold text-slate-700">Your Written Answer:</p>
                <p className="mt-1 text-slate-600">{qr.written_answer}</p>
              </div>
            )}

            {qr.evaluation && (
              <div className="rounded-lg border border-blue-200 bg-blue-50/40 p-3.5 text-xs space-y-2">
                <div className="flex flex-wrap gap-3 font-semibold text-navy-900">
                  <span>Overall: {qr.evaluation.overall_score}/10</span>
                  <span>Accuracy: {qr.evaluation.accuracy_score}/10</span>
                  <span>Technical: {qr.evaluation.technical_correctness_score}/10</span>
                  <span>Completeness: {qr.evaluation.completeness_score}/10</span>
                  <span>Clarity: {qr.evaluation.clarity_score}/10</span>
                </div>
                <p><strong className="text-navy-900">Fact vs Style:</strong> {qr.evaluation.factual_vs_style_notes}</p>
                <p><strong className="text-navy-900">Feedback:</strong> {qr.evaluation.feedback}</p>
                <p><strong className="text-navy-900">Better Sample Answer:</strong> {qr.evaluation.better_sample_answer}</p>
              </div>
            )}

            {!qr.evaluation && (qr.simple_answer || qr.interview_answer_en || qr.detailed_answer) && (
              <div className="space-y-1.5 text-xs text-slate-600">
                {qr.simple_answer && <p><strong className="text-navy-900">Simple Explanation:</strong> {qr.simple_answer}</p>}
                <p><strong className="text-navy-900">Interview Answer (English):</strong> {qr.interview_answer_en || qr.detailed_answer}</p>
              </div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
