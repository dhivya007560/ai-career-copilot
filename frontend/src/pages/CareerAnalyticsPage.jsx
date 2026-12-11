import { useCallback, useEffect, useState } from 'react';
import { BarChart3, Bookmark, FileText, Sparkles, Wrench } from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import {
  ActivityTrendChart,
  MatchBreakdownChart,
  RoadmapProgressChart,
  SkillsCategoryChart,
} from '../charts/CareerCharts';
import { ErrorAlert, LoadingSpinner, StatCard } from '../components/UI';
import { dashboardApi, getApiErrorMessage } from '../services/api';

export default function CareerAnalyticsPage() {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchAnalytics = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const { data } = await dashboardApi.analytics();
      setAnalytics(data);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load career analytics.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  return (
    <DashboardLayout
      title="Career Analytics"
      subtitle="Data-driven insights computed directly from your PostgreSQL/SQLAlchemy analysis records"
    >
      {loading ? (
        <LoadingSpinner label="Aggregating career analytics..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={fetchAnalytics} />
      ) : analytics ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard
              label="Resumes Analyzed"
              value={analytics.stats.total_resumes_analyzed}
              icon={FileText}
              accent="navy"
            />
            <StatCard
              label="Avg Compatibility"
              value={`${analytics.stats.average_match_score.toFixed(1)}%`}
              icon={Sparkles}
              accent="indigo"
            />
            <StatCard
              label="Skills Detected"
              value={analytics.stats.total_skills_detected}
              icon={Wrench}
              accent="teal"
            />
            <StatCard
              label="Saved Roles"
              value={analytics.stats.saved_jobs_count}
              hint={`${analytics.stats.roadmaps_count} roadmaps (${analytics.stats.roadmap_completion_pct}%)`}
              icon={Bookmark}
              accent="indigo"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="saas-card p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4 flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-[#6366F1]" />
                Skills by Category
              </h2>
              <SkillsCategoryChart data={analytics.skills_by_category} />
            </div>

            <div className="saas-card p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">
                Job Match Score Breakdown
              </h2>
              <MatchBreakdownChart data={analytics.match_score_distribution} />
            </div>

            <div className="saas-card p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">
                Skill Upskilling Progress (%)
              </h2>
              <RoadmapProgressChart data={analytics.roadmap_progress_by_skill} />
            </div>

            <div className="saas-card p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">
                Analysis Activity Over Time
              </h2>
              <ActivityTrendChart data={analytics.analysis_activity} />
            </div>
          </div>

          <div className="saas-card p-6 space-y-4">
            <h2 className="text-base font-semibold text-[#172554]">
              Recent Analysis History
            </h2>
            {analytics.stats.recent_history.length === 0 ? (
              <p className="text-sm text-slate-400">No analysis events recorded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 uppercase">
                      <th className="py-2.5 pr-4">Type</th>
                      <th className="py-2.5 pr-4">Summary</th>
                      <th className="py-2.5 pr-4">Score</th>
                      <th className="py-2.5">Date</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {analytics.stats.recent_history.map((row) => (
                      <tr key={row.id}>
                        <td className="py-2.5 pr-4 font-semibold text-[#6366F1]">
                          {row.analysis_type}
                        </td>
                        <td className="py-2.5 pr-4 text-slate-700">{row.summary}</td>
                        <td className="py-2.5 pr-4 font-semibold text-slate-900">
                          {row.score !== null ? `${row.score}%` : '—'}
                        </td>
                        <td className="py-2.5 text-slate-400">
                          {new Date(row.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      ) : null}
    </DashboardLayout>
  );
}
