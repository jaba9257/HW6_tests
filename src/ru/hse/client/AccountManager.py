from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse

_CONNECTION_ERRORS = (
    OperationResponse.CONNECTION_ERROR,
    OperationResponse.UNDEFINED_ERROR,
)
_REGISTER_ERRORS = (
    *_CONNECTION_ERRORS,
    OperationResponse.INCORRECT_RESPONSE,
    OperationResponse.ALREADY_LOGGED,
)
_LOGIN_ERRORS = (*_REGISTER_ERRORS, OperationResponse.NO_USER_INCORRECT_PASSWORD)
_LOGOUT_ERRORS = (
    *_CONNECTION_ERRORS,
    OperationResponse.NOT_LOGGED,
    OperationResponse.INCORRECT_SESSION,
    OperationResponse.INCORRECT_RESPONSE,
)


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ):
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data or self.server_accounts_data:
            raise OperationException(
                OperationResponse(OperationResponse.ALREADY_INITIATED)
            )
        if not auth_source or not data_source:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password or "")
        if not login or not encoded:
            self.register_exception(
                OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
            )
            return None

        with self.accounts_lock:
            if login in self.active_accounts:
                self.register_exception(
                    OperationException(
                        OperationResponse(OperationResponse.ALREADY_INITIATED)
                    )
                )
                return None
            return self._complete_authentication(
                login, self.call_register(login, encoded), _REGISTER_ERRORS
            )

    def login(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password or "")
        if not login or not encoded:
            self.register_exception(
                OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
            )
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                self.register_exception(
                    OperationException(
                        OperationResponse(
                            OperationResponse.ALREADY_LOGGED,
                            active_account.active_session,
                        )
                    )
                )
                return None
            return self._complete_authentication(
                login, self.call_login(login, encoded), _LOGIN_ERRORS
            )

    def _complete_authentication(
        self, login: str, response: OperationResponse, expected_errors: tuple[int, ...]
    ) -> Account | None:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, Account
        ):
            self.active_accounts[login] = response.body
            return response.body
        if response.code not in expected_errors:
            response = OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        self.register_exception(OperationException(response))
        return None

    def call_register(self, login: str, password: str) -> OperationResponse:
        auth = self.server_auth_data
        if auth is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE

        response = auth.register(login, password)
        return self._session_response(
            login,
            response,
            (*_CONNECTION_ERRORS, OperationResponse.ALREADY_INITIATED),
        )

    def call_login(self, login: str, password: str) -> OperationResponse:
        auth = self.server_auth_data
        if auth is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE

        return self._session_response(
            login,
            auth.login(login, password),
            (
                *_CONNECTION_ERRORS,
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
                OperationResponse.ALREADY_LOGGED,
            ),
        )

    def _session_response(
        self, login: str, response: OperationResponse, expected_errors: tuple[int, ...]
    ) -> OperationResponse:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, int
        ):
            account = Account(login)
            account.active_session = response.body
            account.init_data_storage(self.server_accounts_data)
            return OperationResponse(OperationResponse.SUCCEED, account)
        if response.code in expected_errors:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        auth = self.server_auth_data
        if auth is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE

        response = auth.logout(account.get_login(), session)
        if (
            response.code == OperationResponse.SUCCEED
            or response.code in _LOGOUT_ERRORS
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Account | None) -> bool:
        if not account or not account.get_login():
            self.register_exception(
                OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
            )
            return False
        with self.accounts_lock:
            return self._logout_active_account(account.get_login())

    def _logout_active_account(self, login: str) -> bool:
        active_account = self.active_accounts.get(login)
        if active_account is None:
            self.register_exception(
                OperationException(OperationResponse(OperationResponse.NOT_LOGGED))
            )
            return False
        response = self.call_logout(active_account)
        if response.code == OperationResponse.SUCCEED:
            del self.active_accounts[login]
            return True
        self.register_exception(OperationException(response))
        return False

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
