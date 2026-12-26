import logging
from dataclasses import dataclass, field

from machine.multi.multi_cu import ControlUnit
from machine.multi.multi_datapath import Datapath
from machine.pipeline.pipeline_cu import PipelineControlUnit
from machine.pipeline.pipeline_datapath import PipelineDatapath

logger = logging.getLogger(__name__)


@dataclass
class SimulationResult:
    output: str
    ticks: int
    log: list[str] = field(default_factory=list)
    log_with_states: list[str] = field(default_factory=list)
    log_with_states_truncated: list[str] = field(default_factory=list)
    regs: list[int] = field(default_factory=list)
    mem: list[int] = field(default_factory=list)


class Machine:
    def __init__(self, *, pipeline: bool = False) -> None:
        if pipeline:
            self.dp = PipelineDatapath()
            self.cu = PipelineControlUnit(self.dp)
        else:
            self.dp = Datapath()
            self.cu = ControlUnit(self.dp)
            
    def load_program(self, program: bytes, start: int = 0) -> None:
        self.dp.mem.load_bytes(program, start)

    def load_interrupt(self, schedule: list[tuple[int, int | str]]) -> None:
        self.cu.intSchedule = schedule

    def run(self, max_ticks: int = 100_00) -> SimulationResult:
        for _ in range(max_ticks):
            if self.cu.halted:
                break
            self.cu.step()
        else:
            msg = f"limit max = {max_ticks} ticks"
            raise RuntimeError(msg)

        mem = self.dp.mem
        state_log = self.cu.log_with_states
        truncated = (
            state_log
            if len(state_log) <= 100
            else state_log[:50] + ["--- [TRUNCATED] ---"] + state_log[-50:]
        )

        t_as_str = "\n".join(truncated)
        
        result = SimulationResult(
            output="".join(chr(c) if isinstance(c, int) else c for c in mem.output_port),
            ticks=self.cu.tick,
            log=self.cu.compact_log,
            log_with_states=self.cu.log_with_states,
            log_with_states_truncated=t_as_str,
            regs=self.dp.rf.regs.copy(),
            mem=mem.memory.copy(),
        )

        logger.info("simulation finished: %d ticks, output: %r", result.ticks, result.output)
        return result
