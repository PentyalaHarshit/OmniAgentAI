from tools.database_tool import DatabaseTool
class DatabaseMCP:
    def __init__(self): self.db=DatabaseTool()
    def execute(self, sql, params=()): return self.db.execute(sql, params)
