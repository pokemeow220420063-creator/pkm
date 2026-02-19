import re
from colorama import Fore, Style
from logger import Logger
from catch_statistics import CatchStatistics

logger = Logger().get_logger()
catch_statistics = CatchStatistics()

class Lootbox:
    @staticmethod
    async def actions(bot, inventory):
        lb_amount = Lootbox._get_lootbox_amount(inventory)
        logger.info(
            f"[Lootbox] You have {Fore.YELLOW}{lb_amount}{Style.RESET_ALL} "
            f"{Fore.GREEN}lootbox{'es' if lb_amount != 1 else ''}{Style.RESET_ALL}"
        )

        if lb_amount < 10:
            return

        logger.info(
            f"[Lootbox] Use {Fore.YELLOW}{lb_amount}{Style.RESET_ALL} "
            f"{Fore.GREEN}lootbox{'es' if lb_amount != 1 else ''}{Style.RESET_ALL}"
        )

        await bot.write(";lb all")

        message = await bot.wait_for_next_message_from_user("PokéMeow")
        if not message:
            return

        items = Lootbox._extract_items(message.content)
        catch_statistics.add_lootboxes_opened(lb_amount)

        for item_name, quantity in items.items():
            if item_name == "pokecoin":
                catch_statistics.add_coins(quantity)
                logger.info(f"[Lootbox] {Fore.YELLOW}{quantity} Pokecoins{Style.RESET_ALL}")
            else:
                catch_statistics.add_item_lootbox(item_name, quantity)
                logger.info(f"[Lootbox] {item_name}: {quantity}")

    @staticmethod
    def _get_lootbox_amount(inventory) -> int:

        if not inventory:
            return 0

        for item in inventory:
            if item['name'] == 'lootboxes':
                return item['count']

        return 0

    @staticmethod
    def _extract_items(content):

        items = {}

        if not content:
            return items

        for qty, name in re.findall(r"\*\*([\d,]+)\s*x\*\*\s*<:(\w+):\d+>", content):
            items[name] = int(qty.replace(",", ""))

        coin_match = re.search(r"<:PokeCoin:\d+>\s*\*\*([\d,]+)\*\*", content)
        if coin_match:
            items["pokecoin"] = int(coin_match.group(1).replace(",", ""))

        return items