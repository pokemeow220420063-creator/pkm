import os
import random
import asyncio
from driver import Discord
from helpers.scheduler import Scheduler, Task
from commands.checklist import Checklist
from commands.inventory import Inventory
from commands.release import Release
from commands.battle import Battle
from commands.pokemon import Pokemon
from commands.fish import Fish

ENABLE_AUTO_RELEASE_DUPLICATES = os.getenv('ENABLE_AUTO_RELEASE_DUPLICATES') == 'True'
ENABLE_BATTLE_NPC = os.getenv('ENABLE_BATTLE_NPC') == 'True'
ENABLE_EXPLORING = os.getenv('ENABLE_EXPLORING') == 'True'
ENABLE_HUNTING = os.getenv('ENABLE_HUNTING') == 'True'
ENABLE_FISHING = os.getenv('ENABLE_FISHING') == 'True'

class Bot(Discord):
    def __init__(self, channel_id):
        super().__init__(channel_id)
        self.scheduler = Scheduler()

        self.checklist = Checklist(self)
        self.inventory = Inventory(self)
        self.release = Release(self)
        self.battle = Battle(self)

        self.pokemon = Pokemon(self)
        self.fish = Fish(self)

        task_settings = {
            'checklist_task': [True],
            'inventory_task': [True],
            'release_task': [ENABLE_AUTO_RELEASE_DUPLICATES],
            'battle_task': [ENABLE_BATTLE_NPC],

            'hunting_task': [ENABLE_HUNTING],
            'fishing_task': [ENABLE_FISHING]
        }

        self.checklist_task = Task(lambda: self.checklist.check_checklist(), lambda: Scheduler.get_human_delay(900, 1200))
        self.inventory_task = Task(lambda: self.inventory.check_inventory(), lambda: Scheduler.get_human_delay(1400, 1700))
        self.release_task = Task(lambda: self.release.start(";r d"), lambda: Scheduler.get_human_delay(2000, 2500))
        self.battle_task = Task(lambda: self.battle.start(";b user 508692505810698241"), lambda: Scheduler.get_human_delay(50, 65))

        self.hunting_task = Task(lambda: self.pokemon.start(";p"), lambda: Scheduler.get_human_delay(8, 12))
        self.fishing_task = Task(lambda: self.fish.start(";f"), lambda: Scheduler.get_human_delay(19, 23))

        self.scheduler.add_task(self.checklist_task)
        self.scheduler.add_task(self.inventory_task)
        self.scheduler.add_task(self.release_task)
        self.scheduler.add_task(self.battle_task)

        self.scheduler.add_task(self.hunting_task)
        self.scheduler.add_task(self.fishing_task)

        for task_name, settings_list in task_settings.items():
            if any(settings_list):
                getattr(self, task_name).enable()
            else:
                getattr(self, task_name).disable()

    async def on_ready(self):
        await super().on_ready()

        self.loop.create_task(self.scheduler.run())

    def enable_task(self, task):
        task.enable()

    def disable_task(self, task):
        task.disable()

    def switch_task(self, task):
        if task.enabled:
            self.disable_task(task)
        else:
            self.enable_task(task)