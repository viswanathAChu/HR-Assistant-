from fastapi import FastAPI
from pydantic import BaseModel

from app.config import APP_NAME, APP_VERSION
from app.agent.service import generate_response
from document_router import router as documents_router
from app.employee.routes import router as employee_router
from app.leave.routes import router as leave_router

# Initialize FastAPI
app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="AI-powered HR Assistant API"
)


# Request schema
class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


# Root endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to HR Assistant",
        "status": "Running"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "online"
    }


@app.post("/chat")
def chat(request: ChatRequest):
    response, conversation_id = generate_response(
        request.message,
        conversation_id=request.conversation_id,
    )

    return {
        "user_message": request.message,
        "response": response,
        "conversation_id": conversation_id,
    }


app.include_router(documents_router)
app.include_router(employee_router)
app.include_router(leave_router)
