from github import Github
from typing import Optional


def get_github_client(token: str) -> Github:
    return Github(token)


def fetch_github_data(token: str, repo_name: str) -> list[dict]:
    """Fetch PRs, commits, issues with comments from a GitHub repo."""
    items = []
    if not token or not repo_name:
        return items
    try:
        g = get_github_client(token)
        repo = g.get_repo(repo_name)

        # Pull Requests
        count = 0
        for pr in repo.get_pulls(state="all"):
            if count >= 50:
                break
            body = pr.body or ""
            items.append({
                "source": f"PR #{pr.number}: {pr.title}",
                "source_type": "github",
                "source_url": pr.html_url,
                "content": f"PR #{pr.number}: {pr.title}\n\n{body}",
            })
            # PR comments
            for comment in pr.get_issue_comments():
                items.append({
                    "source": f"PR #{pr.number} comment",
                    "source_type": "github",
                    "source_url": pr.html_url,
                    "content": comment.body or "",
                })
            count += 1

        # Issues
        count = 0
        for issue in repo.get_issues(state="all"):
            if count >= 50:
                break
            if issue.pull_request:
                continue  # skip PRs already captured
            body = issue.body or ""
            items.append({
                "source": f"Issue #{issue.number}: {issue.title}",
                "source_type": "github",
                "source_url": issue.html_url,
                "content": f"Issue #{issue.number}: {issue.title}\n\n{body}",
            })
            for comment in issue.get_comments():
                items.append({
                    "source": f"Issue #{issue.number} comment",
                    "source_type": "github",
                    "source_url": issue.html_url,
                    "content": comment.body or "",
                })
            count += 1

        # Commits
        count = 0
        for commit in repo.get_commits():
            if count >= 100:
                break
            items.append({
                "source": f"Commit {commit.sha[:8]}",
                "source_type": "github",
                "source_url": commit.html_url,
                "content": commit.commit.message or "",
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
