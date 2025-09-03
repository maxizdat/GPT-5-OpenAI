import json
import os
import shutil
from datetime import datetime
from typing import List, Dict, Any

try:
    # The OpenAI Python SDK must be installed separately.
    from openai import OpenAI
except Exception:  # pragma: no cover - SDK may not be available during tests
    OpenAI = None  # type: ignore


def load_settings(path: str = "settings.json") -> Dict[str, Any]:
    """Load application settings from JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def analyze_and_preview(inbox_path: str, settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Ask GPT-5 Mini to propose new names and paths for files in ``inbox_path``.

    Returns a list of dictionaries with keys:
    ``old_name``, ``old_full``, ``new_name``, ``new_path`` and optional ``comment``.
    """
    if OpenAI is None:
        raise RuntimeError("OpenAI SDK is not installed. Please install openai.")

    guideline_path = settings.get("guideline_path", "anleitung.txt")
    tree_path = settings.get("tree_path", "tree_serverstruktur.txt")

    with open(guideline_path, "r", encoding="utf-8") as f:
        guideline = f.read()
    with open(tree_path, "r", encoding="utf-8") as f:
        tree = f.read()

    file_list = [f for f in os.listdir(inbox_path)
                 if os.path.isfile(os.path.join(inbox_path, f))]

    prompt = settings["prompt_template"].format(
        guideline=guideline,
        tree=tree,
        files="\n".join(file_list),
    )

    client = OpenAI(api_key=settings["api_key"])  # type: ignore[arg-type]
    response = client.responses.create(
        model="gpt-5-mini",
        input=prompt,
        response_format={"type": "json"},
        max_output_tokens=2000,
    )

    # The SDK returns a structured object. We expect the first output item to be text.
    actions_json = response.output[0].content[0].text
    actions = json.loads(actions_json)

    preview: List[Dict[str, Any]] = []
    for item in actions:
        old_name = item["old_name"]
        new_path = item["new_path"]
        preview.append({
            "old_name": old_name,
            "old_full": os.path.join(inbox_path, old_name),
            "new_name": os.path.basename(new_path),
            "new_path": new_path,
            "comment": item.get("comment", ""),
        })
    return preview


def apply_changes(preview: List[Dict[str, Any]], log_path: str = "log.txt") -> None:
    """Rename and move files based on preview information and write a log."""
    log_lines: List[str] = []
    for item in preview:
        target_dir = os.path.dirname(item["new_path"])
        os.makedirs(target_dir, exist_ok=True)
        shutil.move(item["old_full"], item["new_path"])
        log_lines.append(f"{item['old_full']} -> {item['new_path']}")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header = f"# {timestamp}\n"
    with open(log_path, "a", encoding="utf-8") as log:
        log.write(header + "\n".join(log_lines) + "\n")
