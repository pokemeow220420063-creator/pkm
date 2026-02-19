import os
from dotenv import load_dotenv
from bot import Bot
from catch_statistics import CatchStatistics
from logger import Logger
from settings import Settings

load_dotenv()

CHANNEL_ID = os.getenv("CHANNEL_ID")
os.system("cls" if os.name == "nt" else "clear")
settings = Settings()
logger = Logger().get_logger()
catch_statistics = CatchStatistics()
bot = Bot(channel_id=CHANNEL_ID)