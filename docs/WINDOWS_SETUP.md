# Windows setup

This is a preview for friends testing KurtShape. Use Windows x64 and a writable,
short local path outside Program Files and cloud-synced folders. On a Mac, follow
[Mac setup](MACOS_SETUP.md) instead. Windows ARM and Linux are not validated
installation targets. The runtime is several
GB after extraction; allow 10 GB free for download, engine and test scratch.

## Install

1. Install **Git for Windows** and **7-Zip** if absent. With Windows Package Manager:

   ```powershell
   winget install --id Git.Git --exact
   winget install --id 7zip.7zip --exact
   ```

   Then open a new terminal. If winget is unavailable, use the official
   [Git](https://git-scm.com/downloads/win) and [7-Zip](https://www.7-zip.org/) installers.
   The CAD runtime itself needs no administrator privileges or separate Python.

2. Clone into a folder you own (the following example is under your user profile):

   ```powershell
   git clone https://github.com/kazzurt/KurtShape.git "$env:USERPROFILE\KurtShape"
   Set-Location "$env:USERPROFILE\KurtShape"
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
   ```

   Setup downloads the pinned official FreeCAD archive, verifies SHA256, extracts
   it locally, and runs a private headless modeling check. Re-running reuses an
   installed runtime and runs the check again. The command-specific policy flag
   does not change your machine's execution policy. If organizational policy
   blocks scripts, use your administrator's approved process.

3. After **Setup passed**, double-click `KurtShape.cmd`. An empty Part Studio
   should open. Make a rectangle, finish the sketch, Extrude, then try Undo/Redo
   and Save. This checks the interactive display and input on your hardware;
   the automated setup check does not establish those.

4. Connect an agent using [AGENT_QUICKSTART.md](AGENT_QUICKSTART.md).

## Files and privacy

- `runtime/`: downloaded engine, application profile, recovery and local logs.
- `projects/<part-name>/`: recommended location for native FCStd and exports;
  created by setup and excluded from Git. Back up your projects separately.
- `runtime/installation-check/<id>/`: disposable modeling files and an
  `evidence/installation.json` report identifying source hashes, checkout commit
  (when Git is available), and actual engine version. This reports the checked
  source, not the build already loaded by a separate running app.
- `runtime/assistant-session.json`: live loopback address and authentication token.
  Never share this file. Only give trusted agents access to your checkout/profile.

New profiles default to this checkout's `projects` folder. Existing profiles
retain their previous save locations. Using the app's Save dialog grants the
chosen destination folder to the assistant. There is no cloud account or model
subscription required to run KurtShape; any agent subscription is separate.

## Updating

Save and close KurtShape yourself first, then:

```powershell
git status --short
git pull --ff-only
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\KurtShape.cmd
```

If Git reports local changes or divergence, preserve them and ask your agent to
resolve the update. Do not reset or clean the checkout to force an update.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| 7-Zip not found | Install it, or set `$env:KURTSHAPE_7Z` to the full path to `7z.exe`, then rerun setup. |
| Download interrupted | Rerun setup. A `.partial` download is not accepted as a verified archive. |
| Cached archive hash mismatch | Delete only the archive named in the error, then rerun setup; never bypass the checksum. |
| Engine files missing or damaged | Close processes using this runtime, then run `setup.ps1 -RepairRuntime`. |
| Setup check fails | Read the printed report and process logs. The failure does not affect an already-open app or your CAD files. |
| Bridge connection refused | Launch this checkout and retry `tools/assistant.ps1`. A stale session file is not proof the app is running. |
| Bridge authentication fails / wrong document list | Confirm you selected the correct checkout/session; do not print the token or connect to a different instance by guessing. |
| Black or broken viewport | Close the app after saving and update the graphics driver; FreeCAD needs OpenGL 2.0 or later and logs `OpenGL version is` at startup. `QT_OPENGL=software` has no effect: FreeCAD 1.1.4 forces desktop OpenGL before Qt reads it. |
| Old behavior after updating | Save, close and relaunch. A running app cannot hot-reload the new checkout. |

For an existing engine at another location, use `setup.ps1 -RuntimeRoot <folder>`
where `<folder>` contains `freecad-1.1.4`. Pass that same `-RuntimeRoot` to
`launch-kurtshape.ps1` and `tools/assistant.ps1`; the double-click launcher uses
the default local runtime. `launch-kurtshape.ps1 -PrintOnly` prints resolved paths
without launching anything. To open a native project directly, use
`launch-kurtshape.ps1 -FilePath "C:\path\to\project.FCStd"` or
`KurtShape.cmd "C:\path\to\project.FCStd"`. A Windows `.FCStd` association
can target PowerShell with `-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden
-File "<checkout>\launch-kurtshape.ps1" -FilePath "%1"`. This launches the
current code in that checkout and opens the selected file without an extra
empty document. File startup is separate from `-Validation`. When KurtShape is
already running with the same profile, the launcher hands the file to it
(`tools/open-in-running-app.ps1`): it opens in that window, or switches to its
tab if it is already open, instead of starting a second KurtShape.

**KurtShape's own icon, title and loading screen.** `launch-kurtshape.ps1` starts
the engine with `--module-path resources\freecad\KurtShapeBranding`. That module
(`src/kurtshape/branding.py`) gives the window and its taskbar button the
dodecahedron icon, keeps the title bar reading `<document> — KurtShape <version>`
(the version is the assistant contract, `3.2` today) and replaces FreeCAD's loading
screen with one drawn by `src/kurtshape/splash.py` into `<session>\branding` on the
first start (and again when the version changes). The hidden agent app
(`tools/private-session.ps1`) does not pass the module, so it shows FreeCAD's loading
screen offscreen; its icon and title are still set when the interface starts. A
taskbar pin made from the running window still points at `freecad.exe`: pin a
shortcut to `KurtShape.exe` instead.

**Performance cores (hybrid Intel CPUs).** `launch-kurtshape.ps1`,
`tools/private-session.ps1` and `tools/assistant.ps1 -Hidden` accept
`-PinPerformanceCores` (or `-NoPinPerformanceCores`). The switch restricts the
`freecad.exe` they start, and the preview/render workers it later spawns, to the
performance cores (the highest efficiency class in `tools/performance-cores.ps1`;
`0xffff` on a 16-thread P-core CPU). On a CPU without efficiency cores it applies
nothing. `-PrintOnly` shows the resolved mask under `performance_cores`. The
default is **off**. In a bench-gui A/B on 2026-10-21 (4 clean runs per side),
no gain of 10 % or more was detected. The kernel-bound metrics were 4.5-7.5 %
lower pinned, which is within the spread of four runs per side, and panel
refresh was 25 % slower pinned. The hidden-GUI A/B of 2026-10-19 saw unpinned
hidden apps fall into a mode where everything ran 1.5-3x slower; pinned runs
there stayed fast. The 2026-10-21 A/B did not reproduce that mode: no clean run
was in it. The switch is for unattended or hidden benchmark runs, or for a busy
machine where the app turns sluggish.

Report problems with the Git commit (`git rev-parse HEAD`), Windows version,
steps, expected/actual behavior and relevant Messages text. Review reports for
private paths before sharing; never include session tokens or private CAD files.
