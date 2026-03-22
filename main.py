import os
import sys
import warnings

warnings.filterwarnings("ignore", message="urllib3 v2 only supports OpenSSL")

from config import SYSTEM_PROMPT, Settings
from agent import run_react_loop

settings = Settings()


def main():
    print("Research Agent (type 'exit' to quit)")
    print("-" * 40)

    conversation_messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit"):
            print("Goodbye!")
            break

        try:
            final_answer, updated_messages = run_react_loop(
                conversation_messages,
                user_input,
                log_calls=True,
            )
            conversation_messages = updated_messages

            if final_answer:
                print(f"\nAgent: {final_answer}")
            else:
                print("\nAgent: (No response)")
        except Exception as e:
            print(f"\nAgent error: {e}")


if __name__ == "__main__":
    main()
