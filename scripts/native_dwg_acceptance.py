"""Generate and read a real binary DWG with the pinned installed reader."""

import io
import os
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path

import ezdxf

from building_ai.drawing.universal_input import inspect_input, witness_matches_source
from gateway.dwg_adapter import converter, read_dwg
from gateway.dxf_file_job import build_dxf_outputs


def main():
    reader = converter()
    assert reader is not None, "Install the local reader before native acceptance"
    writers = list(reader.parent.glob("dxf2dwg*"))
    writer = next(p for p in writers if p.name in {"dxf2dwg", "dxf2dwg.exe"})
    with tempfile.TemporaryDirectory(prefix="studio-native-test-") as directory:
        root = Path(directory)
        doc = ezdxf.new("R2000")
        doc.units = 4
        doc.modelspace().add_lwpolyline(
            [(100000, 200000), (110000, 200000), (110000, 208000), (100000, 208000)],
            close=True, dxfattribs={"layer": "SITE"},
        )
        stream = io.StringIO()
        doc.write(stream)
        source = root/"drawing.dxf"
        source.write_bytes(stream.getvalue().encode())
        dwg = root/"drawing.dwg"
        subprocess.run([str(writer), "--as=r2000", "-o", str(dwg), str(source)],
                       check=True, timeout=30, cwd=root)
        raw = dwg.read_bytes()
        report = inspect_input(raw, "Drawing1.dwg", dxf_reader=build_dxf_outputs,
                               brief_validator=None, dwg_reader=lambda data: read_dwg(data, reader))
        assert report["dxf_outputs"]
        assert report["source"]["sha256"] == sha256(raw).hexdigest()
        candidate = report["site_candidate"]
        assert candidate is not None
        assert float(candidate["width_m"]) == 10 and float(candidate["length_m"]) == 8
        assert [float(x) for x in candidate["origin_raw"]] == [100000, 200000]
        assert witness_matches_source(report["evidence"]["site_scale_witness"], sha256(raw).hexdigest())
        if destination := os.environ.get("STUDIO_TEST_DWG"):
            Path(destination).write_bytes(raw)
        print("NATIVE_DWG_RECTANGLE_PASS")


if __name__ == "__main__":
    main()
