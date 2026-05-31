import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import api from '../api/axios';
import { useAuthStore } from '../store/authStore';

export default function Settings() {
  const { user, clearAuth } = useAuthStore();
  const navigate = useNavigate();

  const [currentPw, setCurrentPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [confirmPw, setConfirmPw] = useState('');
  const [pwMsg, setPwMsg] = useState('');
  const [pwError, setPwError] = useState('');
  const [pwLoading, setPwLoading] = useState(false);

  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMsg(''); setPwError('');
    if (newPw !== confirmPw) { setPwError('Passwords do not match'); return; }
    if (newPw.length < 8) { setPwError('New password must be at least 8 characters'); return; }
    setPwLoading(true);
    try {
      await api.put('/settings/change-password', {
        current_password: currentPw,
        new_password: newPw,
      });
      setPwMsg('Password updated successfully.');
      setCurrentPw(''); setNewPw(''); setConfirmPw('');
    } catch (err: any) {
      setPwError(err.response?.data?.detail || 'Failed to update password');
    } finally {
      setPwLoading(false);
    }
  };

  const handleDeleteAccount = async () => {
    setDeleteLoading(true); setDeleteError('');
    try {
      await api.delete('/settings/account');
      clearAuth();
      navigate('/login');
    } catch (err: any) {
      setDeleteError(err.response?.data?.detail || 'Failed to delete account');
      setDeleteLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-xl mx-auto px-8 py-10">
          <h1 className="text-xl font-semibold text-text mb-8">Settings</h1>

          {/* Account info */}
          <div className="card p-5 mb-6">
            <p className="label mb-3">Account</p>
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs text-muted">Name</span>
                <span className="text-sm text-text">{user?.name}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-muted">Email</span>
                <span className="text-sm text-text font-mono">{user?.email}</span>
              </div>
            </div>
          </div>

          {/* Change password */}
          <div className="card p-5 mb-6">
            <h2 className="text-sm font-medium text-text mb-4">Change Password</h2>
            <form onSubmit={handleChangePassword} className="space-y-4">
              <div>
                <label htmlFor="settings-current-pw" className="label">Current Password</label>
                <input
                  id="settings-current-pw"
                  type="password"
                  className="input"
                  placeholder="••••••••"
                  value={currentPw}
                  onChange={(e) => setCurrentPw(e.target.value)}
                  required
                />
              </div>
              <div>
                <label htmlFor="settings-new-pw" className="label">New Password</label>
                <input
                  id="settings-new-pw"
                  type="password"
                  className="input"
                  placeholder="Min 8 characters"
                  value={newPw}
                  onChange={(e) => setNewPw(e.target.value)}
                  required
                  minLength={8}
                />
              </div>
              <div>
                <label htmlFor="settings-confirm-pw" className="label">Confirm New Password</label>
                <input
                  id="settings-confirm-pw"
                  type="password"
                  className="input"
                  placeholder="••••••••"
                  value={confirmPw}
                  onChange={(e) => setConfirmPw(e.target.value)}
                  required
                />
              </div>
              {pwError && <p id="settings-pw-error" className="text-xs text-danger">{pwError}</p>}
              {pwMsg && <p id="settings-pw-success" className="text-xs text-success">{pwMsg}</p>}
              <button
                id="btn-change-password"
                type="submit"
                className="btn-primary"
                disabled={pwLoading}
              >
                {pwLoading ? 'Updating...' : 'Update Password'}
              </button>
            </form>
          </div>

          {/* Danger zone */}
          <div className="card p-5 border-danger/20">
            <h2 className="text-sm font-medium text-danger mb-2">Danger Zone</h2>
            <p className="text-xs text-muted mb-4">
              Permanently delete your account and all associated projects, integrations, and knowledge bases.
              This action cannot be undone.
            </p>

            {!deleteConfirm ? (
              <button
                id="btn-delete-account-start"
                onClick={() => setDeleteConfirm(true)}
                className="btn-danger"
              >
                Delete Account
              </button>
            ) : (
              <div className="space-y-3">
                <p className="text-xs text-danger font-medium">
                  Are you absolutely sure? This will delete everything.
                </p>
                {deleteError && (
                  <p className="text-xs text-danger">{deleteError}</p>
                )}
                <div className="flex gap-3">
                  <button
                    id="btn-cancel-delete-account"
                    onClick={() => { setDeleteConfirm(false); setDeleteError(''); }}
                    className="btn-ghost"
                  >
                    Cancel
                  </button>
                  <button
                    id="btn-confirm-delete-account"
                    onClick={handleDeleteAccount}
                    disabled={deleteLoading}
                    className="btn-danger"
                  >
                    {deleteLoading ? 'Deleting...' : 'Yes, Delete Everything'}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
