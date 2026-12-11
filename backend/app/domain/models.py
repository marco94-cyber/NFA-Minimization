from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class State(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    x: Optional[float] = None
    y: Optional[float] = None


class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1)
    source: str = Field(min_length=1)
    symbol: str = Field(min_length=1)
    target: str = Field(min_length=1)


class NFA(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = "nfa_user"
    name: str = "Untitled NFA"
    alphabet: list[str] = Field(min_length=1)
    states: list[State] = Field(min_length=1)
    initial_states: list[str] = Field(default_factory=list)
    final_states: list[str] = Field(default_factory=list)
    transitions: list[Transition] = Field(default_factory=list)


class SimulationRequest(BaseModel):
    nfa: NFA
    tokens: list[str]


class RandomTestsRequest(BaseModel):
    nfa: NFA
    count: int = Field(default=10, ge=1, le=500)
    min_length: int = Field(default=0, ge=0, le=100)
    max_length: int = Field(default=8, ge=0, le=100)
    seed: int = 42


class ValidationIssue(BaseModel):
    code: str
    severity: str
    message: str
    related_ids: list[str] = Field(default_factory=list)


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue]
    missing_transitions: list[dict[str, str]]


class SimulationStep(BaseModel):
    index: int
    symbol: Optional[str]
    active_before: list[str]
    transitions_used: list[dict[str, str]]
    active_after: list[str]


class SimulationResult(BaseModel):
    accepted: bool
    tokens: list[str]
    final_active_states: list[str]
    trace: list[SimulationStep]
    accepting_path: Optional[dict] = None
    explanation: str


class CompletionResult(BaseModel):
    original_nfa: NFA
    completed_nfa: NFA
    added_sink_state: Optional[str]
    added_transitions: list[dict[str, str]]
    changed: bool
