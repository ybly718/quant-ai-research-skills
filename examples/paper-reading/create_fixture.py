#!/usr/bin/env python3
"""Generate an authored two-page source, including a transparency group."""
import argparse
from pathlib import Path
import fitz


def create(output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with fitz.open() as doc:
        for index in range(2):
            page = doc.new_page(width=612, height=792)
            page.insert_text((50, 70), 'Synthetic research note - page ' + str(index + 1), fontsize=18)
            page.insert_text((50, 100), 'Authored fixture. Equation: y = x squared. No empirical claim.', fontsize=11)
            page.draw_rect(fitz.Rect(50, 140, 300, 300), color=(0.8, 0.2, 0.1), fill=(0.8, 0.2, 0.1))
            page.draw_rect(fitz.Rect(150, 200, 400, 360), color=(0.1, 0.2, 0.8), fill=(0.1, 0.2, 0.8), fill_opacity=0.45)
            doc.xref_set_key(page.xref, 'Group', '<</Type/Group/S/Transparency/CS/DeviceRGB/I true>>')
        doc.set_metadata({'title': 'Synthetic research note', 'author': 'quant-ai-research-skills'})
        doc.save(output)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    print(create(parser.parse_args().output))
