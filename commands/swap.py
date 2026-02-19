import re
from logger import Logger
from validators.action import Action
from validators.response_validator import evaluate_response
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.handlers.action_handler import ActionHandler

logger = Logger().get_logger()

class Swap(ActionHandler):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    @staticmethod
    def should_run(checklist_data) -> bool:
        for item in checklist_data or []:
            name = (item.get("name", "") or "").lower()
            status = item.get("status", "")
            if "swap" in name:
                return status == "ready"
        return False

    @staticmethod
    async def actions(bot, checklist_data):
        if Swap.should_run(checklist_data):
            swap = Swap(bot)
            await swap.start(";sw")

    @handle_exceptions()
    async def start(self, command: str):
        self.command = command
        logger.info("[Swap] Swapping...")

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

        tokens = self._parse_tokens(message)
        if tokens is not None:
            logger.info(f"[Swap] You received your daily token: {tokens} Swap Tokens")
        else:
            logger.info("[Swap] Could not find token count")

    @staticmethod
    def _parse_tokens(message):
        if not message.embeds:
            return None

        embed = message.embeds[0]
        description = embed.description or ""

        m = re.search(r":tickets: Free swap tokens:\s*(\d+)", description)
        return int(m.group(1)) if m else None

    async def skip(self):
        await interruptible_sleep(2)

    async def pause(self):
        pass