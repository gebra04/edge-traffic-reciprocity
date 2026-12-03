"""Previsão de fluxo e atribuição de rotas em rodadas."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from hashlib import blake2b
from heapq import heappop, heappush
from itertools import pairwise
import json
import math
import xml.etree.ElementTree as ET

Route = tuple[str, ...]


@dataclass(frozen=True)
class Edge:
    length: float
    speed: float
    lanes: int


class Network:
    def __init__(self, path, headway, regions=None):
        self.edges = {}
        self.links = defaultdict(lambda: defaultdict(list))
        self.headway = headway
        self.regions = regions or {}
        lanes = {}
        stack = []
        for event, element in ET.iterparse(path, events=('start', 'end')):
            if event == 'start':
                stack.append(element)
                continue
            if element.tag == 'edge' and element.get('function', '') in ('', 'normal'):
                edge_id = element.attrib['id']
                edge_lanes = element.findall('lane')
                if edge_lanes:
                    first = edge_lanes[0]
                    self.edges[edge_id] = Edge(
                        float(first.attrib['length']), float(first.attrib['speed']), len(edge_lanes)
                    )
                    for lane in edge_lanes:
                        lanes[edge_id, lane.attrib['index']] = self.permissions(
                            lane.get('allow'), lane.get('disallow', '')
                        )
            if element.tag == 'connection':
                source, target = element.attrib['from'], element.attrib['to']
                pair = (source, element.attrib['fromLane']), (target, element.attrib['toLane'])
                if all(key in lanes for key in pair):
                    self.links[source][target].append(tuple(lanes[key] for key in pair))
            stack.pop()
            if len(stack) == 1:
                stack[0].remove(element)

    @staticmethod
    @lru_cache(maxsize=64)
    def permissions(allowed, denied):
        return (frozenset(allowed.split()) if allowed is not None else None,
                frozenset(denied.split()))

    def permits(self, source, target, vehicle_class):
        return any(
            all((allow is None or vehicle_class in allow or 'all' in allow)
                and vehicle_class not in deny and 'all' not in deny for allow, deny in pair)
            for pair in self.links.get(source, {}).get(target, ())
        )

    def capacity(self, edge, seconds):
        return self.edges[edge].lanes * seconds / self.headway


@dataclass
class Vehicle:
    route: Route
    position: float
    vehicle_class: str


@dataclass
class Account:
    trip_reference: float
    assigned_cost: float = 0
    confirmed_cost: float = 0
    assigned: int = 0
    confirmed: int = 0


@dataclass
class Pending:
    last_divergent_index: int
    cost: float


@dataclass
class Swap:
    vehicle: str
    route: Route
    cost: float
    benefit: float
    delta: Counter


def chooses_participant(vehicle, share, seed):
    digest = blake2b(f'{seed}:{vehicle}'.encode(), digest_size=8).digest()
    return int.from_bytes(digest, 'big') < share * 2**64


def pick_swap(swaps, balances, tolerance):
    reference = min(swaps, key=lambda item: (-item.benefit, item.cost, item.vehicle, item.route))
    if balances is None:
        return reference, None
    candidates = [item for item in swaps if item.benefit >= reference.benefit * (1 - tolerance)]
    chosen = min(candidates, key=lambda item: (
        balances.get(item.vehicle, 0), -item.benefit, item.cost, item.vehicle, item.route
    ))
    protected = reference.vehicle if chosen.vehicle != reference.vehicle else None
    return chosen, protected


class Coordinator:
    def __init__(self, api, network, args, journal, identities):
        self.api = api
        self.network = network
        self.args = args
        self.journal = journal
        self.identities = identities
        self.balances = Counter()
        self.accounts = {}
        self.pending = {}
        self.participants = set()
        self.applied_routes = {}
        self.rounds = 0
        self.overwrites = 0
        self.route_checks = 0

    def identity(self, vehicle):
        return self.identities.get(vehicle, vehicle)

    def log(self, event, now, **data):
        self.journal.write(json.dumps(dict(event=event, time_s=now, **data)) + '\n')

    def observe(self, now):
        sim, api = self.api.simulation, self.api.vehicle
        self.participants.update(
            v for v in sim.getDepartedIDList()
            if chooses_participant(self.identity(v), self.args.participants, self.args.seed)
        )
        arrived = set(sim.getArrivedIDList())
        teleported = set(sim.getStartingTeleportIDList())
        for vehicle, expected in list(self.applied_routes.items()):
            pending = self.pending.get(vehicle)
            cancelled = vehicle in teleported
            if vehicle not in arrived and not cancelled:
                try:
                    route = tuple(api.getRoute(vehicle))
                except self.api.TraCIException as error:
                    cancelled = True
                    self.log('vehicle_unavailable', now, vehicle=vehicle, reason=str(error))
                else:
                    self.route_checks += 1
                    cancelled = route != expected
                    if cancelled:
                        self.overwrites += 1
                        self.log('route_overwritten', now, vehicle=vehicle, expected=expected, actual=route)
            if pending and (cancelled or vehicle in arrived
                            or api.getRouteIndex(vehicle) > pending.last_divergent_index):
                del self.pending[vehicle]
                if cancelled:
                    self.log('cancelled', now, vehicle=vehicle, reason='teleport_route_change_or_unavailable')
                else:
                    account = self.accounts[vehicle]
                    account.confirmed += 1
                    account.confirmed_cost += pending.cost
                    identity = self.identity(vehicle)
                    self.log('confirmed', now, vehicle=vehicle, identity=identity, cost_s=pending.cost)
                    if pending.cost > 0:
                        self.balances[identity] += self.args.credit_award
                        self.log('balance', now, vehicle=vehicle, identity=identity,
                                 delta=self.args.credit_award, balance=self.balances[identity])
            if cancelled or vehicle in arrived:
                del self.applied_routes[vehicle]

    def round(self, now):
        self.rounds += 1
        network, api = self.network, self.api.vehicle
        vehicles = {}
        occupied = set()
        for vehicle in self.api.vehicle.getIDList():
            index = api.getRouteIndex(vehicle)
            current = api.getRoadID(vehicle)
            if index < 0 or current not in network.edges:
                continue
            route = tuple(api.getRoute(vehicle)[index:])
            if route and route[0] == current and all(edge in network.edges for edge in route):
                occupied.add(current)
                vehicles[vehicle] = Vehicle(
                    route, api.getLanePosition(vehicle),
                    api.getVehicleClass(vehicle) if vehicle in self.participants else ''
                )

        speeds = {edge: self.api.edge.getLastStepMeanSpeed(edge) for edge in sorted(occupied)}
        speeds = {edge: speed for edge, speed in speeds.items() if speed >= 0}

        @lru_cache(maxsize=None)
        def travel(edge):
            info = network.edges[edge]
            return info.length / max(1.0, min(info.speed, speeds.get(edge, info.speed)))

        def shortest(start, end, vehicle_class, forbidden, limit):
            distances = {start: 0.0}
            parents = {}
            queue = [(0.0, start)]
            while queue:
                cost, edge = heappop(queue)
                if edge == end:
                    route = [end]
                    while route[-1] != start:
                        route.append(parents[route[-1]])
                    return tuple(reversed(route))
                if cost > distances[edge]:
                    continue
                for successor in network.links.get(edge, {}):
                    if successor == forbidden or not network.permits(edge, successor, vehicle_class):
                        continue
                    candidate = cost + travel(successor)
                    if candidate <= limit and candidate < distances.get(successor, math.inf):
                        distances[successor] = candidate
                        parents[successor] = edge
                        heappush(queue, (candidate, successor))
            return None

        def project(route, position):
            count = Counter()
            info = network.edges[route[0]]
            elapsed = -travel(route[0]) * min(max(position / info.length, 0), 1)
            for edge in route:
                elapsed += travel(edge)
                if elapsed < self.args.horizon:
                    count[edge, int(elapsed // self.args.interval)] += 1
            return elapsed, count

        def excess(cell, count):
            edge, interval = cell
            width = min(self.args.interval, self.args.horizon - interval * self.args.interval)
            return max(0.0, count - network.capacity(edge, width) * self.args.threshold)

        forecasts = {vehicle: project(state.route, state.position)
                     for vehicle, state in vehicles.items()}
        initial = Counter()
        for _, forecast in forecasts.values():
            initial.update(forecast)
        load = initial.copy()
        options = {}
        affected = set()
        assigned = set()
        for vehicle, state in sorted(vehicles.items()):
            if vehicle not in self.participants:
                continue
            remaining, old = forecasts[vehicle]
            account = self.accounts.setdefault(vehicle, Account(remaining))
            if vehicle in self.pending:
                continue
            hotspots = [cell for cell in old if excess(cell, load[cell]) > 0]
            if not hotspots:
                continue
            affected.add(vehicle)
            start, end = state.route[0], state.route[-1]
            avoidable = [cell for cell in hotspots if cell[0] not in (start, end)]
            critical = max(avoidable, key=lambda cell: (excess(cell, load[cell]), cell), default=None)
            current_valid = all(network.permits(a, b, state.vehicle_class)
                                for a, b in pairwise(state.route))
            current_tail = sum(travel(edge) for edge in state.route[1:])
            best = shortest(start, end, state.vehicle_class, None,
                            current_tail + 1e-9 if current_valid else math.inf)
            if not best:
                if not current_valid:
                    continue
                best = state.route
            fastest, best_load = project(best, state.position)
            trip_budget = min(self.args.max_extra, self.args.max_fraction * account.trip_reference)
            allowance = min(trip_budget - account.assigned_cost, self.args.max_fraction * fastest)
            if allowance < -1e-9:
                continue
            best_tail = sum(travel(edge) for edge in best[1:])
            alternate = (
                shortest(start, end, state.vehicle_class, critical[0], best_tail + allowance + 1e-9)
                if critical else None
            )
            valid = {best: (fastest, best_load)}
            if current_valid:
                valid[state.route] = (remaining, old)
            if alternate and alternate not in valid:
                valid[alternate] = project(alternate, state.position)
            for route, (duration, forecast) in sorted(valid.items()):
                cost = max(0.0, duration - fastest)
                if route != state.route and cost <= allowance + 1e-9:
                    delta = forecast.copy()
                    delta.subtract(old)
                    delta = Counter({cell: value for cell, value in delta.items() if value})
                    options.setdefault(vehicle, []).append((route, cost, delta))

        admissible = set(options)
        protected_vehicles = set()
        while options:
            swaps = []
            for vehicle, routes in options.items():
                for route, cost, delta in routes:
                    benefit = sum(excess(cell, load[cell]) - excess(cell, load[cell] + change)
                                  for cell, change in delta.items())
                    if benefit > 1e-9:
                        swaps.append(Swap(vehicle, route, cost, benefit, delta))
            if not swaps:
                break
            balances = ({v: self.balances[self.identity(v)] for v in options}
                        if self.args.mode == 'credits' else None)
            swap, protected = pick_swap(swaps, balances, self.args.benefit_tolerance)
            vehicle = swap.vehicle
            del options[vehicle]
            if not self.assign(now, vehicle, vehicles[vehicle].route, swap):
                continue
            assigned.add(vehicle)
            load.update(swap.delta)
            if protected:
                protected_vehicles.add(protected)

        for vehicle in sorted(protected_vehicles - assigned):
            identity = self.identity(vehicle)
            debit = min(self.balances[identity], self.args.credit_debit)
            self.balances[identity] -= debit
            if debit:
                self.log('balance', now, vehicle=vehicle, identity=identity,
                         delta=-debit, balance=self.balances[identity], reason='priority_used')

        overloaded = []
        for edge, interval in sorted(initial.keys() | load.keys()):
            cell = edge, interval
            if excess(cell, initial[cell]) or excess(cell, load[cell]):
                width = min(self.args.interval, self.args.horizon - interval * self.args.interval)
                begin = now + interval * self.args.interval
                overloaded.append(dict(
                    edge=edge, region=network.regions.get(edge), start_s=begin, end_s=begin + width,
                    capacity=network.capacity(edge, width), before=initial[cell], after=load[cell],
                    excess=excess(cell, load[cell]),
                ))
        self.log('round', now, active=len(vehicles), overload=overloaded,
                 residual=sum(cell['excess'] for cell in overloaded),
                 without_admissible=sorted(affected - admissible),
                 admissible_without_assignment=sorted(admissible - assigned))

    def assign(self, now, vehicle, original, swap):
        api = self.api.vehicle
        previous_route = tuple(api.getRoute(vehicle))
        try:
            api.setRoute(vehicle, swap.route)
            if not api.isRouteValid(vehicle):
                api.setRoute(vehicle, original)
                raise ValueError('SUMO rejeitou a conectividade')
        except (self.api.TraCIException, ValueError) as error:
            self.log('rejected', now, vehicle=vehicle, reason=str(error))
            return False
        accepted = tuple(api.getRoute(vehicle))
        index = api.getRouteIndex(vehicle)
        if tuple(accepted[index:]) != swap.route:
            if accepted != previous_route:
                api.setRoute(vehicle, original)
            self.log('rejected', now, vehicle=vehicle, reason='rota aplicada diverge da atribuição')
            return False

        suffix = 0
        for old, new in zip(reversed(original), reversed(swap.route)):
            if old != new:
                break
            suffix += 1
        self.applied_routes[vehicle] = accepted
        self.pending[vehicle] = Pending(index + len(swap.route) - suffix - 1, swap.cost)
        account = self.accounts[vehicle]
        account.assigned += 1
        account.assigned_cost += swap.cost
        self.log('assigned', now, vehicle=vehicle, identity=self.identity(vehicle),
                 original=original, route=swap.route, cost_s=swap.cost, benefit=swap.benefit)
        return True
