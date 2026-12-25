# %%
def read_spmf(file_path):
    database = []

    with open(file_path, "r") as file:
        for line in file:
            sequence = []
            itemset = []

            for item in map(int, line.split()):

                if item == -1:
                    sequence.append(
                        tuple(sorted(set(itemset)))
                    )
                    itemset = []

                elif item == -2:
                    break

                else:
                    itemset.append(item)

            if sequence:
                database.append(tuple(sequence))

    return database
# %%

# %%
def drop_first(sequence):

    if not sequence:
        return ()

    if len(sequence[0]) == 1:
        return sequence[1:]

    return (sequence[0][1:],) + sequence[1:]
# %%
def drop_last(sequence):

    if not sequence:
        return ()

    if len(sequence[-1]) == 1:
        return sequence[:-1]

    return sequence[:-1] + (sequence[-1][:-1],)
# %%
def drop_item(sequence, i, j):

    itemset = sequence[i]

    new_itemset = itemset[:j] + itemset[j + 1:]

    if not new_itemset:
        return sequence[:i] + sequence[i + 1:]

    return (
        sequence[:i]
        + (new_itemset,)
        + sequence[i + 1:]
    )
# %%
def contains(sequence, pattern):

    if not pattern:
        return True

    j = 0

    for itemset in sequence:

        if set(pattern[j]).issubset(itemset):

            j += 1

            if j == len(pattern):
                return True

    return False
# %%
import math

def get_min_support(database, min_sup_percent):

    return math.ceil(
        len(database) * min_sup_percent / 100
    )
# %%
def count_items(database):

    item_support = {}

    for sequence in database:

        unique_items = set()

        for itemset in sequence:
            unique_items.update(itemset)

        for item in unique_items:

            item_support[item] = (
                item_support.get(item, 0) + 1
            )

    return item_support
# %%
def generate_L1(database, min_sup):

    item_support = count_items(database)

    L1 = {}

    for item, support in item_support.items():

        if support >= min_sup:

            pattern = ((item,),)

            L1[pattern] = support

    return L1
# %%
def generate_C2(L1):

    candidates = set()

    items = [pattern[0][0] for pattern in L1]

    for x in items:
        for y in items:

            # Sequence Extension
            candidates.add(((x,), (y,)))

            # Itemset Extension
            if x < y:
                candidates.add(((x, y),))

    return candidates
# %%
def count_support(database, pattern):

    support = 0

    for sequence in database:

        if contains(sequence, pattern):
            support += 1

    return support
# %%
def generate_frequent_patterns(
    database, candidates, min_sup
):

    frequent_patterns = {}

    for candidate in candidates:

        support = count_support(
            database, candidate
        )

        if support >= min_sup:

            frequent_patterns[candidate] = support

    return frequent_patterns
# %%
def join_sequences(s1, s2):

    # Check join condition
    if drop_first(s1) != drop_last(s2):
        return None

    last_item = s2[-1][-1]

    # Sequence Extension
    if len(s2[-1]) == 1:

        candidate = s1 + ((last_item,),)

    # Itemset Extension
    else:

        candidate = (
            s1[:-1]
            + (s1[-1] + (last_item,),)
        )

    return candidate
# %%
def generate_candidates(L_prev):

    candidates = set()

    for s1 in L_prev:

        for s2 in L_prev:

            candidate = join_sequences(s1, s2)

            if candidate is not None:

                candidates.add(candidate)

    return candidates
# %%
def get_subsequences(pattern):

    subsequences = set()

    for i, itemset in enumerate(pattern):

        for j in range(len(itemset)):

            subsequence = drop_item(pattern, i, j)

            subsequences.add(subsequence)

    return subsequences
# %%
def prune_candidates(candidates, L_prev):

    pruned_candidates = set()

    for candidate in candidates:

        subsequences = get_subsequences(candidate)

        is_valid = True

        for subsequence in subsequences:

            if subsequence not in L_prev:

                is_valid = False
                break

        if is_valid:

            pruned_candidates.add(candidate)

    return pruned_candidates
# %%
def gsp(database, min_sup_percent):

    # Handle empty database
    if not database:
        return {}

    # Calculate absolute minimum support
    min_sup = get_min_support(
        database, min_sup_percent
    )

    # Store all frequent patterns
    all_patterns = {}

    # Generate frequent 1-sequences
    L_prev = generate_L1(database, min_sup)

    all_patterns.update(L_prev)

    k = 2

    while L_prev:

        # Candidate Generation
        if k == 2:

            candidates = generate_C2(L_prev)

        else:

            candidates = generate_candidates(L_prev)

            # Candidate Pruning
            candidates = prune_candidates(
                candidates, L_prev
            )

        # Termination condition 1
        if not candidates:
            break

        # Support Counting
        Lk = generate_frequent_patterns(
            database, candidates, min_sup
        )

        # Termination condition 2
        if not Lk:
            break

        # Save frequent patterns
        all_patterns.update(Lk)

        # Prepare next iteration
        L_prev = Lk

        k += 1

    return all_patterns
# %%
def print_patterns_by_level(patterns):

    levels = {}

    for pattern, support in patterns.items():

        k = sum(
            len(itemset)
            for itemset in pattern
        )

        if k not in levels:

            levels[k] = {}

        levels[k][pattern] = support

    for k in sorted(levels):

        print(f"\nL{k}: {len(levels[k])} patterns")

        for pattern, support in sorted(levels[k].items()):

            print(pattern, "Support:", support)

    print("\nTotal patterns:", len(patterns))
# %%
def count_patterns_by_level(patterns):

    levels = {}

    for pattern in patterns:

        k = sum(
            len(itemset)
            for itemset in pattern
        )

        levels[k] = levels.get(k, 0) + 1

    return dict(sorted(levels.items()))
# %%
def test_thresholds(database, thresholds):

    results = []

    for threshold in thresholds:

        min_sup = get_min_support(
            database, threshold
        )

        patterns = gsp(database, threshold)

        levels = count_patterns_by_level(patterns)

        max_length = max(levels, default=0)

        result = {
            "min_sup_percent": threshold,
            "min_sup_count": min_sup,
            "total_patterns": len(patterns),
            "max_length": max_length,
            "levels": levels
        }

        results.append(result)

    return results
# %%
def verify_patterns(database, patterns, min_sup_percent):

    min_sup = get_min_support(
        database, min_sup_percent
    )

    for pattern, support in patterns.items():

        actual_support = count_support(
            database, pattern
        )

        if support != actual_support:

            print("Incorrect support:", pattern)
            return False

        if actual_support < min_sup:

            print("Infrequent pattern:", pattern)
            return False

    return True
# %%
def compare_patterns(gsp_patterns, prefixspan_patterns):

    gsp_keys = set(gsp_patterns)

    prefixspan_keys = set(prefixspan_patterns)

    # Patterns found only by GSP
    only_gsp = gsp_keys - prefixspan_keys

    # Patterns found only by PrefixSpan
    only_prefixspan = prefixspan_keys - gsp_keys

    # Common patterns
    common_patterns = gsp_keys & prefixspan_keys

    # Check support values
    support_mismatches = {}

    for pattern in common_patterns:

        gsp_support = gsp_patterns[pattern]

        prefixspan_support = prefixspan_patterns[pattern]

        if gsp_support != prefixspan_support:

            support_mismatches[pattern] = (
                gsp_support,
                prefixspan_support
            )

    return {
        "gsp_count": len(gsp_patterns),
        "prefixspan_count": len(prefixspan_patterns),
        "only_gsp": only_gsp,
        "only_prefixspan": only_prefixspan,
        "support_mismatches": support_mismatches,
        "matched": gsp_patterns == prefixspan_patterns
    }
# %%
import time
import tracemalloc
import pandas as pd
# %%
def benchmark_gsp(database, min_sup_percent):

    # 1. Execution Time Measurement
    start_time = time.perf_counter()

    patterns = gsp(database, min_sup_percent)

    end_time = time.perf_counter()

    execution_time = end_time - start_time

    total_patterns = len(patterns)

    del patterns

    # 2. Peak Memory Measurement
    tracemalloc.start()

    try:

        patterns = gsp(database, min_sup_percent)

        current, peak = tracemalloc.get_traced_memory()

    finally:

        tracemalloc.stop()

    peak_memory_mb = peak / (1024 * 1024)

    # 3. Return Result
    return {
        "min_sup_percent": min_sup_percent,
        "min_sup_count": get_min_support(
            database, min_sup_percent
        ),
        "total_patterns": total_patterns,
        "execution_time": execution_time,
        "peak_memory_mb": peak_memory_mb
    }
# %%

# %%
def benchmark_thresholds(database, thresholds):

    results = []

    for threshold in thresholds:

        result = benchmark_gsp(
            database, threshold
        )

        results.append(result)

        print(
            f"Completed: MinSup = {threshold}%"
            f" | Patterns = {result['total_patterns']}"
        )

    return pd.DataFrame(results)
# %%
def dataset_statistics(database):

    total_sequences = len(database)

    total_itemsets = 0

    total_items = 0

    unique_items = set()

    max_sequence_length = 0

    for sequence in database:

        total_itemsets += len(sequence)

        sequence_length = 0

        for itemset in sequence:

            total_items += len(itemset)

            sequence_length += len(itemset)

            unique_items.update(itemset)

        max_sequence_length = max(
            max_sequence_length,
            sequence_length
        )

    return {
        "total_sequences": total_sequences,
        "total_itemsets": total_itemsets,
        "total_items": total_items,
        "unique_items": len(unique_items),

        "avg_itemsets_per_sequence":
            total_itemsets / max(total_sequences, 1),

        "avg_items_per_sequence":
            total_items / max(total_sequences, 1),

        "avg_items_per_itemset":
            total_items / max(total_itemsets, 1),

        "max_sequence_length": max_sequence_length
    }
# %%
def benchmark_all_datasets(datasets, thresholds):

    all_results = []

    for name, database in datasets.items():

        print(f"\n===== {name} =====")

        result = benchmark_thresholds(
            database, thresholds
        )

        result["dataset"] = name

        all_results.append(result)

    return pd.concat(
        all_results,
        ignore_index=True
    )
# %%
import matplotlib.pyplot as plt
import pandas as pd

def plot_performance(results, dataset_name, save=False):

    results = results.sort_values("min_sup_percent")

    supports = results["min_sup_percent"]

    # Graph 1: Execution Time vs Support

    plt.figure(figsize=(8, 5))

    plt.plot(
        supports,
        results["execution_time"],
        marker="o",
        linewidth=2
    )

    plt.xlabel("Minimum Support (%)")
    plt.ylabel("Execution Time (seconds)")
    plt.title(f"GSP - {dataset_name}: Time vs Support")

    plt.xticks(supports)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    if save:
        plt.savefig(
            f"{dataset_name}_gsp_time.png",
            dpi=300
        )

    plt.show()
    plt.close()

    # Graph 2: Peak Memory vs Support

    plt.figure(figsize=(8, 5))

    plt.plot(
        supports,
        results["peak_memory_mb"],
        marker="s",
        linewidth=2
    )

    plt.xlabel("Minimum Support (%)")
    plt.ylabel("Peak Memory (MiB)")
    plt.title(f"GSP - {dataset_name}: Memory vs Support")

    plt.xticks(supports)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    if save:
        plt.savefig(
            f"{dataset_name}_gsp_memory.png",
            dpi=300
        )

    plt.show()
    plt.close()
# %%
def generate_graphs(
    database,
    thresholds,
    dataset_name,
    save=False
):

    results = benchmark_thresholds(
        database,
        thresholds
    )

    plot_performance(
        results,
        dataset_name,
        save
    )

    return results
# %%

# %% [markdown]
# TEST & Execution Start Here
# %%
sample_database = [
    (("a",), ("b",)),
    (("a",), ("b", "c"), ("a",)),
    (("b",), ("c",), ("a",)),
    (("b", "c"), ("a",))
]


# %%
eshop_database = read_spmf(
    "data/e_shop.txt"
)
thresholds = [70, 80, 90]

eshop_results = generate_graphs(
    eshop_database,
    thresholds,
    "E-Shop"
)
# %%
plot_performance(eshop_results, "E-Shop")
# %%
eshop_database = read_spmf(
    "data/e_shop.txt"
)

thresholds = [70, 80, 90]

eshop_results = benchmark_thresholds(
    eshop_database,
    thresholds
)

eshop_results
# %%

# %%

# %%
database = read_spmf("data/SIGN.txt")

thresholds = [70, 80, 90]

benchmark_thresholds(database, thresholds)
# %%
thresholds = [25, 50, 60, 70, 75, 80, 90, 100]

dense_database = read_spmf(
    "data/sample_dense.txt"
)

sparse_database = read_spmf(
    "data/sample_sparse.txt"
)

dense_results = test_thresholds(
    dense_database, thresholds
)

sparse_results = test_thresholds(
    sparse_database, thresholds
)

import pandas as pd

dense_df = pd.DataFrame(dense_results)

dense_df

sparse_df = pd.DataFrame(sparse_results)

sparse_df
# %%
thresholds = [25, 50, 60, 70, 80, 90, 100]

dense_benchmark = benchmark_thresholds(
    dense_database, thresholds
)

dense_benchmark
# %%
patterns = gsp(sample_database, 50)

print_patterns_by_level(patterns)
# %%
thresholds = [25, 50, 60, 70, 75, 80, 90, 100]

for threshold in thresholds:

    patterns = gsp(dense_database, threshold)

    min_sup = get_min_support(
        dense_database, threshold
    )

    print(
        "MinSup:", threshold,
        "% | Count:", min_sup,
        "| Patterns:", len(patterns)
    )
# %%
patterns = gsp(sample_database, 50)

print("Total frequent patterns:", len(patterns))

for pattern, support in patterns.items():

    print(pattern, "Support:", support)
# %%
dense_database = read_spmf(
    "data/sample_dense.txt"
)

dense_patterns = gsp(dense_database, 50)

print("Total sequences:", len(dense_database))

print("Total frequent patterns:", len(dense_patterns))

for pattern, support in dense_patterns.items():

    print(pattern, "Support:", support)
# %%
database = sample_database

min_sup = 2

L1 = generate_L1(database, min_sup)

C2 = generate_C2(L1)

L2 = generate_frequent_patterns(
    database, C2, min_sup
)

# Join Operation
C3 = generate_candidates(L2)

# Prune Operation
pruned_C3 = prune_candidates(C3, L2)

print("Before pruning:", len(C3))
print("After pruning:", len(pruned_C3))

print("\nRemaining candidates:")

for candidate in sorted(pruned_C3):
    print(candidate)

L3 = generate_frequent_patterns(
    database, pruned_C3, min_sup
)

print("Total L3:", len(L3))

for pattern, support in sorted(L3.items()):

    print(pattern, "Support:", support)

C4 = generate_candidates(L3)

print("Total C4:", len(C4))
print("C4:", C4)
# %%
pattern = ((1, 2), (3, 4))

subsequences = get_subsequences(pattern)

for subsequence in sorted(subsequences):

    print(subsequence)

print("Total subsequences:", len(subsequences))
# %%
database = sample_database

min_sup = 2

# Generate L1
L1 = generate_L1(database, min_sup)

# Generate C2
C2 = generate_C2(L1)

# Generate L2
L2 = generate_frequent_patterns(
    database, C2, min_sup
)

# Generate C3 (before pruning)
C3 = generate_candidates(L2)

print("Total L1:", len(L1))
print("Total C2:", len(C2))
print("Total L2:", len(L2))
print("Total C3:", len(C3))

print("\nCandidate 3-sequences:")

for candidate in sorted(C3):
    print(candidate)
# %%
# Test 1: Sequence Extension
print(join_sequences(
    ((1,), (2,)),
    ((2,), (3,))
))

# Test 2: Itemset Extension
print(join_sequences(
    ((1,), (2,)),
    ((2, 3),)
))

# Test 3: Invalid Join
print(join_sequences(
    ((1,), (2,)),
    ((3,), (4,))
))

# Test 4: Same itemset join
print(join_sequences(
    ((1, 2),),
    ((2, 3),)
))

# Test 5: Repeated items
print(join_sequences(
    ((1,), (1,)),
    ((1,), (1,))
))
# %%
#database = sample_database

#min_sup = 2

dense_database = read_spmf(
    "data/sample_dense.txt"
)
database = dense_database
min_sup = get_min_support(database, 50)

# Frequent 1-sequences
L1 = generate_L1(database, min_sup)

# Candidate 2-sequences
C2 = generate_C2(L1)

# Frequent 2-sequences
L2 = generate_frequent_patterns(
    database, C2, min_sup
)

print("Minimum support:", min_sup)
print("Total L1:", len(L1))
print("Total C2:", len(C2))
print("Total L2:", len(L2))

print("\nFrequent 2-sequences:")

for pattern, support in sorted(L2.items()):

    print(pattern, "Support:", support)
# %%
pattern = (("b",), ("a",))

support = count_support(sample_database, pattern)

print("Pattern:", pattern)
print("Support:", support)
# %%
patterns = [
    (("a",),),
    (("b",),),
    (("a",), ("a",)),
    (("a",), ("b",)),
    (("b",), ("a",)),
    (("b", "c"),),
    (("b", "c"), ("a",)),
    (("a", "b"),)
]

for pattern in patterns:

    support = count_support(
        sample_database, pattern
    )

    print(pattern, "Support:", support)
# %%
L1 = generate_L1(sample_database, 2)

C2 = generate_C2(L1)

print("L1:", L1)

print("\nCandidates:")


for candidate in sorted(C2):
    support = sum(contains(sequence, candidate)
                    for sequence in sample_database)
    print(candidate, ' : ', support)

print("\nTotal candidates:", len(C2))
# %%
dense_database = read_spmf("data/sample_dense.txt")

min_sup = get_min_support(dense_database, 50)

L1 = generate_L1(dense_database, min_sup)

C2 = generate_C2(L1)

print("Minimum support:", min_sup)
print("Total frequent 1-sequences:", len(L1))
print("Total candidates:", len(C2))

for candidate in sorted(C2):
    print(candidate)
# %%

L1 = generate_L1(sample_database, 2)

for pattern, support in sorted(L1.items()):
    print(pattern, "Support:", support)

print("Total frequent patterns:", len(L1))
# %%
dense_database = read_spmf("data/sample_dense.txt")

min_sup = get_min_support(dense_database, 50)

item_support = count_items(dense_database)

print("Minimum support:", min_sup)
print("Item support:", dict(sorted(item_support.items())))

L1 = generate_L1(dense_database, min_sup)

for pattern, support in sorted(L1.items()):
    print(pattern, "Support:", support)

print("Total frequent patterns:", len(L1))
# %%
thresholds = [25, 50, 60, 75, 80, 90, 100]

sparse_database = read_spmf("data/sample_sparse.txt")


for threshold in thresholds:

    dense_min_sup = get_min_support(
        dense_database, threshold
    )

    sparse_min_sup = get_min_support(
        sparse_database, threshold
    )

    dense_L1 = generate_L1(
        dense_database, dense_min_sup
    )

    sparse_L1 = generate_L1(
        sparse_database, sparse_min_sup
    )

    print(
        f"MinSup: {threshold}% | "
        f"Dense: {len(dense_L1)} | "
        f"Sparse: {len(sparse_L1)}"
    )
# %%
item_support = count_items(sample_database)

print(dict(sorted(item_support.items())))
# %%
database = read_spmf("data/sample_dense.txt")

for threshold in [25, 50, 60, 70, 75, 80, 90, 100]:

    print(
        threshold,
        get_min_support(database, threshold)
    )
# %%
database = read_spmf("data/sample_dense.txt")

for i, sequence in enumerate(database, start=1):
    print(f"S{i}: {sequence}")

print("Total sequences:", len(database))
# %%
database = read_spmf("data/sample_sparse.txt")

for i, sequence in enumerate(database, start=1):
    print(f"S{i}: {sequence}")

print("Total sequences:", len(database))
# %%

# %%
sequence = ((1, 2), (3, 4), (5,))

print(drop_item(sequence, 0, 0))
print(drop_item(sequence, 0, 1))
print(drop_item(sequence, 1, 0))
print(drop_item(sequence, 1, 1))
print(drop_item(sequence, 2, 0))
# %%
# Test drop_first
assert drop_first(((1, 2), (3,))) == ((2,), (3,))
assert drop_first(((1,), (2, 3))) == ((2, 3),)
assert drop_first(((1,),)) == ()
assert drop_first(()) == ()

# Test drop_last
assert drop_last(((1,), (2, 3))) == ((1,), (2,))
assert drop_last(((1, 2), (3,))) == ((1, 2),)
assert drop_last(((1,),)) == ()
assert drop_last(()) == ()

# Test drop_item
assert drop_item(((1, 2), (3,)), 0, 0) == ((2,), (3,))
assert drop_item(((1, 2), (3,)), 0, 1) == ((1,), (3,))
assert drop_item(((1, 2), (3,)), 1, 0) == ((1, 2),)
assert drop_item(((1,),), 0, 0) == ()

print("All helper function tests passed!")
# %%

# %%
sequence = ((1, 2), (3,), (4, 5), (6,))

print(contains(sequence, ((2,), (4, 5))))

print(contains(sequence, ((1, 2), (6,))))

print(contains(sequence, ((3,), (6,))))

print(contains(sequence, ((6,), (1,))))

print(contains(sequence, ((1,), (2,))))

print(contains(sequence, ((3, 4),)))
# %%
sample_database = [
    (("a",), ("b",)),
    (("a",), ("b", "c"), ("a",)),
    (("b",), ("c",), ("a",)),
    (("b", "c"), ("a",))
]

pattern = (("b", "c"), ("a",))

for i, sequence in enumerate(sample_database, start=1):

    result = contains(sequence, pattern)

    print(f"S{i}: {result}")
# %%

# %%
dense_database = read_spmf("data/sample_dense.txt")

pattern = ((1,), (3,))

support = 0

for i, sequence in enumerate(dense_database, start=1):

    result = contains(sequence, pattern)

    print(f"S{i}: {result}")

    if result:
        support += 1

print("Pattern:", pattern)
print("Support:", support)
# %%
sparse_database = read_spmf("data/sample_sparse.txt")

pattern = ((1,), (2,))

support = 0

for i, sequence in enumerate(sparse_database, start=1):

    result = contains(sequence, pattern)

    print(f"S{i}: {result}")

    if result:
        support += 1

print("Pattern:", pattern)
print("Support:", support)