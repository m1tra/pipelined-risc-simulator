import argparse
from pathlib import Path

from translate.translator import translate


def main():
    
    parser = argparse.ArgumentParser(description="translator")
    parser.add_argument("source", type=Path, help="source code")
    parser.add_argument("target", type=Path, help="target")
    parser.add_argument(
        "--listing",
        type=Path,
        default=None,
        help="listing (<addr> - <hex> - <mnemonic>)",
    )
    args = parser.parse_args()
    
    code, listing = translate(args.source.read_text(encoding="utf-8"), str(args.source))
    
    args.target.parent.mkdir(parents=True, exist_ok=True)
    args.target.write_bytes(code)
    if args.listing:
        args.listing.write_text(listing, encoding="utf-8")
    
    
if __name__ == "__main__":
    main()