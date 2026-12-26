from dataclasses import dataclass

from common import Opcode
from machine.alu import AluOp, Flags, alu, u32

from machine.multi.multi_cu import RETURN_REG
from machine.pipeline.stages_dto import ExMem, IdEx, IfId, MemWb
from machine.signals import AddrMuxSignals, AluLeftMux, AluRightMux, IEMux, MemSize, PCMuxSignals, RFWriteSignals


BYTE_MASK = 0xFF
# TODO в config

MEM_SIZE = 4096
PORT_IN = 0x80
PORT_OUT = 0x84
VECTOR = 0x04


class RegisterFile:
    def __init__(self) -> None:
        self.regs: list[int] = [0] * 16

    def read(self, n: int) -> int:
        return 0 if n == 0 else self.regs[n]

    def write(self, n: int, val: int) -> None:
        if n != 0:
            self.regs[n] = u32(val)

    def rf_dump(self) -> list[int]:
        return self.regs


class Memory:
    def __init__(
        self,
        size: int = MEM_SIZE,
        *,
        input_port: int = 0,
        port_in: int = PORT_IN,
        port_out: int = PORT_OUT,
    ) -> None:

        self.memory: list[int] = [0] * size
        self.input_port = input_port & BYTE_MASK
        self.output_port: list[int] = []
        self.port_in = port_in
        self.port_out = port_out

        self.mem_read_data = 0
        self.mem_rdy = False

        self.io_log: list[str] = []

    def _check_ram_address(self, addr: int) -> None:
        if not 0 <= addr < len(self.memory):
            msg = f"Адрес вне памяти: {addr:#x}"
            raise IndexError(msg)

    def read_byte(self, addr: int) -> int:
        if addr == self.port_in:
            return self.input_port

        self._check_ram_address(addr)
        return self.memory[addr]

    def write_byte(self, addr: int, data: int) -> None:
        if addr == self.port_out:
            ch = data & BYTE_MASK
            display = chr(ch) if 32 <= ch < 127 else f"\\x{ch:02x}"
            self.io_log.append(f"output {display!r}")
            self.output_port.append(ch)
            return

        self._check_ram_address(addr)
        self.memory[addr] = data & BYTE_MASK

    def read_word(self, addr: int) -> int:
        return sum(self.read_byte(addr + i) << (8 * i) for i in range(4))

    def write_word(self, addr: int, data: int) -> None:
        for i in range(4):
            self.write_byte(addr + i, data >> (8 * i))

    def read(self, addr: int, size: MemSize) -> None:
        if size == MemSize.BYTE:
            self.mem_read_data = self.read_byte(addr)
        else:
            self.mem_read_data = self.read_word(addr)
        self.mem_rdy = True

    def write(self, addr: int, size: MemSize, data: int) -> None:
        if size == MemSize.BYTE:
            self.write_byte(addr, data)
        else:
            self.write_word(addr, data)
        self.mem_rdy = True

    def load_bytes(self, data: bytes, start: int = 0) -> None:
        end = start + len(data)
        if start < 0 or end > len(self.memory):
            msg = f"Программа не помещается в память: {start:#x}..{end:#x}"
            raise ValueError(msg)
        self.memory[start:end] = data

    def mem_dump(self) -> list[int]:
        return self.memory
    
    
class PipelineDatapath:
    def __init__(self, mem_size: int = MEM_SIZE) -> None:
        self.mem = Memory(mem_size)
        self.rf = RegisterFile()
        self.pc = 0
        self.ie = 1
        
        self.pc4 = 0
        
        self.if_id = IfId()
        self.id_ex = IdEx()
        self.ex_mem = ExMem()
        self.mem_wb = MemWb()
        
        self.if_id_next = IfId()
        self.id_ex_next = IdEx()
        self.ex_mem_next = ExMem()
        self.mem_wb_next = MemWb()
        
        self.pc_mux_to_pc_bus = 0
        self.addr_mux_to_mem_bus = 0
        self.write_mux_to_rf_bus = 0
        self.right_alu_mux_to_alu_bus = 0
        self.alu_result_bus = 0
        self.mem_result_bus = 0
        
        self.rs1_bus = 0
        self.rs2_bus = 0
        self.rd_bus = 0

        self.rs1_val_bus = 0
        self.rs2_val_bus = 0
        self.rd_val_bus = 0
        
        self.ei_bus = 0
        
        self.alu_flags_bus =  Flags()
        
    def begin_tick(self) -> None:
        self.mem.mem_rdy = False
        self.pc4 = u32(self.pc + 4)
        
        
    def alu_exec(self, operation: AluOp) -> None:
        result, flags = alu(operation, self.id_ex.rs1_val, self.right_alu_mux_to_alu_bus)
        self.alu_result_bus = result
        self.alu_flags_bus = flags
        
        
    def branch_cmp(self, br: Opcode) -> bool:
        
        f = self.alu_flags_bus
        
        match (br):
            case Opcode.BEQ:
                return f.Z
            case Opcode.BNE:
                return not f.Z
            case Opcode.BLT:
                return f.N != f.V
            case Opcode.BLTU:
                return not f.C
            case Opcode.BGE:
                return f.N == f.V
            case Opcode.BGEU:
                return f.C
            case _:
                return False
        
    def pc_mux(self, sel_pc: PCMuxSignals) -> None:
        match (sel_pc):
            case (PCMuxSignals.PC4):
                self.pc_mux_to_pc_bus = self.pc4
            case (PCMuxSignals.ALU):
                self.pc_mux_to_pc_bus = self.alu_result_bus
            case (PCMuxSignals.VECTOR):
                self.pc_mux_to_pc_bus = VECTOR
            case (PCMuxSignals.TARGET):
                self.pc_mux_to_pc_bus = self.id_ex.imm
    
    def addr_mem_mux(self, sel_addr: AddrMuxSignals) -> None:
        match (sel_addr):
            case (AddrMuxSignals.ALU):
                self.addr_mux_to_mem_bus = self.ex_mem.alu
            case (AddrMuxSignals.PC):
                self.addr_mux_to_mem_bus = self.pc
         
                
    def write_rf_mux(self, sel_write: RFWriteSignals) -> None:

        match sel_write:
            case RFWriteSignals.ALU:
                self.write_mux_to_rf_bus = self.mem_wb.alu
            case RFWriteSignals.PC4:
                self.write_mux_to_rf_bus = self.mem_wb.pc4
            case RFWriteSignals.MEM:
                self.write_mux_to_rf_bus = self.mem_wb.mem
            case RFWriteSignals.PC:
                self.write_mux_to_rf_bus = self.pc
                
                
    def right_alu_mux(self, sel_r_alu: AluRightMux) -> None:
        match (sel_r_alu):
            case (AluRightMux.RS2_VAL):
                self.right_alu_mux_to_alu_bus = self.id_ex.rs2_val
            case (AluRightMux.IMM):
                self.right_alu_mux_to_alu_bus = self.id_ex.imm

        
    def if_id_latch(self, *, hold:bool, flush:bool):
        if flush:
            self.if_id = IfId()
        elif not hold:
            self.if_id = self.if_id_next
        self.if_id_next = IfId()
        
    def id_ex_latch(self, *, flush:bool):
        if flush:
            self.id_ex = IdEx()
        else:
            self.id_ex = self.id_ex_next
        self.id_ex_next = IdEx()
        
    def ex_mem_latch(self) -> None:
        self.ex_mem = self.ex_mem_next
        self.ex_mem_next = ExMem()

    def mem_wb_latch(self) -> None:
        self.mem_wb = self.mem_wb_next
        self.mem_wb_next = MemWb()
        
    def pc_latch(self) -> None:
        self.pc = self.pc_mux_to_pc_bus
    
    def mem_read(self, size: MemSize) -> None:
        self.mem.read(self.addr_mux_to_mem_bus, size)
        self.mem_result_bus = self.mem.mem_read_data
        
    def mem_write(self, size: MemSize) -> None:
        self.mem.write(self.addr_mux_to_mem_bus, size, self.ex_mem.rd_val)
    
    def rf_read(self) -> None:
        self.rs1_val_bus = self.rf.read(self.rs1_bus)
        self.rs2_val_bus = self.rf.read(self.rs2_bus)
        self.rd_val_bus = self.rf.read(self.rd_bus)

    def rf_write(self, irq: bool = False) -> None:
        rd = RETURN_REG if irq else self.mem_wb.rd
        self.rf.write(rd, self.write_mux_to_rf_bus)
        
    def ei_mux(self, sel_ie: IEMux) -> None:
        if sel_ie == IEMux.LOAD_0:
            self.ei_bus = 0
        else:
            self.ei_bus = 1

    def ei_latch(self) -> None:
        self.ie = self.ei_bus