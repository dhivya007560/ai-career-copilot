import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

export function SkillsCategoryChart({ data = [] }) {
  const nonEmpty = data.filter((d) => d.count > 0);
  if (!data.length || nonEmpty.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Upload or analyze a resume to visualize skill distribution across categories.
      </div>
    );
  }

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 32 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis
            dataKey="category"
            tick={{ fontSize: 11, fill: '#475569' }}
            angle={-22}
            textAnchor="end"
            interval={0}
            height={60}
          />
          <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#475569' }} />
          <Tooltip
            contentStyle={{
              borderRadius: '10px',
              borderColor: '#E2E8F0',
              fontSize: '12px',
            }}
          />
          <Bar dataKey="count" name="Skills Detected" fill="#6366F1" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MatchBreakdownChart({ data = [] }) {
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Run Job Recommendations or Compatibility Match to compare role scores.
      </div>
    );
  }

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 28 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis
            dataKey="job_title"
            tick={{ fontSize: 11, fill: '#475569' }}
            angle={-18}
            textAnchor="end"
            interval={0}
            height={55}
          />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#475569' }} />
          <Tooltip
            contentStyle={{
              borderRadius: '10px',
              borderColor: '#E2E8F0',
              fontSize: '12px',
            }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Bar dataKey="overall_score" name="Overall Score" fill="#172554" radius={[4, 4, 0, 0]} />
          <Bar dataKey="skill_coverage_score" name="Skill Coverage" fill="#6366F1" radius={[4, 4, 0, 0]} />
          <Bar dataKey="semantic_similarity_score" name="Semantic Sim." fill="#14B8A6" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function GapCoverageRadarChart({ data = [] }) {
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Select a resume and target job to view category skill coverage.
      </div>
    );
  }

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data}>
          <PolarGrid stroke="#CBD5E1" />
          <PolarAngleAxis dataKey="category" tick={{ fontSize: 11, fill: '#334155' }} />
          <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#64748B' }} />
          <Tooltip />
          <Radar
            name="Coverage %"
            dataKey="coverage_pct"
            stroke="#6366F1"
            fill="#6366F1"
            fillOpacity={0.35}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function RoadmapProgressChart({ data = [] }) {
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Generate a learning roadmap to track per-skill completion progress.
      </div>
    );
  }

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 10, right: 20, left: 20, bottom: 10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: '#475569' }} />
          <YAxis
            type="category"
            dataKey="skill_name"
            width={120}
            tick={{ fontSize: 11, fill: '#334155' }}
          />
          <Tooltip />
          <Bar dataKey="completion_pct" name="Completion %" fill="#14B8A6" radius={[0, 6, 6, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ActivityTrendChart({ data = [] }) {
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        No activity recorded yet. Analyze a resume to start tracking progress.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#475569' }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#475569' }} />
          <Tooltip />
          <Area
            type="monotone"
            dataKey="analyses_count"
            name="Analyses Run"
            stroke="#6366F1"
            fill="#6366F1"
            fillOpacity={0.2}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
