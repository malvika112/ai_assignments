"""
Telangana district map coloring as a CSP, solved with AC-3 + backtracking (MAC).
Variables : 33 districts
Domains   : a set of colors (default 4, per the Four Color Theorem)
Constraint: adjacent districts must have different colors (binary, "!=")
Dataset: telangana_districts.csv (33 districts) and telangana_adjacency.csv
(one row per adjacent pair). Edit the CSVs to correct any border.
"""

# Importing required libraries
from collections import deque
from copy import deepcopy
import csv, sys

# gathering and loading data
def load_dataset(districts_csv="telangana_districts.csv",
                 edges_csv="telangana_adjacency.csv"):
    """Load districts (nodes) and adjacent pairs (edges) from CSV files."""
    with open(districts_csv, newline="") as f:
        districts = [r["district"].strip() for r in csv.DictReader(f)]
    adj = {d: [] for d in districts}
    with open(edges_csv, newline="") as f:
        for r in csv.DictReader(f):
            a, b = r["district_a"].strip(), r["district_b"].strip()
            if a not in adj or b not in adj:
                raise ValueError(f"Edge uses unknown district: {a} - {b}")
            adj[a].append(b)
    return adj


#analysing neighbors
def build_neighbors(adj):
    """Symmetrize the adjacency so every edge is bidirectional."""
    nb = {d: set() for d in adj}
    for d, ns in adj.items():
        for n in ns:
            assert n in adj, f"Unknown district: {n}"
            nb[d].add(n)
            nb[n].add(d)
    return nb


#CSP algorithm
class MapColoringCSP:
    def __init__(self, neighbors, colors):
        self.variables = list(neighbors)
        self.neighbors = neighbors
        self.domains = {v: set(colors) for v in self.variables}

    def arcs(self):
        return [(x, y) for x in self.variables for y in self.neighbors[x]]


#domain revising
def revise(domains, xi, xj):
    """Remove values from D(xi) with no supporting value in D(xj) (constraint: !=)."""
    revised = False
    for a in list(domains[xi]):
        # a is unsupported iff D(xj) has no value b with a != b
        if not any(a != b for b in domains[xj]):
            domains[xi].discard(a)
            revised = True
    return revised


#AC3 algoirthm
def ac3(csp, domains=None, queue=None):
    """AC-3. Returns False if some domain becomes empty (inconsistent)."""
    domains = csp.domains if domains is None else domains
    queue = deque(csp.arcs() if queue is None else queue)
    while queue:
        xi, xj = queue.popleft()
        if revise(domains, xi, xj):
            if not domains[xi]:
                return False
            for xk in csp.neighbors[xi]:
                if xk != xj:
                    queue.append((xk, xi))
    return True



def select_unassigned(csp, domains, assignment):
    """MRV heuristic, ties broken by degree."""
    unassigned = [v for v in csp.variables if v not in assignment]
    return min(unassigned, key=lambda v: (len(domains[v]), -len(csp.neighbors[v])))


def backtrack(csp, domains, assignment, stats):
    """Backtracking search that maintains arc consistency (MAC) after each assignment."""
    if len(assignment) == len(csp.variables):
        return assignment
    var = select_unassigned(csp, domains, assignment)
    for color in sorted(domains[var]):
        stats["nodes"] += 1
        new_domains = deepcopy(domains)
        new_domains[var] = {color}
        queue = [(n, var) for n in csp.neighbors[var]]
        if ac3(csp, new_domains, queue):
            assignment[var] = color
            result = backtrack(csp, new_domains, assignment, stats)
            if result:
                return result
            del assignment[var]
        stats["backtracks"] += 1
    return None


def verify(neighbors, assignment):
    return all(assignment[a] != assignment[b] for a in neighbors for b in neighbors[a])

#final function
def solve(num_colors=4, districts_csv="telangana_districts.csv",
          edges_csv="telangana_adjacency.csv"):
    palette = ["Red", "Green", "Blue", "Yellow", "Purple", "Orange"][:num_colors]
    neighbors = build_neighbors(load_dataset(districts_csv, edges_csv))
    csp = MapColoringCSP(neighbors, palette)

    print(f"Districts: {len(csp.variables)} | Edges: {sum(map(len, neighbors.values())) // 2} "
          f"| Colors: {num_colors}")

    if not ac3(csp):
        print("AC-3 found an inconsistency: no solution.")
        return None
    print("AC-3 preprocessing: arc-consistent (domains unchanged for != constraints "
          "with >=2 colors, so search is needed).")

    stats = {"nodes": 0, "backtracks": 0}
    solution = backtrack(csp, csp.domains, {}, stats)
    if solution is None:
        print(f"No valid {num_colors}-coloring exists.")
        return None

    assert verify(neighbors, solution), "Invalid coloring!"
    print(f"Solved. nodes={stats['nodes']}, backtracks={stats['backtracks']}\n")
    for color in palette:
        group = sorted(d for d, c in solution.items() if c == color)
        if group:
            print(f"{color} ({len(group)}): {', '.join(group)}")
    return solution


if __name__ == "__main__":
    solve(4)
