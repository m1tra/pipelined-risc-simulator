from __future__ import annotations

from typing import TYPE_CHECKING

from isa import mnemonic
from machine.pipeline.stages_dto import HazardSignals
from machine.signals import PCMuxSignals

if TYPE_CHECKING:
    from machine.pipeline.pipeline_cu import PipelineControlUnit

import logging

logger = logging.getLogger(__name__)

def log_tick(
    cu: PipelineControlUnit,
    hazards: HazardSignals,
    redirect: PCMuxSignals | None,
) -> None:
    dp = cu.dp

    registers = ", ".join(
        f"r{i}={value:x}"
        for i, value in enumerate(dp.rf.regs)
        if value
    ) or "-"

    if_state = f"0x{dp.if_id_next.ir:08x}" if dp.if_id_next.valid else "-"
    id_state = mnemonic(dp.if_id.ir) if dp.if_id.valid else "-"
    ex_state = dp.id_ex.opcode.name if dp.id_ex.valid else "-"
    mem_state = dp.ex_mem.opcode.name if dp.ex_mem.valid else "-"
    wb_state = dp.mem_wb.opcode.name if dp.mem_wb.valid else "-"

    if redirect is not None:
        hazard = "CONTROL"
    elif cu.hazard_unit.halt_pending():
        hazard = "HALT"
    elif hazards.hold_if_id:
        hazard = "RAW"
    elif not hazards.fetch_enable:
        hazard = "STRUCTURAL"
    else:
        hazard = "-"

    log_entry = (
        f"TICK {cu.tick:4d} | "
        f"PC=0x{dp.pc:04x} | "
        f"IF={if_state:<20} | "
        f"ID={id_state:<20} | "
        f"EX={ex_state:<6} | "
        f"MEM={mem_state:<6} | "
        f"WB={wb_state:<6} | "
        f"HAZARD={hazard:<10} | "
        f"IRQ={int(cu.irq_pending)} | "
        f"IE={dp.ie} | "
        f"IN_INT={int(cu.in_interrupt)} | "
        f"RF: {registers}"
    )

    for event in dp.mem.io_log:
        log_entry += f" | IO: {event}"

    dp.mem.io_log.clear()
    
    cu.log_with_states.append(log_entry)
    logger.debug("%s", log_entry)