# Start your first project

For a guided first run, open the [orders workshop](../demos/orders-replay/TUTORIAL.md) locally. Its four chapters use scripted workers and start a local dashboard for you. Follow the steps below when you want to run your own project with a configured worker.

## Create your project

From the checkout, start the workbench. This command prints the dashboard address and keeps serving it while the terminal is open.

```bash
python3 -m ade serve
```

If you use Claude Code, [create the project with `ade claude`](HARNESSES.md#use-claude-code-with-a-dashboard-project) in a second terminal. Open the printed dashboard address to review the work.

To create the project in the dashboard, open its address, select **+ New project**, and enter your goal. For example, enter “Add an orders YAML configuration.” Check that the project heading matches your request. Select **Copy ID** under the title if you plan to export the results.

If you prefer the CLI, open another terminal, activate the [ADE environment](HARNESSES.md) and set the same projects root. It creates a separate config project and returns its ID. Choose one creation method for this exercise.

```bash
PROJECT_ID="$(ade create --profile config 'Add an orders YAML configuration')"
echo "$PROJECT_ID"
```

## Work on two projects in the same repository

Open a terminal in your local pipeline checkout and describe the first change.

```bash
ade start "Make order retries safe"
```

ADE opens a shell in the new project’s working folder. Run `ade continue` to begin. Type `exit` to return to your previous shell.

To work on a second change, open another terminal in the same checkout.

```bash
ade start "Handle corrected order amounts"
```

Each terminal now works on its own project. To return to an existing project later, use `ade projects` from the checkout root and change into the listed directory. In scripts, `ade create` still prints a project ID.

Each branch starts at the repository’s current commit. Local edits in the original checkout stay there. Agents read and write the project’s working copy. Review the changes with `git diff` and `git status`. You decide when to commit, merge or remove a worktree. A project derived from a Git-backed parent starts at the parent branch’s current commit. Commit any parent code you want in the child checkout first. Use `ade start --from-current "New goal"` inside the parent project to open a child shell with its review artifacts.

The dashboard also creates a worktree when its configured source is a Git repository root. An ordinary source folder keeps the existing read-only source and separate output directory.

## Run the next task

If you launched with Claude Code, continue work in that session. To connect it to a project you already created, [open that project with Claude Code](HARNESSES.md#use-claude-code-with-a-dashboard-project). With a [managed model configured](HARNESSES.md), select **Workflow → Run until input needed** to run jobs until ADE needs your decision. **Run next task** runs one ready job. **Activity** shows which attempt produced each result.

The **Terminal** tab gives you copyable commands with this project’s ID and workspace already filled in.

Workflow shows the current task, its agent, and elapsed time while it runs. Select a stage to see its tasks and select an agent in the diagram to open its work or the exact attempt. On the **Agents** tab, **Project agents** shows who worked on your project and **Full catalog** also shows available specialists. Open a lead to see its reports and the tasks it delegated.

In the same terminal, use the project ID to continue to the next decision.

```bash
ade continue "$PROJECT_ID"
```

When ADE pauses for approval, open the named stage in the dashboard. After reviewing the requirements, for example, record your own reason and continue.

```bash
ade approve "$PROJECT_ID" requirements 'The requirements cover the orders configuration I requested.'
ade continue "$PROJECT_ID"
```

## Review a decision

1. In **Artifacts**, search by title, file, or agent and filter by stage. To see the exact version a task produced, select its stage in **Workflow** and open the artifact from the task card.
2. Read the evidence before approving. For a retry fix, check the actual rows and amounts before and after the retry, then verify the passing report names the SQL version you intend to release.
3. If a finding needs work, select the passage in the current artifact, enter your feedback, choose **Save draft comment**, then **Request changes → Submit review**. Check the revised artifact and resolve the comment once the evidence addresses it.
4. When the evidence supports the decision, return to **Workflow**, open the linked artifacts under the stage approval, and enter your reason. Validation approval accepts the test evidence. Routine defects can go back to development during testing.

If a task fails, select **Inspect task and retry** in Workflow, read the error, and authorize a retry once you have addressed the cause. If a worker has stopped unexpectedly, pause the project. After confirming the worker has exited, select **Requeue interrupted task**, then resume. If the dashboard loses its connection, leave the project open while it reconnects. If the dashboard is connected and the task reports a model server error, check the model server or [runner configuration](HARNESSES.md).

## Export the finished project

When Workflow shows **Project complete**, choose **Project actions → Download project ZIP**. The archive contains the generated workspace, versioned artifacts, and human decisions. Inspect it before sharing.

To export a folder from the terminal, use the same checkout and projects root as the dashboard. Paste your project ID when prompted.

```bash
printf 'Project ID: '
read -r ADE_EXPORT_PROJECT
python3 -m ade export "$ADE_EXPORT_PROJECT" "./export-$ADE_EXPORT_PROJECT"
```

Open the export’s `decisions.md` to find your approval and inspect the final files under `workspace/`. If that export folder already exists, choose a new destination.
