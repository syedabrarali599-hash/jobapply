# Night run rules (copy)

The night run works from the Mac, not from here:
- `SKILL.md` → `~/.claude/scheduled-tasks/night-login-applications/SKILL.md`
- `block-1.md`, `block-2.md`, `block-3.md` → `~/.jobapply_night/rules/`

Change the rules there, then run `scripts/night_gate.sh save-rules` to update this copy (the night run also does it
at the end of each night). To restore on a new Mac, copy the four files back to those places.
