import re
from colorama import Fore, Style
from logger import Logger
from catch_statistics import CatchStatistics
from validators.action import Action
from validators.response_validator import evaluate_response
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.handlers.action_handler import ActionHandler

logger = Logger().get_logger()
catch_statistics = CatchStatistics()

class Daily(ActionHandler):
    ENABLED = True

    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    @staticmethod
    def should_run(checklist_data) -> bool:
        for item in checklist_data or []:
            name = (item.get("name", "") or "").lower()
            status = item.get("status", "")
            if "daily" in name:
                return status == "ready"
        return False

    @staticmethod
    async def actions(bot, checklist_data):
        if not Daily.ENABLED:
            return

        if Daily.should_run(checklist_data):
            daily = Daily(bot)
            await daily.start(";daily")

    @handle_exceptions()
    async def start(self, command: str):
        self.command = command
        logger.info("[Daily] Claiming daily reward...")

        await self.bot.write(command)

        message = await self.bot.wait_for_next_message_from_user("PokéMeow")
        if not message:
            return

        action = await evaluate_response(message)
        if action is Action.SKIP:
            await interruptible_sleep(2)
            return
        if action is not Action.PROCEED:
            await self.handle_action(action, message)
            return

        self._handle_result(message)

    def _handle_result(self, message):
        content = message.content or ""

        cooldown = self._parse_cooldown(content)
        if cooldown:
            logger.info(f"[Daily] Cooldown: wait {Fore.YELLOW}{cooldown}{Style.RESET_ALL}")
            return

        if not message.embeds:
            return

        info = self._parse_success_embed(message.embeds[0])
        if not info:
            return

        coins = info["Coins"]
        item = info["Item"]

        catch_statistics.add_coins(coins)
        if item:
            catch_statistics.add_item(item, 1)

        logger.info(
            f"[Daily] {Fore.GREEN}Success{Style.RESET_ALL} "
            f"{Fore.YELLOW}{coins} Pokecoins{Style.RESET_ALL} | "
            f"Streak: {info['Streak']} | Total: {info['Total']} | Vote: {info['Votes']}"
            + (f" | Item: {item}" if item else "")
        )

    @staticmethod
    def _parse_cooldown(content: str):
        if "you must wait" not in (content or "").lower():
            return None
        m = re.search(r"\*\*(.+?)\*\*\s*until your next daily", content)
        return m.group(1) if m else "Unknown"

    @staticmethod
    def _parse_success_embed(embed):
        title = embed.title or ""
        desc = embed.description or ""
        footer = embed.footer.text if embed.footer else ""

        info = {"Coins": 0, "Item": None, "Streak": 0, "Total": 0, "Votes": 0}

        m = re.search(r"\*\*(\d+)\s+daily streak\*\*", title)
        if m:
            info["Streak"] = int(m.group(1))

        m = re.search(r"\*\*(\d+)\s*PokeCoins\*\*", desc)
        if m:
            info["Coins"] = int(m.group(1))

        m = re.search(r"You claimed a\s*:(\w+):", desc)
        if m:
            info["Item"] = m.group(1)

        m = re.search(
            r"claimed\s*(\d+)\s*dailies\s*&\s*voted\s*(\d+)\s*times",
            footer,
            re.IGNORECASE,
        )
        if m:
            info["Total"] = int(m.group(1))
            info["Votes"] = int(m.group(2))

        return info

    async def skip(self):
        await interruptible_sleep(2)

    async def pause(self):
        Daily.ENABLED = False
        await interruptible_sleep(2)