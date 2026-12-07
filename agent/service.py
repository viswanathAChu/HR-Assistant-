import os

from dotenv import load_dotenv
from azure.identity import AzureCliCredential
from azure.ai.projects import AIProjectClient

load_dotenv()

# Azure configuration
PROJECT_ENDPOINT = os.getenv("AZURE_AI_PROJECT_ENDPOINT")
AGENT_NAME = os.getenv("FOUNDRY_AGENT_NAME")


# Authenticate with Azure
credential = AzureCliCredential()

# Connect to Azure AI Foundry
project = AIProjectClient(
    endpoint=PROJECT_ENDPOINT,
    credential=credential,
    allow_preview=True
)

# Connect to existing HR agent
openai = project.get_openai_client(
    agent_name=AGENT_NAME
)


def generate_response(message: str):

    response = openai.responses.create(
        input=message
    )

    return response.output_text