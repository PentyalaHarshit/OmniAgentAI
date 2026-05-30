from tools.browser_tool import BrowserTool

class SportsAgent:
    def __init__(self):
        self.browser = BrowserTool()

    def run(self, query: str):
        return self.browser.search("sports " + query)
