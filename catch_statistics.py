from tabulate import tabulate
from logger import Logger
import os

logger = Logger().get_logger()

class CatchStatistics:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(CatchStatistics, cls).__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self):

        self.rarity_counts = {}
        self.total_coins = 0
        self.items_received = {}
        self.items_received_lootbox = {}
        self.lootboxes_opened = 0
        self.hatch = {}
        self.total_hunt_encounters = 0
        self.total_fish_encounters = 0
        self.total_fish_tokens = 0
        self.total_battles_won = 0
        self.total_captchas_encountered = 0
        self.total_explore_encounters = 0
        self.grazz_used = 0
        self.repel_used = 0
        self.released_pokemon = 0
        self.encounter_counter = 0
        self.total_catchbot_pokemon = 0

    def add_encounter_counter(self):
        self.encounter_counter += 1
        return self.encounter_counter

    def add_catch(self, rarity, coins, item=None):
        self.rarity_counts[rarity] = self.rarity_counts.get(rarity, 0) + 1
        self.total_coins += coins
        if item is not None:
            self.items_received[item] = self.items_received.get(item, 0) + 1

    def add_catchbot_pokemon(self, rarity: str, count: int):
        self.rarity_counts[rarity] = self.rarity_counts.get(rarity, 0) + count
        self.total_catchbot_pokemon += count

    def add_lootboxes_opened(self, amount=1):
        self.lootboxes_opened += amount

    def add_hunt_encounter(self):
        self.total_hunt_encounters += 1

    def add_coins(self, coins):
        self.total_coins += coins

    def add_item(self, item, amount=1):
        self.items_received[item] = self.items_received.get(item, 0) + amount

    def add_item_lootbox(self, item, amount=1):
        self.items_received_lootbox[item] = self.items_received_lootbox.get(item, 0) + amount

    def add_fish_encounter(self, tokens):
        self.total_fish_encounters += 1
        self.total_fish_tokens += tokens

    def add_captcha_encounter(self):
        self.total_captchas_encountered += 1

    def add_battles_won(self, coins=0):
        self.total_battles_won += 1
        self.add_coins(coins)

    def add_explore_encounter(self):
        self.total_explore_encounters += 1

    def add_grazz_used(self, amount=1):
        self.grazz_used += amount

    def add_repel_used(self, amount=1):
        self.repel_used += amount

    def add_released_pokemon(self, amount=1, coins=0):
        self.released_pokemon += amount
        self.total_coins += coins

    def add_hatch(self, pokemon):
        self.hatch[pokemon] = self.hatch.get(pokemon, 0) + 1

    def get_statistics(self):
        return {
            "TotalCoins": self.total_coins,
            "TotalFishTokens": self.total_fish_tokens,
            "TotalHuntEncounters": self.total_hunt_encounters,
            "TotalFishEncounters": self.total_fish_encounters,
            "TotalExploreEncounters": self.total_explore_encounters,
            "TotalBattlesWon": self.total_battles_won,
            "TotalCaptchasEncountered": self.total_captchas_encountered,
            "TotalCatchbotPokemon": self.total_catchbot_pokemon,
            "ItemsReceived": self.items_received,
            "ItemsReceivedLootbox": self.items_received_lootbox,
            "LootboxesOpened": self.lootboxes_opened,
            "RarityCounts": self.rarity_counts,
            "EggHatches": self.hatch,
            "ReleasedPokemon": self.released_pokemon,
            "GrazzUsed": self.grazz_used,
            "RepelUsed": self.repel_used,
        }

    def print_statistics(self):
        stats_list = [[k, v] for k, v in self.get_statistics().items()]
        columns, _ = os.get_terminal_size()
        table = tabulate(stats_list, headers=["Statistic", "Value"], tablefmt="pretty")
        padding = (columns - len(table.splitlines()[0])) // 2
        logger.info("\n%s", "\n".join(" " * padding + l for l in table.splitlines()))