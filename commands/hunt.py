import re
from colorama import Fore, Style
from logger import Logger
from settings import Settings
from validators.action import Action
from validators.response_validator import evaluate_response
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.handlers.action_handler import ActionHandler

logger = Logger().get_logger()
settings = Settings()
rarity_color_mapping = settings.rarity_color_mapping

class Hunt(ActionHandler):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    @staticmethod
    def should_run(checklist_data) -> bool:
        for item in checklist_data or []:
            name = (item.get("name", "") or "").lower()
            status = item.get("status", "")
            if "hunt" in name:
                return status == "ready"
        return False

    @staticmethod
    async def actions(bot, checklist_data):
        if Hunt.should_run(checklist_data):
            hunt = Hunt(bot)
            await hunt.start(";h")

    @handle_exceptions()
    async def start(self, command: str):
        self.command = command
        logger.info("[Hunt] Hunting...")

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

        parsed = self._parse_result(message)
        if parsed:
            rarity, name = parsed
            color = getattr(Fore, rarity_color_mapping.get(rarity, "WHITE"), Fore.WHITE)
            logger.info(f"[Hunt] Your hunt today is {color}{rarity} {name}{Style.RESET_ALL}")
        else:
            logger.info("[Hunt] Could not parse result")

    @staticmethod
    def _parse_result(message):
        content = message.content or ""
        m = re.search(r"<:(\w+):\d+>.*?\*\*([^*]+)\*\*", content)
        if not m:
            return None
        return m.group(1), m.group(2)

    async def skip(self):
        await interruptible_sleep(2)

    async def pause(self):
        pass