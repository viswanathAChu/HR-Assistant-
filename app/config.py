import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "HR Assistant"

APP_VERSION = "1.0.0"

DEBUG = True

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")