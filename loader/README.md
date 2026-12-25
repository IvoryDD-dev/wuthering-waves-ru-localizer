# WuWa RU loader (pak signature-check bypass)

Our own small loader that lets the game load the unsigned Russian overlay pak
(`pakchunk0-WindowsNoEditor_10000_P.pak`) without printing
`Pak File Check Failed!` and exiting.

## How it works

1. `winmm.dll` (our proxy) is loaded by the game from `Client\Binaries\Win64` instead of
   the system `winmm.dll`. It resolves all 181 `winmm` exports to the real
   `C:\Windows\System32\winmm.dll` (generated thunks in `gen/`) and loads
   `wuwa_ru_sig.dll` from the same directory.
2. `wuwa_ru_sig.dll` installs a MinHook hook on `kernelbase!CreateFileW`.
   The game's `PakFileVerifyWorker` asks for a `.sig` file next to every pak it
   verifies. Official paks have `...WindowsNoEditor.sig` / `..._P.sig` names; when
   the verifier opens any other `.sig` (our pak's missing signature), the hook
   freezes that worker thread with `SuspendThread(GetCurrentThread())`, so the
   check never completes and never fails. The game keeps running with the mod pak.

Everything is built from source in this folder. No code or binaries from other
localization projects are used.

## Build (WSL Ubuntu + MinGW-w64)

```bash
sudo apt install g++-mingw-w64-x86-64 gcc-mingw-w64-x86-64
bash loader/build.sh
```

Outputs: `loader/build/winmm.dll` and `loader/build/wuwa_ru_sig.dll`
(served as GitHub Release assets and installed by `install.ps1` / the exe installer).

`gen_proxy.py` regenerates the `winmm` export list/thunks from a real
`System32\winmm.dll` (`gen/winmm.def`, `gen/winmm_resolve.c`, `gen/winmm_thunks.S`).

MinHook is vendored under `minhook/` (BSD 2-Clause, see `minhook/LICENSE.txt`).

## Driver-side notes

- Runtime logs: `wuwa_ru_sig.log` and `winmm_ru.log` next to the DLLs.
- The frozen verifier thread would block engine shutdown. A watcher thread tracks the
  game's main Unreal window; when it is closed/destroyed, the watcher resumes the frozen
  thread(s) and stops freezing further `.sig` opens. The client then exits cleanly
  (no lingering `Client-Win64-Shipping.exe` in Task Manager).
- `uninstall.ps1` / `--uninstall` moves our DLLs and the overlay pak aside to
  `.disabled` so the game returns to the original English text.
