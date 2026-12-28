import pytest

from machine.machine import Machine
from translate.translator import assemble, link, translate


@pytest.mark.golden_test("golden/*.yaml")
def test_program(golden) -> None:  # noqa: ANN001
    source = golden["in_source"]
    if isinstance(source, str):
        code, listing = translate(source)
    else:
        modules = [assemble(text, name) for name, text in source.items()]
        code, listing = link(modules)

    multi = Machine()
    pipeline = Machine(pipeline=True)

    for machine in (multi, pipeline):
        machine.load_program(code)
        machine.load_interrupt([(tick, value) for tick, value in golden["in_stdin"]])

    m = multi.run()
    p = pipeline.run()

    assert m.output == p.output

    for result in (m, p):
        assert len(result.log_with_states) == result.ticks
        for event in ("input", "output"):
            marker = f" | IO: {event} "
            assert result.log_with_states_truncated.count(marker) == int(
                any(marker in line for line in result.log_with_states)
            )

    log = p.log_with_states

    raw_stalls = sum("HAZARD=RAW" in line for line in log)

    structural_stalls = sum("HAZARD=STRUCTURAL" in line for line in log)

    control_hazards = sum("HAZARD=CONTROL" in line for line in log)

    performance = {
        "multi": {
            "ticks": m.ticks,
            "instructions": m.instructions,
            "cpi": round(m.ticks / m.instructions, 2),
        },
        "pipeline": {
            "ticks": p.ticks,
            "instructions": p.instructions,
            "cpi": round(p.ticks / p.instructions, 2),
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
