import pytest
from detection.normalize import normalize_text

@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Pa\u200by the fee", "Pay the fee"),
        ("𝐏𝐚𝐲 𝐫𝐞𝐠𝐢𝐬𝐭𝐫𝐚𝐭𝐢𝐨𝐧 𝐟𝐞𝐞", "Pay registration fee"),
        ("Ｐａｙ ｆｅｅ", "Pay fee"),
        ("pay\n\n   the    fee  ", "pay the fee"),
        ("", ""),
    ],
    ids=["zero-width", "bold-unicode", "full-width", "extra-whitespace", "empty"],
)
def test_normalize_text(raw, expected):
    assert normalize_text(raw) == expected