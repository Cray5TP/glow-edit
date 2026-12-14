"""Hostile caption texts shared by tests and analysis/bench.py: (text, expected number of rendered lines)."""
HOSTILE = [
    ('He said "hello" and left', 1),
    ("it's a trap", 1),
    ("time: 12:30:45", 1),
    (r"C:\new\table\hello", 1),                      # \n \t \h would be break/space in ASS
    (r"literal \N and \n and \h", 1),
    ("{\\an7\\pos(5,5)}moved?", 1),                   # would move the caption to the corner
    ("{\\fs200}HUGE", 1),
    ("}{ and {{ and }}", 1),
    (r"\{\}", 1),
    ("a,b,,c,,,d", 1),
    ("end with backslash\\", 1),
    ("path=C:\\x;ass=evil.ass:fontsdir=/", 1),        # filter-string metacharacters
    ("[a]'b':c%d,e=f", 1),
    ("\\t(0,10,\\fs300)tag", 1),
    ("two\nlines", 2),
    ("crlf\r\nbreak", 2),
    ("x\nDialogue: 0,0:00:00.00,0:00:09.00,quote,,0,0,0,,INJECTED", 2),
    ("bell\x07 null\x00 vt\x0b ok", 1),
    ("caf\u00e9 \u2014 \u00f1", 1),
]
