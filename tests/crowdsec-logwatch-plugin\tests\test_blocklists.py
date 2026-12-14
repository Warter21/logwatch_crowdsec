import datetime as dt
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'scripts/services/crowdsec'))
filter_alert = MODULE['filter_alert']
alert_blocks = MODULE['alert_blocks']
collect_alerts = MODULE['collect_alerts']


def normal():
    return {'scenario': 'crowdsecurity/http-probing', 'created_at': '2026-12-13T12:00:00Z',
            'events_count': 3, 'source': {'scope': 'Ip', 'value': '192.0.2.1', 'cn': 'DE', 'as_number': '64500', 'as_name': 'Test'},
            'events': [{'meta': [{'key': 'service', 'value': 'http'}, {'key': 'http_path', 'value': '/test'}]}],
            'decisions': [{'origin': 'crowdsec', 'scope': 'Ip', 'value': '192.0.2.1'}]}


class BlocklistTests(unittest.TestCase):
    def test_origins(self):
        for origin in ('cscli-import', 'CAPI', 'lists'):
            self.assertIsNone(filter_alert(dict(normal(), origin=origin)))
            self.assertIsNone(filter_alert(dict(normal(), decisions=[{'origin': origin}])))

    def test_generated_alert(self):
        self.assertIsNone(filter_alert(dict(normal(), scenario='import /tmp/blocklist.txt: 1000 IPs')))

    def test_mixed(self):
        a = normal()
        a['decisions'].append({'origin': 'cscli-import', 'scope': 'Range', 'value': '192.0.2.0/24'})
        self.assertEqual(filter_alert(a), normal())
        self.assertEqual(len(a['decisions']), 2)

    def test_manual(self):
        for origin in ('cscli', 'console'):
            a = dict(normal(), scenario='manual ban', decisions=[{'origin': origin, 'scope': 'Ip'}])
            self.assertEqual(filter_alert(a), a)

    def test_all_statistics(self):
        a = normal()
        imported = dict(a, scenario='import /tmp/CVE-2025-12345.txt: 1000 IPs', events_count=1000,
                        decisions=[{'origin': 'cscli-import', 'scope': 'Ip'}] * 1000)
        central = dict(a, origin='lists')
        self.assertEqual(alert_blocks([a, imported, central]), alert_blocks([a]))
        self.assertEqual(alert_blocks([imported, central]), alert_blocks([]))

    def test_collection(self):
        start = dt.datetime(2026, 12, 13, tzinfo=dt.timezone.utc)
        end = start + dt.timedelta(days=1)
        a = normal()
        with patch.dict(collect_alerts.__globals__, {'run_json': lambda *args, **kwargs: [a, dict(a, origin='cscli-import'), dict(a, scenario='import /tmp/a: 1000 IPs')]}):
            self.assertEqual(collect_alerts(start, end), [a])


if __name__ == '__main__':
    unittest.main()
