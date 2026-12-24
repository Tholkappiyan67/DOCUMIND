from app.summarizer import make_batches, summarize


def test_batches_keep_all_text_in_order():
    batches = make_batches(["a b", "c d", "e f"], max_words=4)
    assert batches == ["a b\n\nc d", "e f"]


def test_long_document_ends_with_one_answer():
    long_reply = "word " * 1000              # even long notes must shrink
    result = summarize(["text " * 150] * 40, llm=lambda s, u: long_reply)
    assert result == long_reply