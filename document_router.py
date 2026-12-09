"""Document endpoints for the configured Foundry agent's File Search store."""

import io
import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import (
    FOUNDRY_AGENT_NAME,
    FOUNDRY_PROJECT_ENDPOINT,
    FOUNDRY_VECTOR_STORE_ID,
)

router = APIRouter(prefix="/documents", tags=["documents"])

ENDPOINT = FOUNDRY_PROJECT_ENDPOINT
AGENT_NAME = FOUNDRY_AGENT_NAME
ALLOWED_EXT = {".pdf", ".txt", ".docx", ".md"}
MAX_MB = 25

STATE_FILE = Path(__file__).resolve().parent / "data" / "foundry_state.json"
_lock = threading.Lock()
_project = None
_openai = None
_resolved_vector_store_id = None


def _load() -> dict:
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(state, dict):
                state.setdefault("vector_store_id", None)
                state.setdefault("documents", [])
                return state
        except json.JSONDecodeError as error:
            raise HTTPException(500, f"Could not read {STATE_FILE.name}: {error}") from error
    return {"vector_store_id": None, "documents": []}


def _save(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def clients():
    global _project, _openai
    if _project is None:
        if not ENDPOINT:
            raise HTTPException(503, "Set AZURE_AI_PROJECT_ENDPOINT in the project .env file.")
        try:
            _project = AIProjectClient(
                endpoint=ENDPOINT,
                credential=DefaultAzureCredential(),
                allow_preview=True,
            )
            _openai = _project.get_openai_client()
        except Exception as error:
            raise HTTPException(503, f"Could not initialize the Foundry client: {error}") from error
    return _project, _openai


def _mapping(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    for method_name in ("as_dict", "to_dict", "model_dump"):
        method = getattr(value, method_name, None)
        if callable(method):
            try:
                result = method()
                if isinstance(result, dict):
                    return result
            except Exception:
                pass
    return {}


def _field(value: Any, name: str, default=None):
    mapped = _mapping(value)
    if name in mapped:
        return mapped[name]
    getter = getattr(value, "get", None)
    if callable(getter):
        try:
            result = getter(name)
            if result is not None:
                return result
        except Exception:
            pass
    return getattr(value, name, default)


def _vector_store_from_agent(project) -> str | None:
    """Find a File Search vector store attached to the newest agent version."""
    if not AGENT_NAME:
        raise HTTPException(503, "Set FOUNDRY_AGENT_NAME to the existing Foundry agent's name.")

    versions = project.agents.list_versions(
        agent_name=AGENT_NAME,
        limit=100,
        order="desc",
    )
    for version in versions:
        definition = _field(version, "definition")
        for tool in _field(definition, "tools", []) or []:
            if _field(tool, "type") != "file_search":
                continue
            ids = _field(tool, "vector_store_ids")
            if not ids:
                ids = _field(_field(tool, "file_search"), "vector_store_ids")
            if ids:
                return ids[0]

        resources = _field(definition, "tool_resources")
        file_search = _field(resources, "file_search")
        ids = _field(file_search, "vector_store_ids")
        if ids:
            return ids[0]
    return None


def ensure_agent(state: dict) -> str:
    """Resolve, but never replace, the store attached to the configured agent."""
    global _resolved_vector_store_id

    if FOUNDRY_VECTOR_STORE_ID:
        store_id = FOUNDRY_VECTOR_STORE_ID
    elif _resolved_vector_store_id:
        store_id = _resolved_vector_store_id
    else:
        project, _ = clients()
        try:
            store_id = _vector_store_from_agent(project)
        except HTTPException:
            raise
        except Exception as error:
            # Use an earlier saved ID only if the agent listing API is unavailable.
            store_id = state.get("vector_store_id")
            if not store_id:
                raise HTTPException(
                    502,
                    f"Could not inspect the Foundry agent's File Search store: {error}",
                ) from error

        if not store_id:
            store_id = state.get("vector_store_id")
        if not store_id:
            raise HTTPException(
                503,
                "The configured Foundry agent has no File Search vector store. "
                "Set FOUNDRY_VECTOR_STORE_ID to the store already connected to the agent.",
            )
        _resolved_vector_store_id = store_id

    state["vector_store_id"] = store_id
    state.setdefault("documents", [])
    return store_id


def _iso_timestamp(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    return str(value)


@router.post("/upload")
def upload_document(file: UploadFile = File(...)):
    filename = Path((file.filename or "").replace("\\", "/")).name
    ext = Path(filename).suffix.lower()
    if not filename:
        raise HTTPException(400, "The uploaded file has no filename.")
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type {ext}. Use PDF, TXT, DOCX or MD.")

    content = file.file.read()
    if not content:
        raise HTTPException(400, "The file is empty.")
    if len(content) > MAX_MB * 1024 * 1024:
        raise HTTPException(400, f"File is larger than {MAX_MB} MB.")

    with _lock:
        state = _load()
        try:
            vs_id = ensure_agent(state)
            _, openai = clients()

            uploaded = openai.files.create(
                file=(filename, io.BytesIO(content), file.content_type or "application/octet-stream"),
                purpose="assistants",
            )
            vs_file = openai.vector_stores.files.create_and_poll(
                vector_store_id=vs_id,
                file_id=uploaded.id,
            )
        except HTTPException:
            raise
        except Exception as error:
            raise HTTPException(502, f"Foundry upload failed: {error}") from error

        if vs_file.status != "completed":
            error = getattr(vs_file, "last_error", None)
            raise HTTPException(
                422,
                f"Foundry could not index {filename}: {error or vs_file.status}. "
                "Scanned PDFs without selectable text are not supported.",
            )

        record = {
            "id": uuid.uuid4().hex,
            "filename": filename,
            "size_kb": round(len(content) / 1024, 1),
            "foundry_file_id": uploaded.id,
            "status": vs_file.status,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }
        state["documents"].append(record)
        state["vector_store_id"] = vs_id
        _save(state)

    return {**record, "id": uploaded.id, "chunks_added": None, "agent": AGENT_NAME}


@router.get("")
def list_documents():
    with _lock:
        state = _load()
        try:
            vs_id = ensure_agent(state)
            _, openai = clients()
            local_records = {
                doc.get("foundry_file_id"): doc
                for doc in state.get("documents", [])
                if doc.get("foundry_file_id")
            }

            documents = []
            for entry in openai.vector_stores.files.list(vector_store_id=vs_id):
                file_id = _field(entry, "file_id") or _field(entry, "id")
                if not file_id:
                    continue

                local = local_records.get(file_id, {})
                try:
                    file_info = openai.files.retrieve(file_id)
                except Exception:
                    file_info = None

                raw_size = _field(file_info, "bytes", 0) if file_info else 0
                created_at = _field(file_info, "created_at") if file_info else None
                if created_at is None:
                    created_at = local.get("uploaded_at", "")
                documents.append(
                    {
                        "id": file_id,
                        "filename": (
                            (_field(file_info, "filename") if file_info else None)
                            or local.get("filename")
                            or file_id
                        ),
                        "size_kb": round(raw_size / 1024, 1)
                        if raw_size
                        else local.get("size_kb", 0),
                        "status": _field(entry, "status", local.get("status", "unknown")),
                        "uploaded_at": _iso_timestamp(created_at),
                    }
                )
            return sorted(documents, key=lambda doc: doc["uploaded_at"], reverse=True)
        except HTTPException:
            raise
        except Exception as error:
            raise HTTPException(502, f"Foundry document listing failed: {error}") from error


@router.delete("/{doc_id}")
def delete_document(doc_id: str):
    with _lock:
        state = _load()
        local_record = next(
            (
                doc
                for doc in state.get("documents", [])
                if doc.get("id") == doc_id or doc.get("foundry_file_id") == doc_id
            ),
            None,
        )
        file_id = local_record.get("foundry_file_id") if local_record else doc_id

        try:
            state["vector_store_id"] = ensure_agent(state)
            _, openai = clients()
            openai.vector_stores.files.delete(
                vector_store_id=state["vector_store_id"],
                file_id=file_id,
            )
        except HTTPException:
            raise
        except Exception as error:
            raise HTTPException(502, f"Foundry document removal failed: {error}") from error

        state["documents"] = [
            doc
            for doc in state.get("documents", [])
            if doc.get("id") != doc_id and doc.get("foundry_file_id") != file_id
        ]
        _save(state)
    return {"deleted": file_id}


def ask_agent(message: str, conversation_id: str | None = None) -> tuple[str, str]:
    """Compatibility helper that uses the same agent path as the chat endpoint."""
    from app.agent.service import generate_response

    return generate_response(message, conversation_id)
