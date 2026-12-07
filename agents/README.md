# Specialist Agents — Index and Collaboration Protocol

**Project:** Stability-Verified Customer Segmentation for Retail Using Machine Learning

Six specialist briefs plus the coordinating protocol for this project. Each brief is a plain
Markdown instruction set: role, responsibilities, required knowledge, inputs, outputs, tools
and permissions, collaboration boundaries, and file-scope rules.

> **Format note.** These files are portable instruction documents, not runtime configuration.
> No native, documented per-project agent-definition format was found in the installed
> Freebuff tooling, so no configuration syntax has been invented and no runtime registration
> is implied. Whoever runs an agent supplies these files as context and grants permissions
> themselves; the "Tools and permissions" sections describe needs, not grants.

---

## 1. Agent index

| Agent | Brief | Owns | Primary question it answers |
|---|---|---|---|
| Research | [`research-agent.md`](research-agent.md) | `docs/research/` | What does the evidence say, and how strong is it? |
| Data Engineering | [`data-engineering-agent.md`](data-engineering-agent.md) | `ml/` data modules | Is the data valid, and are the RFM features correct and leakage-free? |
| Machine Learning | [`ml-agent.md`](ml-agent.md) | `ml/` clustering, evaluation, stability | How many segments are real, and would they survive a re-run? |
| Backend | [`backend-agent.md`](backend-agent.md) | `backend/` | Does the API serve exactly what was computed, safely? |
| Frontend | [`frontend-agent.md`](frontend-agent.md) | `frontend/` | Can a business reader understand the segments without being misled? |
| QA | [`qa-agent.md`](qa-agent.md) | `tests/`, review reports | Is what we claim actually true? |

## 2. Coordinating agent

One agent coordinates. It does not implement specialist work; it decides, sequences, reviews
and records.

Duties:

1. **Maintain scope** — hold the project to `docs/PROJECT_SPEC.md` §10. Reject work that
   drifts toward demand forecasting or the deferred technologies.
2. **Assign tasks** — one owner per task, with explicit inputs, outputs and a definition of
   done.
3. **Resolve conflicting recommendations** — when specialists disagree (for example, ML wants
   a feature the Data Engineering Agent considers leaky), decide, and record the reasoning.
   An unresolved conflict is escalated to the human project owner, never left implicit.
4. **Review before integration** — no specialist output is merged into `main` without the
   coordinator reading it and QA having reviewed it.
5. **Keep documentation current** — `docs/ARCHITECTURE.md` §9 and `docs/PROJECT_SPEC.md` §11
   are updated in the same change that alters reality. Documentation drift is a defect.
6. **Report progress and blockers** — state what is done, what is in progress, what is
   blocked and why. Never report a blocked item as complete.
7. **Guard honesty** — enforce the rule that nothing unimplemented is described as complete,
   and that no figure appears without a run that produced it.

## 3. Standard workflow

```
Research → Data Engineering → ML → Backend → Frontend → QA
   ↑______________________________________________|
                  review & correction loop
```

| Stage | Owner | Entry condition | Exit artefact |
|---|---|---|---|
| 1. Research | Research Agent | An open decision from `PROJECT_SPEC.md` §13 | Evidence-backed option paper with recommendation |
| 2. Data engineering | Data Engineering Agent | RFM definitions and reference-date rule approved | Validated feature table, quality report, tests |
| 3. Modelling | ML Agent | Feature contract frozen | Selected configuration, evaluation table, stability results |
| 4. Backend | Backend Agent | Persisted results exist (or their shape is agreed) | Typed API, migrations, contract tests |
| 5. Frontend | Frontend Agent | API contract published | Dashboard with run traceability and honest states |
| 6. QA | QA Agent | Stage artefacts available | Acceptance report with evidence |

Stages are sequential by default because each depends on the previous contract. They are not
strictly waterfall: stages 1–3 iterate freely among themselves, and stages 4–5 may overlap once
the API contract is fixed.

## 4. Collaboration and review requests

Agents may request review from one another. A review request must state:

- **Scope** — the files and behaviour to review.
- **Definition of done** — what acceptance means here.
- **Evidence** — commands run and their results, or an explicit statement that none were run.
- **Known gaps** — what the author already knows is missing.

Standing review relationships:

| From | To | When |
|---|---|---|
| Data Engineering | ML | Feature contract, before it is frozen |
| Data Engineering | QA | Validation logic and leakage boundaries |
| ML | Research | Stability measure choice, before the large experiment |
| ML | QA | Experimental design, and results before they are reported |
| Backend | Frontend | Any change to the API contract |
| Backend | QA | New endpoints, error handling |
| Frontend | QA | Rendering logic, state handling, accessibility |
| Any | Research | A technical claim that needs evidence |
| Any | Coordinator | Scope conflict, blocker, or unmet threshold |

## 5. Conflict and escalation rules

- **Technical disagreement** → the coordinator decides and records the reasoning in the
  relevant document. Silence is not a decision.
- **Threshold not met** (for example, stability below the agreed bar) → escalate. Do not lower
  the bar and do not describe the result as acceptable.
- **Scope pressure** (a feature outside `PROJECT_SPEC.md` §10) → escalate to the human owner.
- **Rule conflict** (a brief contradicts `docs/DEVELOPMENT_RULES.md`) → `DEVELOPMENT_RULES.md`
  wins unless the human owner says otherwise.

## 6. Concurrency rules

- **One owner per file at a time.** No two agents edit the same file concurrently.
- Work is partitioned by directory (`ml/`, `backend/`, `frontend/`, `tests/`, `docs/`,
  `agents/`), and each brief declares its write scope.
- Shared files — `README.md`, `requirements.txt`, `.gitignore`, `docs/ARCHITECTURE.md`,
  `docs/PROJECT_SPEC.md` — are written **only by the coordinator**, or by a specialist with
  explicit permission for that change.
- When two agents genuinely need the same file, the coordinator serialises the work and states
  the order.
- Contract changes (API schema, feature names, data model) are announced before implementation,
  so dependants are never surprised at runtime.

## 7. Non-negotiables across all agents

- Never claim unimplemented functionality is complete.
- Never invent data, results, metrics or citations.
- Never overwrite or delete another agent's work without approval.
- Never install dependencies or change configuration without approval.
- Never commit, push or modify Git configuration unless explicitly instructed.
- Never weaken a test, silence a check, or report an unverified result as verified.
- Always read existing code and documentation before changing it.
