"""Report the native and Python frames for a Mac launcher failure on a hosted runner."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    with tempfile.TemporaryDirectory(dir=ROOT / "runtime", prefix="startup-trace-") as scratch:
        session = Path(scratch)
        macro = session / "TraceStartup.FCMacro"
        macro.write_text(
            "import faulthandler, os, sys\n"
            "from pathlib import Path\n"
            "trace_stream = open(Path(os.environ['KURTSHAPE_SESSION_DIR']) / 'python-trace.txt', 'w')\n"
            "try:\n"
            "    faulthandler.enable(trace_stream)\n"
            "except OSError as exc:\n"
            "    print('Python fault handler unavailable:', exc, file=trace_stream, flush=True)\n"
            "source = Path(os.environ['KURTSHAPE_ROOT']) / 'KurtShape.FCMacro'\n"
            "exec(compile(source.read_bytes(), str(source), 'exec'))\n"
        )
        prefix = Path(os.environ["PREFIX"])
        env = {**os.environ, "FREECAD_USER_HOME": str(session), "KURTSHAPE_SESSION_DIR": str(session)}
        # System LLDB embeds Apple's Python. Set the bundle paths only for the inferior.
        target_vars = {name: env.pop(name) for name in ("PYTHONHOME", "PYTHONPATH")}
        set_env = "settings set target.env-vars " + " ".join(f"'{k}={v}'" for k, v in target_vars.items())
        command = ["/usr/bin/lldb", "-b", "-o", set_env, "-o", "run", "-k", "thread backtrace",
                   "--", str(prefix / "bin/freecad"), "-u", str(session / "user.cfg"),
                   "-s", str(session / "system.cfg"), "--log-file", str(session / "freecad.log"),
                   "--module-path", str(ROOT / "resources/freecad/KurtShapeBranding"), str(macro)]
        try:
            subprocess.run(command, env=env, timeout=60)
        except subprocess.TimeoutExpired:
            print("Diagnostic launch was still running after 60 seconds.")
        trace = session / "python-trace.txt"
        if trace.exists():
            print(trace.read_text(errors="replace")[-16000:])


if __name__ == "__main__":
    main()
