"""Exercita a confirmação e o uso de créditos em duas viagens sucessivas."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from run import arguments, run

FIXTURE = Path(__file__).resolve().parent / 'fixtures/priority'


class PriorityTest(unittest.TestCase):
    def test_confirmed_credit_changes_the_second_decision(self):
        results = {}
        with tempfile.TemporaryDirectory() as directory:
            for mode in ('no-credits', 'credits'):
                args = arguments([
                    '--mode', mode, '--config', str(FIXTURE / 'priority.sumo.cfg'),
                    '--identities', str(FIXTURE / 'identities.json'), '--output', directory,
                    '--seconds', '120', '--participants', '1', '--round-seconds', '1',
                    '--horizon', '45', '--interval', '20', '--headway', '20', '--threshold', '1',
                ])
                with contextlib.redirect_stdout(io.StringIO()):
                    out = run(args)
                metrics = json.loads((out / 'metrics.json').read_text())
                self.assertEqual(metrics['end_s'], 120)
                self.assertEqual(metrics['completed_trips'], 4)
                self.assertEqual(metrics['assigned'], 2)
                self.assertEqual(metrics['confirmed'], 2)
                self.assertEqual(metrics['route_overwrites'], 0)
                self.assertGreater(metrics['route_checks'], 0)
                self.assertAlmostEqual(metrics['confirmed_cost_s'], 5.6)
                config = ET.parse(out / 'priority.sumo.cfg')
                exit_times = config.find('output/vehroute-output.exit-times')
                self.assertEqual(exit_times.attrib['value'], 'false')
                with (out / 'decisions.jsonl').open() as journal:
                    results[mode] = [json.loads(line) for line in journal]

        self.assertEqual(
            [event['vehicle'] for event in results['no-credits'] if event['event'] == 'assigned'],
            ['a1', 'a2'],
        )
        self.assertEqual(
            [event['vehicle'] for event in results['credits'] if event['event'] == 'assigned'],
            ['a1', 'b2'],
        )
        balance = [(event['identity'], event['time_s'], event['delta']) for event in results['credits']
                   if event['event'] == 'balance']
        self.assertEqual(balance, [('A', 19, 1), ('A', 81, -1), ('B', 99, 1)])


if __name__ == '__main__':
    unittest.main()
