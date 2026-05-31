from pydantic import BaseModel
from typing import Optional


class GitHubIntegration(BaseModel):
    github_token: Optional[str] = None
    github_repo: Optional[str] = None  # e.g. "owner/repo"


class JiraIntegration(BaseModel):
    jira_url: Optional[str] = None
    jira_email: Optional[str] = None
    jira_token: Optional[str] = None
    jira_project: Optional[str] = None  # project key e.g. "ORD"


class SlackIntegration(BaseModel):
    slack_token: Optional[str] = None
    slack_channel: Optional[str] = None  # e.g. "C01234ABCD"


class IntegrationResponse(BaseModel):
    project_id: str
    github_repo: Optional[str] = None
    github_configured: bool = False
    jira_url: Optional[str] = None
    jira_email: Optional[str] = None
    jira_project: Optional[str] = None
    jira_configured: bool = False
    slack_channel: Optional[str] = None
    slack_configured: bool = False
