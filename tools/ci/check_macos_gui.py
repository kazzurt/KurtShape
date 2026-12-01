"""Start the real Mac launcher in a disposable profile and exercise its GUI bridge."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from assistant_client import send


def check_gui():
    launcher = ROOT / "KurtShape.command"
    with tempfile.TemporaryDirectory(prefix="mac-gui-", dir=ROOT / "runtime") as scratch:
        session = Path(scratch)
        env = {**os.environ, "KURTSHAPE_SESSION_DIR": str(session), "KURTSHAPE_TRACE_STARTUP": "1"}
        model = session / "Acceptance plate.FCStd"
        shutil.copyfile(ROOT / "examples/acceptance-plate.FCStd", model)
        with (session / "stdout.log").open("wb") as log:
            app = subprocess.Popen([launcher], env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            credentials = session / "assistant-session.json"
            deadline = time.monotonic() + 120
            while True:
                if app.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(f"KurtShape did not start (exit {app.poll()})")
                if credentials.exists():
                    try:
                        ready = send({"op": "capabilities"}, credentials, wait=4)
                    except (OSError, ValueError):
                        ready = {}
                    if ready.get("ok"):
                        break
                time.sleep(0.25)

            def request(op, **fields):
                response = send({"op": op, **fields}, credentials, wait=30)
                if not response.get("ok"):
                    raise RuntimeError(f"{op}: {response.get('error')}")
                return response["result"]

            launch = json.loads(credentials.read_text())["launch"]
            assert launch["gui"] and launch["visibility"] == "visible", launch
            initial = request("list_documents")["documents"]
            assert len(initial) == 1 and not initial[0].get("native_file"), initial
            # Open an existing model through a second Finder/Terminal invocation.
            subprocess.run([launcher, model], check=True, timeout=45, env=env)
            for _ in range(50):
                documents = request("list_documents")["documents"]
                if len(documents) == 1 and documents[0].get("native_file") == str(model):
                    break
                time.sleep(0.2)
            else:
                raise AssertionError("The running app did not receive the project")
            document = documents[0]["document_id"]
            view = request("set_view", document_id=document, view="iso", frame="model")
            assert view["applied"], view
            state = request("inspect", document_id=document, measure=True)
            volume = state["measurements"]["volume_mm3"]
            assert volume > 0, state["measurements"]
            blank = request("new", name="Mac desktop modeling check")
            sketch = request("sketch_rectangle", id="Profile", width=20, height=10,
                             document_id=blank["document_id"], expected_revision=blank["revision"])
            pad = request("pad", profile="Profile", length=5, measure=True,
                          document_id=blank["document_id"], expected_revision=sketch["revision"])
            pad_volume = pad["measurements"]["volume_mm3"]
            assert abs(pad_volume - 1000) < 1e-6, pad_volume
            report = {"macos": platform.mac_ver()[0], "architecture": platform.machine(),
                      "gui": launch["gui"], "view_applied": view["applied"], "file_handoff": True,
                      "model": model.name, "volume_mm3": volume, "new_pad_volume_mm3": pad_volume}
            dest = ROOT / "runtime/macos-evidence"
            dest.mkdir(exist_ok=True)
            (dest / "gui.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report))
        except BaseException:
            print(f"Native process exit status: {app.poll()}", flush=True)
            # Only the native app and KurtShape logs; the credentials stay private.
            for name in ("stdout.log", "freecad-launch.log", "kurtshape.log", "python-fault.log"):
                path = session / name
                if path.exists():
                    print(path.read_text(errors="replace")[-12000:])
            raise
        finally:
            app.terminate()
            try:
                app.wait(timeout=10)
            except subprocess.TimeoutExpired:
                app.kill()
                app.wait()


if __name__ == "__main__":
    check_gui()
