from tools.browser_tool import BrowserTool

class NewsAgent:
    def __init__(self):
        self.browser = BrowserTool()

    def run(self, query: str):
        return self.browser.search("news politics " + query)
