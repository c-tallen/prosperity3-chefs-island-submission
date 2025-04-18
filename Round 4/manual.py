data = [
    [(80, 6),   (50, 4),   (83, 7),   (31, 2),   (60, 4)],
    [(89, 8),   (10, 1),   (37, 3),   (70, 4),   (90, 10)],
    [(17, 1),   (40, 3),   (73, 4),   (100, 15), (20, 2)],
    [(41, 3),   (79, 5),   (23, 2),   (47, 3),   (30, 2)],
]

flat_data = [item for row in data for item in row]

def calc_score(mult, p, count, total_count):
    if total_count == 0:
        return mult / (p )
    return mult / (p + (count / total_count) * 100)

counts = [0 for _ in range(len(flat_data))]

for i in range(10_000):
    m = 0
    m_score = 0
    for j, (mult, p) in enumerate(flat_data):
        score = calc_score(mult, p, counts[j], i)
        if m_score < score:
            m = j
            m_score = score
    counts[m] += 1

    print(counts)
    print(f"Best: {m} with score {m_score}")