# ABI and porting hazards

Walk this list during Phase 3. Each item is a place where an x86/x64 build that
"just worked" fails on ARM64. Mark each one ok / needs work / blocked with the
evidence you used.

## 1. Data model and type sizes

| Hazard | Windows x64 | Linux/macOS x64 | ARM64 |
|---|---|---|---|
| `long` | 32 | 64 | 64 |
| `long double` | 64 (same as double) | 80 (x87) | 64 on Windows/macOS ARM64, **128 (quad) on Linux AArch64** |
| `wchar_t` | 16 | 32 | 16 on Windows, 32 on Linux/macOS |
| `char` signedness | signed | signed | signed on Windows/macOS; **unsigned by default on Linux/Android AArch64** — use explicit `signed char`/`uint8_t` |
| Pointer | 8 | 8 | 8 |
| `time_t`, `off_t` | 8 | 8 | 8 |

Never serialize a native struct. Write explicit little-endian field-by-field
serialization and pin types (`uint32_t`, `int64_t`). Endianness is little on both
sides, but alignment, padding, and bitfield layout are not guaranteed equal.

## 2. Calling convention and ABI

- x64 SysV/Windows: args in `rdi/rsi/rdx/rcx/r8/r9` or `rcx/rdx/r8/r9`; return `rax`.
  AAPCS64: `x0..x7`, return `x0`, `v0` for floats. Different stack alignment
  rules (`rsp` 16-byte, AAPCS64 16-byte too, but locals layout differs).
- Variadic functions, `va_list` layout, and float-variadic promotion differ —
  a hand-written assembly thunk or a wrongly declared variadic function breaks.
- Setjmp/longjmp, C++ exceptions, and SEH unwind data are architecture-specific.
  Any binary patching that inserts calls must respect unwind info or the process
  dies at the first exception.
- Callbacks passed across a boundary (COM, JNI, .NET P/Invoke) need matching
  calling conventions on both sides; enums and structs used as "ABI types" must
  be reviewed individually.
- Windows ARM64 has its own `__chkstk`/probe behavior and no x87; assembly
  listings and inline asm must be rewritten, not retargeted by search/replace.

## 3. Memory model — the silent killer

x86 gives total-store-order semantics. ARM64 is weakly ordered. Code with a data
race (double-checked locking, hand-rolled flags, "benign" shared writes) can run
for years on x86 and fail immediately on ARM64.

- Every synchronization primitive must be a real atomic with the right ordering
  (`std::atomic`, `_Atomic`, `Interlocked*`, `__atomic_*`). `volatile` is not a
  barrier.
- Audit lock-free structures and any read-modify-write that is not a single
  atomic instruction.
- Re-test under stress/TSan; a single happy-path run proves nothing.
- Atomics that are wider than 8 bytes on ARM64 use LL/SC loops; check they are
  still lock-free if the design assumes it.

## 4. Alignment and unaligned access

x86 tolerates unaligned loads and stores. ARM64 faults on unaligned access for
normal loads/stores of multi-byte types (some `ldr` variants tolerate it, but
compilers assume alignment). Fix by:
- reviewing packed structs and `#pragma pack` code that takes addresses of members;
- replacing pointer casts over byte buffers with `memcpy` into aligned locals;
- checking SIMD code, which usually requires 16-byte alignment.

## 5. Page size and executable memory

- Do not hardcode 4096. Query `getpagesize()`/`GetSystemInfo`; macOS arm64 uses
  16 KB, Linux ARM64 may use 4/16/64 KB, Android 15+ requires 16 KB.
- mmap-based allocators, custom heaps, and file formats that store 4 KB block
  indexes break silently (wrong data, not a crash).
- JIT: ARM64 needs `PROT_EXEC` transitions to be explicit (instruction cache
  flush after writing code). On macOS, JIT requires `MAP_JIT` and the hardened
  runtime entitlement plus per-thread write protection. Windows ARM64 requires
  `FlushInstructionCache`.
- Self-modifying or generated code also invalidates lazy-binding assumptions.

## 6. Instruction-set mapping

| x86 | ARM64 | Notes |
|---|---|---|
| SSE2 (128-bit) | NEON (128-bit) | Direct 1:1 for most integer/float ops; use `sse2neon.h` or Google Highway as a porting layer. |
| SSE4.x / SSSE3 | NEON + `vqtbl`/`vpmull` | Most map; horizontal ops and shuffles need care. |
| AVX (256-bit) | 2× NEON | Must restructure; no 256-bit NEON. Expect real rewrite work. |
| AVX-512 | none | 512-bit vectors and mask registers have no equivalent; restructure or drop the path. |
| AVX2 gather / `vpermd` | `tbl`/`zip` sequences | Performance cliff; measure. |
| `POPCNT`, `LZCNT`, `TZCNT` | `CNT`, `CLZ`, `RBIT`+`CLZ` | Builtins usually handle it. |
| `PDEP`/`PEXT` (BMI2) | none (emulated) | Used by some hashes/compression (e.g. zstd paths); can be a 10× slowdown. |
| AES-NI | `AESE`/`AESD`/`AESMC` | Maps via intrinsics or crypto libs. |
| SHA extensions | `SHA256*` | Same. |
| `CRC32` (SSE4.2) | `CRC32C` instructions | Different polynomial for `crc32`; verify the algorithm, not just the mnemonic. |
| x87 80-bit math | soft-float / 128-bit `long double` | Results differ; tolerance needed in tests. |
| `RDTSC` timing | `CNTVCT_EL0` / `clock_gettime` | Do not port cycle-count heuristics literally. |
| TSX/RTM | none | Replace with plain locks. |

Zeros, NaNs, and denormals follow IEEE-754 on both, but FMA contraction, flush-to-zero
modes, and `long double` width change results. Define numeric tolerances in Phase 7.

## 7. Platform surfaces that emulation does not fix

- Kernel drivers, filesystem filters, network shims, antivirus hooks.
- Services with architecture-matched helper binaries.
- USB/serial/PCI devices that depend on a vendor x86 driver stack (the app can be
  ported; the driver cannot be translated).
- COM/ActiveX controls and shell extensions registered as x86/x64 DLLs.
- Anything requiring cross-architecture module loading inside one process.

## 8. Build and packaging

- Verify every produced artifact's machine type, not just the main EXE.
- Installers may embed x86 stubs, custom actions, or prerequisites.
- Code signing, notarization, and driver signing must be redone for the new arch.
- Dependency licences can change when you swap an x86 binary for an ARM64 build
  or a source fork; record versions and licences.

## 9. Verification habits that catch these

1. Differential tests on identical inputs, with tolerances declared up front.
2. A 16 KB-page run for anything that touches mmap or file formats.
3. A stress/concurrency run with atomics checked by TSan where available.
4. An artifact-architecture sweep over the whole output tree.
5. A "no network, cold machine" install test.
