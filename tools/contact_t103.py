"""Additional contact probes for T103. Each path starts after the same approach."""

from collections.abc import Callable, Iterator


def paths() -> Iterator[tuple[str, list[tuple[int, str]]]]:
    for hit in ("a", "b"):
        yield "repeat" + hit, [
            (4, hit),
            (12, ""),
            (4, hit),
            (12, ""),
            (4, hit),
            (12, ""),
            (4, hit),
        ]
        yield "crouch" + hit, [(6, "d"), (4, "d" + hit), (14, "d"), (4, "d" + hit)]
        yield "late" + hit, [(30, "r"), (5, "r" + hit), (12, ""), (5, "l" + hit)]
    yield "cross", [(20, "ur"), (5, "b"), (5, ""), (5, "a")]
    yield "wait", [(100, "")]


def run_contact(
    step: Callable, state: Callable, load: Callable, record: Callable
) -> None:
    step(44, "r")
    ready = state()
    for mode, pattern in paths():
        load(ready)
        keys = [k for frames, k in pattern for _ in range(frames)]
        for i in range(1, 101):
            step(1, keys[i - 1] if i <= len(keys) else "")
            record(mode, i)
