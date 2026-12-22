"""Render docs/*.png from the STLs. Run: python src/render.py (needs vtk)"""
from pathlib import Path

import vtk

from wrist_rest import stack_locations

ROOT = Path(__file__).resolve().parent.parent
COL = {"base": (.22, .24, .28), "wedge_5deg": (.95, .62, .25), "wedge_10deg": (.86, .36, .28), "pad": (.45, .66, .72)}


def actor(name, m=None, shift=(0, 0, 0)):
    r = vtk.vtkSTLReader(); r.SetFileName(str(ROOT / "stl" / f"{name}.stl"))
    n = vtk.vtkPolyDataNormals(); n.SetInputConnection(r.GetOutputPort()); n.SetFeatureAngle(25)
    mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(n.GetOutputPort()); mp.ScalarVisibilityOff()
    a = vtk.vtkActor(); a.SetMapper(mp); a.GetProperty().SetColor(*COL[name])
    a.GetProperty().SetSpecular(.15)
    t = vtk.vtkTransform(); t.Translate(*shift)
    if m is not None:
        g = m.wrapped.Transformation(); mat = vtk.vtkMatrix4x4()
        for i in range(3):
            for j in range(4):
                mat.SetElement(i, j, g.Value(i + 1, j + 1))
        t.Concatenate(mat)
    a.SetUserTransform(t)
    return a


def shot(actors, out, direction, size=(1400, 700), zoom=1.3):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    for a in actors:
        ren.AddActor(a)
    w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetMultiSamples(8); w.SetSize(*size); w.AddRenderer(ren)
    c = ren.GetActiveCamera(); c.SetPosition(*direction); c.SetFocalPoint(0, 0, 0); c.SetViewUp(0, 0, 1)
    ren.ResetCamera(); c.Zoom(zoom); ren.ResetCameraClippingRange(); w.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(w)
    p = vtk.vtkPNGWriter(); p.SetFileName(str(ROOT / "docs" / out)); p.SetInputConnection(f.GetOutputPort()); p.Write()


def stack(angles, shift=(0, 0, 0), gap=0):
    names = ["base", *(f"wedge_{a}deg" for a in angles), "pad"]
    return [actor(n, l, (shift[0], shift[1], shift[2] + gap * i)) for i, (n, l) in enumerate(zip(names, stack_locations(angles)))]


if __name__ == "__main__":
    opts = [(), (5,), (10,), (5, 10)]
    row = [a for i, s in enumerate(opts) for a in stack(s, (i * 130, 0, 0))]
    shot(row, "options.png", (0, -10, 3), (1800, 420), 2.6)
    shot(stack((5, 10), gap=28), "exploded.png", (-6, -8, 5), (900, 900), 0.95)
    shot([actor(n, None, (i % 2 * 125, -(i // 2) * 110, 0)) for i, n in enumerate(COL)], "parts.png", (-4, -7, 9), (1200, 900), 1.3)
    shot([actor("pad")], "underside.png", (-4, -6, -8), (900, 700), 1.3)
