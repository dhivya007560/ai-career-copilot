import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import {
  ArrowLeft,
  Bookmark,
  Compass,
  GitCompare,
  GraduationCap,
  Loader2,
  MapPin,
  Sparkles,
} from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import {
  DisclaimerBanner,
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

export default function JobDetailsPage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();

  const [job, setJob] = useState(null);
  const [resumes, setResumes] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState(
    searchParams.get('resumeId') || ''
  );
  const [matchResult, setMatchResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [matching, setMatching] = useState(false);
  const [generatingRoadmap, setGeneratingRoadmap] = useState(false);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [jobRes, resList] = await Promise.all([
        jobsApi.get(id),
        resumeApi.list(),
      ]);
      setJob(jobRes.data);
      setResumes(resList.data);
      if (!searchParams.get('resumeId') && resList.data[0]) {
        setSelectedResumeId(String(resList.data[0].id));
      }
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load job details.'));
    } finally {
      setLoading(false);
    }
  }, [id, searchParams]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleRunMatch = async () => {
    if (!selectedResumeId) {
      toast.error('Please upload and select a resume first.');
      return;
    }
    setMatching(true);
    try {
      const { data } = await analysisApi.matchJob({
        resume_id: Number(selectedResumeId),
        job_id: Number(id),
      });
      setMatchResult(data);
      toast.success(`Compatibility estimated at ${data.overall_score}%.`);
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Compatibility evaluation failed.'));
    } finally {
      setMatching(false);
    }
  };

  const handleToggleSave = async () => {
    if (!job) return;
    try {
      if (job.is_saved) {
        await jobsApi.unsave(job.id);
        setJob({ ...job, is_saved: false });
        toast.info('Removed from saved roles.');
      } else {
        await jobsApi.save(job.id);
        setJob({ ...job, is_saved: true });
        toast.success('Role bookmarked.');
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Unable to toggle save.'));
    }
  };

  const handleGenerateRoadmap = async () => {
    setGeneratingRoadmap(true);
    try {
      await roadmapApi.generate({
        resume_id: selectedResumeId ? Number(selectedResumeId) : null,
        job_id: Number(id),
        target_role: job.title,
      });
      toast.success('Personalized learning roadmap generated.');
      navigate('/roadmap');
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Failed to generate roadmap.'));
    } finally {
      setGeneratingRoadmap(false);
    }
  };

  return (
    <DashboardLayout
      title={job ? job.title : 'Role Details'}
      subtitle={job ? `${job.company} · ${job.location}` : 'Inspect requirements and compatibility'}
      actions={
        <Link to="/jobs" className="btn-secondary">
          <ArrowLeft className="h-4 w-4" />
          Back to Roles
        </Link>
      }
    >
      {loading ? (
        <LoadingSpinner label="Loading role details..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={loadData} />
      ) : job ? (
        <div className="space-y-6">
          <DisclaimerBanner text={job.sample_notice} />

          <div className="saas-card p-6 space-y-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-bold text-[#172554]">{job.title}</h2>
                <p className="text-sm text-slate-600 mt-1 flex items-center gap-3 flex-wrap">
                  <span>{job.company}</span>
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" />
                    {job.location}
                  </span>
                </p>
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                <button type="button" onClick={handleToggleSave} className="btn-secondary">
                  <Bookmark
                    className={`h-4 w-4 ${job.is_saved ? 'fill-[#6366F1] text-[#6366F1]' : ''}`}
                  />
                  {job.is_saved ? 'Saved' : 'Save Role'}
                </button>
                <button
                  type="button"
                  onClick={handleGenerateRoadmap}
                  disabled={generatingRoadmap}
                  className="btn-secondary"
                >
                  <Compass className="h-4 w-4 text-[#14B8A6]" />
                  {generatingRoadmap ? 'Generating...' : 'Build Roadmap'}
                </button>
              </div>
            </div>

            <p className="text-sm text-slate-700 leading-relaxed">{job.description}</p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              <div className="rounded-lg bg-slate-50 border border-slate-200/70 p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                  <GraduationCap className="h-3.5 w-3.5 text-[#6366F1]" />
                  Education Requirement
                </p>
                <p className="mt-1.5 text-sm text-slate-800">{job.education_requirement}</p>
              </div>
              <div className="rounded-lg bg-slate-50 border border-slate-200/70 p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Experience Requirement
                </p>
                <p className="mt-1.5 text-sm text-slate-800">{job.experience_requirement}</p>
              </div>
            </div>

            <div className="space-y-2.5">
              <h3 className="text-sm font-semibold text-[#172554]">Required & Optional Skills</h3>
              <div className="flex flex-wrap gap-2">
                {job.skills.map((sk) => (
                  <span
                    key={sk.skill_id}
                    className={`rounded-md border px-2.5 py-1 text-xs font-medium ${
                      sk.importance === 'important'
                        ? 'border-indigo-200 bg-indigo-50 text-indigo-900'
                        : 'border-slate-200 bg-slate-50 text-slate-700'
                    }`}
                  >
                    {sk.name} · {sk.importance}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Interactive Match Runner */}
          <div className="saas-card p-6 space-y-4">
            <h3 className="text-base font-semibold text-[#172554]">
              Evaluate Compatibility With Your Resume
            </h3>
            <div className="flex flex-wrap items-end gap-3">
              <div className="flex-1 min-w-[240px]">
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Resume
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
              <button
                type="button"
                onClick={handleRunMatch}
                disabled={matching || !selectedResumeId}
                className="btn-primary"
              >
                {matching ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Matching...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Run Compatibility Match
                  </>
                )}
              </button>
              {selectedResumeId && (
                <Link
                  to={`/gaps?resumeId=${selectedResumeId}&jobId=${job.id}`}
                  className="btn-secondary"
                >
                  <GitCompare className="h-4 w-4" />
                  Open Skill Gap Analysis
                </Link>
              )}
            </div>

            {matchResult && (
              <div className="pt-4 border-t border-slate-100 space-y-4">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <span className="text-sm font-semibold text-[#172554]">
                    Compatibility Score Estimate
                  </span>
                  <ScoreBadge score={matchResult.overall_score} />
                </div>
                <DisclaimerBanner text={matchResult.score_disclaimer} />

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="rounded-lg bg-slate-50 p-3">
                    <span className="text-slate-500">Skill Coverage (50%)</span>
                    <p className="font-bold text-[#172554] mt-0.5">
                      {matchResult.skill_coverage_score}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-3">
                    <span className="text-slate-500">Semantic Sim. (30%)</span>
                    <p className="font-bold text-[#6366F1] mt-0.5">
                      {matchResult.semantic_similarity_score}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-3">
                    <span className="text-slate-500">Education (10%)</span>
                    <p className="font-bold text-slate-800 mt-0.5">
                      {matchResult.education_score}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-3">
                    <span className="text-slate-500">Experience (10%)</span>
                    <p className="font-bold text-slate-800 mt-0.5">
                      {matchResult.experience_score}%
                    </p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : null}
    </DashboardLayout>
  );
}
