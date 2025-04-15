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

    def trade_rr(self, result: Dict, state: TradingState):
        product = "RAINFOREST_RESIN"
        # Retrieve the Order Depth containing all the market BUY and SELL orders
        order_depth: OrderDepth = state.order_depths[product]

        # Initialize the list of Orders to be sent as an empty list
        orders: list[Order] = []

        # Note that this value of 1 is just a dummy value, you should likely change it!
        acceptable_price = 10_000

        # If statement checks if there are any SELL orders in the market
        if len(order_depth.sell_orders) > 0:

            best_ask = min(order_depth.sell_orders.keys())
            best_ask_volume = order_depth.sell_orders[best_ask]

            if best_ask < acceptable_price:
                print("BUY", str(-best_ask_volume) + "x", best_ask)
                orders.append(Order(product, best_ask, -best_ask_volume))

        if len(order_depth.buy_orders) != 0:
            best_bid = max(order_depth.buy_orders.keys())
            best_bid_volume = order_depth.buy_orders[best_bid]
            if best_bid > acceptable_price:
                print("SELL", str(best_bid_volume) + "x", best_bid)
                orders.append(Order(product, best_bid, -best_bid_volume))

        # Add all the above the orders to the result dict
        result[product] = orders

    def trade_kelp(self, result: Dict, state: TradingState):
        product = "KELP"
        order_depth: OrderDepth = state.order_depths[product]

        # --- Mid-price history ---
        if state.traderData:
            mid_price_history = jsonpickle.decode(state.traderData)
        else:
            mid_price_history = []

        mid_price = self.get_mid_price(order_depth)
        if mid_price > 0:
            mid_price_history.append(mid_price)
        if len(mid_price_history) > self.window_size:
            mid_price_history = mid_price_history[-self.window_size:]

        # --- Calculate fair value ---
        if len(mid_price_history) == 0:
            fair_value = mid_price  # fallback
        else:
            fair_value = sum(mid_price_history) / len(mid_price_history)

        orders: List[Order] = []
        position = state.position.get(product, 0)

        # --- Market making logic ---
        if order_depth.sell_orders:
            best_ask = min(order_depth.sell_orders)
            best_ask_volume = -order_depth.sell_orders[best_ask]
            spread = fair_value - best_ask
            if spread > self.min_spread and position < self.max_position:
                buy_qty = min(best_ask_volume, self.max_position - position)
                orders.append(Order(product, best_ask, buy_qty))

        if order_depth.buy_orders:
            best_bid = max(order_depth.buy_orders)
            best_bid_volume = order_depth.buy_orders[best_bid]
            spread = best_bid - fair_value
            if spread > self.min_spread and position > -self.max_position:
                sell_qty = min(best_bid_volume, position + self.max_position)
                orders.append(Order(product, best_bid, -sell_qty))

        result[product] = orders
        traderData = jsonpickle.encode(mid_price_history)

        return traderData

    def get_mid_price(self, order_depth: OrderDepth):
        best_bid = max(order_depth.buy_orders) if order_depth.buy_orders else 0
        best_ask = min(order_depth.sell_orders) if order_depth.sell_orders else 0
        return (best_bid + best_ask) / 2 if best_bid and best_ask else 0

    def calculate_rsi(self, prices: list):
        gains, losses = 0, 0
        for i in range(1, len(prices)):
            diff = prices[i] - prices[i - 1]
            if diff > 0:
                gains += diff
            else:
                losses -= diff  # diff is negative

        avg_gain = gains / 14
        avg_loss = losses / 14
        if avg_loss == 0:
            return 100  # Avoid division by zero
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi


