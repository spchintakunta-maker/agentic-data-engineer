# Orders pipeline workshop

Learn ADE by building a reporting table from synthetic orders and checking what happens when data arrives twice or out of order. You can read the full guide in your browser. The hands-on exercises run locally and use scripted workers.

<!-- workshop-opening:start -->
In your local ADE checkout, open `demos/orders-replay/tutorial/index.html` in your browser. You can double-click the file in Finder or your file manager.
<!-- workshop-opening:end -->

Start with **Watch the dashboard walkthrough** or **Read the full project walkthrough** to see what ADE asks you and which evidence to inspect. When you want to try it yourself, choose **Set up your workbench**. The hands-on guide has four chapters.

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
