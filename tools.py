import json
from pathlib import Path

import trafilatura
from ddgs import DDGS

from config import Settings

settings = Settings()
MAX_SNIPPET_LENGTH = 500

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the internet for information. Returns results with title, url, and snippet. Use this first to find relevant sources before reading full pages.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to look up.",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_url",
            "description": "Fetch and extract the main text content from a webpage. Use when you need full content from a URL found via web_search. Returns truncated text if the page is very long.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL of the webpage to fetch and extract.",
                    }
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_report",
            "description": "Save a Markdown report to a file. Use this to persist your final research findings. The file will be saved in the output directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "The filename for the report (e.g. report.md).",
                    },
                    "content": {
                        "type": "string",
                        "description": "The Markdown content of the report.",
                    },
                },
                "required": ["filename", "content"],
            },
        },
    },
]


def _format_search_results(results: list[dict]) -> str:
    """Format search results as readable text for the LLM."""
    lines = []
    for i, r in enumerate(results, 1):
        if "error" in r:
            return r["error"]
        lines.append(
            f"{i}. {r.get('title', '')}\n   URL: {r.get('url', '')}\n   {r.get('snippet', '')}"
        )
    return "\n\n".join(lines) if lines else "No results found."


def web_search(query: str) -> str:
    try:
        results = list(DDGS().text(query, max_results=settings.max_search_results))
        formatted = []
        for r in results:
            title = r.get("title", "")
            href = r.get("href", "")
            body = r.get("body", "") or ""
            if len(body) > MAX_SNIPPET_LENGTH:
                body = body[:MAX_SNIPPET_LENGTH] + "..."
            formatted.append({"title": title, "url": href, "snippet": body})
        return _format_search_results(formatted)
    except Exception as e:
        return f"Search failed: {str(e)}"


def read_url(url: str) -> str:
    try:
        downloaded = trafilatura.fetch_url(url)
        if downloaded is None:
            return "Error: Could not fetch or parse this URL. It may be invalid, blocked, or not contain extractable text."
        text = trafilatura.extract(downloaded)
        if not text or not text.strip():
            return "Error: No text content could be extracted from this page."
        max_len = settings.max_url_content_length
        if len(text) > max_len:
            text = text[:max_len] + "\n\n[Content truncated for context length.]"
        return text
    except Exception as e:
        return f"Error: {str(e)}"


def write_report(filename: str, content: str) -> str:
    try:
        out_dir = Path(settings.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        if not filename.endswith(".md"):
            filename = filename + ".md"
        path = out_dir / filename
        path.write_text(content, encoding="utf-8")
        return f"Report saved successfully to {path.absolute()}"
    except Exception as e:
        return f"Error saving report: {str(e)}"


TOOL_FUNCTIONS = {
    "web_search": web_search,
    "read_url": read_url,
    "write_report": write_report,
}


def execute_tool(name: str, arguments: dict) -> str:
    """Execute a tool by name with the given arguments. Returns result string."""
    if name not in TOOL_FUNCTIONS:
        return f"Error: Unknown tool '{name}'"
    try:
        return TOOL_FUNCTIONS[name](**arguments)
    except Exception as e:
        return f"Error: {str(e)}"
