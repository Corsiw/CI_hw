import os
import socket
import time
from pathlib import Path
from random import randint
from subprocess import PIPE, Popen

import pytest

from ru.hse.client.Client import Client

SERVER_BASE_URL = "http://127.0.0.1:7000"


def _wait_port(host: str, port: int, timeout_s: float = 10.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        global SERVER_BASE_URL

        server_url = os.getenv("SERVER_URL")
        if server_url:
            SERVER_BASE_URL = server_url
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"
        port = _find_free_port()

        process = Popen(
            ["java", "-jar", jar_path.name, str(port)],
            cwd=str(server_dir),
            stdin=PIPE,
            stdout=PIPE,
            stderr=PIPE,
            text=True,
        )

        _wait_port("127.0.0.1", port, timeout_s=15)
        SERVER_BASE_URL = f"http://127.0.0.1:{port}"

        yield "local-server"

        try:
            if process.stdin:
                process.stdin.write("stop\n")
                process.stdin.flush()
        except Exception:
            pass

        try:
            process.wait(timeout=5)
        except Exception:
            try:
                process.terminate()
                process.wait(timeout=3)
            except Exception:
                try:
                    process.kill()
                except Exception:
                    pass

    def setup_method(self):
        self.client = Client(SERVER_BASE_URL, None)

    def test_client_register_success(self):
        # arrange
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)
