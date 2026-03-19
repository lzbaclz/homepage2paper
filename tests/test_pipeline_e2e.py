from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def _start_server(root: Path):
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def test_cli_e2e_smoke(tmp_path: Path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text(
        """
        <html><body>
          <ul>
            <li><strong>Smoke Test Paper</strong> <a href="/files/smoke.pdf">PDF</a> 2024</li>
          </ul>
        </body></html>
        """,
        encoding="utf-8",
    )
    files_dir = site / "files"
    files_dir.mkdir()
    (files_dir / "smoke.pdf").write_bytes(b"%PDF-1.7\n" + (b"x" * 100))

    server = _start_server(site)
    port = server.server_address[1]
    try:
        out = tmp_path / "out"
        env = os.environ.copy()
        env["H2P_TIMEOUT"] = "5"
        env["H2P_CONCURRENCY"] = "1"
        env["H2P_MIN_PDF_BYTES"] = "16"
        cmd = [
            sys.executable,
            "-m",
            "homepage2paper.cli",
            "run",
            "--url",
            f"http://127.0.0.1:{port}/index.html",
            "--out",
            str(out),
        ]
        proc = subprocess.run(cmd, cwd=str(Path(__file__).resolve().parents[1]), env=env, capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
        summary = json.loads(proc.stdout.strip().splitlines()[-1])
        assert summary["success"] == 1
        assert (out / "results.json").exists()
        assert (out / "failed.json").exists()
    finally:
        server.shutdown()
