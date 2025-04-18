import pandas as pd
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
matplotlib.use('TkAgg')
from pandas.plotting import autocorrelation_plot


def main():
    product = "MAGNIFICENT_MACARONS"
    folder = "../data_in_a_bottle/round-4-island-data-bottle/"
    # Load and filter KELP data
    dfs = []
    dfs.append(pd.read_csv(folder + 'prices_round_4_day_1.csv', sep=';'))
    dfs.append(pd.read_csv(folder + "prices_round_4_day_2.csv", sep=';'))
    dfs.append(pd.read_csv(folder + "prices_round_4_day_3.csv", sep=';'))
    for df in dfs:
        break
        df_kel = df[df['product'] == product].copy()
        df_kel['price'] = df_kel['mid_price']
        df_kel['return'] = df_kel['price'].pct_change()

        # Summary statistics
        print("Summary Statistics of product Mid-Price Returns:")
        print(df_kel['return'].describe(), "\n")
        print("Lag-1 Autocorrelation of Returns:")
        print(df_kel['return'].autocorr(lag=1), "\n")

        # Autocorrelations for lags 1–20
        autocorrs = [df_kel['return'].autocorr(lag=i) for i in range(1, 21)]
        print("Autocorrelations (lags 1–20):")
        for i, ac in enumerate(autocorrs, start=1):
            print(f" Lag {i}: {ac:.4f}")

        # Rolling volatility (std. dev.) over 50 ticks
        df_kel['volatility'] = df_kel['return'].rolling(window=50).std()

        # Moving averages for crossover strategy
        df_kel['ma50'] = df_kel['price'].rolling(window=50).mean()
        df_kel['ma200'] = df_kel['price'].rolling(window=200).mean()

        # Plot 1: Price with MAs
        plt.figure()
        plt.plot(df_kel['timestamp'], df_kel['price'], label='Mid-Price')
        plt.plot(df_kel['timestamp'], df_kel['ma50'], label='50-tick MA')
        plt.plot(df_kel['timestamp'], df_kel['ma200'], label='200-tick MA')
        plt.legend()
        plt.title(product + ' Mid-Price and Moving Averages')
        plt.xlabel('Timestamp')
        plt.ylabel('Price')
        plt.tight_layout()
        plt.show()

        # Plot 2: Autocorrelation of Returns
        plt.figure()
        autocorrelation_plot(df_kel['return'].dropna())
        plt.title('Autocorrelation of ' + product + ' Returns')
        plt.xlabel('Lag')
        plt.ylabel('Autocorrelation')
        plt.tight_layout()
        plt.show()

        # Plot 3: Volatility Clustering
        plt.figure()
        plt.plot(df_kel['timestamp'], df_kel['volatility'])
        plt.title('Rolling 50-tick Volatility of Returns')
        plt.xlabel('Timestamp')
        plt.ylabel('Std Dev of Returns')
        plt.tight_layout()
        plt.show()

        # Backtest: 50/200 MA Crossover
        df_kel['signal'] = 0
        df_kel.loc[df_kel['ma50'] > df_kel['ma200'], 'signal'] = 1
        df_kel.loc[df_kel['ma50'] < df_kel['ma200'], 'signal'] = -1
        df_kel['strategy_return'] = df_kel['signal'].shift(1) * df_kel['return']
        df_bt = df_kel.dropna(subset=['strategy_return']).copy()
        df_bt['cum_strat'] = (1 + df_bt['strategy_return']).cumprod()
        df_bt['cum_hold'] = (1 + df_bt['return']).cumprod()

        plt.figure()
        plt.plot(df_bt['timestamp'], df_bt['cum_strat'], label='MA Strategy')
        plt.plot(df_bt['timestamp'], df_bt['cum_hold'], label='Buy & Hold')
        plt.legend()
        plt.title('Cumulative Returns: MA Strategy vs Buy & Hold')
        plt.xlabel('Timestamp')
        plt.ylabel('Cumulative Return')
        plt.tight_layout()
        plt.show()
    day = 3
    observation_file = f"../data_in_a_bottle/round-4-island-data-bottle/observations_round_4_day_{day}.csv"
    obs = pd.read_csv(observation_file, sep=',')
    df_kel = dfs[day-1][dfs[day-1]['product'] == product].copy()
    df_kel['price'] = df_kel['mid_price']

    fig, axes = plt.subplots(nrows=2, ncols=3, figsize=(20, 8))
    # fig, ax1 = plt.subplots(figsize=(8, 4))

    # plot prices on the left y‑axis
    axes[0][0].plot(obs['timestamp'], obs['bidPrice'], color='tab:blue', marker='o', label='Import Price')
    axes[0][0].set_ylabel('Price (Seashells)', color='tab:blue')
    axes[0][0].tick_params(axis='y', labelcolor='tab:blue')
    axes[0][0].set_ylabel('Price (Seashells)', color='tab:blue')
    axes[0][0].tick_params(axis='y', labelcolor='tab:blue')

    axes[0][1].plot(df_kel['timestamp'], df_kel['price'], color='tab:green', marker='o', label='Market Price')
    axes[0][1].set_ylabel('Price (Seashells)', color='tab:blue')
    axes[0][1].tick_params(axis='y', labelcolor='tab:blue')

    axes[0][2].plot(obs['timestamp'], obs['importTariff'], color='tab:red', marker='^', label='Import Tariff')
    axes[0][2].plot(obs['timestamp'], obs['exportTariff'], color='tab:green', marker='^', label='Export Tariff')
    axes[0][2].set_ylabel('Tariffs', color='tab:orange')
    axes[0][2].tick_params(axis='y', labelcolor='tab:orange')

    axes[1][1].plot(obs['timestamp'], obs['sunlightIndex'], color='tab:orange', marker='^', label='Sunlight Index')
    axes[1][1].set_ylabel('Sunlight Index', color='tab:orange')
    axes[1][1].tick_params(axis='y', labelcolor='tab:orange')

    axes[1][0].plot(obs['timestamp'], obs['sugarPrice'], color='tab:purple', marker='^', label='Sugar Price')
    axes[1][0].set_ylabel('Sugar Price', color='tab:purple')
    axes[1][0].tick_params(axis='y', labelcolor='tab:purple')

    plt.show()

if __name__ == "__main__":
    main()
