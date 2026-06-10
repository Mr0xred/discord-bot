import os
from dotenv import load_dotenv

load_dotenv()

def read_lines(filename):
    try:
        with open(filename, "r") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    except FileNotFoundError:
        return []

class ChannelConfig:
    def __init__(self, channel_id, token, api_key):
        self.channel_id = channel_id
        self.token = token
        self.api_key = api_key

class Config:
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
    def load_channel_configs(cls):
        tokens = read_lines("token.txt")
        channels_raw = read_lines("channel.txt")
        api_keys = read_lines("apikey.txt")

        if not tokens:
            t = os.getenv("DISCORD_BOT_TOKEN") or os.getenv("DISCORD_TOKEN", "")
            if t:
                tokens = [t]
        if not api_keys:
            k = os.getenv("GEMINI_API_KEY", "")
            if k:
                api_keys = [k]

        configs = []
        for entry in channels_raw:
            parts = entry.split(":")
            channel_id = parts[0].strip()
            if not channel_id:
                continue
            token_idx = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            key_idx = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
            token = tokens[token_idx % len(tokens)] if tokens else ""
            api_key = api_keys[key_idx % len(api_keys)] if api_keys else ""
            configs.append(ChannelConfig(channel_id, token, api_key))
        return configs

    @classmethod
    def validate(cls):
        configs = cls.load_channel_configs()
        if not configs:
            raise ValueError("Tidak ada channel config! Isi channel.txt atau CHANNEL_IDS di .env")
        for c in configs:
            if not c.token:
                raise ValueError(f"Token tidak ditemukan untuk channel {c.channel_id}")
            if not c.api_key and cls.USE_AI:
                raise ValueError(f"API Key tidak ditemukan untuk channel {c.channel_id}")
        return configs
