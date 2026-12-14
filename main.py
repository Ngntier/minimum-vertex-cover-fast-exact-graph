"""Exact minimum vertex cover sizes for a batch of small undirected graphs.

Strategy per graph: strip isolated vertices, split into connected
components, repeatedly fold leaves (a leaf's neighbour belongs to some
minimum cover), solve bipartite components by Koenig's theorem (maximum
matching), and solve the rest as a maximum clique on the complement graph
with a bitset branch-and-bound using a greedy colouring bound.  The cover
size of a component is its vertex count minus its independence number.
"""
import os
import sys


def matching_size(adj, verts, colour):
    """Maximum bipartite matching; colour[v] is 0 or 1 for v in verts."""
    match_r = {}

    def augment(u, seen):
        bits = adj[u]
        while bits:
            lsb = bits & -bits
            w = lsb.bit_length() - 1
            bits ^= lsb
            if w in seen:
                continue
            seen.add(w)
            if w not in match_r or augment(match_r[w], seen):
                match_r[w] = u
                return True
        return False

    total = 0
    for v in verts:
        if colour[v] == 0 and augment(v, set()):
            total += 1
    return total


def bipartite_colour(adj, mask):
    """2-colouring dict for the induced subgraph, or None if not bipartite."""
    # plain BFS colouring (n <= 40, clarity beats cleverness here)
    colour = {}
    rest = mask
    while rest:
        lsb = rest & -rest
        start = lsb.bit_length() - 1
        colour[start] = 0
        queue = [start]
        rest ^= lsb
        head = 0
        while head < len(queue):
            v = queue[head]
            head += 1
            nb = adj[v] & mask
            while nb:
                b = nb & -nb
                w = b.bit_length() - 1
                nb ^= b
                c = colour.get(w)
                if c is None:
                    colour[w] = colour[v] ^ 1
                    queue.append(w)
                    rest &= ~b
                elif c == colour[v]:
                    return None
    return colour


def independence_number(adj, mask):
    """Exact alpha of the induced subgraph on mask, via max clique of the
    complement with greedy-colouring bounds (bitset branch and bound)."""
    verts = []
    m = mask
    while m:
        b = m & -m
        verts.append(b.bit_length() - 1)
        m ^= b
    # complement adjacency restricted to mask (no self loops)
    comp = {}
    for v in verts:
        comp[v] = mask & ~adj[v] & ~(1 << v)

    # greedy independent set in the original graph: a first lower bound
    best = 0
    cand = mask
    greedy = 0
    while cand:
        # pick the vertex of fewest neighbours inside cand
        pick, pick_deg = -1, 99
        c = cand
        while c:
            b = c & -c
            v = b.bit_length() - 1
            c ^= b
            d = (adj[v] & cand).bit_count()
            if d < pick_deg:
                pick, pick_deg = v, d
                if d == 0:
                    break
        greedy += 1
        cand &= ~adj[pick] & ~(1 << pick)
    best = greedy

    def colour_sort(p):
        ordered = []
        bounds = []
        colour = 0
        rest = p
        while rest:
            colour += 1
            avail = rest
            while avail:
                b = avail & -avail
                v = b.bit_length() - 1
                ordered.append(v)
                bounds.append(colour)
                rest &= ~b
                avail &= ~b & ~comp[v]
        return ordered, bounds

    sys.setrecursionlimit(10000)

    def expand(depth, p, ordered, bounds):
        nonlocal best
        for i in range(len(ordered) - 1, -1, -1):
            if depth + bounds[i] <= best:
                return
            v = ordered[i]
            new_p = p & comp[v]
            if new_p:
                o2, b2 = colour_sort(new_p)
                expand(depth + 1, new_p, o2, b2)
            elif depth + 1 > best:
                best = depth + 1
            p &= ~(1 << v)

    ordered, bounds = colour_sort(mask)
    expand(0, mask, ordered, bounds)
    return best


def cover_size(n, adj):
    """Minimum vertex cover size of one graph given adjacency bitmasks."""
    mask = 0
    for v in range(n):
        if adj[v]:
            mask |= 1 << v
    answer = 0
    # leaf folding: a leaf's only neighbour is in some minimum cover
    changed = True
    while changed:
        changed = False
        m = mask
        while m:
            b = m & -m
            v = b.bit_length() - 1
            m ^= b
            nb = adj[v] & mask
            if nb and not (nb & (nb - 1)):
                u = nb.bit_length() - 1
                answer += 1
                mask &= ~(1 << v) & ~(1 << u)
                changed = True
                m = mask
    # drop vertices left isolated by folding
    m = mask
    while m:
        b = m & -m
        v = b.bit_length() - 1
        m ^= b
        if not (adj[v] & mask):
            mask &= ~b
    # solve each connected component on its own
    while mask:
        lsb = mask & -mask
        comp_mask = lsb
        frontier = lsb
        while frontier:
            nxt = 0
            f = frontier
            while f:
                b = f & -f
                nxt |= adj[b.bit_length() - 1]
                f ^= b
            nxt &= mask & ~comp_mask
            comp_mask |= nxt
            frontier = nxt
        mask &= ~comp_mask
        size = comp_mask.bit_count()
        colour = bipartite_colour(adj, comp_mask)
        if colour is not None:
            verts = list(colour)
            answer += matching_size(adj, verts, colour)
        else:
            answer += size - independence_number(adj, comp_mask)
    return answer


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    out = []
    for _ in range(nums[0]):
        n, m = nums[pos], nums[pos + 1]
        pos += 2
        adj = [0] * n
        for _ in range(m):
            u, v = nums[pos], nums[pos + 1]
            pos += 2
            if u != v:
                adj[u] |= 1 << v
                adj[v] |= 1 << u
        out.append(str(cover_size(n, adj)))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    if os.path.isdir(in_dir):
        for entry in sorted(os.listdir(in_dir)):
            if entry.endswith(".in"):
                name = entry
                break
    if name is None:
        sys.stdout.write(solve(sys.stdin.buffer.read()))
        return
    with open(os.path.join(in_dir, name), "rb") as fh:
        result = solve(fh.read())
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
