import re
from colorama import Fore, Style
from logger import Logger
from settings import Settings
from catch_statistics import CatchStatistics
from validators.action import Action
from validators.response_validator import evaluate_response
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.handlers.action_handler import ActionHandler

logger = Logger().get_logger()
settings = Settings()
catch_statistics = CatchStatistics()

rarity_color_mapping = settings.rarity_color_mapping

class Release(ActionHandler):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
        self.logger = logger

    @handle_exceptions()
    async def start(self, command: str):
        self.command = command
        self.logger.info("[Release] Release duplicates...")

        await self.bot.write(command)

        result = await self.bot.wait_for_next_message_from_user("PokéMeow")
        if not result:
            return

        action = await evaluate_response(result)

        if action is Action.SKIP:
            await interruptible_sleep(2, 3)
            return

        if action is not Action.PROCEED:
            await self.handle_action(action, result)
            return

        content = result.content or ""
        if "have any duplicate" in content.lower():
            self.logger.info("[Release] No duplicates found")
            await interruptible_sleep(2, 3)
            return

        info = self.get_release_info([result])
        if not info:
            return

        self.log_release_info(info)

    @staticmethod
    def get_release_info(dump):
        if not dump or not isinstance(dump, list):
            return {}

        msg = dump[0]
        content = getattr(msg, "content", "") or msg.get("content", "")
        if not content:
            return {}

        info = {
            "Common": 0,
            "Uncommon": 0,
            "Rare": 0,
            "Super Rare": 0,
            "Legendary": 0,
            "Shiny": 0,
            "Golden": 0,
            "TotalCoins": 0
        }

        rarity_patterns = {
            "Common": r"<:Common:[^>]+>x\*\*(\d+)\*\*",
            "Uncommon": r"<:Uncommon:[^>]+>x\*\*(\d+)\*\*",
            "Rare": r"<:Rare:[^>]+>x\*\*(\d+)\*\*",
            "Super Rare": r"<:SuperRare:[^>]+>x\*\*(\d+)\*\*",
            "Legendary": r"<:Legendary:[^>]+>x\*\*(\d+)\*\*",
            "Shiny": r"<:Shiny:[^>]+>x\*\*(\d+)\*\*",
            "Golden": r"<:Golden:[^>]+>x\*\*(\d+)\*\*",
        }

        for rarity, pattern in rarity_patterns.items():
            m = re.search(pattern, content)
            if m:
                info[rarity] = int(m.group(1))

        coin_match = re.search(r"<:PokeCoin:[^>]+>\s*\*\*([\d,]+)\*\*", content)
        if coin_match:
            info["TotalCoins"] = int(coin_match.group(1).replace(",", ""))

        return info

    def log_release_info(self, info: dict):
        parts = []

        for rarity, amount in info.items():
            if rarity == "TotalCoins":
                continue
            if amount <= 0:
                continue

            color = getattr(
                Fore,
                rarity_color_mapping.get(rarity, "WHITE"),
                Fore.WHITE
            )
            parts.append(f"{color}{rarity[0]} x{amount}{Style.RESET_ALL}")

        coins = info.get("TotalCoins", 0)

        total_released = sum(
            amount for rarity, amount in info.items()
            if rarity != "TotalCoins"
        )

        catch_statistics.add_released_pokemon(amount=total_released, coins=coins)

        if parts:
            msg = " | ".join(parts)
            self.logger.info(
                f"[Release] Success {msg} "
                f"{Fore.YELLOW}| {coins} Pokecoins{Style.RESET_ALL}"
            )
        else:
            self.logger.info("[Release] Nothing was released")

    async def skip(self):
        await interruptible_sleep(2)

    async def pause(self):
        from instances.bot_instance import bot
        bot.disable_task(bot.release_task)