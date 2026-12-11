import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bookmark,
  Briefcase,
  CheckCircle2,
  Compass,
  FileText,
  Sparkles,
  Wrench,
} from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import { EmptyState, ErrorAlert, LoadingSpinner, ScoreBadge, StatCard } from '../components/UI';
import { dashboardApi, getApiErrorMessage } from '../services/api';

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchStats = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const { data } = await dashboardApi.stats();
      setStats(data);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load dashboard metrics.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStats();
  }, [fetchStats]);

  return (
    <DashboardLayout
      title="Career Dashboard"
      subtitle="Live overview of your resume analyses, skill profile, job matches, and upskilling progress"
      actions={
        <Link to="/resumes" className="btn-primary">
          <FileText className="h-4 w-4" />
          Upload Resume
        </Link>
      }
    >
      {loading ? (
        <LoadingSpinner label="Loading your career workspace..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={fetchStats} />
      ) : (
        <>
          {/* KPI Row */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard
              label="Resumes Analyzed"
              value={stats.total_resumes_analyzed}
              hint="Stored securely in your profile"
              icon={FileText}
              accent="navy"
            />
            <StatCard
              label="Average Match Score"
              value={`${stats.average_match_score.toFixed(1)}%`}
              hint="Estimated across evaluated roles"
              icon={Sparkles}
              accent="indigo"
            />
            <StatCard
              label="Skills Detected"
              value={stats.total_skills_detected}
              hint="Unique technical & soft skills"
              icon={Wrench}
              accent="teal"
            />
            <StatCard
              label="Saved Jobs & Progress"
              value={`${stats.saved_jobs_count} saved`}
              hint={`${stats.roadmap_completion_pct}% roadmap completion`}
              icon={Bookmark}
              accent="indigo"
            />
          </div>

          {/* Quick Actions */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Link
              to="/resumes"
              className="saas-card p-5 hover:border-indigo-300 transition flex items-center justify-between"
            >
              <div>
                <p className="text-sm font-semibold text-[#172554]">1. Parse & Verify Resume</p>
                <p className="text-xs text-slate-500 mt-1">
                  Upload PDF or DOCX and review extracted sections
                </p>
              </div>
              <ArrowRight className="h-4 w-4 text-[#6366F1]" />
            </Link>
            <Link
              to="/jobs"
              className="saas-card p-5 hover:border-indigo-300 transition flex items-center justify-between"
            >
              <div>
                <p className="text-sm font-semibold text-[#172554]">2. Discover Top Roles</p>
                <p className="text-xs text-slate-500 mt-1">
                  Rank sample jobs with Sentence Transformer similarity
                </p>
              </div>
              <ArrowRight className="h-4 w-4 text-[#6366F1]" />
            </Link>
            <Link
              to="/roadmap"
              className="saas-card p-5 hover:border-indigo-300 transition flex items-center justify-between"
            >
              <div>
                <p className="text-sm font-semibold text-[#172554]">3. Follow Learning Roadmap</p>
                <p className="text-xs text-slate-500 mt-1">
                  Close missing skills with curated topic checklists
                </p>
              </div>
              <ArrowRight className="h-4 w-4 text-[#6366F1]" />
            </Link>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Recommended Roles */}
            <div className="saas-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-[#172554] flex items-center gap-2">
                  <Briefcase className="h-4 w-4 text-[#6366F1]" />
                  Top Matched Roles
                </h2>
                <Link to="/jobs" className="text-xs font-semibold text-[#6366F1] hover:underline">
                  View all
                </Link>
              </div>

              {stats.recommended_roles.length === 0 ? (
                <EmptyState
                  icon={Briefcase}
                  title="No role matches evaluated yet"
                  description="Upload a resume and run Job Recommendations to view ranked compatibility estimates."
                  action={
                    <Link to="/jobs" className="btn-primary text-xs">
                      Run Recommendations
                    </Link>
                  }
                />
              ) : (
                <div className="divide-y divide-slate-100">
                  {stats.recommended_roles.map((role) => (
                    <div
                      key={role.job_id}
                      className="py-3 flex items-center justify-between gap-3"
                    >
                      <div>
                        <Link
                          to={`/jobs/${role.job_id}`}
                          className="text-sm font-semibold text-slate-900 hover:text-[#6366F1]"
                        >
                          {role.job_title}
                        </Link>
                        <p className="text-xs text-slate-500">
                          {role.company} · {role.matched_count} matched / {role.missing_count} missing skills
                        </p>
                      </div>
                      <ScoreBadge score={role.best_score} />
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Recent Analysis History */}
            <div className="saas-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-[#172554] flex items-center gap-2">
                  <Compass className="h-4 w-4 text-[#14B8A6]" />
                  Recent Activity History
                </h2>
                <Link to="/analytics" className="text-xs font-semibold text-[#6366F1] hover:underline">
                  Full analytics
                </Link>
              </div>

              {stats.recent_history.length === 0 ? (
                <EmptyState
                  icon={CheckCircle2}
                  title="No analysis history yet"
                  description="Every resume upload, skill extraction, job match, and roadmap generation will appear here."
                />
              ) : (
                <div className="space-y-3">
                  {stats.recent_history.map((item) => (
                    <div
                      key={item.id}
                      className="rounded-lg border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 flex items-start justify-between gap-3"
                    >
                      <div>
                        <span className="inline-block rounded bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-[#6366F1]">
                          {item.analysis_type.replace('_', ' ')}
                        </span>
                        <p className="mt-1 text-xs font-medium text-slate-800">{item.summary}</p>
                      </div>
                      <span className="text-[11px] text-slate-400 shrink-0">
                        {new Date(item.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
