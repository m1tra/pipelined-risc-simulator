import logging

logger = logging.getLogger(__name__)

EDGE_LINES = 50
IRQ_INSTRUCTIONS = 3


class Trace:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.retired_ticks: list[int] = []
        self._before_irq: int | None = None
        self._first_io: dict[str, int] = {}
        self._short_lines: dict[int, str] = {}

    def record(self, line: str, events: list[str], *, retired: bool = False, irq_enter: bool = False) -> None:
        tick = len(self.lines)
        if irq_enter and self._before_irq is None:
            self._before_irq = len(self.retired_ticks)
        if retired:
            self.retired_ticks.append(tick)

        if events:
            short = line
            for event in events:
                annotation = f" | IO: {event}"
                line += annotation
                kind = event.partition(" ")[0]
                if kind not in self._first_io:
                    self._first_io[kind] = tick
                    short += annotation
            self._short_lines[tick] = short
            events.clear()

        self.lines.append(line)
        logger.debug("%s", line)

    def truncated(self) -> str:
        size = len(self.lines)
        keep = set(range(min(EDGE_LINES, size)))
        keep.update(range(max(0, size - EDGE_LINES), size))
        keep.update(self._first_io.values())

        n = self._before_irq
        if n is not None:
            start = self.retired_ticks[n - IRQ_INSTRUCTIONS - 1] + 1 if n > IRQ_INSTRUCTIONS else 0
            end = n + IRQ_INSTRUCTIONS
            stop = self.retired_ticks[end - 1] + 1 if end <= len(self.retired_ticks) else size
            keep.update(range(start, stop))

        result = []
        previous = -1
        for tick in sorted(keep):
            if tick > previous + 1:
                result.append("--- [TRUNCATED] ---")
            result.append(self._short_lines.get(tick, self.lines[tick]))
            previous = tick
        return "\n".join(result)
