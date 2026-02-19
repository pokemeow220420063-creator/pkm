import re
from colorama import Fore, Style
from logger import Logger
from catch_statistics import CatchStatistics
from helpers.sleep_helper import interruptible_sleep

logger = Logger().get_logger()
catch_statistics = CatchStatistics()

class Egg:
    @staticmethod
    async def actions(bot, inventory):
        logger.info("[Egg] Checking Eggs...")
        message = await bot.get_last_message_from_user("PokéMeow")

        if not message or not message.embeds:
            return

        egg_status = Egg.get_egg_status(message)
        can_hold_egg = False

        if egg_status["can_hatch"]:
            logger.info(f"{Fore.YELLOW}[Egg] Hatching egg...{Style.RESET_ALL}")

            await bot.write(";egg hatch")

            hatch_msg = await bot.wait_for_next_message_from_user("PokéMeow")

            if hatch_msg:
                pokemon_hatched = Egg.get_hatch_result(hatch_msg)

                if pokemon_hatched:
                    catch_statistics.add_hatch(pokemon_hatched)
                    logger.info(f"[Egg] A {Fore.LIGHTCYAN_EX}{pokemon_hatched}{Style.RESET_ALL} {Fore.GREEN}has been hatched{Style.RESET_ALL}")

            can_hold_egg = True
        await interruptible_sleep(3, 4)
        poke_egg_count = next((item['count'] for item in inventory if item['name'] == 'eggs'), 0)

        if poke_egg_count > 0:
            if egg_status["can_hold"] or can_hold_egg:
                logger.info(f"[Egg] Holding egg...")
                await bot.write(";egg hold")

    @staticmethod
    def get_egg_status(message):
        status = {"can_hatch": False, "can_hold": True}

        if not message.embeds:
            return status

        for field in message.embeds[0].fields:
            if not field.value:
                continue

            if "[READY TO HATCH!]" in field.value:
                return {"can_hatch": True, "can_hold": False}

            if "[COUNTER:" in field.value:
                return {"can_hatch": False, "can_hold": False}

        return status

    @staticmethod
    def get_hatch_result(message):
        content = message.content or ""

        if message.embeds and message.embeds[0].description:
            content += " " + message.embeds[0].description

        match = re.search(r"just hatched a \*\*([^\*]+)\*\*", content)
        return match.group(1) if match else None