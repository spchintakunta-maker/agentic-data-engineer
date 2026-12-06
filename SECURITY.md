# Security model

This is a personal localhost workbench. Managed tools use role allowlists and bounded paths; the UI trusts local processes and requires the exact loopback Host and Origin plus a JSON content type for API calls. Artifacts render as text. No arbitrary shell or production write tools are exposed.

The human CLI and local SQLite files are trusted. A process running as the same OS user, or an external harness with unrestricted shell/filesystem tools, is outside this boundary. Markdown files are instructions, not an OS sandbox. Do not tunnel the server onto a public interface.

Choose a narrow source root. Source filename filters cannot detect every embedded secret. API keys are not persisted, but task context and tool outputs can be sensitive. Keep runtime state private. Export is explicit and includes project discussions; inspect before sharing.

## Report a vulnerability

If **Report a vulnerability** is available on the repository's Security tab, submit the report there. Otherwise, use an existing private contact channel with the maintainer. If you need a channel, open a public issue asking for one without identifying the affected component or giving reproduction details.

In the private report, include the affected version, impact, and minimal reproduction using synthetic data. Keep credentials and private artifacts out of the report.
