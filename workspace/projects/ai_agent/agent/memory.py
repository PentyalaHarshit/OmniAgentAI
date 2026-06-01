class Memory:
    def __init__(self):
        self.messages: list[tuple[str, str]] = []

    def add(self, role: str, content: str):
        self.messages.append((role, content))

    def context(self, limit: int = 6) -> str:
        return "\n".join(f"{r}: {c}" for r, c in self.messages[-limit:])
