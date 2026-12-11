import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const TOKEN_STORAGE_KEY = 'ai_career_copilot_token';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const currentPath = window.location.pathname;
      if (currentPath !== '/login' && currentPath !== '/register' && currentPath !== '/') {
        localStorage.removeItem(TOKEN_STORAGE_KEY);
      }
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(err, fallback = 'Something went wrong. Please try again.') {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
  }
  return err?.message || fallback;
}

export const authApi = {
  register: (payload) => api.post('/auth/register', payload),
  login: (payload) => api.post('/auth/login', payload),
  me: () => api.get('/auth/me'),
  updateMe: (payload) => api.put('/auth/me', payload),
};

export const resumeApi = {
  upload: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/resume/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  list: () => api.get('/resume/list'),
  get: (id) => api.get(`/resume/${id}`),
  update: (id, payload) => api.put(`/resume/${id}`, payload),
  remove: (id) => api.delete(`/resume/${id}`),
};

export const analysisApi = {
  analyzeSkills: (payload) => api.post('/analyze/skills', payload),
  matchJob: (payload) => api.post('/analyze/match', payload),
  getGaps: (resumeId, jobId) =>
    api.get('/analyze/gaps', { params: { resume_id: resumeId, job_id: jobId } }),
  getHistory: (limit = 25) => api.get('/analyze/history', { params: { limit } }),
};

export const jobsApi = {
  list: (q = '') => api.get('/jobs', { params: q ? { q } : {} }),
  get: (id) => api.get(`/jobs/${id}`),
  recommend: (payload) => api.post('/jobs/recommend', payload),
  save: (jobId, notes = null) => api.post('/jobs/save', { job_id: jobId, notes }),
  unsave: (jobId) => api.delete(`/jobs/save/${jobId}`),
  saved: () => api.get('/jobs/saved'),
};

export const roadmapApi = {
  generate: (payload) => api.post('/roadmap/generate', payload),
  list: () => api.get('/roadmap'),
  updateProgress: (progressId, isCompleted) =>
    api.patch('/roadmap/progress', {
      progress_id: progressId,
      is_completed: isCompleted,
    }),
};

export const dashboardApi = {
  stats: () => api.get('/dashboard/stats'),
  analytics: () => api.get('/dashboard/analytics'),
};

export default api;
