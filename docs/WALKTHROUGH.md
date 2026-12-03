# Start your first project

[Documentation index](README.md) · [Project home](../README.md)

From the checkout, run `python3 -m ade serve`. Keep the terminal running. Open the local address it prints.

Choose **New project** and describe your goal. To create the same kind of project from the CLI, run:

```bash
python3 -m ade call '{"action":"create","goal":"Add an orders YAML configuration","profile":"config"}'
```

Configure a model using the [runner setup guide](../README.md#choose-how-to-run-ade), or use an external harness. In the UI, **Run to next human decision** processes sequential jobs until input or approval is needed. **Run one agent** is useful when debugging a role. Job status and events show the durable outcome; a request acknowledgement alone is not completion.

## Review an agent’s work

Open **Agents**, choose the role, then select **Questions** to answer its questions or **Artifacts** to review its output. Select a passage, save your draft comment, and submit the review when ready. After revision, check the agent’s response and mark addressed comments resolved.

## Human gates

Inspect the requirement/design/task-plan/validation/release artifacts and evidence. Approve the current gate with your own words, then continue. The validation gate is where you attach and inspect any externally executed development-run evidence; no automatic warehouse run occurs.

If a worker died, pause the project, use the CLI `recover` action, then resume. Do not recover a job whose worker is still operating. Failed or blocked jobs can be retried with an explicit reason.

## Export

```bash
python3 -m ade export PROJECT_ID ./my-project-export
```

The destination must not exist. It contains project state (without active worker capabilities), all artifact versions, a human decision record and generated workspace files. Inspect contents before publishing. Runtime state and source excerpts are excluded from the repository package by default.
