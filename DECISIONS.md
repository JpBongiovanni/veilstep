# Decisions

- 2026-10-08 — PDF is Rules of Play (Salen & Zimmerman). Jump-cut 0.5 and the roll's seal shimmer are there so the action's outcome is discernable (ch. 3). One gravity value, not a heavier fall: the PDF is silent on jump curves and 02_COMBAT_SPEC names a single gravity.
- 2026-10-08 — Wall cling is available on the test ground. The shrine lock is milestone 4; gating it now would hide the slice.
- 2026-10-08 — Cling starts only when falling into a wall you are holding toward, sticks for 24 frames, then slides at 120 px/s (chosen; the spec did not name a slide speed). A wall jump uses the same vertical impulse as a ground jump.
- 2026-10-08 — Hurtbox stays in tuning.py until combat's actor JSON. Placeholder visual is 48px; hurtbox is 18×36.
- 2026-10-08 — Catalog root is resolved from the package location so `python -m src.main` does not depend on the shell's cwd.
- 2026-10-08 — Same-frame jump beats roll. Roll recovery is the only cancel, and only into a jump.
- 2026-10-08 — Room ends clamp the body without counting as cling walls, so the flat floor does not grow two extra walls.
- 2026-10-08 — Discrete full hop measures about 70px and a one-frame tap about 22px at the spec speeds. Tune only in tuning.py.
- 2026-10-08 — The page is a fixed-step mirror of the Python sim so the highland can be walked without a desktop window. Feel numbers stay in tuning.py; the TypeScript copy must match. Rules of Play, discernability: a tap-jump and a held jump have to read as different outcomes, so both builds share the 0.5 cut.
