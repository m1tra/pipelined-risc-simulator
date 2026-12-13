from dataclasses import dataclass

from common import Opcode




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
    
@dataclass
class ExMem:
    opcode: Opcode = Opcode.NOP
    alu: int = 0
    rd_val: int = 0
    rd: int = 0
    pc4: int = 0
    valid: bool = False
    
@dataclass
class MemWb:
    opcode: Opcode = Opcode.NOP
    mem: int = 0
    alu: int = 0
    rd: int = 0
    pc4: int = 0
    valid: bool = False