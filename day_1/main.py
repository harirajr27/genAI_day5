import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

load_dotenv()

client = genai.Client(http_options=types.HttpOptions(timeout=15000))

usage_history = []


def ask_llm(prompt: str, temperature: float = 0) -> str:
    max_attempts = 2

    for attempt in range(1, max_attempts + 1):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature),
            )

            answer_text = response.text.strip()
            input_tokens = response.usage_metadata.prompt_token_count
            output_tokens = response.usage_metadata.candidates_token_count

            usage_history.append({
                "input": input_tokens,
                "output": output_tokens,
            })

            print(f"Q: {prompt}")
            print(f"A: {answer_text}")
            print(f"Tokens -> input: {input_tokens}, output: {output_tokens}\n")

            return answer_text

        except APIError as err:
            if err.code in (429, 408, 503, 504) and attempt < max_attempts:
                time.sleep(3)
            else:
                raise RuntimeError(f"API error encountered: {err}") from err
        except TimeoutError as err:
            if attempt < max_attempts:
                time.sleep(3)
            else:
                raise RuntimeError("API call failed after 1 retry.") from err


if __name__ == "__main__":
    questions = [
        "What is RAG in one line?",
        "Explain temperature in LLMs in one short sentence.",
        "What is the difference between a prompt and a system prompt in one line?",
    ]

    for question in questions:
        ask_llm(question, temperature=0)

    total_input = sum(item["input"] for item in usage_history)
    total_output = sum(item["output"] for item in usage_history)

    print("--- Usage Summary ---")
    print(f"Total Questions Asked : {len(usage_history)}")
    print(f"Total Input Tokens    : {total_input}")
    print(f"Total Output Tokens   : {total_output}")
    print(f"Total Tokens Used     : {total_input + total_output}")
