import threading
from collections import deque
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    """Coordinates local account cache with authentication and data sources."""

    _REGISTER_ERRORS = frozenset(
        {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.INCORRECT_RESPONSE,
            OperationResponse.ALREADY_LOGGED,
        }
    )
    _LOGIN_ERRORS = frozenset(
        {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NO_USER_INCORRECT_PASSWORD,
            OperationResponse.INCORRECT_RESPONSE,
            OperationResponse.ALREADY_LOGGED,
        }
    )
    _REGISTER_CALL_ERRORS = frozenset(
        {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.ALREADY_INITIATED,
        }
    )
    _LOGIN_CALL_ERRORS = frozenset(
        {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NO_USER_INCORRECT_PASSWORD,
            OperationResponse.ALREADY_LOGGED,
        }
    )
    _LOGOUT_RESPONSES = frozenset(
        {
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
            OperationResponse.INCORRECT_RESPONSE,
        }
    )

    def __init__(
        self,
        serv: IAuthorizationSource,
        server_accounts_data: IAccountDataSource,
    ) -> None:
        self.server_auth_data: Optional[IAuthorizationSource] = None
        self.server_accounts_data: Optional[IAccountDataSource] = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = threading.Lock()
        self.exceptions_lock = threading.Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str) -> str:
        return f"encoded_{password}" if password else ""

    def init(
        self,
        auth_source: IAuthorizationSource,
        data_source: IAccountDataSource,
    ) -> None:
        if self.server_auth_data is not None or self.server_accounts_data is not None:
            raise OperationException(
                OperationResponse(code=OperationResponse.ALREADY_INITIATED)
            )
        if not auth_source or not data_source:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return None

        with self.accounts_lock:
            if login in self.active_accounts:
                self.register_exception(
                    OperationException(
                        OperationResponse(code=OperationResponse.ALREADY_INITIATED)
                    )
                )
                return None

            hashed = self.get_encoded_password(password)
            response = self.call_register(login, hashed)
            account = response.body
            if response.code == OperationResponse.SUCCEED and isinstance(
                account, Account
            ):
                self.active_accounts[login] = account
                return account
            self._record_auth_exception(response, self._REGISTER_ERRORS)
            return None

    def login(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                self.register_exception(
                    OperationException(
                        OperationResponse(
                            code=OperationResponse.ALREADY_LOGGED,
                            body=active_account.get_active_session(),
                        )
                    )
                )
                return None

            hashed = self.get_encoded_password(password)
            response = self.call_login(login, hashed)
            account = response.body
            if response.code == OperationResponse.SUCCEED and isinstance(
                account, Account
            ):
                self.active_accounts[login] = account
                return account
            self._record_auth_exception(response, self._LOGIN_ERRORS)
            return None

    def call_register(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse(OperationResponse.CONNECTION_ERROR)
        response = auth_source.register(login, password)
        if response.code == OperationResponse.SUCCEED:
            return self._account_from_response(login, response)
        return self._map_call_response(response, self._REGISTER_CALL_ERRORS)

    def call_login(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse(OperationResponse.CONNECTION_ERROR)
        response = auth_source.login(login, password)
        if response.code == OperationResponse.SUCCEED:
            return self._account_from_response(login, response)
        return self._map_call_response(response, self._LOGIN_CALL_ERRORS)

    def call_logout(self, account: Account) -> OperationResponse:
        auth_source = self.server_auth_data
        session = account.get_active_session()
        if auth_source is None:
            return OperationResponse(OperationResponse.CONNECTION_ERROR)
        if session is None:
            return OperationResponse(OperationResponse.NOT_LOGGED)
        response = auth_source.logout(account.get_login(), session)
        return self._map_call_response(response, self._LOGOUT_RESPONSES)

    def logout(self, account: Account) -> bool:
        if account is None or not account.get_login():
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return False

        login = account.get_login()
        if login not in self.active_accounts:
            self.register_exception(
                OperationException(OperationResponse(code=OperationResponse.NOT_LOGGED))
            )
            return False

        response = self.call_logout(account)
        if response.code == OperationResponse.SUCCEED:
            del self.active_accounts[login]
            return True
        self._record_auth_exception(response, self._LOGOUT_RESPONSES)
        return False

    def _account_from_response(
        self, login: str, response: OperationResponse
    ) -> OperationResponse:
        session = response.body
        data_source = self.server_accounts_data
        if (
            data_source is None
            or not isinstance(session, int)
            or isinstance(session, bool)
        ):
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = session
        account.init_data_storage(data_source)
        return OperationResponse(OperationResponse.SUCCEED, account)

    @staticmethod
    def _map_call_response(
        response: OperationResponse, allowed_codes: frozenset[int]
    ) -> OperationResponse:
        if response.code in allowed_codes:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def _record_auth_exception(
        self, response: OperationResponse, allowed_codes: frozenset[int]
    ) -> None:
        if response.code in allowed_codes:
            exception_response = response
        else:
            exception_response = OperationResponse(
                OperationResponse.INCORRECT_RESPONSE, response
            )
        self.register_exception(OperationException(exception_response))

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
