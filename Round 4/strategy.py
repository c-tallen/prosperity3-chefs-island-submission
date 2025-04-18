from typing import Dict, List
from datamodel import OrderDepth, TradingState, Order
import numpy as np
import jsonpickle

############# UTILITY FUNCTIONS #############


def get_mid_price(order_depth: OrderDepth) -> float:
    if not order_depth.buy_orders or not order_depth.sell_orders:
        return 0

    best_bid = max(order_depth.buy_orders.keys())
    best_ask = min(order_depth.sell_orders.keys())
    return (best_bid + best_ask) / 2


def place_order(orders: List[Order], product: str, order_depth: OrderDepth, volume: int):
    if volume > 0:  # Buying
        for price, available_volume in sorted(order_depth.sell_orders.items(), key=lambda x: x[0]):
            order_volume = min(volume, available_volume)
            if order_volume <= 0:
                break
            orders.append(Order(product, price, order_volume))
            volume -= order_volume
    elif volume < 0:  # Selling
        for price, available_volume in sorted(order_depth.buy_orders.items(), key=lambda x: -x[0]):
            order_volume = min(-volume, available_volume)
            if order_volume <= 0:
                break
            orders.append(Order(product, price, -order_volume))
            volume += order_volume


class Trader:
    def __init__(self):
        self.max_position = {
            "KELP": 50,
            "RAINFOREST_RESIN": 50,
            "SQUID_INK": 50,
            "CROISSANTS": 250,
            "JAMS": 350,
            "DJEMBES": 60,
            "PICNIC_BASKET1": 60,
            "PICNIC_BASKET2": 100,
            "VOLCANIC_ROCK": 400,
            "VOLCANIC_ROCK_VOUCHER_9500": 200,
            "VOLCANIC_ROCK_VOUCHER_9750": 200,
            "VOLCANIC_ROCK_VOUCHER_10000": 200,
            "VOLCANIC_ROCK_VOUCHER_10250": 200,
            "VOLCANIC_ROCK_VOUCHER_10500": 200,
        }
        self.base_volume = {
            "KELP": 2,
            "SQUID_INK": 5,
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
            if product == "KELP":
                self.trade_mean(product, result, state, traderData, window_size=50,
                                short_ma_window=5, z_threshold=1.0, max_hold=2)
            elif product == "SQUID_INK":
                self.trade_mean(product, result, state, traderData, window_size=50,
                                short_ma_window=3, z_threshold=1.5, max_hold=2)


        conversions = 0

        traderData = jsonpickle.encode(traderData)

        # Return the dict of orders
        # These possibly contain buy or sell orders
        # Depending on the logic above

        return result, conversions, traderData

    def trade_mean(self,
                   product: str,
                   result: Dict[str, List[Order]],
                   state: TradingState,
                   traderData: Dict,
                   window_size: int = 20,
                   short_ma_window: int = 5,
                   z_threshold: float = 1.0,
                   max_hold: int = 10) -> None:
        """
        Tick‐level mean‐reversion with proper z‐score on returns, fixed capacity math,
        exit‑first logic, and clean state updates.
        """
        # Parameters
        max_pos = self.max_position[product]
        base_vol = self.base_volume[product]
        od = state.order_depths[product]
        position = state.position.get(product, 0)

        # NBBO
        best_bid = max(od.buy_orders.keys(), default=0)
        best_ask = min(od.sell_orders.keys(), default=0)
        mid_price = (best_bid + best_ask) / 2
        if best_bid == 0 or best_ask == 0:
            return

        # --- update rolling mid‑price history ---
        hist = traderData.setdefault(f"mid_price_history_{product}", [])
        hist.append(mid_price)
        # trim to window_size
        if len(hist) > window_size:
            hist = hist[-window_size:]
        traderData[f"mid_price_history_{product}"] = hist

        # restore hold_ticks
        hold_ticks = traderData.get(f"hold_ticks_{product}", 0)

        orders: List[Order] = []

        # only run when we have enough history
        if len(hist) == window_size:
            # compute tick returns over the window
            rets = [(hist[i] - hist[i - 1]) / hist[i - 1] for i in range(1, window_size)]
            ret = rets[-1]
            mean_returns = np.mean(rets)
            sigma = np.std(rets)
            z_score = (ret - mean_returns) / sigma
            sma = np.mean(hist[-short_ma_window:])

            # --- EXIT logic (highest priority) ---
            exit_sig = False
            if position != 0:
                hold_ticks += 1
                # MA‐cross exit
                if position > 0 and mid_price >= sma:
                    exit_sig = True
                elif position < 0 and mid_price <= sma:
                    exit_sig = True
                # time‐based exit
                if hold_ticks >= max_hold:
                    exit_sig = True

            if exit_sig:
                # close full position
                if position > 0:
                    orders.append(Order(product, best_bid, -position))
                else:
                    orders.append(Order(product, best_ask, -position))
                # reset
                hold_ticks = 0

            else:
                # --- ENTRY logic ---
                # compute remaining capacity
                avail_long = max_pos - position  # how many more units we can add to a long
                avail_short = max_pos + position  # how many more units we can add to a short

                if sigma > 0:
                    # signal for short: ret > +z_threshold * sigma
                    if z_score > z_threshold and avail_short > 0:
                        vol = min(base_vol, avail_short)
                        orders.append(Order(product, best_bid, -vol))
                        position -= vol
                        hold_ticks = 0

                    # signal for long: ret < -z_threshold * sigma
                    elif z_score < -z_threshold and avail_long > 0:
                        vol = min(base_vol, avail_long)
                        orders.append(Order(product, best_ask, vol))
                        position += vol
                        hold_ticks = 0

        # save state back
        traderData[f"hold_ticks_{product}"] = hold_ticks
        # note: position in state.position is updated by the engine when orders fill
        result[product] = orders
