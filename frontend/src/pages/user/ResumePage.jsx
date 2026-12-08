import { useEffect, useState } from "react";
import { Download, FileUp, RefreshCw, Sparkles, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { extractErrorMessage, getAccessToken } from "../../api/client";
import { resumeApi } from "../../api/services";
import { AlertBanner, Badge, Card, EmptyState, Spinner } from "../../components/UI";

export default function ResumePage() {
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState({ type: "", message: "" });

  const loadResumes = () => {
    resumeApi
      .list()
      .then((res) => setResumes(res.data?.results || res.data || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadResumes();
  }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setStatus({ type: "", message: "" });
    try {
      await resumeApi.upload(file);
      setStatus({ type: "success", message: "Resume uploaded and analyzed successfully." });
      loadResumes();
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleDelete = async (id) => {
    await resumeApi.remove(id);
    setStatus({ type: "success", message: "Resume removed." });
    loadResumes();
  };

  const handleReanalyze = async (id) => {
    try {
      await resumeApi.reanalyze(id);
      setStatus({ type: "success", message: "Resume re-analyzed against your target job role." });
      loadResumes();
    } catch (err) {
      setStatus({ type: "error", message: extractErrorMessage(err) });
    }
  };

  const handleSecureDownload = async (resume) => {
    const resp = await fetch(resumeApi.downloadUrl(resume.id), {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    });
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = resume.original_filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Resume Upload &amp; AI Skill Analysis</h1>
          <p className="text-sm text-slate-600">Upload a PDF or DOCX resume (max 5 MB) to extract skills, projects, and missing skill gaps.</p>
        </div>
        <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-electric-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-electric-500">
          <FileUp className="h-4 w-4" aria-hidden="true" />
          <span>{uploading ? "Analyzing..." : "Upload Resume (PDF / DOCX)"}</span>
          <input type="file" accept=".pdf,.docx" onChange={handleUpload} disabled={uploading} className="sr-only" />
        </label>
      </div>

      <AlertBanner type={status.type || "error"} message={status.message} />

      {loading ? (
        <Spinner />
      ) : resumes.length === 0 ? (
        <EmptyState title="No resumes uploaded yet" description="Upload your resume to unlock personalized interview questions and missing-skill diagnostics." />
      ) : (
        <div className="space-y-5">
          {resumes.map((res) => {
            const analysis = res.analysis;
            return (
              <Card key={res.id} className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-base font-bold text-navy-900">{res.original_filename}</h2>
                      {res.is_active && <Badge tone="green">Primary Resume</Badge>}
                      <Badge tone="blue">{res.file_type}</Badge>
                    </div>
                    <p className="text-xs text-slate-500">Uploaded {new Date(res.created_at).toLocaleString()} • Status: {res.extraction_status}</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button type="button" onClick={() => handleReanalyze(res.id)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium hover:bg-slate-50">
                      <RefreshCw className="h-3.5 w-3.5" /> Re-Analyze
                    </button>
                    <button type="button" onClick={() => handleSecureDownload(res)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium hover:bg-slate-50">
                      <Download className="h-3.5 w-3.5" /> Download
                    </button>
                    <button type="button" onClick={() => handleDelete(res.id)} className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50">
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
                  </div>
                </div>

                {analysis && analysis.status === "COMPLETED" && (
                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Extracted Skills</h3>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {(analysis.technical_skills_json || analysis.skills_json || []).map((s) => (
                          <Badge key={s} tone="blue">{s}</Badge>
                        ))}
                      </div>
                    </div>
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Missing Skills for Target Role</h3>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {(analysis.missing_skills_json || []).length ? (
                          analysis.missing_skills_json.map((s) => <Badge key={s} tone="amber">{s}</Badge>)
                        ) : (
                          <span className="text-xs text-slate-500">Select a target role in Career Profile to compute gaps.</span>
                        )}
                      </div>
                    </div>
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Suggested Suitable Job Roles</h3>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {(analysis.suggested_roles_json || []).length ? (
                          analysis.suggested_roles_json.map((r) => <Badge key={r} tone="green">{r}</Badge>)
                        ) : (
                          <span className="text-xs text-slate-500">Upload a detailed resume with skills to match roles.</span>
                        )}
                      </div>
                    </div>
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Education &amp; Experience</h3>
                      <ul className="mt-1.5 list-disc pl-5 text-xs text-slate-700 space-y-1">
                        {(analysis.education_json || []).concat(analysis.work_experience_json || []).slice(0, 5).map((item, i) => <li key={i}>{item}</li>)}
                      </ul>
                    </div>
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Detected Projects</h3>
                      <ul className="mt-1.5 list-disc pl-5 text-xs text-slate-700 space-y-1">
                        {(analysis.projects_json || []).length ? analysis.projects_json.map((p, i) => <li key={i}>{p}</li>) : <li>No distinct project lines detected.</li>}
                      </ul>
                    </div>
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Improvement Suggestions</h3>
                      <ul className="mt-1.5 list-disc pl-5 text-xs text-slate-700 space-y-1">
                        {(analysis.improvement_suggestions_json || []).map((s, i) => <li key={i}>{s}</li>)}
                      </ul>
                    </div>
                    <div className="md:col-span-2 border-t border-slate-100 pt-3">
                      <Link to="/dashboard/prepare" className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800">
                        <Sparkles className="h-3.5 w-3.5 text-electric-400" /> Generate Resume-Based Interview Questions
                      </Link>
                    </div>
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
