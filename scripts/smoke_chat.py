"""Run from the project root with the backend Python environment."""
import sys
from pathlib import Path

from dotenv import load_dotenv

backend = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(backend))
load_dotenv(backend / ".env", override=False, interpolate=False, encoding="utf-8-sig")
from chat import provider

if __name__ == "__main__":
    status = provider.probe()
    print("Gemini evidence probe:", status)
    sys.exit(0 if status == "ready" else 1)
