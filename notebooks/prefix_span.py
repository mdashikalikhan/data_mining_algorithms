# %%

def read_spmf(file_path):
    database = []

    with open(file_path, "r", encoding="utf-8") as file:

        for line in file:
            line = line.strip()

            if not line or line.startswith(("#", "%", "@")):
                continue

            sequence = []
            itemset = []

            for token in line.split():
                item = int(token)

                if item == -1:
                    sequence.append(sorted(set(itemset)))
                    itemset = []

                elif item == -2:
                    database.append(sequence)
                    break

                else:
                    itemset.append(item)

    return database

# %%
#database = read_spmf("data/sample_dense.txt")
# %%
#print(database)
# %%

#for sid, sequence in enumerate(database, start=1):
#    print(f"S{sid}: {sequence}")
# %%

def find_frequent_items(database, min_support):

    item_counts = {}

    for sequence in database:

        unique_items = set()

        for itemset in sequence:
            unique_items.update(itemset)

        for item in unique_items:
            item_counts[item] = item_counts.get(item, 0) + 1

    frequent_items = {
        item: support
        for item, support in sorted(item_counts.items())
        if support >= min_support
    }

    return frequent_items

# %%
#min_support = 2

#frequent_items = find_frequent_items(database, min_support)

#print("Frequent Items:", frequent_items)
# %%
# Check in Sparse dataset also
#database_sparse = read_spmf("data/sample_sparse.txt")
#frequent_items1 = find_frequent_items(database_sparse, min_support)

#print("Frequent Items in sparse:", frequent_items1)
# %%

class TrieNode:

    def __init__(self, item=None, extension_type=None,
                 support=0, parent=None):

        self.item = item
        self.extension_type = extension_type
        self.support = support
        self.parent = parent

        self.children = {}
        self.projected_db = []


        if parent is None:
            self.pattern = []

        elif extension_type == "S":
            self.pattern = [
                event.copy() for event in parent.pattern
            ]

            self.pattern.append([item])

        elif extension_type == "I":
            self.pattern = [
                event.copy() for event in parent.pattern
            ]

            self.pattern[-1].append(item)



    def add_child(self, item, extension_type, support):
        # extension_type: S or I
        key = (extension_type, item)

        if key not in self.children:

            child = TrieNode(
                item=item,
                extension_type=extension_type,
                support=support,
                parent=self
            )

            self.children[key] = child

        return self.children[key]

# %%

def find_frequent_extensions(database, node, min_support):

    s_extensions = {}
    i_extensions = {}

    last_itemset = set(node.pattern[-1])
    last_item = node.pattern[-1][-1]

    for sid, prev, pos in node.projected_db:

        sequence = database[sid]

        # -----------------------
        # S-extension
        # -----------------------

        seen_s = set()

        for j in range(pos + 1, len(sequence)):

            for item in sequence[j]:

                if item not in seen_s:

                    s_extensions.setdefault(item, []).append(
                        (sid, pos, j)
                    )

                    seen_s.add(item)

        # -----------------------
        # I-extension
        # -----------------------

        seen_i = set()

        for j in range(prev + 1, len(sequence)):

            if last_itemset.issubset(sequence[j]):

                for item in sequence[j]:

                    if item > last_item and item not in seen_i:

                        i_extensions.setdefault(item, []).append(
                            (sid, prev, j)
                        )

                        seen_i.add(item)

    # Filter by minimum support

    s_frequent = {
        item: projections
        for item, projections in sorted(s_extensions.items())
        if len(projections) >= min_support
    }

    i_frequent = {
        item: projections
        for item, projections in sorted(i_extensions.items())
        if len(projections) >= min_support
    }

    return s_frequent, i_frequent

# %%

def find_frequent_items(database, min_support):

    item_counts = {}

    for sequence in database:

        unique_items = set()

        for itemset in sequence:
            unique_items.update(itemset)

        for item in unique_items:
            item_counts[item] = item_counts.get(item, 0) + 1

    frequent_items = {
        item: support
        for item, support in sorted(item_counts.items())
        if support >= min_support
    }

    return frequent_items

# %%

def create_projected_db(database, prefix_item):

    projected_db = []

    for sid, sequence in enumerate(database):

        for event_index, itemset in enumerate(sequence):

            if prefix_item in itemset:

                projected_db.append(
                    (sid, -1, event_index)
                )

                break

    return projected_db

# %%

def get_projected_suffix(database, projection, pattern):

    sid, prev, pos = projection

    sequence = database[sid]

    last_item = pattern[-1][-1]

    remaining_items = [
        item for item in sequence[pos]
        if item > last_item
    ]

    remaining_events = sequence[pos + 1:]

    return remaining_items, remaining_events

# %%

def build_initial_trie(database, frequent_items):

    root = TrieNode()

    for item, support in frequent_items.items():

        node = root.add_child(
            item=item,
            extension_type="S",
            support=support
        )

        node.projected_db = create_projected_db(
            database, item
        )

    return root

# %%

def grow_trie(database, node, min_support):

    s_frequent, i_frequent = find_frequent_extensions(
        database, node, min_support
    )

    # Generate S-extension children

    for item, projections in s_frequent.items():

        child = node.add_child(
            item=item,
            extension_type="S",
            support=len(projections)
        )

        child.projected_db = projections

        grow_trie(database, child, min_support)

    # Generate I-extension children

    for item, projections in i_frequent.items():

        child = node.add_child(
            item=item,
            extension_type="I",
            support=len(projections)
        )

        child.projected_db = projections

        grow_trie(database, child, min_support)

# %%

def prefixspan(database, min_support):

    frequent_items = find_frequent_items(
        database, min_support
    )

    root = build_initial_trie(
        database, frequent_items
    )

    for node in root.children.values():

        grow_trie(database, node, min_support)

    return root

# %%

def collect_patterns(root):

    patterns = []

    def traverse(node):

        if node.parent is not None:

            patterns.append(
                (node.pattern, node.support)
            )

        for child in node.children.values():

            traverse(child)

    traverse(root)

    return patterns

# %%

def test_dataset(file_path, min_support, expected_count):

    database = read_spmf(file_path)

    root = prefixspan(database, min_support)

    patterns = collect_patterns(root)

    actual_count = len(patterns)

    assert actual_count == expected_count, (
        f"Expected {expected_count}, got {actual_count}"
    )

    print(f"PASS: {file_path}")
    print(f"Total patterns: {actual_count}")

# %%

def contains_pattern(sequence, pattern):

    pattern_index = 0

    for itemset in sequence:

        if set(pattern[pattern_index]).issubset(itemset):

            pattern_index += 1

            if pattern_index == len(pattern):
                return True

    return False

# %%

def calculate_support(database, pattern):

    support = 0

    for sequence in database:

        if contains_pattern(sequence, pattern):
            support += 1

    return support

# %%

def verify_supports(database, patterns):

    for pattern, support in patterns:

        actual_support = calculate_support(
            database, pattern
        )

        assert support == actual_support, (
            f"Pattern: {pattern}, "
            f"Expected: {actual_support}, "
            f"Found: {support}"
        )

    print(f"PASS: All {len(patterns)} supports are correct")

# %%

def verify_min_support(patterns, min_support):

    for pattern, support in patterns:

        assert support >= min_support, (
            f"Invalid support: {pattern}"
        )

    print("PASS: All patterns satisfy minimum support")

# %%

def find_pattern(root, pattern):

    node = root

    for itemset in pattern:

        for index, item in enumerate(itemset):

            extension_type = "S" if index == 0 else "I"

            key = (extension_type, item)

            if key not in node.children:
                return None

            node = node.children[key]

    return node

# %%

def search_pattern(root, pattern):

    node = find_pattern(root, pattern)

    if node is None:
        print(f"{pattern}: Not frequent")
    else:
        print(f"{node.pattern}: Support = {node.support}")

# %%

def get_frequent_patterns(root, prefix):

    node = find_pattern(root, prefix)

    if node is None:
        return []

    return collect_patterns(node)

# %%

def dataset_statistics(database):

    total_sequences = len(database)

    total_events = 0
    total_items = 0
    unique_items = set()

    for sequence in database:

        total_events += len(sequence)

        for itemset in sequence:

            total_items += len(itemset)
            unique_items.update(itemset)

    return {
        "sequences": total_sequences,
        "unique_items": len(unique_items),
        "total_events": total_events,
        "total_items": total_items,
        "avg_sequence_length": (
            total_events / total_sequences
            if total_sequences else 0
        ),
        "avg_itemset_size": (
            total_items / total_events
            if total_events else 0
        )
    }

# %%
import math

def get_absolute_support(database, support_percent):

    return math.ceil(
        len(database) * support_percent / 100
    )

# %%

def count_trie_nodes(root):

    count = 0
    stack = [root]

    while stack:

        node = stack.pop()

        count += 1

        stack.extend(node.children.values())

    return count

# %%

import time
import tracemalloc
import gc

def benchmark(database, dataset_name, support_percent):

    min_support = get_absolute_support(
        database, support_percent
    )

    # 1. Measure execution time

    gc.collect()

    start = time.perf_counter()

    root = prefixspan(database, min_support)

    execution_time = time.perf_counter() - start

    # 2. Count nodes and patterns

    total_nodes = count_trie_nodes(root)

    total_patterns = total_nodes - 1

    del root
    gc.collect()

    # 3. Measure memory in a separate run

    tracemalloc.start()

    try:
        root = prefixspan(database, min_support)

        current, peak = tracemalloc.get_traced_memory()

    finally:
        tracemalloc.stop()

    del root

    # 4. Return results

    return {
        "dataset": dataset_name,
        "sequences": len(database),
        "support_percent": support_percent,
        "absolute_support": min_support,
        "execution_time_sec": execution_time,
        "peak_memory_mib": peak / (1024 * 1024),
        "total_patterns": total_patterns,
        "trie_nodes": total_nodes
    }

# %%
import matplotlib.pyplot as plt
import pandas as pd


def generate_performance_graphs(
    database, dataset_name, support_values
):

    results = []

    # Run benchmark for each threshold
    for support in sorted(set(support_values)):

        print(f"Processing: {dataset_name}, Support: {support}%")

        result = benchmark(
            database,
            dataset_name,
            support
        )

        results.append(result)

    df = pd.DataFrame(results)

    # Graph 1: Execution Time vs Support

    plt.figure(figsize=(9, 5))

    plt.plot(
        df["support_percent"],
        df["execution_time_sec"],
        marker="o",
        linewidth=2
    )

    plt.title(f"{dataset_name}: Execution Time vs Support")
    plt.xlabel("Minimum Support (%)")
    plt.ylabel("Execution Time (seconds)")
    plt.xticks(df["support_percent"])
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

    # Graph 2: Peak Memory vs Support

    plt.figure(figsize=(9, 5))

    plt.plot(
        df["support_percent"],
        df["peak_memory_mib"],
        marker="s",
        linewidth=2
    )

    plt.title(f"{dataset_name}: Peak Memory vs Support")
    plt.xlabel("Minimum Support (%)")
    plt.ylabel("Peak Memory (MiB)")
    plt.xticks(df["support_percent"])
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

    return df

# %%
#root = build_initial_trie(frequent_items)
# %%
#for key, node in root.children.items():
#    print(key, node.item, node.support)
# %% [markdown]
# **Start Execution from Here**
# %%
database = read_spmf("data/sample_dense.txt")
# %%
min_support=2
# %%
root = prefixspan(database, min_support)
# %%
patterns = collect_patterns(root)
# %%
for pattern, support in patterns:

    print(f"{pattern} : {support}")

print("Total patterns:", len(patterns))
# %% [markdown]
# #### Testing Datasets
# 
# %%
test_dataset("data/sample_dense.txt", 2, 53)

test_dataset("data/sample_sparse.txt", 2, 2)
# %%

database = read_spmf("data/sample_dense.txt")

min_support = 2

root = prefixspan(database, min_support)

for key, node in root.children.items():

    patterns = collect_patterns(node)

    print(f"Prefix: {node.item}, Count: {len(patterns)}")

# %% [markdown]
# # Verify ***b*** branch with Demo
# %%
b_node = root.children[("S", 2)]

b_patterns = collect_patterns(b_node)

for pattern, support in b_patterns:
    print(pattern, ":", support)
# %%

# %% [markdown]
# # **Find frequent patterns for bc: [[2],[3]] |  (bcd): [[2,3,4]] | b(cd): [[2], [3,4]]**
# %%
# Prefix: bc
patterns = get_frequent_patterns(root, [[2], [3]])


# Prefix: (bcd)
patterns = get_frequent_patterns(root, [[2, 3, 4]])

# Prefix: b(cd)
patterns = get_frequent_patterns(root, [[2], [3, 4]])

# Prefix: (bc)d
patterns = get_frequent_patterns(root, [[2, 3], [4]])
# %% [markdown]
# # **Verify actual support independently**
# %%
print(calculate_support(database, [[2]]))

print(calculate_support(database, [[2, 3]]))

print(calculate_support(database, [[2], [3]]))

print(calculate_support(database, [[2], [4], [3]]))
# %%
patterns = collect_patterns(root)

verify_supports(database, patterns)
# %%
verify_min_support(patterns, min_support)
# %% [markdown]
# More Extra Checking
# 
# %%

# %%
print(database)
# %%

for sid, sequence in enumerate(database, start=1):
    print(f"S{sid}: {sequence}")
# %%
min_support = 2

frequent_items = find_frequent_items(database, min_support)

print("Frequent Items:", frequent_items)
# %%
# Check in Sparse dataset also
database_sparse = read_spmf("data/sample_sparse.txt")
frequent_items1 = find_frequent_items(database_sparse, min_support)

print("Frequent Items in sparse:", frequent_items1)
# %%
root = build_initial_trie(frequent_items)
# %%
for key, node in root.children.items():
    print(key, node.item, node.support)
# %%
#select prefix b
node = root.children[('S',2)]

print('Prefix: ', node.item)
print('Support: ', node.support)
print('Projected DB: ',node.projected_db)
# %%
for projection in node.projected_db:
    same_event, next_events = get_projected_suffix(database, projection)

    print(
        f"SID: {projection[0] + 1}, "
        f"Same event: {same_event}, "
        f"Next events: {next_events}"
    )
# %%
#select prefix b.. Again for testing
node = root.children[('S',2)]
# %%
s_frequent, i_frequent = find_frequent_extensions(
    database, node, min_support
)

print("Prefix:", node.item)
print("S-extensions:", s_frequent)
print("I-extensions:", i_frequent)

# %% [markdown]
# # **Performance**
# %%
database = read_spmf("data/sample_dense.txt")

stats = dataset_statistics(database)

for key, value in stats.items():
    print(key, ":", value)
# %%

import time

start_time = time.perf_counter()

root = prefixspan(database, min_support)

end_time = time.perf_counter()

execution_time = end_time - start_time

print(f"Execution Time: {execution_time:.6f} seconds")
# %%

import tracemalloc

tracemalloc.start()

root = prefixspan(database, min_support)

current, peak = tracemalloc.get_traced_memory()

tracemalloc.stop()

peak_memory_mb = peak / (1024 * 1024)

print(f"Peak Memory: {peak_memory_mb:.4f} MiB")

# %%
database = read_spmf("data/sample_dense.txt")

result = benchmark(
    database,
    "Sample Dense",
    50
)

for key, value in result.items():
    print(key, ":", value)
# %%
#E-Shop	Dense	82, 84, 86, 88, 90
#SIGN	Dense	40, 45, 50, 55, 60
#FIFA	Sparse	32, 34, 36, 38, 40
#LEVIATHAN	Sparse	22, 24, 26, 28, 30
# %%
database = read_spmf("data/sample_dense.txt")

support_values = [25, 50, 75, 100]

df = generate_performance_graphs(
    database,
    "Sample Dense",
    support_values
)

display(df)
# %%
database = read_spmf("data/e_shop.txt")

support_values = [82, 84, 86, 88, 90]

df = generate_performance_graphs(
    database,
    "E Shop Dense",
    support_values
)

display(df)
# %% [markdown]
# ## Example 1: Generate patterns of length 3
# %%
database = read_spmf("data/sample_dense.txt")

root = prefixspan(database, 2)
patterns = collect_patterns(root)

for pattern, support in patterns:

    length = sum(len(event) for event in pattern)

    if length == 3:
        print(pattern, support)
# %% [markdown]
# Example 2: Top 5 frequent patterns
# %%
patterns = collect_patterns(root)

top_patterns = sorted(
    patterns,
    key=lambda x: x[1],
    reverse=True
)[:5]

for pattern, support in top_patterns:
    print(pattern, support)
# %% [markdown]
# Example 3: Patterns containing item 3
# %%
for pattern, support in patterns:

    if any(3 in event for event in pattern):
        print(pattern, support)
# %% [markdown]
# Example 4: Patterns starting with (bc)
# %%
result = get_frequent_patterns(
    root,
    [[2, 3]]
)

for pattern, support in result:
    print(pattern, support)
# %% [markdown]
# Example 5: Display S-extension and I-extension of prefix b
# %%
node = find_pattern(root, [[2]])

s_extensions, i_extensions = find_frequent_extensions(
    database,
    node,
    2
)

print("S-extensions:")

for item, projections in s_extensions.items():
    print(item, len(projections))

print("I-extensions:")

for item, projections in i_extensions.items():
    print(item, len(projections))
# %% [markdown]
# Example 6: Find supporting sequence IDs
# %%
pattern = [[2], [3]]

for sid, sequence in enumerate(database):

    if contains_pattern(sequence, pattern):
        print("Sequence ID:", sid + 1)
# %%
# 1000 sequences
#database = read_spmf("data/FIFA.txt")

#database = database[:1000]