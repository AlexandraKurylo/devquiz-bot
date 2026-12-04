import json
from pathlib import Path

DATA_FILE = Path(__file__).parent / "users.json"


def load_users():
    """Reads the users' data from users.json, or returns an empty dict."""
    try:
        with open(DATA_FILE, encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


users = load_users()


def save_users():
    """Writes the users' data to users.json."""
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, ensure_ascii=False, indent=2)


def get_user(user_id):
    """Returns the data of one user and creates it on the first visit."""
    key = str(user_id)
    if key not in users:
        users[key] = {
            "topic": None,
            "phone": None,
            "utc_offset": None,
            "answered": [],
            "correct": 0,
            "wrong": 0,
        }
    return users[key]


def save_answer(user_id, question_id, is_correct):
    """Counts the answer to a quiz question."""
    user = get_user(user_id)
    if question_id not in user["answered"]:
        user["answered"].append(question_id)
    if is_correct:
        user["correct"] += 1
    else:
        user["wrong"] += 1
    save_users()
