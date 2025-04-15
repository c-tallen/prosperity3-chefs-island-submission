import itertools

# We will assume the matrix is as follows (deduced from the best 4-step path given):
# Rows and columns in order: [S, P, SB, SN]
#
# matrix[from][to] = exchange rate
exchange_rates = [
    [1.00, 1.45, 0.52, 0.72],  # S -> (S,P,SB,SN)
    [0.7, 1.00, 0.31, 0.48],  # P -> (S,P,SB,SN)
    [1.95, 3.1, 1.00, 1.49],  # SB-> (S,P,SB,SN)
    [1.34, 1.98, 0.64, 1.00]  # SN-> (S,P,SB,SN)
]

# matrix = [
#     [1.00, 1.45, 0.52, 0.72],   # From Snowballs
#     [0.70, 1.00, 0.31, 0.48],   # From Pizza's
#     [1.95, 3.10, 1.00, 1.52],   # From Silicon Nuggets
#     [1.34, 1.98, 0.64, 1.00]    # From SeaShells
# ]

currencies = ["SB", "P", "SN", "SS"]

best_factor = 0.0
best_path = []

start = 3  # index for S
end = 3  # index for S

# We want 5 trades: S-> x1-> x2-> x3-> x4-> S
# That means 4 intermediate steps
for x1 in range(4):
    for x2 in range(4):
        for x3 in range(4):
            for x4 in range(4):
                # Compute the product
                # S -> x1
                r1 = exchange_rates[start][x1]
                # x1 -> x2
                r2 = exchange_rates[x1][x2]
                # x2 -> x3
                r3 = exchange_rates[x2][x3]
                # x3 -> x4
                r4 = exchange_rates[x3][x4]
                # x4 -> S
                r5 = exchange_rates[x4][end]

                product = r1 * r2 * r3 * r4 * r5
                if product > best_factor:
                    best_factor = product
                    best_path = [start, x1, x2, x3, x4, end]

best_path_names = [currencies[i] for i in best_path]

if __name__ == "__main__":
    print("Best path:", best_path)
    print("Best path names:", best_path_names)
    print("Best factor:", best_factor)