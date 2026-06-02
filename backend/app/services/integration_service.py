from bson import ObjectId
from app.database import get_db
from app.utils.encryption import encrypt, decrypt
from app.schemas.integration import GitHubIntegration, JiraIntegration, SlackIntegration
from app.schemas.llm_config import LLMConfigCreate


async def _get_or_create_integration(project_id: str) -> dict:
    db = get_db()
    pid = ObjectId(project_id)
    doc = await db.integrations.find_one({"project_id": pid})
    if not doc:
        doc = {"project_id": pid}
        result = await db.integrations.insert_one(doc)
        doc["_id"] = result.inserted_id
    return doc


async def get_integration(project_id: str) -> dict:
    doc = await _get_or_create_integration(project_id)
    return {
        "project_id": project_id,
        "github_repo": doc.get("github_repo"),
        "github_configured": bool(doc.get("github_token_encrypted")),
        "jira_url": doc.get("jira_url"),
        "jira_email": doc.get("jira_email"),
        "jira_project": doc.get("jira_project"),
        "jira_configured": bool(doc.get("jira_token_encrypted")),
        "slack_channel": doc.get("slack_channel"),
        "slack_configured": bool(doc.get("slack_token_encrypted")),
    }


async def update_github(project_id: str, data: GitHubIntegration):
    db = get_db()
    pid = ObjectId(project_id)
    await _get_or_create_integration(project_id)
    update = {}
    if data.github_token:
        update["github_token_encrypted"] = encrypt(data.github_token.strip())
    if data.github_repo:
        update["github_repo"] = data.github_repo.strip()
    if update:
        await db.integrations.update_one({"project_id": pid}, {"$set": update})
    return await get_integration(project_id)


async def update_jira(project_id: str, data: JiraIntegration):
    db = get_db()
    pid = ObjectId(project_id)
    await _get_or_create_integration(project_id)
    update = {}
    if data.jira_token:
        update["jira_token_encrypted"] = encrypt(data.jira_token.strip())
    if data.jira_url:
        update["jira_url"] = data.jira_url.strip()
    if data.jira_email:
        update["jira_email"] = data.jira_email.strip()
    if data.jira_project:
        update["jira_project"] = data.jira_project.strip()
    if update:
        await db.integrations.update_one({"project_id": pid}, {"$set": update})
    return await get_integration(project_id)


async def update_slack(project_id: str, data: SlackIntegration):
    db = get_db()
    pid = ObjectId(project_id)
    await _get_or_create_integration(project_id)
    update = {}
    if data.slack_token:
        update["slack_token_encrypted"] = encrypt(data.slack_token.strip())
    if data.slack_channel:
        update["slack_channel"] = data.slack_channel.strip()
    if update:
        await db.integrations.update_one({"project_id": pid}, {"$set": update})
    return await get_integration(project_id)


async def get_decrypted_integration(project_id: str) -> dict:
    """Internal use only — returns decrypted secrets for indexing."""
    db = get_db()
    pid = ObjectId(project_id)
    doc = await db.integrations.find_one({"project_id": pid})
    if not doc:
        return {}
    return {
        "github_token": decrypt(doc.get("github_token_encrypted", "")),
        "github_repo": doc.get("github_repo"),
        "jira_url": doc.get("jira_url"),
        "jira_email": doc.get("jira_email"),
        "jira_token": decrypt(doc.get("jira_token_encrypted", "")),
        "jira_project": doc.get("jira_project"),
        "slack_token": decrypt(doc.get("slack_token_encrypted", "")),
        "slack_channel": doc.get("slack_channel"),
    }


async def save_llm_config(project_id: str, data: LLMConfigCreate):
    db = get_db()
    pid = ObjectId(project_id)
    existing = await db.llm_configurations.find_one({"project_id": pid})

    if data.api_key:
        api_key_encrypted = encrypt(data.api_key)
        api_key = data.api_key
    elif existing:
        api_key_encrypted = existing.get("api_key_encrypted", "")
        api_key = decrypt(api_key_encrypted)
    else:
        api_key_encrypted = ""
        api_key = ""

    provider = data.provider
    model = data.model

    if api_key:
        key_strip = api_key.strip()
        if key_strip.startswith("AIzaSy") or key_strip.startswith("AQ."):
            provider = "google"
            if not model or "gemini" not in model.lower() or "gpt" in model.lower() or "claude" in model.lower() or "llama" in model.lower():
                model = "models/gemini-2.5-flash"
        elif key_strip.startswith("sk-ant-"):
            provider = "anthropic"
            if not model or "claude" not in model.lower():
                model = "claude-3-5-sonnet-20240620"
        elif key_strip.startswith("gsk_"):
            provider = "groq"
            if not model or "llama" not in model.lower():
                model = "llama3-8b-8192"
        elif key_strip.startswith("sk-") and not key_strip.startswith("sk-ant-"):
            provider = "openai"
            if not model or "gpt" not in model.lower():
                model = "gpt-4o-mini"

    doc = {
        "project_id": pid,
        "provider": provider,
        "api_key_encrypted": api_key_encrypted,
        "model": model,
        "base_url": data.base_url,
    }
    await db.llm_configurations.update_one(
        {"project_id": pid}, {"$set": doc}, upsert=True
    )

    has_key = bool(api_key_encrypted)
    is_ollama = data.provider == "ollama"

    return {
        "project_id": project_id,
        "provider": data.provider,
        "model": data.model,
        "base_url": data.base_url,
        "configured": has_key or is_ollama,
    }


async def get_llm_config(project_id: str) -> dict:
    db = get_db()
    pid = ObjectId(project_id)
    doc = await db.llm_configurations.find_one({"project_id": pid})
    if not doc:
        return {"project_id": project_id, "configured": False}

    has_key = bool(doc.get("api_key_encrypted"))
    is_ollama = doc.get("provider") == "ollama"

    return {
        "project_id": project_id,
        "provider": doc.get("provider"),
        "model": doc.get("model"),
        "base_url": doc.get("base_url"),
        "configured": has_key or is_ollama,
    }


async def get_decrypted_llm_config(project_id: str) -> dict:
    """Internal use only."""
    db = get_db()
    pid = ObjectId(project_id)
    doc = await db.llm_configurations.find_one({"project_id": pid})
    if not doc:
        return {}
    return {
        "provider": doc.get("provider"),
        "api_key": decrypt(doc.get("api_key_encrypted", "")),
        "model": doc.get("model"),
        "base_url": doc.get("base_url"),
    }
