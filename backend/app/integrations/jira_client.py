from jira import JIRA


def fetch_jira_data(jira_url: str, email: str, token: str, project_key: str) -> list[dict]:
    """Fetch Jira tickets and comments for a project."""
    items = []
    if not all([jira_url, email, token, project_key]):
        return items
    try:
        jira = JIRA(server=jira_url, basic_auth=(email, token))
        issues = jira.search_issues(
            f"project={project_key} ORDER BY created DESC",
            maxResults=100,
            fields="summary,description,comment,status,issuetype",
        )
        for issue in issues:
            status = getattr(issue.fields, "status", "Unknown")
            status_name = status.name if hasattr(status, "name") else str(status)
            assignee = getattr(issue.fields, "assignee", None)
            assignee_name = assignee.displayName if assignee else "Unassigned"
            reporter = getattr(issue.fields, "reporter", None)
            reporter_name = reporter.displayName if reporter else "Unknown"
            created = getattr(issue.fields, "created", "N/A")
            description = getattr(issue.fields, "description", "") or ""
            items.append({
                "source": f"Jira {issue.key}: {issue.fields.summary}",
                "source_type": "jira",
                "source_url": f"{jira_url}/browse/{issue.key}",
                "content": (
                    f"Jira Ticket {issue.key}: {issue.fields.summary}\n"
                    f"Status: {status_name}\n"
                    f"Assignee: {assignee_name}\n"
                    f"Reporter: {reporter_name}\n"
                    f"Created At: {created}\n\n"
                    f"Description:\n{description}"
                ),
            })
            # Comments
            comments = jira.comments(issue)
            for comment in comments:
                author = getattr(comment, "author", None)
                author_name = author.displayName if author else "Unknown"
                created_at = getattr(comment, "created", "N/A")
                items.append({
                    "source": f"Jira {issue.key} comment by {author_name}",
                    "source_type": "jira",
                    "source_url": f"{jira_url}/browse/{issue.key}",
                    "content": (
                        f"Comment on Jira ticket {issue.key} by {author_name} at {created_at}:\n"
                        f"{comment.body or ''}"
                    ),
                })
    except Exception as e:
        print(f"Jira fetch error: {e}")

    return [i for i in items if i["content"].strip()]
