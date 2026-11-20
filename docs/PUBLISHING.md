# Publish a clean repository

The source package is prepared for a public GitHub repository. Nothing is automatically committed, pushed or deployed.

## Before publication

Run the verification commands in README.md. Review LICENSE, README and VERIFICATION so the public claims match the implementation. The current license is MIT. All bundled examples are synthetic.

Keep `.ade/`, API keys, job packets, worker request files and private project exports out of the repository. The release packager uses an explicit source allowlist and excludes runtime data. No personal source repository was scanned during package creation.

## Create the release archive

```bash
python3 scripts/package_release.py
```

This creates `agentic-data-engineer.zip` beside the checkout. Extract it and use the `agentic-data-engineer` folder as the repository root.

## GitHub options

Use GitHub's repository creation/upload interface, or create an empty public repository in your account and use the commands below after reviewing the package. Replace the remote with your actual repository URL; no account or repository has been guessed.

```bash
git init -b main
git add README.md LICENSE CONTRIBUTING.md SECURITY.md AGENTS.md CHANGELOG.md .gitignore .github pyproject.toml setup.py MANIFEST.in ade agents skills config web tests evals examples scripts docs
git commit -m "Introduce local agentic data engineering workbench"
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
```

Do not use `git add .` on a folder that also contains private exports. The explicit list above matches the intended public source. The CI workflow runs deterministic tests and catalog validation without model credentials.

Suggested description: **Local, model-neutral data engineering agents with scoped tools, versioned artifacts, inline review, and evidence-based human approval.**

Suggested topics: `data-engineering`, `ai-agents`, `human-in-the-loop`, `llm`, `developer-tools`, `data-quality`.

## Future releases

Version workflow and tool contracts; preserve compatibility or provide migrations before changing persisted project state. Record newly verified integrations separately from planned support. Add real model benchmark results only when actually run, with model and dataset versions.
