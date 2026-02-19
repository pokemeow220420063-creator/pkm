from dotenv import load_dotenv
import discord
import asyncio
import os
from logger import Logger
from captcha_service import CaptchaService
from catch_statistics import CatchStatistics
from helpers.handle_exception import handle_exceptions
from helpers.sleep_helper import interruptible_sleep
from colorama import Fore, Style
from settings import Settings
from license_guard import CLIENT_VERSION
import time

load_dotenv()
settings = Settings()
catch_statistics = CatchStatistics()
logger = Logger().get_logger()
captcha_service = CaptchaService()

ENABLE_SHOW_ID = os.getenv("ENABLE_SHOW_ID")=="True"

class Discord(discord.Client):
    def __init__(self, channel_id):
        from helpers.proxy_manager import ProxyManager
        proxy_url = ProxyManager().get_proxy()

        super().__init__(proxy=proxy_url)
        self.target_channel_id = int(channel_id)
        self.channel = None
        self.ready_event = asyncio.Event()

    async def on_ready(self):
        self.print_initial_message()
        if ENABLE_SHOW_ID:
            logger.info(
                f'[Ready] Logged in as {Fore.LIGHTMAGENTA_EX}{self.user}{Style.RESET_ALL} '
                f'({Fore.GREEN}ID:{Style.RESET_ALL} {Fore.LIGHTWHITE_EX}{self.user.id}{Style.RESET_ALL})'
            )

        self.channel = self.get_channel(self.target_channel_id)

        if not self.channel:
            logger.error(f"[Ready] Could not find channel with ID: {self.target_channel_id}")
        else:
            logger.info(
                f"[Ready] Connected to channel: "
                f"{Fore.LIGHTMAGENTA_EX}{self.channel.name}{Style.RESET_ALL}"
            )
            self.ready_event.set()
            await self.validate()

    @handle_exceptions()
    async def write(self, content):
        async with self.channel.typing():
            await self.channel.send(content)

    async def get_last_message_from_user(self, username, timeout=10, limit=20):
        end = asyncio.get_event_loop().time() + timeout

        while asyncio.get_event_loop().time() < end:
            async for message in self.channel.history(limit=limit):
                if message.author and username.lower() in message.author.name.lower():
                    return message
            await asyncio.sleep(0.5)

        return None

    async def wait_for_message_to_change(self, message, timeout=10):
        if not message:
            return None

        old_content = message.content or ""
        old_embeds = str(message.embeds)

        end = asyncio.get_event_loop().time() + timeout

        while asyncio.get_event_loop().time() < end:
            try:
                m = await message.channel.fetch_message(message.id)
            except (discord.NotFound, discord.HTTPException):
                m = None

            if m and (m.content != old_content or str(m.embeds) != old_embeds or m.edited_at):
                return m

            await asyncio.sleep(0.5)

        return None

    async def wait_for_next_message_from_user(self, username, timeout=10):
        def check(m):
            return (
                m.channel.id == self.target_channel_id and
                m.author and
                username.lower() in m.author.name.lower()
            )

        try:
            return await self.wait_for("message", check=check, timeout=timeout)
        except asyncio.TimeoutError:
            return None

    async def wait_until_message_have_keyword(self, message, predicates, timeout=10, poll=0.1):
        start = time.monotonic()

        if not isinstance(predicates, (list, tuple)):
            predicates = [predicates]

        while time.monotonic() - start < timeout:
            await interruptible_sleep(poll)

            try:
                msg = await message.channel.fetch_message(message.id)
            except (discord.NotFound, discord.HTTPException):
                continue

            texts = []
            if msg.content:
                texts.append(msg.content.lower())

            for embed in msg.embeds:
                if embed.title:
                    texts.append(embed.title.lower())
                if embed.description:
                    texts.append(embed.description.lower())
                if embed.footer and embed.footer.text:
                    texts.append(embed.footer.text.lower())

            merged_text = " ".join(texts)

            for predicate in predicates:
                try:
                    if predicate(merged_text, msg):
                        return msg
                except Exception:
                    continue

        return None

    async def click_button_id(self, message, id_button):
        if not message or not message.components:
            return False

        for row in message.components:
            for component in row.children:
                if isinstance(component, discord.Button) and component.custom_id:
                    if id_button in component.custom_id:
                        try:
                            await component.click()
                            return True
                        except Exception:
                            return False

        return False

    async def click_button_index(self, message, index):
        if not message or not message.components:
            return False

        button_count = 0
        for row in message.components:
            for component in row.children:
                if isinstance(component, discord.Button):
                    if button_count == index:
                        try:
                            await component.click()
                            return True
                        except Exception:
                            return False
                    button_count += 1

        return False

    @handle_exceptions()
    async def validate(self):
        pokemeow_last_message = await self.get_last_message_from_user("PokéMeow")
        if not pokemeow_last_message:
            return

        content_check = pokemeow_last_message.content or ""
        embed_check = ""

        if pokemeow_last_message.embeds:
            if pokemeow_last_message.embeds[0].description:
                embed_check = pokemeow_last_message.embeds[0].description
            if pokemeow_last_message.embeds[0].title:
                embed_check += pokemeow_last_message.embeds[0].title

        if "wild Captcha appeared" in content_check or "wild Captcha appeared" in embed_check:
            logger.warning('[Captcha] A wild Captcha appeared!')
            await self.solve_captcha(pokemeow_last_message)

    @handle_exceptions()
    async def get_captcha(self, message, retry_count=0):
        max_retries = 3

        try:
            messenger = await self.get_last_message_from_user("PokéMeow")
            if messenger and messenger.embeds:
                embed = messenger.embeds[0]
                if embed.image:
                    image_url = embed.image.url
                    image_path = await captcha_service.download_captcha(image_url)
                    return await captcha_service.send_image(image_path)
        except Exception as e:
            if retry_count < max_retries:
                logger.error(f"[Captcha] Error getting captcha (attempt {retry_count + 1}/{max_retries}): {e}")
                await interruptible_sleep(2)
                return await self.get_captcha(message, retry_count + 1)
            else:
                logger.error(f"[Captcha] Failed to get captcha after {max_retries} attempts")
                return None

    @handle_exceptions()
    async def solve_captcha(self, message):
        catch_statistics.add_captcha_encounter()

        number = await self.get_captcha(message)

        if number is None:
            logger.info(f"{Fore.YELLOW}[Captcha] Captcha number is None. Trying again...{Style.RESET_ALL}")
            await interruptible_sleep(2)
            number = await self.get_captcha(message)

        if number is None:
            logger.info(f"{Fore.YELLOW}[Captcha] Failed to get captcha number{Style.RESET_ALL}")
            return

        logger.info(f"[Captcha] Captcha response: {number}")
        await interruptible_sleep(10, 15)
        logger.info("[Captcha] Submitting captcha...")
        await self.write(str(number))
        await interruptible_sleep(2, 3)

        pokemeow_last_message = await self.get_last_message_from_user("PokéMeow")

        if pokemeow_last_message and "Thank you" in (pokemeow_last_message.content or ""):
            logger.warning('[Captcha] Captcha solved, continuing...')
            return
        else:
            logger.error('[Captcha] Captcha solve failed, trying again...')
            new_captcha_message = await self.get_last_message_from_user("PokéMeow")
            if new_captcha_message:
                await self.solve_captcha(new_captcha_message)

    def print_initial_message(self):

        welcome_message = f"""
            {Fore.LIGHTMAGENTA_EX}
            ██████╗░░█████╗░██╗░░██╗███████╗███╗░░░███╗███████╗░█████╗░░██╗░░░░░░░██╗
            ██╔══██╗██╔══██╗██║░██╔╝██╔════╝████╗░████║██╔════╝██╔══██╗░██║░░██╗░░██║
            ██████╔╝██║░░██║█████═╝░█████╗░░██╔████╔██║█████╗░░██║░░██║░╚██╗████╗██╔╝
            ██╔═══╝░██║░░██║██╔═██╗░██╔══╝░░██║╚██╔╝██║██╔══╝░░██║░░██║░░████╔═████║░
            ██║░░░░░╚█████╔╝██║░╚██╗███████╗██║░╚═╝░██║███████╗╚█████╔╝░░╚██╔╝░╚██╔╝░
            ╚═╝░░░░░░╚════╝░╚═╝░░╚═╝╚══════╝╚═╝░░░░░╚═╝╚══════╝░╚════╝░░░░╚═╝░░░╚═╝░░

            ░█████╗░██╗░░░██╗████████╗░█████╗░██████╗░██╗░░░░░░█████╗░██╗░░░██╗
            ██╔══██╗██║░░░██║╚══██╔══╝██╔══██╗██╔══██╗██║░░░░░██╔══██╗╚██╗░██╔╝
            ███████║██║░░░██║░░░██║░░░██║░░██║██████╔╝██║░░░░░███████║░╚████╔╝░
            ██╔══██║██║░░░██║░░░██║░░░██║░░██║██╔═══╝░██║░░░░░██╔══██║░░╚██╔╝░░
            ██║░░██║╚██████╔╝░░░██║░░░╚█████╔╝██║░░░░░███████╗██║░░██║░░░██║░░░
            ╚═╝░░╚═╝░╚═════╝░░░░╚═╝░░░░╚════╝░╚═╝░░░░░╚══════╝╚═╝░░╚═╝░░░╚═╝░░░ {Style.RESET_ALL}  Version: {CLIENT_VERSION}

        """
        print(welcome_message)
        print("\n")

    def run(self, token, *args, **kwargs):

        try:
            super().run(token, *args, **kwargs)
        except discord.LoginFailure:
            logger.error(f"{Fore.RED}✗ Invalid token - Login failed{Style.RESET_ALL}")
            import sys
            sys.exit(1)
        except Exception as e:
            logger.error(f"{Fore.RED}✗ Bot failed to start: {str(e)}{Style.RESET_ALL}")
            import sys
            sys.exit(1)