import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT_DIR))

from app.speech.gemini_service import GeminiService

def list_models():
    client = GeminiService.get_client()
    if not client:
        print("Client is None. Check your API key.")
        return
    try:
        print("Listing available models:")
        for model in client.models.list():
            print(f"Name: {model.name}")
    except Exception as e:
        print(f"Error listing models: {e}")

if __name__ == "__main__":
    list_models()
