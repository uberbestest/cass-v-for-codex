"""Rule-based scope and drift analysis for coding prompts.

This intentionally stays small and transparent. It is not trying to solve the
task; it is trying to keep a coding agent pointed at the task.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable


SECTION_ORDER = [
    "Objective",
    "Constraints",
    "Current Scope",
    "Local Scope Guard",
    "Drift Risks",
    "Ambiguities",
    "Next Small Step",
    "Stop Conditions",
    "Final Judgment",
]


CONSTRAINT_MARKERS = (
    "must",
    "do not",
    "don't",
    "avoid",
    "prefer",
    "required",
    "no ",
    "without",
    "keep",
    "include",
    "exclude",
    "only",
)

BUILD_VERBS = (
    "add",
    "build",
    "create",
    "fix",
    "implement",
    "make",
    "refactor",
    "remove",
    "update",
    "write",
)

DRIFT_PATTERNS = {
    "Overbuilding": (
        "full-featured",
        "framework",
        "dashboard",
        "polish",
        "beautiful",
        "production",
        "enterprise",
        "plugin",
        "database",
        "server",
        "auth",
        "api",
    ),
    "Broad refactor": (
        "refactor",
        "rewrite",
        "rearchitect",
        "clean up everything",
        "modernize",
    ),
    "Proxy substitution": (
        "metrics",
        "score",
        "coverage",
        "performance",
        "style",
        "lint",
        "benchmarks",
    ),
    "Loop risk": (
        "until perfect",
        "keep iterating",
        "polish",
        "optimize",
        "all edge cases",
        "comprehensive",
    ),
}

AMBIGUITY_PATTERNS = (
    "maybe",
    "possibly",
    "somehow",
    "nice",
    "better",
    "clean",
    "robust",
    "simple",
    "fast",
    "user-friendly",
    "etc",
)

LOCAL_SCOPE_PATTERNS = {
    "Workspace boundary": (
        "workspace",
        "workspace-level",
        ".codex",
        "codex skills",
        "global",
        "user profile",
    ),
    "Repo boundary": (
        "repo",
        "repository",
        "standalone",
        "mixed checkout",
        "branch",
    ),
    "File boundary": (
        "single file",
        "one file",
        "only modify",
        "do not modify",
        "don't modify",
        "isolated",
    ),
    "Publish boundary": (
        "commit",
        "push",
        "publish",
        "release",
        "tag",
        "v0.1",
    ),
    "Memory boundary": (
        "memory",
        "memories",
        "remember",
        "save this",
    ),
}


@dataclass(frozen=True)
class Report:
    objective: str
    constraints: list[str]
    current_scope: list[str]
    local_scope_guard: list[str]
    drift_risks: list[str]
    ambiguities: list[str]
    next_small_step: str
    stop_conditions: list[str]
    final_judgment: str


def analyze_task(text: str) -> Report:
    cleaned = _normalize(text)
    sentences = _split_sentences(cleaned)

    objective = _extract_objective(sentences, cleaned)
    constraints = _extract_constraints(sentences)
    current_scope = _extract_scope(sentences, objective)
    local_scope_guard = _local_scope_guard(cleaned)
    drift_risks = _detect_drift(cleaned)
    ambiguities = _detect_ambiguities(sentences)
    next_small_step = _recommend_next_step(current_scope, constraints, drift_risks)
    stop_conditions = _stop_conditions(objective, constraints)
    final_judgment = _judge(drift_risks, ambiguities, constraints)

    return Report(
        objective=objective,
        constraints=constraints,
        current_scope=current_scope,
        local_scope_guard=local_scope_guard,
        drift_risks=drift_risks,
        ambiguities=ambiguities,
        next_small_step=next_small_step,
        stop_conditions=stop_conditions,
        final_judgment=final_judgment,
    )


def render_report(report: Report) -> str:
    sections = {
        "Objective": report.objective,
        "Constraints": _bullets(report.constraints),
        "Current Scope": _bullets(report.current_scope),
        "Local Scope Guard": _bullets(report.local_scope_guard),
        "Drift Risks": _bullets(report.drift_risks),
        "Ambiguities": _bullets(report.ambiguities),
        "Next Small Step": report.next_small_step,
        "Stop Conditions": _bullets(report.stop_conditions),
        "Final Judgment": report.final_judgment,
    }
    return "\n\n".join(f"## {name}\n{sections[name]}" for name in SECTION_ORDER)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def _split_sentences(text: str) -> list[str]:
    if not text:
        return []

    rough = re.split(r"(?<=[.!?])\s+|(?:\s+-\s+)", text)
    return [part.strip(" -") for part in rough if part.strip(" -")]


def _extract_objective(sentences: list[str], text: str) -> str:
    label_match = re.search(r"(?:goal|objective|task)\s*:\s*(.+?)(?:\.|$)", text, re.IGNORECASE)
    if label_match:
        return _clip(label_match.group(1))

    command_pattern = re.compile(
        r"^(?:build|create|make|implement|fix|update|refactor|remove|write)\s+(.+?)(?:\.|$)",
        re.IGNORECASE,
    )
    for sentence in sentences:
        match = command_pattern.search(sentence)
        if match:
            return _clip(match.group(1))

    if sentences:
        return _clip(sentences[0])
    return "No task text provided."


def _extract_constraints(sentences: list[str]) -> list[str]:
    constraints = [
        sentence
        for sentence in sentences
        if any(marker in sentence.lower() for marker in CONSTRAINT_MARKERS)
    ]
    return _dedupe(constraints) or ["No hard constraints detected; verify before coding."]


def _extract_scope(sentences: list[str], objective: str) -> list[str]:
    scoped = [
        sentence
        for sentence in sentences
        if not sentence.lower().startswith(("do not", "don't", "avoid", "no "))
    ]
    scoped = [
        sentence
        for sentence in scoped
        if any(sentence.lower().startswith(verb) for verb in BUILD_VERBS)
        or any(f" {verb} " in sentence.lower() for verb in BUILD_VERBS)
    ]
    if objective and objective != "No task text provided.":
        scoped.insert(0, f"Primary work: {objective}")
    return _dedupe(scoped) or ["Clarify the intended code change before editing files."]


def _detect_drift(text: str) -> list[str]:
    lowered = text.lower()
    risks: list[str] = []

    for label, patterns in DRIFT_PATTERNS.items():
        hits = [pattern for pattern in patterns if pattern in lowered]
        if hits:
            risks.append(f"{label}: prompt mentions {', '.join(hits[:3])}. Keep this subordinate to the objective.")

    if "simple" in lowered and any(word in lowered for word in ("comprehensive", "full", "all", "framework")):
        risks.append("Conflicting scale: the prompt asks for simplicity while also inviting broad coverage.")

    if not risks:
        risks.append("No obvious drift trigger found; still stop after the smallest working change.")

    return risks


def _local_scope_guard(text: str) -> list[str]:
    lowered = text.lower()
    guards: list[str] = []

    for label, patterns in LOCAL_SCOPE_PATTERNS.items():
        hits = [pattern for pattern in patterns if pattern in lowered]
        if hits:
            guards.append(f"{label}: detected {', '.join(hits[:3])}. Keep work inside the named local boundary.")

    if "do not modify" in lowered or "don't modify" in lowered:
        guards.append("Modification guard: treat excluded paths or layers as out of scope unless the user reverses that constraint.")

    if "standalone" in lowered and ("workspace" in lowered or ".codex" in lowered):
        guards.append("Isolation guard: prefer the standalone repo over workspace-level Codex configuration.")

    return _dedupe(guards) or ["No explicit local boundary detected; touch only files required by the objective."]


def _detect_ambiguities(sentences: list[str]) -> list[str]:
    found: list[str] = []
    for sentence in sentences:
        lowered = sentence.lower()
        if any(pattern in lowered for pattern in AMBIGUITY_PATTERNS):
            found.append(f"Ambiguous term in: {sentence}")
        if "?" in sentence:
            found.append(f"Open question: {sentence}")

    return _dedupe(found) or ["No major ambiguity detected from the prompt text."]


def _recommend_next_step(scope: list[str], constraints: list[str], drift_risks: list[str]) -> str:
    if scope and not scope[0].startswith("Clarify"):
        base = scope[0].replace("Primary work: ", "")
        return f"Make the smallest inspectable change that proves: {base}"

    if constraints and constraints[0].startswith("No hard"):
        return "Ask one clarifying question before editing, then implement only the confirmed slice."

    if drift_risks:
        return "Write a minimal failing test or example for the objective before changing implementation."

    return "Identify one file and one behavior to change, then stop for verification."


def _stop_conditions(objective: str, constraints: list[str]) -> list[str]:
    stops = [
        "Stop once the objective is demonstrably satisfied.",
        "Stop before adding unrelated features, polish, frameworks, persistence, or service calls.",
        "Stop if a required behavior or constraint cannot be inferred from the prompt.",
    ]
    if objective != "No task text provided.":
        stops.append(f"Stop if work no longer directly supports: {objective}")
    if constraints and not constraints[0].startswith("No hard"):
        stops.append("Stop if satisfying the next idea would violate a listed constraint.")
    return stops


def _judge(drift_risks: list[str], ambiguities: list[str], constraints: list[str]) -> str:
    has_real_drift = not (
        len(drift_risks) == 1 and drift_risks[0].startswith("No obvious")
    )
    has_real_ambiguity = not (
        len(ambiguities) == 1 and ambiguities[0].startswith("No major")
    )
    has_constraints = not (
        len(constraints) == 1 and constraints[0].startswith("No hard")
    )

    if has_real_drift and has_real_ambiguity:
        return "Proceed cautiously: narrow the implementation slice and resolve ambiguity before broad edits."
    if has_real_drift:
        return "Proceed, but treat drift warnings as boundaries around the next coding step."
    if has_real_ambiguity and not has_constraints:
        return "Clarify first: the prompt lacks enough hard boundaries for safe autonomous coding."
    if has_constraints:
        return "Proceed with a small implementation pass bounded by the detected constraints."
    return "Proceed only with a tiny reversible change, then verify against the original objective."


def _bullets(items: Iterable[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def _clip(text: str, limit: int = 220) -> str:
    text = text.strip(" :-")
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def _dedupe(items: Iterable[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result
