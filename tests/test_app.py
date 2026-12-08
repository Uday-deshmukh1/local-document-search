import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import app
import project

class ProjectTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = app.connect(Path(self.temp.name) / 'test.sqlite3')

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'unsupported'})

    def test_search_and_delete(self):
        project.action(self.db, {'action': 'add', 'title': 'Trees', 'content': 'Binary search trees store ordered keys.'})
        project.action(self.db, {'action': 'add', 'title': 'Sorting', 'content': 'Sorting arrays.'})
        hits = project.action(self.db, {'action': 'search', 'query': 'binary search'})['matches']
        self.assertEqual([r['title'] for r in hits], ['Trees'])
        project.action(self.db, {'action': 'delete', 'id': hits[0]['id']})
        self.assertEqual(project.action(self.db, {'action': 'search', 'query': 'binary'})['matches'], [])

    def test_punctuation_is_safe(self):
        project.action(self.db, {'action': 'add', 'title': 'Note', 'content': 'safe note'})
        project.action(self.db, {'action': 'search', 'query': '" OR * --'})
        self.assertEqual(len(project.state(self.db)['documents']), 1)

    def test_empty_note_rejected(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'add', 'title': 'Empty', 'content': '   '})

class HTTPTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = app.create_server(Path(self.temp.name) / 'http.sqlite3')
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def test_home_and_state(self):
        with urlopen(self.url) as response:
            self.assertIn(b'<!doctype html>', response.read())
            self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        with urlopen(self.url + '/api/state') as response:
            self.assertTrue(json.load(response)['token'])

    def test_external_origin_rejected(self):
        request = Request(self.url + '/api/state', headers={'Origin': 'https://example.com'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_mutation_requires_token(self):
        request = Request(self.url + '/api/action', data=b'{}', headers={'Content-Type': 'application/json'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_malformed_json_returns_400(self):
        with urlopen(self.url + '/api/state') as response:
            token = json.load(response)['token']
        request = Request(self.url + '/api/action', data=b'{bad', headers={'Content-Type': 'application/json', 'X-App-Token': token})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)
if __name__ == '__main__':
    unittest.main()
