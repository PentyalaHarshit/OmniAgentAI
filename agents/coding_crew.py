from crews.coding_crew import CodingCrew

class CodingAgentFacade:
    def __init__(self):
        self.crew = CodingCrew()

    def run(self, query: str, context: str = ""):
        return self.crew.run(query, context)
