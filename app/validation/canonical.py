from __future__ import annotations

import json
import re
from typing import Any

from app.core.errors import ValidationError
from app.domain.diagram_types import DIAGRAM_SECTION_KEYS, normalize_diagram_types
from app.domain.models import (
    Actor,
    CanonicalSpec,
    ClassAttribute,
    ClassDef,
    ClassMethod,
    Component,
    Flow,
    FlowStep,
    Relation,
    StateMachine,
    StateTransition,
)


def ensure_list(value: Any, field_name: str) -> list[Any]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValidationError(f"'{field_name}' must be a list.")
    return value


def ensure_string(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field_name}' must be a non-empty string.")
    return value.strip()


def sanitize_id(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", raw.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        raise ValidationError("Encountered an empty identifier after sanitization.")
    return cleaned


def extract_json(text: str) -> dict[str, Any]:
    stripped = text.strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", stripped, re.DOTALL)
        if not match:
            raise ValidationError("LLM output did not contain valid JSON.")
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Unable to parse JSON from LLM output: {exc}") from exc


def _default_section_data(diagram_type: str) -> dict[str, Any]:
    defaults = {
        "activity": {"flows": []},
        "sequence": {"participants": [], "messages": [], "fragments": []},
        "class": {"classes": [], "relationships": []},
        "state": {"state_machines": []},
        "use_case": {"actors": [], "use_cases": [], "associations": []},
        "component": {"components": [], "interfaces": [], "dependencies": []},
        "deployment": {"nodes": [], "execution_environments": [], "artifacts": [], "connections": []},
        "package": {"packages": [], "dependencies": []},
        "object": {"objects": [], "links": []},
        "communication": {"participants": [], "links": [], "messages": []},
        "timing": {"lifelines": [], "time_events": []},
        "interaction_overview": {"interactions": [], "control_flow": []},
        "composite_structure": {"container": {}, "parts": [], "ports": [], "connectors": []},
        "profile": {"stereotypes": [], "tagged_values": [], "constraints": []},
    }
    return defaults[diagram_type]


def build_canonical_spec(data: dict[str, Any], requested_diagram_types: list[str]) -> CanonicalSpec:
    system_name = ensure_string(data.get("system_name") or data.get("system"), "system_name")
    raw_diagram_types = data.get("diagram_types") or requested_diagram_types
    diagram_types = normalize_diagram_types(ensure_list(raw_diagram_types, "diagram_types"))

    actors = [
        Actor(
            id=sanitize_id(ensure_string(item.get("id") or item.get("label"), "actors[].id")),
            label=ensure_string(item.get("label") or item.get("id"), "actors[].label"),
        )
        for item in ensure_list(data.get("actors"), "actors")
    ]

    components = [
        Component(
            id=sanitize_id(ensure_string(item.get("id") or item.get("label"), "components[].id")),
            label=ensure_string(item.get("label") or item.get("id"), "components[].label"),
            kind=(item.get("kind") or "component").strip(),
        )
        for item in ensure_list(data.get("components") or data.get("component"), "components")
    ]

    flows: list[Flow] = []
    for flow_item in ensure_list(data.get("flows"), "flows"):
        flow_id = sanitize_id(ensure_string(flow_item.get("id") or flow_item.get("title"), "flows[].id"))
        flow_title = ensure_string(flow_item.get("title") or flow_item.get("id"), "flows[].title")
        steps = [
            FlowStep(
                from_id=sanitize_id(ensure_string(step.get("from"), "flows[].steps[].from")),
                to_id=sanitize_id(ensure_string(step.get("to"), "flows[].steps[].to")),
                action=ensure_string(step.get("action"), "flows[].steps[].action"),
            )
            for step in ensure_list(flow_item.get("steps"), "flows[].steps")
        ]
        flows.append(Flow(id=flow_id, title=flow_title, steps=steps))

    use_cases = [ensure_string(item, "use_cases[]") for item in ensure_list(data.get("use_cases"), "use_cases")]

    classes: list[ClassDef] = []
    for class_item in ensure_list(data.get("classes"), "classes"):
        attributes = [
            ClassAttribute(
                name=ensure_string(attr.get("name"), "classes[].attributes[].name"),
                type=ensure_string(attr.get("type") or "string", "classes[].attributes[].type"),
            )
            for attr in ensure_list(class_item.get("attributes"), "classes[].attributes")
        ]
        methods = [
            ClassMethod(
                name=ensure_string(method.get("name"), "classes[].methods[].name"),
                return_type=ensure_string(method.get("return_type") or "void", "classes[].methods[].return_type"),
            )
            for method in ensure_list(class_item.get("methods"), "classes[].methods")
        ]
        classes.append(
            ClassDef(
                id=sanitize_id(ensure_string(class_item.get("id") or class_item.get("label"), "classes[].id")),
                label=ensure_string(class_item.get("label") or class_item.get("id"), "classes[].label"),
                attributes=attributes,
                methods=methods,
            )
        )

    relationships = [
        Relation(
            from_id=sanitize_id(ensure_string(item.get("from"), "relationships[].from")),
            to_id=sanitize_id(ensure_string(item.get("to"), "relationships[].to")),
            kind=ensure_string(item.get("kind"), "relationships[].kind").lower(),
            label=(item.get("label") or "").strip(),
        )
        for item in ensure_list(data.get("relationships"), "relationships")
    ]

    state_machines: list[StateMachine] = []
    for machine_item in ensure_list(data.get("state_machines"), "state_machines"):
        transitions = [
            StateTransition(
                from_state=ensure_string(step.get("from"), "state_machines[].transitions[].from"),
                to_state=ensure_string(step.get("to"), "state_machines[].transitions[].to"),
                event=ensure_string(step.get("event"), "state_machines[].transitions[].event"),
            )
            for step in ensure_list(machine_item.get("transitions"), "state_machines[].transitions")
        ]
        state_machines.append(
            StateMachine(
                id=sanitize_id(ensure_string(machine_item.get("id") or machine_item.get("title"), "state_machines[].id")),
                title=ensure_string(machine_item.get("title") or machine_item.get("id"), "state_machines[].title"),
                initial_state=ensure_string(machine_item.get("initial_state"), "state_machines[].initial_state"),
                transitions=transitions,
            )
        )

    sections: dict[str, dict[str, Any]] = {}
    for diagram_type in diagram_types:
        section_key = DIAGRAM_SECTION_KEYS[diagram_type]
        section_value = data.get(section_key)
        if not isinstance(section_value, dict):
            section_value = _default_section_data(diagram_type)
        sections[section_key] = section_value

    return CanonicalSpec(
        system_name=system_name,
        diagram_types=diagram_types,
        actors=actors,
        components=components,
        flows=flows,
        use_cases=use_cases,
        classes=classes,
        relationships=relationships,
        state_machines=state_machines,
        sections=sections,
    )


def repair_payload(data: dict[str, Any], requested_diagram_types: list[str]) -> dict[str, Any]:
    repaired = dict(data)
    if "system_name" not in repaired and "system" in repaired:
        repaired["system_name"] = repaired["system"]
    if "components" not in repaired and "component" in repaired:
        repaired["components"] = repaired["component"]
    if "diagram_types" not in repaired:
        repaired["diagram_types"] = requested_diagram_types
    if isinstance(repaired.get("components"), str):
        repaired["components"] = [
            {"id": sanitize_id(part), "label": part.strip()}
            for part in repaired["components"].split(",")
            if part.strip()
        ]

    for list_key in ["actors", "components", "flows", "use_cases", "classes", "relationships", "state_machines"]:
        repaired.setdefault(list_key, [])

    for diagram_type in requested_diagram_types:
        repaired.setdefault(DIAGRAM_SECTION_KEYS[diagram_type], _default_section_data(diagram_type))

    if not repaired.get("flows") and repaired.get("components"):
        steps: list[dict[str, str]] = []
        components = repaired["components"]
        if isinstance(components, list) and len(components) > 1:
            for current_item, next_item in zip(components, components[1:]):
                current_id = current_item.get("id") or current_item.get("label")
                next_id = next_item.get("id") or next_item.get("label")
                if current_id and next_id:
                    steps.append({"from": current_id, "to": next_id, "action": "processes"})
        if steps:
            repaired["flows"] = [{"id": "default_flow", "title": "Default Flow", "steps": steps}]

    return repaired

