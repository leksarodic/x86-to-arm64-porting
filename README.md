# x86-to-arm64-porting

Agent skill for moving x86/x64 software to ARM64 — Windows on ARM, Linux
AArch64, macOS Apple Silicon, Android arm64-v8a.

It answers one question honestly: **can this program work on ARM64, and what is
the least fragile way to get there?** Then it holds the agent to evidence while
doing the work.

The repo *is* the skill directory: `SKILL.md` plus `references/`. Clone it
straight into a skills folder and it loads as-is.

## Install

```sh
# OpenCode / Agent Skills
git clone https://github.com/leksarodic/x86-to-arm64-porting.git \
  ~/.agents/skills/x86-to-arm64-porting

# Claude Code
git clone https://github.com/leksarodic/x86-to-arm64-porting.git \
  ~/.claude/skills/x86-to-arm64-porting

# Project-local (shared with the repo you are porting)
git clone https://github.com/leksarodic/x86-to-arm64-porting.git \
  .opencode/skills/x86-to-arm64-porting
```

The directory name becomes the skill ID, so keep it `x86-to-arm64-porting`.
Updating is a `git pull` in the installed directory.

## What it does

Six outcomes, evaluated in order of fragility — not preference:

| # | Outcome | Right when |
|---|---------|-----------|
| 1 | Existing OS emulation | The goal is "run it" and the OS already translates x86/x64 |
| 2 | Rebuild from source | Source and SDKs exist |
| 3 | Clean-room reimplementation | Source is gone, behavior is documented |
| 4 | Compatibility layer / shim | The incompatible surface is bounded |
| 5 | Binary translation engine | Instruction-level fidelity is required |
| 6 | No-go / partial scope | A critical component cannot be reproduced |

The skill lets options 1 and 2 win whenever they honestly can, and says "no" with
evidence when they cannot.

## Contents

| File | Purpose |
|---|---|
| `SKILL.md` | Mission, six-question triage, eight phases with exit criteria, anti-patterns, deliverables |
| `references/platform-and-engine-notes.md` | Per-OS emulation reality, native build paths, FEX-Emu / Box64 / qemu-user / Rosetta / Prism / ARM64EC, artifact-verification commands |
| `references/abi-hazards.md` | Data model, ABI, weak-memory, alignment, page-size and exec-memory traps; x86→ARM64 instruction mapping |
| `references/report-templates.md` | Templates for intake, dependency map, behavior spec, compatibility matrix, decision, test report, verdict |
| `scripts/validate-skill.py` | Checks frontmatter, reference integrity, stale links and path leaks |
| `.github/workflows/validate.yml` | Runs the checker on every push and pull request |

## When it triggers

- "Port this Windows app to ARM64" / "run this x64 binary on my Snapdragon laptop"
- "Make a native Apple Silicon build"
- "Why does this crash on ARM but not x86?"
- "Can this be ported at all?" — feasibility verdicts with a blocker report
- ABI, SIMD, or page-size problems after a cross-architecture build

Not for: reviewing an ordinary source tree's architecture, building a new ARM64
project from scratch, or tuning performance on hardware that is already ARM64.

## Design notes

- **Triage before disassembly.** Six questions eliminate most of the work before
  any tool runs. "Run it as-is" can end the job in an hour.
- **Exit criteria per phase.** Every phase names the artifact and the condition
  that proves it is done. No drifting.
- **The two silent killers get their own treatment:** x86 total-store-order vs
  ARM64 weak memory ordering, and 4 KB page-size assumptions (macOS arm64 is
  16 KB; Linux ARM64 varies; Android 15+ requires 16 KB).
- **Managed runtimes are checked first.** .NET 6+, Java, Electron and Python
  usually need no instruction translation — only an ARM64 runtime and an
  architecture pass on native dependencies. Misdiagnosing this wastes weeks.
- **Hybrid binaries covered.** ARM64EC and ARM64X for Windows plugin ecosystems,
  which most porting guidance omits.
- **Hard evidence rules.** Facts, inferences, hypotheses and unknowns stay
  labeled. A decompiler report is not source; an emulated run is not a port.

## Validate

```sh
python3 scripts/validate-skill.py            # local: warnings only for dir mismatch
python3 scripts/validate-skill.py <repo-id>  # strict: frontmatter name must match
```

No dependencies. Checks that the frontmatter declares a name and description,
that every `references/` file is both linked and present, that file links in this
README resolve, that no local absolute paths or credentials leaked into the
instructions, and that `SKILL.md` stays within its line budget. CI runs the same
script in strict mode.

## License

MIT — see [LICENSE](LICENSE).

Author: leksarodic
