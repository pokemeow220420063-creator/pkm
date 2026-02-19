import asyncio
from validators.action import Action
from helpers.sleep_helper import interruptible_sleep
from catch_statistics import CatchStatistics

catch_statistics = CatchStatistics()

class ActionHandler:
    def __init__(self):
        self.action_handlers = {
            Action.RETRY: self.retry,
            Action.SOLVE_CAPTCHA: self.solve_captcha,
            Action.PAUSE: self.pause,
            Action.CATCH_AGAIN: self.catch_again,
            Action.SKIP: self.skip,
            Action.REFRESH: self.refresh
        }
        self.command = None

    async def start(self, command):
        raise NotImplementedError

    async def handle_action(self, action, message=None):
        handler = self.action_handlers.get(action)
        if not handler:
            return

        if action in [Action.SOLVE_CAPTCHA, Action.REFRESH] and message is not None:
            await handler(message)
        else:
            await handler()

    async def retry(self):

        await self.start(self.command)

    async def solve_captcha(self, message):
        if hasattr(self, 'bot'):
            await self.bot.solve_captcha(message)

            await interruptible_sleep(3)

            await self.start(self.command)
        else:
            print("❌ Error: ActionHandler missing 'bot' instance.")

    async def pause(self):
        raise NotImplementedError

    async def catch_again(self):
        await interruptible_sleep(3)
        await self.start(self.command)

    async def skip(self):
        raise NotImplementedError

    async def refresh(self, message=None):
        await asyncio.sleep(2)

        if hasattr(self, 'bot'):
            last_message = await self.bot.get_last_message_from_user("PokéMeow")
            if last_message.embeds:
                desc = last_message.embeds[0].description or ""
                if "A wild Captcha appeared!" in desc:
                    await self.solve_captcha(last_message)
            else:
                await interruptible_sleep(8)