import json

from openai import OpenAI

from config import SYSTEM_PROMPT, Settings
from tools import TOOLS_SCHEMA, execute_tool

settings = Settings()
client = OpenAI(api_key=settings.api_key.get_secret_value())

RESULT_PREVIEW_LENGTH = 200


def _log_tool_call(name: str, arguments: dict) -> None:
    parts = [f'{k}="{v}"' if isinstance(v, str) else f"{k}={v}" for k, v in arguments.items()]
    arg_str = ", ".join(parts)
    if len(arg_str) > 80:
        arg_str = arg_str[:77] + "..."
    print(f'\n🔧 Tool call: {name}({arg_str})')


def _log_result(result: str) -> None:
    preview = result[:RESULT_PREVIEW_LENGTH] + "..." if len(result) > RESULT_PREVIEW_LENGTH else result
    preview = preview.replace("\n", " ")[:RESULT_PREVIEW_LENGTH]
    print(f"📎 Result: {preview}")


def run_react_loop(
    messages: list[dict],
    user_content: str,
    log_calls: bool = True,
) -> tuple[str, list[dict]]:
    """
    Run custom ReAct loop. Returns (final_answer, updated_messages).
    Updates messages in place and returns the same list for convenience.
    """
    messages = list(messages)
    messages.append({"role": "user", "content": user_content})

    iteration = 0
    final_answer = ""

    while iteration < settings.max_iterations:
        iteration += 1

        try:
            response = client.chat.completions.create(
                model=settings.model_name,
                messages=messages,
                tools=TOOLS_SCHEMA,
                tool_choice="auto",
            )
        except Exception as e:
            return f"API error: {str(e)}", messages

        choice = response.choices[0]
        msg = choice.message

        if not msg.tool_calls:
            final_answer = msg.content or ""
            messages.append({"role": "assistant", "content": msg.content or ""})
            return final_answer, messages

        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ],
        })

        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments) if tc.function.arguments else {}
            except json.JSONDecodeError:
                args = {}

            if log_calls:
                _log_tool_call(name, args)

            result = execute_tool(name, args)

            if log_calls:
                _log_result(result)

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result,
            })

    return (
        final_answer or "Reached maximum iterations. Please try a simpler question.",
        messages,
    )
