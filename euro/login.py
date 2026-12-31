"""Open one local TigerVNC viewer over SSH without publishing a VNC port."""
# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import os
import secrets
import shlex
import socket
import subprocess
import sys
import tempfile
import time

if len(sys.argv) != 2:
    raise SystemExit("Usage: python3 login.py SSH_HOST")

os.umask(0o077)
ssh = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
       "-o", "ForwardAgent=no", "-o", "ConnectTimeout=10", "--", sys.argv[1]]


def remote(*args, detached=False):
    return ssh + [shlex.join(["sudo", "-n", "docker", "exec", "-d" if detached else "-i",
                              "marketplace-mcp-marketplace-1", *args])]


with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
    password = tmp + "/auth"
    with open(password, "wb") as out:
        subprocess.run(remote("tigervncpasswd", "-f"), input=(secrets.token_urlsafe(6) + "\n").encode(),
                       stdout=out, check=True)
    if os.path.getsize(password) != 8:
        raise SystemExit("Could not create the one-time VNC password")
    with open(password, "rb") as src:
        subprocess.run(remote("sh", "-ec", "umask 077; cat > /tmp/view-pass"), stdin=src, check=True)
    subprocess.run(remote("x11vnc", "-display", ":91", "-localhost", "-rfbauth", "/tmp/view-pass",
                          "-rfbport", "5900", "-once", "-noshm", "-noclipboard", "-nosel",
                          "-timeout", "60", "-o", "/tmp/view-status", detached=True), check=True)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    sock.settimeout(30)
    time.sleep(1)
    viewer = subprocess.Popen(["vncviewer", "-Shared=0", "-SendClipboard=0", "-AcceptClipboard=0",
                               "-PasswordFile", password, "127.0.0.1::" + str(sock.getsockname()[1])])
    conn, _ = sock.accept()
    sock.close()
    with conn:
        subprocess.run(remote("socat", "STDIO", "TCP:127.0.0.1:5900"), stdin=conn, stdout=conn, check=True)
