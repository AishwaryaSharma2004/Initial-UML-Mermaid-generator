#!/usr/bin/env python3
"""CLI compatibility wrapper for the refactored UML generator."""

from __future__ import annotations

import sys

from app.application.orchestrator import generate_from_prompt, make_request_fingerprint
from app.cli.main import main as cli_main
from app.domain.diagram_types import UML_14_DIAGRAMS as SUPPORTED_DIAGRAM_TYPES
from app.domain.diagram_types import normalize_diagram_types


# Preserve the local override pattern for the CLI wrapper.
GROQ_API_KEY = ""


def main() -> None:
    cli_main(api_key=GROQ_API_KEY or None)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
