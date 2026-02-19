import json
import os
import re
from logger import Logger
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.eggs import Egg
from commands.lootbox import Lootbox
from commands.quest import Quest
from commands.grazz import Grazz
from commands.repel import Repel

logger = Logger().get_logger()

ENABLE_AUTO_RELEASE_DUPLICATES = os.getenv('ENABLE_AUTO_RELEASE_DUPLICATES') == 'True'
ENABLE_AUTO_EGG_HATCH = os.getenv('ENABLE_AUTO_EGG_HATCH') == 'True'
ENABLE_AUTO_LOOTBOX = os.getenv('ENABLE_AUTO_LOOTBOX_OPEN') == 'True'
ENABLE_AUTO_QUEST_REROLL = os.getenv('ENABLE_AUTO_QUEST_REROLL') == 'True'
ENABLE_AUTO_GRAZZ = os.getenv('ENABLE_AUTO_GRAZZ') == 'True'
ENABLE_AUTO_REPEL = os.getenv('ENABLE_AUTO_REPEL') == 'True'

class Inventory:
    def __init__(self, bot):
        self.bot = bot
    @handle_exceptions()
    async def check_inventory(self):
        logger.info("[Inventory] Checking Inventory...")

        await self.bot.write(";inv")
        inventory1 = await self.bot.wait_for_next_message_from_user("PokéMeow")

        if not inventory1:
            return None

        inventory_json = self._parse_inventory_message(inventory1)
        inventory_data = json.loads(inventory_json)

        await self._execute_automated_actions(inventory_data)

        await interruptible_sleep(2, 4)
        logger.info("[Inventory] Checking second page of inventory...")

        await self.bot.click_button_id(inventory1, "next")
        inventory2 = await self.bot.wait_for_message_to_change(inventory1)

        if not inventory2:
            return inventory_data

        inventory_json_second = self._parse_inventory_message(inventory2)
        merged_json = self._merge_inventories(inventory_json, inventory_json_second)
        final_inventory = json.loads(merged_json)

        if ENABLE_AUTO_QUEST_REROLL:
            await Quest.actions(self.bot, final_inventory)

        return final_inventory

    async def _execute_automated_actions(self, inventory_data):

        if ENABLE_AUTO_EGG_HATCH:
            await interruptible_sleep(2, 4)
            await Egg.actions(self.bot, inventory_data)

        if ENABLE_AUTO_LOOTBOX:
            await interruptible_sleep(3, 5)
            await Lootbox.actions(self.bot, inventory_data)

        if ENABLE_AUTO_GRAZZ:
            await interruptible_sleep(2, 4)
            await Grazz.actions(self.bot, inventory_data)

        if ENABLE_AUTO_REPEL:
            await interruptible_sleep(2, 3)
            await Repel.actions(self.bot, inventory_data)

    def _parse_inventory_message(self, message):

        if not message or not message.embeds:
            return json.dumps([])

        items_list = []
        embed = message.embeds[0]

        pattern = re.compile(r"\*\*(.*?)\*\*x\s+(.*)")

        for field in embed.fields:
            if not field.value:
                continue

            for line in field.value.split('\n'):
                match = pattern.search(line)
                if not match:
                    continue

                count = int(match.group(1).replace(",", ""))
                item_name = match.group(2).strip().replace(":", "").lower()

                items_list.append({
                    "name": item_name,
                    "count": count
                })

        return json.dumps(items_list, indent=4)

    def _merge_inventories(self, json1, json2):

        list1 = json.loads(json1)
        list2 = json.loads(json2)

        item_map = {item['name']: item for item in list1}

        for item2 in list2:
            name = item2['name']
            if name in item_map:
                item_map[name]['count'] += item2['count']
            else:
                list1.append(item2)

        return json.dumps(list1, indent=4)

    @staticmethod
    def print_inventory(inventory):

        try:
            from tabulate import tabulate

            if not inventory:
                return

            table = [[item.get('name', '-'), item.get('count', '-')] for item in inventory]

            while len(table) % 3 != 0:
                table.append(['-', '-'])

            reshaped_table = []
            for i in range(0, len(table), 3):
                reshaped_table.append(table[i] + table[i + 1] + table[i + 2])

            logger.info('\n' + tabulate(
                reshaped_table,
                headers=['Item Name', 'Count'] * 3,
                tablefmt="grid"
            ))

        except ImportError:
            return
        except Exception:
            return