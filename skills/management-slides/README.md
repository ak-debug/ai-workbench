# Management Slides

A portable Agent Skill for clear executive presentations: **3–4 slides**, one message per slide, Arial, white/navy/blue/cyan panels and editable diagrams.

![Six rendered slides from a fictional deck: before and after, process flow, shared hub, system diagram, table and roadmap](assets/style-preview.png)

These slides are real output, built from the fictional [sample deck spec](references/sample-deck.json). It is longer than the 3–4 slide default so that it can show six of the seven layouts; `cards` looks like `flow` without the arrows. Every box, label and arrow is editable in PowerPoint.

## What's included

| File | Purpose |
| --- | --- |
| `SKILL.md` | Agent instructions, visual defaults, evidence rules and revision workflow |
| `references/design-guide.md` | Type scale, colors, grid, diagram patterns and quality checklist |
| `references/sample-deck.json` | Complete fictional deck; the source of the image above |
| `references/example-deck.json` | Bare layout skeletons; replace the placeholders with vetted content |
| `references/example-builder.py` | Worked example of a custom builder, for slides the seven layouts do not cover |
| `scripts/build_deck.py` | JSON spec to editable `.pptx`. Layouts: `cards`, `flow`, `hub`, `before-after`, `roadmap`, `table`, `system` |
| `scripts/deck_kit.py` | Design kit used by every layout: type scale, grid, text measurement and shapes. `finish()` raises one error listing every overflow |
| `scripts/lint_deck.py` | Checks any finished `.pptx` against the design guide. Exit code 1 on errors |
| `scripts/render_preview.py` | `.pptx` to PDF, one PNG per slide and contact sheets, for visual inspection |
| `scripts/build_preview.py` | Rebuilds the image above from the sample deck |
| `scripts/test_layouts.py`, `scripts/test_kit.py` | Tests for the layouts, the kit and the lint |
| `requirements.txt` | python-pptx and Pillow, needed only for the scripts |

## Install and use

Copy this complete folder to your host's supported skill directory. For OpenCode, use `~/.agents/skills/management-slides/`; for standalone Claude Code, use `~/.claude/skills/management-slides/`. See [repository installation instructions](../../docs/INSTALL.md) for marketplace use and other hosts. Installation does not execute the scripts.

Example request:

> Use management-slides to create a four-slide executive summary from these documents. Explain the current situation, proposed change, evidence and next steps. Include an editable flow. Save the PowerPoint and PDF to [directory].

## Generate a deck locally

Use Python 3.10 or later in a virtual environment at a suitable scratch location. Run the following from this skill's directory with that environment's Python:

```sh
python -m pip install -r requirements.txt
python scripts/build_deck.py --spec references/sample-deck.json --output /path/to/output/deck.pptx
python scripts/lint_deck.py /path/to/output/deck.pptx                      # must report 0 errors
python scripts/render_preview.py /path/to/output/deck.pptx /path/to/preview  # then look at every slide
```

Copy a spec from `references/` and replace its content with researched, concise text. The generator refuses to overwrite by default. Use `--overwrite` only for an authorized file update; it is not a safe replacement for patching an edited deck.

**What the lint checks**

| Result | Checks |
| --- | --- |
| Error | Wrong font, text below 12 pt (footer 10), sizes outside the type scale, text overflowing its shape, shadows, shapes off the canvas |
| Warning | Overlapping text, large pictures, content that leaves the grid, too many words |

**Boundaries:** the generator does not research facts, export PDF or prove visual quality. Text fit is measured with Arial or Liberation Sans, so one of them must be installed. Connectors are glued to shapes so they follow a moved node, except the roadmap line, the arrows into a shared before-after box and parts of the dashed optional path. A clean lint is not proof that a slide looks right.

Rendering needs LibreOffice (`soffice`) and poppler (`pdftoppm`). Do not upload private decks to an external converter without authorization. Font substitution can change wrapping when Arial is unavailable.

## Run the tests and rebuild the preview

```sh
python scripts/test_layouts.py
python scripts/test_kit.py
python scripts/build_preview.py --output assets/style-preview.png --overwrite
```

Rebuild the preview when a layout or the sample deck changes, then look at it before committing.

## Share

Share this whole directory, retaining all supporting resources. No private presentations, real product architectures, original screenshots, credentials or personal paths are required. The MIT license is at the repository root; include it when redistributing a standalone skill bundle.
