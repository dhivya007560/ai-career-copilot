import { useCallback, useEffect, useState } from 'react';
import {
  CheckSquare,
  Compass,
  ExternalLink,
  Loader2,
  PlusCircle,
  Square,
} from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import { EmptyState, ErrorAlert, LoadingSpinner } from '../components/UI';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage, jobsApi, resumeApi, roadmapApi } from '../services/api';

export default function LearningRoadmapPage() {
  const toast = useToast();

  const [roadmaps, setRoadmaps] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [selectedJobId, setSelectedJobId] = useState('');
  const [customSkills, setCustomSkills] = useState('');

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [rmRes, resList, jobsList] = await Promise.all([
        roadmapApi.list(),
        resumeApi.list(),
        jobsApi.list(),
      ]);
      setRoadmaps(rmRes.data);
      setResumes(resList.data);
      setJobs(jobsList.data);
      if (resList.data[0]) setSelectedResumeId(String(resList.data[0].id));
      if (jobsList.data[0]) setSelectedJobId(String(jobsList.data[0].id));
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load learning roadmaps.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    const parsedCustom = customSkills
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    if (!parsedCustom.length && !selectedJobId) {
      toast.error('Select a target role or enter comma-separated missing skills.');
      return;
    }

    setGenerating(true);
    try {
      const { data } = await roadmapApi.generate({
        resume_id: selectedResumeId ? Number(selectedResumeId) : null,
        job_id: selectedJobId ? Number(selectedJobId) : null,
        missing_skills: parsedCustom.length ? parsedCustom : null,
      });
      setRoadmaps((prev) => [data, ...prev]);
      setCustomSkills('');
      toast.success(`Generated ${data.total_topics}-step roadmap!`);
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Unable to generate roadmap.'));
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleTopic = async (item) => {
    try {
      const { data } = await roadmapApi.updateProgress(item.id, !item.is_completed);
      setRoadmaps((prev) =>
        prev.map((rm) => {
          if (rm.id !== data.roadmap_id) return rm;
          return {
            ...rm,
            completed_topics: data.completed_topics,
            total_topics: data.total_topics,
            progress_pct: data.progress_pct,
            items: rm.items.map((it) => (it.id === item.id ? data.item : it)),
          };
        })
      );
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Failed to update topic progress.'));
    }
  };

  return (
    <DashboardLayout
      title="Personalized Learning Roadmap"
      subtitle="Generate curated topic roadmaps for missing skills and track completion milestones"
    >
      {/* Generator Form */}
      <div className="saas-card p-6">
        <form onSubmit={handleGenerate} className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <div className="lg:col-span-3">
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Resume (optional)
            </label>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="input-field"
            >
              <option value="">-- None --</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename}
                </option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-3">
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
                  {j.title}
                </option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-4">
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Or Custom Missing Skills (comma-separated)
            </label>
            <input
              type="text"
              value={customSkills}
              onChange={(e) => setCustomSkills(e.target.value)}
              placeholder="e.g., Power BI, Docker, PyTorch"
              className="input-field"
            />
          </div>
          <div className="lg:col-span-2">
            <button type="submit" disabled={loading || generating} className="btn-primary w-full py-2.5">
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Building...
                </>
              ) : (
                <>
                  <PlusCircle className="h-4 w-4" />
                  Generate
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      <ErrorAlert message={error} onRetry={loadAll} />

      {loading ? (
        <LoadingSpinner label="Loading your roadmaps..." />
      ) : roadmaps.length === 0 ? (
        <EmptyState
          icon={Compass}
          title="No learning roadmaps yet"
          description="Select a resume and target role above (or type skills like Power BI, Docker) to create a personalized study checklist."
        />
      ) : (
        <div className="space-y-6">
          {roadmaps.map((rm) => {
            // Group topics by skill_name
            const grouped = rm.items.reduce((acc, item) => {
              if (!acc[item.skill_name]) acc[item.skill_name] = [];
              acc[item.skill_name].push(item);
              return acc;
            }, {});

            return (
              <div key={rm.id} className="saas-card p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-4">
                  <div>
                    <h2 className="text-lg font-bold text-[#172554]">{rm.title}</h2>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {rm.completed_topics} of {rm.total_topics} topics completed ({rm.progress_pct}%)
                    </p>
                  </div>
                  <div className="w-48">
                    <div className="h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full bg-[#14B8A6] transition-all duration-300"
                        style={{ width: `${rm.progress_pct}%` }}
                      />
                    </div>
                  </div>
                </div>

                <div className="space-y-5">
                  {Object.entries(grouped).map(([skillName, topics]) => (
                    <div key={skillName} className="rounded-xl border border-slate-200/80 p-4 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="text-sm font-bold text-[#172554]">{skillName}</h3>
                        <a
                          href={topics[0].resource_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-xs font-semibold text-[#6366F1] hover:underline"
                        >
                          {topics[0].resource_title}
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      </div>

                      <div className="divide-y divide-slate-100">
                        {topics.map((topic) => (
                          <button
                            key={topic.id}
                            type="button"
                            onClick={() => handleToggleTopic(topic)}
                            className="w-full py-2.5 flex items-start gap-3 text-left hover:bg-slate-50/70 rounded-lg px-2 transition"
                          >
                            {topic.is_completed ? (
                              <CheckSquare className="h-4 w-4 text-[#14B8A6] mt-0.5 shrink-0" />
                            ) : (
                              <Square className="h-4 w-4 text-slate-400 mt-0.5 shrink-0" />
                            )}
                            <div>
                              <p
                                className={`text-sm font-medium ${
                                  topic.is_completed
                                    ? 'line-through text-slate-400'
                                    : 'text-slate-900'
                                }`}
                              >
                                {topic.topic_title}
                              </p>
                              <p className="text-xs text-slate-500 mt-0.5">
                                {topic.topic_description}
                              </p>
                            </div>
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </DashboardLayout>
  );
}
