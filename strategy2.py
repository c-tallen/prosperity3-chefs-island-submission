from typing import Dict, List
from datamodel import OrderDepth, TradingState, Order
import jsonpickle




class Trader:
    def __init__(self):
        self.max_position = 20
        self.window_size = 20  # For moving average
        self.min_spread = 1  # Only trade when spread is wide enough

    def run(self, state: TradingState) -> Dict[str, List[Order]]:
        """
        Only method required. It takes all buy and sell orders for all symbols as an input,
        and outputs a list of orders to be sent
        """
        # Initialize the method output dict as an empty dict
        result = {}

        # Iterate over all the keys (the available products) contained in the order dephts
        for product in state.order_depths.keys():
            if product == "RAINFOREST_RESIN":
                continue
                self.trade_rr(result, state)
            elif product == "KELP":
                traderData = self.trade_kelp(result, state)

        conversions = 0

        # Return the dict of orders
        # These possibly contain buy or sell orders
        # Depending on the logic above

        return result, conversions, traderData
