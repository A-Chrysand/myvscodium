"""Terminal tables with aligned Chinese and Latin text."""

import unicodedata


def display_width(text):
    return sum(
        2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1
        for c in text if not unicodedata.combining(c)
    )


def print_table(headers, rows):
    rows = [headers, *rows]
    widths = [max(map(display_width, column)) for column in zip(*rows, strict=True)]
    for row in rows:
        cells = [text + ' ' * (width - display_width(text)) for text, width in zip(row, widths)]
        print('    '.join(cells).rstrip())
