from logger import Logger
from colorama import Fore, Style

logger = Logger().get_logger()

class GameMechanics:
    BALLS_PRIORITY = {
        "masterball": 5,
        "premierball": 4,
        "ultraball": 3,
        "greatball": 2,
        "pokeball": 1
    }

    HUNT_BALL_ID_MAP = {
        "pokeball": "pb",
        "greatball": "gb",
        "ultraball": "ub",
        "masterball": "mb",
        "premierball": "prb",
    }

    FISH_BALL_ID_MAP = {
        "pokeball": "pb_fish",
        "greatball": "gb_fish",
        "ultraball": "ub_fish",
        "masterball": "mb_fish",
        "premierball": "prb_fish",
    }

    @staticmethod
    def get_next_ball(current_ball):
        current = str(current_ball).lower().rstrip('s')

        current_priority = GameMechanics.BALLS_PRIORITY.get(current)
        if current_priority is None or current_priority <= 1:
            return None

        sorted_balls = sorted(GameMechanics.BALLS_PRIORITY.items(), key=lambda x: x[1], reverse=True)

        for ball, priority in sorted_balls:
            if priority < current_priority:
                return ball

        return None

    @staticmethod
    def get_hunt_ball_id(ball_name):
        clean_name = str(ball_name).lower().rstrip('s')
        return GameMechanics.HUNT_BALL_ID_MAP.get(clean_name, "pb")

    @staticmethod
    def get_fish_ball_id(ball_name):
        clean_name = str(ball_name).lower().rstrip('s')
        return GameMechanics.FISH_BALL_ID_MAP.get(clean_name, "pb_fish")