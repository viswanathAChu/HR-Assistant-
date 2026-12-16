from app.config import (
    AZURE_AI_PROJECT_ENDPOINT,
    FOUNDRY_AGENT_NAME,
    FOUNDRY_VECTOR_STORE_ID
)

print("Endpoint configured:", bool(AZURE_AI_PROJECT_ENDPOINT))
print("Agent configured:", bool(FOUNDRY_AGENT_NAME))
print("Vector store configured:", bool(FOUNDRY_VECTOR_STORE_ID))