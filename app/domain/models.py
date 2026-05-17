from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Actor:
    id: str
    label: str


@dataclass
class Component:
    id: str
    label: str
    kind: str = "component"


@dataclass
class FlowStep:
    from_id: str
    to_id: str
    action: str


@dataclass
class Flow:
    id: str
    title: str
    steps: list[FlowStep] = field(default_factory=list)


@dataclass
class ClassAttribute:
    name: str
    type: str = "string"


@dataclass
class ClassMethod:
    name: str
    return_type: str = "void"


@dataclass
class ClassDef:
    id: str
    label: str
    attributes: list[ClassAttribute] = field(default_factory=list)
    methods: list[ClassMethod] = field(default_factory=list)


@dataclass
class Relation:
    from_id: str
    to_id: str
    kind: str
    label: str = ""


@dataclass
class StateTransition:
    from_state: str
    to_state: str
    event: str


@dataclass
class StateMachine:
    id: str
    title: str
    initial_state: str
    transitions: list[StateTransition] = field(default_factory=list)


@dataclass
class CanonicalSpec:
    system_name: str
    diagram_types: list[str]
    actors: list[Actor] = field(default_factory=list)
    components: list[Component] = field(default_factory=list)
    flows: list[Flow] = field(default_factory=list)
    use_cases: list[str] = field(default_factory=list)
    classes: list[ClassDef] = field(default_factory=list)
    relationships: list[Relation] = field(default_factory=list)
    state_machines: list[StateMachine] = field(default_factory=list)
    sections: dict[str, dict[str, Any]] = field(default_factory=dict)


def canonical_spec_to_dict(spec: CanonicalSpec) -> dict[str, Any]:
    return asdict(spec)

