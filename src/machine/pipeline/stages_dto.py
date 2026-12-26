from dataclasses import dataclass, field
from enum import Enum, auto

from common import Opcode
from machine.signals import Controls


@dataclass
class IfId:
    ir: int = 0
    pc4: int = 0
    valid: bool = False


@dataclass
class IdEx:
    opcode: Opcode = Opcode.NOP
    rs1: int = 0
    rs2: int = 0
    rd: int = 0
    rs1_val: int = 0
    rs2_val: int = 0
    rd_val: int = 0
    imm: int = 0
    pc4: int = 0
    valid: bool = False
    controls: Controls = field(default_factory=Controls)


@dataclass
class ExMem:
    opcode: Opcode = Opcode.NOP
    alu: int = 0
    rd_val: int = 0
    rd: int = 0
    pc4: int = 0
    valid: bool = False
    controls: Controls = field(default_factory=Controls)


@dataclass
class MemWb:
    opcode: Opcode = Opcode.NOP
    mem: int = 0
    alu: int = 0
    rd: int = 0
    pc4: int = 0
    valid: bool = False
    controls: Controls = field(default_factory=Controls)

@dataclass
class HazardSignals:
    hold_pc: bool = False
    hold_if_id: bool = False
    flush_if_id: bool = False
    flush_id_ex: bool = False
    fetch_enable: bool = True
    

class HazardType(Enum):
    NONE = auto()
    RAW = auto()
    STRUCTURAL = auto()
    CONTROL = auto()
    HALT = auto()