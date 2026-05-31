import type { Citation } from '../types';

interface Props {
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  confidence?: number;
}

const sourceTypeLabel: Record<string, string> = {
  github: 'GitHub',
  jira: 'Jira',
  slack: 'Slack',
  document: 'Document',
};

export default function ChatMessage({ role, content, citations, confidence }: Props) {
  const isUser = role === 'user';

  return (
    <div className={`flex flex-col gap-3 ${isUser ? 'items-end' : 'items-start'} w-full`}>
      {/* Bubble */}
      <div
        className={`max-w-2xl w-full ${
          isUser
            ? 'bg-white/10 border border-white/10 rounded-lg px-4 py-3 self-end'
            : 'space-y-4'
        }`}
      >
        {isUser ? (
          <p className="text-sm text-text">{content}</p>
        ) : (
          <>
            {/* Answer */}
            <div className="card p-4">
              <p className="text-xs text-muted mb-2 uppercase tracking-wider font-medium">Answer</p>
              <p className="text-sm text-text leading-relaxed whitespace-pre-wrap">{content}</p>
            </div>

            {/* Citations */}
            {citations && citations.length > 0 && (
              <div className="card p-4">
                <p className="text-xs text-muted mb-3 uppercase tracking-wider font-medium">
                  Sources ({citations.length})
                </p>
                <div className="space-y-2">
                  {citations.map((c, i) => (
                    <div key={i} className="flex items-start gap-2.5 group">
                      <span className="badge badge-inactive shrink-0 mt-0.5">
                        {sourceTypeLabel[c.source_type] || c.source_type}
                      </span>
                      <div className="min-w-0">
                        {c.source_url ? (
                          <a
                            href={c.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs text-text hover:text-muted transition-colors truncate block"
                          >
                            {c.source}
                          </a>
                        ) : (
                          <span className="text-xs text-text truncate block">{c.source}</span>
                        )}
                        {c.excerpt && (
                          <p className="text-2xs text-muted mt-0.5 line-clamp-2">{c.excerpt}</p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Confidence */}
            {confidence !== undefined && (
              <div className="flex items-center gap-3">
                <span className="text-xs text-muted">Confidence</span>
                <div className="flex-1 h-px bg-border max-w-[120px]">
                  <div
                    className="h-px bg-white transition-all"
                    style={{ width: `${confidence * 100}%` }}
                  />
                </div>
                <span className="text-xs font-mono text-muted">
                  {Math.round(confidence * 100)}%
                </span>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
