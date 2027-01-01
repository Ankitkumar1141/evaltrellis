from evaltrellis.engine.text import sentences


def test_closing_delimiters():
    assert sentences('She said "Yes." Then left.') == ['She said "Yes."', "Then left."]
    assert sentences("(See appendix.) Next.") == ["(See appendix.)", "Next."]
    assert sentences("Dr. Lee arrived.") == ["Dr. Lee arrived."]
