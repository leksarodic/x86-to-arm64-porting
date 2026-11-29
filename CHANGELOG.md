# Changelog

## 2.1.1 — 2026-11-29

- CI moved to `actions/checkout@v7` and `actions/setup-python@v7` (both run on
  Node 24), clearing the Node 20 deprecation annotation.
- Added `.github/dependabot.yml` with a monthly check on action pins.

## 2.1 — 2026-11-28

- Added `scripts/validate-skill.py`: frontmatter, reference integrity, link
  resolution, path/token leak checks, SKILL.md size budget.
- Added CI (`.github/workflows/validate.yml`) running the checker on push and PR.
- Added a "when not to use" fence so the skill is not applied to ordinary source
  review or greenfield ARM64 work.
- Added a verdict template to `references/report-templates.md`, with a rule that
  blockers appear in one line rather than under a success summary.

## 2.0 — 2026-11-28

Restructured for agent use. Content is the same discipline; the shape is what
changed.

- Added six-question triage with a recommendation table and effort tiers.
- Added `→ Exit:` criteria to all eight phases.
- Added ARM64EC / ARM64X coverage for Windows plugin ecosystems.
- Added page-size hazards (4 KB / 16 KB / 64 KB) across macOS, Linux, Android.
- Promoted x86 TSO vs ARM64 weak memory ordering to a first-class hazard.
- Added a managed-runtime section (.NET 6+, Java, Electron, Python, Go, Rust).
- Split the single 308-line file into `SKILL.md` + three `references/` files.
- Added an x86→ARM64 instruction mapping table and per-OS verification commands.
- Added an anti-pattern list and `analysis/*.md` report templates.
- Fixed `long double` width (64 on Windows/macOS ARM64, 128 on Linux AArch64) and
  AArch64 `char` signedness.

## 1.0

Initial single-file skill: scope, eight phases, deliverables, expected layout.
