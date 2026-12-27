import argparse
import logging
from pathlib import Path

from ruamel.yaml import YAML

from machine.machine import Machine

def read_schedule(path: Path) -> list[tuple[int, int | str]]:
    yaml = YAML(typ="safe")
    data = yaml.load(path)
    return [(tick, value) for tick, value in data["in_stdin"]]



def main() -> None:
    parser = argparse.ArgumentParser(description="cpu model")
    parser.add_argument("binary", type=Path, help="code (.bin)")
    parser.add_argument("--log", type=Path, default=None, help="journal")
    parser.add_argument("--pipeline", action="store_true")
    parser.add_argument("--input", type=Path, help="interrupt schedule")

    args = parser.parse_args()

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if args.log:
        handlers.append(logging.FileHandler(args.log, mode="w", encoding="utf-8"))
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(message)s",
        handlers=handlers,
        force=True,
    )

    m = Machine(pipeline=args.pipeline)

    if args.input is not None:
        m.load_interrupt(read_schedule(args.input))

    m.load_program(args.binary.read_bytes())
    result = m.run()

    print("output:", repr(result.output))
    print("ticks:", result.ticks)
    print("--- compact log ---")
    print("\n".join(result.log))
    print(result.regs)


if __name__ == "__main__":
    main()
