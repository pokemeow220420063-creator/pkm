import re
from colorama import Fore, Style
from logger import Logger
from catch_statistics import CatchStatistics

logger = Logger().get_logger()
catch_statistics = CatchStatistics()

class Grazz:
    @staticmethod
    async def actions(bot, inventory):
        grazz_amount = Grazz.get_grazz_amount(inventory)
        logger.info(f"[Grazz] You have {Fore.YELLOW}{grazz_amount}{Style.RESET_ALL} {Fore.GREEN}grazz berries{Style.RESET_ALL}")

        if grazz_amount >= 3:
            await bot.write(";grazz all")

            message = await bot.wait_for_next_message_from_user("PokéMeow")

            if not message:
                return

            encounter = Grazz.extract_encounter(message.content)
            logger.info(f"[Grazz] Use {Fore.YELLOW}{grazz_amount}{Style.RESET_ALL} {Fore.GREEN}grazz berries for {Fore.YELLOW}{encounter}{Style.RESET_ALL} {Fore.GREEN}encounters{Style.RESET_ALL}")

            catch_statistics.add_grazz_used(grazz_amount)

    @staticmethod
    def get_grazz_amount(inventory) -> int:
        if not inventory:
            return 0
        return next((item['count'] for item in inventory if item['name'] == 'grazz berries'), 0)

    @staticmethod
    def extract_encounter(content):
        if not content:
            return 0

        match = re.search(r"\*\*(\d+)\*\*\s*encounters", content)
        if match:
            return int(match.group(1))

        return 0