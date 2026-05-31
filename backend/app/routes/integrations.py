from fastapi import APIRouter, Depends
from app.auth.jwt import get_current_user
from app.services.project_service import get_project
from app.services.integration_service import (
    get_integration, update_github, update_jira, update_slack,
    save_llm_config, get_llm_config,
)
from app.schemas.integration import (
    GitHubIntegration, JiraIntegration, SlackIntegration, IntegrationResponse
)
from app.schemas.llm_config import LLMConfigCreate, LLMConfigResponse

router = APIRouter(prefix="/projects/{project_id}", tags=["integrations"])


async def _verify_ownership(project_id: str, current_user: dict):
    await get_project(project_id, current_user["user_id"])


@router.get("/integrations", response_model=IntegrationResponse)
async def get_integrations(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    await _verify_ownership(project_id, current_user)
    return await get_integration(project_id)


@router.put("/integrations/github", response_model=IntegrationResponse)
async def update_github_integration(
    project_id: str,
    data: GitHubIntegration,
    current_user: dict = Depends(get_current_user),
):
    await _verify_ownership(project_id, current_user)
    return await update_github(project_id, data)


@router.put("/integrations/jira", response_model=IntegrationResponse)
async def update_jira_integration(
    project_id: str,
    data: JiraIntegration,
    current_user: dict = Depends(get_current_user),
):
    await _verify_ownership(project_id, current_user)
    return await update_jira(project_id, data)


@router.put("/integrations/slack", response_model=IntegrationResponse)
async def update_slack_integration(
    project_id: str,
    data: SlackIntegration,
    current_user: dict = Depends(get_current_user),
):
    await _verify_ownership(project_id, current_user)
    return await update_slack(project_id, data)


@router.get("/llm", response_model=LLMConfigResponse)
async def get_llm_configuration(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    await _verify_ownership(project_id, current_user)
    return await get_llm_config(project_id)


@router.put("/llm", response_model=LLMConfigResponse)
async def save_llm_configuration(
    project_id: str,
    data: LLMConfigCreate,
    current_user: dict = Depends(get_current_user),
):
    await _verify_ownership(project_id, current_user)
    return await save_llm_config(project_id, data)
