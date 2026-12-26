from machine.pipeline.pipeline_datapath import PipelineDatapath
from machine.pipeline.stages_dto import HazardSignals
from machine.signals import AluLeftMux, AluRightMux


class HazardUnit:
    def __init__(self, dp: PipelineDatapath):
        self.dp = dp

    def get_signals(self, redirect, irq_request):
    
        if self.control_hazard(redirect):
            return HazardSignals(
                flush_if_id=True,
                flush_id_ex=True,
                fetch_enable=False,
            )
        
        elif self.halt_pending():
            return HazardSignals(
                hold_pc=True,
                flush_if_id=True,
                fetch_enable=False
            )
                        
        elif self.data_hazard():
            return HazardSignals(
                hold_pc=True,
                hold_if_id=True,
                flush_id_ex=True,
                fetch_enable=False,
            )
            
        elif irq_request:
            return HazardSignals(
                hold_pc=True,
                fetch_enable=False,
                flush_if_id=True,
            )

            
        elif self.structural_hazard():    
            return HazardSignals(
                hold_pc=True,
                flush_if_id=True,
                fetch_enable=False
            )
        
        return HazardSignals()

    def data_hazard(self) -> bool:
        dp = self.dp
        inst = dp.id_ex_next
        
        if not inst.valid:
            return False
        
        ctrl = inst.controls
        sources = set()
        
        if ctrl.sel_l_alu == AluLeftMux.RS1_VAL:
            sources.add(inst.rs1)

        if ctrl.sel_r_alu == AluRightMux.RS2_VAL:
            sources.add(inst.rs2)

        if ctrl.mem_we:
            sources.add(inst.rd)
            
        for stage in (dp.id_ex, dp.ex_mem):
            if (
                stage.valid
                and stage.controls.rf_we
                and stage.rd != 0
                and stage.rd in sources
            ):
                return True
        
        return False
        
        
    def control_hazard(self, redirect) -> bool:
        return redirect is not None
        
    def structural_hazard(self) -> bool:
        dp = self.dp

        ex_mem = dp.ex_mem
        return ex_mem.valid and ex_mem.controls.mem_req
        
    def halt_pending(self) -> bool:
        dp = self.dp

        return any(
            stage.valid and stage.controls.halt
            for stage in (
                dp.id_ex_next,
                dp.id_ex,
                dp.ex_mem,
                dp.mem_wb,
            )
        )