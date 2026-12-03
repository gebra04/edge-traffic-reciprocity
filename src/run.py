"""Executa uma janela do SUMO e grava resultados em output/."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import shutil
import socket
import tempfile
import xml.etree.ElementTree as ET

import traci

from coordenador import Coordinator, Network

ROOT = Path(__file__).resolve().parents[1]


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('original', 'no-credits', 'credits'), default='original')
    parser.add_argument('--config', type=Path, default=ROOT / 'dataset/RIO/meso.sumo.cfg')
    parser.add_argument('--output', type=Path, default=ROOT / 'output')
    parser.add_argument('--begin', type=int, help='Início da simulação em segundos após a meia-noite')
    parser.add_argument('--seconds', type=int, default=600)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--routing-algorithm', choices=('dijkstra', 'astar', 'CH', 'CHWrapper'))
    parser.add_argument('--rerouting-threads', type=int)
    parser.add_argument('--round-seconds', type=int, default=60)
    parser.add_argument('--horizon', type=int, default=300)
    parser.add_argument('--interval', type=int, default=60)
    parser.add_argument('--threshold', type=float, default=0.85)
    parser.add_argument('--headway', type=float)
    parser.add_argument('--participants', type=float, default=0.1)
    parser.add_argument('--max-extra', type=float, default=600)
    parser.add_argument('--max-fraction', type=float, default=0.5)
    parser.add_argument('--benefit-tolerance', type=float, default=0.05)
    parser.add_argument('--credit-award', type=int, default=1)
    parser.add_argument('--credit-debit', type=int, default=1)
    parser.add_argument('--identities', type=Path, help='JSON com mapeamento de ID de viagem para ID persistente')
    args = parser.parse_args(argv)
    if args.begin is not None and args.begin < 0:
        parser.error('begin precisa ser não negativo')
    for name in ('seconds', 'round_seconds', 'horizon', 'interval', 'rerouting_threads', 'headway'):
        value = getattr(args, name)
        if value is not None and (not math.isfinite(value) or value <= 0):
            parser.error(f'{name} precisa ser positivo e finito')
    for name in ('threshold', 'participants', 'max_fraction', 'benefit_tolerance'):
        if not 0 <= getattr(args, name) <= 1:
            parser.error(f'{name} precisa estar entre 0 e 1')
    if args.threshold == 0:
        parser.error('threshold precisa ser positivo')
    if not math.isfinite(args.max_extra) or min(args.max_extra, args.credit_award, args.credit_debit) < 0:
        parser.error('limites e valores de crédito precisam ser finitos e não negativos')
    return args


def option(scenario, section, name, value):
    group = scenario.find(section)
    if group is None:
        group = ET.SubElement(scenario, section)
    setting = group.find(name)
    if setting is None:
        setting = ET.SubElement(group, name)
    setting.set('value', str(value))


def prepare(args, out):
    source = args.config.resolve()
    scenario = ET.parse(source).getroot()
    if args.seed is None:
        seed = scenario.find('random_number/seed')
        args.seed = int(seed.attrib['value']) if seed is not None else 23423
    headway = scenario.find('mesoscopic/meso-tauff')
    if args.headway is None:
        args.headway = float(headway.attrib['value']) if headway is not None else 1.45
    inputs = scenario.find('input')
    regions = {}
    for setting in inputs:
        if not setting.tag.endswith(('-file', '-files')):
            continue
        paths = [(source.parent / item.strip()).resolve()
                 for item in setting.attrib['value'].split(',')]
        if setting.tag == 'additional-files':
            for idx, path in enumerate(paths):
                extra = ET.parse(path)
                for region in extra.getroot().iter('taz'):
                    for edge in region.get('edges', '').split():
                        regions.setdefault(edge, region.attrib['id'])
                changed = False
                for element in extra.getroot():
                    if element.tag in ('edgeData', 'laneData', 'inductionLoop', 'e1Detector',
                                       'laneAreaDetector', 'e2Detector', 'entryExitDetector', 'e3Detector'):
                        filename = element.get('file')
                        if filename:
                            element.set('file', str(out / Path(filename).name))
                            changed = True
                if changed:
                    element_file = out / f'additional-{idx}.xml'
                    extra.write(element_file, encoding='utf-8', xml_declaration=True)
                    paths[idx] = element_file
        setting.set('value', ','.join(map(str, paths)))
    network = Path(inputs.find('net-file').attrib['value'])
    telemetry = out / 'flow.add.xml'
    telemetry.write_text(
        f'<additional><edgeData id="coordinator_flow" period="{args.interval}" '
        'file="flow.xml" excludeEmpty="true"/></additional>\n', encoding='utf-8'
    )
    extras = inputs.find('additional-files')
    if extras is None:
        extras = ET.SubElement(inputs, 'additional-files')
    extras.set('value', ','.join(filter(None, (extras.get('value'), str(telemetry)))))
    option(scenario, 'output', 'output-prefix', '')
    option(scenario, 'output', 'tripinfo-output', out / 'tripinfo.xml')
    option(scenario, 'output', 'tripinfo-output.write-unfinished', 'true')
    output_settings = scenario.find('output')
    for setting in output_settings:
        value = setting.get('value', '')
        if setting.tag.endswith('-output') and value:
            setting.set('value', str(out / Path(value).name))
    option(scenario, 'random_number', 'seed', args.seed)
    option(scenario, 'random_number', 'random', 'false')
    option(scenario, 'report', 'no-step-log', 'true')
    native = {}
    if args.mode != 'original':
        native = {'device.rerouting.probability': 0, 'device.rerouting.period': 0,
                  'device.rerouting.pre-period': 0, 'device.rerouting.explicit': ''}
        for name, value in native.items():
            option(scenario, 'routing', name, value)
        mesoscopic = scenario.find('mesoscopic/mesosim')
        if mesoscopic is not None and mesoscopic.get('value') in ('true', '1'):
            # No SUMO 1.28.0, o histórico de saída por via pode falhar após setRoute em meso.
            option(scenario, 'output', 'vehroute-output.exit-times', 'false')
    if args.routing_algorithm:
        option(scenario, 'routing', 'routing-algorithm', args.routing_algorithm)
    if args.rerouting_threads:
        option(scenario, 'routing', 'device.rerouting.threads', args.rerouting_threads)

    if args.begin is not None:
        option(scenario, 'time', 'begin', args.begin)

    config = out / source.name
    ET.ElementTree(scenario).write(config, encoding='utf-8', xml_declaration=True)
    end = scenario.find('time/end')
    configured_end = float(end.attrib['value']) if end is not None else -1
    if configured_end < 0:
        configured_end = math.inf
    return config, network, configured_end, native, regions


def report_trips(out):
    count, total, unfinished = 0, 0.0, 0
    for trip in records(out / 'tripinfo.xml', 'tripinfo'):
        if float(trip['arrival']) >= 0:
            count += 1
            total += float(trip['duration'])
        else:
            unfinished += 1
    return dict(completed_trips=count, unfinished_tripinfo=unfinished,
                mean_completed_duration_s=total / count if count else None,
                total_completed_duration_s=total)


def records(path, tag):
    stack = []
    for event, element in ET.iterparse(path, events=('start', 'end')):
        if event == 'start':
            stack.append(element)
            continue
        if element.tag == tag:
            yield dict(element.attrib)
        stack.pop()
        if stack:
            stack[-1].remove(element)


def report_flow(out, network, threshold, start, end):
    total_excess = 0.0
    intervals = 0
    with (out / 'observed_overload.jsonl').open('w') as report:
        # Processa um intervalo por vez e descarta os elementos já lidos.
        for _, item in ET.iterparse(out / 'flow.xml', events=('end',)):
            if item.tag != 'interval':
                continue
            begin, finish = float(item.attrib['begin']), float(item.attrib['end'])
            if begin < start or finish > end or finish <= begin:
                item.clear()
                continue
            intervals += 1
            for row in item:
                edge = row.attrib['id']
                if edge not in network.edges:
                    continue
                vehicles = int(row.get('left', 0)) + int(row.get('arrived', 0))
                capacity = network.capacity(edge, finish - begin)
                excess = max(0.0, vehicles - threshold * capacity)
                if excess:
                    total_excess += excess
                    record = dict(
                        edge=edge, region=network.regions.get(edge), start_s=begin, end_s=finish,
                        vehicles=vehicles, capacity=capacity, flow_percent=100 * vehicles / capacity,
                        excess=excess,
                    )
                    report.write(json.dumps(record) + '\n')
            item.clear()
    return dict(observed_excess_vehicles=total_excess, observed_intervals=intervals)


def run(args, api=traci):
    if api is traci:
        # Testa a permissão antes de iniciar um processo SUMO.
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.bind(('127.0.0.1', 0))
        except PermissionError as error:
            raise SystemExit(
                'O TraCI precisa abrir um socket TCP local. O ambiente bloqueou a operação.'
            ) from error
    args.output.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=f'{args.mode}-', dir=args.output)).resolve()
    config, network_path, configured_end, native, regions = prepare(args, out)
    network = Network(network_path, args.headway, regions)
    identities = json.loads(args.identities.read_text()) if args.identities else {}
    if not isinstance(identities, dict) or not all(isinstance(value, str) for value in identities.values()):
        raise ValueError('--identities precisa mapear IDs de viagem a strings')
    command = [shutil.which('sumo') or 'sumo', '-c', str(config)]
    with (out / 'decisions.jsonl').open('w', encoding='utf-8') as journal:
        coordinator = Coordinator(api, network, args, journal, identities) if args.mode != 'original' else None
        api.start(command)
        try:
            version = api.getVersion()
            sim = api.simulation
            start = now = sim.getTime()
            step = sim.getDeltaT()
            deadline = min(configured_end, start + args.seconds)
            next_round = start + args.round_seconds
            while now + step <= deadline + 1e-9:
                api.simulationStep()
                advanced = sim.getTime()
                if advanced <= now:
                    raise RuntimeError('O SUMO deixou de avançar antes do fim da janela')
                now = advanced
                if coordinator:
                    coordinator.observe(now)
                    if now >= next_round:
                        coordinator.round(now)
                        next_round += args.round_seconds * (1 + int((now - next_round) // args.round_seconds))
            active = api.vehicle.getIDCount()
            occupied = sorted(edge for edge in network.edges
                              if api.edge.getLastStepVehicleNumber(edge) > 0)
        finally:
            api.close()
    vehicles = {}
    if coordinator:
        for vehicle in sorted(coordinator.participants):
            account = coordinator.accounts.get(vehicle)
            identity = coordinator.identity(vehicle)
            vehicles[vehicle] = dict(
                identity=identity, balance=coordinator.balances[identity],
                pending=vehicle in coordinator.pending,
                **(asdict(account) if account else dict(assigned=0, confirmed=0,
                                                       assigned_cost=0, confirmed_cost=0))
            )
    (out / 'occupied_edges.json').write_text(json.dumps(occupied) + '\n', encoding='utf-8')
    (out / 'vehicles.json').write_text(json.dumps(vehicles, indent=2) + '\n', encoding='utf-8')
    metrics = dict(
        scenario=str(args.config.resolve()), mode=args.mode, seed=args.seed, simulator=version,
        start_s=start, end_s=now, active_vehicles=active, occupied_edges=len(occupied),
        native_rerouting_overrides=native, rounds=coordinator.rounds if coordinator else 0,
        regions=len(set(network.regions.values())), participant_count=len(vehicles),
        route_checks=coordinator.route_checks if coordinator else 0,
        route_overwrites=coordinator.overwrites if coordinator else 0,
        assigned=sum(item['assigned'] for item in vehicles.values()),
        confirmed=sum(item['confirmed'] for item in vehicles.values()),
        assigned_cost_s=sum(item['assigned_cost'] for item in vehicles.values()),
        confirmed_cost_s=sum(item['confirmed_cost'] for item in vehicles.values()),
        parameters={name: getattr(args, name) for name in (
            'seconds', 'routing_algorithm', 'rerouting_threads', 'round_seconds', 'horizon',
            'interval', 'threshold', 'headway', 'participants', 'max_extra', 'max_fraction',
            'benefit_tolerance', 'credit_award', 'credit_debit')},
        **report_trips(out), **report_flow(out, network, args.threshold, start, now),
    )
    report = json.dumps(metrics, indent=2)
    (out / 'metrics.json').write_text(report + '\n', encoding='utf-8')
    print(report)
    print(f'Resultados em {out}')
    return out


if __name__ == '__main__':
    run(arguments())
