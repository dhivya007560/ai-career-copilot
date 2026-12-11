import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Bookmark,
  Briefcase,
  GitCompare,
  Loader2,
  MapPin,
  Search,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import {
  DisclaimerBanner,
  EmptyState,
  ErrorAlert,
  LoadingSpinner,
  ScoreBadge,
} from '../components/UI';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage, jobsApi, resumeApi } from '../services/api';

export default function JobRecommendationsPage() {
  const [searchParams] = useSearchParams();
  const toast = useToast();

  const [tab, setTab] = useState('recommend'); // 'recommend' | 'catalog' | 'saved'
  const [resumes, setResumes] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState(
    searchParams.get('resumeId') || ''
  );
  const [recommendations, setRecommendations] = useState([]);
  const [catalogJobs, setCatalogJobs] = useState([]);
  const [savedJobs, setSavedJobs] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [showWeights, setShowWeights] = useState(false);
  const [weights, setWeights] = useState({
    skill_coverage: 0.5,
    semantic_similarity: 0.3,
    education_relevance: 0.1,
    experience_relevance: 0.1,
  });

  const [loading, setLoading] = useState(true);
  const [runningRecommend, setRunningRecommend] = useState(false);
  const [error, setError] = useState('');

  const loadInitialData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [resList, jobsList, savedList] = await Promise.all([
        resumeApi.list(),
        jobsApi.list(),
        jobsApi.saved(),
      ]);
      setResumes(resList.data);
      setCatalogJobs(jobsList.data);
      setSavedJobs(savedList.data);
      const initialResume =
        searchParams.get('resumeId') || (resList.data[0] ? String(resList.data[0].id) : '');
      setSelectedResumeId(initialResume);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load jobs and resumes.'));
    } finally {
      setLoading(false);
    }
  }, [searchParams]);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  const handleRecommend = async () => {
    if (!selectedResumeId) {
      toast.error('Please upload and select a resume first.');
      return;
    }
    setRunningRecommend(true);
    setError('');
    try {
      const { data } = await jobsApi.recommend({
        resume_id: Number(selectedResumeId),
        top_k: 10,
        weights,
      });
      setRecommendations(data.recommendations);
      setTab('recommend');
      toast.success(`Evaluated ${data.total_evaluated} sample roles.`);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to generate recommendations.'));
    } finally {
      setRunningRecommend(false);
    }
  };

  const handleSearchCatalog = async (e) => {
    e.preventDefault();
    try {
      const { data } = await jobsApi.list(searchQuery);
      setCatalogJobs(data);
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Search failed.'));
    }
  };

  const handleToggleSave = async (job) => {
    try {
      if (job.is_saved) {
        await jobsApi.unsave(job.id);
        toast.info(`Removed ${job.title} from saved jobs.`);
      } else {
        await jobsApi.save(job.id);
        toast.success(`Saved ${job.title}.`);
      }
      const [jobsRes, savedRes] = await Promise.all([
        jobsApi.list(searchQuery),
        jobsApi.saved(),
      ]);
      setCatalogJobs(jobsRes.data);
      setSavedJobs(savedRes.data);
      setRecommendations((prev) =>
        prev.map((rec) =>
          rec.job.id === job.id
            ? { ...rec, job: { ...rec.job, is_saved: !job.is_saved } }
            : rec
        )
      );
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Unable to update saved job.'));
    }
  };

  return (
    <DashboardLayout
      title="Job Recommendations & Sample Roles"
      subtitle="Semantic + weighted compatibility matching against curated benchmark roles (sample roles, not live vacancies)"
    >
      <DisclaimerBanner text="All listed positions are curated sample benchmark roles — not live job vacancies. Compatibility scores are AI-assisted estimates (50% Skill Coverage, 30% Semantic Similarity, 10% Education, 10% Experience), not hiring probabilities." />

      {/* Controls Bar */}
      <div className="saas-card p-5 space-y-4">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <div className="lg:col-span-5">
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Select Resume for AI Matching
            </label>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="input-field"
            >
              <option value="">-- Choose an uploaded resume --</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename}
                </option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-4 flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowWeights((v) => !v)}
              className="btn-secondary flex-1"
            >
              <SlidersHorizontal className="h-4 w-4" />
              {showWeights ? 'Hide Weights' : 'Configure Weights'}
            </button>
          </div>
          <div className="lg:col-span-3">
            <button
              type="button"
              onClick={handleRecommend}
              disabled={runningRecommend || !selectedResumeId}
              className="btn-primary w-full py-2.5"
            >
              {runningRecommend ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Scoring Roles...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Recommend Jobs
                </>
              )}
            </button>
          </div>
        </div>

        {showWeights && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-3 border-t border-slate-100">
            {[
              ['skill_coverage', 'Skill Coverage'],
              ['semantic_similarity', 'Semantic Similarity'],
              ['education_relevance', 'Education'],
              ['experience_relevance', 'Experience'],
            ].map(([key, label]) => (
              <div key={key}>
                <label className="block text-xs font-medium text-slate-600 mb-1">
                  {label}: {(weights[key] * 100).toFixed(0)}%
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={weights[key]}
                  onChange={(e) =>
                    setWeights({ ...weights, [key]: Number(e.target.value) })
                  }
                  className="w-full accent-[#6366F1]"
                />
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
          {[
            ['recommend', `AI Recommendations (${recommendations.length})`],
            ['catalog', `All Sample Roles (${catalogJobs.length})`],
            ['saved', `Saved Roles (${savedJobs.length})`],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTab(key)}
              className={`rounded-md px-3.5 py-1.5 text-xs font-semibold transition ${
                tab === key
                  ? 'bg-[#172554] text-white'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {tab === 'catalog' && (
          <form onSubmit={handleSearchCatalog} className="flex items-center gap-2">
            <div className="relative">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search title or skill..."
                className="input-field pl-9 w-56"
              />
            </div>
            <button type="submit" className="btn-secondary">
              Filter
            </button>
          </form>
        )}
      </div>

      <ErrorAlert message={error} />

      {loading ? (
        <LoadingSpinner label="Loading curated job database..." />
      ) : tab === 'recommend' ? (
        recommendations.length === 0 ? (
          <EmptyState
            icon={Sparkles}
            title="Click 'Recommend Jobs' to rank roles"
            description="Select an uploaded resume above and click Recommend Jobs to compute Sentence Transformer embeddings and compatibility scores."
            action={
              resumes.length === 0 ? (
                <Link to="/resumes" className="btn-primary">
                  Upload Resume First
                </Link>
              ) : (
                <button type="button" onClick={handleRecommend} className="btn-primary">
                  Recommend Jobs
                </button>
              )
            }
          />
        ) : (
          <div className="space-y-4">
            {recommendations.map((rec, idx) => (
              <div key={rec.job.id} className="saas-card p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-bold text-[#172554]">
                        #{idx + 1}
                      </span>
                      <Link
                        to={`/jobs/${rec.job.id}?resumeId=${selectedResumeId}`}
                        className="text-lg font-bold text-[#172554] hover:text-[#6366F1]"
                      >
                        {rec.job.title}
                      </Link>
                      <ScoreBadge score={rec.overall_score} />
                    </div>
                    <p className="mt-1 text-xs text-slate-500 flex items-center gap-3 flex-wrap">
                      <span>{rec.job.company}</span>
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5" />
                        {rec.job.location}
                      </span>
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleToggleSave(rec.job)}
                      className="btn-secondary text-xs"
                    >
                      <Bookmark
                        className={`h-3.5 w-3.5 ${
                          rec.job.is_saved ? 'fill-[#6366F1] text-[#6366F1]' : ''
                        }`}
                      />
                      {rec.job.is_saved ? 'Saved' : 'Save'}
                    </button>
                    <Link
                      to={`/gaps?resumeId=${selectedResumeId}&jobId=${rec.job.id}`}
                      className="btn-primary text-xs"
                    >
                      <GitCompare className="h-3.5 w-3.5" />
                      Skill Gaps
                    </Link>
                  </div>
                </div>

                {/* Component Score Pills */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-2.5">
                    <span className="text-slate-500">Skill Coverage</span>
                    <p className="font-bold text-[#172554] mt-0.5">{rec.skill_coverage_score}%</p>
                  </div>
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-2.5">
                    <span className="text-slate-500">Semantic Similarity</span>
                    <p className="font-bold text-[#6366F1] mt-0.5">{rec.semantic_similarity_score}%</p>
                  </div>
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-2.5">
                    <span className="text-slate-500">Education Fit</span>
                    <p className="font-bold text-slate-800 mt-0.5">{rec.education_score}%</p>
                  </div>
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-2.5">
                    <span className="text-slate-500">Experience Fit</span>
                    <p className="font-bold text-slate-800 mt-0.5">{rec.experience_score}%</p>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div>
                    <p className="font-semibold text-teal-800 mb-1.5">
                      Matched Skills ({rec.matched_skills.length})
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {rec.matched_skills.map((sk) => (
                        <span
                          key={sk}
                          className="rounded-md bg-teal-50 border border-teal-200 px-2 py-0.5 text-teal-900 font-medium"
                        >
                          {sk}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="font-semibold text-amber-800 mb-1.5">
                      Missing Skills ({rec.missing_skills.length})
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {rec.missing_skills.length === 0 ? (
                        <span className="text-slate-400">No missing required skills</span>
                      ) : (
                        rec.missing_skills.map((sk) => (
                          <span
                            key={sk}
                            className="rounded-md bg-amber-50 border border-amber-200 px-2 py-0.5 text-amber-900 font-medium"
                          >
                            {sk}
                          </span>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      ) : tab === 'catalog' ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {catalogJobs.map((job) => (
            <div key={job.id} className="saas-card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <Link
                    to={`/jobs/${job.id}${selectedResumeId ? `?resumeId=${selectedResumeId}` : ''}`}
                    className="text-base font-bold text-[#172554] hover:text-[#6366F1]"
                  >
                    {job.title}
                  </Link>
                  <button
                    type="button"
                    onClick={() => handleToggleSave(job)}
                    className="text-slate-400 hover:text-[#6366F1]"
                    aria-label="Toggle save job"
                  >
                    <Bookmark
                      className={`h-4 w-4 ${job.is_saved ? 'fill-[#6366F1] text-[#6366F1]' : ''}`}
                    />
                  </button>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  {job.company} · {job.location}
                </p>
                <p className="mt-2.5 text-xs text-slate-600 line-clamp-3">{job.description}</p>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {job.skills.slice(0, 6).map((sk) => (
                    <span
                      key={sk.skill_id}
                      className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                    >
                      {sk.name}
                    </span>
                  ))}
                </div>
              </div>
              <div className="flex items-center justify-between pt-3 border-t border-slate-100">
                <span className="text-[11px] text-slate-400">Sample role</span>
                <Link
                  to={`/jobs/${job.id}${selectedResumeId ? `?resumeId=${selectedResumeId}` : ''}`}
                  className="text-xs font-semibold text-[#6366F1] hover:underline"
                >
                  Inspect & Match →
                </Link>
              </div>
            </div>
          ))}
        </div>
      ) : savedJobs.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No saved jobs yet"
          description="Bookmark sample roles from recommendations or the role catalog to review them here."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {savedJobs.map((item) => (
            <div key={item.id} className="saas-card p-5 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <Link
                    to={`/jobs/${item.job.id}${selectedResumeId ? `?resumeId=${selectedResumeId}` : ''}`}
                    className="text-base font-bold text-[#172554] hover:text-[#6366F1]"
                  >
                    {item.job.title}
                  </Link>
                  <p className="text-xs text-slate-500">
                    {item.job.company} · {item.job.location}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleToggleSave(item.job)}
                  className="text-xs font-semibold text-rose-600 hover:underline"
                >
                  Remove
                </button>
              </div>
              <p className="text-xs text-slate-600">{item.job.description}</p>
            </div>
          ))}
        </div>
      )}
    </DashboardLayout>
  );
}
