from __future__ import annotations


UML_14_DIAGRAMS = {
    "activity",
    "sequence",
    "class",
    "state",
    "use_case",
    "component",
    "deployment",
    "package",
    "object",
    "communication",
    "timing",
    "interaction_overview",
    "composite_structure",
    "profile",
}

DIAGRAM_TYPE_ALIASES = {
    "activity": "activity",
    "activity_diagram": "activity",
    "flowchart": "activity",
    "workflow": "activity",
    "sequence": "sequence",
    "sequence_diagram": "sequence",
    "sequencediagram": "sequence",
    "class": "class",
    "class_diagram": "class",
    "classdiagram": "class",
    "state": "state",
    "state_diagram": "state",
    "statediagram": "state",
    "state_machine": "state",
    "statemachine": "state",
    "stateDiagram-v2": "state",
    "usecase": "use_case",
    "use_case": "use_case",
    "use_case_diagram": "use_case",
    "component": "component",
    "component_diagram": "component",
    "deployment": "deployment",
    "deployment_diagram": "deployment",
    "package": "package",
    "package_diagram": "package",
    "object": "object",
    "object_diagram": "object",
    "communication": "communication",
    "communication_diagram": "communication",
    "collaboration": "communication",
    "timing": "timing",
    "timing_diagram": "timing",
    "interaction_overview": "interaction_overview",
    "interactionoverview": "interaction_overview",
    "interaction_overview_diagram": "interaction_overview",
    "composite_structure": "composite_structure",
    "compositestructure": "composite_structure",
    "composite_structure_diagram": "composite_structure",
    "profile": "profile",
    "profile_diagram": "profile",
}

DIAGRAM_SECTION_KEYS = {
    "activity": "activity_data",
    "sequence": "sequence_data",
    "class": "class_data",
    "state": "state_data",
    "use_case": "use_case_data",
    "component": "component_data",
    "deployment": "deployment_data",
    "package": "package_data",
    "object": "object_data",
    "communication": "communication_data",
    "timing": "timing_data",
    "interaction_overview": "interaction_overview_data",
    "composite_structure": "composite_structure_data",
    "profile": "profile_data",
}

DIAGRAM_RENDER_STYLE = {
    "activity": "native",
    "sequence": "native",
    "class": "native",
    "state": "native",
    "use_case": "approximated",
    "component": "approximated",
    "deployment": "approximated",
    "package": "approximated",
    "object": "approximated",
    "communication": "approximated",
    "timing": "approximated",
    "interaction_overview": "approximated",
    "composite_structure": "approximated",
    "profile": "approximated",
}


def normalize_diagram_types(diagram_types: list[str]) -> list[str]:
    normalized: list[str] = []
    for diagram_type in diagram_types:
        raw = diagram_type.strip()
        lookup_key = raw.replace("-", "_").replace(" ", "_")
        canonical = DIAGRAM_TYPE_ALIASES.get(
            lookup_key, DIAGRAM_TYPE_ALIASES.get(lookup_key.lower(), raw.lower())
        )
        if canonical not in UML_14_DIAGRAMS:
            supported = ", ".join(sorted(UML_14_DIAGRAMS))
            raise SystemExit(f"Unsupported diagram type '{diagram_type}'. Supported: {supported}")
        if canonical not in normalized:
            normalized.append(canonical)
    return normalized

