"""Kommandoradsgränssnitt.

    python -m saluto_validation prompt --testfall 1-5   # Fas A: klistringsklar prompt
    python -m saluto_validation rules                   # regelchecks, ingen LLM
    python -m saluto_validation explain                 # uppgift 5
    python -m saluto_validation formular                # tomt bedömningsformulär
    python -m saluto_validation kriterier               # kriteriedokument
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import prompts, report, rules
from .data import default_benchmark_path, load_benchmark, parse_urval
from .explain import explainability_rapport

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "out"


def _load(args) -> list:
    return load_benchmark(args.benchmark)


def cmd_prompt(args) -> int:
    testfall = parse_urval(args.testfall, _load(args))
    text = prompts.render_batch(testfall, include_system=not args.utan_system)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Skrev {len(testfall)} testfall till {args.output}", file=sys.stderr)
    else:
        print(text)
    return 0


def cmd_forbattring(args) -> int:
    print(prompts.FORBATTRINGS_PROMPT)
    return 0


def cmd_rules(args) -> int:
    testfall = _load(args)
    rapport = rules.regelrapport(testfall)
    text = report.regelrapport_markdown(rapport)

    out = Path(args.out) / "regelrapport.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text)
    print(f"\nSkrev {out}", file=sys.stderr)
    return 0


def cmd_explain(args) -> int:
    testfall = _load(args)
    rapport = explainability_rapport(testfall)
    text = report.explain_markdown(rapport)

    out = Path(args.out) / "explainability.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")

    # Håll terminalutskriften kort — hela attributionstabellen hamnar i filen.
    print("\n".join(text.splitlines()[: text.splitlines().index("## Attribution per mikrovana")]))
    print(f"Full attributionstabell: {out}", file=sys.stderr)
    return 0


def cmd_formular(args) -> int:
    testfall = parse_urval(args.testfall, _load(args))
    path = report.skriv_bedomningsformular(testfall, Path(args.out) / "bedomningsformular.csv")
    print(f"Skrev formulär för {len(testfall)} testfall till {path}")
    return 0


def cmd_kriterier(args) -> int:
    path = report.skriv_kriteriedokument(Path(args.out) / "kriterier.md")
    print(f"Skrev {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="saluto_validation",
        description="Validering av AI-genererade mikrovanor (uppgift 4 och 5).",
    )
    parser.add_argument(
        "--benchmark",
        default=None,
        help=f"Sökväg till benchmark-CSV (default: {default_benchmark_path().name})",
    )
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Utkatalog för rapporter")

    sub = parser.add_subparsers(dest="kommando", required=True)

    p = sub.add_parser("prompt", help="Rendera klistringsklar bedömarprompt (Fas A)")
    p.add_argument("--testfall", default="1-5", help="T.ex. '1-5', '3', '1,4,7-9' eller 'alla'")
    p.add_argument("--utan-system", action="store_true", help="Hoppa över systemprompten")
    p.add_argument("--output", help="Skriv till fil i stället för stdout")
    p.set_defaults(func=cmd_prompt)

    p = sub.add_parser("forbattring", help="Skriv ut förbättringsprompten (Fas A, pass 2)")
    p.set_defaults(func=cmd_forbattring)

    p = sub.add_parser("rules", help="Regelchecks utan LLM")
    p.set_defaults(func=cmd_rules)

    p = sub.add_parser("explain", help="Explainability (uppgift 5)")
    p.set_defaults(func=cmd_explain)

    p = sub.add_parser("formular", help="Tomt bedömningsformulär för Fas A-svar")
    p.add_argument("--testfall", default="alla")
    p.set_defaults(func=cmd_formular)

    p = sub.add_parser("kriterier", help="Skriv kriteriedokumentet")
    p.set_defaults(func=cmd_kriterier)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
