import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "uptime_data.json"


def load_data() -> dict:
    if not DATA_FILE.exists():
        return {"websites": [], "history": []}
    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            raise ValueError("Invalid data")
        data.setdefault("websites", [])
        data.setdefault("history", [])
        return data
    except (OSError, json.JSONDecodeError, ValueError):
        return {"websites": [], "history": []}


def save_data(data: dict) -> None:
    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
