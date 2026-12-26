# %%
def load_dataset(file_path):
    transactions = []

    with open(file_path, "r") as file:
        for line in file:
            items = line.strip().split()

            if items:
                transaction = list(map(int, items))
                transaction = list(dict.fromkeys(transaction))
                transactions.append(transaction)

    return transactions
# %%
import math

def get_min_support_count(transactions, min_support_percent):
    total_transactions = len(transactions)

    min_support_count = math.ceil(
        total_transactions * min_support_percent / 100
    )

    return min_support_count
# %%
def count_items(transactions):
    item_counts = {}

    for transaction in transactions:
        for item in transaction:
            item_counts[item] = item_counts.get(item, 0) + 1

    return item_counts
# %%
def get_frequent_items(item_counts, min_support):

    frequent_items = {}

    for item, count in sorted(item_counts.items()):

        if count >= min_support:
            frequent_items[(item,)] = count

    return frequent_items
# %%
class TrieNode:

    def __init__(self, item=None):
        self.item = item
        self.count = 0
        self.children = {}
# %%
def insert_itemset(root, itemset, count=0):

    current = root

    for item in itemset:

        if item not in current.children:
            current.children[item] = TrieNode(item)

        current = current.children[item]

    current.count = count
# %%
def search_itemset(root, itemset):

    current = root

    for item in itemset:

        if item not in current.children:
            return None

        current = current.children[item]

    return current
# %%
from itertools import combinations

def generate_candidates(prev_frequent, root):

    candidates = []

    itemsets = sorted(prev_frequent.keys())

    for i in range(len(itemsets)):
        for j in range(i + 1, len(itemsets)):

            p = itemsets[i]
            q = itemsets[j]

            # 1. Join Operation
            if p[:-1] != q[:-1]:
                break

            candidate = p + (q[-1],)

            # 2. Pruning Operation
            valid = True

            for subset in combinations(candidate, len(p)):

                if search_itemset(root, subset) is None:
                    valid = False
                    break

            # 3. Keep valid candidate
            if valid:
                candidates.append(candidate)

    return candidates
# %%
def update_support(node, transaction, start, depth, k):

    # Base Case
    if depth == k:
        node.count += 1
        return

    # Recursive Traversal
    for i in range(start, len(transaction)):

        item = transaction[i]

        if item in node.children:

            update_support(
                node.children[item],
                transaction,
                i + 1,
                depth + 1,
                k
            )
# %%
def count_support(root, transactions, k):

    for transaction in transactions:

        transaction = sorted(set(transaction))

        update_support(
            root,
            transaction,
            0,
            0,
            k
        )
# %%
def prune_candidates(root, candidates, min_support):

    frequent_itemsets = {}

    for candidate in candidates:

        node = search_itemset(root, candidate)

        if node.count >= min_support:

            frequent_itemsets[candidate] = node.count

        else:

            parent = search_itemset(root, candidate[:-1])

            del parent.children[candidate[-1]]

    return frequent_itemsets
# %%
def apriori(transactions, min_support):

    patterns = {}
    root = TrieNode()

    # 1. Generate L1
    item_counts = count_items(transactions)

    L = get_frequent_items(item_counts, min_support)

    # 2. Build initial Trie
    for itemset, count in L.items():
        insert_itemset(root, itemset, count)

    patterns.update(L)

    k = 2

    # 3. Generate subsequent levels
    while L:

        # Candidate Generation
        C = generate_candidates(L, root)

        if not C:
            break

        # Insert candidates into Trie
        for candidate in C:
            insert_itemset(root, candidate)

        # Support Counting
        count_support(root, transactions, k)

        # Generate frequent itemsets
        L = prune_candidates(root, C, min_support)

        # Store frequent patterns
        patterns.update(L)

        k += 1

    return patterns
# %%
import time
import tracemalloc
import gc

def benchmark_algorithm(algorithm, transactions, min_support):

    # 1. Execution Time
    gc.collect()

    start_time = time.perf_counter()

    patterns = algorithm(transactions, min_support)

    execution_time = time.perf_counter() - start_time

    # 2. Pattern Statistics
    total_patterns = len(patterns)

    max_length = max(
        (len(pattern) for pattern in patterns),
        default=0
    )

    del patterns

    # 3. Peak Memory
    gc.collect()

    tracemalloc.start()

    try:
        patterns = algorithm(transactions, min_support)

        current, peak = tracemalloc.get_traced_memory()

    finally:
        tracemalloc.stop()

    peak_memory = peak / (1024 * 1024)

    # 4. Return Result
    return {
        "Execution Time (s)": execution_time,
        "Peak Memory (MiB)": peak_memory,
        "Total Patterns": total_patterns,
        "Max Pattern Length": max_length
    }
# %%
import pandas as pd
import matplotlib.pyplot as plt

def plot_performance(
    algorithms,
    transactions,
    thresholds,
    dataset_name
):

    results = []

    # 1. Run experiments
    for threshold in sorted(set(thresholds)):

        min_support = get_min_support_count(
            transactions, threshold
        )

        for name, algorithm in algorithms.items():

            print(
                f"Running {name} at {threshold}%",
                flush=True
            )

            result = benchmark_algorithm(
                algorithm,
                transactions,
                min_support
            )

            results.append({
                "Algorithm": name,
                "Support (%)": threshold,
                "Min Support Count": min_support,
                **result
            })

    # 2. Create DataFrame
    df = pd.DataFrame(results)

    # 3. Select performance metrics
    metrics = [
        "Execution Time (s)",
        "Peak Memory (MiB)",
        "Total Patterns"
    ]

    # 4. Generate graphs
    for metric in metrics:

        plt.figure(figsize=(8, 5))

        for name in algorithms:

            data = df[df["Algorithm"] == name]

            plt.plot(
                data["Support (%)"],
                data[metric],
                marker="o",
                linewidth=2,
                label=name
            )

        plt.xlabel("Minimum Support (%)")
        plt.ylabel(metric)

        plt.title(f"{dataset_name}: {metric}")

        plt.xticks(sorted(set(thresholds)))
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.tight_layout()
        plt.show()

    return df
# %%

# %% [markdown]
# TEST and START Execution from here
# %%
#chess, mushroom - Dense dataset -
#retail, T10I4D100K - Sparse dataset -


chess_db = load_dataset("data/chess.dat.txt")
mushroom_db = load_dataset("data/mushroom.dat.txt")
retail_db = load_dataset("data/retail.dat.txt")
t10_db = load_dataset("data/T10I4D100K.dat.txt")

dense_db = load_dataset("data/sample_dense_fimi.txt")

sparse_db = load_dataset("data/sample_sparse_fimi.txt")

real_datasets = {
    "Chess": chess_db,
    "Mushroom": mushroom_db,
    "Retail": retail_db,
    "T10I4D100K": t10_db
}
# %%
min_support = get_min_support_count(dense_db, 30)

patterns = apriori(dense_db, min_support)

for pattern, support in patterns.items():
    print(pattern, ":", support)

print("Total Patterns:", len(patterns))
# %%
algorithms = {
    "Apriori": apriori
}

thresholds = [70, 80, 90]

chess_results = plot_performance(
    algorithms,
    chess_db,
    thresholds,
    "Chess"
)

chess_results
# %%
mushroom_results = plot_performance(
    {"Apriori": apriori},
    mushroom_db,
    [70, 80, 90],
    "Mushroom"
)


retail_results = plot_performance(
    {"Apriori": apriori},
    retail_db,
    [2, 5, 10],
    "Retail"
)

t10_results = plot_performance(
    {"Apriori": apriori},
    t10_db,
    [2, 5, 10],
    "T10I4D100K"
)
# %%
#algorithms = {
#    "Apriori": apriori,
#    "FP-Growth": fp_growth
#}

#comparison_results = plot_performance(
#    algorithms,
#    chess_db,
#    [70, 80, 90],
#    "Chess"
#)

#comparison_results
# %%
import pandas as pd

support_config = {
    "Chess": 90,
    "Mushroom": 90,
    "Retail": 5,
    "T10I4D100K": 5
}

results = []

for name, transactions in real_datasets.items():

    print("Running:", name, flush=True)

    threshold = support_config[name]

    min_support = get_min_support_count(
        transactions,
        threshold
    )

    result = benchmark_algorithm(
        apriori,
        transactions,
        min_support
    )

    results.append({
        "Dataset": name,
        "Support (%)": threshold,
        "Min Support Count": min_support,
        **result
    })

    print("Completed:", name)

results_df = pd.DataFrame(results)

results_df
# %%
benchmark_algorithm(apriori, dense_db, 3)
# %%
min_support = get_min_support_count(dense_db, 30)

result = benchmark_algorithm(
    apriori,
    dense_db,
    min_support
)

for key, value in result.items():
    print(key, ":", value)
# %%
for name, transactions in real_datasets.items():

    unique_items = {
        item
        for transaction in transactions
        for item in transaction
    }

    avg_length = sum(
        len(t) for t in transactions
    ) / len(transactions)

    print("Dataset:", name)
    print("Transactions:", len(transactions))
    print("Unique Items:", len(unique_items))
    print("Average Length:", round(avg_length, 2))
    print("-" * 35)
# %%
min_support_percent = 90

min_support = get_min_support_count(
    chess_db,
    min_support_percent
)

result = benchmark_algorithm(
    apriori,
    chess_db,
    min_support
)

print("Dataset: Chess")
print("Support:", min_support_percent, "%")
print("Minimum Support Count:", min_support)

for key, value in result.items():
    print(key, ":", value)
# %%
print(get_min_support_count(dense_db, 30))
print(get_min_support_count(sparse_db, 30))
# %%
item_counts = count_items(dense_db)

print(item_counts)
# %%
min_support = 3

L1 = get_frequent_items(item_counts, min_support)

print(L1)
# %%
root = TrieNode()

for itemset, count in L1.items():
    insert_itemset(root, itemset, count)
# %%
print(search_itemset(root, (1,)).count)
print(search_itemset(root, (2,)).count)
print(search_itemset(root, (3,)).count)
print(search_itemset(root, (4,)))
print(search_itemset(root, (5,)))