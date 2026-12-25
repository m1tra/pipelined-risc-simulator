from machine.pipeline.pipeline_datapath import PipelineDatapath


class HazardUnit:
    def __init__(self, dp: PipelineDatapath):
        self.dp = dp

    def get_signals(self):
        pass

    def data_hazard(self) -> bool:
        pass

    def structural_hazard(self) -> bool:
        pass

    def halt_pending(self) -> bool:
        pass