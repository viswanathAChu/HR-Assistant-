"""Calls the configured Microsoft Foundry HR agent."""

from functools import lru_cache

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from fastapi import HTTPException

from app.agent.instructions import HR_AGENT_INSTRUCTIONS
from app.config import AZURE_AI_PROJECT_ENDPOINT, FOUNDRY_AGENT_NAME


@lru_cache(maxsize=1)
def _foundry_client():
    if not AZURE_AI_PROJECT_ENDPOINT:
        raise HTTPException(
            status_code=503,
            detail="Set AZURE_AI_PROJECT_ENDPOINT in the project .env file.",
        )
    if not FOUNDRY_AGENT_NAME:
        raise HTTPException(
            status_code=503,
            detail="Set FOUNDRY_AGENT_NAME to the existing Foundry agent's name.",
        )

    try:
        project = AIProjectClient(
            endpoint=AZURE_AI_PROJECT_ENDPOINT,
            credential=DefaultAzureCredential(),
            allow_preview=True,
        )
        return project.get_openai_client()
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Could not initialize the Foundry client: {error}",
        ) from error


def generate_response(message: str, conversation_id: str | None = None) -> tuple[str, str]:
    """Return the Foundry agent's answer and conversation ID for follow-ups."""
    openai = _foundry_client()
    try:
        if not conversation_id:
            conversation_id = openai.conversations.create().id

        response = openai.responses.create(
            conversation=conversation_id,
            input=message.strip(),
            instructions=HR_AGENT_INSTRUCTIONS,
            extra_body={
                "agent_reference": {
                    "name": FOUNDRY_AGENT_NAME,
                    "type": "agent_reference",
                }
            },
        )
        answer = response.output_text
        if not answer or not answer.strip():
            raise HTTPException(
                status_code=502,
                detail=(
                    "The Foundry agent returned no answer. Confirm that the agent is "
                    "available and its File Search vector store has finished indexing."
                ),
            )
        return answer, conversation_id
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Foundry agent request failed: {error}") from error
