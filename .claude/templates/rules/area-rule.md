---
paths:
  - "src/api/**"
---
# Backend rules

<!-- Template for .claude/rules/<area>.md (backend, frontend, infra, tests). The owning lead writes it in /spectra-discover.
     - Set `paths` to this area's real folders (narrow globs). A rule loads only when Claude reads a matching file.
     - Keep it under 60 lines: one imperative rule per bullet, the reason only when it is not obvious.
     - Add one short BAD/GOOD example for the rule people break most often.
     - Long explanations stay in docs/architecture/overview.md ("<Area> conventions"); link, do not copy.
     Delete this comment when done. -->

## Always
- Return errors in the team envelope with an error code (`Feature.Action.Reason`).
- Check authorisation on the resource in the handler, not only in the router.
- Use the query builder with bound parameters.

## Never
- Never log request bodies; they can hold personal data.

## Example
```python
# BAD
cur.execute(f"SELECT * FROM users WHERE email = '{email}'")
# GOOD
cur.execute("SELECT * FROM users WHERE email = %s", (email,))
```

## Commands
- Test this area: `pytest tests/api -q`
- Details: `docs/architecture/overview.md` > Backend conventions.
