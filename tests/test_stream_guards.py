from src.agent import _chunk_text


class Delta:
    content = "99 dollars"


class Chunk:
    delta = Delta()


def test_chunk_text_reads_livekit_delta_content():
    assert _chunk_text(Chunk()) == "99 dollars"
