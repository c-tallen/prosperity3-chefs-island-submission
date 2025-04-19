from typing import Dict, List
from datamodel import OrderDepth, TradingState, Order
import numpy as np
import jsonpickle

### remove this
from black_scholes import implied_volatility_call, black_scholes_call_price, bs_delta

############# UTILITY FUNCTIONS #############


def get_mid_price(order_depth: OrderDepth) -> float:
    if not order_depth.buy_orders or not order_depth.sell_orders:
        return 0

    best_bid = max(order_depth.buy_orders.keys())
    best_ask = min(order_depth.sell_orders.keys())
    return (best_bid + best_ask) / 2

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
        },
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
            "MAGNIFICENT_MACARONS": 75,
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
        },
        win_size = 3
        self.window_size = {
            "VOLCANIC_ROCK_VOUCHER_9500": 3,
            "VOLCANIC_ROCK_VOUCHER_9750": 3,
            "VOLCANIC_ROCK_VOUCHER_10000": 3,
            "VOLCANIC_ROCK_VOUCHER_10250": 3,
            "VOLCANIC_ROCK_VOUCHER_10500": 3,
        }
        self.option_deltas = {}
        self.tte  = 5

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
            if product in self.vouchers_strike_prices:
                self.calculate_iv(state, traderData, product)
            elif product == "VOLCANIC_ROCK":
                mid_price = get_mid_price(state.order_depths[product])
                traderData["mid_price_history_" + product] = [mid_price]
        for key, value in traderData.items():
            # Check if the length of the value is greater than 100
            if isinstance(value, list) and len(value) > 200:
                # If so, truncate it to the last 100 elements
                value = value[-200:]
            traderData[key] = value
        self.trade_options(result, state, traderData)
        self.hedge(state, result)

        conversions = 0

        traderData = jsonpickle.encode(traderData)

        # Return the dict of orders
        # These possibly contain buy or sell orders
        # Depending on the logic above

        return result, conversions, traderData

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
        if v == np.float64('inf'):
            v = 1000
        vtmt = traderData.get("v_t_m_t", {})
        if product not in vtmt:
            vtmt[product] = []
        vtmt[product].append((v, m, mid_price))
        if len(vtmt[product]) > window_size:
            vtmt[product] = vtmt[product][-window_size:]
        traderData["v_t_m_t"] = vtmt

    def trade_options(self, result: Dict[str, List[Order]], state: TradingState, traderData: Dict) -> None:
        # 1. Get latest underlying spot
        underlying = "VOLCANIC_ROCK"
        hist_key = "mid_price_history_VOLCANIC_ROCK"
        spot_history = traderData.get(hist_key, [])
        if not spot_history:
            return
        S = spot_history[-1]

        # 2. Gather IV/moneyness points
        iv_points = traderData.get("v_t_m_t", {})
        flattened = [pt for series in iv_points.values() for pt in series]
        if len(flattened) < 3:
            return
        vs, ms, _ = zip(*flattened)

        # 3. Fit global quadratic: iv = a*m^2 + b*m + c
        coeffs = np.polyfit(ms, vs, 2)

        # 4. Loop through each option series
        for option_symbol, series in iv_points.items():
            current_iv, m, market_price = series[-1]
            K = self.vouchers_strike_prices[option_symbol]
            T = self.get_time_to_expiry(state)

            # 5. Theoretical IV from parabola
            iv_theoretical = np.polyval(coeffs, m)
            iv_diff = iv_theoretical - current_iv
            if abs(iv_diff) < self.threshold_iv_diff.get(option_symbol, 0.05):
                result[option_symbol] = []
                continue

            # 6. BS theoretical price at iv_theoretical
            strike = float(K)
            bs_price = black_scholes_call_price(S, strike, T, 0.0, iv_theoretical)

            # 7. Determine trade side and capacity
            pos   = state.position.get(option_symbol, 0)
            cap   = self.max_position.get(option_symbol, 0)
            side  = 'buy' if iv_diff > 0 else 'sell'
            avail = (cap - pos) if iv_diff > 0 else (cap + pos)
            if avail <= 0:
                result[option_symbol] = []
                continue

            base = self.base_volume.get(option_symbol, 1)
            rv_factor = 1
            thresh    = self.threshold_iv_diff.get(option_symbol, 0.05)
            multiplier= abs(iv_diff) / thresh
            size_raw  = base * rv_factor * multiplier
            size      = min(int(round(size_raw)), avail)
            size      = max(size, 1)

            od = state.order_depths[option_symbol]
            option_volume   = size if side=='buy' else -size
            orders = []
            place_order(orders, option_symbol, od, option_volume, price_lim=bs_price)


            S = traderData[f"mid_price_history_{underlying}"][-1]
            K = self.vouchers_strike_prices[option_symbol]
            T = self.get_time_to_expiry(state)
            r = 0.0
            iv = current_iv

            d = bs_delta(S, K, T, r, iv)
            # accumulate
            if underlying not in self.option_deltas:
                self.option_deltas[underlying] = 0
            self.option_deltas[underlying] += d * option_volume * -1

            result[option_symbol] = orders

    def get_time_to_expiry(self, state: TradingState):
        # Calculate the time to expiration in years
        whole_day = 1_000_000  # Amount of ticks per day
        tte_ticks = whole_day * self.tte
        tte_ticks_left = tte_ticks - state.timestamp
        # Convert ticks to years
        return (tte_ticks_left / whole_day) / 365.0

    def hedge(self, state: TradingState, result: Dict[str, List[Order]]) -> None:
        orders = []
        for product, delta in self.option_deltas.items():
            if abs(delta) > 0:
                od = state.order_depths[product]
                place_order(orders, product, od, int(round(delta)))
            result[product] = orders
