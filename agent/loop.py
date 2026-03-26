from agent.planner import decide_action, parse_action
from agent.executor import execute_tool


MAX_STEPS = 5


def run_agent(message: str):

    history = []
    current_input = message

    for step in range(MAX_STEPS):

        ai_output = decide_action(current_input)

        decision = parse_action(ai_output)

        # ⭐ Case 1 — Use a tool
        if decision["action"] == "use_tool":

            result = execute_tool(
                decision["tool"],
                decision.get("arguments", {})
            )

            # Store observation
            history.append({
                "tool": decision["tool"],
                "result": result
            })

            # Feed result back to agent
            current_input = f"Tool result: {result}"

            continue

        # ⭐ Case 2 — Respond to user
        if decision["action"] == "respond":
            return decision.get("message")

    return "Agent stopped after max steps."