#!/usr/bin/env python3
"""Skicka en promptfil till Claude Sonnet 5 på Amazon Bedrock och skriv ut svaret.

Uppsättning (en gång):
    python3 -m venv .venv
    .venv/bin/pip install "anthropic[bedrock]" python-dotenv
    cp .env.example .env      # fyll i nyckeln i .env

Körning:
    .venv/bin/python kor_sonnet.py batch_01.txt
    .venv/bin/python kor_sonnet.py batch_01.txt --out svar.txt

.env är gitignorerad. Nyckeln läses aldrig av den här filen — dotenv lägger den
i miljön och SDK:n plockar upp AWS_BEARER_TOKEN_BEDROCK själv.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from anthropic import AnthropicBedrockMantle
from dotenv import load_dotenv

# Läser .env bredvid det här skriptet, oavsett var man står när man kör.
load_dotenv(Path(__file__).with_name(".env"))

# Bedrock-modell-ID:n har prefixet "anthropic." — utan det blir det 400.
MODELL = "anthropic.claude-sonnet-5"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("promptfil", nargs="?", default="batch_01.txt")
    p.add_argument("--out", help="Skriv svaret till fil i stället för stdout")
    p.add_argument("--max-tokens", type=int, default=32000)
    p.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--region", default=os.environ.get("AWS_REGION", "us-east-1"))
    args = p.parse_args(argv)

    prompt = Path(args.promptfil).read_text(encoding="utf-8")

    if not os.environ.get("AWS_BEARER_TOKEN_BEDROCK"):
        print(
            "AWS_BEARER_TOKEN_BEDROCK saknas. Kopiera .env.example till .env och fyll i nyckeln.",
            file=sys.stderr,
        )
        return 2

    # SDK:n läser AWS_BEARER_TOKEN_BEDROCK själv och skickar den som
    # Authorization: Bearer. Sätt inte AWS_ACCESS_KEY_ID samtidigt — klienten
    # vägrar starta om både nyckel och AWS-credentials finns i miljön.
    klient = AnthropicBedrockMantle(aws_region=args.region)

    # Strömmar: långa svar hinner annars slå i HTTP-timeout.
    with klient.messages.stream(
        model=MODELL,
        max_tokens=args.max_tokens,
        output_config={"effort": args.effort},
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        svar = stream.get_final_message()

    # Sonnet 5 kan avböja — då är content tomt, så kolla stop_reason först.
    if svar.stop_reason == "refusal":
        detaljer = getattr(svar, "stop_details", None)
        print(f"Modellen avböjde begäran (kategori: {getattr(detaljer, 'category', None)}).", file=sys.stderr)
        return 1

    text = "\n".join(b.text for b in svar.content if b.type == "text")

    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Skrev {len(text)} tecken till {args.out}", file=sys.stderr)
    else:
        print(text)

    print(
        f"[in: {svar.usage.input_tokens} tok, ut: {svar.usage.output_tokens} tok]",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
