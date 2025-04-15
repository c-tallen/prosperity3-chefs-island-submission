class Container:
    base_price: int = 10000

    def __init__(self, multiplier: int, inhabitants: int):
        self.multiplier = multiplier
        self.inhabitants = inhabitants
        self.player_count = 0

    def add_player(self):
        self.player_count += 1

    def get_prize(self, total_players: int) -> float:
        if total_players == 0:
            return self.base_price * self.multiplier / self.inhabitants
        return self.base_price * self.multiplier / (self.inhabitants + (self.player_count / total_players) * 100)

    def __str__(self):
        return f"Container(multiplier={self.multiplier}, inhabitants={self.inhabitants}, player_count={self.player_count}, prize={self.get_prize(10000)}, base_price={self.base_price / (self.inhabitants + 10)})"

c = [(10, 1), (80, 6), (37, 3), (17, 1), (90, 10), (31, 2), (50, 4), (20, 2), (73, 4), (89, 8)]
containers = [Container(x, y) for x, y in c]


for i in range(10000):
    biggest = max(containers, key=lambda x: x.get_prize(i))
    biggest.add_player()

for cs in containers:
    print(cs.__str__())
