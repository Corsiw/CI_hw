"""Vulture whitelist for the public client API.

Vulture works with static attribute usage.  These names are part of the public
surface consumed by tests, by library users, or by the Java server protocol,
so their usage is not visible inside ``src/`` alone.
"""

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.Client import Client

# The high-level entry point is imported by applications and by tests.
Client

# Predefined responses are public constants.  Several of them are also used by
# Account, but vulture does not count cross-module attribute reads reliably.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.NOT_LOGGED_RESPONSE
OperationResponse.INCORRECT_SESSION_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE
OperationResponse.ALREADY_INITIATED_RESPONSE
OperationResponse.NULL_ARGUMENT_EXCEPTION
OperationResponse.CONNECTION_ERROR_RESPONSE
