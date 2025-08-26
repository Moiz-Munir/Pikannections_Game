# Imports
import pandas as pd
import random
import os
from pathlib import Path

# Load Data
DATA_PATH = Path(__file__).parent / "data" / "pokedex.csv"
df = pd.read_csv(DATA_PATH)
df.columns = [c.strip() for c in df.columns]

# Ensure boolean flags exist
flag_cols = [
    "Legendary", "Mythical", "Paradox", "Starter",
    "Signature Move", "Signature Ability"
]
for col in flag_cols:
    if col not in df.columns:
        df[col] = False

# Stats and types
all_stats = [s for s in ["BST","HP","Attack","Defense","Special Attack","Special Defense","Speed"] if s in df.columns]
type_cols = [c for c in ["Type 1","Type 2"] if c in df.columns]
all_types = sorted({t for c in type_cols for t in df[c].dropna().unique()})


# Helpers
def sample_four(mask, avoid):
    """Return 4 unique Pokémon indices from mask, avoiding used ones."""
    candidates = df.loc[mask & (~df.index.isin(avoid)), ["Name"]].dropna()
    if len(candidates) < 4:
        return None
    return candidates.sample(4).index.tolist()


# Categories

def cat_flag(flag, label, avoid):
    picks = sample_four(df[flag] == True, avoid)
    return (label, picks) if picks else None

def cat_legendary(avoid): 
    return cat_flag("Legendary", "Legendary Pokémon", avoid)
def cat_mythical(avoid): 
    return cat_flag("Mythical", "Mythical Pokémon", avoid)
def cat_paradox(avoid): 
    return cat_flag("Paradox", "Paradox Pokémon", avoid)
def cat_starter(avoid): 
    return cat_flag("Starter", "Starter Pokémon", avoid)
def cat_signature_move(avoid):
    return cat_flag("Signature Move", "Signature Moves", avoid)
def cat_signature_ability(avoid): 
    return cat_flag("Signature Ability", "Signature Abilities", avoid)

def cat_mega(avoid):
    picks = sample_four(df["Name"].str.contains("Mega ", na=False), avoid)
    if picks is None:
        return None
    return ("Mega Evolutions", picks)


def cat_highest_stat(avoid):
    if len(all_stats) == 0:
        return None

    stat = random.choice(all_stats)
    top = df.sort_values(stat, ascending=False).head(20)
    picks = [i for i in top.index if i not in avoid]

    if len(picks) < 4:
        return None

    return (f"Highest {stat}", random.sample(picks, 4))


def cat_lowest_stat(avoid):
    if len(all_stats) == 0:
        return None

    stat = random.choice(all_stats)
    low = df.sort_values(stat).head(30)
    picks = [i for i in low.index if i not in avoid]

    if len(picks) < 4:
        return None

    return (f"Lowest {stat}", random.sample(picks, 4))


def cat_types_pair(avoid):
    if len(type_cols) < 2:
        return None

    combos = df.groupby(["Type 1", "Type 2"])["Name"].count().reset_index()
    combos = combos[combos["Name"] >= 4]

    if combos.empty:
        return None

    row = combos.sample(1).iloc[0]
    mask = (df["Type 1"] == row["Type 1"]) & (df["Type 2"] == row["Type 2"])
    picks = sample_four(mask, avoid)

    if picks is None:
        return None

    return (f"{row['Type 1']}/{row['Type 2']} Types", picks)


def cat_highest_stat_for_type(avoid):
    if len(all_stats) == 0 or len(all_types) == 0:
        return None

    stat = random.choice(all_stats)
    t = random.choice(all_types)

    mask = False
    for c in type_cols:
        mask = mask | (df[c] == t)

    subset = df.loc[mask].sort_values(stat, ascending=False).head(12)
    picks = [i for i in subset.index if i not in avoid]

    if len(picks) < 4:
        return None

    return (f"Highest {stat} among {t}-types", random.sample(picks, 4))


def cat_lowest_stat_for_type(avoid):
    if len(all_stats) == 0 or len(all_types) == 0:
        return None

    stat = random.choice(all_stats)
    t = random.choice(all_types)

    mask = False
    for c in type_cols:
        mask = mask | (df[c] == t)

    subset = df.loc[mask].sort_values(stat).head(20)
    picks = [i for i in subset.index if i not in avoid]

    if len(picks) < 4:
        return None

    return (f"Lowest {stat} among {t}-types", random.sample(picks, 4))


def cat_same_two_stats_equal(avoid):
    if len(all_stats) < 2:
        return None

    for _ in range(20):
        s1, s2 = random.sample(all_stats, 2)
        picks = sample_four(df[s1] == df[s2], avoid)
        if picks is not None:
            return (f"Same {s1}/{s2}", picks)

    return None


def cat_pokedex_number_ending(avoid):
    if "Pokedex" not in df.columns:
        return None

    for _ in range(50):
        end = random.randint(0, 99)
        picks = sample_four((df["Pokedex"] % 100) == end, avoid)
        if picks is not None:
            return (f"Pokedex # ending in {end:02d}", picks)

    return None


# Pools
easy_pool = [cat_legendary, cat_mythical, cat_paradox, cat_starter, cat_mega]
medium_pool = [cat_highest_stat, cat_lowest_stat, cat_signature_move, cat_signature_ability, cat_types_pair]
hard_pool = [cat_highest_stat_for_type, cat_lowest_stat_for_type]
impossible_pool = [cat_same_two_stats_equal, cat_pokedex_number_ending]
all_pools = easy_pool + medium_pool + hard_pool + impossible_pool

# Puzzle Generation
def build_puzzle(seed=None):
    """Build a Connections-style puzzle with 4 categories of Pokémon."""
    if seed is not None:
        random.seed(seed)

    used = set()
    chosen = []

    def pick_from(pool, attempts=20):
        for _ in range(attempts):
            fn = random.choice(pool)
            res = fn(used)
            if res is not None:
                name, picks = res
                if all(i not in used for i in picks):
                    used.update(picks)
                    return res
        return None

    # Try one from each pool
    for pool in [easy_pool, medium_pool, hard_pool, impossible_pool]:
        got = pick_from(pool)
        if got is None:
            got = pick_from(all_pools)
        if got is not None:
            chosen.append(got)

    if len(chosen) < 4:
        return None

    # Build final board
    random.shuffle(chosen)
    cards = []
    for cat, picks in chosen:
        for i in picks:
            cards.append({"name": df.loc[i, "Name"], "category": cat})

    random.shuffle(cards)

    return {
        "categories": [c for c, _ in chosen],
        "sets": [
            {"category": c, "members": [df.loc[i, "Name"] for i in p]}
            for c, p in chosen
        ],
        "board": cards
    }