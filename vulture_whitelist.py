# Vulture parses this file without importing or executing it.
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

IAuthorizationSource.ping  # Public authorization interface.
ApiClient.ping  # Implements that interface for external callers.
Client.get_account_manager  # Called by pytest tests outside src/.
