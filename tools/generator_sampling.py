def distance_squared(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def select_farthest(candidates, count, initial=()):
    remaining = sorted(set(candidates) - set(initial))
    reference = set(initial)
    chosen = []
    if not reference and remaining:
        first = remaining.pop(0)
        chosen.append(first)
        reference.add(first)
    distance = distance_squared
    nearest = {}
    if remaining and len(chosen) < count:
        nearest = {
            cell: min(distance(cell, other) for other in reference)
            for cell in remaining
        }
    while remaining and len(chosen) < count:
        cell = max(remaining, key=lambda p: (nearest[p], -p[0], -p[1]))
        chosen.append(cell)
        remaining.remove(cell)
        for other in remaining:
            candidate_distance = distance(other, cell)
            if candidate_distance < nearest[other]:
                nearest[other] = candidate_distance
    assert len(chosen) == count, ("Zu wenige Kandidaten", count, len(chosen))
    return chosen
