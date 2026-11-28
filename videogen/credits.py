"""Print the ElevenLabs credits used so far this period (read-only), to track web-app spending."""
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
r = requests.get("https://api.elevenlabs.io/v1/user/subscription",
                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, timeout=30).json()
print(r["character_count"], "of", r["character_limit"], "used;", r["character_limit"] - r["character_count"], "left")
