import json
import os
import re
import time
import requests
import yaml
from rich.console import Console
from rich.table import Table

console = Console()


def call_model(entry, prompt):
    provider = entry["provider"]
    model = entry["model"]
    url = entry["url"]
    start = time.perf_counter()

    try:
        if provider == "ollama":
            r = requests.post(
                url,
                json={"model": model, "prompt": prompt, "stream": False},
                timeout=25,
            )
            r.raise_for_status()
            text = r.json().get("response", "")
        elif provider == "openrouter":
            key = os.getenv("OPENROUTER_API_KEY")
            if not key:
                return None, 0.0, "no key"
            r = requests.post(
                url,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=25,
            )
            r.raise_for_status()
            data = r.json()
            text = data["choices"][0]["message"]["content"]
        else:
            return None, 0.0, "bad provider"
    except Exception as exc:
        return None, 0.0, str(exc)[:24]

    elapsed = time.perf_counter() - start
    return text, elapsed, None


def check_json(text):
    try:
        cleaned = text.strip().removeprefix("```json").removesuffix("```").strip()
        obj = json.loads(cleaned)
        return isinstance(obj, dict) and "ok" in obj
    except Exception:
        return False


def check_regex(text):
    match = re.search(r"`?([^\n`]+)`?", text or "")
    if not match:
        return False
    pattern = match.group(1).strip()
    try:
        return bool(
            re.fullmatch(pattern, "user@example.com")
            and not re.fullmatch(pattern, "not-an-email")
        )
    except re.error:
        return False


def check_eli5(text):
    words = [w for w in (text or "").strip().split() if w]
    return 0 < len(words) < 25


def main():
    with open("models.yaml", "r", encoding="utf-8") as f:
        models = yaml.safe_load(f).get("models", [])

    tests = [
        (
            "json",
            "Fix this JSON and return ONLY JSON: {'ok': true, 'n': 1,}",
            check_json,
        ),
        (
            "regex",
            "Reply with ONLY a Python regex pattern matching standard emails.",
            check_regex,
        ),
        (
            "eli5",
            "Explain a race condition in under 25 words.",
            check_eli5,
        ),
    ]

    table = Table(title="vibebench")
    table.add_column("Model")
    table.add_column("JSON")
    table.add_column("Regex")
    table.add_column("ELI5")
    table.add_column("Avg (s)")

    for entry in models:
        scores = []
        times = []
        cells = []
        for _, prompt, checker in tests:
            out, elapsed, err = call_model(entry, prompt)
            if err:
                cells.append(f"ERR ({err})")
            else:
                ok = checker(out)
                scores.append(ok)
                times.append(elapsed)
                cells.append("PASS" if ok else "FAIL")
        avg = f"{sum(times) / len(times):.2f}" if times else "-"
        table.add_row(entry["name"], *cells, avg)

    console.print(table)


if __name__ == "__main__":
    main()
