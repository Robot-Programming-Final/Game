#!/usr/bin/env python3
"""
Cross-platform roslaunch launch-prefix helper.

Opens the target ROS node in its own interactive terminal window on both
Linux (xterm, gnome-terminal, konsole, xfce4-terminal, x-terminal-emulator)
and macOS (native Terminal.app via osascript, or xterm if needed).
"""

import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time


SKIP_ENV_VARS = {
    "SHLVL",
    "_",
    "PWD",
    "OLDPWD",
    "UID",
    "EUID",
    "PPID",
    "BASHOPTS",
    "SHELLOPTS",
    "GROUPS",
}


def extract_title(cmd):
    for arg in cmd:
        if arg.startswith("__name:="):
            return arg.split(":=", 1)[1]
    return os.path.basename(cmd[0]) if cmd else "ROS Node"


def launch_linux(cmd, title):
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        os.execvp(cmd[0], cmd)

    candidates = [
        ("xterm", ["xterm", "-T", title, "-e", *cmd]),
        ("gnome-terminal", ["gnome-terminal", "--wait", "--title", title, "--", *cmd]),
        ("konsole", ["konsole", "--nofork", "-p", f"tabtitle={title}", "-e", *cmd]),
        ("xfce4-terminal", ["xfce4-terminal", "--disable-server", "--title", title, "-x", *cmd]),
        ("x-terminal-emulator", ["x-terminal-emulator", "-e", *cmd]),
    ]

    for binary, term_cmd in candidates:
        if shutil.which(binary):
            os.execvp(term_cmd[0], term_cmd)

    # Fallback: run in current terminal if no terminal emulator is installed
    os.execvp(cmd[0], cmd)


def _read_pid(pid_path):
    try:
        with open(pid_path, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return None


def _is_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _cleanup_files(paths):
    for path in paths:
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


def launch_macos(cmd, title):
    tmpdir = tempfile.mkdtemp(prefix="ros_term_")
    script_path = os.path.join(tmpdir, "run_node.sh")
    pid_path = os.path.join(tmpdir, "node.pid")
    exit_path = os.path.join(tmpdir, "node.exit")
    temp_files = [script_path, pid_path, exit_path]

    lines = [
        "#!/usr/bin/env bash",
        f"printf '\\033]0;%s\\007' {shlex.quote(title)}",
        f"echo $$ > {shlex.quote(pid_path)}",
    ]

    for key, value in os.environ.items():
        if key in SKIP_ENV_VARS or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        lines.append(f"export {key}={shlex.quote(value)}")

    quoted_cmd = " ".join(shlex.quote(arg) for arg in cmd)
    lines.extend(
        [
            f"cd {shlex.quote(os.getcwd())}",
            quoted_cmd,
            "EXIT_CODE=$?",
            f'echo "$EXIT_CODE" > {shlex.quote(exit_path)}',
            'exit "$EXIT_CODE"',
        ]
    )

    with open(script_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(script_path, 0o700)

    def handle_shutdown(signum, _frame):
        pid = _read_pid(pid_path)
        if pid is not None:
            subprocess.run(
                ["pkill", "-INT", "-P", str(pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            try:
                os.kill(pid, signal.SIGINT)
            except OSError:
                pass
        _cleanup_files(temp_files)
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    escaped_script = shlex.quote(script_path).replace("\\", "\\\\").replace('"', '\\"')
    applescript = (
        f'tell application "Terminal"\n'
        f"  activate\n"
        f'  do script "{escaped_script}"\n'
        f"end tell"
    )

    result = subprocess.run(
        ["osascript", "-e", applescript],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        _cleanup_files(temp_files)
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass
        if os.environ.get("DISPLAY") and shutil.which("xterm"):
            os.execvp("xterm", ["xterm", "-T", title, "-e", *cmd])
        os.execvp(cmd[0], cmd)

    # Wait until the node finishes or its Terminal window is closed
    started_at = time.monotonic()
    exit_code = 0
    try:
        while True:
            if os.path.exists(exit_path):
                try:
                    with open(exit_path, "r", encoding="utf-8") as f:
                        exit_code = int(f.read().strip())
                except (OSError, ValueError):
                    exit_code = 0
                break

            pid = _read_pid(pid_path)
            if pid is not None and not _is_alive(pid):
                break
            if pid is None and (time.monotonic() - started_at) > 10.0:
                break

            time.sleep(0.2)
    finally:
        _cleanup_files(temp_files)
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass

    sys.exit(exit_code)


def main():
    cmd = sys.argv[1:]
    if not cmd:
        sys.exit(0)

    title = extract_title(cmd)

    if sys.platform == "darwin":
        launch_macos(cmd, title)
    else:
        launch_linux(cmd, title)


if __name__ == "__main__":
    main()
