from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


class Client:
    """High-level client that turns operation responses into results/exceptions."""

    _REGISTER_RAISE_CODES = frozenset(
        {
            OperationResponse.NULL_ARGUMENT,
            OperationResponse.ALREADY_INITIATED,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.CONNECTION_ERROR,
        }
    )
    _LOGIN_RAISE_CODES = frozenset(
        {
            OperationResponse.NULL_ARGUMENT,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.ALREADY_LOGGED,
            OperationResponse.NO_USER_INCORRECT_PASSWORD,
        }
    )
    _LOGOUT_RAISE_CODES = frozenset(
        {
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NULL_ARGUMENT,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
            OperationResponse.CONNECTION_ERROR,
        }
    )

    def __init__(
        self,
        auth_source: IAuthorizationSource | str,
        data_source: IAccountDataSource | None,
    ) -> None:
        if isinstance(auth_source, str):
            if data_source is not None:
                raise ValueError("URL client must not receive a data source")
            api_client = ApiClient(auth_source)
            self.account_manager = AccountManager(api_client, api_client)
        else:
            if data_source is None:
                raise ValueError("A data source is required")
            self.account_manager = AccountManager(auth_source, data_source)

    def register(self, login: str, password: str) -> Account | None:
        start = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            self._raise_new_exceptions(start, self._REGISTER_RAISE_CODES)
        return account

    def login(self, login: str, password: str) -> Account | None:
        start = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            self._raise_new_exceptions(start, self._LOGIN_RAISE_CODES)
        return account

    def logout(self, account: Account) -> bool:
        start = len(self.account_manager.get_exceptions())
        result = self.account_manager.logout(account)
        if not result:
            self._raise_new_exceptions(start, self._LOGOUT_RAISE_CODES)
        return result

    def _raise_new_exceptions(self, start: int, raise_codes: frozenset[int]) -> None:
        for operation_exception in self.account_manager.get_exceptions()[start:]:
            if operation_exception.response.code in raise_codes:
                raise operation_exception
            print(operation_exception)

    @staticmethod
    def get_balance(account: Account) -> float:
        response = account.get_balance()
        if response.code == OperationResponse.SUCCEED:
            if isinstance(response.body, float):
                return response.body
            raise OperationException(
                OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
            )
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        response = account.withdraw(amount)
        if response.code == OperationResponse.SUCCEED:
            if isinstance(response.body, float):
                return response.body
            raise OperationException(
                OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
            )
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        response = account.deposit(amount)
        if response.code == OperationResponse.SUCCEED:
            if isinstance(response.body, float):
                return response.body
            raise OperationException(
                OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
            )
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)
