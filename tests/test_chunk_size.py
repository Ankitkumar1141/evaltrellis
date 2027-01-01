import pytest

from evaltrellis.engine.text import chunk


@pytest.mark.parametrize("size", [0, -1])
def test_invalid_passage_size(size):
    with pytest.raises(ValueError, match="target_words"):
        chunk("one two three", target_words=size)
    assert [p.text for p in chunk("one two", target_words=1)] == ["one", "two"]
