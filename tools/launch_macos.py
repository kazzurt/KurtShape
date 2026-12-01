"""Run one GUI per Mac session and hand subsequent file opens to its Qt socket."""
import fcntl
import json
import os
from pathlib import Path
import sys
import time


def handoff(session, project):
    from PySide6 import QtCore, QtNetwork
    from kurtshape.open_handoff import pipe_name

    app = QtCore.QCoreApplication([])
    socket = QtNetwork.QLocalSocket(app)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        socket.connectToServer(pipe_name(session))
        if socket.waitForConnected(500):
            break
        socket.abort()
        time.sleep(0.25)
    else:
        raise SystemExit("KurtShape is already starting or busy. Try opening the file again.")

    def read_reply():
        while not socket.canReadLine():
            if not socket.waitForReadyRead(30000):
                raise SystemExit("The running KurtShape did not answer.")
        return json.loads(bytes(socket.readLine()))

    if read_reply().get("app") != "KurtShape":
        raise SystemExit("Unexpected reply from file handoff.")
    socket.write(json.dumps({"open": str(project)}).encode() + b"\n")
    socket.flush()
    reply = read_reply()
    if not reply.get("ok"):
        raise SystemExit(reply.get("message", "KurtShape could not open the file."))


def main():
    root = Path(os.environ["KURTSHAPE_ROOT"])
    session = Path(os.environ["KURTSHAPE_SESSION_DIR"]).resolve()
    project = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if project and (not project.is_file() or project.suffix.lower() != ".fcstd"):
        raise SystemExit("Choose an existing .FCStd project.")
    # The kernel releases this lock if the app exits, including a crash.
    with (session / "gui.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if project:
                handoff(session, project)
            else:
                print("KurtShape is already open for this session.")
            return
        os.set_inheritable(lock.fileno(), True)
        # Unix-domain sockets can survive a crash. Only the lock owner can start a
        # server, so it can safely remove the previous session's stale endpoint.
        from PySide6.QtNetwork import QLocalServer
        from kurtshape.open_handoff import pipe_name
        QLocalServer.removeServer(pipe_name(session))
        profile = Path(os.environ["FREECAD_USER_HOME"])
        binary = Path(os.environ["PREFIX"]) / "bin/freecad"
        if project:
            os.environ["KURTSHAPE_OPEN_FILE"] = str(project)
        else:
            os.environ.pop("KURTSHAPE_OPEN_FILE", None)
        os.execv(binary, [str(binary), "-u", str(profile / "user.cfg"), "-s", str(profile / "system.cfg"),
                          "--log-file", str(session / "freecad-launch.log"), "--module-path",
                          str(root / "resources/freecad/KurtShapeBranding"), str(root / "KurtShape.FCMacro")])


if __name__ == "__main__":
    main()
