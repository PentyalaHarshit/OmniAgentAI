class SimpleEmbedding:
    def embed(self, text: str):
        words=text.lower().split()
        return {w:words.count(w) for w in set(words)}
