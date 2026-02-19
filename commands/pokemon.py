import json
import os
import re
import urllib.request
from colorama import Fore, Style
from logger import Logger
from settings import Settings
from catch_statistics import CatchStatistics
from validators.action import Action
from validators.response_validator import evaluate_response
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from commands.handlers.action_handler import ActionHandler
from commands.webhook_mirror import WebhookMirror
from commands.shop import Shop
from helpers.game_mechanics import GameMechanics
from commands.inventory import Inventory
from dotenv import load_dotenv
load_dotenv()
ENABLE_AUTO_BUY_BALLS = os.getenv('ENABLE_AUTO_BUY_BALLS') == 'True'

settings = Settings()
catch_statistics = CatchStatistics()

rarity_pokeball_mapping = settings.rarity_pokeball_mapping
rarity_color_mapping = settings.rarity_color_mapping
hunt_item_ball = settings.hunt_item_ball

POKEMON_INFO_URL = "https://raw.githubusercontent.com/duongthang832712810-cyber/pokemon_info.json/refs/heads/main/pokemon_info.json"

class Pokemon(ActionHandler):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
        self.logger = Logger().get_logger()
        self.pokemon_info_dict = self._load_pokemon_info()
        self.webhook = WebhookMirror()
        self.last_ball_used = "pokeball"

    @handle_exceptions()
    async def start(self, command: str):

        self.command = command
        await self.bot.write(command)

        message = await self.bot.wait_for_next_message_from_user("PokéMeow")
        if not message:
            return

        action = await evaluate_response(message)
        if action is Action.SKIP:
            await interruptible_sleep(2, 3)
            return
        if action is not Action.PROCEED:
            await self.handle_action(action, message)
            return

        spawn_info = self._get_spawn_info(message)
        if not spawn_info or not spawn_info.get("Name"):
            return

        rarity = spawn_info["Rarity"]
        has_item = spawn_info["Item"]

        if has_item and rarity not in ["Legendary", "Shiny", "Golden"]:
            ball_to_click = hunt_item_ball
        else:
            ball_to_click = rarity_pokeball_mapping.get(rarity, "Pokeball")

        self.last_ball_used = ball_to_click
        await self.click_ball(ball_to_click)

        catch_result_msg = await self.bot.wait_for_message_to_change(message)
        if catch_result_msg:
            encounter_index = catch_statistics.add_encounter_counter()
            self._process_catch_result(spawn_info, encounter_index, catch_result_msg)
        else:
            pass

        if ENABLE_AUTO_BUY_BALLS:
            await self._check_and_buy_balls(spawn_info)

    def _get_spawn_info(self, message):

        info = {
            "Name": None,
            "Rarity": "Common",
            "Item": False,
            "Balls": {
                "Pokeballs": 0,
                "Greatballs": 0,
                "Ultraballs": 0,
                "Premierballs": 0,
                "Masterballs": 0
            }
        }

        if not message or not message.embeds:
            return info

        embed = message.embeds[0]
        desc = embed.description or ""

        name_match = re.search(r"\*\*(?P<name>[^*]+)\*\*!", desc)
        info["Name"] = name_match.group("name").strip() if name_match else "Unknown"

        info["Item"] = ":held_item:" in desc

        if embed.footer and embed.footer.text:
            rarity_match = re.search(r"^(.+?)\s*\(", embed.footer.text)
            if rarity_match:
                info["Rarity"] = rarity_match.group(1).strip()

            for name, count in re.findall(r"(\w+):\s*([\d,]+)", embed.footer.text):
                if name in info["Balls"]:
                    info["Balls"][name] = int(count.replace(",", ""))

        catch_statistics.add_hunt_encounter()
        return info

    def _process_catch_result(self, pokemon_info, count, message):

        ball_used = self.last_ball_used.capitalize()

        if not message.embeds:
            return

        embed = message.embeds[0]
        description = embed.description or ""
        footer_text = embed.footer.text if embed.footer else ""

        pokemon_name = pokemon_info.get("Name", "Unknown")
        rarity = pokemon_info.get("Rarity", "Common")

        is_caught = "checkedbox" in description.lower()

        if rarity in ["Legendary", "Shiny", "Golden"]:
            webhook_status = "success" if is_caught else "failed"
            self.webhook.send(message, webhook_status, rarity=rarity)

        color = getattr(Fore, rarity_color_mapping.get(rarity, "WHITE"), Fore.WHITE)

        if is_caught:

            coin_match = re.search(r"earned ([\d,]+) PokeCoins", description + footer_text)
            coins = int(coin_match.group(1).replace(",", "")) if coin_match else 0

            item_received = None
            item_match = re.search(r"retrieved a \*\*([^\*]+)\*\*", description)
            if item_match:
                item_received = item_match.group(1)

            msg = (
                f"🚀 {Fore.LIGHTBLUE_EX}[{count}]{Style.RESET_ALL} "
                f"{Fore.GREEN}Caught a{Style.RESET_ALL} "
                f"{color}{rarity} {pokemon_name}{Style.RESET_ALL} "
                f"{Fore.GREEN}with{Style.RESET_ALL} "
                f"{Fore.YELLOW}{coins} Pokecoins {Style.RESET_ALL}"

            )

            if item_received:
                msg += f" {Fore.GREEN}and a{Style.RESET_ALL} {item_received} 🎗️"

            self.logger.info(msg)
            catch_statistics.add_catch(rarity, coins, item_received)

        else:
            self.logger.info(
                f"🚀 {Fore.LIGHTBLUE_EX}[{count}]{Style.RESET_ALL} "
                f"{Fore.RED}Failed to catch{Style.RESET_ALL} "
                f"{color}{rarity} {pokemon_name}{Style.RESET_ALL} "

            )

    async def _check_and_buy_balls(self, spawn_info):

        balls_left = spawn_info.get("Balls", {})
        pb_count = balls_left.get("Pokeballs")
        gb_count = balls_left.get("Greatballs")

        if (pb_count is not None and pb_count <= 1) or (gb_count is not None and gb_count <= 1):
            inv_handler = Inventory(self.bot)
            current_inventory = await inv_handler.check_inventory()
            if current_inventory:
                await Shop.buy_balls(self.bot, current_inventory, self.logger)
            else:
                pass

    async def click_ball(self, ball_name="pokeball"):
        message = await self.bot.get_last_message_from_user("PokéMeow")
        if not message or not message.components:
            return False

        target_id = GameMechanics.get_hunt_ball_id(ball_name)
        clicked = await self.bot.click_button_id(message, target_id)

        if not clicked:
            next_ball_name = GameMechanics.get_next_ball(ball_name)
            if next_ball_name:
                self.logger.info(f"{Fore.YELLOW}No {ball_name}. Trying {next_ball_name}{Style.RESET_ALL}")
                return await self.click_ball(next_ball_name)
            else:
                self.logger.info(f"{Fore.YELLOW}Out of balls to use.{Style.RESET_ALL}")
                return False

        return True

    def _load_pokemon_info(self):

        path = os.path.join(os.path.dirname(__file__), "pokemon_info.json")

        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        try:
            req = urllib.request.Request(
                POKEMON_INFO_URL,
                headers={"User-Agent": "PokemeowAutoplay/1.0"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8", errors="replace")

            data = json.loads(raw)

            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except Exception:
                pass

            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    async def skip(self):

        await interruptible_sleep(2)

    async def pause(self):

        from instances.bot_instance import bot
        bot.disable_task(bot.hunting_task)
        self.logger.warning("[Hunt] Action Hunt is disabled")