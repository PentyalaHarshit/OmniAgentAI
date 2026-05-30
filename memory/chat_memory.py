import sqlite3, time
from config import BASE_DIR
DB=BASE_DIR/'memory'/'history.db'

class ChatMemory:
    def __init__(self):
        DB.parent.mkdir(exist_ok=True)
        con=sqlite3.connect(DB); cur=con.cursor()
        cur.execute('CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, user TEXT, assistant TEXT)')
        con.commit(); con.close()
    def save(self,user,assistant):
        con=sqlite3.connect(DB); cur=con.cursor(); cur.execute('INSERT INTO chat(ts,user,assistant) VALUES(?,?,?)',(time.time(),user,assistant)); con.commit(); con.close()
    def recent(self,limit=20):
        con=sqlite3.connect(DB); cur=con.cursor(); cur.execute('SELECT user,assistant,ts FROM chat ORDER BY id DESC LIMIT ?', (limit,)); rows=cur.fetchall(); con.close(); return rows
