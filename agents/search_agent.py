from tools.browser_tool import BrowserTool

class SearchAgent:
    def __init__(self):
        self.browser = BrowserTool()

    def run(self, query: str):
        return self.browser.web_search(query)
