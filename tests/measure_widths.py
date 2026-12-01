"""Measure the characters of the event descriptions as macOS Calendar draws them.

    uv run python tests/measure_widths.py

macOS only: asks CoreText, through osascript, for each character's advance in
the system font at 15 pt, and writes widths.py for test_width.py. Run it when
a description gains a character the table lacks; test_width.py names it.
"""

import json
import subprocess
from pathlib import Path

from test_width import description_days, glyphs

from day_of_year_calendar import day_stats, event_description

DIGITS = "0123456789"

# JavaScript for Automation: reads a JSON list of strings, prints their widths
MEASURE = """
ObjC.import('AppKit');
const data = $.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;
const strings = JSON.parse($.NSString.alloc.initWithDataEncoding(data, $.NSUTF8StringEncoding).js);
const font = $.NSFont.systemFontOfSize(15);
const attributes = $.NSDictionary.dictionaryWithObjectForKey(font, $.NSFontAttributeName);
JSON.stringify(strings.map(s => $(s).sizeWithAttributes(attributes).width));
"""

HEADER = '''"""Advance widths in points of the characters in event descriptions, in
macOS's system font at 15 pt, as CoreText measures them. Written by
measure_widths.py; don't edit by hand."""

# Every digit counts as the widest, so a line fits whatever its numbers
DIGIT = {digit}
WIDTHS: dict[str, float] = {{
'''


def main() -> None:
    drawn = set(DIGITS)
    for day in description_days():
        for line in event_description(day_stats(day)).split("\n"):
            drawn.update(glyphs(line))
    chars = sorted(drawn)
    result = subprocess.run(
        ["osascript", "-l", "JavaScript", "-e", MEASURE],
        input=json.dumps(chars),
        capture_output=True,
        text=True,
        check=True,
    )
    widths = dict(zip(chars, json.loads(result.stdout), strict=True))
    out = HEADER.format(digit=round(max(widths[d] for d in DIGITS), 2))
    for ch in chars:
        if ch not in DIGITS:
            out += f"    {json.dumps(ch, ensure_ascii=False)}: {round(widths[ch], 2)},\n"
    (Path(__file__).parent / "widths.py").write_text(out + "}\n")


if __name__ == "__main__":
    main()
