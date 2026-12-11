import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Check,
  FileText,
  Loader2,
  Save,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import { EmptyState, ErrorAlert, LoadingSpinner } from '../components/UI';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage, resumeApi } from '../services/api';

function listToLines(arr) {
  return Array.isArray(arr) ? arr.join('\n') : '';
}

function linesToList(text) {
  return text
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean);
}

export default function ResumeAnalyzerPage() {
  const toast = useToast();
  const navigate = useNavigate();

  const [resumes, setResumes] = useState([]);
  const [selectedResume, setSelectedResume] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  // Editable verification form fields
  const [formState, setFormState] = useState({
    name: '',
    email: '',
    phone: '',
    summary: '',
    education: '',
    projects: '',
    experience: '',
    certifications: '',
    estimated_experience_years: 0,
  });

  const populateForm = useCallback((resume) => {
    const parsed = resume?.parsed_data || {};
    setFormState({
      name: parsed.name || '',
      email: parsed.email || '',
      phone: parsed.phone || '',
      summary: parsed.summary || '',
      education: listToLines(parsed.education),
      projects: listToLines(parsed.projects),
      experience: listToLines(parsed.experience),
      certifications: listToLines(parsed.certifications),
      estimated_experience_years: parsed.estimated_experience_years ?? 0,
    });
  }, []);

  const loadResumes = useCallback(async (selectId = null) => {
    setLoading(true);
    setError('');
    try {
      const { data } = await resumeApi.list();
      setResumes(data);
      const target =
        (selectId && data.find((r) => r.id === selectId)) || data[0] || null;
      if (target) {
        const detail = await resumeApi.get(target.id);
        setSelectedResume(detail.data);
        populateForm(detail.data);
      } else {
        setSelectedResume(null);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load resumes.'));
    } finally {
      setLoading(false);
    }
  }, [populateForm]);

  useEffect(() => {
    loadResumes();
  }, [loadResumes]);

  const handleSelectResume = async (id) => {
    try {
      const { data } = await resumeApi.get(id);
      setSelectedResume(data);
      populateForm(data);
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Unable to load resume details.'));
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!['pdf', 'docx'].includes(ext)) {
      toast.error('Only PDF and DOCX files are supported.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      toast.error('File size must not exceed 5 MB.');
      return;
    }

    setUploading(true);
    setError('');
    try {
      const { data } = await resumeApi.upload(file);
      toast.success(`Uploaded & parsed ${data.original_filename}`);
      await loadResumes(data.id);
    } catch (err) {
      const msg = getApiErrorMessage(err, 'Resume upload failed.');
      setError(msg);
      toast.error(msg);
    } finally {
      setUploading(false);
    }
  };

  const handleSaveVerification = async (e) => {
    e.preventDefault();
    if (!selectedResume) return;

    setSaving(true);
    try {
      const payload = {
        name: formState.name || null,
        email: formState.email || null,
        phone: formState.phone || null,
        summary: formState.summary || '',
        education: linesToList(formState.education),
        projects: linesToList(formState.projects),
        experience: linesToList(formState.experience),
        certifications: linesToList(formState.certifications),
        estimated_experience_years: Number(formState.estimated_experience_years || 0),
      };
      const { data } = await resumeApi.update(selectedResume.id, payload);
      setSelectedResume(data);
      populateForm(data);
      toast.success('Verified resume details saved.');
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Failed to save changes.'));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await resumeApi.remove(id);
      toast.success('Resume deleted securely.');
      await loadResumes();
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Failed to delete resume.'));
    }
  };

  return (
    <DashboardLayout
      title="Resume Analyzer"
      subtitle="Upload PDF or DOCX resumes, inspect extracted sections, and verify or correct parsed details"
      actions={
        <label className="btn-primary cursor-pointer">
          {uploading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Extracting...
            </>
          ) : (
            <>
              <UploadCloud className="h-4 w-4" />
              Upload PDF / DOCX
            </>
          )}
          <input
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={handleUpload}
            disabled={uploading}
            className="hidden"
          />
        </label>
      }
    >
      <ErrorAlert message={error} />

      {loading ? (
        <LoadingSpinner label="Loading uploaded resumes..." />
      ) : resumes.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No resumes uploaded yet"
          description="Upload a PDF or DOCX resume (max 5 MB) to extract your contact details, education, skills, projects, and experience."
          action={
            <label className="btn-primary cursor-pointer">
              <UploadCloud className="h-4 w-4" />
              Select Resume File
              <input
                type="file"
                accept=".pdf,.docx"
                onChange={handleUpload}
                className="hidden"
              />
            </label>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: Uploaded Resumes List */}
          <div className="lg:col-span-4 space-y-3">
            <div className="saas-card p-4 space-y-3">
              <h2 className="text-sm font-semibold text-[#172554]">
                Your Resumes ({resumes.length})
              </h2>
              <div className="space-y-2">
                {resumes.map((r) => {
                  const active = selectedResume?.id === r.id;
                  return (
                    <div
                      key={r.id}
                      className={`rounded-lg border p-3 transition cursor-pointer flex items-start justify-between gap-2 ${
                        active
                          ? 'border-[#6366F1] bg-indigo-50/60'
                          : 'border-slate-200 hover:bg-slate-50'
                      }`}
                      onClick={() => handleSelectResume(r.id)}
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-slate-900 truncate">
                          {r.original_filename}
                        </p>
                        <p className="text-xs text-slate-500 mt-0.5">
                          {r.file_type.toUpperCase()} · {(r.file_size_bytes / 1024).toFixed(1)} KB
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(r.id);
                        }}
                        className="text-slate-400 hover:text-rose-600 p-1"
                        title="Delete resume"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>

            {selectedResume && (
              <div className="saas-card p-4 space-y-2.5">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Next Steps for Selected Resume
                </h3>
                <button
                  type="button"
                  onClick={() => navigate(`/skills?resumeId=${selectedResume.id}`)}
                  className="btn-secondary w-full justify-start"
                >
                  <Sparkles className="h-4 w-4 text-[#6366F1]" />
                  Inspect NLP Skills
                </button>
                <button
                  type="button"
                  onClick={() => navigate(`/jobs?resumeId=${selectedResume.id}`)}
                  className="btn-primary w-full justify-start"
                >
                  <Check className="h-4 w-4" />
                  Get Job Recommendations
                </button>
              </div>
            )}
          </div>

          {/* Right: Verification & Correction Form */}
          {selectedResume && (
            <div className="lg:col-span-8 space-y-6">
              <form onSubmit={handleSaveVerification} className="saas-card p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                  <div>
                    <h2 className="text-base font-semibold text-[#172554]">
                      Verify & Correct Extracted Information
                    </h2>
                    <p className="text-xs text-slate-500">
                      Review parsed fields from {selectedResume.original_filename} before matching.
                    </p>
                  </div>
                  <button type="submit" disabled={saving} className="btn-primary">
                    {saving ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Save className="h-4 w-4" />
                        Save Verified Data
                      </>
                    )}
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Candidate Name
                    </label>
                    <input
                      type="text"
                      value={formState.name}
                      onChange={(e) => setFormState({ ...formState, name: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Email
                    </label>
                    <input
                      type="text"
                      value={formState.email}
                      onChange={(e) => setFormState({ ...formState, email: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Phone
                    </label>
                    <input
                      type="text"
                      value={formState.phone}
                      onChange={(e) => setFormState({ ...formState, phone: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Estimated Experience (Years)
                    </label>
                    <input
                      type="number"
                      step="0.5"
                      min="0"
                      max="40"
                      value={formState.estimated_experience_years}
                      onChange={(e) =>
                        setFormState({
                          ...formState,
                          estimated_experience_years: e.target.value,
                        })
                      }
                      className="input-field"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Summary / Objective
                  </label>
                  <textarea
                    rows={2}
                    value={formState.summary}
                    onChange={(e) => setFormState({ ...formState, summary: e.target.value })}
                    className="input-field"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Education (one entry per line)
                    </label>
                    <textarea
                      rows={4}
                      value={formState.education}
                      onChange={(e) => setFormState({ ...formState, education: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Experience / Internships (one entry per line)
                    </label>
                    <textarea
                      rows={4}
                      value={formState.experience}
                      onChange={(e) => setFormState({ ...formState, experience: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Projects (one entry per line)
                    </label>
                    <textarea
                      rows={4}
                      value={formState.projects}
                      onChange={(e) => setFormState({ ...formState, projects: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Certifications (one entry per line)
                    </label>
                    <textarea
                      rows={4}
                      value={formState.certifications}
                      onChange={(e) =>
                        setFormState({ ...formState, certifications: e.target.value })
                      }
                      className="input-field"
                    />
                  </div>
                </div>
              </form>

              <div className="saas-card p-6 space-y-3">
                <h3 className="text-sm font-semibold text-[#172554]">Cleaned Extracted Text</h3>
                <pre className="max-h-64 overflow-y-auto whitespace-pre-wrap rounded-lg bg-slate-50 border border-slate-200 p-4 text-xs text-slate-700 font-mono">
                  {selectedResume.cleaned_text}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}
    </DashboardLayout>
  );
}
