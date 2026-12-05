from typing import Any

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    """HTTP implementation of authentication and account data sources."""

    DEFAULT_TIMEOUT = 10.0

    def __init__(self, url: str, timeout: float = DEFAULT_TIMEOUT) -> None:
        self.connection_uri = url.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}{path}",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except requests.RequestException as exc:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(exc))
        except (RuntimeError, ValueError) as exc:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(exc))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw",
            {"login": login, "session": session, "amount": balance},
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/deposit",
            {"login": login, "session": session, "amount": balance},
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post(
            "/account/balance",
            {"login": login, "session": session},
        )

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post(
            "/register",
            {"login": login, "password": password},
        )

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post(
            "/login",
            {"login": login, "password": password},
        )

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout",
            {"login": login, "session": active_session},
        )
