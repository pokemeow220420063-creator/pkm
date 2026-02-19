from logger import Logger
from validators.action import Action
from helpers.sleep_helper import interruptible_sleep
import os
logger = Logger().get_logger()

async def evaluate_response(message) -> Action:
    if message is None:
        logger.error('No response from PokéMeow, refreshing page...')
        return Action.REFRESH

    content = message.content if message.content else ""
    embed_desc = ""
    if message.embeds:
        if message.embeds[0].description:
            embed_desc = message.embeds[0].description
        if message.embeds[0].title:
            embed_desc += " " + message.embeds[0].title

    if "A wild Captcha appeared!" in embed_desc:
        logger.warning('A wild Captcha appeared!')
        return Action.SOLVE_CAPTCHA

    if "Please wait" in content:
        logger.info('Please wait...')
        await interruptible_sleep(5)
        return Action.RETRY

    if "Please catch the" in content:
        logger.error('Please catch the Pokemon you spawned first!')
        await interruptible_sleep(5)
        return Action.CATCH_AGAIN

    if "You can now catch" in content or "You can now fish" in content:
        logger.info('You can now catch Pokemon again.')
        await interruptible_sleep(5)
        return Action.RETRY

    if "Not even a nibble" in content:
        logger.info('Not even a nibble...')
        return Action.SKIP

    if "You do not have a fishing rod" in content:
        logger.warning('You do not have a fishing rod.')
        return Action.PAUSE

    if "You have reached the daily" in embed_desc:
        logger.warning('You reached your daily catch limit. Stopping the bot...')
        logger.warning('You reached your daily catch limit. Stopping the bot...')
        logger.warning('You reached your daily catch limit. Stopping the bot...')
        return Action.PAUSE

    if "have reached the daily" in content:
        logger.warning('You reached your daily catch limit. Stopping the bot...')
        logger.warning('You reached your daily catch limit. Stopping the bot...')
        logger.warning('You reached your daily catch limit. Stopping the bot...')
        return Action.PAUSE

    if "You have been permanently banned" in content:
        logger.error('You have been permanently banned from using PokéMeow Bot.')
        logger.error('You have been permanently banned from using PokéMeow Bot.')
        logger.error('You have been permanently banned from using PokéMeow Bot.')
        os._exit(1)

    if "Your user profile has been created" in content:
        logger.info('User profile created successfully.')
        await interruptible_sleep(2)
        return Action.CATCH_AGAIN

    if "You must wait until" in content:
        logger.info('You have been temporarily banned.')
        os._exit(1)

    if "please vote" in content:
        logger.info('Please vote for this command.')
        return Action.PAUSE

    if "looks like you're not in our" in embed_desc:
        logger.error('Bot is not in the Official Discord Server.')
        logger.error('Bot is not in the Official Discord Server.')
        logger.error('Bot is not in the Official Discord Server.')
        os._exit(1)

    if "in your team" in content:
        logger.warning('You need 3 Pokemon in your team to initiate a battle!')
        return Action.PAUSE

    if "You are out of balls" in content:
        logger.warning('You are out of balls!')
        return Action.PAUSE

    if "Catch a pokemon first" in content:
        logger.warning('You need to catch a Pokemon first!')
        return Action.SKIP

    return Action.PROCEED