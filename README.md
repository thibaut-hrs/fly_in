*This project has been created as part of the 42 curriculum by thours.*

# Fly In

## Description

Fly In is a Python simulation that routes a fleet of drones from one start
hub to one end hub through a constrained network. Maps define zones,
bidirectional connections, capacities, colours, and special zone types.
The simulator outputs every movement turn by turn and provides a Pygame view
for exploring the supplied maps.

## Instructions

Requirements: Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
make install
make run
```

Useful development commands:

```bash
make lint
make debug
make clean
```

The provided maps are in `maps/easy`, `maps/medium`, `maps/hard`, and
`maps/challenger`. The map format begins with `nb_drones`, followed by zone
definitions and bidirectional `connection` definitions.

## Algorithm

The pathfinder runs Dijkstra once backwards from the end hub. It stores the
remaining travel cost for every zone, including the two-turn cost of entering
a restricted zone.

At each turn, a drone considers every adjacent zone that moves it closer to
the goal. The scheduler keeps choices whose total route cost is at most two
turns longer than the local best choice. It ranks them by remaining cost,
current zone occupancy, planned link traffic, and the preference for priority
zones. This lets drones use an alternate branch when the shortest one is busy.

The scheduler validates zone and link capacities before accepting each move.
For a restricted movement, it reserves the destination for the next turn and
builds one non-recursive feasibility plan. The drone is sent only when the
destination can be cleared before its mandatory arrival.

## Visualisation

The Pygame interface displays zones, connections, capacities, drone sprites,
and animated movements. Zone colours from map metadata are used when valid,
making blocked, restricted, priority, start, and end areas easier to identify.

## Example

`maps/easy/02_simple_fork.txt` routes four drones through two equal branches:

```text
D0-junction D1-junction
D0-path_a D1-path_b D2-junction D3-junction
D0-goal D1-goal D2-path_a D3-path_b
D2-goal D3-goal
```

The simulation completes in four turns.

## Resources

- [Python documentation](https://docs.python.org/3/)
- [Dijkstra's algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Pygame documentation](https://www.pygame.org/docs/)
- [uv documentation](https://docs.astral.sh/uv/)

AI was used as a learning and review aid: to discuss the routing strategy,
identify the recursive scheduling performance issue, improve type annotations,
and review documentation. All implementation choices and generated changes
were reviewed and validated by the project author.
