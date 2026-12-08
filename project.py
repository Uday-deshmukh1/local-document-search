import re
from validation import text, number, rows, require_row
TITLE = 'Local Document Search'

def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY,title TEXT NOT NULL,content TEXT NOT NULL)')
    db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(title,content)')

def state(db):
    return {'documents': rows(db, 'SELECT id,title,length(content) AS characters FROM documents ORDER BY id DESC')}

def action(db, data):
    action = text(data, 'action')
    if action == 'add':
        title, content = (text(data, 'title'), text(data, 'content', 200000))
        identifier = db.execute('INSERT INTO documents(title,content) VALUES(?,?)', (title, content)).lastrowid
        db.execute('INSERT INTO search_index(rowid,title,content) VALUES(?,?,?)', (identifier, title, content))
        return {'id': identifier}
    if action == 'delete':
        identifier = number(data, 'id')
        require_row(db, 'documents', identifier)
        db.execute('DELETE FROM search_index WHERE rowid=?', (identifier,))
        db.execute('DELETE FROM documents WHERE id=?', (identifier,))
        return {'deleted': identifier}
    if action == 'read':
        return require_row(db, 'documents', number(data, 'id'))
    if action == 'search':
        terms = re.findall('\\w+', text(data, 'query', 300), re.UNICODE)
        if not terms:
            return {'matches': []}
        query = ' AND '.join(('"' + term + '"' for term in terms[:20]))
        return {'matches': rows(db, "SELECT rowid AS id,title,snippet(search_index,1,'[',']',' … ',24) AS excerpt FROM search_index WHERE search_index MATCH ? ORDER BY rank LIMIT 50", (query,))}
    raise ValueError('Unknown action.')
