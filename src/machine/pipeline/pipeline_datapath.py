from dataclasses import dataclass

from machine.alu import AluOp, Flags, alu, u32

from machine.pipeline.stages_dto import ExMem, IdEx, IfId, Latch, MemWb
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
    
    
class Datapath:
    def __init__(self, mem_size: int = MEM_SIZE) -> None:
        self.mem = Memory(mem_size)
        self.rf = RegisterFile()
        self.pc = 0
        self.ie = 1
        
        self.if_id = IfId()
        self.id_ex = IdEx()
        self.ex_mem = ExMem()
        self.mem_wb = MemWb()
        
        self.if_id_next = IfId()
        self.id_ex_next = IdEx()
        self.ex_mem_next = ExMem()
        self.mem_wb_next = MemWb()
        
    def if_id_latch(self, *, hold:bool, flush:bool):
        if flush:
            self.if_id = IfId()
        elif not hold:
            self.if_id = self.if_id_next
        self.if_id_next = IfId()
        
    def id_ex_latch(self, *, hold:bool, flush:bool):
        if flush:
            self.id_ex = IdEx()
        elif not hold:
            self.id_ex = self.id_ex_next
        self.id_ex_next = IdEx()
        
    def ex_mem_latch(self) -> None:
        self.ex_mem = self.ex_mem_next
        self.ex_mem_next = ExMem()

    def mem_wb_latch(self) -> None:
        self.mem_wb = self.mem_wb_next
        self.mem_wb_next = MemWb()
        
    
    
    
    
    