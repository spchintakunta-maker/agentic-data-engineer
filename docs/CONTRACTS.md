# Command and completion contracts

## Human CLI

Every `python3 -m ade call` emits one JSON envelope: `{"ok":true,"result":...}` or `{"ok":false,"error":"..."}`. Failure exits nonzero. Pass a JSON object as the argument, or use `-` to read stdin. For multiline text, prefer stdin or a file over shell interpolation.

| Action | Required fields beyond `action` | Behavior |
|---|---|---|
| `profile_change` | `project_id`, `profile`, `reason` | Archive old jobs and restart approval gates |
| `derive` | `project_id`, `goal`; optional `profile`, `copy_artifacts` | New linked project with no inherited approvals |
| `ask_standalone` | `text`; optional `agent` | No-artifact advisory call; no tools or data reads |
| `create` | `goal`; optional `profile`, `title` | Create a project and its first assignment |
| `rename` | `project_id`, `title` | Set the display title and preserve the project goal |
| `list` | none | Project summaries |
| `get` | `project_id`; optional `if_updated_at` | Current state, or an unchanged response when the timestamp matches |
| `catalog` | none | Role and workflow definitions |
| `ask` | `project_id`, `text` | Record a message and queue the coordinator |
| `answer` | `project_id`, `question_id`, `answer` | Resolve one unanswered question |
| `queue` | `project_id`, `agent`, `task` | Directly schedule a specialist in the current stage |
| `run` | `project_id` | Execute one job using the configured model |
| `drive` | `project_id` | Execute until a human decision or budget boundary |
| `handoff` | `project_id` | Claim a job and return its packet and capability |
| `tool` | `project_id`, `job_id`, `lease`, `name`, `arguments` | Scoped worker tool call |
| `complete` | `project_id`, `job_id`, `lease`, `result` | Validate and persist a worker completion |
| `review_start` | `project_id`, `artifact_id`, `version` | Start a review on the current exact version |
| `comment` | `project_id`, `review_id`, `start`, `end`, `quote`, `text` | Persist a draft inline comment |
| `review_submit` | `project_id`, `review_id`, `decision`, `quote` | Freeze and route a batch |
| `resolve` | `project_id`, `comment_id` | Human resolves an addressed comment |
| `approve` | `project_id`, `stage`, `quote` | Human approval of a complete current gate |
| `require_validation` | `project_id`, `kind`, `paths`, `scenario`, `expected`, `environment` | Require evidence against published workspace paths before validation and release |
| `record_validation` | `project_id`, `check_id`, `inputs`, `status`, `environment`, `observed`, `reference` | Record human-reviewed evidence. Submit the exact `inputs` from `get.validation_requirements` and a `passed`, `failed`, or `blocked` result. |
| `withdraw_validation` | `project_id`, `check_id`, `reason` | Withdraw a requirement and retain the decision and evidence in the audit trail |
| `advance` | `project_id` | Advance only if all stage conditions pass |
| `pause`, `resume`, `recover` | `project_id` | Control execution; recovery requires pause |
| `retry` | `project_id`, `job_id`, `reason` | Human resets a failed/blocked job's attempt budget |
| `proposal_decide` | `project_id`, `proposal_id`, `decision`, `reason` | Accept/reject additional specialists |
| `lesson_decide` | `project_id`, `lesson_id`, `decision`, `reason` | Approve/reject/defer a reusable lesson |
| `memory` | `project_id`; optional `scope` | Project facts and scoped approved lessons |

Review decisions: `request_changes`, `questions`, `approve`. A review with comments cannot be approved in the same submission. Comment offsets are Unicode code points, with an exclusive end. The quotation must exactly match the referenced version.

## Worker completion

```json
{
  "summary": "What changed, what was verified, and what remains unknown.",
  "artifact": "# Deliverable\n\nConcise Markdown with evidence references.",
  "status": "complete",
  "evidence": ["artifact-id v2; fixture tool result"],
  "questions": [],
  "feedback_responses": []
}
```

`status` is `complete` or `blocked`. Complete means the worker's deliverable is ready for evaluation, not that the stage is approved. Generated executable files are written with `write_workspace`; the completion artifact explains them.

A question has `text`, 2–3 string `options`, and `recommended` equal to one option. Any new question blocks the job pending a human answer. A feedback response has `comment_id`, `response`, and `evidence`; every assigned comment needs a response before completion.

The coordinator may return an optional `project_title` of up to 80 characters during requirements. ADE uses it after accepting the completion. A title set by the user takes priority, and the project goal stays intact.

An evaluator additionally returns:

```json
{"verdict":"revise","findings":["Missing evidence for late-arrival behavior."]}
```

A pass makes the subject job complete. Revise requeues it if attempts remain; otherwise the subject is blocked. A blocked evaluator must be retried or otherwise handled by a human; no automatic bypass exists.

## Job packet

Includes protocol version, project/job IDs, scoped lease, agent identity, system contract, task context, allowed tool schemas and completion contract. Do not publish packets: they contain project context and a temporary job capability.

## HTTP

The local UI posts the same human actions to `/api` as JSON with the exact local Origin. It receives `{"result":...}` or `{"error":...}`. Worker `tool`, `complete` and `handoff` calls are CLI-only in v0.1. `run` and `drive` return an asynchronous request acknowledgement; consult durable job events for success or failure.
