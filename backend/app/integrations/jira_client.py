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
            description = getattr(issue.fields, "description", "") or ""
            items.append({
                "source": f"Jira {issue.key}: {issue.fields.summary}",
                "source_type": "jira",
                "source_url": f"{jira_url}/browse/{issue.key}",
                "content": f"{issue.key}: {issue.fields.summary}\n\n{description}",
            })
            # Comments
            comments = jira.comments(issue)
            for comment in comments:
                items.append({
                    "source": f"Jira {issue.key} comment",
                    "source_type": "jira",
                    "source_url": f"{jira_url}/browse/{issue.key}",
                    "content": comment.body or "",
                })
    except Exception as e:
        print(f"Jira fetch error: {e}")

    return [i for i in items if i["content"].strip()]
