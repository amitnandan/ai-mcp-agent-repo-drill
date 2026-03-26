from openai import OpenAI
from registry.tool_registry import registry
import os
import json

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def decide_action(user_message: str):

    tools = registry.list_tools()

    tool_descriptions = "\n".join(
        [
            f"{name}: {data['description']} | parameters: {data['parameters']}"
            for name, data in tools.items()
        ]
    )

    prompt = f"""
You are an AI agent.

User request:
{user_message}

Available tools:
{tool_descriptions}

Decide ONE action and respond ONLY in JSON:

1) Use a tool:
{{ "action": "use_tool", "tool": "tool_name", "arguments": {{...}} }}

2) Answer directly:
{{ "action": "respond", "message": "text" }}
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()



def parse_action(ai_output: str):
    try:
        return json.loads(ai_output)
    except:
        return {"action": "respond", "message": ai_output}