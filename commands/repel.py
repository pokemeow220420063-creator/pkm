import re
from colorama import Fore, Style
from logger import Logger
from catch_statistics import CatchStatistics

logger = Logger().get_logger()
catch_statistics = CatchStatistics()

class Repel:
    @staticmethod
    async def actions(bot, inventory):
        repel_amount = Repel.get_repel_amount(inventory)
        logger.info(f"[Repel] You have {Fore.YELLOW}{repel_amount}{Style.RESET_ALL} {Fore.GREEN}repels{Style.RESET_ALL}")

        if repel_amount >= 3:
            await bot.write(";repel all")

            message = await bot.wait_for_next_message_from_user("PokéMeow")
            if not message:
                return

            encounter = Repel.extract_encounter(message.content)
            logger.info(f"[Repel] Use {Fore.YELLOW}{repel_amount}{Style.RESET_ALL} {Fore.GREEN}repels for {Fore.YELLOW}{encounter}{Style.RESET_ALL} {Fore.GREEN}encounters{Style.RESET_ALL}")

            catch_statistics.add_repel_used(repel_amount)

    @staticmethod
    def get_repel_amount(inventory) -> int:
        if not inventory:
            return 0
        return next((item['count'] for item in inventory if item['name'] == 'repels'), 0)

    @staticmethod
    def extract_encounter(content):
        if not content:
            return 0

        match = re.search(r"\*\*(\d+)\*\*\s*encounters", content)
        if match:
            return int(match.group(1))

        return 0