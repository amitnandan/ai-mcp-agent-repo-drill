
class ToolRegistry:

    def __init__(self):
        self.tools = {}

    def register(self, name, description, parameters, function):
        self.tools[name] = {
            "description": description,
            "parameters": parameters,
            "function": function
        }

    def get(self, name):
        return self.tools.get(name)

    def list_tools(self):
        return self.tools
    
registry = ToolRegistry()