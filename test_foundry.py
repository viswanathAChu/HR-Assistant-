
from app.agent.service import generate_response

try:
    print("Connecting to Microsoft Foundry...")

    answer, conversation_id = generate_response(
        "Hello! What can you help me with?"
    )

    print("\nConnection successful!")
    print("Agent response:", answer)
    print("Conversation ID:", conversation_id)

except Exception as e:
    print("\nConnection failed!")
    print("Error:", str(e))
