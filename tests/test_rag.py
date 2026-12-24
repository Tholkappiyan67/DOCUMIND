from app.rag import NOT_FOUND, answer


class FakeStore:
    def __init__(self, hits):
        self.hits = hits

    def search(self, question, document_id, top_k):
        return self.hits


HIT = {"text": "CO2 fell 22.4%.", "source": "a.pdf", "location": "page 5"}


def test_answer_keeps_sources():
    result = answer("q", "id", FakeStore([HIT]), llm=lambda s, u: "22.4%")
    assert result["sources"] == [HIT]


def test_not_found_has_no_sources():
    result = answer("q", "id", FakeStore([HIT]), llm=lambda s, u: NOT_FOUND)
    assert result["sources"] == []


def test_no_passages_skips_the_model():
    result = answer("q", "id", FakeStore([]), llm=None)
    assert result["answer"] == NOT_FOUND


def test_follow_up_uses_the_previous_question():
    seen = []

    class Recorder(FakeStore):
        def search(self, question, document_id, top_k):
            seen.append(question)
            return self.hits

    past = [{"question": "Where is NTHU?", "answer": "Taiwan."}]
    answer("which city?", ["a", "b"], Recorder([HIT]), lambda s, u: "x", past)
    assert seen == ["Where is NTHU? which city?"] * 2
