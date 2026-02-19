import os
import sys
import asyncio
import httpx
from dotenv import load_dotenv
from colorama import Fore, Style
from logger import Logger

load_dotenv()
logger = Logger().get_logger()

_BASE_URL_CACHE = None

def silent_die():
    try:
        os._exit(1)
    except:
        sys.exit(1)

def _make_httpx_client(*, timeout_s: float = 10.0, proxy_url=None) -> httpx.AsyncClient:
    kwargs = {"timeout": timeout_s}
    if proxy_url:
        try:
            return httpx.AsyncClient(proxies=proxy_url, **kwargs)
        except TypeError:
            return httpx.AsyncClient(proxy=proxy_url, **kwargs)
    return httpx.AsyncClient(**kwargs)

def print_header(text):
    print(f"{Fore.CYAN}║{Fore.WHITE}{text:^58}{Fore.CYAN}║{Style.RESET_ALL}")

def print_row(label, value, color=Fore.WHITE):
    print(f"{Fore.CYAN}║ {Fore.WHITE}{label:<20} {color}{value:<36}{Fore.CYAN}║{Style.RESET_ALL}")

def print_box_top():
    print(f"{Fore.CYAN}{'╔' + '═'*58 + '╗'}{Style.RESET_ALL}")

def print_box_bottom():
    print(f"{Fore.CYAN}{'╚' + '═'*58 + '╝'}{Style.RESET_ALL}")

async def get_server_url():
    global _BASE_URL_CACHE
    if _BASE_URL_CACHE:
        return _BASE_URL_CACHE

    from helpers.proxy_manager import ProxyManager
    from helpers.server_link import get_base_url

    proxy_url = ProxyManager().get_proxy()
    _BASE_URL_CACHE = await get_base_url(proxy_url=proxy_url, timeout_s=10.0)
    return _BASE_URL_CACHE

CLIENT_VERSION = "1.03"

async def _post_json(client: httpx.AsyncClient, url: str, payload: dict) -> tuple[int, dict]:
    r = await client.post(url, json=payload)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, {}

def _print_update_required(*, session_name: str, your_ver: str, required_ver: str, msg: str | None = None):
    print_box_top()
    print_header("UPDATE REQUIRED")
    print(f"{Fore.CYAN}╠{'═'*58}╣{Style.RESET_ALL}")
    print_row("Session", session_name, Fore.YELLOW)
    print_row("Your Ver", your_ver, Fore.RED)
    print_row("Required", required_ver, Fore.YELLOW)
    print_box_bottom()
    if msg:
        print(f"{Fore.YELLOW}{msg}{Style.RESET_ALL}")

async def check_license(interactive: bool = False) -> bool:
    base = await get_server_url()
    if not base:
        logger.error("Cannot retrieve server URL")
        silent_die()
        return False

    token = (os.getenv("DISCORD_TOKEN") or "").strip()
    if len(token) < 10:
        logger.error("Error: DISCORD_TOKEN is missing or invalid in .env")
        silent_die()
        return False

    session_name = os.getenv("SESSION_NAME", "Unknown")

    from helpers.proxy_manager import ProxyManager
    from helpers.server_link import join

    proxy_url = ProxyManager().get_proxy()
    client = _make_httpx_client(timeout_s=10.0, proxy_url=proxy_url)

    try:
        status, vj = await _post_json(
            client,
            join(base, "/api/check_version"),
            {"token": token, "session_name": session_name, "version": CLIENT_VERSION},
        )
        if status != 200:
            silent_die()
            return False

        if vj.get("ok") is False:
            if interactive:
                _print_update_required(
                    session_name=session_name,
                    your_ver=CLIENT_VERSION,
                    required_ver=vj.get("required_version", "Unknown"),
                    msg=vj.get("msg") or "Please update client",
                )
            silent_die()
            return False

        resp = await client.post(join(base, "/verify"), json={"token": token, "session_name": session_name})
        if resp.status_code != 200:
            logger.error(f"Server error: {resp.status_code}")
            silent_die()
            return False

        data = resp.json()
        status = (data.get("status") or "").lower().strip()

        if data.get("is_valid") is True:
            if interactive:
                print_box_top()
                print_header("LICENSE ACTIVE")
                print(f"{Fore.CYAN}╠{'═'*58}╣{Style.RESET_ALL}")
                print_row("Session", session_name, Fore.YELLOW)
                print_row("Expires", data.get("expiry", "Unknown"), Fore.GREEN)
                print_row("Status", "Active", Fore.GREEN)
                print(f"{Fore.CYAN}╠{'═'*58}╣{Style.RESET_ALL}")
                print_row("Predicts", f"{data.get('predict_used', 0)} / {data.get('predict_count', 0)}", Fore.LIGHTBLUE_EX)
                print_box_bottom()
                print()
            return True

        pending_mode = (status == "pending")
        if pending_mode:
            if not interactive:
                silent_die()
                return False
            print_box_top()
            print_header("LICENSE PENDING")
            print(f"{Fore.CYAN}╠{'═'*58}╣{Style.RESET_ALL}")
            print_row("Session", session_name, Fore.YELLOW)
            print_row("Status", "PENDING APPROVAL", Fore.YELLOW)
            print_box_bottom()
            print(f"{Fore.YELLOW}Your license request is pending. Ask admin to activate, or redeem a key if you have one.{Style.RESET_ALL}")

        if not interactive:
            print("License expired.")
            silent_die()
            return False

        if not pending_mode:
            print_box_top()
            print_header("LICENSE EXPIRED / INVALID")
            print(f"{Fore.CYAN}╠{'═'*58}╣{Style.RESET_ALL}")
            print_row("Session", session_name, Fore.YELLOW)
            print_row("Status", (data.get("msg", "UNKNOWN") or "UNKNOWN").upper(), Fore.RED)
            print_box_bottom()
            print(f"{Fore.YELLOW}Your license is not active or has expired.{Style.RESET_ALL}")

        while True:
            print(f"\n{Fore.GREEN}Enter your key to activate:{Style.RESET_ALL}")
            key_input = input("> ").strip()

            if not key_input:
                retry = await client.post(join(base, "/verify"), json={"token": token, "session_name": session_name})
                if retry.status_code == 200:
                    retry_data = retry.json()
                    if retry_data.get("is_valid") is True:
                        print_box_top()
                        print_header("ACTIVATION DETECTED")
                        print(f"{Fore.CYAN}╠{'═'*58}╣{Style.RESET_ALL}")
                        print_row("Expires", retry_data.get("expiry"), Fore.GREEN)
                        print_row("Predicts", str(retry_data.get("predict_count", 0)), Fore.LIGHTBLUE_EX)
                        print_box_bottom()
                        print("\n")
                        return True
                continue

            redeem = await client.post(join(base, "/redeem"), json={"token": token, "key": key_input, "session_name": session_name})
            r_data = redeem.json()

            if r_data.get("success") is True:
                print_box_top()
                print_header("ACTIVATION SUCCESSFUL")
                print(f"{Fore.CYAN}╠{'═'*58}╣{Style.RESET_ALL}")

                added_mins = r_data.get("added_minutes", 0)
                if added_mins:
                    if added_mins >= 1440:
                        print_row("Added Time", f"{round(added_mins/1440, 2)} days", Fore.GREEN)
                    else:
                        print_row("Added Time", f"{added_mins} minutes", Fore.GREEN)
                    print_row("New Expiry", r_data.get("expiry"), Fore.GREEN)

                added_predicts = r_data.get("added_predicts", 0)
                if added_predicts:
                    print_row("Added Predicts", str(added_predicts), Fore.GREEN)
                    print_row("Total Predicts", str(r_data.get("total_predicts", 0)), Fore.LIGHTBLUE_EX)

                print_box_bottom()
                print("\n")
                return True

            logger.error(f"Failed: {r_data.get('msg')}")

    except Exception as e:
        if interactive:
            logger.error(f"Unexpected error: {e}")
        silent_die()
        return False
    finally:
        try:
            await client.aclose()
        except Exception:
            pass

    return False

async def verify_license_async():
    await check_license(interactive=False)

if __name__ == "__main__":
    try:
        asyncio.run(check_license(interactive=True))
    except KeyboardInterrupt:
        print("\nCancelled by user")