import sqlite3
from config import BASE_DIR

DB = BASE_DIR / 'memory' / 'history.db'
class DatabaseTool:
    def execute(self, sql, params=()):
        con=sqlite3.connect(DB)
        cur=con.cursor(); cur.execute(sql, params); con.commit()
        rows=cur.fetchall(); con.close(); return rows
