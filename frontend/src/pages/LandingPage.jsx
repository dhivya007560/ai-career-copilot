import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  CheckCircle2,
  Compass,
  FileSearch,
  GitCompare,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: FileSearch,
    title: 'Intelligent Resume Parsing',
    description:
      'Upload PDF or DOCX resumes to extract contact details, education, projects, experience, and certifications for verification.',
  },
  {
    icon: Sparkles,
    title: 'NLP Skill Extraction',
    description:
      'spaCy-powered skill detection normalizes abbreviations and classifies skills across 8 technical and soft-skill domains.',
  },
  {
    icon: Briefcase,
    title: 'Semantic Job Matching',
    description:
      'all-MiniLM-L6-v2 embeddings and configurable 50/30/10/10 scoring evaluate skill, semantic, education, and experience fit.',
  },
  {
    icon: GitCompare,
    title: 'Skill Gap Diagnostics',
    description:
      'Compare your resume against target roles to isolate important vs. optional missing skills and actionable improvements.',
  },
  {
    icon: Compass,
    title: 'Personalized Roadmaps',
    description:
      'Generate ordered learning topics with curated documentation links and track completion progress step by step.',
  },
  {
    icon: BarChart3,
    title: 'Career Analytics',
    description:
      'Monitor resume evaluations, match score distributions, skill coverage, and learning milestones in real time.',
  },
];

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-900 flex flex-col">
      <header className="border-b border-slate-200/80 bg-white/90 backdrop-blur sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-lg bg-[#172554] flex items-center justify-center">
              <Sparkles className="h-4 w-4 text-[#14B8A6]" />
            </div>
            <span className="text-base font-bold text-[#172554] tracking-tight">
              AI Career Copilot
            </span>
          </Link>
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link to="/dashboard" className="btn-primary">
                Go to Dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn-secondary">
                  Sign In
                </Link>
                <Link to="/register" className="btn-primary">
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero */}
        <section className="max-w-7xl mx-auto px-4 sm:px-8 pt-16 pb-14">
          <div className="max-w-3xl space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3.5 py-1 text-xs font-semibold text-[#6366F1]">
              <Sparkles className="h-3.5 w-3.5" />
              Built for B.Tech Campus Placements & Early-Career Seekers
            </div>
            <h1 className="text-3xl sm:text-5xl font-extrabold text-[#172554] tracking-tight leading-tight">
              Turn your resume into an actionable, AI-guided career roadmap.
            </h1>
            <p className="text-base sm:text-lg text-slate-600 leading-relaxed">
              Analyze PDF & DOCX resumes with spaCy NLP, benchmark your profile against curated role
              descriptions using Sentence Transformers, uncover critical skill gaps, and track
              curated upskilling milestones.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link to={isAuthenticated ? '/dashboard' : '/register'} className="btn-primary px-6 py-3">
                {isAuthenticated ? 'Open Workspace' : 'Create Free Account'}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/login" className="btn-secondary px-6 py-3">
                Sign In to Continue
              </Link>
            </div>
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-3 text-xs text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#14B8A6]" />
                Real NLP & Embedding Pipeline
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#14B8A6]" />
                Transparent Weighted Estimates (50/30/10/10)
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#14B8A6]" />
                Private User-Isolated History
              </span>
            </div>
          </div>
        </section>

        {/* Feature Grid */}
        <section className="max-w-7xl mx-auto px-4 sm:px-8 pb-20">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map(({ icon: Icon, title, description }) => (
              <div key={title} className="saas-card p-6 hover:border-indigo-200 transition">
                <div className="h-10 w-10 rounded-lg bg-indigo-50 text-[#6366F1] flex items-center justify-center mb-4">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-base font-semibold text-[#172554]">{title}</h2>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{description}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white py-6 px-4 sm:px-8 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>AI Career Copilot — Intelligent Resume Analyzer & Job Recommendation Platform</span>
          <span>Sample roles & compatibility scores are guidance estimates, not hiring probabilities.</span>
        </div>
      </footer>
    </div>
  );
}
