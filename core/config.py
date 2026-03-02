import os
import tomllib
from dotenv import load_dotenv

load_dotenv()

def load_config(file_path="config.toml"):
    with open(file_path, "rb") as f:
        data = tomllib.load(f)
        return (
            data.get("databases", []), 
            data.get("llm", {"provider": "ollama"}),
            data.get("intents", []),
            data.get("memory", {"type": "memory"}),
            data.get("required_slots", {}),
            data.get("system", {"domain": "線上書店"})
        )

DB_CONFIG, LLM_CONFIG, INTENTS_CONFIG, MEMORY_CONFIG, REQUIRED_SLOTS, SYSTEM_CONFIG = load_config()