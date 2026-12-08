import argparse
import json
import secrets
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import project
BASE = Path(__file__).resolve().parent

def connect(path):
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    project.initialize(db)
    return db

def create_server(database, port=0):
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):

        def log_message(self, *args):
            pass

        def reply(self, status, body, kind='application/json'):
            data = json.dumps(body, ensure_ascii=False).encode() if kind == 'application/json' else body
            self.send_response(status)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(data)

        def allowed(self):
            host = f'127.0.0.1:{self.server.server_port}'
            return self.headers.get('Host') == host and self.headers.get('Origin', 'http://' + host) == 'http://' + host

        def do_GET(self):
            if not self.allowed():
                return self.reply(403, {'error': 'Use the printed local address.'})
            if self.path == '/api/state':
                with closing(connect(database)) as db:
                    return self.reply(200, {'token': token, 'data': project.state(db)})
            assets = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8')}
            if self.path not in assets:
                return self.reply(404, {'error': 'Not found'})
            name, kind = assets[self.path]
            self.reply(200, (BASE / 'static' / name).read_bytes(), kind)

        def do_POST(self):
            if not self.allowed() or self.headers.get('X-App-Token') != token:
                return self.reply(403, {'error': 'Refresh the page before saving.'})
            if self.path != '/api/action':
                return self.reply(404, {'error': 'Not found'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 1100000:
                    raise ValueError('Request must be between 1 byte and 1 MB.')
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError('Expected a JSON object.')
                with closing(connect(database)) as db, db:
                    result = project.action(db, payload)
                    data = project.state(db)
                self.reply(200, {'result': result, 'data': data})
            except (ValueError, KeyError, TypeError, sqlite3.IntegrityError) as error:
                self.reply(400, {'error': str(error) or 'Invalid input.'})
            except (OSError, sqlite3.Error):
                self.reply(500, {'error': 'Local storage unavailable. Check disk space and permissions.'})
    return ThreadingHTTPServer(('127.0.0.1', port), Handler)

def main():
    parser = argparse.ArgumentParser(description=project.TITLE)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--data', type=Path, default=BASE / 'data' / 'app.sqlite3')
    args = parser.parse_args()
    args.data.parent.mkdir(parents=True, exist_ok=True)
    server = create_server(args.data, args.port)
    print(f'{project.TITLE}: http://127.0.0.1:{server.server_port}', flush=True)
    print('Press Ctrl+C to stop.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
if __name__ == '__main__':
    main()
