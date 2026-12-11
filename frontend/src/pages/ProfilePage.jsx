import { useState } from 'react';
import { Loader2, Save, UserCircle2 } from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage } from '../services/api';
import { ErrorAlert } from '../components/UI';

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const toast = useToast();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [targetRole, setTargetRole] = useState(user?.target_role || '');
  const [educationSummary, setEducationSummary] = useState(user?.education_summary || '');
  const [experienceYears, setExperienceYears] = useState(user?.experience_years ?? 0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      await updateProfile({
        full_name: fullName,
        target_role: targetRole,
        education_summary: educationSummary,
        experience_years: Number(experienceYears || 0),
      });
      toast.success('Profile updated successfully.');
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to update profile.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout
      title="User Profile"
      subtitle="Manage your candidate preferences used in compatibility scoring and roadmaps"
    >
      <div className="max-w-2xl saas-card p-6 space-y-6">
        <div className="flex items-center gap-3 border-b border-slate-100 pb-4">
          <div className="h-12 w-12 rounded-full bg-indigo-50 text-[#6366F1] flex items-center justify-center">
            <UserCircle2 className="h-7 w-7" />
          </div>
          <div>
            <h2 className="text-base font-bold text-[#172554]">{user?.full_name}</h2>
            <p className="text-xs text-slate-500">{user?.email}</p>
          </div>
        </div>

        <ErrorAlert message={error} />

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Full Name
            </label>
            <input
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="input-field"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Target Career Role
              </label>
              <input
                type="text"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                placeholder="e.g., Data Scientist"
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Experience (Years)
              </label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="50"
                value={experienceYears}
                onChange={(e) => setExperienceYears(e.target.value)}
                className="input-field"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Education Summary
            </label>
            <textarea
              rows={3}
              value={educationSummary}
              onChange={(e) => setEducationSummary(e.target.value)}
              placeholder="e.g., B.Tech in Artificial Intelligence and Data Science (2022–2026)"
              className="input-field"
            />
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
                Save Profile
              </>
            )}
          </button>
        </form>
      </div>
    </DashboardLayout>
  );
}
