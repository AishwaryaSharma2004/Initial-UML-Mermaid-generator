from __future__ import annotations

import argparse
import sys

from app.application.orchestrator import generate_from_prompt, render_stdout, write_outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Mermaid diagram code from a prompt using Groq JSON output."
    )
    parser.add_argument("--prompt", help="User prompt describing the system.")
    parser.add_argument("--prompt-file", help="Path to a text file containing the prompt.")
    parser.add_argument(
        "--diagram-types",
        nargs="+",
        required=True,
        help="Requested UML diagrams. Supports all 14 UML names.",
    )
    parser.add_argument("--model", default=None, help="Groq model name override.")
    parser.add_argument(
        "--output-dir",
        default="generated_mermaid",
        help="Directory where .mmd and JSON files will be written.",
    )
    return parser.parse_args()


def load_prompt(args: argparse.Namespace) -> str:
    if args.prompt:
        return args.prompt.strip()
    if args.prompt_file:
        with open(args.prompt_file, "r", encoding="utf-8") as handle:
            return handle.read().strip()
    raise SystemExit("Provide either --prompt or --prompt-file.")


def main(api_key: str | None = None) -> None:
    args = parse_args()
    prompt = load_prompt(args)
    result = generate_from_prompt(
        prompt=prompt,
        diagram_types=args.diagram_types,
        model=args.model,
        api_key=api_key,
    )
    write_outputs(
        output_dir=args.output_dir,
        canonical_json=result["canonical_json"],
        canonical_spec=result["canonical_spec"],
        diagrams=result["diagrams"],
    )
    render_stdout(result["diagrams"])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
