from __future__ import annotations

import hashlib
import json
import os
import re
import textwrap
from typing import Any

from app.core.config import resolve_api_key, resolve_model
from app.core.errors import ValidationError
from app.domain.diagram_types import normalize_diagram_types
from app.domain.models import canonical_spec_to_dict
from app.generators.mermaid import generate_mermaid
from app.llm.groq_client import groq_chat
from app.llm.prompts import canonical_system_prompt, user_prompt_for_canonical_json
from app.validation.canonical import build_canonical_spec, extract_json, repair_payload


def normalize_prompt(prompt: str) -> str:
    return re.sub(r"\s+", " ", prompt).strip()


def make_request_fingerprint(prompt: str, diagram_types: list[str]) -> str:
    normalized_prompt = normalize_prompt(prompt)
    normalized_diagram_types = ",".join(sorted(normalize_diagram_types(diagram_types)))
    payload = f"{normalized_prompt}||{normalized_diagram_types}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def fallback_repair_with_llm(
    api_key: str,
    model: str,
    prompt: str,
    requested_diagram_types: list[str],
    broken_payload: dict[str, Any],
    validation_error: str,
) -> dict[str, Any]:
    repair_user_prompt = textwrap.dedent(
        f"""
        The previous JSON did not validate.

        Original user prompt:
        {prompt}

        Requested diagram types:
        {", ".join(requested_diagram_types)}

        Validation error:
        {validation_error}

        Previous JSON:
        {json.dumps(broken_payload, indent=2)}

        Return corrected JSON only.
        """
    ).strip()
    repaired_text = groq_chat(
        api_key=api_key,
        model=model,
        system_prompt=canonical_system_prompt(requested_diagram_types),
        user_prompt=repair_user_prompt,
    )
    return extract_json(repaired_text)


def generate_from_prompt(
    prompt: str,
    diagram_types: list[str],
    model: str | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    requested_diagram_types = normalize_diagram_types(diagram_types)
    resolved_api_key = resolve_api_key(api_key)
    selected_model = resolve_model(model)

    llm_text = groq_chat(
        api_key=resolved_api_key,
        model=selected_model,
        system_prompt=canonical_system_prompt(requested_diagram_types),
        user_prompt=user_prompt_for_canonical_json(prompt, requested_diagram_types),
    )
    raw_payload = extract_json(llm_text)

    try:
        canonical_spec = build_canonical_spec(raw_payload, requested_diagram_types)
    except ValidationError as exc:
        repaired_payload = repair_payload(raw_payload, requested_diagram_types)
        try:
            canonical_spec = build_canonical_spec(repaired_payload, requested_diagram_types)
            raw_payload = repaired_payload
        except ValidationError:
            llm_repaired_payload = fallback_repair_with_llm(
                api_key=resolved_api_key,
                model=selected_model,
                prompt=prompt,
                requested_diagram_types=requested_diagram_types,
                broken_payload=repaired_payload,
                validation_error=str(exc),
            )
            canonical_spec = build_canonical_spec(llm_repaired_payload, requested_diagram_types)
            raw_payload = llm_repaired_payload

    diagrams = generate_mermaid(canonical_spec)
    return {
        "model": selected_model,
        "canonical_json": raw_payload,
        "canonical_spec": canonical_spec_to_dict(canonical_spec),
        "diagrams": diagrams,
        "fingerprint": make_request_fingerprint(prompt, requested_diagram_types),
    }


def write_outputs(
    output_dir: str,
    canonical_json: dict[str, Any],
    canonical_spec: dict[str, Any],
    diagrams: dict[str, dict[str, str]],
) -> None:
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "canonical_spec.json"), "w", encoding="utf-8") as handle:
        json.dump(canonical_json, handle, indent=2)
    for diagram_type, payload in diagrams.items():
        path = os.path.join(output_dir, f"{diagram_type}.mmd")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(payload["mmd_code"])
            handle.write("\n")
    with open(os.path.join(output_dir, "summary.txt"), "w", encoding="utf-8") as handle:
        handle.write(f'System: {canonical_spec["system_name"]}\n')
        handle.write(f'Diagram types: {", ".join(canonical_spec["diagram_types"])}\n')
        handle.write(f'Diagrams written: {len(diagrams)}\n')


def render_stdout(diagrams: dict[str, dict[str, str]]) -> None:
    for diagram_type, payload in diagrams.items():
        print(f"\n===== {diagram_type}.mmd =====")
        print(payload["mmd_code"])

