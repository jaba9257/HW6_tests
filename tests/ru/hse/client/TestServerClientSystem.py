import os
import shutil
import subprocess
import time
from pathlib import Path
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_for_server(process, log_path: Path, timeout_s: float = 12.0) -> None:
    deadline = time.monotonic() + timeout_s
    while process.poll() is None and time.monotonic() < deadline:
        log = log_path.read_text(encoding="utf-8", errors="replace")
        # The Java server prints this only after registering all HTTP routes.
        if "Server is running on http://localhost:7000" in log:
            return
        time.sleep(0.1)
    log = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"Server did not start on 127.0.0.1:7000\n{log}")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        if os.getenv("SERVER_URL"):
            yield
            return

        java = shutil.which("java")
        if java is None:
            raise RuntimeError("Java 21 is required for the system tests")
        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        runtime_dir = tmp_path_factory.mktemp("task6-server")
        log_path = runtime_dir / "java.log"

        with (
            log_path.open("wb") as log,
            subprocess.Popen(
                [java, "-jar", str(jar_path)],
                cwd=runtime_dir,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
            ) as process,
        ):
            try:
                _wait_for_server(process, log_path)
                yield
            finally:
                if process.poll() is None and process.stdin is not None:
                    try:
                        process.stdin.write("stop\n")
                        process.stdin.flush()
                        process.wait(timeout=5)
                    except (BrokenPipeError, subprocess.TimeoutExpired):
                        process.kill()
                        process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://127.0.0.1:7000"), None)

    def test_client_register_success(self):
        login = f"register_{uuid4().hex}"
        account = self.client.register(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)

    def test_client_login_success(self):
        login = f"relogin_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        assert self.client.logout(account)

        account = self.client.login(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)
