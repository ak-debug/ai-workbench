"""Build an editable executive deck from a JSON spec. Every layout is drawn with deck_kit.

    python build_deck.py --spec ../references/example-deck.json --output deck.pptx

deck_kit supplies the type scale, the grid and the fit check, so this file only decides what goes where.
Facts and visual review remain the agent's job: lint and render the result.
"""
import argparse
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).parent))
import deck_kit as k  # noqa: E402
from deck_kit import (BLUE, BODY, BOTTOM, CW, CYAN, DASH, DENSE, EDGE, GRAY, HEAD, L, LABEL, LIGHT, MUTED,  # noqa: E402
                      NAVY, PILL_GRAY, R, TOP, WHITE)

BAND = BOTTOM - TOP
TOP_SITE, LEFT, BOTTOM_SITE, RIGHT = 0, 1, 2, 3      # connection points used by k.link


def check_count(items, low, high, what):
    if not low <= len(items) <= high:
        raise ValueError(f'Use {low}-{high} {what}, not {len(items)}.')


def group(slide, first_shape, name):
    """Group every shape added since `first_shape`, so the block moves as one and can be ungrouped."""
    slide.shapes.add_group_shape(list(slide.shapes)[first_shape:]).name = name


# ------------------------------------------------------------------ cards, flow, hub, before-after, roadmap, table
def text_size(cards, widths, height):
    """One body size for a whole row: 18 pt when every card fits at that size, else 16 pt."""
    fits = all(k.card_height(c['label'], c.get('lines', []), w, HEAD) <= height for c, w in zip(cards, widths))
    return HEAD if fits else BODY


def row_height(cards, widths, available=BAND):
    """Fill the band, unless the text is so short that the cards would be mostly empty."""
    need = max(k.card_height(c['label'], c.get('lines', []), w, HEAD) for c, w in zip(cards, widths))
    return available if need > available * .65 else max(need + .3, 2.0)


def draw_card(slide, x, y, w, h, data, size):
    return k.card(slide, x, y, w, h, data['label'], data.get('lines', []), data.get('dark'), size=size)


def card_row(slide, cards, gap):
    columns = k.row_x(len(cards), gap)
    widths = [w for _, w in columns]
    h = row_height(cards, widths)
    size = text_size(cards, widths, h)
    return [draw_card(slide, x, k.center_y(h), w, h, c, size) for (x, w), c in zip(columns, cards)]


def cards_layout(slide, spec):
    check_count(spec['cards'], 2, 3, 'cards')
    card_row(slide, spec['cards'], k.GUT)


def flow_layout(slide, spec):
    check_count(spec['nodes'], 2, 4, 'flow nodes')
    shapes = card_row(slide, spec['nodes'], .45)
    for a, b in zip(shapes, shapes[1:]):
        k.link(slide, (a, RIGHT), (b, LEFT))


def graph_motif(slide, x, y):
    """Small dot-and-line graph, used to suggest shared knowledge inside a hub card."""
    first = len(slide.shapes)
    points = [(x, y), (x + .42, y - .24), (x + .50, y + .30), (x - .25, y + .33)]
    for point in points[1:]:
        k.link(slide, points[0], point, CYAN, head=False, name='graph-line', straight=True)
    for i, (px, py) in enumerate(points):
        r = .12 if i == 0 else .07
        k.rect(slide, px - r, py - r, 2 * r, 2 * r, CYAN if i == 0 else BLUE, 'graph-node', True, radius=r)
    group(slide, first, 'graph-motif')


def hub_layout(slide, spec):
    agents, hub, result = spec['agents'], dict(spec['hub'], dark=True), spec['result']
    check_count(agents, 2, 3, 'hub inputs')
    (ax, aw), (hx, hw), (rx, rw) = k.row_x(3, .6, weights=[3.1, 4.2, 3.6])
    h = BAND if spec.get('graph_motif') else row_height([hub, result], [hw, rw])
    y, size = k.center_y(h), text_size([hub, result], [hw, rw], h)
    if spec.get('graph_motif'):
        if k.card_height(hub['label'], hub.get('lines', []), hw, size) + .9 > h:
            raise ValueError('The hub card has no room for the graph motif: cut words or drop it.')
    hub_shape = draw_card(slide, hx, y, hw, h, hub, size)
    if spec.get('graph_motif'):
        graph_motif(slide, hx + hw - .8, y + h - .55)
    result_shape = draw_card(slide, rx, y, rw, h, result, size)
    k.link(slide, (hub_shape, RIGHT), (result_shape, LEFT))
    gap = .2
    agent_h = (h - gap * (len(agents) - 1)) / len(agents)
    for i, agent in enumerate(agents):
        agent = agent if isinstance(agent, dict) else {'label': agent}
        shape = k.node(slide, ax, y + i * (agent_h + gap), aw, agent_h, agent['label'], agent.get('sub', ''), 'input',
                       f"role-{agent['label']}", HEAD, DENSE)
        k.link(slide, (shape, RIGHT), (hub_shape, LEFT))


def comparison_panel(slide, x, w, data, shared, dark):
    """One side of before-after. Separate sources sit under each role; a shared one sits under all of them."""
    first, pad = len(slide.shapes), .3
    accent, inner = CYAN if dark else BLUE, w - .6
    k.rect(slide, x, TOP, w, BAND, NAVY if dark else LIGHT, 'comparison-panel', True)
    k.rect(slide, x, TOP, w, .055, accent, 'panel-accent')
    k.tb(slide, x + pad, TOP + .22, inner, .32, data['label'], HEAD, accent, True, 'panel-heading')
    actors = data.get('actors', ['Role A', 'Role B'])
    check_count(actors, 2, 3, 'roles in a before-after panel')
    columns = k.row_x(len(actors), .3, x + pad, inner)
    role_y, source_y, box_h = TOP + .75, TOP + 2.0, .75
    roles = [k.node(slide, ax, role_y, aw, box_h, actor, role='input', name=f'role-{actor}', size=BODY)
             for (ax, aw), actor in zip(columns, actors)]
    if shared:
        source = k.node(slide, x + pad, source_y, inner, box_h, data.get('node_label', 'Shared capability'),
                        role='handoff', name='shared-source', size=BODY)
        sources = [source] * len(roles)
    else:
        sources = [k.node(slide, ax, source_y, aw, box_h, data.get('node_label', 'Input'), role='step',
                          name='separate-source', size=BODY) for ax, aw in columns]
    for role, source in zip(roles, sources):
        if shared:      # straight down onto the wide box; gluing would bend every arrow to its middle
            cx = (role.left + role.width / 2) / 914400
            k.link(slide, (role, BOTTOM_SITE), (cx, source_y), accent)
        else:
            k.link(slide, (role, BOTTOM_SITE), (source, TOP_SITE), accent)
    k.tb(slide, x + pad, TOP + 2.98, inner, .56, data['caption'], BODY, WHITE if dark else GRAY, name='panel-caption')
    group(slide, first, f"comparison-{data['label']}")


def before_after_layout(slide, spec):
    """The proposed side is navy by default. Set "dark": false on it when the alternatives are neutral."""
    (left, w), (right, _) = k.row_x(2)
    before, after = spec['before'], spec['after']
    comparison_panel(slide, left, w, before, False, before.get('dark', False))
    comparison_panel(slide, right, w, after, True, after.get('dark', True))


def roadmap_layout(slide, spec):
    steps = spec['steps']
    check_count(steps, 3, 4, 'roadmap steps')
    dot, below = .46, .7                    # circle size, and distance from the circles' top to the cards
    columns = k.row_x(len(steps))
    widths = [w for _, w in columns]
    h = row_height(steps, widths, BAND - below)
    size = text_size(steps, widths, h)
    y = k.center_y(h + below)
    centers = [x + w / 2 for x, w in columns]
    k.link(slide, (centers[0], y + dot / 2), (centers[-1], y + dot / 2), MUTED, head=False, name='roadmap-line')
    for i, ((x, w), cx, step) in enumerate(zip(columns, centers, steps), 1):
        k.number_dot(slide, cx - dot / 2, y, i, dot, CYAN if step.get('dark') else BLUE, f'roadmap-number-{i}')
        draw_card(slide, x, y + below, w, h, step, size)


def table_layout(slide, spec):
    """Native table. `widths` are relative column weights; leave them out for equal columns."""
    header, rows = spec['header'], spec['rows']
    if any(len(row) != len(header) for row in rows):
        raise ValueError('Every table row needs one cell per header column.')
    widths = [w for _, w in k.row_x(len(header), 0, weights=spec.get('widths'))]
    if len(widths) != len(header):
        raise ValueError('`widths` needs one value per header column.')
    k.table(slide, L, TOP, widths, header, rows, max_row=1.2)


# ------------------------------------------------------------------ system diagram
NODE_GAP, ARROW_GAP, MIN_NODE_H = .10, .27, .52
PILL_H = .33


def system_node(slide, x, y, w, h, data, role, name):
    return k.node(slide, x, y, w, h, data['label'], data.get('sub', ''), role, name)


def engine_node(slide, x, y, w, h, data, name):
    """Navy card with a header and stacked blue sub-steps; grouped so it moves as one."""
    first = len(slide.shapes)
    shape = system_node(slide, x, y, w, h, data, 'step', name)
    shape.text_frame.vertical_anchor = MSO_ANCHOR.TOP
    shape.text_frame.margin_top = Inches(.08)
    head = k.text_height(data['label'], DENSE, w - .2, 0, True) + .16
    if data.get('sub'):
        head += k.text_height(data['sub'], LABEL, w - .2, 0)
    steps, gap = data['steps'], .12
    step_h = (h - head - .12 - gap * (len(steps) - 1)) / len(steps)
    if step_h < MIN_NODE_H:
        raise ValueError(f"'{data['label']}' has too many sub-steps for the available height.")
    previous = None
    for i, step in enumerate(steps):
        current = system_node(slide, x + .22, y + head + i * (step_h + gap), w - .44, step_h, step, 'handoff',
                              f'{name}-step-{i + 1}')
        if previous is not None:
            k.link(slide, (previous, BOTTOM_SITE), (current, TOP_SITE), '9CC1FF', width=1.5, name=f'{name}-step-arrow')
        previous = current
    group(slide, first, name)
    return shape


def node_role(node, column):
    role = node.get('role', 'input' if column == 0 else 'step')
    if role not in k.ROLE_STYLE:
        raise ValueError(f'Unknown node role: {role}')
    return role


def system_columns(slide, columns, top, height):
    """Draw every column of nodes inside the container. Returns the shapes, one list per column."""
    has_headers = any(c.get('header') for c in columns)
    inner_top = top + .32 + (.34 if has_headers else 0)
    inner_h = top + height - .12 - inner_top
    placed = []
    grid = k.row_x(len(columns), ARROW_GAP, L + .15, CW - .3, [c.get('weight', 1) for c in columns])
    for ci, ((x, w), column) in enumerate(zip(grid, columns)):
        nodes = column['nodes']
        gaps = NODE_GAP * (len(nodes) - 1)
        node_h = (inner_h - gaps) / len(nodes)
        if not column.get('tall') and not any(n.get('steps') for n in nodes):
            node_h = min(node_h, 1.1 if len(nodes) == 1 else .9)
        if node_h < MIN_NODE_H:
            raise ValueError(f'Column {ci + 1} has too many nodes for the available height.')
        if column.get('header'):
            k.tb(slide, x, top + .32, w, .24, column['header'].upper(), LABEL, GRAY, True, 'column-header')
        y = inner_top + (inner_h - node_h * len(nodes) - gaps) / 2
        shapes = []
        for data in nodes:
            role = node_role(data, ci)
            name = f"{role}-{data['label']}"
            if data.get('steps'):
                shapes.append(engine_node(slide, x, y, w, node_h, data, name))
            else:
                shapes.append(system_node(slide, x, y, w, node_h, data, role, name))
            y += node_h + NODE_GAP
        placed.append(shapes)
    return placed


def system_links(slide, columns, placed):
    """Arrows between neighbouring columns: one to one, one to many or many to one."""
    for ci in range(len(columns) - 1):
        left, right = columns[ci]['nodes'], columns[ci + 1]['nodes']
        starts = [i for i, n in enumerate(left) if not n.get('no_out')]
        ends = [i for i, n in enumerate(right) if not n.get('no_in')]
        if len(starts) == len(ends):
            pairs = list(zip(starts, ends))
        elif len(starts) == 1 or len(ends) == 1:
            pairs = [(i, j) for i in starts for j in ends]
        else:
            raise ValueError(f'Columns {ci + 1} and {ci + 2} cannot be linked: use equal counts or a single node.')
        for i, j in pairs:
            dashed = 'optional' in (node_role(left[i], ci), node_role(right[j], ci + 1))
            k.link(slide, (placed[ci][i], RIGHT), (placed[ci + 1][j], LEFT), DASH if dashed else NAVY, dashed, width=1.75)


def alternate_lane(slide, alternate, placed, top, has_legend):
    """Dashed optional path below the container: leaves one node and rejoins at another."""
    from_col, from_row = alternate.get('from', [2, 0])
    to_col, to_row = alternate.get('to', [len(placed) - 1, 0])
    start, end = placed[from_col][from_row], placed[to_col][to_row]
    start_x, end_x = [(n.left + n.width / 2) / 914400 for n in (start, end)]
    if has_legend and start_x - L < 3.9:
        raise ValueError('The legend overlaps the alternate path: move the source column right or drop the legend.')
    first_x, width, nodes = start_x + .55, end_x - start_x - 1.1, alternate['nodes']
    if width < len(nodes) * 1.1:
        raise ValueError('Alternate lane has too little horizontal room for its nodes.')
    y = top
    if alternate.get('label'):
        k.pill(slide, first_x, y, alternate['label'].upper(), PILL_GRAY, NAVY, name='alternate-label')
        y += .36
    if alternate.get('caption'):
        k.tb(slide, first_x, y - .02, width, .24, alternate['caption'], LABEL, GRAY, name='alternate-caption')
        y += .26
    h, gap = BOTTOM - y, .22
    w = min(2.3, (width - gap * (len(nodes) - 1)) / len(nodes))
    row = [system_node(slide, first_x + i * (w + gap), y, w, h, data, 'optional', f"optional-{data['label']}")
           for i, data in enumerate(nodes)]
    mid = y + h / 2

    def dashed(a, b, name, head=True):
        k.link(slide, a, b, DASH, True, head, 1.5, name)

    dashed((start, BOTTOM_SITE), (start_x, mid), 'alternate-drop', False)
    dashed((start_x, mid), (row[0], LEFT), 'alternate-entry')
    for a, b in zip(row, row[1:]):
        dashed((a, RIGHT), (b, LEFT), 'alternate-step-arrow')
    dashed((row[-1], RIGHT), (end_x, mid), 'alternate-exit', False)
    dashed((end_x, mid), (end, BOTTOM_SITE), 'alternate-return')


def draw_legend(slide, entries, y, stacked):
    """Swatch plus one line each: stacked on the left beside an alternate lane, otherwise one full-width row."""
    first = len(slide.shapes)
    box_w = 3.5 if stacked else CW
    row_h = min(.32, (BOTTOM - y - .24) / len(entries))
    box_h = .24 + row_h * len(entries) if stacked else .42
    k.rect(slide, L, y, box_w, box_h, WHITE, 'legend-background', True, outline=EDGE, width=1)
    step_x = (box_w - .3) / len(entries)
    for i, entry in enumerate(entries):
        if entry['role'] not in k.ROLE_STYLE:
            raise ValueError(f"Unknown legend role: {entry['role']}")
        x = L + .24 + (0 if stacked else i * step_x)
        ey = y + (.12 + i * row_h if stacked else .1)
        fill, outline, dashed = k.ROLE_STYLE[entry['role']][:3]
        k.rect(slide, x, ey + .03, .46, .17, fill, 'legend-swatch', True, radius=.05, outline=outline, dashed=dashed)
        k.tb(slide, x + .59, ey, (box_w if stacked else step_x) - .9, .24, entry['text'], LABEL, GRAY,
             name='legend-label')
    group(slide, first, 'legend')


def system_layout(slide, spec):
    columns, alternate, legend = spec['columns'], spec.get('alternate'), spec.get('legend')
    check_count(columns, 2, 7, 'system columns')
    label = spec.get('container', {}).get('label', '')
    top = TOP + (PILL_H / 2 if label else 0)         # the label pill straddles the border and starts on the grid
    bottom = BOTTOM
    if alternate:
        bottom -= 1.14 + (.26 if alternate.get('caption') else 0)
    elif legend:
        bottom -= .54
    k.rect(slide, L, top, CW, bottom - top, LIGHT, 'system-container', True, radius=.14, outline=BLUE, width=1.75)
    if label:
        k.pill(slide, L + .27, TOP, label.upper(), BLUE, WHITE, PILL_H, name='system-label')
    placed = system_columns(slide, columns, top, bottom - top)
    system_links(slide, columns, placed)
    if alternate:
        alternate_lane(slide, alternate, placed, bottom + .15, bool(legend))
    if legend:
        draw_legend(slide, legend, bottom + (.15 if alternate else .12), bool(alternate))


LAYOUTS = {
    'cards': cards_layout, 'flow': flow_layout, 'hub': hub_layout, 'before-after': before_after_layout,
    'roadmap': roadmap_layout, 'table': table_layout, 'system': system_layout,
}


def build(spec, output, overwrite=False):
    output = Path(output)
    if output.suffix.lower() != '.pptx':
        raise ValueError('Output must have a .pptx extension.')
    if output.exists() and not overwrite:
        raise FileExistsError(f'{output} exists; use --overwrite only when authorized.')
    slides = spec.get('slides', [])
    if not slides:
        raise ValueError('Spec needs at least one slide.')
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(k.W), Inches(k.H)
    prs.core_properties.title = spec.get('title', 'Management summary')
    prs.core_properties.author = spec.get('author', '')
    k.FIT.clear()           # drop anything left over from an earlier build that failed part-way
    for number, item in enumerate(slides, 1):
        layout = item.get('layout', 'cards')
        if layout not in LAYOUTS:
            raise ValueError(f"Slide {number}: unknown layout '{layout}'. Use one of: {', '.join(LAYOUTS)}.")
        LAYOUTS[layout](k.base(prs, item, number, spec.get('footer', '')), item)
    k.finish()              # raises one error listing every overflow, before anything is saved
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(output)
    print(f'Saved {len(slides)} editable slides: {output}')
    print('Text fit was measured. Now run lint_deck.py, then render and inspect every slide.')
    return prs


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('--spec', required=True, type=Path, help='Vetted content JSON; see references/example-deck.json')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--overwrite', action='store_true', help='Only use for an authorized replacement')
    args = parser.parse_args()
    build(json.loads(args.spec.read_text()), args.output, args.overwrite)
