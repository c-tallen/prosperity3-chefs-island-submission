import sys
import itertools
from importlib import reload
from pathlib import Path
from typing import Any, Callable
from hyperopt import fmin, tpe, hp, Trials

from prosperity3bt.runner import run_backtest
from prosperity3bt.__main__ import parse_algorithm, parse_data, parse_days, parse_out
from prosperity3bt.models import TradeMatchingMode, BacktestResult


# algorithm: Annotated[Path, Argument(help="Path to the Python file containing the algorithm to backtest.", show_default=False, exists=True, file_okay=True, dir_okay=False, resolve_path=True)],
    # days: Annotated[list[str], Argument(help="The days to backtest on. <round>-<day> for a single day, <round> for all days in a round.", show_default=False)],
    # merge_pnl: Annotated[bool, Option("--merge-pnl", help="Merge profit and loss across days.")] = False,
    # vis: Annotated[bool, Option("--vis", help="Open backtest results in https://jmerle.github.io/imc-prosperity-3-visualizer/ when done.")] = False,
    # out: Annotated[Optional[Path], Option(help="File to save output log to (defaults to backtests/<timestamp>.log).", show_default=False, dir_okay=False, resolve_path=True)] = None,
    # no_out: Annotated[bool, Option("--no-out", help="Skip saving output log.")] = False,
    # data: Annotated[Optional[Path], Option(help="Path to data directory. Must look similar in structure to https://github.com/jmerle/imc-prosperity-3-backtester/tree/master/prosperity3bt/resources.", show_default=False, exists=True, file_okay=False, dir_okay=True, resolve_path=True)] = None,
    # print_output: Annotated[bool, Option("--print", help="Print the trader's output to stdout while it's running.")] = False,
    # match_trades: Annotated[TradeMatchingMode, Option(help="How to match orders against market trades. 'all' matches trades with prices equal to or worse than your quotes, 'worse' matches trades with prices worse than your quotes, 'none' does not match trades against orders at all.")] = TradeMatchingMode.all,
    # no_progress: Annotated[bool, Option("--no-progress", help="Don't show progress bars.")] = False,
    # original_timestamps: Annotated[bool, Option("--original-timestamps", help="Preserve original timestamps in output log rather than making them increase across days.")] = False,
    # version: Annotated[bool, Option("--version", "-v", help="Show the program's version number and exit.", is_eager=True, callback=version_callback)] = False,




def main():
    products = [
        # "KELP",
        # "RAINFOREST_RESIN",
        # # "SQUID_INK",
        # "CROISSANTS",
        # "JAMS",
        # "DJEMBES",
        # "PICNIC_BASKET1",
        # "PICNIC_BASKET2",
        # "VOLCANIC_ROCK",
        "VOLCANIC_ROCK_VOUCHER_9500",
        "VOLCANIC_ROCK_VOUCHER_9750",
        "VOLCANIC_ROCK_VOUCHER_10000",
        "VOLCANIC_ROCK_VOUCHER_10250",
        "VOLCANIC_ROCK_VOUCHER_10500"

    ]
    algorithm: Path = Path("Round 3/strategy_v2.py")  # Path(Round 2/strategy.py)
    try:
        trader_module = parse_algorithm(algorithm)
    except ModuleNotFoundError as e:
        print(f"{algorithm} is not a valid algorithm file: {e}")
        sys.exit(1)
    if not hasattr(trader_module, "Trader"):
        print(f"Trader module does not expose a Trader class")
        sys.exit(1)
    # "1-1" is day one round 1 and "1", "2" is day one and two
    days = ["3"]

    train_options(days, products, trader_module)


def train_z_score(days, products, trader_module):
    # Define the search space.
    space = {
        'window_size': hp.quniform('window_size', 40, 300, 15),
        'z_thresholds': hp.uniform('z_thresholds', 1, 1.5),
        'z_volume_factor': hp.uniform('z_volume_factor', 1, 2),
        'risk_alpha': hp.uniform('risk_alpha', 0.0, 1.0),
    }
    for product in products:
        space['trade_z'] = hp.choice('trade_z', [product])
        print(f"Optimizing for {product}-------------------------------")
        objective: Callable = get_objective(product, trader_module, days)

        trials = Trials()
        best = fmin(
            fn=objective,
            space=space,
            algo=tpe.suggest,
            max_evals=50,
            trials=trials
        )

        print("Best parameters found for :", product, best)
        print("----------------------------------------------------")


def train_options(days, products, trader_module):
    # self.base_volume = {}
    # self.threshold_iv_diff = {}
    # self.risk_aversion = {}
    space = {
        "base_volume": hp.quniform('base_volume', 1, 20, 5),
        "threshold_iv_diff": hp.uniform('threshold_iv_diff', 0.001, 0.06),
        "risk_aversion": hp.uniform('risk_aversion', 0.1, 2.0),
    }
    for product in products:
        print(f"Optimizing for {product}-------------------------------")
        objective: Callable = get_objective_options(product, trader_module, days)

        trials = Trials()
        best = fmin(
            fn=objective,
            space=space,
            algo=tpe.suggest,
            max_evals=50,
            trials=trials
        )

        print("Best parameters found for :", product, best)
        print("----------------------------------------------------")


def get_objective(product: str, trader_module: Any, days: list[str]) -> Callable:
    def objective(theta):
        params = {key: {product: value} for key, value in theta.items()}

        get_trader = get_trader_custom_params(trader_module, params)
        performance = backtest_strategy(get_trader, days)

        # Since hyperopt minimizes the objective, return negative performance.
        return -performance
    return objective


def get_objective_options(product: str, trader_module: Any, days: list[str]) -> Callable:
    def objective(theta):
        params = {key: {product: value} for key, value in theta.items()}

        get_trader = get_trader_custom_params(trader_module, params)
        performance = backtest_strategy(get_trader, days)

        # Since hyperopt minimizes the objective, return negative performance.
        return -performance
    return objective


def get_trader_custom_params(trader_module, params: dict[str, Any] = None):
    def get_new_trader():
        reload(trader_module)

        trader = trader_module.Trader()
        for key, value in params.items():
            if key == "window_size" or key == "base_volume":
                # Convert the value to an integer
                value = {k: int(v) for k, v in value.items()}
            setattr(trader, key, value)
        return trader
    return get_new_trader


def backtest_strategy(get_trader: Callable[[], object], days: list[str]) -> float | int:
    data = None  # Use the default data directory

    file_reader = parse_data(data)
    parsed_days = parse_days(file_reader, days)
    print_output = False
    match_trades = TradeMatchingMode.all  # TradeMatchingMode.all
    show_progress_bars = False
    results = []
    for round_num, day_num in parsed_days:
        print(f"Backtesting on round {round_num} day {day_num}")

        trader = get_trader()
        trader.tte = 8 - day_num
        print("Time to expiry:", trader.tte)

        result = run_backtest(
            trader,
            file_reader,
            round_num,
            day_num,
            print_output,
            match_trades,
            True,
            show_progress_bars,
        )

        results.append(result)

    if len(parsed_days) >= 1:
        return print_overall_summary(results)
    else:
        return 0


def print_overall_summary(results: list[BacktestResult]) -> float:
    print("Profit summary:")

    total_profit = 0
    for result in results:
        last_timestamp = result.activity_logs[-1].timestamp

        profit = 0
        for row in reversed(result.activity_logs):
            if row.timestamp != last_timestamp:
                break

            profit += row.columns[-1]

        print(f"Round {result.round_num} day {result.day_num}: {profit:,.0f}")
        total_profit += profit

    print(f"Total profit: {total_profit:,.0f}")
    return total_profit / len(results)


if __name__ == "__main__":
    main()
