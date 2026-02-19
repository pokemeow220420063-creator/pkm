import os
import json
import requests
from logger import Logger
from colorama import Fore, Style

logger = Logger().get_logger()

class ProxyManager:
    _instance = None
    _proxy_url = None
    _checked = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ProxyManager, cls).__new__(cls)
        return cls._instance

    def get_proxy(self):

        if self._checked:
            return self._proxy_url

        self._checked = True
        proxy_id = os.getenv("PROXY_ID")

        if not proxy_id:
            return None

        try:
            with open("proxies.json", "r") as f:
                proxies = json.load(f)
        except Exception as e:
            logger.error(f"[Proxy] Failed to load proxies.json: {e}")
            return None

        proxy_url = proxies.get(proxy_id)
        if not proxy_url:
            logger.warning(f"[Proxy] PROXY_ID '{proxy_id}' not found in proxies.json. Using Local Network.")
            return None

        logger.info(f"[Proxy] Checking proxy connection for ID: {proxy_id}...")
        try:
            response = requests.get(
                "https://discord.com",
                proxies={"https": proxy_url, "http": proxy_url},
                timeout=10
            )
            if response.status_code == 200:
                logger.info(f"{Fore.GREEN}[Proxy] Proxy is LIVE! Using proxy for connection.{Style.RESET_ALL}")
                self._proxy_url = proxy_url
                return proxy_url
            else:
                logger.warning(f"{Fore.RED}[Proxy] Proxy returned status {response.status_code}. Falling back to Local Network.{Style.RESET_ALL}")
                return None
        except Exception as e:
            logger.error(f"{Fore.RED}[Proxy] Proxy is DEAD! ({e}). Falling back to Local Network.{Style.RESET_ALL}")
            return None