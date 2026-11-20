# First local walkthrough

## 1. Run the example

From the checkout:

```bash
python3 -m ade demo
python3 -m ade serve --port 8765
```

Keep the server terminal running. Open `http://127.0.0.1:8765`, paste the printed token, and select **Validate synthetic incremental order loads**.

## 2. Inspect evidence

Open **Artifacts**. The contract describes latest-version-wins CDC with tombstones. Select **Executed local validation** to inspect actual fixture results. The day column represents logical partitions; no physical warehouse partitions were tested.

## 3. Review in chunks

Select a passage with the mouse. Enter feedback and click **Save draft comment**. Repeat for other passages. These comments are persisted but do not queue revisions yet.

Choose **Request changes** and click **Submit review**. Enter the review decision in the application dialog and click **Continue**. The original quotation, version, comment and submission are retained. The owner's work is queued; a model or external harness is still needed to revise it.

After revision, inspect the agent's response and evidence, then mark the comment resolved. The stage cannot be approved while blocking comments remain unresolved. Selecting **Approve artifact** does not by itself advance a stage.

## 4. Answer a question

Open **Questions**, choose **Local fixtures**, and submit. Open **Memory** to see the recorded answer. The CLI reads exactly the same project state:

```bash
python3 -m ade call '{"action":"list"}'
```

Use the returned project ID:

```bash
python3 -m ade call '{"action":"get","project_id":"PROJECT_ID"}'
```

## 5. Create real work

Click **New project** and give a goal, for example: “Add an orders YAML configuration using the existing framework.” Initial keyword routing chooses `config`. For an explicit profile:

```bash
python3 -m ade call '{"action":"create","goal":"Add an orders YAML configuration","profile":"config"}'
```

Configure a model as described in HARNESSES.md, or use an external harness. In the UI, **Run to next human decision** processes sequential jobs until input or approval is needed. **Run one agent** is useful when debugging a role. Job status and events show the durable outcome; a request acknowledgement alone is not completion.

## 6. Human gates

Inspect the requirement/design/task-plan/validation/release artifacts and evidence. Approve the current gate with your own words, then continue. The validation gate is where you attach and inspect any externally executed development-run evidence; no automatic warehouse run occurs.

If a worker died, pause the project, use the CLI `recover` action, then resume. Do not recover a job whose worker is still operating. Failed or blocked jobs can be retried with an explicit reason.

## 7. Export

```bash
python3 -m ade export PROJECT_ID ./my-project-export
```

The destination must not exist. It contains project state (without active worker capabilities), all artifact versions, a human decision record and generated workspace files. Inspect contents before publishing. Runtime state and source excerpts are excluded from the repository package by default.
