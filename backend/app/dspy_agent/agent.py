import dspy
import dsp
from openai import RateLimitError
from app.dspy_agent.signatures import AnswerWithCitations, RetrieveContext
from app.vectorstore.chroma_client import query_collection
from app.services.integration_service import get_decrypted_llm_config
from fastapi import HTTPException

# Monkey-patch DSPy to fail-fast on quota/billing errors to prevent blocking the async worker
_orig_basic_request = dsp.modules.gpt3.GPT3.basic_request

def _custom_basic_request(self, prompt, **kwargs):
    try:
        return _orig_basic_request(self, prompt, **kwargs)
    except RateLimitError as e:
        err_str = str(e).lower()
        if "quota" in err_str or "billing" in err_str or "insufficient_quota" in err_str:
            raise ValueError(f"LLM Quota Exceeded: {e}") from e
        raise

dsp.modules.gpt3.GPT3.basic_request = _custom_basic_request


def _build_lm(llm_config: dict):
    """Build the correct DSPy LM object for DSPy 2.4.9."""
    provider = llm_config.get("provider", "openai").lower()
    api_key = llm_config.get("api_key", "")
    model = llm_config.get("model", "gpt-4o-mini")
    base_url = llm_config.get("base_url")

    # Determine model type (chat by default for modern models, text for legacy instruct models)
    model_type = "text" if "instruct" in model.lower() else "chat"

    if provider == "openai":
        return dspy.OpenAI(model=model, api_key=api_key, model_type=model_type)
    elif provider == "google" or provider == "gemini":
        # Google AI Studio API key (starts with AIzaSy or AQ.)
        # Fallback if user kept an openai model name, empty model, etc.
        if not model or "gpt" in model.lower() or "claude" in model.lower() or "llama" in model.lower():
            model = "models/gemini-2.5-flash"
        elif not model.startswith("models/"):
            model = f"models/{model}"
        return dspy.Google(model=model, api_key=api_key)
    elif provider == "anthropic":
        # DSPy 2.4.9 uses OpenAI-compatible wrapper for Anthropic via api_provider
        return dspy.OpenAI(
            model=model,
            api_key=api_key,
            api_provider="anthropic",
            model_type=model_type,
        )
    elif provider == "groq":
        return dspy.OpenAI(
            model=model,
            api_key=api_key,
            api_base="https://api.groq.com/openai/v1/",
            model_type=model_type,
        )
    elif provider == "ollama":
        url = base_url or "http://localhost:11434"
        return dspy.OllamaLocal(model=model, base_url=url)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


class InstitutionalMemoryAgent:
    def __init__(self, project_id: str, llm_config: dict):
        self.project_id = project_id
        self.lm = _build_lm(llm_config)

    def _retrieve(self, query: str) -> str:
        results = query_collection(self.project_id, query, n_results=8)
        
        parts = []
        if results:
            for i, r in enumerate(results, 1):
                parts.append(
                    f"[Source {i}] {r['source']} ({r['source_type']})\n"
                    f"URL: {r.get('source_url', 'N/A')}\n"
                    f"Content: {r['content']}\n"
                )
        
        # Chronological Git Commit Hybrid Search
        query_lower = query.lower()
        git_keywords = ["commit", "git", "history", "log", "who wrote", "who did", "author", "change", "added", "created", "modified", "push", "version", "release"]
        if any(kw in query_lower for kw in git_keywords):
            from app.config import get_settings
            import pymongo
            from bson import ObjectId
            
            try:
                settings = get_settings()
                client = pymongo.MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=2000)
                db = client[settings.DB_NAME]
                # Commits are inserted latest-first, so the first 25 docs returned are the newest commits.
                commits_cursor = db.knowledge_base.find({
                    "project_id": ObjectId(self.project_id),
                    "source_type": "github",
                    "source": {"$regex": "^Commit "}
                }).limit(25)
                commits = list(commits_cursor)
                if commits:
                    parts.append("\n=== RECENT GITHUB COMMIT LOG (CHRONOLOGICAL, NEWEST FIRST) ===")
                    for idx, c in enumerate(commits, 1):
                        parts.append(
                            f"Commit #{idx}: {c['source']}\n"
                            f"Content: {c['content']}\n"
                        )
                    parts.append("==============================================================")
            except Exception as db_err:
                print(f"Error fetching commits for context: {db_err}")
                
        if not parts:
            return "No relevant context found in the knowledge base. The project may not have been indexed yet."
            
        return "\n\n".join(parts)

    def query(self, question: str) -> dict:
        with dspy.settings.context(lm=self.lm):
            # Step 1: Generate optimised search query
            retriever = dspy.Predict(RetrieveContext)
            retrieve_result = retriever(question=question)
            search_query = retrieve_result.search_query or question

            # Step 2: Retrieve relevant context from ChromaDB
            context = self._retrieve(search_query)

            # Step 3: Generate answer with citations and confidence
            answerer = dspy.Predict(AnswerWithCitations)
            result = answerer(context=context, question=question)

            # Parse confidence (0–100 → 0.0–1.0)
            confidence_raw = (result.confidence or "50").strip().replace("%", "")
            try:
                confidence = float(confidence_raw) / 100.0
                confidence = max(0.0, min(1.0, confidence))
            except (ValueError, TypeError):
                confidence = 0.5

            # Build citation list from retrieved results
            citations_raw = result.citations or ""
            cited_sources = {c.strip().lower() for c in citations_raw.split(",") if c.strip()}
            retrieved = query_collection(self.project_id, search_query, n_results=8)
            citation_list = []
            for r in retrieved:
                is_cited = any(cs in r["source"].lower() for cs in cited_sources)
                if is_cited or r["score"] > 0.4:
                    citation_list.append({
                        "source": r["source"],
                        "source_type": r["source_type"],
                        "source_url": r.get("source_url", ""),
                        "excerpt": r["content"][:200],
                    })

            return {
                "answer": result.answer,
                "citations": citation_list[:5],
                "confidence": confidence,
            }


async def run_query(project_id: str, question: str) -> dict:
    """Load per-project LLM config and run the DSPy agent."""
    llm_config = await get_decrypted_llm_config(project_id)
    if not llm_config:
        raise HTTPException(
            status_code=400,
            detail="No LLM configured for this project. Go to Project Details → LLM Settings to configure one.",
        )
    import asyncio
    agent = InstitutionalMemoryAgent(project_id=project_id, llm_config=llm_config)
    result = await asyncio.get_event_loop().run_in_executor(None, agent.query, question)
    return result
