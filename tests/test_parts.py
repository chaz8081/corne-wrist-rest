"""Geometry checks on the exported STLs. Run src/export.py first."""
import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh
from shapely.geometry import MultiPoint, Polygon, Point, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from wrist_rest import P, PARTS, foot_centres, stack_locations  # noqa: E402

STACKS = [(), (5,), (10,), (5, 10), (10, 5), (10, 10)]
BED = 256  # smallest common large bed; the H2C is bigger

# Right-half outline of the official 3x5 case (foostan/crkbd cases/3x5/right.step)
CASE = Polygon([(0, 34), (0, 28), (11.7, 1.6), (15.2, 0.3), (32.1, 7.8), (69.4, 11.7),
                (71.4, 13), (80.2, 28.3), (119.3, 28.3), (119.3, 90.5), (0, 90.5)])
REST_CENTRE = (78.0, -48.5)  # where the README tells you to put the rest


def load(name):
    return trimesh.load(ROOT / "stl" / f"{name}.stl")


def matrix(loc):
    t = loc.wrapped.Transformation()
    return np.array([[t.Value(r, c) for c in range(1, 5)] for r in range(1, 4)] + [[0, 0, 0, 1]])


def assemble(stack):
    names = ["base", *(f"wedge_{a}deg" for a in stack), "pad"]
    out = []
    for name, loc in zip(names, stack_locations(stack)):
        m = load(name)
        m.apply_transform(matrix(loc))
        out.append(m)
    return out


@pytest.mark.parametrize("name", PARTS)
def test_printable_mesh(name):
    m = load(name)
    assert m.is_watertight and m.is_winding_consistent and m.volume > 0
    assert max(m.extents[:2]) < BED
    assert abs(m.bounds[0][2]) < 1e-3, "flat on the bed"


@pytest.mark.parametrize("name", PARTS)
def test_no_supports(name):
    """Down-facing area must be on the bed or a short flat bridge."""
    m = load(name)
    n, c, a = m.face_normals, m.triangles_center, m.area_faces
    steep = (n[:, 2] < -np.cos(np.radians(44))) & (c[:, 2] > 0.05)
    flat = steep & (n[:, 2] < -0.999)
    # Peg/socket/foot roofs are at most peg_d wide. Everything else must be printable.
    assert a[steep & ~flat].sum() < 1.0
    if flat.any():
        roofs = m.submesh([np.where(flat)[0]], append=True).split(only_watertight=False)
        assert max(max(r.extents[:2]) for r in roofs) <= P.peg_d + P.peg_clear + 0.1


@pytest.mark.parametrize("stack", STACKS, ids=str)
def test_parts_do_not_collide(stack):
    parts = assemble(stack)
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            overlap = trimesh.boolean.intersection([parts[i], parts[j]], engine="manifold").volume
            assert overlap < 5.0, f"parts {i} and {j} overlap {overlap:.1f} mm3"


@pytest.mark.parametrize("stack", STACKS, ids=str)
def test_faces_seat_and_pegs_engage(stack):
    """Lower a probe: each upper part moved 0.2 mm down must hit the part below."""
    locs, parts = stack_locations(stack), assemble(stack)
    for lower, upper, loc in zip(parts, parts[1:], locs[1:]):
        normal = matrix(loc)[:3, 2]
        side = matrix(loc)[:3, 1]
        pressed = upper.copy(); pressed.apply_translation(-0.2 * normal)
        area = trimesh.boolean.intersection([lower, pressed], engine="manifold").volume / 0.2
        assert area > 0.75 * P.width * P.depth
        slid = upper.copy(); slid.apply_translation(0.5 * side)
        assert trimesh.boolean.intersection([lower, slid], engine="manifold").volume > 5


@pytest.mark.parametrize("stack", STACKS, ids=str)
def test_cannot_tip(stack):
    """A straight-down push anywhere on the pad must land inside the rubber feet."""
    pad = assemble(stack)[-1]
    up = pad.face_normals[:, 2] > 0.3
    pts = pad.triangles[up].reshape(-1, 3)[:, :2]
    feet = MultiPoint(foot_centres()).convex_hull
    worst = min(feet.exterior.distance(Point(q)) * (1 if feet.contains(Point(q)) else -1)
                for q in np.unique(pts.round(2), axis=0))
    print(f"\n{stack}: worst-case margin {worst:.1f} mm, tent {sum(stack)} deg, "
          f"height {pad.bounds[1][2]:.1f} mm")
    assert worst > 0


@pytest.mark.parametrize("stack", STACKS, ids=str)
def test_tent_angle(stack):
    pad = assemble(stack)[-1]
    big = np.argmin(pad.face_normals @ matrix(stack_locations(stack)[-1])[:3, 2])
    tilt = np.degrees(np.arccos(-pad.face_normals[big][2]))
    assert tilt == pytest.approx(sum(stack), abs=0.05)


@pytest.mark.parametrize("stack", STACKS, ids=str)
def test_clears_corne_case(stack):
    x, y = REST_CENTRE
    for part in assemble(stack):
        b = part.bounds + np.array([x, y, 0])
        assert box(*b[0][:2], *b[1][:2]).distance(CASE) > 0.5
