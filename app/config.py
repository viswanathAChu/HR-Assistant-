import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "HR Assistant"

APP_VERSION = "1.0.0"

DEBUG = True

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")

# Foundry project and existing agent. Accept the endpoint name already present
# in this project's .env and the alias used by the document router.
AZURE_AI_PROJECT_ENDPOINT = (
    os.getenv("AZURE_AI_PROJECT_ENDPOINT") or os.getenv("FOUNDRY_PROJECT_ENDPOINT")
)
FOUNDRY_PROJECT_ENDPOINT = AZURE_AI_PROJECT_ENDPOINT
FOUNDRY_AGENT_NAME = os.getenv("FOUNDRY_AGENT_NAME")
FOUNDRY_VECTOR_STORE_ID = os.getenv("FOUNDRY_VECTOR_STORE_ID")
