from registry.tool_registry import registry


def execute_tool(tool_name: str, arguments: dict):

    tool = registry.get(tool_name)

    if not tool:
        return f"Unknown tool: {tool_name}"

    func = tool["function"]

    return func(**arguments)