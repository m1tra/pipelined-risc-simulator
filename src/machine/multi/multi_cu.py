from enum import Enum, auto

from common import Opcode
from isa import decode, mnemonic
from machine.alu import AluOp, Flags
from machine.multi.multi_datapath import Datapath
from machine.signals import (
    AddrMuxSignals,
    AluLeftMux,
    AluRightMux,
    Controls,
    IEMux,
    MemSize,
    PCMuxSignals,
    RFWriteSignals,
)
from machine.trace import Trace

ALU_MAP = {
    Opcode.ADD: AluOp.ADD,
    Opcode.SUB: AluOp.SUB,
    Opcode.MUL: AluOp.MUL,
    Opcode.DIV: AluOp.DIV,
    Opcode.AND: AluOp.AND,
    Opcode.OR: AluOp.OR,
    Opcode.XOR: AluOp.XOR,
    Opcode.SLL: AluOp.SLL,
    Opcode.SRL: AluOp.SRL,
    Opcode.SRA: AluOp.SRA,
}

BRANCHES = {
    Opcode.BEQ,
    Opcode.BNE,
    Opcode.BLT,
    Opcode.BGE,
    Opcode.BLTU,
    Opcode.BGEU,
}

LOAD_OPS = {Opcode.LW, Opcode.LBU}
STORE_OPS = {Opcode.SW, Opcode.SB}
INTERRUPT_OPS = {Opcode.EI, Opcode.DI, Opcode.IRET}

RETURN_REG = 14


class State(Enum):
    FETCH = auto()
    DECODE = auto()
    EXECUTION = auto()
    MEMORY = auto()
    BRANCH_TARGET = auto()
    WRITEBACK = auto()


class ControlUnit:
    def __init__(self, dp: Datapath) -> None:
        self.dp = dp
        self.tick = 0
        self.state = State.FETCH
        self.halted = False
        self.signals = Controls()

        self.compact_log: list[str] = []
        self.trace = Trace()

        self.intSchedule: list[tuple[int, int | str]] = []

        self.irq_pending: bool = False

        self.in_interrupt = False

    def poll_interrupts(self) -> None:
        while self.intSchedule and self.intSchedule[0][0] <= self.tick:
            _, ch = self.intSchedule.pop(0)
            self.irq_pending = True
            self.dp.mem.input_port = ch if isinstance(ch, int) else ord(ch)

            self.dp.mem.io_log.append(f"IRQ request {ch!r}")

    # много путей выполнения, много ветвлений
    def step(self) -> None:  # noqa: C901, PLR0912
        if self.halted:
            msg = "Процессор остановлен"
            raise StopIteration(msg)

        self.poll_interrupts()

        if self.state == State.FETCH and self.irq_pending and self.dp.ie:
            self.execute_controls(
                Controls(
                    irq=True,
                    ld_ie=True,
                    sel_ie=IEMux.LOAD_0,
                    rf_req=True,
                    rf_we=True,
                    sel_write=RFWriteSignals.PC,
                    ld_pc=True,
                    sel_pc=PCMuxSignals.VECTOR,
                )
            )

            self.irq_pending = False
            self.in_interrupt = True
            self.log_tick(irq_enter=True)
            self.tick += 1
            return

        self.dp.begin_tick()

        inst = decode(self.dp.ir)

        self.dp.rd = inst.rd
        self.dp.rs1 = inst.rs1
        self.dp.rs2 = inst.rs2
        self.dp.imm = inst.imm

        opcode: Opcode = inst.opcode

        match self.state:
            case State.FETCH:
                controls = self.fetch()
            case State.DECODE:
                controls = self.decode()
            case State.EXECUTION:
                controls = self.execution(opcode)
            case State.MEMORY:
                controls = self.memory(opcode)
            case State.BRANCH_TARGET:
                controls = self.branch_target(opcode, self.dp.flags)
            case State.WRITEBACK:
                controls = self.writeback(opcode)
            case _:
                raise AssertionError(self.state)

        self.signals = controls
        self.execute_controls(controls)

        if self.state == State.WRITEBACK and opcode == Opcode.IRET:
            self.in_interrupt = False

        if self.state == State.FETCH:
            self.compact_log.append(f"t{self.tick:04d} PC=0x{self.dp.pc:04x} {mnemonic(self.dp.ir)}")

        self.log_tick(retired=controls.halt or self.state in (State.WRITEBACK, State.BRANCH_TARGET))
        self.tick += 1

        if controls.halt:
            self.halted = True
        else:
            self.state = self.next_state(opcode)

    def log_tick(self, *, retired: bool = False, irq_enter: bool = False) -> None:
        dp = self.dp
        registers = ", ".join(f"r{i}={value:x}" for i, value in enumerate(dp.rf.regs) if value) or "-"
        state = "IRQ_ENTER" if irq_enter else self.state.name
        instruction = "-" if irq_enter else f"0x{dp.ir:08x}   {mnemonic(dp.ir)}"
        line = (
            f"TICK {self.tick:4d}   STATE={state:<13}   PC=0x{dp.pc:04x}   IR={instruction}   "
            f"IRQ={int(self.irq_pending)} | IE={dp.ie} | IN_INT={int(self.in_interrupt)} | RF: {registers}"
        )
        self.compact_log.extend(f"t{self.tick:04d} {event}" for event in dp.mem.io_log)
        if irq_enter:
            self.compact_log.append(f"t{self.tick:04d} IRQ enter handler")
        self.trace.record(line, dp.mem.io_log, retired=retired, irq_enter=irq_enter)

    # много  return
    def next_state(self, opcode: Opcode) -> State:  # noqa: PLR0911
        match self.state:
            case State.FETCH:
                return State.DECODE

            case State.DECODE:
                return State.EXECUTION

            case State.EXECUTION:
                if opcode in LOAD_OPS or opcode in STORE_OPS:
                    return State.MEMORY

                if opcode in BRANCHES:
                    return State.BRANCH_TARGET

                return State.WRITEBACK

            case State.MEMORY:
                return State.WRITEBACK

            case State.BRANCH_TARGET:
                return State.FETCH

            case State.WRITEBACK:
                return State.FETCH

    def fetch(self) -> Controls:

        return Controls(
            ld_ir=True,
            sel_addr=AddrMuxSignals.PC,
            mem_req=True,
            mem_size=MemSize.WORD,
        )

    def decode(self) -> Controls:

        return Controls(rf_req=True, rf_we=False)

    def execution(self, opcode: Opcode) -> Controls:  # noqa: C901, PLR0911, PLR0912

        match opcode:
            # add rd,rs1,rs2
            case (
                Opcode.ADD
                | Opcode.SUB
                | Opcode.MUL
                | Opcode.DIV
                | Opcode.AND
                | Opcode.OR
                | Opcode.XOR
                | Opcode.SLL
                | Opcode.SRL
                | Opcode.SRA
            ):
                alu_op = ALU_MAP[opcode]
                return Controls(
                    operation=alu_op, sel_r_alu=AluRightMux.RS2_VAL, sel_l_alu=AluLeftMux.RS1_VAL, ld_flags=True
                )

            case Opcode.ADDI:
                alu_op = ALU_MAP[Opcode.ADD]
                return Controls(
                    operation=alu_op, sel_r_alu=AluRightMux.IMM, sel_l_alu=AluLeftMux.RS1_VAL, ld_flags=True
                )
            case Opcode.LUI:
                alu_op = AluOp.PASS_A
                return Controls(
                    operation=alu_op,
                    sel_r_alu=AluRightMux.IMM,
                )

            case Opcode.LW | Opcode.LBU:
                alu_op = ALU_MAP[Opcode.ADD]
                return Controls(
                    operation=alu_op,
                    sel_r_alu=AluRightMux.IMM,
                    sel_l_alu=AluLeftMux.RS1_VAL,
                )

            # sw rd, [rs1+off] - mem32[rs1 + off] <- rd
            case Opcode.SW | Opcode.SB:
                alu_op = ALU_MAP[Opcode.ADD]
                return Controls(
                    operation=alu_op,
                    sel_r_alu=AluRightMux.IMM,
                    sel_l_alu=AluLeftMux.RS1_VAL,
                )

            case Opcode.BEQ | Opcode.BNE | Opcode.BLT | Opcode.BGE | Opcode.BLTU | Opcode.BGEU:
                # jump b_t
                alu_op = ALU_MAP[Opcode.SUB]
                return Controls(
                    operation=alu_op, sel_r_alu=AluRightMux.RS2_VAL, sel_l_alu=AluLeftMux.RS1_VAL, ld_flags=True
                )
            case Opcode.J:
                return Controls(
                    operation=AluOp.PASS_B,
                    sel_r_alu=AluRightMux.IMM,
                )
            # `call label` - `ra <- PC + 4`, затем `PC <- addr(label)` (вызов процедуры)
            case Opcode.CALL:
                return Controls(
                    operation=AluOp.PASS_B,
                    sel_r_alu=AluRightMux.IMM,
                )

            case Opcode.RET:
                return Controls(
                    operation=AluOp.PASS_A,
                    sel_l_alu=AluLeftMux.RS1_VAL,
                )

            case Opcode.NOP:
                return Controls()

            case Opcode.EI:
                return Controls(ld_ie=True, sel_ie=IEMux.LOAD_1)

            case Opcode.DI:
                return Controls(ld_ie=True, sel_ie=IEMux.LOAD_0)

            case Opcode.IRET:
                return Controls(ld_ie=True, sel_ie=IEMux.LOAD_1, sel_l_alu=AluLeftMux.RS1_VAL, operation=AluOp.PASS_A)

            case Opcode.HALT:
                return Controls(halt=True)

            case _:
                msg = f"Неизвестный opcode: {opcode}"
                raise ValueError(msg)

    def memory(self, opcode: Opcode) -> Controls:
        match opcode:
            case Opcode.SW:
                return Controls(
                    mem_req=True,
                    mem_we=True,
                    sel_addr=AddrMuxSignals.ALU,
                    mem_size=MemSize.WORD,
                )

            case Opcode.SB:
                return Controls(
                    mem_req=True,
                    mem_we=True,
                    sel_addr=AddrMuxSignals.ALU,
                    mem_size=MemSize.BYTE,
                )

            case Opcode.LW:
                return Controls(
                    mem_req=True,
                    mem_we=False,
                    sel_addr=AddrMuxSignals.ALU,
                    mem_size=MemSize.WORD,
                )

            case Opcode.LBU:
                return Controls(
                    mem_req=True,
                    mem_we=False,
                    sel_addr=AddrMuxSignals.ALU,
                    mem_size=MemSize.BYTE,
                )

            case _:
                msg = f"{opcode} doesn't work with mem"
                raise ValueError(msg)

    def branch_target(self, opcode: Opcode, flags: Flags) -> Controls:

        match opcode:
            case Opcode.BEQ:
                taken = flags.Z

            case Opcode.BNE:
                taken = not flags.Z

            case Opcode.BLT:
                taken = flags.N != flags.V

            case Opcode.BGE:
                taken = flags.N == flags.V

            case Opcode.BLTU:
                taken = not flags.C

            case Opcode.BGEU:
                taken = flags.C

        return Controls(
            operation=AluOp.PASS_B,
            sel_r_alu=AluRightMux.IMM,
            ld_pc=True,
            sel_pc=(PCMuxSignals.ALU if taken else PCMuxSignals.PC4),
        )

    def writeback(self, opcode: Opcode) -> Controls:

        match opcode:
            case (
                Opcode.ADD
                | Opcode.SUB
                | Opcode.MUL
                | Opcode.DIV
                | Opcode.AND
                | Opcode.OR
                | Opcode.XOR
                | Opcode.SLL
                | Opcode.SRL
                | Opcode.SRA
                | Opcode.ADDI
                | Opcode.LUI
            ):
                return Controls(
                    rf_we=True, rf_req=True, ld_pc=True, sel_pc=PCMuxSignals.PC4, sel_write=RFWriteSignals.ALU
                )
            case Opcode.LW | Opcode.LBU:
                return Controls(
                    rf_req=True, rf_we=True, ld_pc=True, sel_pc=PCMuxSignals.PC4, sel_write=RFWriteSignals.MEM
                )

            case Opcode.SW | Opcode.SB | Opcode.NOP | Opcode.EI | Opcode.DI:
                return Controls(
                    ld_pc=True,
                    sel_pc=PCMuxSignals.PC4,
                )

            case Opcode.CALL:
                return Controls(
                    rf_req=True,
                    rf_we=True,
                    sel_write=RFWriteSignals.PC4,
                    ld_pc=True,
                    sel_pc=PCMuxSignals.ALU,
                )

            case Opcode.J:
                return Controls(
                    ld_pc=True,
                    sel_pc=PCMuxSignals.ALU,
                )

            case Opcode.RET | Opcode.IRET:
                return Controls(
                    ld_pc=True,
                    sel_pc=PCMuxSignals.ALU,
                )
        msg = f"Неизвестный opcode для writeback: {opcode}"
        raise ValueError(msg)

    def execute_controls(self, c: Controls) -> None:  # noqa: C901, PLR0912
        dp = self.dp

        if c.irq:
            self.execute_irq(c)
            return

        # alu
        if c.sel_r_alu is not None:
            dp.right_alu_mux(c.sel_r_alu)
        if c.sel_l_alu is not None:
            dp.left_alu_mux(c.sel_l_alu)

        if c.operation is not None:
            dp.alu_exec(c.operation, ld_flags=c.ld_flags)

        # mem
        if c.mem_req:
            if c.sel_addr is None or c.mem_size is None:
                msg = "Memory controls are missing address or size signals"
                raise ValueError(msg)

            dp.addr_mux(c.sel_addr)

            if c.mem_we:
                dp.mem_write(c.mem_size)
            else:
                dp.mem_read(c.mem_size)

        # pc
        if c.ld_pc:
            if c.sel_pc is None:
                msg = "Program-counter control is missing its selector"
                raise ValueError(msg)
            dp.pc_mux(c.sel_pc)
            dp.pc_latch()

        # ir
        if c.ld_ir:
            dp.ir_latch()

        # rf
        if c.rf_req:
            if c.rf_we:
                if c.sel_write is None:
                    msg = "Register write control is missing its selector"
                    raise ValueError(msg)
                dp.write_rf_mux(c.sel_write)
                dp.write_rf()
            else:
                dp.rs1_mux()
                dp.rs2_mux()
                dp.read_rf_rd()

        if c.ld_ie:
            if c.sel_ie is None:
                msg = "Interrupt-enable control is missing its selector"
                raise ValueError(msg)
            dp.ei_mux(c.sel_ie)
            dp.ei_latch()

    def execute_irq(self, c: Controls) -> None:
        if c.sel_ie is None or c.sel_write is None or c.sel_pc is None:
            msg = "IRQ controls are missing required signals"
            raise ValueError(msg)

        dp = self.dp
        dp.ei_mux(c.sel_ie)
        dp.ei_latch()
        dp.rd = RETURN_REG
        dp.write_rf_mux(c.sel_write)
        dp.write_rf()
        dp.pc_mux(c.sel_pc)
        dp.pc_latch()
