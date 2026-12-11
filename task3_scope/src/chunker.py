import re

from .models import Quote, TranscriptChunk

LINE_PATTERN = re.compile(r"^(?:(\d{1,2}:\d{2}(?::\d{2})?)\s*)?([^:]{1,80}):\s*(.+)$")


def chunk_transcript(transcript: str, chunk_size: int = 4, overlap: int = 1) -> list[TranscriptChunk]:
    lines = [line.strip() for line in transcript.splitlines() if line.strip()]
    chunks: list[TranscriptChunk] = []
    start = 0

    while start < len(lines):
        block = lines[start : start + chunk_size]
        quotes: list[Quote] = []
        text_lines: list[str] = []
        for line in block:
            match = LINE_PATTERN.match(line)
            if match:
                timestamp, speaker, text = match.groups()
                timestamp = timestamp or "00:00"
                quotes.append(Quote(speaker=speaker.strip(), timestamp=timestamp, text=text.strip()))
                text_lines.append(f"[{timestamp}] {speaker.strip()}: {text.strip()}")
            else:
                timestamp = "00:00"
                quotes.append(Quote(speaker="Unknown", timestamp=timestamp, text=line))
                text_lines.append(line)
        chunks.append(TranscriptChunk(index=len(chunks), text="\n".join(text_lines), quotes=quotes))
        if start + chunk_size >= len(lines):
            break
        start += chunk_size - overlap

    return chunks
