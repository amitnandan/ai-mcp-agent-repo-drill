from mcp.server.fastmcp import FastMCP
from registry.tool_registry import registry

# Create MCP server instance
mcp = FastMCP("my-agent-tools")


# ⭐ Dynamically expose all registered tools
for name, data in registry.list_tools().items():

    func = data["function"]

    # Register tool with MCP
    mcp.tool(name=name, description=data["description"])(func)


if __name__ == "__main__":
    mcp.run()