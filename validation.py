from datetime import date

def text(data, name, limit=200):
    value = data.get(name, '')
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError(f'{name} must contain 1 to {limit} characters.')
    return value.strip()

def number(data, name, minimum=1, maximum=1000000):
    value = data.get(name)
    if isinstance(value, bool) or not isinstance(value, (str, int)) or (not str(value).isascii()) or (not str(value).isdigit()):
        raise ValueError(f'{name} must be a whole number.')
    value = int(value)
    if not minimum <= value <= maximum:
        raise ValueError(f'{name} must be between {minimum} and {maximum}.')
    return value

def day(data, name):
    value = text(data, name, 10)
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError('Use YYYY-MM-DD dates.')
    return value

def rows(db, sql, params=()):
    return [dict(row) for row in db.execute(sql, params)]

def require_row(db, table, identifier):
    row = db.execute(f'SELECT * FROM {table} WHERE id=?', (identifier,)).fetchone()
    if row is None:
        raise ValueError('Record not found. Refresh and try again.')
    return dict(row)
