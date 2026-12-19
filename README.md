# vibebench

Lightweight terminal sanity benchmark for comparing local Ollama and free OpenRouter models.

## Checks
- **JSON:** Fixes broken JSON and validates with `json.loads()`.
- **Regex:** Generates an email pattern and checks it with `re.fullmatch()`.
- **ELI5:** Explains a race condition in under 25 words.

## Run
```bash
pip install -r requirements.txt
python bench.py
