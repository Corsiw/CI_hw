import base64
import json
from io import BytesIO
from typing import Any, ClassVar

from javaobj import load


class OperationResponse:
    """Result of an operation executed by the client or the bank server."""

    # Operation result codes.
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    # Predefined responses are assigned after the class definition.
    ACCOUNT_MANAGER_RESPONSE: ClassVar["OperationResponse"]
    NO_USER_INCORRECT_PASSWORD_RESPONSE: ClassVar["OperationResponse"]
    UNDEFINED_ERROR_RESPONSE: ClassVar["OperationResponse"]
    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    SUCCEED_RESPONSE: ClassVar["OperationResponse"]
    NO_MONEY_RESPONSE: ClassVar["OperationResponse"]
    ENCODING_ERROR_RESPONSE: ClassVar["OperationResponse"]
    ALREADY_INITIATED_RESPONSE: ClassVar["OperationResponse"]
    NULL_ARGUMENT_EXCEPTION: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: Any = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        return f"{self.code}|2|{self._response_to_string(self.body)}"

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        parts = string.split("|", 2)
        if len(parts) == 1:
            return cls._from_plain_code(parts[0], string)

        try:
            code = int(parts[0])
            mode = int(parts[1])
        except ValueError:
            return OperationResponse(cls.UNDEFINED_ERROR, string)

        if mode == 1:
            return OperationResponse(code, parts[2])
        if mode == 2:
            return cls._from_serialized_body(code, parts[2], string)
        if mode == 3:
            return OperationResponse(code, cls.from_string(parts[2]))
        return OperationResponse(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _from_plain_code(cls, code_text: str, original: str) -> "OperationResponse":
        try:
            code = int(code_text)
        except ValueError:
            return OperationResponse(cls.UNDEFINED_ERROR, original)
        if code < 0:
            return OperationResponse(cls.UNDEFINED_ERROR, original)
        return OperationResponse(code)

    @classmethod
    def _from_serialized_body(
        cls, code: int, payload: str, original: str
    ) -> "OperationResponse":
        try:
            body = cls._response_from_string(payload)
        except RuntimeError:
            return OperationResponse(cls.UNDEFINED_ERROR, original)
        return OperationResponse(code, body)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message

    @staticmethod
    def _response_to_string(obj: Any) -> str:
        try:
            serialized = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"Serialization error: {exc}") from exc
        return base64.b64encode(serialized).decode("utf-8")

    @staticmethod
    def _response_from_string(string: str) -> Any:
        try:
            data = base64.b64decode(string.encode("ascii"), validate=True)
        except ValueError as exc:
            raise RuntimeError(f"Deserialization error: {exc}") from exc

        try:
            return load(BytesIO(data)).value
        except Exception as exc:  # javaobj raises different exception types
            try:
                return json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as json_error:
                raise RuntimeError(
                    f"Deserialization error: {exc}; JSON fallback failed: {json_error}"
                ) from json_error


# Static instances are initialized after the class definition on purpose.
OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(OperationResponse.NO_MONEY)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
