from evaltrellis.engine.text import is_json


def test_json_numeric_constants():
    for value in ("NaN", "Infinity", "-Infinity"):
        assert not is_json(f'{{"score": {value}}}')
        assert not is_json(f"```json\n[{value}]\n```")
    assert is_json('{"text": "NaN", "score": 0.5}')
