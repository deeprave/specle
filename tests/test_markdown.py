"""Behaviour of Markdown report formatting."""

import anyio

from specle.markdown import table


def test_table_keeps_special_characters_inside_the_cell() -> None:
    result = anyio.run(
        table, ["name", "detail"], [["example", "one | two\\three\nnext"]]
    )
    assert (
        result
        == "| name | detail |\n| --- | --- |\n| example | one \\| two\\\\three<br>next |"
    )
