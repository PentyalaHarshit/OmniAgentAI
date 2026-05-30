from tools.browser_tool import BrowserTool
class BrowserMCP:
    def __init__(self): self.browser=BrowserTool()
    def search(self, query): return self.browser.search(query)
