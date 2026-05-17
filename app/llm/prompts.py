from __future__ import annotations

import textwrap

from app.domain.diagram_types import DIAGRAM_SECTION_KEYS


SECTION_HINTS = {
    "activity": "- activity_data: { flows: [{ id, title, steps: [{ from, to, action }] }] }",
    "sequence": "- sequence_data: { participants: [{ id, label }], messages: [{ from, to, action }] }",
    "class": "- class_data: { classes: [{ id, label, attributes, methods }], relationships: [{ from, to, kind, label }] }",
    "state": "- state_data: { state_machines: [{ id, title, initial_state, transitions: [{ from, to, event }] }] }",
    "use_case": "- use_case_data: { actors: [{ id, label }], use_cases: [{ id, label }], associations: [{ from, to, label }] }",
    "component": "- component_data: { components: [{ id, label, kind }], interfaces: [{ id, label }], dependencies: [{ from, to, label }] }",
    "deployment": "- deployment_data: { nodes: [{ id, label, kind }], execution_environments: [{ id, label }], artifacts: [{ id, label }], connections: [{ from, to, label }] }",
    "package": "- package_data: { packages: [{ id, label, contains: [string] }], dependencies: [{ from, to, label }] }",
    "object": "- object_data: { objects: [{ id, label, fields: [{ key, value }] }], links: [{ from, to, label }] }",
    "communication": "- communication_data: { participants: [{ id, label }], links: [{ from, to, label }], messages: [{ order, from, to, action }] }",
    "timing": "- timing_data: { lifelines: [{ id, label, states: [{ at, value }] }], time_events: [{ at, label }] }",
    "interaction_overview": "- interaction_overview_data: { interactions: [{ id, label }], control_flow: [{ from, to, label }] }",
    "composite_structure": "- composite_structure_data: { container: { id, label }, parts: [{ id, label }], ports: [{ owner, id, label }], connectors: [{ from, to, label }] }",
    "profile": "- profile_data: { stereotypes: [{ id, label, applies_to }], tagged_values: [{ stereotype, key, value }], constraints: [{ id, label }] }",
}


def canonical_system_prompt(requested_diagram_types: list[str]) -> str:
    requested_sections = "\n".join(SECTION_HINTS[diagram_type] for diagram_type in requested_diagram_types)
    allowed_sections = ", ".join(DIAGRAM_SECTION_KEYS[diagram_type] for diagram_type in requested_diagram_types)
    return textwrap.dedent(
        f"""
        You convert software design prompts into canonical JSON for downstream Mermaid generation.
        Your job is normalization, not prose writing.

        Return JSON only. No markdown fences. No explanation.
        Do not include commentary, notes, or placeholder text outside JSON.
        Do not emit section keys that were not requested.
        Prefer omission over invention when information is missing.

        Required top-level keys:
        - system_name: string
        - diagram_types: array of strings
        - actors: array of {{id, label}}
        - components: array of {{id, label, kind}}
        - flows: array of {{id, title, steps}}
        - use_cases: array of strings
        - classes: array of {{id, label, attributes, methods}}
        - relationships: array of {{from, to, kind, label}}
        - state_machines: array of {{id, title, initial_state, transitions}}
        - common: object with optional actors, components, entities
        - only the requested section keys from: {allowed_sections}

        Requested diagram-specific sections:
        {requested_sections}

        Rules:
        - Use snake_case ids.
        - Keep only the information needed to generate diagrams.
        - Preserve the user intent faithfully and do not add architecture that the prompt does not imply.
        - If data is unknown, use empty arrays or minimal objects instead of invented details.
        - Reuse the same ids consistently across top-level arrays and requested section data.
        - Keep labels short and concrete.
        - Prefer exact actor/component names from the prompt when available.
        - flows[].steps[] must be objects with keys: from, to, action.
        - classes[].attributes[] must have keys: name, type.
        - classes[].methods[] must have keys: name, return_type.
        - state_machines[].transitions[] must have keys: from, to, event.
        - diagram_types must only contain the requested diagram types.
        - If a requested diagram needs specialized data, put it in that diagram section even if top-level arrays are also present.
        - If a requested diagram type is hard to infer precisely, produce the smallest useful structure rather than hallucinating detail.

        Output contract:
        - Return one valid JSON object.
        - All arrays must be arrays, never strings.
        - All ids must be stable snake_case strings.
        - No trailing commas.
        """
    ).strip()


def user_prompt_for_canonical_json(prompt: str, diagram_types: list[str]) -> str:
    requested = ", ".join(diagram_types)
    return textwrap.dedent(
        f"""
        Convert the following user request into canonical JSON for diagram generation.

        Requested diagram types: {requested}

        Build only the requested diagram sections and the shared top-level fields.
        If the prompt is ambiguous, choose the simplest defensible structure.

        User prompt:
        {prompt}
        """
    ).strip()
