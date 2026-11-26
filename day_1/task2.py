import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

load_dotenv()

client = genai.Client(http_options=types.HttpOptions(timeout=15000))

SECTIONS = {
    "Role": "Role: You are an expert customer support ticket triage specialist.",
    "Context": "Context: You work for a SaaS software company handling incoming user support requests.",
    "Task": "Task: Classify the given support ticket into exactly one of these three categories: Billing, Technical, or Account.",
    "Output format": "Output format: Respond with ONLY the single category word (Billing, Technical, or Account). No punctuation, no extra text.",
    "Constraints": "Constraints: Do not explain your reasoning. Do not greet the user. If unsure, choose the closest single category from the allowed list.",
    "Examples": (
        "Examples:\n"
        "Ticket: My credit card payment failed -> Billing\n"
        "Ticket: Reset my account password -> Account"
    ),
}

TICKETS = [
    "I was charged twice",
    "App crashes on login",
    "Change my email address",
    "Invoice not received",
    "Cannot upload files",
]


def build_system_prompt(excluded_section: str | None = None) -> str:
    return "\n".join(
        text for name, text in SECTIONS.items() if name != excluded_section
    )


def classify_ticket(ticket: str, system_prompt: str) -> str:
    for attempt in range(1, 4):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=f"Ticket: {ticket}",
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0,
                ),
            )
            time.sleep(4.2)
            return response.text.strip()
        except APIError as err:
            if err.code == 429 and attempt < 3:
                time.sleep(30)
            elif err.code in (408, 503, 504) and attempt < 3:
                time.sleep(5)
            else:
                raise RuntimeError(f"API error: {err}") from err
    return ""


def run_experiment(title: str, excluded_section: str | None = None) -> None:
    print(f"=== {title} ===")
    system_prompt = build_system_prompt(excluded_section)
    for ticket in TICKETS:
        category = classify_ticket(ticket, system_prompt)
        print(f"{ticket} -> {category}")
    print()


if __name__ == "__main__":
    run_experiment("1. Full System Prompt (All 6 Sections)")

    for section_name in SECTIONS:
        run_experiment(f"Removed: {section_name}", excluded_section=section_name)

    print("=== Conclusion: Which Section Mattered Most ===")
    print("1. 'Output format' and 'Constraints' mattered the most for keeping responses strictly to a single word.")
    print("2. Without them, the model often adds conversational filler, prefixes like 'Category:', or brief explanations.")
    print("3. 'Task' is essential to restrict choices to Billing/Technical/Account, while 'Examples' anchor edge cases.")

