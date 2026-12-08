
import io
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FileSearchTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential
from fastapi import APIRouter, File, HTTPException, UploadFile

router = APIRouter(prefix="/documents", tags=["documents"])

ENDPOINT = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
MODEL = os.getenv("FOUNDRY_MODEL_DEPLOYMENT", "gpt-4o")
AGENT_NAME = os.getenv("FOUNDRY_AGENT_NAME", "hr-assistant")

INSTRUCTIONS = (
    "You are an HR assistant for a bank. Answer using the uploaded HR and "
    "employee work documents, and mention the document name you used. "
    "If the answer is not in the documents, say so instead of guessing."
)

ALLOWED_EXT = {".pdf", ".txt", ".docx", ".md"}
MAX_MB = 25

# Local record of what was uploaded (use a database in production)
STATE_FILE = Path("data/foundry_state.json")
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
_lock = threading.Lock()

_project = None
_openai = None


# ----------------------------------
# State helpers
# ----------------------------------

def _load() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"vector_store_id": None, "agent_ready": False, "documents": []}


def _save(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


# ----------------------------------
# Foundry clients
# ----------------------------------

def clients():
    global _project, _openai
    if _project is None:
        if not ENDPOINT:
            raise HTTPException(500, "FOUNDRY_PROJECT_ENDPOINT is not set.")
        _project = AIProjectClient(endpoint=ENDPOINT, credential=DefaultAzureCredential())
        _openai = _project.get_openai_client()
    return _project, _openai


def ensure_agent(state: dict) -> str:
    """Create the vector store + agent (with file search) the first time."""
    project, openai = clients()

    if not state.get("vector_store_id"):
        vs = openai.vector_stores.create(name="hr-employee-documents")
        state["vector_store_id"] = vs.id
        _save(state)

    if not state.get("agent_ready"):
        project.agents.create_version(
            agent_name=AGENT_NAME,
            definition=PromptAgentDefinition(
                model=MODEL,
                instructions=INSTRUCTIONS,
                tools=[FileSearchTool(vector_store_ids=[state["vector_store_id"]])],
            ),
        )
        state["agent_ready"] = True
        _save(state)

    return state["vector_store_id"]


# ----------------------------------
# Endpoints
# ----------------------------------

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type {ext}. Use PDF, TXT, DOCX or MD.")

    content = await file.read()
    if not content:
        raise HTTPException(400, "The file is empty.")
    if len(content) > MAX_MB * 1024 * 1024:
        raise HTTPException(400, f"File is larger than {MAX_MB} MB.")

    with _lock:
        state = _load()
        try:
            vs_id = ensure_agent(state)
            _, openai = clients()

            # 1) upload file to Foundry
            uploaded = openai.files.create(
                file=(file.filename, io.BytesIO(content)),
                purpose="assistants",
            )

            # 2) add to the agent's vector store and wait until indexed
            vs_file = openai.vector_stores.files.create_and_poll(
                vector_store_id=vs_id,
                file_id=uploaded.id,
            )
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(502, f"Foundry upload failed: {exc}")

        if vs_file.status != "completed":
            err = getattr(vs_file, "last_error", None)
            raise HTTPException(
                422,
                f"Foundry could not index {file.filename}: {err or vs_file.status}. "
                "Scanned PDFs without selectable text are not supported.",
            )

        record = {
            "id": uuid.uuid4().hex,
            "filename": file.filename,
            "size_kb": round(len(content) / 1024, 1),
            "foundry_file_id": uploaded.id,
            "status": vs_file.status,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }
        state["documents"].append(record)
        _save(state)

    return {**record, "chunks_added": None, "agent": AGENT_NAME}


@router.get("")
def list_documents():
    docs = _load()["documents"]
    return sorted(docs, key=lambda d: d["uploaded_at"], reverse=True)


@router.delete("/{doc_id}")
def delete_document(doc_id: str):
    with _lock:
        state = _load()
        doc = next((d for d in state["documents"] if d["id"] == doc_id), None)
        if not doc:
            raise HTTPException(404, "Document not found.")
        try:
            _, openai = clients()
            openai.vector_stores.files.delete(
                vector_store_id=state["vector_store_id"], file_id=doc["foundry_file_id"]
            )
            openai.files.delete(doc["foundry_file_id"])
        except Exception as exc:
            raise HTTPException(502, f"Foundry delete failed: {exc}")

        state["documents"] = [d for d in state["documents"] if d["id"] != doc_id]
        _save(state)
    return {"deleted": doc_id}


# ----------------------------------
# Chat with the agent (call this from your /chat endpoint)
# ----------------------------------

def ask_agent(message: str) -> str:
    state = _load()
    ensure_agent(state)
    _, openai = clients()
    response = openai.responses.create(
        input=message,
        extra_body={"agent": {"name": AGENT_NAME, "type": "agent_reference"}},
    )
    return response.output_text