"""Command-line entry point for Recombina Canvas generation."""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from src.generation import PROMPTS, ROOT, GenerationError, generate
from src.lm_studio import request_completion

ARTIFACTS_DIR = ROOT / "artifacts"


def main() -> int:
    """Save timestamped JSON and write the same document to stdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=PROMPTS)
    parser.add_argument("input", type=Path, help="JSON file containing the seed input")
    parser.add_argument("--model", default=os.environ.get("LM_STUDIO_MODEL"))
    parser.add_argument(
        "--base-url",
        default=os.environ.get("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1"),
    )
    args = parser.parse_args()
    if not args.model:
        parser.error("provide --model or set LM_STUDIO_MODEL")

    # Accept the optional UTF-8 byte order mark emitted by some Windows editors.
    try:
        seed = json.loads(args.input.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        print(f"Could not read a UTF-8 JSON file at {args.input}", file=sys.stderr)
        return 1

    # Bind connection settings here so generation can accept a fake transport in tests.
    send = partial(
        request_completion,
        base_url=args.base_url,
        token=os.environ.get("LM_STUDIO_API_TOKEN"),
    )
    try:
        output = generate(args.task, seed, model=args.model, send=send)
        document = json.dumps(output, indent=2)
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
        # UTC sorts consistently across time zones. Exclusive creation protects prior runs.
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        destination = ARTIFACTS_DIR / f"{args.task}-{timestamp}.json"
        with destination.open("x", encoding="utf-8") as artifact:
            artifact.write(document + "\n")
    except (GenerationError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    # Keep stdout usable as JSON input to the next tool. Errors go to stderr.
    print(f"Saved {destination}", file=sys.stderr)
    print(document)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
