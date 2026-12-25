# Managed settings for an organisation

Company-wide rules that no project or person can override. An admin places the files on each machine:

| OS | Folder |
|---|---|
| macOS | `/Library/Application Support/ClaudeCode/` |
| Linux, WSL | `/etc/claude-code/` |
| Windows | `C:\Program Files\ClaudeCode\` |

- `managed-settings.json`: never read secrets, never force-push, no bypass-permissions mode. Add your own rules.
- `20-telemetry.json` (optional, into `managed-settings.d/` in the same folder): OpenTelemetry metrics and events to
  your collector. Set `OTEL_EXPORTER_OTLP_ENDPOINT` first. A repository's own settings cannot turn telemetry on, so it
  belongs here.

Check on a machine with `/status` in Claude Code. The Spectra hooks and gates still come from each project's
`.claude/settings.json`; these files add the company floor under them.
