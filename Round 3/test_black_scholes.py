from unittest import TestCase
from black_scholes import black_scholes_call_price, implied_volatility_call


class TestImpliedVolatility(TestCase):
    def test_atm_options(self):
        """Test implied volatility for at-the-money options (S = K) with various input volatilities."""
        r = 0.0  # risk-free rate is 0
        S = 100.0
        K = 100.0
        T = 1.0  # 1 year to expiration
        sigmas = [0.1, 0.2, 0.3, 0.4]
        for sigma in sigmas:
            market_price = black_scholes_call_price(S, K, T, r, sigma)
            computed_sigma = implied_volatility_call(S, K, T, r, market_price)
            self.assertAlmostEqual(
                computed_sigma, sigma, places=6,
                msg=f"ATM test failed for sigma={sigma}: computed {computed_sigma}"
            )

    def test_otm_options(self):
        """Test implied volatility for an out-of-the-money option (S < K)."""
        r = 0.0
        S = 90.0
        K = 100.0
        T = 1.0
        sigma = 0.25
        market_price = black_scholes_call_price(S, K, T, r, sigma)
        computed_sigma = implied_volatility_call(S, K, T, r, market_price)
        self.assertAlmostEqual(
            computed_sigma, sigma, places=6,
            msg=f"OTM test failed: expected sigma={sigma}, computed {computed_sigma}"
        )

    def test_itm_options(self):
        """Test implied volatility for an in-the-money option (S > K)."""
        r = 0.0
        S = 110.0
        K = 100.0
        T = 1.0
        sigma = 0.15
        market_price = black_scholes_call_price(S, K, T, r, sigma)
        computed_sigma = implied_volatility_call(S, K, T, r, market_price)
        self.assertAlmostEqual(
            computed_sigma, sigma, places=6,
            msg=f"ITM test failed: expected sigma={sigma}, computed {computed_sigma}"
        )

    def test_price_call(self):
        r = 0.05
        K = 105
        S = 100
        sigma = 0.4
        T = 1.5
        price = black_scholes_call_price(S, K, T, r, sigma)
        self.assertAlmostEqual(price, 20.42, places=2, msg="Call is not priced well")
        computed_sigma = implied_volatility_call(S, K, T, r, price)
        self.assertAlmostEqual(
            computed_sigma, sigma, places=2,
            msg=f"Call test failed: expected sigma={sigma}, computed {computed_sigma}"
        )

    def test_call_price(self):
        S = 10503
        K = 10000
        T = 6/365
        r = 0
        price = 505.5
        sigma = implied_volatility_call(S, K, T, r, price)
        print(sigma)

