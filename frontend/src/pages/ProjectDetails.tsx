import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import api from '../api/axios';
import type { Project, IntegrationConfig, LLMConfig, Document } from '../types';

type Tab = 'integrations' | 'runbooks' | 'llm' | 'indexing';

const TABS: { id: Tab; label: string }[] = [
  { id: 'integrations', label: 'Integrations' },
  { id: 'runbooks', label: 'Runbooks' },
  { id: 'llm', label: 'LLM Settings' },
  { id: 'indexing', label: 'Indexing' },
];

function CheckIcon({ ok }: { ok: boolean }) {
  return ok ? (
    <span className="text-success text-xs">✓ Configured</span>
  ) : (
    <span className="text-muted text-xs">Not configured</span>
  );
}

export default function ProjectDetails() {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const [tab, setTab] = useState<Tab>('integrations');
  const [project, setProject] = useState<Project | null>(null);
  const [integration, setIntegration] = useState<IntegrationConfig | null>(null);
  const [llmConfig, setLlmConfig] = useState<LLMConfig | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [indexStatus, setIndexStatus] = useState<any>(null);
  const [saving, setSaving] = useState('');
  const [msg, setMsg] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  // GitHub form
  const [ghToken, setGhToken] = useState('');
  const [ghRepo, setGhRepo] = useState('');
  // Jira form
  const [jiraUrl, setJiraUrl] = useState('');
  const [jiraEmail, setJiraEmail] = useState('');
  const [jiraToken, setJiraToken] = useState('');
  const [jiraProject, setJiraProject] = useState('');
  // Slack form
  const [slackToken, setSlackToken] = useState('');
  const [slackChannel, setSlackChannel] = useState('');
  // LLM form
  const [llmProvider, setLlmProvider] = useState('openai');
  const [llmApiKey, setLlmApiKey] = useState('');
  const [llmModel, setLlmModel] = useState('gpt-4o-mini');
  const [llmBaseUrl, setLlmBaseUrl] = useState('');

  useEffect(() => {
    if (!projectId) return;
    api.get(`/projects/${projectId}`).then((r) => setProject(r.data)).catch(() => navigate('/projects'));
    api.get(`/projects/${projectId}/integrations`).then((r) => {
      setIntegration(r.data);
      if (r.data.github_repo) setGhRepo(r.data.github_repo);
      if (r.data.jira_url) setJiraUrl(r.data.jira_url);
      if (r.data.jira_email) setJiraEmail(r.data.jira_email);
      if (r.data.jira_project) setJiraProject(r.data.jira_project);
      if (r.data.slack_channel) setSlackChannel(r.data.slack_channel);
    });
    api.get(`/projects/${projectId}/llm`).then((r) => {
      setLlmConfig(r.data);
      if (r.data.provider) setLlmProvider(r.data.provider);
      if (r.data.model) setLlmModel(r.data.model);
      if (r.data.base_url) setLlmBaseUrl(r.data.base_url);
    });
    api.get(`/projects/${projectId}/documents/`).then((r) => setDocuments(r.data));
    api.get(`/projects/${projectId}/indexing/status`).then((r) => setIndexStatus(r.data)).catch(() => {});
  }, [projectId]);

  useEffect(() => {
    if (!projectId || !indexStatus || indexStatus.status !== 'running') return;

    const intervalId = setInterval(() => {
      api.get(`/projects/${projectId}/indexing/status`)
        .then((r) => {
          setIndexStatus(r.data);
          if (r.data.status === 'completed') {
            flash(`Indexing complete! ${r.data.item_count || 0} items indexed.`);
          } else if (r.data.status === 'error') {
            flash(`Indexing failed: ${r.data.message || 'Unknown error'}`);
          }
        })
        .catch(() => {});
    }, 2000);

    return () => clearInterval(intervalId);
  }, [projectId, indexStatus?.status]);

  const flash = (m: string) => { setMsg(m); setTimeout(() => setMsg(''), 5000); };

  const saveGitHub = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving('github');
    try {
      const r = await api.put(`/projects/${projectId}/integrations/github`, { github_token: ghToken || undefined, github_repo: ghRepo });
      setIntegration(r.data); flash('GitHub saved.');
    } catch (err: any) { flash(err.response?.data?.detail || 'Error saving GitHub'); }
    finally { setSaving(''); }
  };

  const saveJira = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving('jira');
    try {
      const r = await api.put(`/projects/${projectId}/integrations/jira`, { jira_url: jiraUrl, jira_email: jiraEmail, jira_token: jiraToken || undefined, jira_project: jiraProject });
      setIntegration(r.data); flash('Jira saved.');
    } catch (err: any) { flash(err.response?.data?.detail || 'Error saving Jira'); }
    finally { setSaving(''); }
  };

  const saveSlack = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving('slack');
    try {
      const r = await api.put(`/projects/${projectId}/integrations/slack`, { slack_token: slackToken || undefined, slack_channel: slackChannel });
      setIntegration(r.data); flash('Slack saved.');
    } catch (err: any) { flash(err.response?.data?.detail || 'Error saving Slack'); }
    finally { setSaving(''); }
  };

  const handleProviderChange = (val: string) => {
    setLlmProvider(val);
    if (val === 'openai') setLlmModel('gpt-4o-mini');
    else if (val === 'google') setLlmModel('models/gemini-2.5-flash');
    else if (val === 'anthropic') setLlmModel('claude-3-5-sonnet-20240620');
    else if (val === 'groq') setLlmModel('llama3-8b-8192');
    else if (val === 'ollama') setLlmModel('llama3');
  };

  const handleApiKeyChange = (val: string) => {
    setLlmApiKey(val);
    const key = val.trim();
    if (key.startsWith('AIzaSy') || key.startsWith('AQ.')) {
      setLlmProvider('google');
      setLlmModel('models/gemini-2.5-flash');
    } else if (key.startsWith('sk-ant-')) {
      setLlmProvider('anthropic');
      setLlmModel('claude-3-5-sonnet-20240620');
    } else if (key.startsWith('gsk_')) {
      setLlmProvider('groq');
      setLlmModel('llama3-8b-8192');
    } else if (key.startsWith('sk-') && !key.startsWith('sk-ant-')) {
      setLlmProvider('openai');
      setLlmModel('gpt-4o-mini');
    }
  };

  const saveLLM = async (e: React.FormEvent) => {
    e.preventDefault(); setSaving('llm');
    try {
      const r = await api.put(`/projects/${projectId}/llm`, { provider: llmProvider, api_key: llmApiKey || undefined, model: llmModel, base_url: llmBaseUrl || undefined });
      setLlmConfig(r.data); flash('LLM settings saved.');
    } catch (err: any) { flash(err.response?.data?.detail || 'Error saving LLM'); }
    finally { setSaving(''); }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    setSaving('upload');
    try {
      const r = await api.post(`/projects/${projectId}/documents/upload`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setDocuments((prev) => [r.data, ...prev]);
      flash('Document uploaded.');
    } catch (err: any) { flash(err.response?.data?.detail || 'Upload failed'); }
    finally { setSaving(''); if (fileInputRef.current) fileInputRef.current.value = ''; }
  };

  const deleteDoc = async (docId: string) => {
    try {
      await api.delete(`/projects/${projectId}/documents/${docId}`);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      flash('Document deleted.');
    } catch { flash('Failed to delete document'); }
  };

  const startIndexing = async () => {
    setSaving('indexing');
    try {
      const r = await api.post(`/projects/${projectId}/indexing/start`);
      setIndexStatus(r.data); flash('Indexing started. This may take a few minutes.');
    } catch (err: any) { flash(err.response?.data?.detail || 'Failed to start indexing'); }
    finally { setSaving(''); }
  };

  const refreshIndexStatus = async () => {
    try {
      const r = await api.get(`/projects/${projectId}/indexing/status`);
      setIndexStatus(r.data);
    } catch {}
  };

  const formatDate = (iso?: string) => iso ? new Date(iso).toLocaleString() : 'Never';

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-3xl mx-auto px-8 py-10">
          {/* Header */}
          <div className="mb-6">
            <button onClick={() => navigate('/projects')} className="text-xs text-muted hover:text-text transition-colors mb-3 inline-block">
              ← Projects
            </button>
            <h1 className="text-xl font-semibold text-text">{project?.project_name || '...'}</h1>
            {project?.description && (
              <p className="text-sm text-muted mt-1">{project.description}</p>
            )}
          </div>

          {/* Flash message */}
          {msg && (
            <div className="mb-4 card px-4 py-3 text-sm text-text border-border">
              {msg}
            </div>
          )}

          {/* Tabs */}
          <div className="flex gap-1 border-b border-border mb-6">
            {TABS.map((t) => (
              <button
                key={t.id}
                id={`tab-${t.id}`}
                onClick={() => setTab(t.id)}
                className={`px-4 py-2 text-sm transition-colors border-b-2 -mb-px ${
                  tab === t.id
                    ? 'text-text border-white'
                    : 'text-muted border-transparent hover:text-text'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {/* ─── Integrations ─── */}
          {tab === 'integrations' && (
            <div className="space-y-6">
              {/* GitHub */}
              <div className="card p-5">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-medium text-text">GitHub</h3>
                  <CheckIcon ok={!!integration?.github_configured} />
                </div>
                <form onSubmit={saveGitHub} className="space-y-3">
                  <div>
                    <label htmlFor="gh-token" className="label">Personal Access Token</label>
                    <input id="gh-token" type="password" className="input" placeholder="ghp_••••" value={ghToken} onChange={(e) => setGhToken(e.target.value)} />
                    {integration?.github_configured && <p className="text-2xs text-muted mt-1">Token already saved. Enter a new one to replace it.</p>}
                  </div>
                  <div>
                    <label htmlFor="gh-repo" className="label">Repository</label>
                    <input id="gh-repo" type="text" className="input" placeholder="owner/repo-name" value={ghRepo} onChange={(e) => setGhRepo(e.target.value)} />
                  </div>
                  <button id="btn-save-github" type="submit" className="btn-primary" disabled={saving === 'github'}>
                    {saving === 'github' ? 'Saving...' : 'Save GitHub'}
                  </button>
                </form>
              </div>

              {/* Jira */}
              <div className="card p-5">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-medium text-text">Jira</h3>
                  <CheckIcon ok={!!integration?.jira_configured} />
                </div>
                <form onSubmit={saveJira} className="space-y-3">
                  <div>
                    <label htmlFor="jira-url" className="label">Jira URL</label>
                    <input id="jira-url" type="url" className="input" placeholder="https://yourteam.atlassian.net" value={jiraUrl} onChange={(e) => setJiraUrl(e.target.value)} />
                  </div>
                  <div>
                    <label htmlFor="jira-email" className="label">Email</label>
                    <input id="jira-email" type="email" className="input" placeholder="you@company.com" value={jiraEmail} onChange={(e) => setJiraEmail(e.target.value)} />
                  </div>
                  <div>
                    <label htmlFor="jira-token" className="label">API Token</label>
                    <input id="jira-token" type="password" className="input" placeholder="••••" value={jiraToken} onChange={(e) => setJiraToken(e.target.value)} />
                  </div>
                  <div>
                    <label htmlFor="jira-project" className="label">Project Key</label>
                    <input id="jira-project" type="text" className="input" placeholder="e.g. ORD" value={jiraProject} onChange={(e) => setJiraProject(e.target.value)} />
                  </div>
                  <button id="btn-save-jira" type="submit" className="btn-primary" disabled={saving === 'jira'}>
                    {saving === 'jira' ? 'Saving...' : 'Save Jira'}
                  </button>
                </form>
              </div>

              {/* Slack */}
              <div className="card p-5">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-medium text-text">Slack</h3>
                  <CheckIcon ok={!!integration?.slack_configured} />
                </div>
                <form onSubmit={saveSlack} className="space-y-3">
                  <div>
                    <label htmlFor="slack-token" className="label">Bot Token</label>
                    <input id="slack-token" type="password" className="input" placeholder="xoxb-••••" value={slackToken} onChange={(e) => setSlackToken(e.target.value)} />
                  </div>
                  <div>
                    <label htmlFor="slack-channel" className="label">Channel ID</label>
                    <input id="slack-channel" type="text" className="input" placeholder="C01234ABCD" value={slackChannel} onChange={(e) => setSlackChannel(e.target.value)} />
                  </div>
                  <button id="btn-save-slack" type="submit" className="btn-primary" disabled={saving === 'slack'}>
                    {saving === 'slack' ? 'Saving...' : 'Save Slack'}
                  </button>
                </form>
              </div>
            </div>
          )}

          {/* ─── Runbooks ─── */}
          {tab === 'runbooks' && (
            <div className="space-y-4">
              <div className="card p-5">
                <h3 className="text-sm font-medium text-text mb-1">Upload Document</h3>
                <p className="text-xs text-muted mb-4">Supported: PDF, DOCX, TXT, Markdown</p>
                <input
                  ref={fileInputRef}
                  id="input-file-upload"
                  type="file"
                  accept=".pdf,.docx,.txt,.md,.markdown"
                  className="hidden"
                  onChange={handleFileUpload}
                />
                <button
                  id="btn-upload-doc"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={saving === 'upload'}
                  className="btn-ghost"
                >
                  {saving === 'upload' ? 'Uploading...' : '+ Upload File'}
                </button>
              </div>

              {documents.length === 0 ? (
                <div className="card px-5 py-10 text-center">
                  <p className="text-sm text-muted">No documents uploaded yet.</p>
                </div>
              ) : (
                <div className="card divide-y divide-border">
                  {documents.map((doc) => (
                    <div key={doc.id} className="px-5 py-3.5 flex items-center justify-between">
                      <div>
                        <p className="text-sm text-text">{doc.filename}</p>
                        <p className="text-xs text-muted mt-0.5">
                          {new Date(doc.created_at).toLocaleDateString()}
                        </p>
                      </div>
                      <button
                        onClick={() => deleteDoc(doc.id)}
                        id={`btn-delete-doc-${doc.id}`}
                        className="text-xs text-danger hover:text-danger/80 transition-colors"
                      >
                        Remove
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* ─── LLM Settings ─── */}
          {tab === 'llm' && (
            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-medium text-text">LLM Configuration</h3>
                <CheckIcon ok={!!llmConfig?.configured} />
              </div>
              <form onSubmit={saveLLM} className="space-y-4">
                <div>
                  <label htmlFor="llm-provider" className="label">Provider</label>
                  <select
                    id="llm-provider"
                    className="input"
                    value={llmProvider}
                    onChange={(e) => handleProviderChange(e.target.value)}
                  >
                    <option value="openai">OpenAI</option>
                    <option value="google">Google Gemini</option>
                    <option value="anthropic">Anthropic</option>
                    <option value="groq">Groq</option>
                    <option value="ollama">Ollama (local)</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="llm-model" className="label">Model</label>
                  <input
                    id="llm-model"
                    type="text"
                    className="input"
                    placeholder="e.g. gpt-4o-mini, claude-3-haiku, llama3"
                    value={llmModel}
                    onChange={(e) => setLlmModel(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label htmlFor="llm-api-key" className="label">API Key</label>
                  <input
                    id="llm-api-key"
                    type="password"
                    className="input"
                    placeholder="sk-••••"
                    value={llmApiKey}
                    onChange={(e) => handleApiKeyChange(e.target.value)}
                  />
                  {llmConfig?.configured && (
                    <p className="text-2xs text-muted mt-1">Key already saved. Enter a new one to replace it.</p>
                  )}
                </div>
                {llmProvider === 'ollama' && (
                  <div>
                    <label htmlFor="llm-base-url" className="label">Base URL</label>
                    <input
                      id="llm-base-url"
                      type="url"
                      className="input"
                      placeholder="http://localhost:11434"
                      value={llmBaseUrl}
                      onChange={(e) => setLlmBaseUrl(e.target.value)}
                    />
                  </div>
                )}
                <button id="btn-save-llm" type="submit" className="btn-primary" disabled={saving === 'llm'}>
                  {saving === 'llm' ? 'Saving...' : 'Save LLM Settings'}
                </button>
              </form>
            </div>
          )}

          {/* ─── Indexing ─── */}
          {tab === 'indexing' && (
            <div className="space-y-4">
              <div className="card p-5">
                <h3 className="text-sm font-medium text-text mb-1">Knowledge Indexing</h3>
                <p className="text-sm text-muted mb-4">
                  Start indexing to fetch data from all configured integrations and build the knowledge base.
                </p>
                <div className="flex gap-3">
                  <button
                    id="btn-start-indexing"
                    onClick={startIndexing}
                    disabled={saving === 'indexing' || indexStatus?.status === 'running'}
                    className="btn-primary"
                  >
                    {saving === 'indexing' || indexStatus?.status === 'running'
                      ? 'Indexing in progress...'
                      : 'Start Indexing'}
                  </button>
                  <button
                    id="btn-refresh-status"
                    onClick={refreshIndexStatus}
                    className="btn-ghost"
                  >
                    Refresh Status
                  </button>
                </div>
              </div>

              {indexStatus && (
                <div className="card p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-muted uppercase tracking-wider font-medium">Status</span>
                    <span className={`text-sm font-medium ${
                      indexStatus.status === 'completed' ? 'text-success' :
                      indexStatus.status === 'running' ? 'text-warning' :
                      indexStatus.status === 'error' ? 'text-danger' : 'text-muted'
                    }`}>
                      {indexStatus.status || 'idle'}
                    </span>
                  </div>
                  {indexStatus.message && (
                    <div className="divider pt-3">
                      <p className="text-xs text-muted">{indexStatus.message}</p>
                    </div>
                  )}
                  {indexStatus.item_count !== undefined && (
                    <p className="text-xs text-muted">
                      Items indexed: <span className="text-text">{indexStatus.item_count}</span>
                    </p>
                  )}
                  <p className="text-xs text-muted">
                    Last indexed: <span className="text-text">{formatDate(indexStatus.last_indexed)}</span>
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
