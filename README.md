# x86-to-arm64-porting

Agent skill for moving x86/x64 software to ARM64 — Windows on ARM, Linux
AArch64, macOS Apple Silicon, Android arm64-v8a.

It answers one question honestly: **can this program work on ARM64, and what is
the least fragile way to get there?** Then it holds the agent to evidence while
doing the work.

The repo contains a skill directory: `SKILL.md` plus `references/`. It works
as-is with OpenCode, Claude Code, or any agent that discovers
`<skills-dir>/<id>/SKILL.md`.

> Repo name: `x86-to-arm64-porting-skill`
> Skill ID: `x86-to-arm64-porting` (taken from the install directory name)
> The two differ on purpose — clone into a directory named after the skill ID,
> as the commands below do.

## Install

```sh
# OpenCode / Agent Skills
git clone https://github.com/leksarodic/x86-to-arm64-porting-skill.git \
  ~/.agents/skills/x86-to-arm64-porting

# Claude Code
git clone https://github.com/leksarodic/x86-to-arm64-porting-skill.git \
  ~/.claude/skills/x86-to-arm64-porting

# Project-local (shared with the repo you are porting)
git clone https://github.com/leksarodic/x86-to-arm64-porting-skill.git \
  .opencode/skills/x86-to-arm64-porting
```

The directory name becomes the skill ID, so keep it `x86-to-arm64-porting`.
Updating is a `git pull` in the installed directory.

To use it from a local copy instead:

```sh
cp -R . ~/.agents/skills/x86-to-arm64-porting
```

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

The skill is built to let options 1 and 2 win whenever they honestly can, and to
say "no" with evidence when they cannot.

## Contents

| File | Purpose |
|---|---|
| `SKILL.md` | Mission, six-question triage, eight phases with exit criteria, anti-patterns, deliverables |
| `references/platform-and-engine-notes.md` | Per-OS emulation reality, native build paths, FEX-Emu / Box64 / qemu-user / Rosetta / Prism / ARM64EC, artifact-verification commands |
| `references/abi-hazards.md` | Data model, ABI, weak-memory, alignment, page-size and exec-memory traps; x86→ARM64 instruction mapping |
| `references/report-templates.md` | Templates for intake, dependency map, behavior spec, compatibility matrix, decision, test report |

## When it triggers

- "Port this Windows app to ARM64" / "run this x64 binary on my Snapdragon laptop"
- "Make a native Apple Silicon build"
- "Why does this crash on ARM but not x86?"
- "Can this be ported at all?" — feasibility verdicts with a blocker report
- ABI, SIMD, or page-size problems after a cross-architecture build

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

## License

MIT — see [LICENSE](LICENSE).

Author: leksarodic

