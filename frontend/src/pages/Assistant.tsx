import { useEffect, useRef, useState } from 'react';
import Sidebar from '../components/Sidebar';
import ChatMessage from '../components/ChatMessage';
import api from '../api/axios';
import type { Project, QueryResponse } from '../types';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  citations?: QueryResponse['citations'];
  confidence?: number;
}

export default function Assistant() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    api.get('/projects/').then((r) => {
      setProjects(r.data);
      if (r.data.length > 0) setSelectedProject(r.data[0].id);
    });
  }, []);

  useEffect(() => {
    if (!selectedProject) {
      setMessages([]);
      return;
    }

    setHistoryLoading(true);
    setError('');
    api.get(`/query/history/${selectedProject}`)
      .then((res) => {
        const history = [...res.data].reverse();
        const chatMessages: Message[] = [];
        history.forEach((item: any) => {
          chatMessages.push({
            role: 'user',
            content: item.question,
          });
          chatMessages.push({
            role: 'assistant',
            content: item.answer,
            citations: item.citations,
            confidence: item.confidence,
          });
        });
        setMessages(chatMessages);
      })
      .catch((err) => {
        console.error('Failed to load chat history:', err);
        setError('Failed to load chat history.');
      })
      .finally(() => {
        setHistoryLoading(false);
      });
  }, [selectedProject]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || !selectedProject || loading) return;
    const question = input.trim();
    setInput('');
    setError('');
    setMessages((prev) => [...prev, { role: 'user', content: question }]);
    setLoading(true);
    try {
      const res = await api.post('/query/', { project_id: selectedProject, question });
      const data: QueryResponse = res.data;
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: data.answer,
          citations: data.citations,
          confidence: data.confidence,
        },
      ]);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to get an answer. Please try again.');
      setMessages((prev) => prev.slice(0, -1)); // remove user message on error
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      <Sidebar />

      {/* Left panel — project selector */}
      <div className="w-52 shrink-0 border-r border-border flex flex-col">
        <div className="px-4 py-5 border-b border-border">
          <p className="text-xs font-medium text-muted uppercase tracking-wider mb-3">Project</p>
          <select
            id="assistant-project-select"
            className="input text-xs"
            value={selectedProject}
            onChange={(e) => { setSelectedProject(e.target.value); setMessages([]); }}
          >
            {projects.length === 0 ? (
              <option value="">No projects</option>
            ) : (
              projects.map((p) => (
                <option key={p.id} value={p.id}>{p.project_name}</option>
              ))
            )}
          </select>
        </div>

        <div className="flex-1 px-4 py-4">
          {selectedProject && (
            <div className="space-y-3">
              <p className="text-2xs text-muted uppercase tracking-wider font-medium">Tips</p>
              <p className="text-xs text-muted leading-relaxed">
                Ask about architectural decisions, past incidents, or why specific patterns were adopted.
              </p>
              <div className="divider" />
              <div className="space-y-2">
                {[
                  'Why does this service use polling?',
                  'What caused the last incident?',
                  'Who decided on this database?',
                ].map((q) => (
                  <button
                    key={q}
                    onClick={() => setInput(q)}
                    className="text-2xs text-muted hover:text-text transition-colors text-left block leading-relaxed"
                  >
                    "{q}"
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Chat area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Chat header */}
        <div className="px-6 py-4 border-b border-border shrink-0">
          <h1 className="text-sm font-medium text-text">AI Assistant</h1>
          <p className="text-xs text-muted mt-0.5">
            {selectedProject
              ? `${projects.find((p) => p.id === selectedProject)?.project_name || ''} — Ask anything about this project`
              : 'Select a project to start'}
          </p>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
          {historyLoading ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center">
                <span className="text-xs text-muted animate-pulse">Loading chat history...</span>
              </div>
            </div>
          ) : messages.length === 0 ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center">
                <p className="text-sm text-muted">No conversation yet.</p>
                <p className="text-xs text-muted-dark mt-1">Ask a question below to get started.</p>
              </div>
            </div>
          ) : null}
          {messages.map((m, i) => (
            <ChatMessage
              key={i}
              role={m.role}
              content={m.content}
              citations={m.citations}
              confidence={m.confidence}
            />
          ))}
          {loading && (
            <div className="flex items-center gap-2 text-muted">
              <div className="w-1 h-1 bg-muted rounded-full animate-pulse" />
              <div className="w-1 h-1 bg-muted rounded-full animate-pulse delay-75" />
              <div className="w-1 h-1 bg-muted rounded-full animate-pulse delay-150" />
              <span className="text-xs ml-1">Thinking...</span>
            </div>
          )}
          {error && (
            <p id="assistant-error" className="text-xs text-danger">{error}</p>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div className="px-6 py-4 border-t border-border shrink-0">
          {!selectedProject || projects.length === 0 ? (
            <p className="text-xs text-muted text-center py-2">
              Create and configure a project first.
            </p>
          ) : (
            <div className="flex gap-3 items-end">
              <textarea
                ref={textareaRef}
                id="assistant-input"
                className="input flex-1 resize-none min-h-[40px] max-h-32 py-2.5"
                placeholder="Ask a question about this project... (Enter to send, Shift+Enter for newline)"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={1}
              />
              <button
                id="btn-send-question"
                onClick={handleSend}
                disabled={loading || !input.trim()}
                className="btn-primary shrink-0 h-10"
              >
                Send
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
