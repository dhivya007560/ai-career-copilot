import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  CheckCircle2,
  Compass,
  GitCompare,
  Lightbulb,
  Loader2,
} from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import { GapCoverageRadarChart } from '../charts/CareerCharts';
import {
  DisclaimerBanner,
  EmptyState,
  ErrorAlert,
  LoadingSpinner,
  ScoreBadge,
} from '../components/UI';
import { useToast } from '../context/ToastContext';
import {
  analysisApi,
  getApiErrorMessage,
  jobsApi,
  resumeApi,
  roadmapApi,
} from '../services/api';

export default function SkillGapAnalysisPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();

  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState(
    searchParams.get('resumeId') || ''
  );
  const [selectedJobId, setSelectedJobId] = useState(
    searchParams.get('jobId') || ''
  );
  const [gapData, setGapData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [generatingRoadmap, setGeneratingRoadmap] = useState(false);
  const [error, setError] = useState('');

  const fetchGaps = useCallback(async (resId, jobId) => {
    if (!resId || !jobId) return;
    setAnalyzing(true);
    setError('');
    try {
      const { data } = await analysisApi.getGaps(Number(resId), Number(jobId));
      setGapData(data);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to analyze skill gaps.'));
    } finally {
      setAnalyzing(false);
    }
  }, []);

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      try {
        const [resList, jobList] = await Promise.all([
          resumeApi.list(),
          jobsApi.list(),
        ]);
        setResumes(resList.data);
        setJobs(jobList.data);

        const initRes =
          searchParams.get('resumeId') || (resList.data[0] ? String(resList.data[0].id) : '');
        const initJob =
          searchParams.get('jobId') || (jobList.data[0] ? String(jobList.data[0].id) : '');
        setSelectedResumeId(initRes);
        setSelectedJobId(initJob);

        if (initRes && initJob) {
          await fetchGaps(initRes, initJob);
        }
      } catch (err) {
        setError(getApiErrorMessage(err, 'Failed to initialize skill gap diagnostics.'));
      } finally {
        setLoading(false);
      }
    };
    init();
  }, [fetchGaps, searchParams]);

  const handleRunCompare = async (e) => {
    e.preventDefault();
    if (!selectedResumeId || !selectedJobId) {
      toast.error('Select both a resume and a target role.');
      return;
    }
    await fetchGaps(selectedResumeId, selectedJobId);
  };

  const handleBuildRoadmap = async () => {
    if (!gapData) return;
    setGeneratingRoadmap(true);
    try {
      await roadmapApi.generate({
        resume_id: gapData.resume_id,
        job_id: gapData.job_id,
        target_role: gapData.job_title,
      });
      toast.success('Learning roadmap generated for your missing skills!');
      navigate('/roadmap');
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Could not generate roadmap.'));
    } finally {
      setGeneratingRoadmap(false);
    }
  };

  return (
    <DashboardLayout
      title="Skill Gap Analysis"
      subtitle="Compare your extracted resume skills against target job requirements and prioritize upskilling"
    >
      <div className="saas-card p-5">
        <form onSubmit={handleRunCompare} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div className="md:col-span-5">
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Candidate Resume
            </label>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="input-field"
            >
              <option value="">-- Select resume --</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename}
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-4">
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Target Job Role
            </label>
            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="input-field"
            >
              <option value="">-- Select role --</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title} ({j.company})
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-3">
            <button type="submit" disabled={analyzing} className="btn-primary w-full py-2.5">
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Comparing...
                </>
              ) : (
                <>
                  <GitCompare className="h-4 w-4" />
                  Analyze Gaps
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      <ErrorAlert message={error} />

      {loading || analyzing ? (
        <LoadingSpinner label="Running skill gap comparison..." />
      ) : !gapData ? (
        <EmptyState
          icon={GitCompare}
          title="No skill gap comparison available"
          description="Upload a resume and choose a target job role above to inspect matching and missing skills."
        />
      ) : (
        <div className="space-y-6">
          <div className="saas-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-[#172554]">
                  {gapData.job_title} — Gap Diagnostic
                </h2>
                <p className="text-xs text-slate-500">{gapData.company}</p>
              </div>
              <div className="flex items-center gap-3">
                <ScoreBadge score={gapData.overall_score} />
                {gapData.missing_skills.length > 0 && (
                  <button
                    type="button"
                    onClick={handleBuildRoadmap}
                    disabled={generatingRoadmap}
                    className="btn-primary text-xs"
                  >
                    <Compass className="h-3.5 w-3.5" />
                    {generatingRoadmap ? 'Generating...' : 'Generate Learning Roadmap'}
                  </button>
                )}
              </div>
            </div>
            <DisclaimerBanner text={gapData.score_disclaimer} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="saas-card p-6">
              <h3 className="text-base font-semibold text-[#172554] mb-3">
                Category Skill Coverage (%)
              </h3>
              <GapCoverageRadarChart data={gapData.category_coverage} />
            </div>

            <div className="saas-card p-6 space-y-4">
              <h3 className="text-base font-semibold text-[#172554] flex items-center gap-2">
                <Lightbulb className="h-4 w-4 text-[#6366F1]" />
                Suggested Improvements
              </h3>
              <ul className="space-y-2.5">
                {gapData.suggested_improvements.map((tip, i) => (
                  <li
                    key={i}
                    className="rounded-lg bg-indigo-50/60 border border-indigo-100 p-3 text-xs text-slate-800"
                  >
                    {tip}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Matching Skills */}
            <div className="saas-card p-6 space-y-3">
              <h3 className="text-sm font-semibold text-teal-800 flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-[#14B8A6]" />
                Matching Skills ({gapData.matching_skills.length})
              </h3>
              <div className="flex flex-wrap gap-2">
                {gapData.matching_skills.map((sk) => (
                  <span
                    key={sk.skill_id}
                    className="rounded-md border border-teal-200 bg-teal-50 px-2.5 py-1 text-xs font-medium text-teal-900"
                  >
                    {sk.name} ({sk.importance})
                  </span>
                ))}
              </div>
            </div>

            {/* Missing Skills */}
            <div className="saas-card p-6 space-y-3">
              <h3 className="text-sm font-semibold text-amber-900 flex items-center gap-2">
                <AlertCircle className="h-4 w-4 text-amber-600" />
                Missing Skills ({gapData.missing_skills.length})
              </h3>
              {gapData.missing_skills.length === 0 ? (
                <p className="text-xs text-slate-500">You cover every listed skill for this role!</p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {gapData.missing_skills.map((sk) => (
                    <span
                      key={sk.skill_id}
                      className={`rounded-md border px-2.5 py-1 text-xs font-medium ${
                        sk.importance === 'important'
                          ? 'border-rose-200 bg-rose-50 text-rose-900'
                          : 'border-amber-200 bg-amber-50 text-amber-900'
                      }`}
                    >
                      {sk.name} · {sk.importance}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Important vs Optional Matrix */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="saas-card p-6 space-y-3">
              <h3 className="text-sm font-semibold text-[#172554]">
                Important Skills ({gapData.important_skills.length})
              </h3>
              <div className="space-y-2">
                {gapData.important_skills.map((sk) => (
                  <div
                    key={sk.skill_id}
                    className="flex items-center justify-between rounded-lg border border-slate-100 px-3 py-2 text-xs"
                  >
                    <span className="font-medium text-slate-800">{sk.name}</span>
                    <span
                      className={`font-semibold ${
                        sk.matched ? 'text-[#14B8A6]' : 'text-rose-600'
                      }`}
                    >
                      {sk.matched ? 'Covered' : 'Missing'}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="saas-card p-6 space-y-3">
              <h3 className="text-sm font-semibold text-[#172554]">
                Optional Skills ({gapData.optional_skills.length})
              </h3>
              <div className="space-y-2">
                {gapData.optional_skills.map((sk) => (
                  <div
                    key={sk.skill_id}
                    className="flex items-center justify-between rounded-lg border border-slate-100 px-3 py-2 text-xs"
                  >
                    <span className="font-medium text-slate-800">{sk.name}</span>
                    <span
                      className={`font-semibold ${
                        sk.matched ? 'text-[#14B8A6]' : 'text-amber-600'
                      }`}
                    >
                      {sk.matched ? 'Covered' : 'Optional Gap'}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
