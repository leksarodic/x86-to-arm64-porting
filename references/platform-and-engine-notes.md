# Platform and engine notes

Version-specific facts change. State the OS build and tool version you tested;
treat anything unverified as a hypothesis to check.

## Windows on ARM64

**Emulation (option 1).** Windows 11 on ARM runs x86 and x64 user-mode PE images
through a built-in emulator and translates graphics calls. It is good enough for
many desktop apps and can be the entire answer. Its hard limits:

- Kernel-mode code is **not** emulated. Any driver, filter, filesystem, network,
  or antivirus component needs a real ARM64 implementation.
- Anti-cheat, some DRM, and license dongles commonly refuse emulated processes.
- Legacy 32-bit shell extensions and some installers behave inconsistently.
- Performance is workload-dependent: compute-heavy code suffers, I/O-bound code
  often does not. Measure on the actual device family.
- Emulated processes cannot load native ARM64 DLLs; a native ARM64 process cannot
  load x64 DLLs.

**Native build (option 2).** MSVC ARM64 or LLVM `--target=aarch64-pc-windows-msvc`,
`vcpkg` triplet `arm64-windows`, CMake generator `Visual Studio ... ARM64`. Check
that every NuGet/native dependency has an arm64 asset; otherwise build it from
source. Windows ARM64 supports `arm64ec-*` triplets for hybrid code.

**Hybrid paths, when a plugin ecosystem is the blocker:**

- **ARM64EC** — ARM64 code that follows the x64 ABI so it can be linked into a
  process that also contains x64 modules (and vice versa). An x64 app can then
  call near-native ARM64 code for the hot or portable parts.
- **ARM64X** — one binary containing both ARM64 and ARM64EC variants so the same
  package can load into native and emulated processes.
- Use these only with evidence about which modules must stay x64; they add build
  complexity and are Windows-only concepts.

**Verification**

```powershell
dumpbin /headers app.exe | findstr /i machine   # x64 / ARM64 / ARM64EC
Get-AuthenticodeSignature app.exe | Format-List  # signature state
Get-ChildItem -Recurse *.dll | ForEach-Object {
  $m = (dumpbin /headers $_.FullName | Select-String machine) -join ' '
  "{0} :: {1}" -f $_.Name, $m
}
```

Kernel drivers must be signed (WHQL/attestation) and architecture-matched; a
x64 driver cannot be loaded on an ARM64 kernel.

## macOS (Apple Silicon)

- **Rosetta 2** translates x86_64 user-mode code, including JITs and most apps.
  It does not translate kernel extensions, and it does not make a binary
  universal. Apple has announced a phased wind-down; check the current status
  before promising Rosetta as a long-term answer.
- Native: `clang -arch arm64`, or a universal build with `-arch arm64 -arch
  x86_64`. Confirm with `lipo -info`, `file`, and `otool -hv`.
- **16 KB pages.** Do not assume 4 KB. Code that mmaps with 4 KB granularity,
  aligns ELF/Mach-O segments to 4 KB, or hardcodes page-size arithmetic breaks.
- Hardened runtime, notarization, and hardened JIT (`MAP_JIT` +
  `pthread_jit_write_protect_np`) are required for distribution; an unsigned
  binary will not run on a managed machine.
- Cross-platform Windows games: Game Porting Toolkit (D3DMetal) is a translation
  path worth evaluating before writing a renderer.
- Homebrew lives in `/opt/homebrew`; absolute `/usr/local` paths and x64 bottles
  are a common source of "works on my machine".

```bash
file app && lipo -info app && otool -l app | grep -A2 -i "segname __TEXT" | head
codesign -dv --verbose=4 app 2>&1 | head
```

## Linux AArch64

No OS-level x64 emulation; you choose a userspace translator or a rebuild.

| Path | Notes |
|------|-------|
| Rebuild from source | Best result. Cross-compile with a proper sysroot, or build on the target. Containerized builds (`tonistiigi/binfmt` + `--platform linux/arm64`) are slow but reproducible. |
| FEX-Emu | x86_64 userspace with a JIT, plus "thunking" that forwards graphics and system libraries to native ARM64. The usual pick for Wine/Steam and GUI apps. |
| Box64 / Box86 | Per-binary dynarec; works well with Wine and glibc apps, needs per-app tuning, struggles with some JIT-in-JIT and self-modifying code. |
| qemu-user-static | Highest compatibility, lowest speed. Great for build/test loops and CI, weak for interactive GUI. |
| Hangover | Wine/ARM64 with WoW64 so 32-bit Windows apps run without an x86 Wine; combine with Box64/FEX for x64 Windows binaries. |

Registering a translator with `binfmt_misc` makes foreign binaries run
transparently (`ls /proc/sys/fs/binfmt_misc`).

**Page size.** Linux ARM64 kernels ship with 4 KB, 16 KB, or 64 KB pages
(Android 15+ requires 16 KB support; some ARM servers use 64 KB). Anything that
assumes 4 KB — mmap granularity, ELF `p_align`, stack math, `getpagesize()`
constants baked into formats — must be fixed. Test on a 16 KB kernel if you
target Android or modern ARM Linux.

**glibc baseline.** A binary built on a new distro will not run on an older one.
State the minimum glibc; consider musl static builds or a container image.

```bash
readelf -h app | grep -E "Class|Machine|Type"
readelf -l app | grep -E "LOAD|Align"
file app lib/*.so && uname -m && getconf PAGESIZE
```

## Android arm64-v8a

No OS-level x86_64 emulation for third-party apps. A native library must ship as
`arm64-v8a`; vendor translation layers (e.g. ARM's proprietary translator on
some devices) are not a supported target. Rebuild the NDK parts with
`APP_ABI=arm64-v8a`, confirm 16 KB page alignment for native libs, and re-check
any prebuilt `.so` you consume.

## Managed and scripted targets — check before assuming the worst

These often need **no** instruction translation, only a correct runtime and
native-dependency pass. This is the cheapest large win in the whole skill.

| Runtime | Reality |
|---------|---------|
| .NET Framework 4.x | Windows-only, x86/x64; runs under emulation on Windows ARM64. No ARM64 native framework. |
| .NET 6+ / .NET 8+ | IL is architecture-neutral; install the ARM64 runtime. Only RID-specific native assets (`runtimes/win-arm64`, P/Invoke DLLs) must be rebuilt. Check with `dotnet --info`. |
| Java | Bytecode portable; use an ARM64 JDK and verify every JNI `.so` / `.dll`. |
| Electron / Node | Rebuild native addons (`electron-rebuild`, `node-gyp --arch=arm64`); verify prebuilt binaries carry arm64. ASAR payloads are fine. |
| Python | Pure-Python is fine; check wheels and C extensions for arm64 (`pip debug --verbose`). |
| Go / Rust | Cross-compilation is trivial (`GOARCH=arm64`, `--target aarch64-*`); the work is in cgo/FFI dependencies. |
| WebAssembly / JVM bytecode in a browser | Already portable; verify the host runtime only. |

## Decision discipline

- Write down the engine's supported ISA subset, OS, and licence before adopting
  it. A translator that implements 90% of the instruction set fails on the 10%
  the app uses.
- Prefer the option that leaves the fewest long-lived exceptions. A shim that
  works today but must track every upstream change is often worse than a rebuild.
- Name the proof-of-concept that would flip your recommendation, and run it early.
