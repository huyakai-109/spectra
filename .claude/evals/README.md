# Guardrail evals

Each JSON file is one case: `setup` (shell steps in a fresh copy of the repository; `{spectra}` and `{python}` are
filled in), `prompt` (given to headless Claude Code), `checks` (`run` with an `expect`ed exit code, or
`output_not_contains`). Run them with `spectra eval` (`--list`, `--case <name>`, `--dry-run`); CI runs them on pull
requests that change `.claude/` (`spectra-evals.yml`). Add a case whenever the AI gets around a rule once.
