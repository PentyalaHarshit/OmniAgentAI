class Observation:
    def __init__(self, source, data): self.source=source; self.data=data
    def to_dict(self): return {"source":self.source,"data":self.data}
