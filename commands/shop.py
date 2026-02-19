import os

class Shop:
    BALL_DICTIONARY = {
        1: {"name": "Pokeball", "price": 200, "percentage_buy": 85},
        2: {"name": "Greatball", "price": 500, "percentage_buy": 25},
        3: {"name": "Ultraball", "price": 1500, "percentage_buy": 10},
        4: {"name": "Masterball", "price": 100000, "percentage_buy": 80}
    }

    @staticmethod
    def generate_purchase_commands(budget):
        commands = []
        if budget > 2500:
            priority_order = [4, 3, 2, 1]

            for id in priority_order:
                ball = Shop.BALL_DICTIONARY[id]
                percentage = ball["percentage_buy"]
                percentage_of_budget = budget * (percentage / 100)

                balls_to_buy = int(percentage_of_budget / ball["price"])

                budget -= balls_to_buy * ball["price"]
                if balls_to_buy > 0:
                    commands.append(f";shop buy {id} {balls_to_buy}")
        return commands

    @staticmethod
    async def buy_balls(bot, inventory, logger):
        budget = 0
        for item in inventory:
            if item["name"] == "pokecoins":
                budget = item["count"]
                if budget > 200000:
                    budget = 200000
                break

        commands = Shop.generate_purchase_commands(budget)
        if not commands:
            logger.info("[Shop] Not enough budget to buy balls.")
            return

        for command in commands:
            logger.info(f'[Shop] {command}')
            await bot.write(command)
            from helpers.sleep_helper import interruptible_sleep
            await interruptible_sleep(5, 7)