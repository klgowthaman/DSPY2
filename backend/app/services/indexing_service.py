import asyncio
from datetime import datetime
from bson import ObjectId
from app.database import get_db
from app.services.integration_service import get_decrypted_integration
from app.integrations.github_client import fetch_github_data
from app.integrations.jira_client import fetch_jira_data
from app.integrations.slack_client import fetch_slack_data
from app.utils.text_extraction import extract_text
from app.vectorstore.chroma_client import upsert_documents, clear_collection

indexing_status: dict[str, dict] = {}  # project_id -> {status, message}


async def start_indexing(project_id: str):
    """Main indexing pipeline — runs in background."""
    global indexing_status
    indexing_status[project_id] = {"status": "running", "message": "Starting..."}
    db = get_db()
    pid = ObjectId(project_id)

    try:
        creds = await get_decrypted_integration(project_id)
        all_items = []

        # 1. GitHub
        indexing_status[project_id]["message"] = "Fetching GitHub data..."
        if creds.get("github_token") and creds.get("github_repo"):
            gh_items = await asyncio.get_event_loop().run_in_executor(
                None,
                fetch_github_data,
                creds["github_token"].strip(),
                creds["github_repo"].strip(),
            )
            all_items.extend(gh_items)
            print(f"GitHub: {len(gh_items)} items")

        # 2. Jira
        indexing_status[project_id]["message"] = "Fetching Jira data..."
        if creds.get("jira_url") and creds.get("jira_token"):
            jira_items = await asyncio.get_event_loop().run_in_executor(
                None,
                fetch_jira_data,
                creds["jira_url"].strip(),
                creds["jira_email"].strip() if creds.get("jira_email") else "",
                creds["jira_token"].strip(),
                creds["jira_project"].strip() if creds.get("jira_project") else "",
            )
            all_items.extend(jira_items)
            print(f"Jira: {len(jira_items)} items")

        # 3. Slack
        indexing_status[project_id]["message"] = "Fetching Slack data..."
        if creds.get("slack_token") and creds.get("slack_channel"):
            slack_items = await asyncio.get_event_loop().run_in_executor(
                None,
                fetch_slack_data,
                creds["slack_token"].strip(),
                creds["slack_channel"].strip(),
            )
            all_items.extend(slack_items)
            print(f"Slack: {len(slack_items)} items")

        # 4. Runbooks
        indexing_status[project_id]["message"] = "Extracting runbooks..."
        docs = await db.documents.find({"project_id": pid}).to_list(None)
        for doc in docs:
            try:
                text = await asyncio.get_event_loop().run_in_executor(
                    None, extract_text, doc["storage_path"], doc["filename"]
                )
                if text.strip():
                    all_items.append({
                        "source": doc["filename"],
                        "source_type": "document",
                        "source_url": "",
                        "content": text,
                    })
            except Exception as e:
                print(f"Runbook extraction error ({doc['filename']}): {e}")

        # Chunk long items (e.g. source files and large documents)
        chunked_items = []
        for item in all_items:
            content = item["content"]
            source = item["source"]
            source_type = item["source_type"]
            source_url = item.get("source_url", "")
            
            if len(content) <= 2000:
                chunked_items.append(item)
            else:
                chunk_size = 1800
                overlap = 200
                start = 0
                part = 1
                while start < len(content):
                    end = start + chunk_size
                    chunk_text = content[start:end]
                    chunked_items.append({
                        "source": f"{source} (Part {part})",
                        "source_type": source_type,
                        "source_url": source_url,
                        "content": chunk_text
                    })
                    start += chunk_size - overlap
                    part += 1
        all_items = chunked_items

        # 5. Store raw content in MongoDB knowledge_base
        indexing_status[project_id]["message"] = "Storing in knowledge base..."
        await db.knowledge_base.delete_many({"project_id": pid})
        if all_items:
            kb_docs = [
                {
                    "project_id": pid,
                    "source": item["source"],
                    "source_type": item["source_type"],
                    "content": item["content"],
                    "source_url": item.get("source_url", ""),
                    "created_at": datetime.utcnow(),
                }
                for item in all_items
            ]
            result = await db.knowledge_base.insert_many(kb_docs)
            inserted_ids = [str(oid) for oid in result.inserted_ids]
        else:
            inserted_ids = []

        # 6. Embed and store in ChromaDB
        indexing_status[project_id]["message"] = "Generating embeddings..."
        await asyncio.get_event_loop().run_in_executor(
            None, clear_collection, project_id
        )
        chroma_docs = [
            {
                "id": inserted_ids[i],
                "content": all_items[i]["content"][:2000],  # truncate for embedding
                "source": all_items[i]["source"],
                "source_type": all_items[i]["source_type"],
                "source_url": all_items[i].get("source_url", ""),
            }
            for i in range(len(all_items))
        ]
        if chroma_docs:
            await asyncio.get_event_loop().run_in_executor(
                None, upsert_documents, project_id, chroma_docs
            )

        # 7. Update project last_indexed
        await db.projects.update_one(
            {"_id": pid}, {"$set": {"last_indexed": datetime.utcnow()}}
        )

        indexing_status[project_id] = {
            "status": "completed",
            "message": f"Indexed {len(all_items)} items successfully.",
            "item_count": len(all_items),
            "last_indexed": datetime.utcnow().isoformat(),
        }
        print(f"✅ Indexing complete for project {project_id}: {len(all_items)} items")

    except Exception as e:
        indexing_status[project_id] = {
            "status": "error",
            "message": str(e),
        }
        print(f"❌ Indexing error for project {project_id}: {e}")
