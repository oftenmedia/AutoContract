from __future__ import annotations

import argparse
from pathlib import Path

from .generator import format_contract, load_contract_data


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generează un contract de vânzare-cumpărare auto pe baza unui fișier JSON."
    )
    parser.add_argument(
        "input_file",
        type=Path,
        help="Calea către fișierul JSON cu datele contractului.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        help="Fișierul în care se salvează contractul generat. Dacă nu este specificat, contractul se afișează în consolă.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    contract_data = load_contract_data(args.input_file)
    contract_text = format_contract(contract_data)

    if args.output:
        args.output.write_text(contract_text, encoding="utf-8")
    else:
        print(contract_text)


if __name__ == "__main__":
    main()
