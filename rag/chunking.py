def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        piece = text[start:end]
        if end < len(text):
            break_at = piece.rfind("\n\n")
            if break_at < chunk_size // 2:
                break_at = piece.rfind("\n")
            if break_at < chunk_size // 2:
                break_at = piece.rfind(" ")
            if break_at > 0:
                piece = piece[:break_at]
                end = start + break_at
        chunks.append(piece.strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]
