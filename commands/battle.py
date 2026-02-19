import re
from logger import Logger
from settings import Settings
from catch_statistics import CatchStatistics
from validators.action import Action
from validators.response_validator import evaluate_response
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.handlers.action_handler import ActionHandler
from colorama import Fore, Style

logger = Logger().get_logger()
settings = Settings()
catch_statistics = CatchStatistics()

class Battle(ActionHandler):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
        self.logger = logger

    @handle_exceptions()
    async def start(self, command: str):
        self.command = command
        await self.bot.write(command)

        current = await self.bot.wait_for_next_message_from_user("PokéMeow", timeout=15)
        if not current:
            self.logger.info("⚔️ Battle lost!")
            await interruptible_sleep(6)
            return

        action = await evaluate_response(current)
        if action is Action.SKIP:
            await interruptible_sleep(2)
            return
        if action is not Action.PROCEED:
            await self.handle_action(action, current)
            return

        current = await self.bot.wait_for_next_message_from_user("PokéMeow", timeout=15)
        if not current:
            return

        while True:
            if self._is_battle_over(current):
                await self._process_battle_result(current)
                return

            has_button = await self.bot.click_button_id(current, "1")
            if not has_button:
                await self.bot.click_button_id(current, "ff")
                await interruptible_sleep(1)
                await self.bot.click_button_id(current, "ff")
                self.logger.info(f"{Fore.RED}You lost the battle{Style.RESET_ALL}")
                return

            current = await self.bot.wait_for_next_message_from_user("PokéMeow", timeout=20)
            if not current:
                return

    def _is_battle_over(self, message):
        if not message:
            return False
        content = (message.content or "").lower()
        if "won the battle" in content:
            return True
        for embed in message.embeds:
            desc = (embed.description or "").lower()
            title = (embed.title or "").lower()
            if "won the battle" in desc or "won the battle" in title:
                return True
        return False

    async def _process_battle_result(self, message):
        content = message.content or ""
        coins = 0
        m = re.search(r"([\d,]+)\s*PokeCoins", content)
        if m:
            coins = int(m.group(1).replace(",", ""))

        if "won the battle" in content or any("won the battle" in (e.description or "") for e in message.embeds):
            if coins:
                catch_statistics.add_battles_won(coins)
                self.logger.info(f"You won the battle with {Fore.YELLOW}{coins} Pokecoins{Style.RESET_ALL}")
            else:
                self.logger.info(f"{Fore.RED}You lost the battle{Style.RESET_ALL}")
        else:
            self.logger.info(f"{Fore.RED}You lost the battle{Style.RESET_ALL}")

    async def skip(self):
        await interruptible_sleep(2)

    async def pause(self):
        from instances.bot_instance import bot
        bot.disable_task(bot.battle_task)
        self.logger.warning("[Battle] Action Battle is disabled")