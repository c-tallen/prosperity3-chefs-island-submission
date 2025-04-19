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
        # for product in state.order_depths.keys():
        #     if product in self.basket_weights.keys():
        #         self.trade_basket(product, result, state, traderData)
        #     if product in self.picnic_goods:
        #         mid_price = get_mid_price(state.order_depths[product])
        #         if product not in traderData:
        #             traderData[product] = []
        #         traderData[product].append(mid_price)
        #         if len(traderData[product]) > 50:
        #             traderData[product] = traderData[product][-50:]
        conversions = self.trade_macarons(state, traderData, result)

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

    def trade_macarons(self, state, traderData: Dict, result: Dict) -> int:
        symbol = "MAGNIFICENT_MACARONS"
        conversions = 0
        CSI = 47.5

        max_position = self.max_position[symbol]
        od = state.order_depths[symbol]
        obs = state.observations.conversionObservations[symbol]
        sunlight = obs.sunlightIndex
        sugar_price = obs.sugarPrice

        market_price = get_mid_price(od) if od.buy_orders and od.sell_orders else None
        conversion_ask = obs.askPrice
        conversion_bid = obs.bidPrice
        import_tariff = obs.importTariff
        export_tariff = obs.exportTariff
        transport_fee = obs.transportFees

        # EWMA setup
        alpha_long = 2 / (1 + 400)
        alpha_short = 2 / (1 + 50)

        long_mu = traderData.get(f"long_mu_{symbol}", market_price or 0)
        long_var = traderData.get(f"long_var_{symbol}", 0.0)
        short_mu = traderData.get(f"short_mu_{symbol}", market_price or 0)
        short_var = traderData.get(f"short_var_{symbol}", 0.0)

        falling_sunlight = traderData.get("falling_sunlight", 0.0)
        prev_sunlight = traderData.get("prev_sunlight", sunlight)
        long = traderData.get("long", False)
        exit_long = traderData.get("exit_long", False)

        position = state.position.get(symbol, 0)
        orders = []

        # EWMA Updates
        if market_price is not None:
            long_mu_new = alpha_long * market_price + (1 - alpha_long) * long_mu
            long_var_new = alpha_long * (market_price - long_mu) ** 2 + (1 - alpha_long) * long_var
            short_mu_new = alpha_short * market_price + (1 - alpha_short) * short_mu
            short_var_new = alpha_short * (market_price - short_mu) ** 2 + (1 - alpha_short) * short_var

            traderData[f"long_mu_{symbol}"] = long_mu_new
            traderData[f"long_var_{symbol}"] = long_var_new
            traderData[f"short_mu_{symbol}"] = short_mu_new
            traderData[f"short_var_{symbol}"] = short_var_new
        else:
            long_mu_new, long_var_new = long_mu, long_var
            short_mu_new, short_var_new = short_mu, short_var

        # Sunlight trend tracking with decay
        if prev_sunlight > sunlight:
            falling_sunlight += 1

        traderData["falling_sunlight"] = falling_sunlight
        traderData["prev_sunlight"] = sunlight

        def z_score(price, mu, var):
            return (price - mu) / (math.sqrt(var) + 1e-5)

        if sunlight < CSI and falling_sunlight > 50:
            # Enter long trend-following mode
            long = True
            exit_long = False
            if od.sell_orders:
                best_ask = min(od.sell_orders)
                available_volume = od.sell_orders[best_ask]
                buy_volume = min(available_volume, max_position - position)
                if buy_volume > 0:
                    orders.append(Order(symbol, best_ask, buy_volume))

        elif long and sunlight > 50:
            exit_long = True

        if exit_long and market_price is not None:
            z = z_score(market_price, long_mu_new, long_var_new)
            if z > 2:
                # Enter short
                if od.buy_orders:
                    best_bid = max(od.buy_orders)
                    sell_volume = min(od.buy_orders[best_bid], max_position + position)
                    if sell_volume > 0:
                        orders.append(Order(symbol, best_bid, -sell_volume))
            elif z < -0.5:
                # Exit long
                if position > 0 and od.sell_orders:
                    best_ask = min(od.sell_orders)
                    orders.append(Order(symbol, best_ask, -position))
                exit_long = False

        elif not long and market_price is not None:
            z = z_score(market_price, short_mu_new, short_var_new)
            if z > 1 and od.buy_orders:
                best_bid = max(od.buy_orders)
                sell_volume = min(od.buy_orders[best_bid], max_position + position)
                if sell_volume > 0:
                    orders.append(Order(symbol, best_bid, -sell_volume))
            elif z < -1 and od.sell_orders:
                best_ask = min(od.sell_orders)
                buy_volume = min(od.sell_orders[best_ask], max_position - position)
                if buy_volume > 0:
                    orders.append(Order(symbol, best_ask, buy_volume))

        # Conversion logic with buffer
        if market_price is not None:
            if position > 0:
                conversion_value = conversion_bid - export_tariff - transport_fee
                if conversion_value > market_price:
                    conversions = min(-position, 10)
                    place_order(orders, symbol, od, -conversions)
            elif position < 0:
                conversion_cost = conversion_ask + import_tariff + transport_fee
                if conversion_cost < market_price:
                    conversions = min(-position, 10)
                    place_order(orders, symbol, od, conversions)

        result[symbol] = orders
        traderData["long"] = long
        traderData["exit_long"] = exit_long
        return conversions

    def trade_macarons_CSI(self, state: TradingState, traderData: Dict, result: Dict) -> int:
        symbol = "MAGNIFICENT_MACARONS"
        conversions = 0
        CSI = 59
        profit_buffer = 1.0
        max_position = self.max_position[symbol]

        # Data
        od = state.order_depths[symbol]
        obs = state.observations.conversionObservations[symbol]
        sunlight = obs.sunlightIndex
        sugar_price = obs.sugarPrice

        import_tariff = obs.importTariff
        export_tariff = obs.exportTariff
        transport_fee = obs.transportFees
        conversion_bid = obs.bidPrice
        conversion_ask = obs.askPrice

        position = state.position.get(symbol, 0)
        orders = []

        # Mid price
        if od.buy_orders and od.sell_orders:
            best_bid = max(od.buy_orders)
            best_ask = min(od.sell_orders)
            mid_price = (best_bid + best_ask) / 2
        else:
            return 0  # no market info

        # EWMA (fair value estimate)
        alpha = 2 / (1 + 100)
        mu = traderData.get(f"mu_{symbol}", mid_price)
        var = traderData.get(f"var_{symbol}", 0.0)

        mu_new = alpha * mid_price + (1 - alpha) * mu
        var_new = alpha * (mid_price - mu) ** 2 + (1 - alpha) * var

        traderData[f"mu_{symbol}"] = mu_new
        traderData[f"var_{symbol}"] = var_new

        def z_score(price, mu, var):
            return (price - mu) / (math.sqrt(var) + 1e-5)

        z = z_score(mid_price, mu_new, var_new)

        # ENTRY: Buy if sunlight is low
        if sunlight < CSI:
            if position < max_position:
                buy_volume = min(max_position - position, od.sell_orders[best_ask])
                if buy_volume > 0:
                    orders.append(Order(symbol, best_ask, buy_volume))

        # EXIT: Sell if price is significantly above fair value
        elif z > 2:
            if position > -max_position:
                sell_volume = min(max_position + position, od.buy_orders[best_bid])
                if sell_volume > 0:
                    orders.append(Order(symbol, best_bid, -sell_volume))

        # CONVERSION: only if more profitable than market
        if position > 0:
            conversion_value = conversion_bid - export_tariff - transport_fee
            if conversion_value > mid_price + profit_buffer:
                conversions = min(position, 10)
        elif position < 0:
            conversion_cost = conversion_ask + import_tariff + transport_fee
            if conversion_cost < mid_price - profit_buffer:
                conversions = min(-position, 10)

        result[symbol] = orders
        return conversions

