from typing import Optional

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    """Client-side account bound to a server-side data source."""

    def __init__(self, login: str) -> None:
        self.storage: Optional[IAccountDataSource] = None
        self.login = login
        self.active_session: Optional[int] = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> Optional[int]:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        storage = self.storage
        session = self.active_session
        if storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = storage.withdraw(self.login, session, amount)
        error_map = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.INCORRECT_SESSION: (
                OperationResponse.INCORRECT_SESSION_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
        }
        return self._map_response(
            response,
            error_map,
            {OperationResponse.NO_MONEY, OperationResponse.SUCCEED},
        )

    def deposit(self, amount: float) -> OperationResponse:
        storage = self.storage
        session = self.active_session
        if storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = storage.deposit(self.login, session, amount)
        error_map = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
        }
        return self._map_response(response, error_map, {OperationResponse.SUCCEED})

    def get_balance(self) -> OperationResponse:
        storage = self.storage
        session = self.active_session
        if storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = storage.get_balance(self.login, session)
        error_map = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
            OperationResponse.INCORRECT_SESSION: (
                OperationResponse.INCORRECT_SESSION_RESPONSE
            ),
        }
        return self._map_response(response, error_map, {OperationResponse.SUCCEED})

    @staticmethod
    def _map_response(
        response: OperationResponse,
        error_map: dict[int, OperationResponse],
        body_codes: set[int],
    ) -> OperationResponse:
        mapped_error = error_map.get(response.code)
        if mapped_error is not None:
            return mapped_error
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code in body_codes:
            return Account._with_float_body(response)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    @staticmethod
    def _with_float_body(response: OperationResponse) -> OperationResponse:
        if isinstance(response.body, float):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data
