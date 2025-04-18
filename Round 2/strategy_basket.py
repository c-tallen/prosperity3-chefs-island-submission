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
        self.picnic_goods = ["CROISSANTS", "JAMS", "DJEMBES"]
        self.baskets = {
            "PICNIC_BASKET1": {
                "CROISSANTS": 6,
                "JAMS": 2,
                "DJEMBES": 1
            },
            "PICNIC_BASKET2": {
                ""
            }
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
            if product in self.baskets:
                self.trade_basket(result, state, traderData)

        conversions = 0

        # Enocde the traderData back to JSON
        for key, value in traderData.items():
            # Check if the length of the value is greater than 100
            if isinstance(value, list) and len(value) > 200:
                # If so, truncate it to the last 100 elements
                value = value[-200:]
        traderData = jsonpickle.encode(traderData)

        # Return the dict of orders
        # These possibly contain buy or sell orders
        # Depending on the logic above

        return result, conversions, traderData


    def trade_basket(self, product:str, result: Dict, state: TradingState, traderData: Dict):
        od = state.order_depths[product]
        basket_price = get_mid_price(od)
        threshold = 2

        fair_value = self.get_fair_basket_value(product, traderData)
        price_spread = fair_value - basket_price

        if price_spread > 2:
            # The basket is undervalued
            pass
        elif price_spread < -2:
            # The basket is overvalued
            pass


    def get_fair_basket_value(self, product, traderData):
        assert product in self.baskets
        fair_value = 0
        for component in self.baskets.get(product, []):
            c_price = traderData[f"mid_prices_{component}"]
            fair_value += c_price
        return fair_value
