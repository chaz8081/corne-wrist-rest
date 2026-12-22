"""Parametric tentable wrist rest for a 5-column (3x5+3) Corne.

One hand = base + any stack of wedges + pad. Wedge angles add up.

Axes (right hand, seen from above): +X = outer/pinky side (low side when
tented), -X = inner/thumb side (high side), +Y = towards the keyboard, +Z = up.
Every part is mirror-symmetric in Y, so turning the base and wedges 180 degrees
makes the left-hand version. The pad is mirror-symmetric in X, so it fits both.

All dimensions are in millimetres.
"""
from dataclasses import dataclass

from build123d import (
    Align, Axis, Cylinder, Location, Plane, Polyline, Pos,
    RectangleRounded, Rot, Spline, Text, extrude, fillet, loft,
    make_face,
)

UP = (Align.CENTER, Align.CENTER, Align.MIN)
DOWN = (Align.CENTER, Align.CENTER, Align.MAX)


@dataclass(frozen=True)
class Params:
    # Pad footprint, also the wedge footprint
    width: float = 90.0
    depth: float = 75.0
    corner_r: float = 14.0
    # Pad
    pad_h: float = 14.0        # highest point of the pad; change this for comfort
    dish: float = 2.0          # depth of the left-right palm channel
    side_draft: float = 12.0   # degrees; pulls the top edge inside the base
    edge_r: float = 2.5
    # Wedges
    wedge_min: float = 2.0     # thickness at the low edge
    # Base
    base_t: float = 4.0
    base_flare: float = 12.0   # how far the base extends past the pad all round
    foot_d: float = 10.6       # recess for 10 mm stick-on rubber feet
    foot_recess: float = 0.8
    foot_inset: float = 8.0    # foot centre to base edge
    # Locating pegs, high side only
    peg_d: float = 14.0
    peg_h: float = 3.6
    peg_clear: float = 0.3     # added to socket diameter
    socket_h: float = 4.0
    peg_x: float = 24.0        # distance from centre
    peg_y: float = 22.0
    # Optional 6x2 mm magnets
    mag_d: float = 6.2
    mag_h: float = 2.2
    membrane: float = 0.2      # one printed layer that bridges the socket roof


P = Params()


def _outline(p, grow=0.0):
    return RectangleRounded(p.width + 2 * grow, p.depth + 2 * grow, p.corner_r + grow)


def _pegs(p):
    peg = Cylinder(p.peg_d / 2, p.peg_h, align=UP)
    peg = fillet(peg.edges().sort_by(Axis.Z)[-1], 0.6)
    peg -= Pos(0, 0, p.peg_h) * Cylinder(p.mag_d / 2, p.mag_h, align=DOWN)
    # Sink the root slightly so the union with the plate is clean
    peg += Cylinder(p.peg_d / 2, 0.5, align=DOWN)
    return [Pos(-p.peg_x, y, 0) * peg for y in (-p.peg_y, p.peg_y)]


def _sockets(p, both_sides=False):
    s = Cylinder((p.peg_d + p.peg_clear) / 2, p.socket_h, align=UP)
    m = Pos(0, 0, p.socket_h + p.membrane) * Cylinder(p.mag_d / 2, p.mag_h, align=UP)
    xs = (-p.peg_x, p.peg_x) if both_sides else (-p.peg_x,)
    return [Pos(x, y, 0) * c for x in xs for y in (-p.peg_y, p.peg_y) for c in (s, m)]


def wedge_top(angle, p=P):
    """Location of a wedge's top-face frame relative to its bottom-face frame."""
    h = p.width / 2
    return Pos(h, 0, p.wedge_min) * Rot(0, angle, 0) * Pos(-h, 0, 0)


def make_base(p=P):
    part = extrude(_outline(p, p.base_flare), p.base_t)
    part = fillet(part.faces().sort_by(Axis.Z)[-1].edges(), 1.5)
    for x, y in foot_centres(p):
        part -= Pos(x, y, 0) * Cylinder(p.foot_d / 2, p.foot_recess, align=UP)
    for peg in _pegs(p):
        part += Pos(0, 0, p.base_t) * peg
    return part


def foot_centres(p=P):
    x = p.width / 2 + p.base_flare - p.foot_inset
    y = p.depth / 2 + p.base_flare - p.foot_inset
    return [(x, y), (-x, y), (-x, -y), (x, -y)]


def make_wedge(angle, p=P):
    top = wedge_top(angle, p)
    # Loft (not a slanted cut) so the top face is exactly one pad footprint and
    # wedges stack flush in any order.
    part = loft([_outline(p), top * _outline(p)], ruled=True)
    for s in _sockets(p):
        part -= s
    for peg in _pegs(p):
        part += top * peg
    label = extrude(Text(f"{angle:g}°", font_size=16), -0.6)
    part -= top * Pos(12, 0, 0) * label
    return part


def make_pad(p=P):
    body = extrude(_outline(p), p.pad_h + 5, taper=p.side_draft)
    # Front-to-back profile: gentle crown, rolling off towards the forearm.
    d, h = p.depth / 2, p.pad_h
    pts = [(-d - 1, h - 6.0), (-d * 0.55, h - 1.6), (0, h), (d * 0.5, h - 0.4), (d + 1, h - 3.0)]
    crown = Plane.YZ * make_face([
        Spline(*pts),
        Polyline(pts[-1], (d + 1, -1), (-d - 1, -1), pts[0]),
    ])
    body &= extrude(crown, p.width, both=True)
    # Left-right channel: a large cylinder running front to back.
    half = p.width * 0.42
    r = (half**2 + p.dish**2) / (2 * p.dish)
    body -= Pos(0, 0, h - p.dish + r) * Rot(90, 0, 0) * Cylinder(r, p.depth * 2)
    body = fillet(body.edges().filter_by(lambda e: e.bounding_box().min.Z > 1), p.edge_r)
    for s in _sockets(p, both_sides=True):
        body -= s
    return body


def stack_locations(angles, p=P):
    """Locations of [base, *wedges, pad] for the given wedge angles, bottom up."""
    locs = [Location()]
    here = Pos(0, 0, p.base_t)
    for a in angles:
        locs.append(here)
        here = here * wedge_top(a, p)
    return locs + [here]


WEDGES = (5, 10)
PARTS = {
    "pad": make_pad,
    "base": make_base,
    **{f"wedge_{a}deg": (lambda a=a: make_wedge(a)) for a in WEDGES},
}
