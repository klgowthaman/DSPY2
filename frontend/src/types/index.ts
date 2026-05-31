export interface User {
  id: string;
  name: string;
  email: string;
  created_at: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  setAuth: (user: User, token: string) => void;
  clearAuth: () => void;
}

export interface Project {
  id: string;
  user_id: string;
  project_name: string;
  description?: string;
  status: string;
  created_at: string;
  last_indexed?: string;
}

export interface IntegrationConfig {
  project_id: string;
  github_repo?: string;
  github_configured: boolean;
  jira_url?: string;
  jira_email?: string;
  jira_project?: string;
  jira_configured: boolean;
  slack_channel?: string;
  slack_configured: boolean;
}

export interface LLMConfig {
  project_id: string;
  provider?: string;
  model?: string;
  base_url?: string;
  configured: boolean;
}

export interface Document {
  id: string;
  project_id: string;
  filename: string;
  storage_path: string;
  created_at: string;
}

export interface Citation {
  source: string;
  source_type: string;
  source_url?: string;
  excerpt?: string;
}

export interface QueryResponse {
  question: string;
  answer: string;
  citations: Citation[];
  confidence: number;
  project_id: string;
}

export interface QueryHistoryItem {
  id: string;
  project_id: string;
  question: string;
  answer: string;
  citations: Citation[];
  confidence: number;
  created_at: string;
}

export interface DashboardStats {
  total_projects: number;
  recent_queries: {
    id: string;
    question: string;
    project_id: string;
    created_at: string;
  }[];
}
