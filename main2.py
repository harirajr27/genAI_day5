from pathlib import Path

def load_prompt(name: str, version: str, **variables) -> str:
    prompt_path = Path("prompts") / f"{name}_{version}.txt"
    template = prompt_path.read_text(encoding="utf-8")
    return template.format(**variables)

if __name__ == "__main__":
    sample_ticket = "I was charged twice for my subscription this month."
    prompt = load_prompt("classifier", "v1", ticket=sample_ticket)
    print(prompt)
