# AI Powered HR Assistant

## Run the application

From the project root, install the dependencies and sign in to Azure:

```powershell
pip install -r requirements.txt
az login
```

Start FastAPI and Streamlit in separate terminals:

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
streamlit run streamlit_app.py
```

## Foundry settings

The project `.env` must contain `AZURE_AI_PROJECT_ENDPOINT` and `FOUNDRY_AGENT_NAME` for the existing Foundry prompt agent. The agent must have File Search enabled and a vector store attached. The document API finds the vector store on the newest agent version; if the agent uses a toolbox or the store cannot be discovered, set `FOUNDRY_VECTOR_STORE_ID` in `.env` to the store used by that agent.

The FastAPI health endpoint reports `online` while the API process is responding. Chat and document operations then report Foundry configuration or authentication errors separately if needed.
