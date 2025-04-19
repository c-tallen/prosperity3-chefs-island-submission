from typing import Dict, List
from datamodel import OrderDepth, TradingState, Order
import random
import numpy as np
import math
import jsonpickle


"""UTILITIES"""


def get_mid_price(order_depth: OrderDepth):
    best_bid = max(order_depth.buy_orders) if order_depth.buy_orders else 0
    best_ask = min(order_depth.sell_orders) if order_depth.sell_orders else 0
    return (best_bid + best_ask) / 2 if best_bid and best_ask else 0

def place_order(orders: List[Order], product: str, order_depth: OrderDepth, volume: int, price_lim: int = None):
    if volume > 0:  # Buying
        for price, available_volume in sorted(order_depth.sell_orders.items(), key=lambda x: x[0]):
            order_volume = min(volume, available_volume)
            if order_volume <= 0 or (price_lim is not None and price > price_lim):
                break
            orders.append(Order(product, price, order_volume))
            volume -= order_volume
    elif volume < 0:  # Selling
        for price, available_volume in sorted(order_depth.buy_orders.items(), key=lambda x: -x[0]):
            order_volume = min(-volume, available_volume)
            if order_volume <= 0 or (price_lim is not None and price < price_lim):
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
            "MAGNIFICENT_MACARONS": 75
        }
        self.picnic_goods = ["CROISSANTS", "JAMS", "DJEMBES"]
        self.basket_weights = {
            "PICNIC_BASKET1": {
                "CROISSANTS": 6,
                "JAMS": 3,
                "DJEMBES": 1
            },
            "PICNIC_BASKET2": {
                "CROISSANTS": 4,
                "JAMS": 2,
            }
        }
        self.volume_factor = {
            "PICNIC_BASKET1": 0.5,
            "PICNIC_BASKET2": 1,
        }
        self.levels = {
            "KELP": 4,
            "MAGNIFICENT_MACARONS": 3
        }
        self.window_size = {
            "CROISSANTS": 50,
            "JAMS": 50,
            "DJEMBES": 50,
            "KELP": 10,
            "RAINFOREST_RESIN": 50,
            "SQUID_INK": 50,
            "MAGNIFICENT_MACARONS": 50,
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
            if product in self.levels.keys():
                self.market_make(product, state, result, traderData)
            # if product in self.picnic_goods:
            #     mid_price = get_mid_price(state.order_depths[product])
            #     if product not in traderData:
            #         traderData[product] = []
            #     traderData[product].append(mid_price)
            #     if len(traderData[product]) > 50:
            #         traderData[product] = traderData[product][-50:]

        conversions = 0

        # Enocde the traderData back to JSON
        for key, value in traderData.items():
            # Check if the length of the value is greater than 100
            if isinstance(value, list) and len(value) > 50:
                # If so, truncate it to the last 100 elements
                value = value[-50:]
        traderData = jsonpickle.encode(traderData)

        # Return the dict of orders
        # These possibly contain buy or sell orders
        # Depending on the logic above

        return result, conversions, traderData

    def compute_imbalance(self, od: OrderDepth, levels: int) -> float:
        bids = sorted(od.buy_orders.items(), key=lambda x: x[0], reverse=True)[:levels]
        asks = sorted(od.sell_orders.items(), key=lambda x: x[0])[:levels]
        bid_vol = sum(v for _, v in bids)
        ask_vol = sum(v for _, v in asks)
        if bid_vol + ask_vol == 0:
            return 0.0
        return (bid_vol - ask_vol) / (bid_vol + ask_vol)

    def market_make(self, symbol, state, result, traderData):
        od = state.order_depths[symbol]
        if not od.buy_orders or not od.sell_orders:
            return

        best_bid, best_ask = max(od.buy_orders), min(od.sell_orders)

        imb = self.compute_imbalance(od, self.levels.get(symbol, 2))
        prev = traderData.get(f"imb_ewma_{symbol}", 0.0)
        a = 2 / (self.window_size[symbol] + 1)
        imb = a * imb + (1 - a) * prev
        traderData[f"imb_ewma_{symbol}"] = imb

        mm_vol = 20
        pos = state.position.get(symbol, 0)
        buy_vol = mm_vol
        sell_vol = mm_vol
        if imb > 0.3:
            buy_vol = max(1, int(mm_vol * (1 - imb)))
        elif imb < -0.3:
            sell_vol = max(1, int(mm_vol * (1 + imb)))
        # Check that position is not too large
        buy_vol = min(buy_vol, self.max_position[symbol] - pos)
        sell_vol = min(sell_vol, self.max_position[symbol] + pos)

        if best_ask >= best_bid:
            best_bid = best_ask - 1

        result[symbol] = [
            Order(symbol, price=best_bid, quantity=buy_vol),
            Order(symbol, price=best_ask, quantity=-sell_vol)
        ]
