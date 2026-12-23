"""Write the original CAD boundary and a concept in the same XY and units."""

from io import StringIO

import ezdxf


def export(site, option, unit):
    doc = ezdxf.new("R2010")
    doc.units = unit
    model = doc.modelspace()
    ox, oy = map(float, site["origin_raw"])
    scale = float(site["scale_to_m"])

    def add(layer, coords, color):
        doc.layers.add(layer, color=color)
        model.add_lwpolyline(
            [(ox + x / scale, oy + y / scale) for x, y in coords],
            close=True,
            dxfattribs={"layer": layer},
        )

    add("SITE", site["ring"], 3)
    for role, coords in option["rooms"].items():
        add("SPACE_" + role.upper(), coords, 7)
    for name, coords in option["doors"].items():
        add("OPENING_" + name.upper(), coords, 2)
    stream = StringIO()
    doc.write(stream)
    return stream.getvalue()
