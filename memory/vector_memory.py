class VectorMemory:
    def __init__(self): self.mem=[]
    def add(self,text): self.mem.append(text)
    def search(self,query): return [m for m in self.mem if any(w in m.lower() for w in query.lower().split())]
