import logging

import pytest
from ruamel.yaml.scalarstring import LiteralScalarString

from machine.machine import Machine
from translate.translator import translate


@pytest.mark.golden_test("golden/*.yaml")
def test_hello(golden, caplog) -> None:  # noqa: ANN001
    caplog.set_level(logging.DEBUG)

    code, listing = translate(golden["in_source"], "hello.asm")

    simulator = Machine()
    simulator.load_program(code)
    simulator.load_interrupt([(tick, value) for tick, value in golden["in_stdin"]])
    

    result = simulator.run()

    assert result.output == golden.out["out_output"]
    assert code == golden.out["out_code"]
    assert listing == golden.out["out_code_hex"]
    assert result.ticks == golden.out["out_ticks"]
    assert result.log_with_states_truncated == golden.out["out_log"]
