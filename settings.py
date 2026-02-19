
import configparser
import json

class Settings:
    _instance = None

    def __new__(cls):
        if not cls._instance:
            cls._instance = super(Settings, cls).__new__(cls)
            cls._instance.init()
        return cls._instance

    def init(self):

        self.config = configparser.ConfigParser()

        with open('config.ini', 'r', encoding='utf-8') as f:
            self.config.read_file(f)

        settings = self.config['settings']

        self.rarity_pokeball_mapping = json.loads(settings['rarity_pokeball_mapping'])
        self.rarity_color_mapping = json.loads(settings['rarity_color_mapping'])
        self.keep_quest_type = json.loads(settings['keep_quest_type'])

        self.fishing_ball = settings['fishing_ball']
        self.hunt_item_ball = settings['hunt_item_ball']
        self.fishing_shiny_golden_ball = settings['fishing_shiny_golden_ball']
        self.webhook_url_success = settings['webhook_url_success']
        self.webhook_url_failed = settings['webhook_url_failed']
        self.predict_captcha_url = settings['predict_captcha_url']

    def log_settings(self):
        from logger import Logger
        logger = Logger().get_logger()

        for attr in vars(self):
            value = getattr(self, attr)

            if isinstance(value, dict):

                table = [[key, val] for key, val in value.items()]
                logger.info(f"\n{attr}:\n{'-' * len(attr)}")
                for row in table:
                    logger.info(f"{row[0]}: {row[1]}")
            else:

                logger.info(f"\n{attr}: {value}\n{'-' * len(attr)}")

if __name__ == "__main__":
    settings = Settings()
    settings.log_settings()