import re
from dataclasses import dataclass
from enum import Enum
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

class CatchBotState(str, Enum):
    RETURNED = "returned"
    STARTED = "started"
    NO_MONEY = "no_money"
    ALREADY_RUNNING = "already_running"
    UNKNOWN = "unknown"

@dataclass
class CatchBotStartedInfo:
    pokemon_count: str = "?"
    time_text: str = "?"

class CatchBot(ActionHandler):

    ENABLED = True

    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    @staticmethod
    def should_run(checklist_data) -> bool:
        for item in checklist_data or []:
            name = (item.get("name", "") or "").lower()
            status = item.get("status", "")
            if "catch" in name and "bot" in name:

                return status in ["ready", "done"]
        return False

    @staticmethod
    async def actions(bot, checklist_data):
        if not CatchBot.ENABLED:
            return

        if CatchBot.should_run(checklist_data):
            cb = CatchBot(bot)
            await cb.start(";cb run")

    @handle_exceptions()
    async def start(self, command: str):
        self.command = command
        logger.info("[CatchBot] Running catchbot command...")

        for _ in range(3):
            await self.bot.write(command)

            message = await self.bot.wait_for_next_message_from_user("PokéMeow", timeout=20)
            if not message:
                return

            action = await evaluate_response(message)
            if action is Action.SKIP:
                await interruptible_sleep(2)
                return
            if action is not Action.PROCEED:
                await self.handle_action(action, message)
                return

            state = self._classify_message(message)

            if state is CatchBotState.RETURNED:
                await self._process_returned_embed(message)
                await interruptible_sleep(3, 5)

                continue

            if state is CatchBotState.STARTED:
                info = self._parse_started_info(message.content or "")
                logger.info(
                    f"[CatchBot] Catch bot started: will return {info.pokemon_count} Pokémon in {info.time_text}."
                )
                return

            if state is CatchBotState.NO_MONEY:
                logger.info("[CatchBot] Not enough Pokecoins to run catch bot")
                return

            if state is CatchBotState.ALREADY_RUNNING:
                logger.info("[CatchBot] Catch bot is already running")
                return

            logger.info("[CatchBot] Unrecognized response")
            return

    @staticmethod
    def _classify_message(message) -> CatchBotState:
        text = (message.content or "").lower()
        if "i have returned" in text:
            return CatchBotState.RETURNED
        if "spent" in text:
            return CatchBotState.STARTED
        if "don't have enough money" in text:
            return CatchBotState.NO_MONEY
        if "catch bot is already running" in text:
            return CatchBotState.ALREADY_RUNNING
        return CatchBotState.UNKNOWN

    @staticmethod
    def _parse_started_info(content: str) -> CatchBotStartedInfo:
        m_pokemon = re.search(r"with\s*\*\*(\d+) Pokemon\*\*", content or "")
        m_time = re.search(r"in\s*\*\*(.+?)\*\*", content or "")
        return CatchBotStartedInfo(
            pokemon_count=m_pokemon.group(1) if m_pokemon else "?",
            time_text=m_time.group(1) if m_time else "?",
        )

    async def _process_returned_embed(self, message):
        if not message.embeds:
            return

        embed = message.embeds[0]
        desc = embed.description or ""

        rarity_patterns = {
            "Common": r"<:Common:[^>]+>`x(\d+)`",
            "Uncommon": r"<:Uncommon:[^>]+>`x(\d+)`",
            "Rare": r"<:Rare:[^>]+>`x(\d+)`",
            "Super Rare": r"<:SuperRare:[^>]+>`x(\d+)`",
            "Legendary": r"<:Legendary:[^>]+>`x(\d+)`",
            "Shiny": r"<:Shiny:[^>]+>`x(\d+)`",
        }

        info = {}
        for rarity, pattern in rarity_patterns.items():
            m = re.search(pattern, desc)
            info[rarity] = int(m.group(1)) if m else 0

        for rarity, amount in info.items():
            catch_statistics.add_catchbot_pokemon(rarity, amount)

        abbr = {
            "Common": "C",
            "Uncommon": "U",
            "Rare": "R",
            "Super Rare": "SR",
            "Legendary": "L",
            "Shiny": "S",
        }

        parts = []
        for rarity, amount in info.items():
            if amount <= 0:
                continue
            color = getattr(Fore, rarity_color_mapping.get(rarity, "WHITE"), Fore.WHITE)
            parts.append(f"{color}{abbr.get(rarity, rarity[0])} x{amount}{Style.RESET_ALL}")

        logger.info(f"[CatchBot] {' | '.join(parts) if parts else 'No Pokémon returned'}")

    async def skip(self):
        await interruptible_sleep(2)

    async def pause(self):
        CatchBot.ENABLED = False
        await interruptible_sleep(2)