from typing import Dict, List, Tuple
from datamodel import OrderDepth, TradingState, Order, Trade
import numpy as np
import math
import random
import jsonpickle


def get_vwap(order_depth: OrderDepth):
    total_volume_sell = 0
    price_sum_sell = 0
    total_volume_buy = 0
    price_sum_buy = 0
    items = 0

    # Buy orders is the bid
    for price, volume in sorted(order_depth.buy_orders.items(), key=lambda x: -x[0]):
        if items == 3:
            break
        items += 1
        price_sum_buy += price * volume
        total_volume_buy += volume
    items = 0

    # Sell orders is the ask
    for price, volume in sorted(order_depth.sell_orders.items(), key=lambda x: x[0]):
        if items == 3:
            break
        items += 1
        price_sum_sell += price * volume
        total_volume_sell += volume

    sell_vwap = price_sum_sell / total_volume_sell if total_volume_sell < 0 else 0
    bid_vwap = price_sum_buy / total_volume_buy if total_volume_buy > 0 else 0
    return bid_vwap, sell_vwap


def calculate_rsi(prices: list):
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
        self.trade_z = ["SQUID_INK",
                        "CROISSANTS",
                        "JAMS",
                        "DJEMBES",
                        "PICNIC_BASKET1",
                        "PICNIC_BASKET2",
                        "VOLCANIC_ROCK"]
        self.risk_alpha = {
            "CROISSANTS": 1,
            "JAMS": 1,
            "DJEMBES": 0.85,
            "PICNIC1": 0.56,
            "PICNIC2": 1,
            "VOLCANIC_ROCK": 0.92,
        }
        voucher_ws = 3
        self.window_size = {
            "CROISSANTS": 100,
            "JAMS": 180,
            "DJEMBES": 100,
            "PICNIC1": 100,
            "PICNIC2": 180,
            "VOLCANIC_ROCK": 45,
            "VOLCANIC_ROCK_VOUCHER_9500": voucher_ws,
            "VOLCANIC_ROCK_VOUCHER_9750": voucher_ws,
            "VOLCANIC_ROCK_VOUCHER_10000": voucher_ws,
            "VOLCANIC_ROCK_VOUCHER_10250": voucher_ws,
            "VOLCANIC_ROCK_VOUCHER_10500": voucher_ws
        }

        self.z_thresholds = {
            "CROISSANTS": float(1.30),
            "JAMS": float(1.847),
            "DJEMBES": float(1.23),
            "PICNIC1": float(0.88),
            "PICNIC2": float(1.10),
            "VOLCANIC_ROCK": float(1.05),
        }

        self.z_volume_factor = {
            "CROISSANTS": float(1.10414),
            "JAMS": float(1.185025),
            "DJEMBES": float(0.9054),
            "PICNIC1": float(0.9581),
            "PICNIC2": float(1.853),
            "VOLCANIC_ROCK": float(1.8344),
        }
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
        self.vouchers_strike_prices = {
            "VOLCANIC_ROCK_VOUCHER_9500": 9500,
            "VOLCANIC_ROCK_VOUCHER_9750": 9750,
            "VOLCANIC_ROCK_VOUCHER_10000": 10000,
            "VOLCANIC_ROCK_VOUCHER_10250": 10250,
            "VOLCANIC_ROCK_VOUCHER_10500": 10500
        }
        self.vouchers_strike_prices = {
            "VOLCANIC_ROCK_VOUCHER_9500": 9500,
            "VOLCANIC_ROCK_VOUCHER_9750": 9750,
            "VOLCANIC_ROCK_VOUCHER_10000": 10000,
            "VOLCANIC_ROCK_VOUCHER_10250": 10250,
            "VOLCANIC_ROCK_VOUCHER_10500": 10500
        }
        self.base_volume = {
            "VOLCANIC_ROCK_VOUCHER_9500": np.float64(20.0),
            "VOLCANIC_ROCK_VOUCHER_9750": np.float64(20.0),
            "VOLCANIC_ROCK_VOUCHER_10000": np.float64(20.0),
            "VOLCANIC_ROCK_VOUCHER_10250": np.float64(5.0),
            "VOLCANIC_ROCK_VOUCHER_10500": np.float64(15.0),
        }
        self.threshold_iv_diff = {
            "VOLCANIC_ROCK_VOUCHER_9500": np.float64(0.001025408767243143),
            "VOLCANIC_ROCK_VOUCHER_9750": np.float64(0.000187687608594506),
            "VOLCANIC_ROCK_VOUCHER_10000": np.float64(0.001228180940748840),
            "VOLCANIC_ROCK_VOUCHER_10250": np.float64(0.001608008562835004),
            "VOLCANIC_ROCK_VOUCHER_10500": np.float64(0.000732498979012797),
        }
        self.risk_aversion = {
            "VOLCANIC_ROCK_VOUCHER_9500": np.float64(1.6663591032497977),
            "VOLCANIC_ROCK_VOUCHER_9750": np.float64(1.4109533935939587),
            "VOLCANIC_ROCK_VOUCHER_10000": np.float64(0.6006972451792825),
            "VOLCANIC_ROCK_VOUCHER_10250": np.float64(1.6184327689719056),
            "VOLCANIC_ROCK_VOUCHER_10500": np.float64(1.747609585997943),
        }
        self.tte = 5

    def run(self, state: TradingState) -> Dict[str, List[Order]]:
        result = {}
        if not state.traderData:
            traderData = {}
        else:
            traderData = jsonpickle.decode(state.traderData)

        print(self.get_time_to_expiry(state))

        # Iterate over all the keys (the available products) contained in the order dephts
        for product in state.order_depths.keys():
            if product in self.vouchers_strike_prices.keys():
                self.calculate_iv(state, traderData, product)
            elif product in self.trade_z:
                self.trade_z_score(result, state, traderData, product)
            elif product == "RAINFOREST_RESIN":
                self.trade_rr(result, state, traderData)
            # elif product == "VOLCANIC_ROCK":
            #     bid_vwap, ask_vwap = get_vwap(state.order_depths[product])
            #     mid_price = int((bid_vwap + ask_vwap) / 2)
            #     traderData["mid_price_history_" + product] = [mid_price]
        # print("TRADER DATA:", traderData)
        for key, value in traderData.items():
            # Check if the length of the value is greater than 100
            if isinstance(value, list) and len(value) > 200:
                # If so, truncate it to the last 100 elements
                value = value[-200:]
        self.trade_options(result, state, traderData)
        conversions = 0

        # Return the dict of orders
        # These possibly contain buy or sell orders
        # Depending on the logic above
        # print("TRADER DATA:", traderData)
        traderData = jsonpickle.encode(traderData)
        return result, conversions, traderData

    def trade_rr(self, result: Dict, state: TradingState, traderData: Dict):
        product = "RAINFOREST_RESIN"
        # Retrieve the Order Depth containing all the market BUY and SELL orders
        order_depth: OrderDepth = state.order_depths[product]
        max_position = self.max_position[product]

        # Get all the buy/sell prices and the volumes
        # position_detailed = traderData.get("position_" + product, [])
        # print("position_detailed", position_detailed)
        # # Fetch new trades executed since last update
        # new_trades: List[List[int]] = get_accepted_trades(state.timestamp, state.own_trades.get(product, []))
        # print("new_trades", new_trades)
        # for t in new_trades:
        #     add_order_sorted(position_detailed, t[0], t[1])
        # traderData["position_" + product] = position_detailed
        # print("position_detailed", position_detailed)

        # Initialize the list of Orders to be sent as an empty list
        orders: list[Order] = []

        # Note that this value of 1 is just a dummy value, you should likely change it!
        acceptable_price = 10_000

        # current_price = get_weighted_mid_price(order_depth)
        position = state.position.get(product, 0)

        # If-statement checks if there are any SELL orders in the market
        if len(order_depth.sell_orders) > 0:
            order_depth.sell_orders = dict(sorted(order_depth.sell_orders.items(), key=lambda x: x[0]))
            for sell_price, sell_volume in order_depth.sell_orders.items():
                spread = min(acceptable_price - sell_price, 4)  # If spread is positive, we buy
                if spread <= 0:
                    break
                p = 1 - (4 - spread) / 1000  # Adjust the probability based on spread
                if random.random() < p:  # Buy with a certain probability
                    print("BUY", str(-sell_volume) + "x", sell_price)
                    max_buy = max_position - position
                    if max_buy < 0:
                        max_buy = 0
                    order_volume = min(-sell_volume, max_buy)
                    if order_volume == 0:
                        break
                    assert order_volume > 0, "Order volume should be positive"
                    position += order_volume
                    orders.append(Order(product, sell_price, order_volume))

        if len(order_depth.buy_orders) != 0:
            order_depth.buy_orders = dict(sorted(order_depth.buy_orders.items(), key=lambda x: -x[0]))
            for buy_price, buy_volume in order_depth.buy_orders.items():
                spread = min(buy_price - acceptable_price, 4)  # If spread is positive, we sell
                if spread <= 0:
                    break
                p = 1 - (4 - spread) / 10000  # Adjust the probability based on spread
                if random.random() < p:  # Buy with a certain probability
                    print("SELL", str(-buy_volume) + "x", buy_price)
                    max_sell = max_position + position
                    if max_sell < 0:
                        max_sell = 0
                    order_volume = min(buy_volume, max_sell)
                    if order_volume == 0:
                        break
                    assert order_volume > 0, "Order volume should be positive"
                    position -= order_volume
                    orders.append(Order(product, buy_price, -order_volume))

        # Add all the above the orders to the result dict
        result[product] = orders

    def trade_z_score(self, result: Dict, state: TradingState, traderData: Dict, product: str):
        # z-threshold for given commodities
        z_threshold = self.z_thresholds.get(product, 1)
        volume_factor = self.z_volume_factor.get(product, 1)
        risk_alpha = self.risk_alpha.get(product, 0.5)
        window_size = self.window_size.get(product, 20)

        order_depth: OrderDepth = state.order_depths[product]
        max_position = self.max_position[product]

        # Retrieve previous mid-price, bid, and ask price history and add the current prices
        prev_prices = traderData.get("mid_price_history_" + product, [])
        # prev_bid_prices = traderData.get("bid_price_history_" + product, [])
        # prev_ask_prices = traderData.get("ask_price_history_" + product, [])
        bid_vwap, ask_vwap = get_vwap(order_depth)
        mid_price = int((bid_vwap + ask_vwap) / 2)
        # print(order_depth)
        # print("bid_vwap", bid_vwap, "ask_vwap", ask_vwap)
        # prev_bid_prices.append(bid_vwap)
        # prev_ask_prices.append(ask_vwap)
        prev_prices.append(mid_price)
        # print("prev_prices", prev_prices)

        # Keep only the last N prices defined by window_size
        # if len(prev_bid_prices) > window_size:
        #     prev_bid_prices = prev_bid_prices[-window_size:]
        # if len(prev_ask_prices) > window_size:
        #     prev_ask_prices = prev_ask_prices[-window_size:]
        if len(prev_prices) > window_size:
            prev_prices = prev_prices[-window_size:]
        # traderData["bid_price_history_" + product] = prev_bid_prices
        # traderData["ask_price_history_" + product] = prev_ask_prices
        traderData["mid_price_history_" + product] = prev_prices

        # Get all the buy/sell prices and the volumes
        position_detailed = traderData.get("position_" + product, [])
        # Fetch new trades executed since last update
        new_trades: List[Tuple[int, int]] = get_accepted_trades(state.timestamp, state.own_trades.get(product, []))
        add_orders_sorted(position_detailed, new_trades)
        traderData["position_" + product] = position_detailed
        # print(position_detailed)

        orders: list[Order] = []

        if len(prev_prices) >= window_size:
            assert len(prev_prices) == window_size
            spread_price = ask_vwap - bid_vwap
            # bid_moving_average = sum(prev_bid_prices) / window_size
            # ask_moving_average = sum(prev_ask_prices) / window_size
            moving_avg = sum(prev_prices) / window_size
            std_dev = np.std(prev_prices)
            # bid_std = np.std(prev_bid_prices)
            # ask_std = np.std(prev_ask_prices)

            # Only calculate the z score if std_dev is non-zero
            if std_dev != 0:
                z_score = (mid_price - moving_avg) / std_dev
                # print("z_score", z_score)
                # bid_z_score = (bid_vwap - bid_moving_average) / bid_std  # Lower (technically)
                # ask_z_score = (ask_vwap - ask_moving_average) / ask_std  # Higher

                # Sell if the z score is above the threshold (price too high, so expect a reversion downwards)
                if z_score > z_threshold:
                    trade_volume = int(volume_factor * abs(z_score))
                    # Cap the volume based on the current position and max position
                    # max position is positive and position is also positive if long else negative
                    # max_position = 50 and position = 20, then we can sell 70
                    max_sell_allowed = max_position + state.position.get(product, 0)
                    # print("max_sell_allowed", max_sell_allowed)
                    # Get the volume of orders that are profitable to sell and adjust the trade volume
                    profitable_sell = get_profitable_volume(position_detailed, bid_vwap, selling=True)
                    # print("profitable_sell", profitable_sell, "bid_vwap", bid_vwap)
                    if trade_volume > profitable_sell:
                        trade_volume = int((1 - risk_alpha) * profitable_sell + risk_alpha * trade_volume)

                    trade_volume = min(max_sell_allowed, trade_volume)
                    if trade_volume > 0:
                        # A negative volume in the order implies a sell order
                        # orders.append(Order(product, best_bid, -trade_volume))
                        place_order(orders, product, order_depth, -trade_volume)

                # Buy if the z score is below the negative threshold (price too low, expect a reversion upwards)
                elif z_score < -z_threshold:
                    trade_volume = int(volume_factor * abs(z_score))
                    # Cap the volume based on the current position and max position
                    max_buy_allowed = max_position - state.position.get(product, 0)
                    # assert max_buy_allowed > 0
                    profitable_buy = get_profitable_volume(position_detailed, ask_vwap, selling=False)
                    if trade_volume > profitable_buy:
                        trade_volume = int((1 - risk_alpha) * profitable_buy + risk_alpha * trade_volume)

                    trade_volume = min(max_buy_allowed, trade_volume)
                    if trade_volume > 0:
                        # orders.append(Order(product, best_ask, trade_volume))
                        place_order(orders, product, order_depth, trade_volume)
        # Append the orders for the product to the result dict
        result[product] = orders

    def calculate_iv(self, state: TradingState, traderData: Dict, product: str):
        window_size = self.window_size.get(product, 1)
        strike_price = self.vouchers_strike_prices.get(product, 0)
        underlying_product_prices = traderData.get("mid_price_history_" + "VOLCANIC_ROCK", [])
        if underlying_product_prices:
            spot_price = int(underlying_product_prices[-1])
        else:
            return

        # Retrieve the Order Depth containing all the market BUY and SELL orders
        order_depth: OrderDepth = state.order_depths[product]
        bid_vwap, sell_vwap = get_vwap(order_depth)
        mid_price = (bid_vwap + sell_vwap) / 2

        # Compute the current IV and moneyness
        # m_t = log(K / St) / sqrt(TTE)
        # v_t = BlackScholes ImpliedVol(St, Vt, K, TTE)
        m = np.log(strike_price / spot_price) / np.sqrt(self.get_time_to_expiry(state))
        v = implied_volatility_call(spot_price, strike_price, self.get_time_to_expiry(state), 0, mid_price)
        vtmt = traderData.get("v_t_m_t", {})
        if product not in vtmt:
            vtmt[product] = []
        vtmt[product].append((v, m, mid_price))
        if len(vtmt[product]) > window_size:
            vtmt[product] = vtmt[product][-window_size:]
        traderData["v_t_m_t"] = vtmt

    def trade_options(self, result, state, traderData):
        underlying_product_prices = traderData.get("mid_price_history_" + "VOLCANIC_ROCK", [])
        if underlying_product_prices:
            current_asset_price = underlying_product_prices[-1]
        else:
            return
        # Unpack the list of v_t, m_t tuples and fit a parabola
        data_points = traderData.get("v_t_m_t", {})
        if not data_points:
            return
        vs, ms, _ = zip(*[item for sublist in data_points.values() for item in sublist])
        assert len(vs) == len(ms), "Mismatch in lengths of vs and ms"
        assert len(vs) > 2, "Not enough data points to fit a parabola"
        # print("Length of vs and ms:", len(vs), len(ms))

        # Fit a parabola
        coeffs = np.polyfit(ms, vs, 2)
        # base_v = np.polyval(coeffs, 0)

        for key, data_points in data_points.items():
            data_point = data_points[-1]  # Get the last data point for this product
            # Key is the product name; get the strike price for this option.
            strike_price = self.vouchers_strike_prices[key]

            # Unpack the data point, which contains (current IV, current moneyness, current option price).
            current_iv = data_point[0]
            current_m = data_point[1]
            current_option_price = data_point[2]

            # Compute the theoretical implied volatility for this moneyness from your fitted parabola.
            theoretical_v = np.polyval(coeffs, current_m)

            # Parameters to compute the ideal trade volume based on the signal strength.
            base_volume = self.base_volume.get(key, 1)
            max_volume = 100  # A hard cap on volume per order.
            threshold_iv_diff = self.threshold_iv_diff.get(key, 0.05)  # Minimum IV difference considered significant.
            risk_aversion_factor = self.risk_aversion.get(key, 1)
            orders: List[Order] = []
            # Only take action if there is a significant deviation (here, 0.05 is our threshold).
            if abs(current_iv - theoretical_v) > threshold_iv_diff:

                price_black_scholes = black_scholes_call_price(current_asset_price, strike_price,
                                                               self.get_time_to_expiry(state), 0, theoretical_v)

                # Calculate the difference in IV (edge) for scaling purposes.
                iv_diff = theoretical_v - current_iv  # positive if option is underpriced, negative if overpriced

                full_capacity = self.max_position[key]
                # available_contracts: current remaining capacity to trade
                if iv_diff > 0:
                    # We buy
                    available_contracts = full_capacity - state.position.get(key, 0)
                else:
                    available_contracts = full_capacity + state.position.get(key, 0)

                volume_multiplier = abs(iv_diff) / threshold_iv_diff
                ideal_volume = base_volume * risk_aversion_factor * volume_multiplier
                ideal_volume = min(max_volume, ideal_volume)
                trade_volume = int(max(1, round(ideal_volume * (available_contracts / full_capacity))))

                if current_option_price > price_black_scholes:
                    # The option is overpriced, sell the option
                    place_order(orders, key, state.order_depths[key], -trade_volume)
                else:
                    # The option is underpriced, buy the option.
                    place_order(orders, key, state.order_depths[key], trade_volume)

            result[key] = orders

    def get_time_to_expiry(self, state:TradingState):
        # Calculate the time to expiration in years
        whole_day = 1_000_000  # Amount of ticks per day
        tte_ticks = whole_day * self.tte
        tte_ticks_left = tte_ticks - state.timestamp
        # Convert ticks to years
        return (tte_ticks_left / whole_day) / 365.0


def binary_search_left(lst: List[int], target: int) -> int:
    lo, hi = 0, len(lst)
    while lo < hi:
        mid = (lo + hi) // 2
        if lst[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def add_orders_sorted(sorted_orders: List[List[int]], new_orders: List[Tuple[int, int]]) -> List[List[int]]:
    """
    Adds a batch of (price, volume) orders from new_orders to sorted_orders efficiently.

    The function assumes that sorted_orders is maintained either as long orders or short orders:
      - For long orders (is_short==False): orders are sorted in ascending order of price.
      - For short orders (is_short==True): orders are sorted in descending order of price.

    The logic applies:
      * When adding a negative volume (sell order):
            - If sorted_orders represents a short position (is_short True),
              then the new order is inserted by price (descending) using bisect.
            - Otherwise (long orders), the new sell order is used to reduce volumes
              starting from the lowest price orders (i.e. first element in ascending order).
      * When adding a positive volume (buy order):
            - If sorted_orders represents a short position, the buy order is used to
              cover the short orders starting from the highest-price orders (first element).
            - Otherwise, the new order is inserted (via bisect) in ascending order by price.

    Parameters:
        sorted_orders: List of current orders as mutable [price, volume] pairs.
        new_orders: List of new orders (price, volume) pairs to incorporate.

    Returns:
        The updated sorted_orders list.
    """
    # Determine order type from the current sorted orders.
    is_short = bool(sorted_orders) and (sorted_orders[0][1] < 0)

    for price, volume in new_orders:
        # Process sell orders (volume negative)
        if volume < 0:
            if is_short:
                # In short mode, orders are sorted descending by price.
                # Use binary search with a transformed key (negated price) for efficient insertion.
                # Build a list of keys on the fly.
                keys = [-order[0] for order in sorted_orders]
                index = binary_search_left(keys, -price)
                sorted_orders.insert(index, [price, volume])
            else:
                # For long orders, a sell order reduces volume from the smallest price order,
                # which is at index 0 since orders are in ascending order.
                while sorted_orders and volume < 0:
                    current_volume = sorted_orders[0][1]
                    # If the order at index 0 has enough volume to absorb the sell.
                    if current_volume + volume > 0:
                        sorted_orders[0][1] += volume  # volume is negative, so this subtraction reduces quantity.
                        volume = 0
                    else:
                        volume += current_volume
                        # Remove the fully matched order.
                        sorted_orders.pop(0)
                # If some sell volume still remains unmatched, append it.
                if volume < 0:
                    sorted_orders.append([price, volume])
        # Process buy orders (volume positive)
        else:
            if is_short:
                # In short mode, a buy order (covering shorts) removes volume starting from the first element.
                # Because sorted_orders are ordered descending by price, the first element represents the highest-priced short.
                while sorted_orders and volume > 0:
                    current_volume = sorted_orders[0][1]
                    # current_volume is negative. If the buy volume is not enough to fully cover,
                    # add it to the existing order.
                    if current_volume + volume < 0:
                        sorted_orders[0][1] += volume
                        volume = 0
                    else:
                        # The buy order fully covers the current short order.
                        volume -= -sorted_orders[0][1]  # subtract the absolute short volume.
                        sorted_orders.pop(0)
                # Append any remaining buy volume if not matched.
                if volume > 0:
                    sorted_orders.append([price, volume])
            else:
                # For long orders, insert the buy order in ascending order by price using binary search.
                keys = [order[0] for order in sorted_orders]
                index = binary_search_left(keys, price)
                sorted_orders.insert(index, [price, volume])
    return sorted_orders


def get_profitable_volume(sorted_orders: List[List[int]], price: int, selling: bool = True):
    if not sorted_orders:
        return 10_000
    # This function returns the total volume of orders below a certain price if selling and above when buying
    total_volume = 0
    for order_price, order_volume in sorted_orders:
        if selling and order_price <= price:
            total_volume += order_volume
        elif not selling and order_price >= price:
            total_volume += order_volume
        else:
            break
    return total_volume


def get_accepted_trades(timestamp: int, trades: List[Trade]) -> List[Tuple[int, int]]:
    accepted_trades: List[Tuple[int, int]] = []
    for trade in trades:
        if trade.timestamp == timestamp - 100:
            price = trade.price
            vol = trade.quantity
            if trade.seller:
                vol = -vol
            accepted_trades.append((price, vol))
    return accepted_trades

def norm_pdf(x):
    return 1.0 / np.sqrt(2 * np.pi) * np.exp(-0.5 * x ** 2)


def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / np.sqrt(2)))


def black_scholes_call_price(spot_price, strike_price, tte, rr, sigma):
    """
    Parameters:
      spot_price     : Current asset price
      strike_price     : Option strike price
      tte     : Time to expiration
      rr     : Risk-free interest rate (annualized)
      sigma : Volatility of the underlying asset (annualized)
    """
    sigma = min(sigma, 100.0)
    d1 = (np.log(spot_price / strike_price) + (rr + 0.5 * sigma ** 2) * tte) / (sigma * np.sqrt(tte))
    d2 = d1 - sigma * np.sqrt(tte)
    if rr == 0:
        return spot_price * norm_cdf(d1) - strike_price * norm_cdf(d2)
    return spot_price * norm_cdf(d1) - strike_price * np.exp(-rr * tte) * norm_cdf(d2)


def vega(spot_price, strike_price, tte, rr, sigma):
    """
    Parameters:
      spot_price     : Current asset price
      strike_price     : Option strike price
      tte     : Time to expiration in years
      rr     : Risk-free interest rate
      sigma : Volatility of the underlying asset (current guess)
    """
    sigma = min(sigma, 100.0)
    d1 = (np.log(spot_price / strike_price) + (rr + 0.5 * sigma ** 2) * tte) / (sigma * np.sqrt(tte))
    return spot_price * norm_pdf(d1) * np.sqrt(tte)


def implied_volatility_call(spot_price, strike_price, tte, rr, market_price, tol=1e-6, max_iterations=100):
    """
    Parameters:
      spot_price            : Current asset price
      strike_price            : Option strike price
      tte            : Time to expiration in years
      rr            : Risk-free interest rate
      market_price : Observed market price of the call option
      tol          : Tolerance for convergence (default: 1e-6)
      max_iterations: Maximum iterations to attempt (default: 100)
    """
    sigma = 0.2  # initial guess (20% volatility)
    for i in range(max_iterations):
        price = black_scholes_call_price(spot_price, strike_price, tte, rr, sigma)
        diff = price - market_price

        if abs(diff) < tol:
            return sigma

        # Update sigma using Newton-Raphson
        vega_value = vega(spot_price, strike_price, tte, rr, sigma)
        if vega_value == 0:
            vega_value = 1e-6
        sigma = sigma - diff / vega_value
        if sigma <= 0:
            sigma = 0.001

    return sigma