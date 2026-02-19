import os
import re
from logger import Logger
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.daily import Daily
from commands.catchbot import CatchBot
from commands.swap import Swap
from commands.hunt import Hunt

logger = Logger().get_logger()

ENABLE_AUTO_DAILY = os.getenv('ENABLE_AUTO_DAILY') == 'True'
ENABLE_AUTO_CATCHBOT = os.getenv('ENABLE_AUTO_CATCHBOT') == 'True'
ENABLE_AUTO_SWAP = os.getenv('ENABLE_AUTO_SWAP') == 'True'
ENABLE_AUTO_HUNT = os.getenv('ENABLE_AUTO_HUNT') == 'True'

class Checklist:
    def __init__(self, bot):
        self.bot = bot

    @handle_exceptions()
    async def check_checklist(self):

        logger.info("[Checklist] Checking Checklist...")

        await self.bot.write(";cl")
        checklist_msg = await self.bot.wait_for_next_message_from_user("PokéMeow")
        if not checklist_msg:
            return None

        checklist_data = self._parse_checklist_message(checklist_msg)

        await self._execute_automated_actions(checklist_data)

        return checklist_data

    async def _execute_automated_actions(self, checklist_data):

        if ENABLE_AUTO_DAILY:
            await interruptible_sleep(3, 4)
            await Daily.actions(self.bot, checklist_data)

        if ENABLE_AUTO_CATCHBOT:
            await interruptible_sleep(3, 4)
            await CatchBot.actions(self.bot, checklist_data)

        if ENABLE_AUTO_SWAP:
            await interruptible_sleep(3, 4)
            await Swap.actions(self.bot, checklist_data)

        if ENABLE_AUTO_HUNT:
            await interruptible_sleep(3, 4)
            await Hunt.actions(self.bot, checklist_data)

    def _parse_checklist_message(self, message):

        if not message or not message.embeds:
            return []

        tasks_list = []
        embed = message.embeds[0]

        content_lines = []
        if embed.description:
            content_lines.extend(embed.description.split('\n'))

        for field in embed.fields:
            if field.value:
                content_lines.extend(field.value.split('\n'))

        for line in content_lines:
            line = (line or "").strip()
            if not line:
                continue

            status = self._parse_line_status(line)
            name_clean = self._clean_task_name(line)

            if name_clean:
                tasks_list.append({
                    "name": name_clean,
                    "status": status,
                    "original": line,
                })

        return tasks_list

    @staticmethod
    def _parse_line_status(line: str) -> str:
        if ":white_check_mark:" in line:
            return "done"
        if ":hourglass_flowing_sand:" in line:
            return "wait"
        return "ready"

    @staticmethod
    def _clean_task_name(line: str) -> str:
        s = line
        s = s.replace(":white_check_mark:", "").replace(":hourglass_flowing_sand:", "")
        s = re.sub(r"<a?:(\w+):\d+>", "", s)
        s = s.replace("*", "").replace("_", "").replace("`", "")
        return s.strip()