from __future__ import annotations

from instagrid2025.slicer import generate_publication_order


def test_order_sequence_3x3() -> None:
    order = generate_publication_order(3, 3)
    assert order[0] == (2, 2)
    assert order[-1] == (0, 0)
    assert len(order) == 9


def test_order_sequence_rectangular() -> None:
    order = generate_publication_order(4, 2)
    # rows=2 -> bottom row is r=1, right-most c=3
    assert order[0] == (1, 3)
    assert order[-1] == (0, 0)
    assert len(order) == 8
