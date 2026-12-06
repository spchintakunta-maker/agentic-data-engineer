# Orders pipeline workshop

Learn ADE by building a reporting table from synthetic orders and checking what happens when data arrives twice or out of order. The workshop runs locally and uses scripted workers.

From the ADE checkout, open the workshop in your browser:

```bash
python3 -c 'from pathlib import Path; import webbrowser; webbrowser.open(Path("demos/orders-replay/tutorial/index.html").resolve().as_uri())'
```

Choose **Set up your workbench**. The guide walks through four chapters.

1. Build the first orders table and confirm two rows and $120 in revenue.
2. Reproduce a duplicate delivery, review the fix, and confirm the retry returns $120.
3. Trace the revenue report to its source and check key uniqueness.
4. Preserve a corrected order when the old delivery arrives again and verify a total of $125.

The workshop uses Bash or Zsh, Git, uv and Python 3.13. The setup chapter explains where projects are stored and which commands produce each checkpoint. Keep the guide and ADE dashboard open in separate browser tabs while running the steps.

## Preview the retry in your browser

<details>
<summary>First load and failed retry</summary>

The first load has two orders totaling $120. An append-only retry counts the $40 order twice. The run now has three rows totaling $160.

</details>

<details>
<summary>After the fix</summary>

The revised SQL replaces an existing order by ID. Replaying the same batch leaves two rows and a total of $120. During the workshop, compare the failed and passing reports before approving the fix.

</details>

[Back to demos](../README.md) · [Report a documentation issue](../../SUPPORT.md)
