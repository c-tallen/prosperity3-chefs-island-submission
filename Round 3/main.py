from importlib import reload
from pathlib import Path
import sys
from prosperity3bt.__main__ import parse_algorithm

from training import backtest_strategy


def main():

    algorithm: Path = Path("Round 2/strategy.py")  # Path(Round 2/strategy.py)
    try:
        trader_module = parse_algorithm(algorithm)
    except ModuleNotFoundError as e:
        print(f"{algorithm} is not a valid algorithm file: {e}")
        sys.exit(1)
    if not hasattr(trader_module, "Trader"):
        print(f"Trader module does not expose a Trader class")
        sys.exit(1)
    # "1-1" is day one round 1 and "1", "2" is day one and two
    days = ["3-0"]

    def get_trader():
        reload(trader_module)
        trader = trader_module.Trader()
        trader.tte = 7
        return trader

    backtest_strategy(get_trader, days)

if __name__ == "__main__":
    main()