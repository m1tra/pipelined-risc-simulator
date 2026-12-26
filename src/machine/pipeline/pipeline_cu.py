
from common import Opcode
from isa import decode
from machine.alu import AluOp
from machine.multi.multi_cu import ALU_MAP, RETURN_REG
from machine.pipeline.hazard_unit import HazardUnit
from machine.pipeline.pipeline_datapath import PipelineDatapath
from machine.pipeline.pipeline_logs import log_tick
from machine.pipeline.stages_dto import ExMem, HazardSignals, IdEx, IfId, MemWb
from machine.signals import AddrMuxSignals, AluLeftMux, AluRightMux, Controls, IEMux, MemSize, PCMuxSignals, RFWriteSignals

class PipelineControlUnit:
    def __init__(self, dp: PipelineDatapath):
        self.dp = dp
        self.tick = 0
        self.halted = False
        self.hazard_unit = HazardUnit(dp)
        
        self.compact_log: list[str] = []
        self.log_with_states: list[str] = []
        
        self.intSchedule: list[tuple[int, int | str]] = []
        self.irq_pending: bool = False
        self.in_interrupt: bool = False
        
    def step(self):
        
        dp = self.dp

        dp.begin_tick()
        
        self.poll_interrupts()
        
        if self.irq_pending and dp.ie and self.pipeline_empty():
            ctrl = Controls(
                    irq=True,
                    ld_ie=True,
                    sel_ie=IEMux.LOAD_0,
                    rf_req=True,
                    rf_we=True,
                    sel_write=RFWriteSignals.PC,
                    ld_pc=True,
                    sel_pc=PCMuxSignals.VECTOR,
                )
            self.do_int(ctrl)
            self.tick += 1
            return

        irq_request = self.irq_pending and bool(dp.ie)

        self.do_wb()
        self.do_mem()
        redirect = self.do_ex()
        self.do_id()
        
        hazards = self.hazard_unit.get_signals(redirect,irq_request)
        
        if hazards.fetch_enable:
            self.do_if()
            
        self.pc_control(redirect)
            
        log_tick(self, hazards, redirect)
        
        if not hazards.hold_pc:
            dp.pc_latch()

        if not hazards.hold_if_id:
            dp.if_id_latch(hold=hazards.hold_if_id, flush=hazards.flush_if_id)
            
        dp.id_ex_latch(flush=hazards.flush_id_ex)
        dp.ex_mem_latch()
        
        if dp.mem_wb.valid and dp.mem_wb.controls.ld_ie:
            dp.ei_latch()

        dp.mem_wb_latch()

        
        self.tick += 1
        
        
    def pipeline_empty(self) -> bool:
        dp = self.dp
    
        return not any((
            dp.if_id.valid,
            dp.id_ex.valid,
            dp.ex_mem.valid,
            dp.mem_wb.valid,
        ))    
    
    def poll_interrupts(self) -> None:
        dp = self.dp
        while self.intSchedule and self.intSchedule[0][0] <= self.tick:
            _, value = self.intSchedule.pop(0)
            byte = value if isinstance(value, int) else ord(value)
            dp.mem.input_port = byte & 0xFF
            self.irq_pending = True
            dp.mem.io_log.append(f"IRQ request {value!r}")
        
        

    def pc_control(self, redirect: PCMuxSignals | None) -> None:
        if redirect is not None:
            self.dp.pc_mux(redirect)
        else:
            self.dp.pc_mux(PCMuxSignals.PC4)
    
    def do_int(self, c: Controls) -> None:
        if c.sel_ie is None or c.sel_write is None or c.sel_pc is None:
            msg = "IRQ controls are missing required signals"
            raise ValueError(msg)

        dp = self.dp
        dp.ei_mux(c.sel_ie)
        dp.ei_latch()
        dp.write_rf_mux(c.sel_write)
        dp.rf_write(irq=c.irq)
        dp.pc_mux(c.sel_pc)
        dp.pc_latch()      
    
        self.irq_pending = False
        self.in_interrupt = True
    
    def do_if(self): 
        dp = self.dp
        dp.addr_mem_mux(AddrMuxSignals.PC)
        dp.mem_read(MemSize.WORD)
        
        dp.if_id_next = IfId(
            ir=dp.mem_result_bus, 
            pc4=dp.pc4, 
            valid=True,
        )
    
    def do_id(self):
        dp = self.dp
        if_id = dp.if_id
             
        if not if_id.valid:
            return None
        
        inst = decode(if_id.ir)
        
        ctrl = self.decode_controls(inst.opcode)
        
        dp.rs1_bus = inst.rs1
        dp.rs2_bus = inst.rs2
        dp.rd_bus = inst.rd
        
        dp.rf_read()
        
        dp.id_ex_next = IdEx(
            opcode=inst.opcode,
            controls=ctrl,
            rs1=inst.rs1,
            rs2=inst.rs2,
            rd=inst.rd,
            rs1_val=dp.rs1_val_bus,
            rs2_val=dp.rs2_val_bus,
            rd_val=dp.rd_val_bus,
            imm=inst.imm,
            pc4=if_id.pc4,
            valid= True
        )
        
        
    
    def do_ex(self):
                
        dp = self.dp
        id_ex = dp.id_ex
        
        if not id_ex.valid:
            return None
        
        ctrl = id_ex.controls
        
        if ctrl.sel_r_alu is not None:
            dp.right_alu_mux(ctrl.sel_r_alu)
            
        if ctrl.operation is not None:
            dp.alu_exec(ctrl.operation)
            
        not_taken = ctrl.branch is not None and not dp.branch_cmp(ctrl.branch)
        
        dp.ex_mem_next = ExMem(
            opcode=id_ex.opcode,
            controls=ctrl,
            alu = dp.alu_result_bus,
            rd_val = id_ex.rd_val,
            rd = id_ex.rd,
            pc4 = id_ex.pc4,
            valid = True
        )
        
        if not_taken:
            return None
        
        return ctrl.sel_pc
    
    def do_mem(self):
                        
        dp = self.dp
        ex_mem = dp.ex_mem
        
        if not ex_mem.valid:
            return None
        
        ctrl = ex_mem.controls
        
        if ctrl.sel_addr is not None:
            dp.addr_mem_mux(ctrl.sel_addr)
            
            
        if ctrl.mem_req:
            if ctrl.mem_we == True:
                dp.mem_write(ctrl.mem_size)
            else:
                dp.mem_read(ctrl.mem_size)
                
                
        dp.mem_wb_next = MemWb(
            opcode=ex_mem.opcode,
            controls=ctrl,
            mem = dp.mem_result_bus,
            alu = ex_mem.alu,
            rd = ex_mem.rd,
            pc4 = ex_mem.pc4,
            valid = True
        )
        
    
    def do_wb(self):
                        
        dp = self.dp
        mem_wb = dp.mem_wb
                
        if not mem_wb.valid:
            return None
        
        ctrl = mem_wb.controls
        
        if mem_wb.opcode == Opcode.IRET:
            self.in_interrupt = False
        
        if ctrl.halt == True:
            self.halted = True    
        
        if ctrl.ld_ie:
            dp.ei_mux(ctrl.sel_ie)
            
        if ctrl.sel_write is not None:
            dp.write_rf_mux(ctrl.sel_write)
            
        if ctrl.rf_req:
            if ctrl.rf_we:
                dp.rf_write()

        
    def decode_controls(self, opcode: Opcode) -> Controls:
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
            ):
                alu_op = ALU_MAP[opcode]
                
                return Controls(
                    # Ex
                    operation=alu_op,
                    sel_r_alu=AluRightMux.RS2_VAL,
                    sel_l_alu=AluLeftMux.RS1_VAL,
                    # WB
                    sel_write=RFWriteSignals.ALU,
                    rf_req=True,
                    rf_we=True,   
                )
            
            case Opcode.ADDI:
                alu_op = ALU_MAP[Opcode.ADD]
                return Controls(
                    # Ex
                    operation=alu_op, 
                    sel_r_alu=AluRightMux.IMM, 
                    sel_l_alu=AluLeftMux.RS1_VAL,
                    # WB
                    sel_write=RFWriteSignals.ALU,
                    rf_req=True,
                    rf_we=True,   
                )
                
            case Opcode.LUI:
                alu_op = AluOp.PASS_B
                return Controls(
                    # Ex
                    operation=alu_op,
                    sel_r_alu=AluRightMux.IMM,
                    # WB
                    sel_write=RFWriteSignals.ALU,
                    rf_req=True,
                    rf_we=True,  
                )
                
            case Opcode.LW | Opcode.LBU:
                alu_op = ALU_MAP[Opcode.ADD]
                return Controls(
                    # Ex
                    operation=alu_op,
                    sel_r_alu=AluRightMux.IMM,
                    sel_l_alu=AluLeftMux.RS1_VAL,
                    # Mem
                    mem_req=True,
                    mem_we=False,
                    sel_addr=AddrMuxSignals.ALU,
                    mem_size=MemSize.WORD if opcode == Opcode.LW else MemSize.BYTE,
                    # Wb
                    sel_write=RFWriteSignals.MEM,
                    rf_req=True,
                    rf_we=True
                )

            case Opcode.SW | Opcode.SB:
                alu_op = ALU_MAP[Opcode.ADD]
                return Controls(
                    # Ex
                    operation=alu_op,
                    sel_r_alu=AluRightMux.IMM,
                    sel_l_alu=AluLeftMux.RS1_VAL,                    
                    # Mem
                    mem_req=True,
                    mem_we=True,  
                    sel_addr=AddrMuxSignals.ALU,
                    mem_size=MemSize.WORD if opcode == Opcode.SW else MemSize.BYTE,                  
                )

            case Opcode.BEQ | Opcode.BNE | Opcode.BLT | Opcode.BGE | Opcode.BLTU | Opcode.BGEU:
                alu_op = ALU_MAP[Opcode.SUB]
                
                return Controls(
                    # Ex
                    operation=alu_op,
                    sel_r_alu=AluRightMux.RS2_VAL,
                    sel_l_alu=AluLeftMux.RS1_VAL,
                    branch=opcode,
                    sel_pc=PCMuxSignals.TARGET
                )
            # call label -> pc -> r15; label -> pc  |  `op[31:26] r15[25:22] addr20[19:0]`  
            case Opcode.CALL:
                return Controls(
                    # Ex
                    sel_pc=PCMuxSignals.TARGET,
                    # Wb
                    sel_write=RFWriteSignals.PC4,
                    rf_req=True,
                    rf_we=True
                )
            
            case Opcode.J:
                return Controls(
                    # Ex
                    sel_pc=PCMuxSignals.TARGET
                )
            #  `op[31:26] r15|r14[25:22]`   
            case Opcode.RET:
                return Controls(
                    # Ex
                    operation=AluOp.PASS_A,
                    sel_l_alu=AluLeftMux.RS1_VAL,
                    sel_pc=PCMuxSignals.ALU
                )
            #  `op[31:26] r15|r14[25:22]`   
            case Opcode.IRET:
                return Controls(
                    # Ex
                    ld_ie=True, 
                    sel_ie=IEMux.LOAD_1, 
                    sel_l_alu=AluLeftMux.RS1_VAL, 
                    operation=AluOp.PASS_A,
                    sel_pc=PCMuxSignals.ALU
                )
                

            case Opcode.NOP:
                return Controls()

            case Opcode.EI:
                return Controls(
                    ld_ie=True, 
                    sel_ie=IEMux.LOAD_1
                )

            case Opcode.DI:
                return Controls(
                    ld_ie=True, 
                    sel_ie=IEMux.LOAD_0
                )
            
            case Opcode.HALT:
                return Controls(halt=True)