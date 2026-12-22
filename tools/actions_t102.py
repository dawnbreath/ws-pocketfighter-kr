"""Additional T102 input probes, without assuming that a special move triggered."""

from collections.abc import Iterator, Callable


def paths() -> Iterator[tuple[str, list[tuple[int, str]]]]:
    for side in ("r", "l"):
        for hit in ("a", "b"):
            yield side + hit, [(4, "d"), (4, "d" + side), (4, side + hit)]
            yield "up" + side + hit, [(13, "u" + side), (5, hit)]
    for hit in ("a", "b"):
        yield "upper" + hit, [(4, "r"), (4, "d"), (4, "dr" + hit)]
        yield "rush" + hit, [(4, "r"), (4, ""), (18, "r"), (6, "r" + hit)]
    yield "both", [(5, "ab")]
    yield "chain", [(36, "r"), (4, "a"), (6, ""), (4, "b"), (6, ""), (4, "a")]
    yield "guard", [(46, "r"), (42, "dl")]
    yield "throw", [(62, "r"), (8, "rb")]
    yield "counter", [(40, "r"), (16, "l"), (6, "ra")]
    yield "airboth", [(12, "ur"), (6, "ab")]


def run_inputs(
    step: Callable,
    state: Callable,
    load: Callable,
    record: Callable,
    *,
    dense: bool = False
) -> None:
    ready = state()
    for mode, pattern in paths():
        load(ready)
        keys = [key for length, key in pattern for _ in range(length)]
        for i in range(1, 97):
            step(1, keys[i - 1] if i <= len(keys) else "")
            if dense or i % 3 == 0:
                record(mode, i)
