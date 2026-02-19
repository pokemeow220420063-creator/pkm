import re
from logger import Logger
from helpers.sleep_helper import interruptible_sleep

logger = Logger().get_logger()

class Quest:
    shoutout_channel_id = 898176723626127390
    _last_shoutout_time = 0
    _shoutout_disabled = False

    @staticmethod
    async def actions(bot, inventory):

        import time
        from settings import Settings

        settings = Settings()
        keep_types = settings.keep_quest_type

        logger.info("[Quest] Checking quests...")
        await bot.write(";q")

        message = await bot.wait_for_next_message_from_user("PokéMeow")

        if message and message.content and "Please wait" in message.content:
            logger.info("[Quest] Please wait...")
            await Quest.actions(bot, inventory)
            return

        if not message:
            return

        quests_list = Quest._parse_quests(message)

        has_receive_quest = any("Receive" in str(q_type) for quest in quests_list for q_type in quest.values())

        if has_receive_quest and not Quest._shoutout_disabled:
            now = time.time()
            if now - Quest._last_shoutout_time > 1200:
                try:
                    target_channel = bot.get_channel(Quest.shoutout_channel_id)
                    if target_channel:
                        logger.info(f"[Quest] Sending help request to channel {Quest.shoutout_channel_id}...")
                        await target_channel.send(";q")
                        Quest._last_shoutout_time = now
                    else:
                        logger.warning(f"[Quest] Could not find shoutout channel {Quest.shoutout_channel_id}. Disabling feature.")
                        Quest._shoutout_disabled = True
                except Exception as e:
                    logger.warning(f"[Quest] Please join to PokéMeow server to enable help request feature")
                    Quest._shoutout_disabled = True

        questreset_item = next(
            (item for item in inventory if item["name"] in ["questreset", "quest reset scrolls"]),
            None
        )

        reroll_count = questreset_item["count"] if questreset_item else 0

        while reroll_count > 0 and quests_list:

            target = next(
                ((q_num, q_type) for quest in quests_list for q_num, q_type in quest.items()
                 if not any(keep in str(q_type) for keep in keep_types)),
                None
            )

            if not target:

                break

            q_num, q_type = target
            logger.info(f"[Quest] Rerolling quest {q_num} ({q_type})...")

            new_message = await Quest._reroll_quest(bot, q_num)
            await interruptible_sleep(4, 6)

            if not new_message:
                break

            quests_list = Quest._parse_quests(new_message)
            reroll_count -= 1

        logger.info(f"[Quest] Quests: {quests_list}")

    @staticmethod
    def _parse_quests(message):

        quest_data = []

        if not message or not message.embeds:
            return quest_data

        description = message.embeds[0].description

        pattern = re.compile(r"\*\*Quest #(\d+)\*\*:\s*(?:<:(\w+):\d+>|:(\w+):|(\w+))")

        matches = pattern.finditer(description)

        for match in matches:
            q_num = int(match.group(1))

            if match.group(2):
                quest_type = f":{match.group(2)}:"
            elif match.group(3):
                quest_type = f":{match.group(3)}:"
            elif match.group(4):
                quest_type = match.group(4)
            else:
                continue

            quest_data.append({q_num: quest_type})

        return quest_data

    @staticmethod
    async def _reroll_quest(bot, quest_number: int):

        await bot.write(f";q r {quest_number}")

        message = await bot.wait_for_next_message_from_user("PokéMeow")

        if not message:
            return None

        if message.content and "Please wait" in message.content:
            await interruptible_sleep(4, 6)
            logger.info("[Quest] Please wait...")
            return await Quest._reroll_quest(bot, quest_number)

        return message