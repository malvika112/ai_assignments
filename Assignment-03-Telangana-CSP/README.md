# Telangana District Map Coloring using AC-3 and CSP

This project colors the map of Telangana's 33 districts so that no two neighboring districts share the same color. The problem is modeled as a Constraint Satisfaction Problem (CSP). It is solved using the AC-3 (Arc Consistency 3) algorithm combined with backtracking search.

## Table of Contents

1. Problem Statement
2. Project Structure
3. Requirements
4. How to Run
5. Dataset Description
6. Methodology
7. The AC-3 Algorithm
8. Backtracking Search with Arc Consistency (MAC)
9. Code Walkthrough
10. Results
11. Complexity
12. Customization
13. Limitations and Data Accuracy
14. Troubleshooting
15. References

## 1. Problem Statement

Given the 33 districts of Telangana and the borders between them, assign a color to every district such that any two districts that share a border get different colors. Find a valid assignment using as few colors as possible, and show how constraint propagation (AC-3) is used to solve it.

## 2. Project Structure

```
.
|-- telangana_ac3_csp.py        Main program (CSP model, AC-3, backtracking)
|-- telangana_districts.csv     Dataset of districts (nodes)
|-- telangana_adjacency.csv     Dataset of bordering district pairs (edges)
|-- README.md                   This file
```

All three data and code files must be kept in the same folder when running the program.

## 3. Requirements

- Python 3.7 or later
- No external libraries. Only the Python standard library is used (`csv`, `collections`, `copy`).

## 4. How to Run

### On a local computer

1. Place `telangana_ac3_csp.py`, `telangana_districts.csv` and `telangana_adjacency.csv` in one folder.
2. Open a terminal or command prompt in that folder.
3. Run:

```
python telangana_ac3_csp.py
```

If `python` is not recognized, try `python3 telangana_ac3_csp.py` or `py telangana_ac3_csp.py`.

### In Google Colab

1. Open a new notebook and upload the three files using the file panel on the left.
2. Run in a cell:

```python
!python telangana_ac3_csp.py
```

### Using the solver from other code

```python
import telangana_ac3_csp as t

t.solve(4)    # solve with 4 colors
t.solve(3)    # try with 3 colors
t.solve(4, "my_districts.csv", "my_edges.csv")   # use custom data files
```

### Expected output

```
Districts: 33 | Edges: 76 | Colors: 4
AC-3 preprocessing: arc-consistent (...)
Solved. nodes=33, backtracks=0

Red (10): ...
Green (10): ...
Blue (7): ...
Yellow (6): ...
```

## 5. Dataset Description

The data is stored in two CSV files.

**telangana_districts.csv**

| Column   | Description            |
|----------|------------------------|
| district | Name of the district   |

It contains 33 rows, one per district.

**telangana_adjacency.csv**

| Column     | Description                      |
|------------|----------------------------------|
| district_a | First district of a border pair  |
| district_b | Second district of the pair      |

Each row means that the two districts share a border. A border only needs to be listed once. The program automatically treats it as two-way. The file contains 76 border pairs.

The loader (`load_dataset`) raises an error if an edge names a district that is not in the districts file. This catches spelling mistakes in the data.

## 6. Methodology

### 6.1 Modeling as a CSP

A CSP is defined by three components.

| Component   | In this project                                                     |
|-------------|---------------------------------------------------------------------|
| Variables   | The 33 districts                                                    |
| Domains     | The set of available colors for each district (4 colors by default) |
| Constraints | For every pair of bordering districts, their colors must differ     |

The constraints are binary (each involves exactly two variables), so the problem can be drawn as a constraint graph. Each district is a node and each border is an edge. Each undirected edge is treated as two directed arcs, so 76 borders give 152 arcs.

### 6.2 Solution pipeline

1. Load districts and borders from the CSV files.
2. Build a symmetric neighbor table.
3. Initialize every district with the full color domain.
4. Run AC-3 once to check consistency of the initial problem.
5. Run backtracking search, re-running AC-3 after every assignment.
6. Verify the final coloring against every border.
7. Print the districts grouped by color.

## 7. The AC-3 Algorithm

### 7.1 Arc consistency

An arc (Xi, Xj) is arc-consistent if, for every value in the domain of Xi, there is at least one value in the domain of Xj that satisfies the constraint between them. A value in Xi with no such partner can never be part of a solution, so it is removed.

### 7.2 Example

Suppose Hyderabad has domain {Red} and Rangareddy has domain {Red, Blue}, with the constraint that they must differ.

- Check the arc (Rangareddy, Hyderabad). Red in Rangareddy has no compatible value in Hyderabad, so Red is removed.
- Rangareddy now has domain {Blue}.
- Because Rangareddy's domain shrank, arcs pointing into Rangareddy from its other neighbors must be checked again.

### 7.3 Pseudocode

```
function AC3(csp):
    queue = all arcs (Xi, Xj) in the csp
    while queue is not empty:
        (Xi, Xj) = queue.pop()
        if REVISE(csp, Xi, Xj):
            if domain of Xi is empty:
                return False          # inconsistent, no solution
            for each neighbor Xk of Xi, Xk != Xj:
                queue.add((Xk, Xi))
    return True

function REVISE(csp, Xi, Xj):
    revised = False
    for each value x in domain of Xi:
        if no value y in domain of Xj satisfies constraint(x, y):
            remove x from domain of Xi
            revised = True
    return revised
```

### 7.4 Why AC-3 alone does not solve this problem

For a "not equal" constraint, `REVISE` can only remove a value x from Xi when the neighbor Xj has exactly one color left and that color equals x. At the start every district has all colors available, so AC-3 removes nothing. The program reports that the domains are unchanged and that search is needed. AC-3 becomes powerful once variables begin to be assigned, which is why it is combined with backtracking.

## 8. Backtracking Search with Arc Consistency (MAC)

The solver uses Maintaining Arc Consistency (MAC). It is a backtracking search that runs AC-3 after each assignment to propagate its effects.

```
function BACKTRACK(assignment, domains):
    if assignment is complete:
        return assignment
    var = SELECT-UNASSIGNED-VARIABLE(domains)
    for each color in domains[var]:
        new_domains = copy of domains
        new_domains[var] = {color}
        if AC3(new_domains, starting from arcs into var):
            assignment[var] = color
            result = BACKTRACK(assignment, new_domains)
            if result is not failure:
                return result
            remove var from assignment
    return failure
```

### Heuristics used

- **MRV (Minimum Remaining Values):** choose the unassigned district with the fewest colors left in its domain. The most constrained district is the most likely to fail, so failures are found early.
- **Degree tie-break:** when several districts have the same number of remaining colors, choose the one with the most neighbors.
- **Incremental AC-3:** after assigning a color to a district, the queue starts only with arcs pointing into that district, instead of all arcs. This makes propagation cheap.

## 9. Code Walkthrough

| Function / Class    | Purpose                                                                  |
|---------------------|--------------------------------------------------------------------------|
| `load_dataset()`    | Reads the two CSV files into an adjacency dictionary                     |
| `build_neighbors()` | Makes the adjacency symmetric so every border works in both directions   |
| `MapColoringCSP`    | Holds variables, neighbors and initial domains; generates all arcs       |
| `revise()`          | Removes unsupported colors from one district's domain                    |
| `ac3()`             | Queue-based arc consistency over all or selected arcs                    |
| `select_unassigned()` | MRV with degree tie-break for choosing the next district               |
| `backtrack()`       | Recursive search that calls AC-3 after each assignment (MAC)             |
| `verify()`          | Checks that no two neighboring districts share a color                   |
| `solve()`           | Runs the full pipeline and prints the result                             |

Domains are copied before each trial assignment so that when a branch fails, the previous state is restored by simply discarding the copy.

## 10. Results

With 4 colors the solver finds a valid coloring after 33 assignments with no backtracking.

| Color  | Count | Districts |
|--------|-------|-----------|
| Red    | 10 | Bhadradri Kothagudem, Hanumakonda, Hyderabad, Komaram Bheem Asifabad, Nagarkurnool, Nirmal, Peddapalli, Rajanna Sircilla, Sangareddy, Yadadri Bhuvanagiri |
| Green  | 10 | Jangaon, Jogulamba Gadwal, Kamareddy, Karimnagar, Khammam, Mahabubnagar, Mancherial, Medchal-Malkajgiri, Mulugu, Nalgonda |
| Blue   | 7  | Adilabad, Jagtial, Jayashankar Bhupalpally, Mahabubabad, Narayanpet, Rangareddy, Siddipet |
| Yellow | 6  | Medak, Nizamabad, Suryapet, Vikarabad, Wanaparthy, Warangal |

With 3 colors the search exhausts all possibilities and reports that no valid coloring exists. This is consistent with the Four Color Theorem, which guarantees that 4 colors are enough for any planar map but does not guarantee that 3 are.

The exact color assignment can differ if the dataset is edited or if tie-breaking changes, but any valid output has no bordering districts sharing a color.

## 11. Complexity

Let e be the number of directed arcs (152 here) and d the domain size (4 here).

- **AC-3:** worst case O(e * d^3) time. Each arc can be re-added to the queue at most d times, and each `revise` call costs up to O(d^2) in a straightforward implementation.
- **Backtracking:** worst case exponential in the number of variables. In practice, MRV and arc consistency prune the search heavily, and this map is solved without any backtracking.

## 12. Customization

- **Change the number of colors:** call `solve(n)` with n between 1 and 6, or extend the `palette` list in `solve()` for more.
- **Edit the map data:** add or remove rows in `telangana_adjacency.csv`. No code change is needed.
- **Use another state or country:** replace both CSV files with new districts and borders. The solver is not specific to Telangana.
- **Change heuristics:** modify `select_unassigned()` to try other variable orderings, or add a value-ordering heuristic such as least constraining value.

## 13. Limitations and Data Accuracy

- The adjacency data was compiled from general geographic knowledge and has not been checked against an official boundary dataset. Some border pairs may be missing or wrong. Compare the CSV with an official district map and correct it as needed.
- The dataset reflects the 33-district structure of Telangana. If districts are reorganized, update both CSV files.
- For a more reliable dataset, district boundary shapefiles or GeoJSON from government open-data portals can be used. With a library such as geopandas, adjacency can be generated automatically by checking which district polygons touch.
- The program finds one valid coloring, not all of them, and does not minimize the number of colors automatically. Minimum colors are found by running `solve()` with decreasing values.

## 14. Troubleshooting

| Problem | Cause and fix |
|---------|---------------|
| `FileNotFoundError` for a CSV file | The CSV files are not in the folder you ran the command from. Run from the correct folder or pass full paths to `solve()`. |
| `ModuleNotFoundError: telangana_ac3_csp` | The `.py` file is not in the same folder as your notebook or script. |
| `ValueError: Edge uses unknown district` | A district name in the adjacency file is misspelled or missing from the districts file. Fix the name. |
| `python` is not recognized | Use `python3` or `py`, or install Python and add it to PATH. |
| "No valid coloring exists" | Too few colors for this map, or an incorrect edge in the data. Try more colors or recheck the CSV. |

## 15. References

- Mackworth, A. K. (1977). Consistency in Networks of Relations. Artificial Intelligence, 8(1), 99-118. (Original AC-3 paper)
- Russell, S. and Norvig, P. Artificial Intelligence: A Modern Approach. Chapter on Constraint Satisfaction Problems.
- Appel, K. and Haken, W. (1977). The Four Color Theorem proof.
