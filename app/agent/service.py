"""Calls the configured Microsoft Foundry HR agent."""

from functools import lru_cache

from azure.ai.projects import AIProjectClient
from azure.identity import AzureCliCredential
from fastapi import HTTPException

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
            credential=AzureCliCredential(),
            allow_preview=True,
        )
        # Use the existing agent endpoint so Foundry applies its saved
        # instructions and File Search tools.
        return project.get_openai_client(agent_name=FOUNDRY_AGENT_NAME)
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Could not initialize the Foundry client: {error}",
        ) from error


def generate_response(
    message: str, conversation_id: str | None = None
) -> tuple[str, str | None]:
    """Return one answer from the configured Foundry agent."""
    agent_openai = _foundry_client()
    try:
        # Send only the prompt; the named-agent endpoint applies the saved
        # instructions and tools configured on the Foundry agent.
        response = agent_openai.responses.create(input=message.strip())
        answer = response.output_text
        if not answer or not answer.strip():
            raise HTTPException(
                status_code=502,
                detail=(
                    "The Foundry agent returned no answer. Confirm that the agent is "
                    "available and its File Search vector store has finished indexing."
                ),
            )
        return answer, None
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Foundry agent request failed: {error}") from error
