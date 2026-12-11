import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Loader2, Sparkles, Wrench } from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import { SkillsCategoryChart } from '../charts/CareerCharts';
import { EmptyState, ErrorAlert, LoadingSpinner } from '../components/UI';
import { useToast } from '../context/ToastContext';
import { analysisApi, getApiErrorMessage, resumeApi } from '../services/api';

export default function SkillAnalysisPage() {
  const [searchParams] = useSearchParams();
  const toast = useToast();

  const [resumes, setResumes] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState(
    searchParams.get('resumeId') || ''
  );
  const [customText, setCustomText] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const runSkillAnalysis = useCallback(async (resumeId, textOverride = null) => {
    setAnalyzing(true);
    setError('');
    try {
      const payload = resumeId
        ? { resume_id: Number(resumeId), ...(textOverride ? { text: textOverride } : {}) }
        : { text: textOverride };
      const { data } = await analysisApi.analyzeSkills(payload);
      setResult(data);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Skill analysis failed.'));
    } finally {
      setAnalyzing(false);
    }
  }, []);

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      try {
        const { data } = await resumeApi.list();
        setResumes(data);
        const initialId = searchParams.get('resumeId') || (data[0] ? String(data[0].id) : '');
        setSelectedResumeId(initialId);
        if (initialId) {
          await runSkillAnalysis(initialId);
        }
      } catch (err) {
        setError(getApiErrorMessage(err, 'Unable to load resumes.'));
      } finally {
        setLoading(false);
      }
    };
    init();
  }, [runSkillAnalysis, searchParams]);

  const handleAnalyzeSubmit = async (e) => {
    e.preventDefault();
    if (!selectedResumeId && !customText.trim()) {
      toast.error('Select a resume or paste skill text to analyze.');
      return;
    }
    await runSkillAnalysis(
      customText.trim() ? null : selectedResumeId,
      customText.trim() || null
    );
    toast.success('NLP skill extraction complete.');
  };

  const chartData = result
    ? Object.entries(result.by_category).map(([category, list]) => ({
        category,
        count: list.length,
      }))
    : [];

  return (
    <DashboardLayout
      title="AI Skill Analysis"
      subtitle="spaCy NLP skill extraction with synonym normalization across 8 career categories"
    >
      <div className="saas-card p-6">
        <form onSubmit={handleAnalyzeSubmit} className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <div className="lg:col-span-4">
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Analyze Uploaded Resume
            </label>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="input-field"
            >
              <option value="">-- Select a resume --</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename}
                </option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-5">
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Or Analyze Custom Resume / Bio Text
            </label>
            <input
              type="text"
              value={customText}
              onChange={(e) => setCustomText(e.target.value)}
              placeholder="Optional: paste text (e.g., Python, ml, sklearn, PowerBI, FastAPI...)"
              className="input-field"
            />
          </div>
          <div className="lg:col-span-3">
            <button type="submit" disabled={analyzing} className="btn-primary w-full py-2.5">
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Extracting...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Run Skill Extraction
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      <ErrorAlert message={error} />

      {loading || analyzing ? (
        <LoadingSpinner label="Running spaCy NLP skill extraction..." />
      ) : !result ? (
        <EmptyState
          icon={Wrench}
          title="No skill extraction run yet"
          description="Upload a resume or paste text above to detect and categorize technical and soft skills."
        />
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="saas-card p-5">
              <p className="text-xs font-medium uppercase text-slate-500">Total Skills Detected</p>
              <p className="mt-2 text-2xl font-bold text-[#172554]">{result.total_detected}</p>
            </div>
            <div className="saas-card p-5">
              <p className="text-xs font-medium uppercase text-slate-500">Technical Skills</p>
              <p className="mt-2 text-2xl font-bold text-[#6366F1]">
                {result.technical_skills.length}
              </p>
            </div>
            <div className="saas-card p-5">
              <p className="text-xs font-medium uppercase text-slate-500">Soft Skills</p>
              <p className="mt-2 text-2xl font-bold text-[#14B8A6]">
                {result.soft_skills.length}
              </p>
            </div>
          </div>

          <div className="saas-card p-6">
            <h2 className="text-base font-semibold text-[#172554] mb-4">
              Skill Distribution by Category
            </h2>
            <SkillsCategoryChart data={chartData} />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
            {Object.entries(result.by_category).map(([category, items]) => (
              <div key={category} className="saas-card p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-[#172554]">{category}</h3>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                    {items.length}
                  </span>
                </div>
                {items.length === 0 ? (
                  <p className="text-xs text-slate-400">No skills detected in this category.</p>
                ) : (
                  <div className="flex flex-wrap gap-1.5">
                    {items.map((sk) => (
                      <span
                        key={sk}
                        className="rounded-md border border-indigo-200 bg-indigo-50/70 px-2.5 py-1 text-xs font-medium text-indigo-900"
                      >
                        {sk}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
