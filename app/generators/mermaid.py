from __future__ import annotations

from typing import Callable

from app.domain.diagram_types import DIAGRAM_RENDER_STYLE
from app.domain.models import CanonicalSpec


def _labels(spec: CanonicalSpec) -> dict[str, str]:
    labels = {actor.id: actor.label for actor in spec.actors}
    labels.update({component.id: component.label for component in spec.components})
    return labels


def _relationships_as_edges(spec: CanonicalSpec) -> list[tuple[str, str, str]]:
    edges = []
    for relation in spec.relationships:
        label = relation.label or relation.kind
        edges.append((relation.from_id, relation.to_id, label))
    return edges


def relation_arrow(kind: str) -> str:
    mapping = {
        "association": "-->",
        "dependency": "..>",
        "inheritance": "<|--",
        "composition": "*--",
        "aggregation": "o--",
        "implementation": "<|..",
    }
    return mapping.get(kind, "-->")


def activity(spec: CanonicalSpec) -> str:
    lines = ["flowchart TD"]
    labels = _labels(spec)
    for node_id, label in labels.items():
        lines.append(f'    {node_id}["{label}"]')
    for flow in spec.flows:
        for step in flow.steps:
            lines.append(f'    {step.from_id} -->|"{step.action}"| {step.to_id}')
    return "\n".join(lines)


def sequence(spec: CanonicalSpec) -> str:
    lines = ["sequenceDiagram", "    autonumber"]
    labels = _labels(spec)
    section = spec.sections.get("sequence_data", {})
    participants = section.get("participants") or [
        {"id": node_id, "label": label} for node_id, label in labels.items()
    ]
    for participant in participants:
        lines.append(f'    participant {participant["id"]} as {participant["label"]}')
    messages = section.get("messages") or [
        {"from": step.from_id, "to": step.to_id, "action": step.action}
        for flow in spec.flows
        for step in flow.steps
    ]
    for message in messages:
        lines.append(f'    {message["from"]}->>{message["to"]}: {message["action"]}')
    return "\n".join(lines)


def class_diagram(spec: CanonicalSpec) -> str:
    lines = ["classDiagram"]
    classes = spec.sections.get("class_data", {}).get("classes")
    if not classes:
        classes = [
            {
                "id": class_def.id,
                "label": class_def.label,
                "attributes": [{"name": attr.name, "type": attr.type} for attr in class_def.attributes],
                "methods": [{"name": method.name, "return_type": method.return_type} for method in class_def.methods],
            }
            for class_def in spec.classes
        ]
    for class_def in classes:
        lines.append(f'    class {class_def["id"]} {{')
        for attribute in class_def.get("attributes", []):
            lines.append(f'        +{attribute.get("type", "string")} {attribute["name"]}')
        for method in class_def.get("methods", []):
            lines.append(f'        +{method["name"]}() {method.get("return_type", "void")}')
        lines.append("    }")
        if class_def.get("label") and class_def["label"] != class_def["id"]:
            lines.append(f'    {class_def["id"]} : {class_def["label"]}')
    relationships = spec.sections.get("class_data", {}).get("relationships") or [
        {"from": relation.from_id, "to": relation.to_id, "kind": relation.kind, "label": relation.label}
        for relation in spec.relationships
    ]
    for relation in relationships:
        label = f' : {relation.get("label")}' if relation.get("label") else ""
        lines.append(f'    {relation["from"]} {relation_arrow(relation.get("kind", "association"))} {relation["to"]}{label}')
    return "\n".join(lines)


def state(spec: CanonicalSpec) -> str:
    lines = ["stateDiagram-v2"]
    machines = spec.sections.get("state_data", {}).get("state_machines") or [
        {
            "initial_state": machine.initial_state,
            "transitions": [
                {"from": transition.from_state, "to": transition.to_state, "event": transition.event}
                for transition in machine.transitions
            ],
        }
        for machine in spec.state_machines
    ]
    for machine in machines:
        if machine.get("initial_state"):
            lines.append(f'    [*] --> {machine["initial_state"]}')
        for transition in machine.get("transitions", []):
            lines.append(f'    {transition["from"]} --> {transition["to"]}: {transition["event"]}')
    return "\n".join(lines)


def use_case(spec: CanonicalSpec) -> str:
    lines = ["flowchart LR"]
    section = spec.sections.get("use_case_data", {})
    actors = section.get("actors") or [{"id": actor.id, "label": actor.label} for actor in spec.actors]
    cases = section.get("use_cases") or [
        {"id": f"use_case_{index + 1}", "label": label} for index, label in enumerate(spec.use_cases)
    ]
    for actor in actors:
        lines.append(f'    {actor["id"]}["{actor["label"]}"]')
    for use_case_item in cases:
        lines.append(f'    {use_case_item["id"]}(("{use_case_item["label"]}"))')
    associations = section.get("associations") or [
        {"from": actor["id"], "to": case["id"], "label": "uses"}
        for actor in actors[:1]
        for case in cases
    ]
    for association in associations:
        lines.append(f'    {association["from"]} -->|"{association.get("label", "uses")}"| {association["to"]}')
    return "\n".join(lines)


def component(spec: CanonicalSpec) -> str:
    lines = ["flowchart LR", f'    subgraph SYS["{spec.system_name}"]']
    section = spec.sections.get("component_data", {})
    components = section.get("components") or [
        {"id": component.id, "label": component.label, "kind": component.kind} for component in spec.components
    ]
    for component in components:
        lines.append(f'        {component["id"]}["{component["label"]}"]')
    dependencies = section.get("dependencies") or [
        {"from": step.from_id, "to": step.to_id, "label": step.action}
        for flow in spec.flows
        for step in flow.steps
    ]
    for dependency in dependencies:
        lines.append(f'        {dependency["from"]} -->|"{dependency.get("label", "depends on")}"| {dependency["to"]}')
    lines.append("    end")
    return "\n".join(lines)


def deployment(spec: CanonicalSpec) -> str:
    lines = ["flowchart TB"]
    section = spec.sections.get("deployment_data", {})
    nodes = section.get("nodes") or [{"id": component.id, "label": component.label, "kind": component.kind} for component in spec.components]
    for node in nodes:
        lines.append(f'    {node["id"]}["{node["label"]}"]')
    for artifact in section.get("artifacts", []):
        lines.append(f'    {artifact["id"]}[("{artifact["label"]}")]')
    connections = section.get("connections") or [
        {"from": step.from_id, "to": step.to_id, "label": step.action}
        for flow in spec.flows
        for step in flow.steps
    ]
    for connection in connections:
        lines.append(f'    {connection["from"]} -->|"{connection.get("label", "connects")}"| {connection["to"]}')
    return "\n".join(lines)


def package(spec: CanonicalSpec) -> str:
    lines = ["flowchart TB"]
    section = spec.sections.get("package_data", {})
    packages = section.get("packages") or [
        {"id": component.id, "label": component.label, "contains": []} for component in spec.components
    ]
    for package_item in packages:
        lines.append(f'    subgraph {package_item["id"]}["{package_item["label"]}"]')
        contains = package_item.get("contains", [])
        if not contains:
            lines.append(f'        {package_item["id"]}_item["module"]')
        for index, item in enumerate(contains):
            lines.append(f'        {package_item["id"]}_{index}["{item}"]')
        lines.append("    end")
    for dependency in section.get("dependencies", []):
        lines.append(f'    {dependency["from"]} -->|"{dependency.get("label", "imports")}"| {dependency["to"]}')
    return "\n".join(lines)


def object_diagram(spec: CanonicalSpec) -> str:
    lines = ["classDiagram"]
    section = spec.sections.get("object_data", {})
    objects = section.get("objects") or [
        {"id": component.id, "label": component.label, "fields": []} for component in spec.components
    ]
    for obj in objects:
        lines.append(f'    class {obj["id"]} {{')
        for field in obj.get("fields", []):
            lines.append(f'        {field.get("key", "field")} = {field.get("value", "")}')
        lines.append("    }")
        if obj.get("label") and obj["label"] != obj["id"]:
            lines.append(f'    {obj["id"]} : <<object>> {obj["label"]}')
    for link in section.get("links", []):
        lines.append(f'    {link["from"]} --> {link["to"]} : {link.get("label", "link")}')
    return "\n".join(lines)


def communication(spec: CanonicalSpec) -> str:
    lines = ["flowchart LR"]
    section = spec.sections.get("communication_data", {})
    participants = section.get("participants") or [{"id": node_id, "label": label} for node_id, label in _labels(spec).items()]
    for participant in participants:
        lines.append(f'    {participant["id"]}["{participant["label"]}"]')
    for link in section.get("links", []):
        lines.append(f'    {link["from"]} ---|"{link.get("label", "link")}"| {link["to"]}')
    messages = section.get("messages") or [
        {"order": index + 1, "from": step.from_id, "to": step.to_id, "action": step.action}
        for index, step in enumerate(step for flow in spec.flows for step in flow.steps)
    ]
    for message in messages:
        lines.append(f'    {message["from"]} -->|"{message.get("order", "")}. {message["action"]}"| {message["to"]}')
    return "\n".join(lines)


def timing(spec: CanonicalSpec) -> str:
    lines = ["journey", f'    title {spec.system_name} timing view']
    section = spec.sections.get("timing_data", {})
    lifelines = section.get("lifelines", [])
    if not lifelines:
        lifelines = [
            {"label": component.label, "states": [{"at": "t1", "value": "active"}]} for component in spec.components[:5]
        ]
    for lifeline in lifelines:
        lines.append(f'    section {lifeline["label"]}')
        for state_item in lifeline.get("states", []):
            value = state_item.get("value", "active")
            lines.append(f'      {state_item.get("at", "t")}: 5: {value}')
    return "\n".join(lines)


def interaction_overview(spec: CanonicalSpec) -> str:
    lines = ["flowchart TD"]
    section = spec.sections.get("interaction_overview_data", {})
    interactions = section.get("interactions") or [
        {"id": flow.id, "label": flow.title} for flow in spec.flows
    ]
    for interaction in interactions:
        lines.append(f'    {interaction["id"]}["{interaction["label"]}"]')
    edges = section.get("control_flow") or [
        {"from": current["id"], "to": nxt["id"], "label": "next"}
        for current, nxt in zip(interactions, interactions[1:])
    ]
    for edge in edges:
        lines.append(f'    {edge["from"]} -->|"{edge.get("label", "next")}"| {edge["to"]}')
    return "\n".join(lines)


def composite_structure(spec: CanonicalSpec) -> str:
    lines = ["flowchart LR"]
    section = spec.sections.get("composite_structure_data", {})
    container = section.get("container") or {"id": "system", "label": spec.system_name}
    lines.append(f'    subgraph {container["id"]}["{container["label"]}"]')
    parts = section.get("parts") or [{"id": component.id, "label": component.label} for component in spec.components]
    for part in parts:
        lines.append(f'        {part["id"]}["{part["label"]}"]')
    connectors = section.get("connectors") or [
        {"from": step.from_id, "to": step.to_id, "label": step.action}
        for flow in spec.flows
        for step in flow.steps
    ]
    for connector in connectors:
        lines.append(f'        {connector["from"]} -->|"{connector.get("label", "connector")}"| {connector["to"]}')
    lines.append("    end")
    for actor in spec.actors:
        lines.append(f'    {actor.id}["{actor.label}"]')
        if parts:
            lines.append(f'    {actor.id} --> {parts[0]["id"]}')
    return "\n".join(lines)


def profile(spec: CanonicalSpec) -> str:
    lines = ["classDiagram"]
    section = spec.sections.get("profile_data", {})
    stereotypes = section.get("stereotypes", [])
    if not stereotypes:
        stereotypes = [{"id": component.id, "label": f"<<{component.kind}>> {component.label}", "applies_to": component.id} for component in spec.components[:5]]
    for stereotype in stereotypes:
        lines.append(f'    class {stereotype["id"]} {{')
        lines.append(f'        {stereotype.get("label", stereotype["id"])}')
        lines.append("    }")
    for tagged_value in section.get("tagged_values", []):
        lines.append(f'    note for {tagged_value["stereotype"]} "{tagged_value["key"]} = {tagged_value["value"]}"')
    for constraint in section.get("constraints", []):
        applies_to = constraint.get("applies_to") or stereotypes[0]["id"]
        lines.append(f'    note for {applies_to} "{constraint.get("label", "constraint")}"')
    return "\n".join(lines)


GENERATORS: dict[str, Callable[[CanonicalSpec], str]] = {
    "activity": activity,
    "sequence": sequence,
    "class": class_diagram,
    "state": state,
    "use_case": use_case,
    "component": component,
    "deployment": deployment,
    "package": package,
    "object": object_diagram,
    "communication": communication,
    "timing": timing,
    "interaction_overview": interaction_overview,
    "composite_structure": composite_structure,
    "profile": profile,
}


def generate_mermaid(spec: CanonicalSpec) -> dict[str, dict[str, str]]:
    diagrams: dict[str, dict[str, str]] = {}
    for diagram_type in spec.diagram_types:
        generator = GENERATORS[diagram_type]
        diagrams[diagram_type] = {
            "mmd_code": generator(spec),
            "render_style": DIAGRAM_RENDER_STYLE[diagram_type],
        }
    return diagrams

