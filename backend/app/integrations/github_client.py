from github import Github
from typing import Optional


def get_github_client(token: str) -> Github:
    return Github(token)


def fetch_github_data(token: str, repo_name: str) -> list[dict]:
    """Fetch PRs, commits, issues with comments from a GitHub repo."""
    items = []
    if not token or not repo_name:
        return items
    token = token.strip()
    repo_name = repo_name.strip()
    try:
        g = get_github_client(token)
        repo = g.get_repo(repo_name)

        # Pull Requests
        count = 0
        for pr in repo.get_pulls(state="all"):
            if count >= 50:
                break
            state = pr.state
            creator = pr.user.login if pr.user else "Unknown"
            created_at = pr.created_at.isoformat() if pr.created_at else "N/A"
            merged = pr.merged
            merged_by = pr.merged_by.login if pr.merged_by else "N/A"
            body = pr.body or ""
            items.append({
                "source": f"PR #{pr.number}: {pr.title}",
                "source_type": "github",
                "source_url": pr.html_url,
                "content": (
                    f"PR #{pr.number}: {pr.title}\n"
                    f"State: {state} (Merged: {merged})\n"
                    f"Creator: {creator}\n"
                    f"Created At: {created_at}\n"
                    f"Merged By: {merged_by}\n\n"
                    f"Description:\n{body}"
                ),
            })
            # PR comments
            for comment in pr.get_issue_comments():
                comment_author = comment.user.login if comment.user else "Unknown"
                comment_date = comment.created_at.isoformat() if comment.created_at else "N/A"
                items.append({
                    "source": f"PR #{pr.number} comment",
                    "source_type": "github",
                    "source_url": pr.html_url,
                    "content": (
                        f"Comment on PR #{pr.number} by {comment_author} at {comment_date}:\n"
                        f"{comment.body or ''}"
                    ),
                })
            count += 1

        # Issues
        count = 0
        for issue in repo.get_issues(state="all"):
            if count >= 50:
                break
            if issue.pull_request:
                continue  # skip PRs already captured
            state = issue.state
            creator = issue.user.login if issue.user else "Unknown"
            created_at = issue.created_at.isoformat() if issue.created_at else "N/A"
            body = issue.body or ""
            labels = ", ".join([l.name for l in issue.labels]) if issue.labels else "None"
            items.append({
                "source": f"Issue #{issue.number}: {issue.title}",
                "source_type": "github",
                "source_url": issue.html_url,
                "content": (
                    f"Issue #{issue.number}: {issue.title}\n"
                    f"State: {state}\n"
                    f"Creator: {creator}\n"
                    f"Created At: {created_at}\n"
                    f"Labels: {labels}\n\n"
                    f"Description:\n{body}"
                ),
            })
            for comment in issue.get_comments():
                comment_author = comment.user.login if comment.user else "Unknown"
                comment_date = comment.created_at.isoformat() if comment.created_at else "N/A"
                items.append({
                    "source": f"Issue #{issue.number} comment",
                    "source_type": "github",
                    "source_url": issue.html_url,
                    "content": (
                        f"Comment on Issue #{issue.number} by {comment_author} at {comment_date}:\n"
                        f"{comment.body or ''}"
                    ),
                })
            count += 1

        # Commits
        count = 0
        for commit in repo.get_commits():
            if count >= 100:
                break
            author_name = "Unknown"
            author_email = "Unknown"
            commit_date = "N/A"
            if commit.commit.author:
                author_name = commit.commit.author.name or "Unknown"
                author_email = commit.commit.author.email or "Unknown"
                if commit.commit.author.date:
                    commit_date = commit.commit.author.date.isoformat()
            
            commit_msg = commit.commit.message or ""
            items.append({
                "source": f"Commit {commit.sha[:8]}",
                "source_type": "github",
                "source_url": commit.html_url,
                "content": (
                    f"Commit SHA: {commit.sha}\n"
                    f"Author: {author_name} ({author_email})\n"
                    f"Date: {commit_date}\n"
                    f"Message:\n{commit_msg}"
                ),
            })
            count += 1

        # Repository Contents (Files)
        file_count = 0
        queue = [""]  # start from root
        allowed_extensions = {
            ".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".json",
            ".md", ".txt", ".sh", ".yml", ".yaml", ".ini", ".conf", ".sql"
        }
        ignored_filenames = {
            "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock"
        }

        def should_ignore_dir(name: str) -> bool:
            name_lower = name.lower()
            ignored_exact = {"venv", "env", ".env", "node_modules", "dist", "build", "__pycache__", ".next", ".github", ".idea", ".vscode", "site-packages"}
            if name_lower in ignored_exact:
                return True
            if name_lower.startswith("venv") or name_lower.startswith(".venv"):
                return True
            if "site-packages" in name_lower or "node_modules" in name_lower:
                return True
            return False

        while queue and file_count < 60:
            current_dir = queue.pop(0)
            try:
                contents = repo.get_contents(current_dir)
                if not isinstance(contents, list):
                    contents = [contents]
                for content_file in contents:
                    if file_count >= 60:
                        break
                    if content_file.type == "dir":
                        if not should_ignore_dir(content_file.name):
                            queue.append(content_file.path)
                    elif content_file.type == "file":
                        name = content_file.name
                        if name in ignored_filenames:
                            continue
                        
                        import os
                        _, ext = os.path.splitext(name)
                        if ext.lower() in allowed_extensions:
                            # Skip files larger than 150KB to save API/memory overhead
                            if content_file.size > 150 * 1024:
                                continue
                            try:
                                file_text = content_file.decoded_content.decode("utf-8", errors="ignore")
                                if file_text.strip():
                                    items.append({
                                        "source": f"File: {content_file.path}",
                                        "source_type": "github",
                                        "source_url": content_file.html_url,
                                        "content": f"File path: {content_file.path}\n\n{file_text}",
                                    })
                                    file_count += 1
                            except Exception as fe:
                                print(f"Error fetching file content {content_file.path}: {fe}")
            except Exception as de:
                print(f"Error traversing directory {current_dir}: {de}")

    except Exception as e:
        print(f"GitHub fetch error: {e}")

    return [i for i in items if i["content"].strip()]
