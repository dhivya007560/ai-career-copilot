import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AppRoutes } from './App';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';

vi.mock('./services/api', () => ({
  TOKEN_STORAGE_KEY: 'ai_career_copilot_token',
  getApiErrorMessage: (e, fb) => e?.message || fb,
  authApi: {
    me: vi.fn().mockRejectedValue(new Error('No token')),
    login: vi.fn(),
    register: vi.fn(),
    updateMe: vi.fn(),
  },
  resumeApi: { list: vi.fn(), upload: vi.fn(), get: vi.fn(), update: vi.fn(), remove: vi.fn() },
  analysisApi: { analyzeSkills: vi.fn(), matchJob: vi.fn(), getGaps: vi.fn(), getHistory: vi.fn() },
  jobsApi: { list: vi.fn(), get: vi.fn(), recommend: vi.fn(), save: vi.fn(), unsave: vi.fn(), saved: vi.fn() },
  roadmapApi: { generate: vi.fn(), list: vi.fn(), updateProgress: vi.fn() },
  dashboardApi: { stats: vi.fn(), analytics: vi.fn() },
}));

function renderRoute(initialEntry = '/') {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

describe('AI Career Copilot Frontend Routes', () => {
  it('renders LandingPage with key CTAs', () => {
    renderRoute('/');
    expect(screen.getByText(/Turn your resume into an actionable/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Create Free Account/i })).toBeInTheDocument();
  });

  it('renders RegisterPage form', () => {
    renderRoute('/register');
    expect(screen.getByText(/Create your account/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated access to /dashboard to /login', async () => {
    renderRoute('/dashboard');
    expect(await screen.findByText(/Welcome back/i)).toBeInTheDocument();
  });
});
