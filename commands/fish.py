import json
import re
import os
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
logger = Logger().get_logger()
catch_statistics = CatchStatistics()

rarity_pokeball_mapping = settings.rarity_pokeball_mapping
rarity_color_mapping = settings.rarity_color_mapping
fishing_ball = settings.fishing_ball

POKEMON_INFO_URL = "https://raw.githubusercontent.com/duongthang832712810-cyber/pokemon_info.json/refs/heads/main/pokemon_info.json"

class Fish(ActionHandler):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
        self.logger = Logger().get_logger()
        self.pokemon_info_dict = self._load_pokemon_info()
        self.webhook = WebhookMirror()

    @handle_exceptions()
    async def start(self, command: str):

        self.command = command
        await self.bot.write(command)

        current = await self.bot.wait_for_next_message_from_user("PokéMeow")
        if not current:
            return

        action = await evaluate_response(current)
        if action is Action.SKIP:
            await interruptible_sleep(2)
            return
        if action is not Action.PROCEED:
            await self.handle_action(action, current)
            return

        current = await self.bot.wait_until_message_have_keyword(
            current,
            predicates=[
                lambda t, m: "bite" in t,
                lambda t, m: "not even a nibble" in t,
                lambda t, m: "got away" in t,
            ],
            timeout=12
        )

        if not current:
            return

        bite_status = self._get_bite_info(current)
        if bite_status == "NO_BITE":
            return
        if bite_status == "GOT_AWAY":
            self.logger.info(f"🎣 {Fore.YELLOW}Got away{Style.RESET_ALL}")
            return
        if bite_status != "BITE":
            return

        await self.bot.click_button_id(current, "pull_")

        current = await self.bot.wait_until_message_have_keyword(
            current,
            predicates=lambda t, m: m.embeds and "wild" in t,
            timeout=10
        )

        if not current or not current.embeds:
            return

        spawn_info = self._get_spawn_info(current)
        if not spawn_info or not spawn_info.get("Name"):
            return

        rarity = spawn_info["Rarity"]
        ball_to_click = rarity_pokeball_mapping.get(rarity, "Pokeball")

        await self.click_ball(ball_to_click)
        await interruptible_sleep(0.5)

        result_msg = await self.bot.get_last_message_from_user("PokéMeow")
        if not result_msg:
            return

        encounter_index = catch_statistics.add_encounter_counter()
        self._process_catch_result(spawn_info, count=encounter_index, message=result_msg)

        if ENABLE_AUTO_BUY_BALLS:
            await self._check_and_buy_balls(spawn_info)

    def _get_bite_info(self, message):

        if not message or not message.embeds:
            return None

        desc = message.embeds[0].description

        if "even a nibble" in desc:
            return "NO_BITE"
        if "got away" in desc:
            return "GOT_AWAY"
        if "bite" in desc:
            return "BITE"

        return None

    def _get_spawn_info(self, message):

        info = {
            "Name": None,
            "Rarity": "Common",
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
        footer = embed.footer.text if embed.footer else ""

        name_match = re.search(
            r"fished a wild .*?\*\*(?P<name>[A-Za-z0-9\-'. ]+)\*\*!?",
            desc,
            re.IGNORECASE
        )

        if name_match:
            info["Name"] = name_match.group("name").strip()

        if info["Name"]:
            key = info["Name"].lower()
            if key in self.pokemon_info_dict:
                info["Rarity"] = self.pokemon_info_dict[key].get("Rarity", "Common")
            else:
                self._save_missing_pokemon(info["Name"])

        for ball, count in re.findall(r"(\w+balls):\s*(\d+)", footer, re.IGNORECASE):
            ball = ball.capitalize()
            if ball in info["Balls"]:
                info["Balls"][ball] = int(count)

        return info

    def _process_catch_result(self, pokemon_info, count, message):

        if not message.embeds:
            return

        embed = message.embeds[0]
        description = embed.description or ""
        footer_text = embed.footer.text if embed.footer else ""

        pokemon_name = pokemon_info.get("Name", "Unknown")
        rarity = pokemon_info.get("Rarity", "Common")

        desc_lower = description.lower()
        is_caught = "checkedbox" in desc_lower or "you caught" in desc_lower

        token_match = re.search(r"earned\s+(\d+)\s+fishing\s+token", footer_text, re.IGNORECASE)
        tokens = int(token_match.group(1)) if token_match else 0

        color = getattr(Fore, rarity_color_mapping.get(rarity, "WHITE"), Fore.WHITE)

        if rarity in ["Legendary", "Shiny", "Golden"]:
            webhook_status = "success" if is_caught else "failed"
            self.webhook.send(message, webhook_status, rarity=rarity)

        if is_caught:
            logger.info(
                f"🎣 {Fore.LIGHTBLUE_EX}[{count}]{Style.RESET_ALL} "
                f"{Fore.GREEN}Fished a{Style.RESET_ALL} "
                f"{color}{rarity} {pokemon_name}{Style.RESET_ALL} "
                f"{Fore.GREEN}with{Style.RESET_ALL} "
                f"{Fore.YELLOW}{tokens} Fishing Tokens{Style.RESET_ALL}"
            )
            catch_statistics.add_fish_encounter(tokens)
            catch_statistics.add_catch(rarity, 0)
        else:
            logger.info(
                f"🎣 {Fore.LIGHTBLUE_EX}[{count}]{Style.RESET_ALL} "
                f"{Fore.RED}Failed to fish{Style.RESET_ALL} "
                f"{color}{rarity} {pokemon_name}{Style.RESET_ALL}"
            )
            catch_statistics.add_fish_encounter(0)

    async def _check_and_buy_balls(self, spawn_info):

        balls = spawn_info.get("Balls", {})
        pb = balls.get("Pokeballs")
        gb = balls.get("Greatballs")

        if (pb is not None and pb <= 1) or (gb is not None and gb <= 1):
            inv = Inventory(self.bot)
            inventory = await inv.check_inventory()
            if inventory:
                await Shop.buy_balls(self.bot, inventory, self.logger)

    async def click_ball(self, ball_name="pokeball"):
        message = await self.bot.get_last_message_from_user("PokéMeow")
        if not message or not message.components:
            return False

        target_id = GameMechanics.get_fish_ball_id(ball_name)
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

    def _save_missing_pokemon(self, pokemon_name):

        try:
            path = os.path.join(os.path.dirname(__file__), "missing_pokemon.json")

            data = {}
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)

            key = pokemon_name.lower()
            if key not in data:
                data[key] = {"Rarity": "Common"}

                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=4)

                logger.warning(f"[Fish] Missing pokemon added: {pokemon_name}")

        except Exception as e:
            pass

    async def skip(self):

        await interruptible_sleep(5)

    async def pause(self):

        from instances.bot_instance import bot
        bot.disable_task(bot.fishing_task)
        logger.warning("[Fishing] Action Fishing is disabled")