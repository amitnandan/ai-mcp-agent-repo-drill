import os
from dotenv import load_dotenv

from fastapi import FastAPI
from pydantic import BaseModel
import tools.repo_tool  # ensures tool is registered

load_dotenv()

app = FastAPI()

# This defines the structure of incoming data
class Query(BaseModel):
    message: str
    session_id: str


@app.get("/")
def home():
    return {"message": "Agent backend is running"}

def needs_clarification(plan, message: str):
    if plan.get("needs_repo_path") and "path" not in message.lower():
        return True

    return False

def detect_intent(message: str):
    msg = message.lower()

    if "repo" in msg:
        return "analyze_repo"

    if "hello" in msg or "hi" in msg:
        return "greeting"

    return "general_question"

def create_plan(intent: str):
    if intent == "analyze_repo":
        return {
            "task": "analyze_repo",
            "needs_repo_path": True
        }

    if intent == "greeting":
        return {
            "task": "respond_greeting"
        }

    return {
        "task": "answer_question"
    }


def needs_clarification(plan, message: str):
    # If task requires repo path but user didn't mention it
    if plan.get("needs_repo_path") and "path" not in message.lower():
        return True

    return False


def execute_plan(plan):
    task = plan["task"]

    if task == "analyze_repo":
        return "Repo analysis completed (mock result)"

    if task == "respond_greeting":
        return "Hello! How can I help you?"

    if task == "answer_question":
        return "This is a general answer (mock)."

    return "Task not recognized"



@app.post("/agent/query/t1")
def agent_query(query: Query):
    intent = detect_intent(query.message)
    plan = create_plan(intent)

    # Step 1: Check for missing info
    if needs_clarification(plan, query.message):
        return {
            "type": "clarification",
            "question": "Please provide the repository path."
        }

    # Step 2: Execute task
    result = execute_plan(plan)

    return {
        "type": "answer",
        "result": result
    }


#################################------------###################################

def repo_tool():
    return "Repo tool executed"


def db_tool():
    return "Database tool executed"


def web_tool():
    return "Web search tool executed"

def choose_tool_rule_based(message: str):
    msg = message.lower()

    if "repo" in msg:
        return "repo_tool"

    if "database" in msg or "data" in msg:
        return "db_tool"

    return "web_tool"




from registry.tool_registry import registry


def execute_tool(tool_name: str, arguments: dict = None):

    tool = registry.get(tool_name)

    if not tool:
        return f"Unknown tool: {tool_name}"

    func = tool["function"]

    if arguments:
        return func(**arguments)

    return func()

@app.post("/agent/query/t2")
def agent_query(query: Query):

    tool = choose_tool_rule_based(query.message)
    result = execute_tool(tool)

    return {
        "selected_tool": tool,
        "result": result
    }

#################################------------###################################

from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


TOOLS = [
    {
        "name": "repo_tool",
        "description": "Analyze and summarize a code repository",
        "parameters": ["repo_path"]
    },
    {
        "name": "db_tool",
        "description": "Query internal database",
        "parameters": ["query"]
    },
    {
        "name": "web_tool",
        "description": "Search the internet",
        "parameters": ["search_query"]
    }
]

def choose_tool_with_ai(user_message: str):

    # Convert tools into readable text
    tool_list = "\n".join(
        [f"{t['name']}: {t['description']}" for t in TOOLS]
    )

    prompt = f"""
You are an AI assistant that selects the best tool for a task.

Available tools:
{tool_list}

User request:
{user_message}

Respond ONLY with the tool name.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    tool_name = response.choices[0].message.content.strip()

    return tool_name

#def generate_final_answer(user_message: str, tool_result: str):

    prompt = f"""
You are an AI assistant helping a user.

User request:
{user_message}

Tool result:
{tool_result}

Provide a helpful, natural-language response to the user.
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()

@app.post("/agent/query/t3")
def agent_query(query: Query):

    # Step 1: AI chooses tool
    selected_tool = choose_tool_with_ai(query.message)

    # Step 2: Execute tool
    tool_result = execute_tool(selected_tool)

    # Step 3: AI generates final answer
    final_answer = generate_final_answer(
        query.message,
        tool_result
    )

    return {
        "answer": final_answer,
        "tool_used": selected_tool
    }

#################################------------###################################
# Simple in-memory storage
memory_store ={}

def save_to_memory(session_id: str, role: str, content: str):
    if session_id not in memory_store:
        memory_store[session_id] = []

    memory_store[session_id].append({
        "role": role,
        "content": content
    })

def get_memory(session_id: str):
    return memory_store.get(session_id, [])

def generate_final_answer(session_id: str, user_message: str, tool_result: str):

    history = get_memory(session_id)

    messages = history + [
        {
            "role": "user",
            "content": f"""
User request:
{user_message}

Tool result:
{tool_result}

Provide a helpful response.
"""
        }
    ]

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=messages
    )

    return response.choices[0].message.content.strip()

@app.post("/agent/query/t4")
def agent_query(query: Query):

    # Save user message
    save_to_memory(query.session_id, "user", query.message)

    # Step 1: AI chooses tool
    selected_tool = choose_tool_with_ai(query.message)

    # Step 2: Execute tool
    tool_result = execute_tool(selected_tool)

    # Step 3: Generate final answer using memory
    final_answer = generate_final_answer(
        query.session_id,
        query.message,
        tool_result
    )

    # Save agent response
    save_to_memory(query.session_id, "assistant", final_answer)

    return {
        "answer": final_answer,
        "tool_used": selected_tool
    }

#################################------------###################################


def decide_next_action(session_id: str, user_message: str):

    history = get_memory(session_id)

    tools = registry.list_tools()

    tool_descriptions = "\n".join(
        [
            f"{name}: {data['description']} | parameters: {data['parameters']}"
            for name, data in tools.items()
        ]
    )

    prompt = f"""
You are an AI agent that decides the next step.

Available tools:
{tool_descriptions}

Conversation so far:
{history}

Latest user request:
{user_message}

Choose ONE action and respond in VALID JSON.

1) Use a tool:
{{
  "action": "use_tool",
  "tool": "<tool_name>",
  "arguments": {{
    "<parameter_name>": "<value>"
  }}
}}

2) Ask the user for missing information:
{{
  "action": "ask_user",
  "question": "<question>"
}}

3) Provide final answer:
{{
  "action": "final_answer",
  "answer": "<answer>"
}}

IMPORTANT:
- Include arguments ONLY if tool is used
- If required info is missing, ask the user
- Output ONLY JSON
"""
    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()


import json

def clean_json_response(text: str):
    text = text.strip()

    # Remove ```json ... ``` wrappers if present
    if text.startswith("```"):
        text = text.split("```")[1]  # remove first fence

    if text.endswith("```"):
        text = text.rsplit("```", 1)[0]

    return text.strip()



@app.post("/agent/query/t5")
def agent_query(query: Query):

    save_to_memory(query.session_id, "user", query.message)

    decision_text = decide_next_action(
        query.session_id,
        query.message
    )

    clean_text = clean_json_response(decision_text)

    try:
        decision = json.loads(clean_text)
    except:
        return {"error": "Invalid AI response", "raw": decision_text}

    action = decision.get("action")

    # 🔹 Case 1 — Ask user
    if action == "ask_user":
        return {
            "type": "clarification",
            "question": decision.get("question")
        }

    # 🔹 Case 2 — Use tool
    if action == "use_tool":
        tool_name = decision.get("tool")
        arguments = decision.get("arguments", {})
        tool_result = execute_tool(tool_name, arguments)
        final_answer = generate_final_answer(
            query.session_id,
            query.message,
            tool_result
        )

    save_to_memory(query.session_id, "assistant", final_answer)

    return {
        "type": "answer",
        "answer": final_answer,
        "tool_used": tool_name,
        "arguments": arguments
    }
#################################------------###################################
def save_tool_result(session_id: str, tool_name: str, result: str):
    save_to_memory(
        session_id,
        "assistant",
        f"Tool {tool_name} result: {result}"
    )


import json

def run_agent_loop(session_id: str, user_message: str, max_steps=5):

    for step in range(max_steps):

        decision_text = decide_next_action(session_id, user_message)

        clean_text = clean_json_response(decision_text)

        try:
            decision = json.loads(clean_text)
        except:
            return "Error: Invalid AI response"

        action = decision.get("action")

        # 🔹 Case 1 — Ask user
        if action == "ask_user":
            return {
                "type": "clarification",
                "question": decision.get("question", "Please provide more details.")
            }

        # 🔹 Case 2 — Use tool
        if action == "use_tool":
            tool_name = decision.get("tool")
            arguments = decision.get("arguments", {})

            tool_result = execute_tool(tool_name, arguments)

            # Save tool result for next reasoning step
            save_tool_result(session_id, tool_name, tool_result)

            # Continue loop (AI will see result next time)
            continue

        # 🔹 Case 3 — Final answer
        if action == "final_answer":
            answer = decision.get("answer", "No answer provided.")

            save_to_memory(session_id, "assistant", answer)

            return {
                "type": "answer",
                "answer": answer
            }

    return {"error": "Max steps reached"}


@app.post("/agent/query")
def agent_query(query: Query):

    save_to_memory(query.session_id, "user", query.message)

    result = run_agent_loop(
        query.session_id,
        query.message
    )

    return result




from workers.job_store import create_job
from workers.repo_worker import start_background_job


from workers.job_store import create_job
from workers.repo_worker import start_background_job


@app.post("/analyze-repo")
def analyze_repo_endpoint(repo_url: str):

    job_id = create_job()

    start_background_job(job_id, repo_url)

    return {
        "job_id": job_id,
        "status": "started"
    }

from workers.job_store import get_job


@app.get("/job/{job_id}")
def get_job_status(job_id: str):

    job = get_job(job_id)

    if not job:
        return {"error": "Job not found"}

    return job



from agent.planner import decide_action, parse_action
from agent.executor import execute_tool


@app.post("/agent")
def agent_endpoint(message: str):

    ai_output = decide_action(message)

    decision = parse_action(ai_output)

    if decision["action"] == "use_tool":

        result = execute_tool(
            decision["tool"],
            decision.get("arguments", {})
        )

        return {"result": result}

    return {"result": decision.get("message")}


from agent.loop import run_agent


@app.post("/agent-loop")
def agent_loop_endpoint(message: str):

    result = run_agent(message)

    return {"result": result}

