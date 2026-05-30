from tools.weather_tool import WeatherTool

class WeatherAgent:
    def __init__(self):
        self.tool = WeatherTool()

    def run(self, query: str):
        return self.tool.run(query)
