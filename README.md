# impulse-wand-proton

Upstream Wine 11.0 patches and a clean Steam Proton launcher that make **[Impulse](https://github.com/tweak-for-me/impulse)** (native Rust trainer client + internal in-game D3D12 overlay) and **Wand 12.x** trainers work smoothly on **Linux / SteamOS / Bazzite** inside your **real Steam game prefixes** — keeping all saves, game mods, Steam Overlay, `ntsync`, and DLSS/MFG intact.

> **100% legitimate open-source compatibility fixes:**
> - **Zero** binary patching of Impulse or Wand.
> - **Zero** Authenticode / `WinVerifyTrust` spoofing.
> - **Zero** copyrighted Microsoft, Wand, or Impulse binaries are distributed in this repository.

---

## Why Wand 12 & Impulse Broke on Stock Wine / Proton

All root causes were diagnosed via live `WINEDEBUG` traces and solved with four small, clean upstream Wine patches:

| Patch | Wine DLL | Root Cause Solved |
|---|---|---|
| [`0001-crypt32-implement-CERT_SHA256_HASH_PROP_ID.patch`](patches/0001-crypt32-implement-CERT_SHA256_HASH_PROP_ID.patch) | `crypt32.dll` | Wand 12's `tophat_service_x64.dll` verifies trainer plugins with `WinVerifyTrust` (passes) and then calls `CertGetCertificateContextProperty(pCert, 107 /* CERT_SHA256_HASH_PROP_ID */, ...)`, which upstream Wine 10/11 never implemented (`CRYPT_E_NOT_FOUND`). |
| [`0002-dwrite-implement-GetMatchingFonts-and-AddMappings.patch`](patches/0002-dwrite-implement-GetMatchingFonts-and-AddMappings.patch) | `dwrite.dll` | Impulse's GPUI renderer calls `IDWriteFontSet::GetMatchingFonts` (family overload) and `IDWriteFontFallbackBuilder::AddMappings`, both stubbed as `E_NOTIMPL` in Wine. |
| [`0003-directmanipulation-nonfatal-ok-stubs.patch`](patches/0003-directmanipulation-nonfatal-ok-stubs.patch) | `directmanipulation.dll` | Impulse/GPUI initializes Direct Manipulation on window creation and panics on Wine's `E_NOTIMPL` stubs. |
| [`0004-dwmapi-implement-DWMWA_CLOAK.patch`](patches/0004-dwmapi-implement-DWMWA_CLOAK.patch) | `dwmapi.dll` | Impulse's **internal in-game D3D12 swapchain overlay** cloaks its real desktop window via `DwmSetWindowAttribute(DWMWA_CLOAK, TRUE)` while mirroring frames into the game. Wine's stub left the window uncloaked, causing clicks on the overlay to steal focus and exit overlay mode. Implementing `DWMWA_CLOAK` via `WS_EX_LAYERED \| WS_EX_TRANSPARENT \| WS_EX_NOACTIVATE` + `0%` alpha fixes in-game overlay clicks completely! |
| *(Built unmodified from Wine 11.0)* | `uiautomationcore.dll` | Required by GPUI at PE load time; stripped by some custom Proton builds such as Proton-CachyOS. |

For the full technical write-up — including 5 concrete upstream suggestions for the Impulse developer — see **[`IMPULSE_LINUX_PROTON_GUIDE.txt`](IMPULSE_LINUX_PROTON_GUIDE.txt)**.

---

## Features

- **Native Proton-CachyOS (`wine-11.0`, `ntsync`) support** via a zero-copy hardlink overlay (`Proton-CachyOS-Wand`) that never modifies your original Proton installation.
- **Runs inside your real Steam game prefix** (`compatdata/<appid>`) via a silent Win64 helper (`src/wand_launch.c`) inside `SteamLinuxRuntime` pressure-vessel — preserving all game saves, RED4ext/CET mods, Steam Overlay, MangoHud, and DLSS/MFG.
- **Zero-error Impulse startup** (auto-maps Steam `libraryfolders.vdf` + `loginusers.vdf`, sets `GPUI_DISABLE_DIRECT_COMPOSITION=1`, fixes `Keyboard Layouts\00000409\Layout Text`, darkens Win32 3D border colors to eliminate white outlines).
- **Working in-game overlay (`Ctrl+Shift+O`)** with full mouse click interaction via `dwmapi.dll` `DWMWA_CLOAK`.
- **Desktop Scale Slider GUI (`wand-proton-control`)** built with PySide6 to tune Wine DPI scaling (`65%`–`150%`), toggle Impulse vs Wand 12, and copy Steam Launch Options.

---

## Quick Start

### 1. Build (or Download) the Open-Source Wine 11.0 DLLs

Build reproducibly from official WineHQ `wine-11.0` source using Podman or Docker:

```bash
./scripts/build-wine-dlls.sh
```

*(Or download the prebuilt open-source LGPL Wine 11.0 DLL tarball from the [Releases](../../releases) page and extract it into `dist/`.)*

### 2. Install

```bash
./install.sh
```

### 3. Supply Your Own Official Runtimes (Not Bundled)

- **Impulse (`Impulse.exe`)**: Download from [tweak-for-me/impulse/releases](https://github.com/tweak-for-me/impulse/releases/latest) → place in `~/.local/share/wand-proton/Impulse/Impulse.exe`.
- **Wand 12 installation & sign-in**: Place your Wand `AppData/Local/Wand` files in `~/.local/share/wand-proton/Wand/` and your signed-in `AppData/Roaming/Wand` profile in `~/.local/share/wand-proton/roaming/`.
- **Microsoft Edge WebView2 Runtime** *(used by Impulse for Wand sign-in)*: Install official Microsoft Edge WebView2 Standalone x64 into a prefix and copy the version folder to `~/.local/share/wand-proton/webview2/`.
- *(Only if using official Electron `Wand.exe` instead of Impulse)*: Copy your own genuine Microsoft-signed Windows `version.dll` to `~/.local/share/wand-proton/dlls/{x64,x86}/version.dll` and official NuGet `DWriteCore.dll` beside `Wand.exe`. **Impulse does not need `.NET 4.8`, `DWriteCore.dll`, or `version.dll`.**

### 4. Set Steam Launch Options

In Steam → Game Properties → **Launch Options**:

```text
impulse-proton %command%
```

With MangoHud (and skipping Cyberpunk's REDlauncher):

```text
mangohud impulse-proton %command% --launcher-skip
```

Adjust UI scale anytime via **Impulse / Wand Proton Control** (`wand-proton-control`).

---

## License

- Launcher scripts, `wand_launch.c`, and PySide6 Control GUI: **MIT License** (see [`LICENSE`](LICENSE)).
- Wine patches in `patches/` and any compiled Wine DLLs in Releases: **LGPL-2.1-or-later**, matching upstream [WineHQ](https://gitlab.winehq.org/wine/wine).
