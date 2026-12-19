import json
from pathlib import Path


STATE_DIR = Path(__file__).resolve().parents[1] / ".state"
STATE_FILE = STATE_DIR / "apps.json"


def load_state():
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    if not STATE_FILE.exists():
        return {"apps": {}}

    try:
        with STATE_FILE.open("r") as file:
            state = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Gagal membaca state: {exc}") from exc

    if not isinstance(state, dict):
        raise RuntimeError("Format state tidak valid.")

    if not isinstance(state.get("apps", {}), dict):
        raise RuntimeError("Data apps dalam state tidak valid.")

    state.setdefault("apps", {})
    return state


def save_state(state):
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    temporary = STATE_FILE.with_suffix(".tmp")

    with temporary.open("w") as file:
        json.dump(state, file, indent=2)
        file.write("\n")

    temporary.replace(STATE_FILE)


def new_app_state(image):
    return {
        "image": image,
        "env": {},
        "replicas": [],
        "next_replica": 1,
        "campus_port": None,
        "router_host": None,
        "router_host_port": None
    }
