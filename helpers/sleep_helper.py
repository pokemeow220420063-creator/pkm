import time
import asyncio
import msvcrt
from logger import Logger
from catch_statistics import CatchStatistics
import random

logger = Logger().get_logger()
catch_statistics = CatchStatistics()

async def async_input(prompt):
    print(prompt, end='', flush=True)
    return await asyncio.get_event_loop().run_in_executor(None, input, "")

async def pause_execution():
    logger.warning('Execution paused. Press enter to continue...')
    await async_input("")
    logger.info('Execution resumed...')
    await asyncio.sleep(1.5)

async def show_statistics_execution():
    catch_statistics.print_statistics()
    logger.warning('Execution paused. Press enter to continue...')

    await async_input("")
    logger.info('Execution resumed...')
    await asyncio.sleep(1.5)
    return

async def switch_task_command(task, task_name):
    from instances.bot_instance import bot

    is_enabled = task.enabled
    message = 'ENABLED'
    if is_enabled:
        message = 'DISABLED'

    logger.warning(f'[TASKS] Switching {task_name} task to {message}...')
    logger.warning('[TASKS] Execution paused. Press enter to continue...')

    bot.switch_task(task)

    await async_input("")
    logger.info('Execution resumed...')
    await asyncio.sleep(1.5)

async def interruptible_sleep(min_time: float, max_time: float = None):
    from instances.bot_instance import bot

    if max_time is not None:
        lower = min(min_time, max_time)
        upper = max(min_time, max_time)
        target_duration = random.uniform(lower, upper)
    else:
        target_duration = min_time

    commands = {
        'p': (pause_execution, ),
        'P': (pause_execution, ),
        's': (show_statistics_execution, ),
        'S': (show_statistics_execution, ),
        'h': (switch_task_command, bot.hunting_task, 'hunting'),
        'H': (switch_task_command, bot.hunting_task, 'hunting'),
        'f': (switch_task_command, bot.fishing_task, 'fishing'),
        'F': (switch_task_command, bot.fishing_task, 'fishing'),
        'b': (switch_task_command, bot.battle_task, 'battle'),
        'B': (switch_task_command, bot.battle_task, 'battle'),

    }
    start_time = time.time()

    while time.time() - start_time < target_duration:
        await asyncio.sleep(0.1)

        if msvcrt.kbhit():
            try:
                key_pressed = msvcrt.getch().decode('utf-8')
                if key_pressed in commands:
                    func, *params = commands[key_pressed]
                    await func(*params)
            except Exception as e:
                logger.error(f"Error handling key press: {e}")