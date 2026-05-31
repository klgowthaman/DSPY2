import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import StatCard from '../components/StatCard';
import api from '../api/axios';
import { useAuthStore } from '../store/authStore';
import type { DashboardStats } from '../types';

export default function Dashboard() {
  const user = useAuthStore((s) => s.user);
  const [stats, setStats] = useState<DashboardStats>({ total_projects: 0, recent_queries: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user?.id) return;
    api.get(`/dashboard/${user.id}`)
      .then((res) => setStats(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [user?.id]);

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleDateString('en-US', {
      month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
    });

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-8 py-10">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-xl font-semibold text-text">Dashboard</h1>
            <p className="text-sm text-muted mt-1">Welcome back, {user?.name}</p>
          </div>

          {/* Stats */}
          <div className="grid grid-cols-2 gap-4 mb-8">
            <StatCard
              label="Total Projects"
              value={loading ? '—' : stats.total_projects}
              sub="Connected repositories"
            />
            <StatCard
              label="Recent Queries"
              value={loading ? '—' : stats.recent_queries.length}
              sub="Last 50 queries"
            />
          </div>

          {/* Recent Queries */}
          <div className="card">
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <h2 className="text-sm font-medium text-text">Recent Queries</h2>
              <Link
                to="/assistant"
                id="link-go-assistant"
                className="text-xs text-muted hover:text-text transition-colors"
              >
                Open Assistant →
              </Link>
            </div>

            {loading ? (
              <div className="px-5 py-8 text-center text-sm text-muted">Loading...</div>
            ) : stats.recent_queries.length === 0 ? (
              <div className="px-5 py-10 text-center">
                <p className="text-sm text-muted">No queries yet.</p>
                <p className="text-xs text-muted-dark mt-1">
                  Create a project and start asking questions.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-border">
                {stats.recent_queries.map((q) => (
                  <div key={q.id} className="px-5 py-3.5 flex items-center gap-4">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-text truncate">{q.question}</p>
                      <p className="text-xs text-muted mt-0.5">
                        Project {q.project_id.slice(-8)}
                      </p>
                    </div>
                    <span className="text-xs text-muted-dark shrink-0">
                      {formatDate(q.created_at)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Quick actions */}
          <div className="mt-6 flex gap-3">
            <Link to="/projects" id="link-new-project" className="btn-ghost text-sm">
              + New Project
            </Link>
            <Link to="/assistant" id="link-ask-question" className="btn-ghost text-sm">
              Ask a Question
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
