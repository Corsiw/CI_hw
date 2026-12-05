import os
import socket
import time
from pathlib import Path
from random import randint
from subprocess import PIPE, Popen

import pytest
import requests

from ru.hse.client.Client import Client

SERVER_BASE_URL = "http://127.0.0.1:7000"
SERVER_READY_TIMEOUT_S = 30.0
SERVER_READY_POLL_S = 0.1


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_until_ready(base_url: str, process: Popen, timeout_s: float) -> None:
    """Wait until Javalin has registered its routes.

    The JAR starts Javalin before registering handlers, so the TCP port can
    already accept connections while every route still answers 404. `/register`
    is registered before `/login`, therefore a non-404 answer on `/login`
    proves that `/register` is available as well.
    """
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                f"Server process exited with code {process.returncode} "
                f"before becoming ready\n{_read_server_output(process)}"
            )
        try:
            response = requests.post(
                f"{base_url}/login",
                json={"login": "__readiness_probe__", "password": "__probe__"},
                timeout=1.0,
            )
        except requests.RequestException:
            time.sleep(SERVER_READY_POLL_S)
            continue
        if response.status_code != 404:
            return
        time.sleep(SERVER_READY_POLL_S)
    raise RuntimeError(
        f"Server at {base_url} did not register its routes within {timeout_s}s"
    )


def _read_server_output(process: Popen) -> str:
    if process.stdout is None:
        return ""
    try:
        return process.stdout.read() or ""
    except (OSError, ValueError):
        return ""


def _stop_server(process: Popen) -> None:
    try:
        if process.stdin is not None:
            process.stdin.write("stop\n")
            process.stdin.flush()
    except (OSError, ValueError):
        pass

    try:
        process.wait(timeout=5)
    except Exception:
        process.terminate()
        try:
            process.wait(timeout=3)
        except Exception:
            process.kill()
            process.wait(timeout=3)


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
        SERVER_BASE_URL = f"http://127.0.0.1:{port}"

        process = Popen(
            ["java", "-jar", jar_path.name, str(port)],
            cwd=str(server_dir),
            stdin=PIPE,
            stdout=PIPE,
            stderr=PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        try:
            _wait_until_ready(SERVER_BASE_URL, process, SERVER_READY_TIMEOUT_S)
        except RuntimeError:
            _stop_server(process)
            raise

        yield "local-server"

        _stop_server(process)
        _read_server_output(process)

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
