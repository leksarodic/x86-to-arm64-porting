# Report templates

Keep these short and factual. They exist so a reviewer can tell observed facts
from guesses without reading the whole project. Every row carries evidence.

## analysis/INTAKE.md

```markdown
# Intake

## Artifact
| Field | Value |
|---|---|
| Path | |
| Size | |
| SHA-256 | |
| Provenance / how obtained | |
| Format (from magic bytes) | |
| Architecture / bitness | |
| Compiler / runtime / packer | |

## Target
| Field | Value |
|---|---|
| OS + version | |
| CPU / device | |
| ABI / triple | |
| Deployment method | |
| Acceptance bar (starts / core workflow / bit-identical / signed) | |

## Available inputs
Source, headers, symbols, PDBs, SDKs, build scripts, test data, docs, hardware.

## Platform surfaces
Driver, service, COM, USB/serial/PCI, GPU API, .NET, JNI, anti-cheat, DRM, dongle.
Mark each: used / not used / unknown.

## Knowns, unknowns, biggest risk
- Known:
- Unknown:
- Biggest risk:
```

## analysis/FUNCTION_MAP.md

```markdown
| # | Address / symbol | Role | Inputs → outputs | Side effects | Confidence | Validation pending |
|---|---|---|---|---|---|---|
| 1 | 0x401000 | entry / init | | | high | — |
```

## analysis/DEPENDENCIES.md

```markdown
| Dependency | Version | Role | Target status | Evidence | Plan |
|---|---|---|---|---|---|
| zlib1.dll | 1.2.13 | decompression | native arm64 available | arm64 build from upstream | replace |
```

Target status values: `native`, `via runtime`, `replaceable`, `needs shim`,
`unavailable`, `unknown`.

## analysis/BEHAVIOR_SPEC.md

```markdown
## Feature: <name>
- Trigger / precondition:
- Inputs (format, range, defaults):
- Outputs (values, files, network, UI):
- Error behavior (codes, messages, retry):
- Ordering / timing / concurrency requirements:
- Evidence: <address, decompiled site, test vector, doc>
- Confidence: high | medium | low
- Open questions + how to resolve:
```

## analysis/COMPATIBILITY_MATRIX.md

```markdown
| Area | Original requirement | ARM64 target status | Proposed solution | Evidence / confidence |
|---|---|---|---|---|
| CPU instructions (AVX2 hash) | AVX2 | no 256-bit NEON | rewrite with Highway | decompiled + benchmark, medium |
| ABI | Win64 | AAPCS64 | rebuild from source | — |
| OS APIs | Win32 file I/O | native | map to POSIX | import table, high |
| Native libraries | libfoo.x64.dll | closed source | reimplement subset | — low |
| Registry / config | HKCU keys | absent | JSON config + migration | docs |
| Threads / memory model | lock-free queue | weak ordering | std::atomic rewrite | code review |
| Graphics | D3D11 | works via emulation | keep emulation | device test |
| USB | vendor driver | x64 only | **blocked** | driver INF, high |
| Installer | MSI with x86 CA | needs arm64 CA | rebuild MSI | — |
```

Status per row: `ok`, `needs work`, `blocked`.

## analysis/DECISION.md

```markdown
# Decision

## Verdict
feasible | feasible with constraints | not currently feasible

## Chosen option
<1–6 + one paragraph of why>

## Rejected options
| Option | Why rejected | Evidence |

## Compatibility expected
<what will work, what will not>

## Blockers and risks
| Risk | Impact | Likelihood | Mitigation / test |

## Complexity
low | medium | high — with rationale (dependency count, driver, GUI, SIMD,
plugin ecosystem, signing).

## De-risking proof of concept
<the smallest experiment that could falsify this decision, and its result>
```

## analysis/TEST_REPORT.md

```markdown
# Test report

## Environment
Device / CPU, OS build, toolchain versions, engine versions, commit SHA.

## Differential harness
How inputs are fed to both builds, how outputs are compared, declared tolerances.

## Results
| Test | Original | Port | Match | Notes |

## Coverage gaps
<what was not tested and why — hardware absent, licence limits, time>

## Artifacts
| Path | SHA-256 | Machine type (verified) |
```

## Verdict shape (Phase 8)

Keep the final answer short and falsifiable. Example:

```markdown
**Verdict: feasible with constraints.** ExampleTool 4.2 (x64, PE, MSVC 19.3x)
rebuilds natively from the vendored source; ARM64 build runs all CLI workflows.

- Approach: rebuild (option 2). Emulation rejected — the app links a vendor
  x64 driver that Windows on ARM does not translate.
- Verified: import/export, batch run, config round-trip (18/18 tests).
- Not supported: USB dongle licensing (no ARM64 driver from vendor). **Blocker.**
- Build: `cmake -B build -A ARM64`; artifacts `build/ExampleTool.exe` (ARM64,
  SHA-256 …), no x64 modules in output tree.
- Limit: 9% slower on the hash benchmark (AVX2 path rewritten with Highway).
```

Name the blocker in one line. Do not bury it under a success summary, and do not
claim a capability you did not exercise.

## Evidence record convention

When citing a location, use one consistent form so a reviewer can re-check it:

```text
file: app.exe  addr: 0x00401A2C  symbol: sub_401A20  source: Ghidra decomp
claim:  writes config to %APPDATA%\Vendor\app.ini
confidence: high
```
