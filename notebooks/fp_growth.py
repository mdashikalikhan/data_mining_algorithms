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

    # Remove infrequent items
    for item, count in item_counts.items():

        if count >= min_support:
            frequent_items[item] = count

    # Sort by descending support and ascending item ID
    frequent_items = dict(
        sorted(
            frequent_items.items(),
            key=lambda x: (-x[1], x[0])
        )
    )

    return frequent_items
# %%
def sort_transactions(transactions, frequent_items):

    rank = {
        item: index
        for index, item in enumerate(frequent_items)
    }

    sorted_transactions = []

    for transaction in transactions:

        # Remove infrequent items
        filtered = [
            item for item in transaction
            if item in frequent_items
        ]

        # Sort using global ordering
        filtered.sort(key=lambda item: rank[item])

        # Ignore empty transactions
        if filtered:
            sorted_transactions.append(filtered)

    return sorted_transactions
# %%
class FPNode:

    def __init__(self, item, count, parent):

        self.item = item
        self.count = count
        self.parent = parent

        self.children = {}
        self.link = None

    def increment(self, count=1):

        self.count += count
# %%
def create_header_table(frequent_items):

    header_table = {}

    for item, support in frequent_items.items():

        header_table[item] = {
            "support": support,
            "head": None,
            "tail": None
        }

    return header_table
# %%
def update_header(header_table, item, node):

    entry = header_table[item]

    if entry["head"] is None:

        entry["head"] = node
        entry["tail"] = node

    else:

        entry["tail"].link = node
        entry["tail"] = node
# %%
def insert_transaction(root, transaction, header_table, count=1):

    current = root

    for item in transaction:

        if item in current.children:

            current.children[item].increment(count)

        else:

            new_node = FPNode(item, count, current)

            current.children[item] = new_node

            update_header(header_table, item, new_node)

        current = current.children[item]
# %%
def build_fp_tree(transactions, min_support):

    # First database scan
    item_counts = count_items(transactions)

    # Pruning and global ordering
    frequent_items = get_frequent_items(
        item_counts, min_support
    )

    # Filter and sort transactions
    sorted_transactions = sort_transactions(
        transactions, frequent_items
    )

    # Create root and header table
    root = FPNode(None, 0, None)

    header_table = create_header_table(frequent_items)

    # Insert transactions
    for transaction in sorted_transactions:

        insert_transaction(
            root,
            transaction,
            header_table
        )

    return root, header_table
# %%
def print_tree(node, level=0):

    if node.item is None:

        print("Root")

    else:

        print(
            "    " * level
            + str(node.item)
            + ":"
            + str(node.count)
        )

    for child in node.children.values():

        print_tree(child, level + 1)
# %%
def print_header_table(header_table):

    for item, entry in header_table.items():

        current = entry["head"]

        nodes = []

        while current is not None:

            nodes.append(
                str(current.item)
                + ":"
                + str(current.count)
            )

            current = current.link

        print(
            "Item:", item,
            "| Support:", entry["support"],
            "| Links:", " -> ".join(nodes)
        )
# %%
def get_prefix_path(node):

    path = []

    current = node.parent

    while current is not None and current.item is not None:

        path.append(current.item)

        current = current.parent

    path.reverse()

    return path
# %%
def get_conditional_pattern_base(header_table, item):

    conditional_patterns = []

    current = header_table[item]["head"]

    while current is not None:

        path = get_prefix_path(current)

        if path:

            conditional_patterns.append(
                (path, current.count)
            )

        current = current.link

    return conditional_patterns
# %%
def build_conditional_tree(conditional_patterns, min_support):

    # 1. Weighted item counting
    item_counts = {}

    for path, count in conditional_patterns:

        for item in path:

            item_counts[item] = (
                item_counts.get(item, 0) + count
            )

    # 2. Pruning and local ordering
    frequent_items = get_frequent_items(
        item_counts, min_support
    )

    rank = {
        item: index
        for index, item in enumerate(frequent_items)
    }

    # 3. Create root and header table
    root = FPNode(None, 0, None)

    header_table = create_header_table(frequent_items)

    # 4. Filter, sort and insert weighted paths
    for path, count in conditional_patterns:

        filtered = [
            item for item in path
            if item in frequent_items
        ]

        filtered.sort(key=lambda item: rank[item])

        if filtered:

            insert_transaction(
                root,
                filtered,
                header_table,
                count
            )

    return root, header_table
# %%
def mine_fp_tree(header_table, min_support, suffix, patterns):

    for item in reversed(header_table):

        # 1. Generate new frequent pattern
        new_pattern = suffix + [item]

        # 2. Store pattern and support
        patterns[tuple(sorted(new_pattern))] = (
            header_table[item]["support"]
        )

        # 3. Generate Conditional Pattern Base
        conditional_patterns = get_conditional_pattern_base(
            header_table, item
        )

        # 4. Build Conditional FP-Tree
        conditional_root, conditional_header = (
            build_conditional_tree(
                conditional_patterns,
                min_support
            )
        )

        # 5. Recursively mine Conditional FP-Tree
        if conditional_header:

            mine_fp_tree(
                conditional_header,
                min_support,
                new_pattern,
                patterns
            )
# %%
def fp_growth(transactions, min_support):

    root, header_table = build_fp_tree(
        transactions,
        min_support
    )

    patterns = {}

    mine_fp_tree(
        header_table,
        min_support,
        [],
        patterns
    )

    return patterns
# %%
def calculate_support(transactions, pattern):

    pattern_set = set(pattern)

    support = 0

    for transaction in transactions:

        if pattern_set.issubset(transaction):

            support += 1

    return support
# %%
import time
import tracemalloc
import gc


def measure_performance(transactions, min_support):

    # 1. Measure execution time
    gc.collect()

    start_time = time.perf_counter()

    patterns = fp_growth(
        transactions, min_support
    )

    end_time = time.perf_counter()

    execution_time = end_time - start_time

    total_patterns = len(patterns)

    max_pattern_length = max(
        (len(pattern) for pattern in patterns),
        default=0
    )

    del patterns

    # 2. Measure peak memory
    gc.collect()

    tracemalloc.start()

    try:

        patterns = fp_growth(
            transactions, min_support
        )

        current, peak = tracemalloc.get_traced_memory()

    finally:

        tracemalloc.stop()

    peak_memory = peak / (1024 ** 2)

    del patterns

    # 3. Return performance metrics
    return {
        "execution_time": execution_time,
        "peak_memory": peak_memory,
        "total_patterns": total_patterns,
        "max_pattern_length": max_pattern_length
    }
# %%
import pandas as pd


def benchmark_datasets(datasets, thresholds):

    results = []

    for name, transactions in datasets.items():

        for threshold in thresholds:

            min_sup = get_min_support_count(
                transactions, threshold
            )

            metrics = measure_performance(
                transactions, min_sup
            )

            result = {
                "dataset": name,
                "transactions": len(transactions),
                "support_percent": threshold,
                "min_support": min_sup,
                "execution_time": metrics["execution_time"],
                "peak_memory": metrics["peak_memory"],
                "total_patterns": metrics["total_patterns"],
                "max_pattern_length": metrics["max_pattern_length"]
            }

            results.append(result)

            print(
                name,
                "| Support:", threshold, "%",
                "| Patterns:", metrics["total_patterns"],
                "| Time:", round(metrics["execution_time"], 4), "s",
                "| Memory:", round(metrics["peak_memory"], 4), "MiB"
            )

    return pd.DataFrame(results)
# %%
import matplotlib.pyplot as plt


def plot_performance(results, include_patterns=False):

    metrics = [
        (
            "execution_time",
            "Execution Time (seconds)",
            "Time vs Minimum Support"
        ),
        (
            "peak_memory",
            "Peak Memory (MiB)",
            "Memory vs Minimum Support"
        )
    ]

    if include_patterns:

        metrics.append(
            (
                "total_patterns",
                "Number of Frequent Itemsets",
                "Patterns vs Minimum Support"
            )
        )

    for column, ylabel, title in metrics:

        plt.figure(figsize=(10, 6))

        for name, group in results.groupby("dataset"):

            group = group.sort_values("support_percent")

            plt.plot(
                group["support_percent"],
                group[column],
                marker="o",
                linewidth=2,
                label=name
            )

        plt.xlabel("Minimum Support (%)")
        plt.ylabel(ylabel)
        plt.title(title)

        plt.legend()
        plt.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.show()
# %%

# %% [markdown]
# TEST and EXECUTION start from here
# %%
#chess, mushroom - Dense dataset -
#retail, T10I4D100K - Sparse dataset -


chess_db = load_dataset("data/chess.dat.txt")
mushroom_db = load_dataset("data/mushroom.dat.txt")
retail_db = load_dataset("data/retail.dat.txt")
t10_db = load_dataset("data/T10I4D100K.dat.txt")

dense_db = load_dataset("data/sample_dense_fimi.txt")

sparse_db = load_dataset("data/sample_sparse_fimi.txt")

datasets = {
    "Chess": chess_db,
    "Mushroom": mushroom_db,
    "Retail": retail_db,
    "T10I4D100K": t10_db
}

print("Chess:", len(chess_db))
print("Mushroom:", len(mushroom_db))
print("Retail:", len(retail_db))
print("T10I4D100K:", len(t10_db))
print("dense_db:", len(dense_db))

print("sparse_db:", len(sparse_db))

# %%
dense_patterns = fp_growth(dense_db, 2)

for pattern, support in sorted(
    dense_patterns.items(),
    key=lambda x: (len(x[0]), x[0])
):

    print(pattern, ":", support)

print("\nTotal Patterns:", len(dense_patterns))
# %%
datasets = {
    "Chess": chess_db,
    "Mushroom": mushroom_db,
    "Retail": retail_db,
    "T10I4D100K": t10_db
}

thresholds = [70, 80, 90]

results = benchmark_datasets(
    datasets,
    thresholds
)

display(results)
# %%

# %%

# %%
plot_performance(
    results,
    include_patterns=True
)
# %%
sparse_datasets = {
    "Retail": retail_db,
    "T10I4D100K": t10_db
}

sparse_results = benchmark_datasets(
    sparse_datasets,
    [1, 2, 5]
)

display(sparse_results)

plot_performance(sparse_results, True)
# %%
result = measure_performance(dense_db, 2)

for key, value in result.items():

    print(key, ":", value)
# %%
sample_datasets = {
    "Dense": dense_db,
    "Sparse": sparse_db
}

thresholds = [20, 40, 60, 80]

sample_results = benchmark_datasets(
    sample_datasets,
    thresholds
)

display(sample_results)
# %%
print(calculate_support(dense_db, (1, 2)))

print(calculate_support(dense_db, (1, 2, 5)))

print(calculate_support(dense_db, (1, 4)))

print(calculate_support(dense_db, (100,)))
# %%
dense_root, dense_header = build_fp_tree(
    dense_db, 2
)

print_tree(dense_root)

print("\nHeader Table:")

print_header_table(dense_header)
# %%
dataset_thresholds = {
    "Chess": 70,
    "Mushroom": 70,
    "Retail": 1,
    "T10I4D100K": 1
}

for name, database in datasets.items():

    threshold = dataset_thresholds[name]

    min_sup = get_min_support_count(
        database, threshold
    )

    root, header = build_fp_tree(
        database, min_sup
    )

    print(
        name,
        "| Support:", threshold, "%",
        "| Min Count:", min_sup,
        "| Frequent Items:", len(header),
        "| Root Children:", len(root.children)
    )
# %%
min_support = 2
dense_counts = count_items(dense_db)
dense_frequent = get_frequent_items(
    dense_counts,
    min_support
)
test_header = create_header_table(dense_frequent)

node_a = FPNode(1, 4, None)
node_b = FPNode(1, 2, None)

update_header(test_header, 1, node_a)
update_header(test_header, 1, node_b)

current = test_header[1]["head"]

total_support = 0

while current is not None:

    print(current.item, current.count)

    total_support += current.count

    current = current.link

print("Total Support:", total_support)
# %%
root = FPNode(None, 0, None)

print("Item:", root.item)
print("Count:", root.count)
print("Parent:", root.parent)
print("Children:", root.children)
print("Link:", root.link)

node_2 = FPNode(2, 1, root)

root.children[2] = node_2
node_1 = FPNode(1, 1, node_2)
node_2.children[1] = node_1

node_5 = FPNode(5, 1, node_1)
node_1.children[5] = node_5


node_2.increment()

node_4 = FPNode(4, 1, node_2)

node_2.children[4] = node_4

print("Item:", node_2.item)
print("Count:", node_2.count)
print("Parent Item:", node_2.parent.item)

print("Root Children:", list(root.children.keys()))

print(root.children[2].item)

print(root.children[2].children[1].item)

print(root.children[2].children[1].children[5].item)


# %%
# Use link of same type node

demo_root = FPNode(None, 0, None)

demo_node_2 = FPNode(2, 4, demo_root)
demo_root.children[2] = demo_node_2

node_1_a = FPNode(1, 4, demo_node_2)
demo_node_2.children[1] = node_1_a

node_1_b = FPNode(1, 2, demo_root)
demo_root.children[1] = node_1_b

# Connect same-item nodes
node_1_a.link = node_1_b


current = node_1_a

while current is not None:

    print(current.item, current.count)

    current = current.link
# %%
min_support = 2
dense_counts = count_items(dense_db)
dense_frequent = get_frequent_items(
    dense_counts,
    min_support
)

dense_sorted = sort_transactions(
    dense_db,
    dense_frequent
)

for transaction in dense_sorted:
    print(transaction)
# %%
dense_counts = count_items(dense_db)
min_support = 2

dense_frequent = get_frequent_items(
    dense_counts,
    min_support
)
print(dense_frequent)
thresholds = [2, 3, 5, 6, 7, 8]

for min_sup in thresholds:

    result = get_frequent_items(
        dense_counts,
        min_sup
    )

    print("Min Support:", min_sup)
    print("Frequent Items:", result)
    print()


# %%
dense_counts = count_items(dense_db)

print(dense_counts)

for item, count in sorted(dense_counts.items()):
    print(item, ":", count)
# %%
for name, database in datasets.items():

    item_counts = count_items(database)

    print("\nDataset:", name)
    print("Total Transactions:", len(database))
    print("Unique Items:", len(item_counts))
    print("Total Item Occurrences:", sum(item_counts.values()))

    top_items = sorted(
        item_counts.items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    print("Top 5 Frequent Items:", top_items)
# %%
get_min_support_count(dense_db, 70)
# %%
datasets = {
    "Chess": chess_db,
    "Mushroom": mushroom_db,
    "Retail": retail_db,
    "T10I4D100K": t10_db
}

thresholds = [70, 80, 90]

for name, database in datasets.items():

    print("\nDataset:", name)
    print("Total Transactions:", len(database))

    for threshold in thresholds:

        min_sup = get_min_support_count(
            database, threshold
        )

        print(threshold, "% =", min_sup)
# %%
dense_db = load_dataset("data/sample_dense_fimi.txt")

print("Total Transactions:", len(dense_db))

for transaction in dense_db:
    print(transaction)
# %%
sparse_db = load_dataset("data/sample_sparse_fimi.txt")

print("Total Transactions:", len(sparse_db))

for transaction in sparse_db:
    print(transaction)
# %%
