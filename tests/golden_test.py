import logging

import pytest
from ruamel.yaml.scalarstring import LiteralScalarString

from machine.machine import Machine
from translate.translator import translate


@pytest.mark.golden_test("golden/*.yaml")
def test_hello(golden, caplog) -> None:  # noqa: ANN001
    code, listing = translate(golden["in_source"], "hello.asm")
    
    multi = Machine()
    pipeline = Machine(pipeline=True)
    
    for machine in (multi, pipeline):
        machine.load_program(code)
        machine.load_interrupt([
            (tick, value) for tick, value in golden["in_stdin"]
        ])

    m = multi.run()
    p = pipeline.run()
    
    assert m.output == p.output
    
    m_count = sum(
        "STATE=DECODE " in line
        for line in m.log_with_states
    )
    
    p_count = sum(
        " | WB=" in line and " | WB=-" not in line
        for line in p.log_with_states
    )

    log = p.log_with_states
    
    raw_stalls = sum(
        "HAZARD=RAW" in line for line in log
    )

    structural_stalls = sum(
        "HAZARD=STRUCTURAL" in line and "IRQ=1 | IE=1" not in line
        for line in log
    )

    control_hazards = sum(
        "HAZARD=CONTROL" in line for line in log
    )
    
    performance = {
        "multi": {
            "ticks": m.ticks,
            "instructions": m_count,
            "cpi": round(m.ticks / m_count, 2),
        },
        "pipeline": {
            "ticks": p.ticks,
            "instructions": p_count,
            "cpi": round(p.ticks / p_count, 2),
            "raw_stalls": raw_stalls,
            "structural_stalls": structural_stalls,
            "control_hazards": control_hazards,
        },
        "speedup": round(m.ticks / p.ticks, 2),
    }
    
    assert code == golden.out["out_code"]
    assert listing == golden.out["out_code_hex"]
    assert m.output == golden.out["out_output"]
    assert performance == golden.out["performance"]
    assert m.log_with_states_truncated == golden.out["out_log_multi"]
    assert p.log_with_states_truncated == golden.out["out_log_pipeline"]
    