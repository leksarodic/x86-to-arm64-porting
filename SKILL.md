---
name: x86-to-arm64-porting
description: Port, reimplement, or assess x86/x64 software for an ARM64 target (Windows on ARM, Linux AArch64, macOS Apple Silicon, Android arm64-v8a). Use for feasibility verdicts, choosing between emulation / rebuild / clean-room / shim / binary translation, diagnosing ABI and SIMD porting hazards, and evidence-based verification of the result.
metadata:
  version: "2.1"
  author: leksarodic
---

# X86/X64 to ARM64 Porting

## Mission

Decide whether an existing x86/x64 program can work on an ARM64 target, then
implement the **least fragile** valid option. Possible outcomes, in the order to
evaluate them:

| # | Outcome | Right when | Typical trap |
|---|---------|-----------|--------------|
| 1 | **Existing OS emulation** | The goal is "run it", and the target OS already translates x86/x64 | Assuming emulation covers kernel drivers, anti-cheat, or dongles |
| 2 | **Rebuild from source** | Source, SDK, and build scripts exist | Native deps silently stay x64 |
| 3 | **Clean-room reimplementation** | Source is gone but observable behavior is documented | Treating decompiler pseudocode as spec, then as source |
| 4 | **Compatibility layer / shim** | The incompatible surface is a bounded set of APIs or formats | Building a renaming layer that hides semantic mismatches |
| 5 | **Binary translation / emulation engine** | Instruction-level fidelity is required and a maintained engine fits the ISA + OS | Believing the output is a standalone native binary |
| 6 | **No-go / partial scope** | A critical piece (driver, service, crypto, hardware) cannot be reproduced | Stubs that return success and hide the blocker |

A decompiler report is **not** source code. An emulated run is **not** a port.
Compiling for ARM64 is **not** compatibility.

## When not to use this

Skip this skill — and say so — for: reviewing the architecture of a normal source
tree, writing a brand-new ARM64 application from scratch (nothing to port),
performance tuning on hardware that is already ARM64, or estimating a port from a
filename alone. Use it when a real x86/x64 artifact, build, or dependency graph
must cross into ARM64.


## Non-negotiables

- **Evidence-led.** Tie every important claim to a file offset, address, symbol,
  decompiler output, API, log entry, test, or authoritative documentation.
- **Label knowledge.** Keep observed facts, inferences, hypotheses, and unknowns
  visibly separate. Never invent decompiled code, APIs, versions, or test runs.
- **Verify tools.** Confirm installation and version before relying on a tool;
  if missing, say so and name a realistic substitute.
- **Immutable inputs.** Hash (SHA-256) and copy originals; analyze copies.
- **Small increments.** Establish a baseline, then add one testable step at a time.
- **Ask narrowly.** Only ask for genuinely blocking facts; otherwise state a
  labeled best-effort assumption and keep doing safe, non-destructive work.
- If the artifact may be malicious: static analysis only, never on the host.
  Never produce a "cleaned" binary; document findings and propose a clean-room
  rebuild from safe requirements.
- Do not bypass licensing, activation, DRM, authentication, or anti-cheat. Do
  not upload proprietary artifacts to external services without explicit approval.
- In a Git repo: check status first, branch, commit coherent milestones, and
  never push or publish without approval.

## Triage: six questions, then choose

Answer these before opening a disassembler. Each answer removes whole branches.

1. **What is the goal — run it as-is, or ship a native artifact?** "Run it" points
   at option 1 and can end the engagement in an hour.
2. **Target OS + version + ABI** (Windows ARM64, Linux AArch64, macOS arm64,
   Android arm64-v8a). Vague targets produce unusable recommendations.
3. **Is source available** (in-house, open-source upstream, leaked, or none)?
   Check upstream before assuming it is closed.
4. **Which platform surfaces does it touch?** Kernel driver, service, COM/ActiveX,
   USB/serial/PCI, dongle, GPU API, .NET Framework, JNI, anti-cheat, DRM.
5. **Does it need plugins or third-party modules?** Cross-architecture module
   loading is a hard wall on every OS.
6. **What is the acceptance bar?** "Starts" / "core workflow" / "bit-identical
   output" / "certified or signed" produce very different plans.

Typical shapes:

- CLI/library, no hardware, no plugins → rebuild (2) or reimplement (3), days.
- GUI app with GPU + installers → rebuild, weeks; expect graphics and packaging work.
- App + kernel driver or anti-cheat → emulation only, or no-go.
- App with a closed plugin ecosystem → ARM64EC-style hybrid (5) or no-go.

Record the answers in `analysis/INTAKE.md`. Do not block on optional gaps.

## Separate CPU architecture from OS compatibility

Always identify both, because only the first is solved by translation:

- **Input format and ISA:** PE/COFF x86 or x64, ELF x86_64, Mach-O x86_64,
  .NET/IL, JVM bytecode, WebAssembly, firmware blob.
- **Target OS, ABI, loader, libc/runtime, packaging:** Windows ARM64, Linux
  AArch64 (glibc vs musl), macOS arm64, Android arm64-v8a.

An x64→ARM64 instruction translation says nothing about Win32 vs POSIX, COM vs
D-Bus, PE vs ELF, or MSVC vs AAPCS64 calling conventions.

## Phases

Each phase has an exit criterion. Do not advance while it is unmet; instead
record the gap in the report.

### Phase 0 — Intake
Collect: path, size, SHA-256, provenance; format, architecture, bitness,
compiler/runtime, packing; target device/OS/ABI and deployment method; required
features and minimum compatibility; available source, symbols, SDKs, test data;
platform-specific surfaces; legal constraints.
→ **Exit:** `analysis/INTAKE.md` lists knowns, unknowns, and the single biggest risk.

### Phase 1 — Safe identification and static triage
Hash, preserve, read magic bytes (never trust the extension), then pull
architecture, subsystem, entry point, sections, imports/exports, signatures,
runtime indicators, and embedded resources. Detect managed/IL, script runtimes,
packers, and embedded archives. Classify every dependency as: native on target /
via compatible runtime / replaceable / needs shim / unavailable.
→ **Exit:** dependency classification table with evidence per row.

### Phase 2 — Reverse-engineering evidence map
Map entry points and main flow, function call graph, imports and dynamically
resolved APIs, file/registry/config/env/services/sockets/IPC, data structures and
serialization, UI workflows, hardware protocol framing, error paths.
For each important function record address, inputs/outputs/side effects,
confidence (high/medium/low), and the validation method for each unknown.
→ **Exit:** `RE_REPORT.md`, `FUNCTION_MAP.md`, `DEPENDENCIES.md`, `BEHAVIOR_SPEC.md`
exist and the riskiest assumption has a named experiment.

### Phase 3 — Gap analysis
Build the compatibility matrix (see `references/report-templates.md`) covering
instruction set, ABI/calling convention, OS APIs, runtime, native libraries,
paths/registry/config, threads and memory model, graphics/UI, network/IPC,
USB/serial/hardware, kernel driver/service, installer/signing/packaging.
Weigh the classic hazard families in `references/abi-hazards.md`.
→ **Exit:** every row has a status (ok / needs work / blocked) and evidence.

### Phase 4 — Decide
Evaluate options 1→6 with evidence, not preference. Before building a custom
workflow for a **Windows x64 source repository** targeting Windows ARM64, check
Qualcomm's [Windows on Snapdragon Porter](https://github.com/qualcomm/extension-wos-porter):
it scans x64-specific code, updates supported build systems, ports SSE/AVX to
NEON, builds with the ARM64 toolchain, and validates output architecture. Limits:
source projects only (not a closed-source EXE), and Windows x64→ARM64 only.
With only a binary, stay in Phase 2/3 and use this skill's tooling.

→ **Exit:** `analysis/DECISION.md` with chosen and rejected options, verdict
(feasible / feasible with constraints / not currently feasible), expected
compatibility level, blockers, complexity tier with rationale, and a
proof-of-concept that de-risks the weakest assumption.

### Phase 5 — Design
Pin the target triple and ABI; draw module boundaries and platform adapters;
declare OS/hardware interfaces; fix data formats and error semantics; write the
test plan from `BEHAVIOR_SPEC.md`; list explicit out-of-scope items. Proposed
layout: `core/` (platform-neutral), `platform/` (OS adapters), `hardware/`
(protocol + backends), `ui/`, `tests/`, `analysis/`. The killer detail: a native
ARM64 library cannot be loaded into an emulated x64 process unless the platform
supports it (Windows: ARM64X/ARM64EC; macOS: none).
→ **Exit:** interfaces compile; test plan covers every behavior claim you intend to make.

### Phase 6 — Implement
Start from a build that launches and prints its version, then one vertical slice
at a time. Use fixed-width types for on-disk/wire data and explicit
serialization — never memcpy a native struct to a file or socket. Hide
OS-specific calls behind interfaces. Verify each dependency's architecture and
license. Add a regression test *before* replacing uncertain behavior. Build for
the exact target triple and record compiler, linker, flags, dependency versions.
→ **Exit:** each slice passes its tests on the real target.

### Phase 7 — Verify
Differential-test original vs port on the same safe inputs. Cover startup,
normal workflows, shutdown, valid/invalid/boundary/malformed input, outputs and
file formats, error codes, concurrency and cleanup, network/IPC, hardware (real
device or clearly labeled simulator), and install/update/uninstall. Define
tolerances for floating point, timing, and platform-dependent output.
→ **Exit:** `analysis/TEST_REPORT.md` with commands, environment, results,
failures, and gaps. "It launches" is not equivalence.

### Phase 8 — Deliver
Verdict; chosen architecture and why; verified vs unsupported features; build
and run instructions for the target; dependency and license inventory; test
report and known limits; reproducible build steps and artifact hashes; files and
commits touched. Follow the verdict shape in `references/report-templates.md`.
Only call it **native ARM64** when the executable *and* every required native
module are built for the target. Only call it **compatible** when the behavior was
tested.

## Anti-patterns

- Presenting decompiled output as recovered source, or renaming variables and
  calling it a port.
- Reporting "ARM64" from build logs while shipping an x64 helper binary, plugin,
  or installer stub.
- Stubbing a driver, dongle, or licensing call so the app "starts".
- Testing only on the build host, or only on an x86 host under emulation.
- Assuming the OS emulator covers drivers, anti-cheat, or kernel services.
- Skipping the hash/immutability step, then being unable to reproduce a result.
- Making performance claims from an emulator run on the wrong hardware.

## Expected layout

```text
project/
  original/            # immutable input, or documented external path
  analysis/            # INTAKE, RE_REPORT, FUNCTION_MAP, DEPENDENCIES,
                       # BEHAVIOR_SPEC, DECISION, TEST_REPORT
  src/  include/  platform/  hardware/  ui/  tests/  scripts/  docs/
  README.md
```

Adapt to an existing repository; do not move or overwrite user files.

## References

- `references/platform-and-engine-notes.md` — per-OS emulation reality, native
  build paths, engine comparison table, and artifact-verification commands.
- `references/abi-hazards.md` — ABI/memory-model/page-size traps and the
  x86→ARM64 instruction mapping table.
- `references/report-templates.md` — templates for every `analysis/*.md` deliverable.

## First response when invoked

Do not start coding. Reply with:

1. What the provided artifacts actually are (format, arch, hashes) and what is missing.
2. The target OS/ABI and which behaviors must be preserved.
3. Known / unknown / biggest technical risk.
4. An initial feasibility matrix and the cheapest experiment that could falsify
   the current recommendation.
5. The next non-destructive step, and continue with it if it is safe.
