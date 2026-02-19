import os
import asyncio
from instances.bot_instance import bot
from license_guard import check_license

def main():

    asyncio.run(check_license(interactive=True))

    bot.run(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    main()