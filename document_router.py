"""Document routes for the Foundry agent's File Search vector store."""

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import (
    AZURE_AI_PROJECT_ENDPOINT,
    FOUNDRY_AGENT_NAME,
    FOUNDRY_VECTOR_STORE_ID,
)

router = APIRouter()

ALLOWED_EXTENSIONS = {".docx", ".md", ".pdf", ".txt"}
MAX_UPLOAD_BYTES = 512 * 1024 * 1024


def _field(value: Any, name: str, default: Any = None) -> Any:
    """Read a field from either an SDK model or a plain mapping."""
    if isinstance(value, dict):
        return value.get(name, default)
    return getattr(value, name, default)


@lru_cache(maxsize=1)
def _project_client() -> AIProjectClient:
    if not AZURE_AI_PROJECT_ENDPOINT:
        raise HTTPException(
            status_code=503,
            detail="Set AZURE_AI_PROJECT_ENDPOINT in the project .env file.",
        )
    try:
        return AIProjectClient(
            endpoint=AZURE_AI_PROJECT_ENDPOINT,
            credential=DefaultAzureCredential(),
            allow_preview=True,
        )
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Could not initialize the Foundry project client: {error}",
        ) from error


@lru_cache(maxsize=1)
def _vector_store_id() -> str:
    """Use the configured store or discover the store on the agent's latest version."""
    if FOUNDRY_VECTOR_STORE_ID:
        return FOUNDRY_VECTOR_STORE_ID
    if not FOUNDRY_AGENT_NAME:
        raise HTTPException(
            status_code=503,
            detail="Set FOUNDRY_AGENT_NAME to the existing Foundry agent's name.",
        )

    try:
        project = _project_client()
        agent = project.agents.get(agent_name=FOUNDRY_AGENT_NAME)
        latest = _field(_field(agent, "versions"), "latest")
        version_id = _field(latest, "version")
        if not version_id:
            raise HTTPException(
                status_code=503,
                detail="Could not find the latest version of the configured Foundry agent.",
            )

        version = project.agents.get_version(
            agent_name=FOUNDRY_AGENT_NAME,
            agent_version=str(version_id),
        )
        definition = _field(version, "definition")
        for tool in _field(definition, "tools", []) or []:
            tool_type = _field(tool, "type")
            if tool_type == "file_search" or getattr(tool_type, "value", None) == "file_search":
                store_ids = _field(tool, "vector_store_ids", []) or []
                if store_ids:
                    return str(store_ids[0])
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Could not find the agent's File Search vector store: {error}",
        ) from error

    raise HTTPException(
        status_code=503,
        detail=(
            "No File Search vector store was found on the configured agent. "
            "Set FOUNDRY_VECTOR_STORE_ID to the store attached to that agent."
        ),
    )


@lru_cache(maxsize=1)
def _openai_client():
    try:
        return _project_client().get_openai_client()
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Could not initialize the Foundry OpenAI client: {error}",
        ) from error


def _uploaded_at(timestamp: Any) -> str:
    if not timestamp:
        return ""
    try:
        return datetime.fromtimestamp(float(timestamp), tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return ""


@router.get("/documents")
def list_documents():
    """List files attached to the vector store used by the configured agent."""
    client = _openai_client()
    store_id = _vector_store_id()
    try:
        attached_files = client.vector_stores.files.list(
            vector_store_id=store_id,
            limit=100,
            order="desc",
        )
        documents = []
        for attached in attached_files:
            file_id = _field(attached, "id")
            try:
                metadata = client.files.retrieve(file_id)
            except Exception:
                metadata = None

            documents.append(
                {
                    "id": file_id,
                    "filename": _field(metadata, "filename", file_id),
                    "status": _field(attached, "status", "unknown"),
                    "size_kb": round(
                        float(
                            _field(metadata, "bytes")
                            or _field(attached, "usage_bytes", 0)
                            or 0
                        )
                        / 1024,
                        1,
                    ),
                    "uploaded_at": _uploaded_at(
                        _field(metadata, "created_at") or _field(attached, "created_at")
                    ),
                }
            )
        return documents
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Could not list files in the Foundry File Search store: {error}",
        ) from error


@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload a document and wait for Foundry File Search to index it."""
    filename = Path(file.filename or "").name
    if not filename or Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Upload a PDF, TXT, DOCX, or MD file.",
        )

    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="The file exceeds the 512 MB limit.")

    try:
        indexed_file = _openai_client().vector_stores.files.upload_and_poll(
            vector_store_id=_vector_store_id(),
            file=(filename, contents, file.content_type or "application/octet-stream"),
            poll_interval_ms=1000,
            max_wait_seconds=270,
        )
        status = _field(indexed_file, "status", "unknown")
        if status != "completed":
            last_error = _field(indexed_file, "last_error")
            message = _field(last_error, "message", "")
            raise HTTPException(
                status_code=502,
                detail=f"Foundry could not index the document: {message or status}",
            )
        return {
            "id": _field(indexed_file, "id"),
            "filename": filename,
            "status": status,
            "size_kb": round(len(contents) / 1024, 1),
            "uploaded_at": _uploaded_at(_field(indexed_file, "created_at")),
        }
    except HTTPException:
        raise
    except TimeoutError as error:
        raise HTTPException(
            status_code=504,
            detail="Foundry is still indexing the document. Refresh the document list shortly.",
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Foundry document upload failed: {error}",
        ) from error
    finally:
        await file.close()


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    """Remove a file from the agent's vector store."""
    try:
        result = _openai_client().vector_stores.files.delete(
            file_id=doc_id,
            vector_store_id=_vector_store_id(),
        )
        if not _field(result, "deleted", False):
            raise HTTPException(status_code=404, detail="Document not found in the agent's store.")
        return {"id": doc_id, "deleted": True}
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Could not remove the document from the Foundry File Search store: {error}",
        ) from error
