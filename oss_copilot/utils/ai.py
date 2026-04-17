"""AI/LLM integration for code fix generation."""

from __future__ import annotations

import json
import os
from typing import Any

from oss_copilot.utils.config import get_ai_config

SYSTEM_PROMPT = """You are an expert software developer specializing in open source bug fixes.

Given an issue description and relevant code context, generate a precise fix.

Return your response as JSON with this exact structure:
{
  "success": true/false,
  "commit_message": "fix #NUM: short description",
  "branch": "fix/issue-NUM",
  "files": [
    {
      "path": "relative/path/to/file",
      "action": "create" or "modify",
      "old_string": "exact text to replace (for modify)",
      "new_string": "replacement text (for modify)",
      "content": "full file content (for create)"
    }
  ],
  "explanation": "Brief explanation of the fix"
}

Rules:
- Make minimal, focused changes
- Preserve existing code style and formatting
- If the issue is a typo fix, only change the typo
- If unclear or insufficient context, return {"success": false, "message": "..."}
- For documentation fixes, improve clarity and correctness
- Never add unnecessary changes beyond the scope of the issue"""


def generate_fix_with_ai(
    issue_title: str,
    issue_body: str,
    code_context: str,
    model: str | None = None,
) -> dict[str, Any]:
    """Generate a code fix using AI."""
    ai_config = get_ai_config()
    provider = ai_config.get("provider", "openai")
    model = model or ai_config.get("model", "gpt-4o-mini")
    api_key = ai_config.get("api_key", "")
    base_url = ai_config.get("base_url", "")

    if not api_key:
        return {
            "success": False,
            "message": "No AI API key configured. Run: oss-copilot config init",
        }

    user_message = f"""## Issue
Title: {issue_title}

Body:
{issue_body[:2000]}

## Code Context
{code_context[:5000]}

Generate a fix for this issue. Return ONLY valid JSON."""

    try:
        if provider == "openai":
            return _call_openai(api_key, model, base_url, user_message)
        elif provider == "anthropic":
            return _call_anthropic(api_key, model, user_message)
        else:
            return _call_openai_compatible(api_key, model, base_url or api_key, user_message)
    except Exception as e:
        return {"success": False, "message": f"AI call failed: {e}"}


def _call_openai(api_key: str, model: str, base_url: str, user_message: str) -> dict:
    """Call OpenAI API."""
    try:
        from openai import OpenAI
    except ImportError:
        return {"success": False, "message": "pip install openai"}

    client = OpenAI(api_key=api_key, base_url=base_url or None)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.3,
        max_tokens=2000,
    )

    content = response.choices[0].message.content
    return _parse_ai_response(content)


def _call_anthropic(api_key: str, model: str, user_message: str) -> dict:
    """Call Anthropic API."""
    try:
        import anthropic
    except ImportError:
        return {"success": False, "message": "pip install anthropic"}

    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=model or "claude-sonnet-4-20250514",
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    content = response.content[0].text
    return _parse_ai_response(content)


def _call_openai_compatible(api_key: str, model: str, base_url: str, user_message: str) -> dict:
    """Call OpenAI-compatible API."""
    import httpx

    url = f"{base_url.rstrip('/')}/chat/completions"
    resp = httpx.post(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            "temperature": 0.3,
            "max_tokens": 2000,
        },
        timeout=60,
    )

    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    return _parse_ai_response(content)


def _parse_ai_response(content: str) -> dict[str, Any]:
    """Parse AI response, handling markdown code blocks."""
    # Strip markdown code blocks
    text = content.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last lines (```json ... ```)
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

    try:
        result = json.loads(text)
        return result
    except json.JSONDecodeError:
        return {"success": False, "message": f"Could not parse AI response: {text[:200]}"}
