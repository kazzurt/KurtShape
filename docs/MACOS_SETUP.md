# KurtShape on macOS

Follow the [Mac installation commands](../README.md#macos) in a writable checkout. Setup chooses the official FreeCAD 1.1.4 disk image for the Terminal process architecture and verifies its pinned SHA-256 before copying the app. Use a native Terminal session on Apple Silicon. Setup needs Git and internet access. The app and its bundled Python run locally after installation.

- Start the desktop app by double-clicking `KurtShape.command` or running `./KurtShape.command`. Open a project using the app's Open command or `./KurtShape.command "/path/to/Part.FCStd"`. A second file launch hands the project to the existing window.
- Save projects under `projects/` or choose a different location in the app. The FreeCAD bundle, KurtShape settings, recovery data and session file are in the checkout's ignored `runtime/` directory. Keep the session file private.
- For scripted modeling use `./KurtShape.command --python my_script.py` with `kurtshape.session.Session.headless` and a private session folder. To query the open app, run `./KurtShape.command --python tools/assistant_client.py --build-check`. The `assistant.ps1 -Hidden` private-desktop launcher is specific to Windows.
- Re-run `./setup-macos.sh` for an installation check. It reuses the installed runtime and writes the test result under `runtime/installation-check/macos.*/evidence/installation.json`.

[Mac CI](../.github/workflows/macos-ci.yml) exercises the user installer, native file round trips and exports, selected modeling and assembly regressions, and the Cocoa desktop launcher. The GUI check opens a copy of the example plate through a second launch, measures it and applies an isometric camera through the authenticated bridge. It then creates a 20 × 10 × 5 mm solid in the running app and checks its volume. The Actions artifacts contain the reports. Trackpad gestures, display scaling, and Finder interactions still need hands-on testing.
