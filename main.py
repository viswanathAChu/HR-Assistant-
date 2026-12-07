from fastapi import FastAPI
from pydantic import BaseModel

from app.config import APP_NAME, APP_VERSION

# Initialize FastAPI
app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="AI-powered HR Assistant API"
)


# Request schema
class ChatRequest(BaseModel):
    message: str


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
        "status": "healthy"
    }


# Chat endpoint
from app.agent.service import generate_response


@app.post("/chat")
def chat(request: ChatRequest):

    response = generate_response(request.message)

    return {
        "user_message": request.message,
        "response": response
    }