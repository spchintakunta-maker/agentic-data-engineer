# Security model

This is a personal localhost workbench. Managed tools use role allowlists and bounded paths; the UI trusts local processes and requires the exact loopback Host and Origin plus a JSON content type for API calls. Artifacts render as text. No arbitrary shell or production write tools are exposed.

The human CLI and local SQLite files are trusted. A process running as the same OS user, or an external harness with unrestricted shell/filesystem tools, is outside this boundary. Markdown files are instructions, not an OS sandbox. Do not tunnel the server onto a public interface.

Choose a narrow source root. Source filename filters cannot detect every embedded secret. API keys are not persisted, but task context and tool outputs can be sensitive. Keep runtime state private. Export is explicit and includes project discussions; inspect before sharing.

If you discover a vulnerability, avoid publishing real credentials or private project content. Contact the repository owner through a private channel if available. No private reporting address is invented by this starter package.
