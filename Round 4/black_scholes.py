import numpy as np
import math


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


def bs_delta(S: float, K: float, T: float, r: float, sigma: float) -> float:
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return 0.0
    d1 = (math.log(S/K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    return norm_cdf(d1)



# Example usage:
if __name__ == "__main__":
    # Market parameters
    S = 100  # Current stock price
    K = 100  # Strike price
    T = 1.0  # Time to expiration (1 year)
    rr = 0.05  # Risk-free interest rate (5%)
    market_price = 10  # Observed market price of the call option

    iv = implied_volatility_call(S, K, T, rr, market_price)
    print("Implied Volatility:", iv)
