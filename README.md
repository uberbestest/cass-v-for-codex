# Cass-V for Codex

Cass-V for Codex is a small local command-line agent for checking coding prompts before Codex starts editing. It extracts the objective, constraints, local scope boundaries, likely scope drift, ambiguity, the next smallest safe step, and stop conditions.

It is intentionally rule-based and inspectable. It does not call an API, use a model, collect telemetry, or contact external services.

## What It Does

- Reads a coding task from arguments, stdin, or a text file.
- Produces a fixed nine-section report:
  1. Objective
  2. Constraints
  3. Current Scope
  4. Local Scope Guard
  5. Drift Risks
  6. Ambiguities
  7. Next Small Step
  8. Stop Conditions
  9. Final Judgment
- Warns about common coding-agent failure modes:
  - overbuilding
  - broad refactors
  - proxy substitution
  - polishing loops
  - ambiguous requirements
- Flags local scope boundaries such as standalone repos, workspace-level Codex config, excluded files, memory updates, commits, pushes, and v0.1 release limits.
- Recommends the smallest useful implementation step.

## What It Does Not Do

- It does not replace Cass-V Lite.
- It does not run a recursive audit.
- It does not decide whether a project is good, complete, ethical, or worth building.
- It does not edit code.
- It does not inspect the repository.
- It does not use network calls, API keys, external services, or telemetry.

This is a Codex-native interpretation of Cass-V: a local babysitter for scope, drift, loops, and token waste during coding work.

## Project Structure

```text
cass-v-for-codex/
  cass_v_for_codex/
    agent.py
    cli.py
  examples/
    bounded_task.input.txt
    bounded_task.output.txt
    drift_prone_task.input.txt
    drift_prone_task.output.txt
  tests/
    test_agent.py
  README.md
  pyproject.toml
```

## Run It

From this directory:

```powershell
python -m cass_v_for_codex "Build a CLI that reads a prompt and reports drift risks. Keep it plain Python. No network calls."
```

Read from a file:

```powershell
python -m cass_v_for_codex --file examples\drift_prone_task.input.txt
```

Pipe input:

```powershell
Get-Content examples\bounded_task.input.txt | python -m cass_v_for_codex
```

Install as a local editable package if you want the `cass-v-codex` command:

```powershell
python -m pip install -e .
cass-v-codex --file examples\bounded_task.input.txt
```

## Run Tests

```powershell
python -m unittest discover -s tests
```

The tests cover section ordering and basic drift detection. They are intentionally small because the tool is intentionally small.

## Design Notes

- Plain Python keeps the tool local, cheap, and easy to inspect.
- The output contract is fixed through `SECTION_ORDER`.
- Detection is heuristic, not authoritative. The report should guide the next coding step, not pretend to be a complete analysis.
- The CLI accepts stdin, file input, or direct prompt text so it can sit naturally in a Codex workflow.
