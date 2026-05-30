from tools.calculator_tool import CalculatorTool

class CalculatorAgent:
    def __init__(self):
        self.tool = CalculatorTool()

    def run(self, query: str):
        return self.tool.run(query)
