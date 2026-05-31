import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import api from '../api/axios';
import type { Project } from '../types';

interface Modal {
  type: 'create' | 'edit' | 'delete';
  project?: Project;
}

export default function Projects() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState<Modal | null>(null);
  const [formName, setFormName] = useState('');
  const [formDesc, setFormDesc] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const fetchProjects = () => {
    api.get('/projects/')
      .then((res) => setProjects(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetchProjects(); }, []);

  const openCreate = () => {
    setFormName(''); setFormDesc(''); setError('');
    setModal({ type: 'create' });
  };

  const openEdit = (p: Project) => {
    setFormName(p.project_name); setFormDesc(p.description || ''); setError('');
    setModal({ type: 'edit', project: p });
  };

  const openDelete = (p: Project) => {
    setError('');
    setModal({ type: 'delete', project: p });
  };

  const closeModal = () => setModal(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(''); setSubmitting(true);
    try {
      if (modal?.type === 'create') {
        await api.post('/projects/', { project_name: formName, description: formDesc });
      } else if (modal?.type === 'edit' && modal.project) {
        await api.put(`/projects/${modal.project.id}`, {
          project_name: formName,
          description: formDesc,
        });
      }
      fetchProjects();
      closeModal();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Something went wrong');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async () => {
    if (!modal?.project) return;
    setSubmitting(true);
    try {
      await api.delete(`/projects/${modal.project.id}`);
      fetchProjects();
      closeModal();
    } catch {
      setError('Failed to delete project');
    } finally {
      setSubmitting(false);
    }
  };

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-8 py-10">
          {/* Header */}
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-xl font-semibold text-text">Projects</h1>
              <p className="text-sm text-muted mt-1">{projects.length} project{projects.length !== 1 ? 's' : ''}</p>
            </div>
            <button id="btn-create-project" onClick={openCreate} className="btn-primary">
              + New Project
            </button>
          </div>

          {/* Table */}
          <div className="card overflow-hidden">
            {loading ? (
              <div className="px-5 py-8 text-center text-sm text-muted">Loading...</div>
            ) : projects.length === 0 ? (
              <div className="px-5 py-12 text-center">
                <p className="text-sm text-muted">No projects yet.</p>
                <p className="text-xs text-muted-dark mt-1">Create your first project to get started.</p>
              </div>
            ) : (
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border">
                    <th className="px-5 py-3 text-left table-header">Project Name</th>
                    <th className="px-5 py-3 text-left table-header">Created</th>
                    <th className="px-5 py-3 text-left table-header">Status</th>
                    <th className="px-5 py-3 text-right table-header">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {projects.map((p) => (
                    <tr key={p.id} className="hover:bg-white/[0.02] transition-colors">
                      <td className="px-5 py-4">
                        <Link
                          to={`/projects/${p.id}`}
                          className="text-sm font-medium text-text hover:text-muted transition-colors"
                          id={`project-link-${p.id}`}
                        >
                          {p.project_name}
                        </Link>
                        {p.description && (
                          <p className="text-xs text-muted mt-0.5 truncate max-w-xs">{p.description}</p>
                        )}
                      </td>
                      <td className="px-5 py-4 text-sm text-muted">{formatDate(p.created_at)}</td>
                      <td className="px-5 py-4">
                        <span className={p.status === 'active' ? 'badge-active' : 'badge-inactive'}>
                          {p.status}
                        </span>
                      </td>
                      <td className="px-5 py-4 text-right">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => openEdit(p)}
                            id={`btn-edit-${p.id}`}
                            className="text-xs text-muted hover:text-text transition-colors"
                          >
                            Edit
                          </button>
                          <span className="text-border">|</span>
                          <button
                            onClick={() => openDelete(p)}
                            id={`btn-delete-${p.id}`}
                            className="text-xs text-danger hover:text-danger/80 transition-colors"
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </main>

      {/* Modal */}
      {modal && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
          <div className="card w-full max-w-md p-6" id="modal-project">
            {modal.type === 'delete' ? (
              <>
                <h2 className="text-base font-semibold text-text mb-2">Delete Project</h2>
                <p className="text-sm text-muted mb-1">
                  Are you sure you want to delete{' '}
                  <strong className="text-text">{modal.project?.project_name}</strong>?
                </p>
                <p className="text-xs text-muted-dark mb-6">
                  This will permanently delete all integrations, documents, and indexed knowledge.
                </p>
                {error && <p className="text-xs text-danger mb-4">{error}</p>}
                <div className="flex gap-3 justify-end">
                  <button onClick={closeModal} className="btn-ghost" id="btn-cancel-delete">Cancel</button>
                  <button onClick={handleDelete} disabled={submitting} className="btn-danger" id="btn-confirm-delete">
                    {submitting ? 'Deleting...' : 'Delete Project'}
                  </button>
                </div>
              </>
            ) : (
              <>
                <h2 className="text-base font-semibold text-text mb-5">
                  {modal.type === 'create' ? 'New Project' : 'Edit Project'}
                </h2>
                <form onSubmit={handleSubmit} className="space-y-4">
                  <div>
                    <label htmlFor="modal-project-name" className="label">Project Name</label>
                    <input
                      id="modal-project-name"
                      type="text"
                      className="input"
                      placeholder="e.g. order-service"
                      value={formName}
                      onChange={(e) => setFormName(e.target.value)}
                      required
                    />
                  </div>
                  <div>
                    <label htmlFor="modal-project-desc" className="label">Description</label>
                    <textarea
                      id="modal-project-desc"
                      className="input resize-none h-20"
                      placeholder="What does this project do?"
                      value={formDesc}
                      onChange={(e) => setFormDesc(e.target.value)}
                    />
                  </div>
                  {error && <p className="text-xs text-danger">{error}</p>}
                  <div className="flex gap-3 justify-end pt-2">
                    <button type="button" onClick={closeModal} className="btn-ghost" id="btn-cancel-modal">Cancel</button>
                    <button type="submit" disabled={submitting} className="btn-primary" id="btn-submit-project">
                      {submitting ? 'Saving...' : modal.type === 'create' ? 'Create Project' : 'Save Changes'}
                    </button>
                  </div>
                </form>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
