"""Render the fictional sample deck to the preview PNG used in the READMEs.

    python build_preview.py --output ../assets/style-preview.png [--overwrite]

The image shows real generator output: the deck is built from references/sample-deck.json, exported by LibreOffice
and tiled into one sheet. Needs `soffice` and `pdftoppm` on PATH, and Arial (or a metric-compatible font).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).parent))
import build_deck  # noqa: E402
import render_preview  # noqa: E402

SAMPLE = Path(__file__).resolve().parents[1] / 'references' / 'sample-deck.json'


def build(output, spec_path=SAMPLE, overwrite=False, dpi=72):
    output = Path(output)
    if output.suffix.lower() != '.png':
        raise ValueError('Output must have a .png extension.')
    if output.exists() and not overwrite:
        raise FileExistsError('Preview exists; pass --overwrite only when authorized.')
    spec = json.loads(Path(spec_path).read_text())
    with TemporaryDirectory(prefix='management-slides-preview-') as tmp:
        deck = Path(tmp) / 'sample.pptx'
        build_deck.build(spec, deck)
        render_preview.run(deck, Path(tmp) / 'out', dpi, len(spec['slides']))
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(tmp) / 'out' / 'sheet1.png', output)
    print(f'Saved preview: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--spec', type=Path, default=SAMPLE)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    build(args.output, args.spec, args.overwrite)
