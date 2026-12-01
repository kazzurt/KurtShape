# Operating KurtShape from an agent on macOS

This is the working procedure for an AI agent (Claude or similar) that models in KurtShape on a Mac for someone. If you are the person setting this up, the [last section](#for-the-person-pointing-your-claude-at-this-file) has the two things to paste.

It was written on 2026-12-01, with the first macOS support. Where this file disagrees with [MACOS_SETUP.md](MACOS_SETUP.md) or [AGENTS.md](../AGENTS.md), follow them and tell the user this file is out of date.

## What you are working with

KurtShape is a CAD app: FreeCAD 1.1.4 (OCCT 7.8.1 kernel) with a KurtShape layer that adds a Part Studio history, typed modeling operations and an assistant bridge. Its author, Kurt, built it on Windows and drives it mostly through agents. The person you work for has it on a Mac.

You model by sending typed JSON operations such as `{"op": "pad", "profile": "PlateProfile", "length": 6}`. Each one becomes a native, editable, undoable feature in a FreeCAD document, so what you build is a feature tree the user can open and change by hand. The native `.FCStd` file is the model; STEP and STL are exports of it.

The same operations run through two transports:

- **Headless.** Your Python script creates a private KurtShape `Controller` inside its own process. There is no window and no app. Nearly all agent modeling happens here.
- **The bridge.** The running desktop app listens on a token-authenticated loopback port, and operations sent there appear live in the user's open document.

Three things in the repository's other documents will confuse you unless you know them:

- They were written for Windows. PowerShell commands, `pythonw.exe`, `assistant.ps1`, `run-checks.ps1` and the "hidden app" do not exist on a Mac; the [command map](#mac-command-map) gives the equivalents. Everything about the operations themselves (arguments, selectors, error codes, recipes) applies unchanged.
- "Kurt" in those documents means the user of that machine. Where they say to ask Kurt, ask the person you are working for.
- The cookbook credits its recipes to projects such as `dodec-hub` and `bone-mallet`. Those are Kurt's own part folders and are not in the clone. The runnable examples that are in the clone are in `examples/`.

What to read, in this order: this file, then [COOKBOOK.md](COOKBOOK.md) for modeling recipes, then [OPERATIONS.md](OPERATIONS.md) for each operation's arguments when you need one. [OPERATION_CONTRACT.md](OPERATION_CONTRACT.md) is the long reference for behaviour and error details; search it, don't read it through.

## Ground rules

These exist because the user's screen and files are theirs, and because a CAD session can hold hours of unsaved work.

- **Do not operate the app with desktop control.** No screenshots of the KurtShape window and no clicks or keystrokes into it, whether with computer-use tools or AppleScript. Modeling goes through operations. If an operation you need does not exist, say so (see [When something goes wrong](#when-something-goes-wrong)).
- **Do not open windows while you work.** Model headless. On a Mac every `./KurtShape.command` without `--python` puts a window on the user's screen, so run it only in the two cases the [launch rule](../AGENTS.md#launching-which-app-an-agent-uses) allows: the user asked to watch, or you are opening a finished result for review.
- **Ask before closing or restarting the user's app.** It may hold unsaved work. A running app also keeps the code it started with, so a `git pull` changes nothing in it until it restarts, and that restart is the user's decision.
- **Never write an FCStd that is open in the app.** The open tab goes stale and the user can lose track of which copy is real. Before replacing an existing file, check whether the app has it open ([how](#working-in-the-users-running-app)). To change a document the user has open, either work in their app through the bridge with their agreement, or save under a new name.
- **Keep originals.** Save new work beside them. `save` refuses to replace a file that holds a different project unless you pass `overwrite: true`; pass it for your own script's earlier output, and for anything else only when the user asked for that file to be replaced.
- **Write only where you are allowed.** `save` and `export` work only inside granted folders: `<checkout>/projects` by default, the folders you pass as `project_roots` to a headless session, and in the app the folders the user picked in a Save dialog. Don't add grants the user has not asked for.
- **Keep `runtime/assistant-session.json` private.** It holds the bridge token. Never print it, paste it into a prompt or commit it.
- **Use the bundled interpreter and engine.** Don't `pip install` FreeCAD, use a Homebrew FreeCAD or model under a system `python3`. The app and its tests are checked against the pinned engine only.

## Mac command map

Run everything from the checkout root, the folder that holds `KurtShape.command`.

| Purpose | On this Mac | What the Windows documents show |
|---|---|---|
| Install, or re-check an installation | `./setup-macos.sh` | `setup.ps1`, `tools\check-install.ps1` |
| Run a script with FreeCAD and KurtShape importable | `./KurtShape.command --python script.py [args]` | `...\bin\pythonw.exe -B script.py` |
| List running app sessions and their open documents (read-only) | `./KurtShape.command --python tools/assistant_client.py --discover` | the same client |
| Send one operation to the running app | `./KurtShape.command --python tools/assistant_client.py --json '{"op":"list_documents"}'` | `tools\assistant.ps1 -Operation ...` |
| Send an operation from a file | `./KurtShape.command --python tools/assistant_client.py --request-file request.json` | `tools\assistant.ps1 -RequestFile ...` |
| Check that the running app loaded the current code | `./KurtShape.command --python tools/assistant_client.py --build-check` | the same client |
| Open a finished file for the user | `./KurtShape.command "/absolute/path/Part.FCStd"` | `launch-kurtshape.ps1 -FilePath ...` |
| Run a native regression suite | `./KurtShape.command --python tools/run_native_tests.py --require-native --only test_core.NativeCoreTests` | `run-checks.ps1` |
| A private app with the bridge and no window | not available on macOS | `tools\assistant.ps1 -Hidden` |

`--python` hands its arguments to the interpreter inside the installed `FreeCAD.app`, with `src/` on the module path and `KURTSHAPE_ROOT` set to the checkout.

## First contact with an installation

1. Read [AGENTS.md](../AGENTS.md) and [MACOS_SETUP.md](MACOS_SETUP.md). MACOS_SETUP.md carries the current state of Mac support.
2. Run `./setup-macos.sh`. On first use it downloads the official FreeCAD 1.1.4 disk image (a large download, so tell the user first), verifies its SHA-256 and installs it under `runtime/` inside the checkout; nothing is installed system-wide. Every run then builds a small part headless, saves, reopens and exports it, and ends with `Setup passed.` The report is `runtime/installation-check/macos.*/evidence/installation.json`. On Apple Silicon run it from a native terminal, not one under Rosetta: it installs the build for the architecture of the shell it runs in.
3. Tell the user the installed commit (`git rev-parse --short HEAD`), the check result, and that their CAD files will go in `projects/<part-name>/` unless they name another folder.
4. Wait for a modeling request before creating or changing any document.

Keep the checkout at a short path such as `~/KurtShape`. A headless session's temporary folder must be at most 104 characters long, and a deep checkout path uses that up.

## How a modeling assignment runs

1. **Pin the part down first.** Settle the dimensions, the units they were given in, which dimensions the user will want to adjust later, and the outputs needed (FCStd always; STEP for other CAD, STL for printing). Ask about anything that changes the geometry and that you cannot infer; don't invent a critical dimension. When you work from a sketch or photo, list the dimensions you assumed in your report.
2. **Write the build as a script** in `projects/<part-name>/build_<part>.py`. The script is the record of the model: rerunning it reproduces the part, and a change request becomes an edit to the script. `projects/` is ignored by Git and belongs to the user.
3. **Run it headless** and read the log: `./KurtShape.command --python projects/<part-name>/build_<part>.py > projects/<part-name>/build.log 2>&1`.
4. **Verify** ([below](#verifying-a-result)): the kernel's checks, the numbers against what you expect, and a rendered image you have looked at.
5. **Save and export** into the part's folder.
6. **Hand over** ([below](#handing-over)): open the saved file for the user's review, and report.

### A build script that works

This script runs as written (it was run to check this document). Adapt the names and the modeling steps.

```python
"""Bracket plate: 60 x 40 x 6 mm, one 8 mm through hole, one 3 mm corner round.

Run from the checkout root:
    ./KurtShape.command --python projects/bracket-plate/build_bracket_plate.py > projects/bracket-plate/build.log 2>&1
"""
import json
import os
from pathlib import Path
import shutil

from kurtshape.session import Session  # the launcher puts <checkout>/src on the module path

CHECKOUT = Path(os.environ["KURTSHAPE_ROOT"])           # exported by KurtShape.command
OUT = Path(__file__).resolve().parent                    # projects/<part-name>/
SCRATCH = CHECKOUT / "runtime" / "agent" / OUT.name      # private session folder, ignored by Git

with Session.headless(root=SCRATCH, project_roots=[OUT]) as s:
    s.call("new", name="Bracket plate")
    s.call("sketch_rectangle", id="PlateProfile", width=60, height=40)
    s.call("pad", id="Plate", profile="PlateProfile", length=6, operation="new", name="Bracket plate")
    part = s.part_named("Bracket plate")

    # A key dimension becomes a parameter the user can edit in the app's Parameters section.
    s.call("create_parameter", name="plate_thickness", type="length",
           bind=[{"feature": "Plate", "parameter": "Length"}])

    s.call("sketch_circle", id="BoreProfile", x=30, y=20, diameter=8)
    cut = s.call("pocket", id="Bore", profile="BoreProfile", operation="remove", merge_scope=[part],
                 through_all=True)
    assert cut["result_report"]["volume_delta_mm3"] < 0, cut["result_report"]

    corner = s.edge_at((0, 0, 3), part=part, resolve=True)   # raises unless exactly one edge matches
    s.call("fillet", id="CornerRound", part=part, radius=3, edges=[{"selector": corner}])

    s.call("set_part_appearance", part=part, name="Bracket plate", color=[0.55, 0.57, 0.6])
    check = s.call("check_geometry")["geometry_check_report"]["status"]      # "valid"
    measured = s.call("inspect", measure="full")["measurements"]

    sheet = s.call("render_view", views=["iso", "top"], layout="sheet")["images"][0]
    shutil.copy(sheet["path"], OUT / "bracket-plate-views.png")              # images are session files

    native = OUT / "bracket-plate.FCStd"
    s.call("save", path=str(native), overwrite=native.exists())  # a rerun replaces this script's own file
    s.call("export", path=str(OUT / "bracket-plate.step"))
    s.call("export", path=str(OUT / "bracket-plate.stl"))
    print(json.dumps({"geometry_check": check, "volume_mm3": measured["volume_mm3"],
                      "size_mm": measured["bbox_mm"]["size"], "native": str(native)}, indent=2))
```

It prints volume 14086.8 mm³ and size 60 × 40 × 6, which matches the hand calculation (the plate, less the bore, less the corner the round removes).

What the session does for you, and what it expects:

- `Session.headless(root, project_roots)` gives the script its own FreeCAD profile, settings and temporary folder under `root`, and refuses the app's own `runtime` folder or profile. Always go through it. A bare `Controller()` started under the launcher would use the app's live profile and session folder.
- Create the session before anything imports FreeCAD, and use one per process. Scripts running at the same time each need their own `root`.
- `s.call(op, **args)` adds `document_id` and `expected_revision`, keeps the revision each response returns, and raises `OperationFailed` (with `.code` and `.error`) when the operation is refused.
- Leaving the `with` block closes the session's documents and discards unsaved changes, so save inside it.
- Each run is a new project with a new id. That is why `save` needs `overwrite=native.exists()` on a rerun; without it the second run stops with `save_destination_other_project`. The previous files are kept beside the new ones as `*.recovery*`.
- `root` keeps `requests.jsonl` (every request sent) and `build.log`. Read them when a run fails.
- The module docstring of `src/kurtshape/session.py` documents the rest: `sketch`, `circle`, `polygon`, `face_at`, `batch`, `finish`, and `Session.bridge`.

To change a part that has a build script, edit the script and rerun it. To change an FCStd that has none, `s.call("open", path=...)`, apply operations, and save under a new name unless the user asked you to replace the file.

## Modeling practice

The [cookbook](COOKBOOK.md) has the full recipes with requests you can copy. These are the habits that matter most, with the reason for each.

- **Model with sketches and native features, and give every feature an `id`.** Ids are the stable names that references, parameters and error messages use. An id is an ASCII letter followed by letters, digits or underscores. Don't use a unit symbol as an id (`C`, `A`, `m`, `mm`): it breaks formulas.
- **Draw connected outlines with `add_polyline`.** It keeps one dimension pair per corner, so a later edit to one corner leaves the profile closed. Chains of `add_line` come apart.
- **Make the key dimensions parameters.** `create_parameter` with `bind` promotes an existing dimension, as in the script above; names start with a lowercase letter. The user can then correct a size in the app's Parameters section without you. When you write a formula, use the `expression_ref` the response returns.
- **Refer to geometry by selector, never by a guessed `Face3` or `Edge12`.** Element numbers change when the model changes. A `closest` point over an `owned_by` query (what `edge_at` and `face_at` build) picks by position. A fillet or chamfer reference must match exactly one edge; for "every edge like this", use a multi reference `{"selector": <query>, "all": true}`, which is re-evaluated at each rebuild.
- **Say which side a cut goes.** `direction` is `"along"` or `"against"` the sketch normal. A through-all Remove cuts both sides of its sketch plane, so give a blind depth when the side matters. After every Add or Remove read `result_report.volume_delta_mm3`: its sign and size tell you at once whether the cut went where you meant. A refused cut names `try_direction`.
- **Draw sharp-cornered profiles and round them with `fillet`.** Approximating an arc with short lines gives faceted faces and many small edges that later fillets fail on.
- **Expect fillets to follow tangent chains.** The kernel carries a fillet along every smoothly connected edge and cannot stop part way. When a round must end mid-chain, round a cutter and subtract it (cookbook, "Fillet and chamfer references").
- **Try risky features with `preview`.** It runs the proposal on a disposable copy and reports `valid`. For a dependent sequence, preview a `batch` and then commit the same steps: a batch is atomic and one undo step.
- **Lengths are millimetres and angles are radians** unless you send a quantity string such as `"90 deg"` or `"1/8 in"`.
- **Helical cuts, tilted features and exact local frames** each have a recipe in the cookbook. Follow it; these are the places where a reasonable-looking request fails in the kernel.
- **Assemblies:** build each part as its own FCStd, then `create_assembly` and `insert_assembly_part` in a new document. Put occurrences in folders by function (`folder: "Fasteners/M3"`) and keep about 12 or fewer at the root. Check clearances with `measure`. After a part file changes, `inspect` shows its occurrences as `source.status: "changed"`; update them with `refresh_assembly_part`.
- **Vendor parts** come in with `import_step`.

Reading shapes through the FreeCAD API inside a headless script is fine for measurement. Creating or changing objects that way bypasses revision tracking and result checks, so do it only when no operation exists for what you need, run `check_geometry` afterwards, and say so in your report.

## Verifying a result

A model is done when it has passed these, not when the script exits 0.

- **Kernel checks.** `check_geometry` must report `valid`. Every Add, Remove and Intersect is also checked as it is created, and `export` validates before it writes.
- **Numbers against expectation.** `inspect` with `measure: "full"` returns `volume_mm3`, `area_mm2` and the exact `bbox_mm`. Work out what the overall size and the volume should be and compare. A cut on the wrong side or a boss that missed the part shows up here. Use `measure` with two references for a specific distance, angle or diameter.
- **A picture you have looked at.** `render_view` returns PNG files (views, a sheet of several, sections, labelled highlights). Copy them out of the session folder and open them. An isometric view plus one or two orthographic views catches most mistakes; add a section for internal features. The images are display meshes, so they complement the checks above and do not replace them.
- **One reopen.** For anything beyond a simple part, `open` the saved FCStd once and confirm it still reports a valid build and the same volume.

If `render_view` fails on this Mac (see [gaps](#gaps-on-macos-as-of-2026-12-01)), don't retry in a loop. Record the error, rely on the numeric checks, and tell the user you could not look at the part.

## Handing over

When the work is saved and your session is closed, open the native file for the user's review, unless they have said they prefer to open files themselves.

1. Find out whether their app is running: `./KurtShape.command --python tools/assistant_client.py --discover` lists sessions with `"live": true` and their open documents.
2. If it is running, `./KurtShape.command "/absolute/path/Part.FCStd"` hands the file to it, brings the window forward and returns.
3. If it is not, the same command starts the app in the foreground and does not return until the user quits it, which would hang your shell tool. Start it detached and don't wait on it, for example `nohup ./KurtShape.command "/absolute/path/Part.FCStd" > /dev/null 2>&1 &`. Then poll `--discover` until a live session lists the file; allow two minutes for a first launch.
4. If the app does not come up, read the ends of `runtime/freecad-launch.log` and `runtime/kurtshape.log`, tell the user what they say, and give them the file paths. Don't keep relaunching. The model files are complete either way, and the STEP opens in any CAD viewer.

The hand-off in step 2 reaches the app through a socket in the folder that `TMPDIR` names. If your shell's `TMPDIR` differs from the one the app was started with (a sandboxed agent shell usually sets its own), the command waits 30 seconds and reports "KurtShape is already starting or busy" although `--discover` shows the app live. Open the file through the bridge instead: `./KurtShape.command --python tools/assistant_client.py --session "$PWD/runtime/assistant-session.json" --open "/absolute/path/Part.FCStd"`. If your shell is not allowed to start applications or reach the loopback port at all, give the user the path and let them open it.

Once the user has the file open, make no further changes to it without asking.

Then report: what you built and the dimensions you used (marking any you assumed); the file paths; each check and its result, with the numbers; what you could not verify; and anything that failed along the way and how you dealt with it. If a step did not work, say so plainly.

## Working in the user's running app

Use the bridge only when the user asks to watch, or the document to change is open in their app. You cannot start a private copy of the app on a Mac, so their window is the only bridge there is.

- **Look first.** `--discover` shows each live session with `visibility` and its documents: `name`, `native_file`, `modified`, `unsaved`. This is also how you check that a file you are about to replace is not open. `--build-check` reports whether the app loaded the checkout's current code (`current`), predates a change (`stale`) or runs from another folder (`different_tree`).
- **Never treat the active document as disposable.** Start from `list_documents` and `inspect`, or `new` when the user wants a new model.
- **Send operations with `Session.bridge`**, which has the same `call` API as the headless session: `Session.bridge(session_path=CHECKOUT / "runtime" / "assistant-session.json")` in a script run with `--python`. Use `--json` for one-off reads.
- **A timeout is not a failure.** A slow fillet may still finish. The client keeps the request id and reconciles: exit code 2 means still pending (reconcile later with the same id), 3 means unknown (inspect before acting), 4 means it never started (inspect, then send it again). Never resend a mutation under a new id only because it was slow.
- **Keep batches to about 12 steps.** In the app a batch stops after 20 seconds.
- **Leave their view and their documents alone.** `render_view` does not move the user's camera; `set_view` does, so use it only when they want the view aimed. Don't close their documents, and never with `discard`.

## Gaps on macOS as of 2026-12-01

Check MACOS_SETUP.md for what has changed since.

- **What has been checked on a Mac is what the hosted runners do.** On macOS 15 (Apple Silicon and Intel) and macOS 26 (Apple Silicon) the project's checks install the runtime, model headless, save, reopen and export STEP and STL, run a subset of the native regression suites, start the desktop app, hand it a file through a second launch, and model in it through the bridge. Earlier macOS versions are untested, and nobody has yet reported a hands-on session on a real Mac.
- **No hidden app.** Behaviour that exists only in the app (request reconciliation, the batch time budget, the documents' `modified` flags) can be exercised only in the user's visible window, with their agreement.
- **`render_view` is not covered by the Mac checks.** It runs in a child process that draws offscreen. It may simply work; the script in this document was run on Windows.
- **2D drawings are not set up.** `kurtshape.drawing` needs `tools/setup-drawing-deps.ps1` (Windows) and title-block templates and a drawing standard that live in Kurt's own folders, not in the repository. If the user needs a drawing, say this; a STEP export for another drawing tool is the workaround.
- **The PowerShell tools are Windows-only**: `check-install.ps1`, `run-checks.ps1`, the GUI recipes and the private-desktop scripts.
- **Trackpad gestures, display scaling and Finder interactions** have had no hands-on testing.

## When something goes wrong

- **Read the error, not just its message.** Refusals are structured: match on `error.code` and use the fields that come with it. `empty_cut` and `empty_add` carry `try_direction`; `missing_reference` lists the nearest `candidates`; `missing_part` lists `current_parts`; `unsupported_operation` offers `did_you_mean`; `path_outside_workspace` gives the allowed `roots` and the remedy. [OPERATIONS.md](OPERATIONS.md#common-error-codes) lists the common codes.
- **A kernel refusal usually means the geometry needs another approach.** Sending the same fillet again does not help. Look the case up in the cookbook, try the alternative with `preview`, and keep the approach that the checks accept.
- **`stale_revision`** means the document moved on. The session re-inspects and resends once by itself; if you passed a revision yourself, `inspect` and use the new one.
- **If KurtShape itself misbehaves** (an operation contradicts its documentation, a crash, something Mac-specific), reduce it to the smallest script that shows it, keep the session's `requests.jsonl` and log, and tell the user with the exact request and error so they can pass it to Kurt. Don't work around it with desktop control.
- **Don't patch KurtShape's code on your own initiative.** This is the user's clone of Kurt's repository; a local change is lost or conflicts at the next `git pull`. If the user asks for a local fix, keep it small, add a test, and tell them the checkout now differs from upstream.
- **Updating:** `git pull` when the user asks, then `./setup-macos.sh` to re-check. A running app keeps the old code until the user restarts it.

## For the person: pointing your Claude at this file

You need an agent with a shell on the Mac, such as Claude Code.

**To install**, paste this into it:

> Install KurtShape from https://github.com/kazzurt/KurtShape into ~/KurtShape. Read the repository's AGENTS.md, docs/MACOS_SETUP.md and docs/MACOS_AGENT_PROCEDURE.md and follow them. Run ./setup-macos.sh from a native terminal and require its installation check to pass. Use the runtime it installs, not a system FreeCAD or Python. Don't open the KurtShape window to work in. Tell me the installed commit, the check result and where my CAD files will go, then wait for my modeling request.

**For every later session**, add this to `~/.claude/CLAUDE.md` so the agent finds the procedure whichever folder it starts in:

```markdown
# CAD work (KurtShape)
KurtShape is installed at ~/KurtShape. Before any CAD modeling, read ~/KurtShape/docs/MACOS_AGENT_PROCEDURE.md and follow it. Model headless through KurtShape's operations and never by taking control of my screen. When a part is finished, open it in KurtShape for my review.
```

**When you ask for a part**, give the dimensions and their units, what the part is for and what it mates with, which dimensions you expect to adjust later, and the files you want (STEP for other CAD, STL for printing). The agent should come back with file paths, a rendered image and the checks it ran. If you want to watch it model in your window, open KurtShape yourself and say so.
