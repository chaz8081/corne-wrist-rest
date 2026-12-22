"""Export every part to stl/ and step/. Run: python src/export.py"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from build123d import export_step, export_stl

from wrist_rest import PARTS

ROOT = Path(__file__).resolve().parent.parent


def export(name):
    part = PARTS[name]()
    for d in ("stl", "step"):
        (ROOT / d).mkdir(exist_ok=True)
    export_stl(part, str(ROOT / "stl" / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.15)
    export_step(part, str(ROOT / "step" / f"{name}.step"))
    s = part.bounding_box().size
    return f"{name}: {s.X:.1f} x {s.Y:.1f} x {s.Z:.1f} mm, {part.volume / 1000:.1f} cm3, solids={len(part.solids())}, valid={part.is_valid}"


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        for line in ex.map(export, PARTS):
            print(line)
