import time
import random
from helpers.sleep_helper import interruptible_sleep
from logger import Logger
from license_guard import check_license

logger = Logger().get_logger()

class Task:
    def __init__(self, func, interval_func):
        self.func = func
        self.interval_func = interval_func
        self.last_run = 0
        self.enabled = True

    async def start(self):
        if self.enabled:
            await self.func()
            self.last_run = time.time()

    def should_run(self):
        return self.enabled and (time.time() - self.last_run) > self.interval_func()

    def enable(self):
        self.enabled = True

    def disable(self):
        self.enabled = False

class Scheduler:
    start_time = time.time()

    def __init__(self):
        self.tasks = []
        self.session_end_ts = 0

    @staticmethod
    def get_human_delay(min_s, max_s):

        mean = (min_s + max_s) / 2

        elapsed_minutes = (time.time() - Scheduler.start_time) / 60
        fatigue_delay = min(elapsed_minutes * 0.05, 5.0)

        sigma = (max_s - min_s) / 4 if max_s > min_s else 0.5

        delay = random.normalvariate(mean + fatigue_delay, sigma)

        final_delay = max(min_s * 0.9, delay)

        return final_delay

    def _rand_minutes(self, min_m, max_m):
        return random.uniform(min_m, max_m)

    def _new_work_session(self):

        Scheduler.start_time = time.time()

        minutes = self._rand_minutes(20, 35)
        logger.warning(
            f"[Scheduler] New working session started (Fatigue Reset). Next break in ~{round(minutes)} mins."
        )
        return time.time() + minutes * 60

    async def _long_break(self):
        minutes = self._rand_minutes(30, 60)
        logger.warning(
            f"[Scheduler] Taking a long break, ~{round(minutes)} minutes."
        )
        await interruptible_sleep(minutes * 60)

        Scheduler.start_time = time.time()

    async def _maybe_distracted(self):
        if random.random() < 0.01:
            minutes = self._rand_minutes(1, 3)
            logger.warning(
                f"[Scheduler] Got distracted for a short while, ~{round(minutes)} minutes."
            )
            await interruptible_sleep(minutes * 60)

    def add_task(self, task):
        self.tasks.append(task)

    def remove_task(self, task):
        if task in self.tasks:
            self.tasks.remove(task)

    async def run(self):
        logger.info("✅ Scheduler started (Human-Mode Active).")
        self.session_end_ts = self._new_work_session()

        while True:
            await check_license(interactive=False)

            now = time.time()

            if now >= self.session_end_ts:
                await self._long_break()
                self.session_end_ts = self._new_work_session()
                continue

            await self._maybe_distracted()

            for task in self.tasks:
                if task.should_run():
                    try:
                        await task.start()
                    except Exception as e:
                        logger.error(f"[Task Error] {e}")
                        await interruptible_sleep(3)
                        continue

                    await interruptible_sleep(2, 4)

            await interruptible_sleep(1, 2)