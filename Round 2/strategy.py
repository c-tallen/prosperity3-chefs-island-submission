from typing import Dict, List
from datamodel import OrderDepth, TradingState, Order
import numpy as np
import jsonpickle


def get_mid_price(order_depth: OrderDepth):
    best_bid = max(order_depth.buy_orders) if order_depth.buy_orders else 0
    best_ask = min(order_depth.sell_orders) if order_depth.sell_orders else 0
    return (best_bid + best_ask) / 2 if best_bid and best_ask else 0


class Trader:
    def __init__(self):
        self.min_spread_resin = 1  # Only trade when spread is wide enough
        self.trade_z = {"SQUID_INK"}
        self.max_position = {
            "KELP": 50,
            "RAINFOREST_RESIN": 50,
            "SQUID_INK": 50,
            "CROISSANTS": 250,
            "JAMS": 350,
            "DJEMBES": 60,
            "PICNIC_BASKET1": 60,
            "PICNIC_BASKET2": 100
        }
        self.window_size = {
            "SQUID_INK": 50,
        }
        self.z_thresholds = {

        }
        self.volume_factor = {
        }

    def run(self, state: TradingState) -> Dict[str, List[Order]]:
        """
        Only method required. It takes all buy and sell orders for all symbols as an input,
        and outputs a list of orders to be sent
        """
        # Initialize the method output dict as an empty dict
        result = {}

        if state.traderData:
            traderData = jsonpickle.decode(state.traderData)
        else:
            traderData = {}

        # Iterate over all the keys (the available products) contained in the order dephts
        for product in state.order_depths.keys():
            if product in self.trade_z:
                self.trade_z_score(result, state, traderData, product)

        conversions = 0

        # Enocde the traderData back to JSON
        traderData = jsonpickle.encode(traderData)

        # Return the dict of orders
        # These possibly contain buy or sell orders
        # Depending on the logic above

        return result, conversions, traderData

    def trade_z_score(self, result: Dict, state: TradingState, traderData: Dict, product: str):
        z_threshold = self.z_thresholds.get(product, 1.5)  # Default threshold if not set
        # Volume factor can scale orders based on the magnitude of z_score if desired
        volume_factor = self.volume_factor.get(product, 1)  # Default volume factor if not set
        window_size = self.window_size.get(product, 20)

        order_depth: OrderDepth = state.order_depths[product]

        # Retrieve previous mid-price history and add the current mid-price
        prev_prices = traderData.get("mid_price_history_" + product, [])
        mid_price = get_mid_price(state.order_depths[product])
        prev_prices.append(mid_price)

        # Keep only the last N prices defined by window_size
        if len(prev_prices) > window_size:
            prev_prices = prev_prices[-window_size:]
        traderData["mid_price_history_" + product] = prev_prices
        assert len(prev_prices) <= window_size

        orders: list[Order] = []

        # Only proceed if we have enough data points
        if len(prev_prices) == window_size:
            # Compute the moving average
            moving_average = sum(prev_prices) / window_size
            # Compute the standard deviation; avoid division by zero later if it comes out as 0.
            std_dev = np.std(prev_prices)

            # Only calculate the z score if std_dev is non-zero
            if std_dev != 0:
                z_score = (mid_price - moving_average) / std_dev

                # Sell if the z score is above the threshold (price too high, so expect a reversion downwards)
                if z_score > z_threshold:
                    # Best bid is the highest price buyers are willing to pay
                    best_bid = max(order_depth.buy_orders.keys())
                    available_volume = order_depth.buy_orders[best_bid]
                    # Scale the volume based on the z score magnitude, if applicable
                    trade_volume = int(volume_factor * abs(z_score))
                    # Ensure we do not exceed the max position
                    # Assume max_position is 50 and position is 20, then we can sell 70
                    max_sell_allowed = self.max_position[product] + state.position.get(product, 0)
                    # Ensure we do not exceed the available volume
                    trade_volume = min(available_volume, trade_volume, max_sell_allowed)
                    if trade_volume > 0:
                        # A negative volume in the order implies a sell order
                        orders.append(Order(product, best_bid, -trade_volume))

                # Buy if the z score is below the negative threshold (price too low, expect a reversion upwards)
                elif z_score < -z_threshold:
                    # Best ask is the lowest price sellers are willing to accept
                    best_ask = min(order_depth.sell_orders.keys())
                    available_volume = order_depth.sell_orders[best_ask]
                    trade_volume = int(volume_factor * abs(z_score))
                    max_buy_allowed = self.max_position[product] - state.position.get(product, 0)
                    trade_volume = min(available_volume, trade_volume, max_buy_allowed)
                    if trade_volume > 0:
                        orders.append(Order(product, best_ask, trade_volume))
        # Append the orders for the product to the result dict
        result[product] = orders
