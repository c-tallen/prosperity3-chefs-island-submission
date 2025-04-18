from typing import Dict, List
from datamodel import OrderDepth, TradingState, Order
import random
import numpy as np
import math
import jsonpickle


def get_mid_price(order_depth: OrderDepth):
    best_bid = max(order_depth.buy_orders) if order_depth.buy_orders else 0
    best_ask = min(order_depth.sell_orders) if order_depth.sell_orders else 0
    return (best_bid + best_ask) / 2 if best_bid and best_ask else 0


class Trader:
    def __init__(self):
        self.min_spread_resin = 1  # Only trade when spread is wide enough
        self.trade_z = ["SQUID_INK",
                        "CROISSANTS",
                        "JAMS",
                        "DJEMBES",
                        "PICNIC_BASKET1",
                        "PICNIC_BASKET2",
                        "VOLCANIC_ROCK"]
    # ['SQUID_INK',
    #            'CROISSANTS', 'JAMS', 'DJEMBES',
    #            'PICNIC_BASKET1', 'PICNIC_BASKET2', 'VOLCANIC_ROCK']
        self.window_size = {'KELP': 60, 'RAINFOREST_RESIN': 135, 'SQUID_INK': 75,
            'CROISSANTS': 195, 'JAMS': 75, 'DJEMBES': 135,
            'PICNIC_BASKET1': 80, 'PICNIC_BASKET2': 100,
            'VOLCANIC_ROCK': 45}
        self.z_thresholds = {
                        'SQUID_INK': np.float64(1.4953422646095147), 'CROISSANTS': np.float64(1.5515227159233231),
                        'JAMS': np.float64(1.4295573458566482), 'DJEMBES': np.float64(1.4058881725010255),
                        'PICNIC_BASKET1': np.float64(1.9395004281671206),
                        'PICNIC_BASKET2': np.float64(1.7959808715408048),
                        'VOLCANIC_ROCK': np.float64(1.3340384282580345)}
        self.z_volume_factor = {
                           'SQUID_INK': np.float64(1.913149546246712), 'CROISSANTS': np.float64(1.9978046674627377),
                           'JAMS': np.float64(1.8638836009642188), 'DJEMBES': np.float64(1.4138544086592666),
                           'PICNIC_BASKET1': np.float64(1.270257281088458),
                           'PICNIC_BASKET2': np.float64(1.6005549422144165),
                           'VOLCANIC_ROCK': np.float64(1.6484660422686792)}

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
        self.base_volume = {
            "VOLCANIC_ROCK_VOUCHER_9500": np.float64(20.0),
            "VOLCANIC_ROCK_VOUCHER_9750": np.float64(20.0),
            "VOLCANIC_ROCK_VOUCHER_10000": np.float64(20.0),
            "VOLCANIC_ROCK_VOUCHER_10250": np.float64(5.0),
            "VOLCANIC_ROCK_VOUCHER_10500": np.float64(15.0),
        }
        self.threshold_iv_diff = {
            "VOLCANIC_ROCK_VOUCHER_9500": np.float64(0.001025408767243143),
            "VOLCANIC_ROCK_VOUCHER_9750": np.float64(0.001187687608594506),
            "VOLCANIC_ROCK_VOUCHER_10000": np.float64(0.001228180940748840),
            "VOLCANIC_ROCK_VOUCHER_10250": np.float64(0.004608008562835004),
            "VOLCANIC_ROCK_VOUCHER_10500": np.float64(0.025732498979012797),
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
            elif product == "RAINFOREST_RESIN":
                self.trade_rr(result, state, traderData)
            elif product in self.vouchers_strike_prices:
                self.calculate_iv(state, traderData, product)
            elif product ==  "VOLCANIC_ROCK":
                mid_price = get_mid_price(state.order_depths[product])
                traderData["mid_price_history_" + product] = [mid_price]
        print("traderData", traderData.get("mid_price_history_" + "VOLCANIC_ROCK", []))
        self.trade_options(result, state, traderData)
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

    def trade_z_score(self, result: Dict, state: TradingState, traderData: Dict, product: str):
        z_threshold = self.z_thresholds.get(product, 1.5)  # Default threshold if not set
        # Volume factor can scale orders based on the magnitude of z_score if desired
        volume_factor = self.z_volume_factor.get(product, 1)  # Default volume factor if not set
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
        mid_price = get_mid_price(order_depth)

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
        print("Length of vs and ms:", len(vs), len(ms))

        # Fit a parabola
        coeffs = np.polyfit(ms, vs, 2)
        # base_v = np.polyval(coeffs, 0)

        for key, data_points in data_points.items():
            order_depth: OrderDepth = state.order_depths[key]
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
                    if not (order_depth.buy_orders.keys()):
                        continue
                    best_bid = max(order_depth.buy_orders.keys())
                    available_volume = order_depth.buy_orders[best_bid]

                    trade_volume = min(available_volume, trade_volume, available_contracts)
                    if trade_volume > 0:
                        # A negative volume in the order implies a sell order
                        orders.append(Order(key, best_bid, -trade_volume))
                else:
                    best_ask = min(order_depth.sell_orders.keys())
                    available_volume = order_depth.sell_orders[best_ask]
                    trade_volume = min(available_volume, trade_volume, available_contracts)
                    # The option is underpriced, buy the option.
                    if trade_volume > 0:
                        orders.append(Order(key, best_ask, trade_volume))

            result[key] = orders

    def get_time_to_expiry(self, state: TradingState):
        # Calculate the time to expiration in years
        whole_day = 1_000_000  # Amount of ticks per day
        tte_ticks = whole_day * self.tte
        tte_ticks_left = tte_ticks - state.timestamp
        # Convert ticks to years
        return (tte_ticks_left / whole_day) / 365.0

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
