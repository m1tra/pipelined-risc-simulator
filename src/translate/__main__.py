import argparse
from pathlib import Path

from translate.translator import assemble, link


def main() -> None:

    parser = argparse.ArgumentParser(description="translator")
    parser.add_argument("sources", nargs="+", type=Path, help="source files in link order")
    parser.add_argument("target", type=Path, help="target")
    parser.add_argument(
        "--listing",
        type=Path,
        default=None,
        help="listing (<addr> - <hex> - <mnemonic>)",
    )
    args = parser.parse_args()

    modules = [assemble(path.read_text(encoding="utf-8"), str(path)) for path in args.sources]
    code, listing = link(modules)

    args.target.parent.mkdir(parents=True, exist_ok=True)
    args.target.write_bytes(code)
    if args.listing:
        args.listing.write_text(listing, encoding="utf-8")


if __name__ == "__main__":
    main()
