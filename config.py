import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN", "")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

    raw_channels = os.getenv("CHANNEL_IDS", "")
    CHANNEL_IDS = [c.strip() for c in raw_channels.split(",") if c.strip()]

    LANGUAGE = os.getenv("LANGUAGE", "id")
    MIN_DELAY = int(os.getenv("MIN_DELAY", "3"))
    MAX_DELAY = int(os.getenv("MAX_DELAY", "10"))
    IGNORE_CHANCE = int(os.getenv("IGNORE_CHANCE", "25"))
    SPLIT_MESSAGE_CHANCE = int(os.getenv("SPLIT_MESSAGE_CHANCE", "15"))
    EDIT_MESSAGE_CHANCE = int(os.getenv("EDIT_MESSAGE_CHANCE", "10"))
    TYPO_CHANCE = int(os.getenv("TYPO_CHANCE", "8"))
    COOLDOWN = int(os.getenv("COOLDOWN", "30"))
    USE_AI = os.getenv("USE_AI", "true").lower() == "true"
    ACTIVE_MODE = os.getenv("ACTIVE_MODE", "24jam")
    ACTIVE_START = os.getenv("ACTIVE_START", "08:00")
    ACTIVE_END = os.getenv("ACTIVE_END", "22:00")

    @classmethod
    def validate(cls):
        if not cls.DISCORD_BOT_TOKEN:
            raise ValueError("DISCORD_BOT_TOKEN tidak boleh kosong!")
        if cls.USE_AI and not cls.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY tidak boleh kosong jika USE_AI=true!")
        if not cls.CHANNEL_IDS:
            raise ValueError("CHANNEL_IDS tidak boleh kosong!")
