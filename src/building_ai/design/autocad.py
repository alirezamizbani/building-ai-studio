"""Small Windows-only COM adapter. Engineering and acceptance live elsewhere."""

import os
import time
from pathlib import Path
from typing import Protocol


class CadAdapter(Protocol):
    def build(self, source: Path, dwg: Path, readback: Path) -> dict: ...


class AutoCADAdapter:
    """Use the running AutoCAD 2026 instance; never launch or terminate AutoCAD."""

    def build(self, source: Path, dwg: Path, readback: Path) -> dict:
        if os.name != "nt":
            raise RuntimeError("AutoCAD COM is available only on Windows")
        import pythoncom
        import pywintypes
        import win32com.client

        def call(action):
            for attempt in range(15):
                try:
                    return action()
                except pywintypes.com_error as error:
                    if error.hresult not in (-2147418111, -2147417846) or attempt == 14:
                        raise
                    time.sleep(0.3)

        def close(document):
            call(
                lambda: document._oleobj_.Invoke(
                    document._oleobj_.GetIDsOfNames("Close"),
                    0,
                    pythoncom.DISPATCH_METHOD,
                    False,
                    False,
                )
            )

        def invoke(obj, name, *args):
            # AutoCAD's late-bound collection wrappers can lose method attributes.
            # Resolve the actual IDispatch member instead of relying on cached wrappers.
            return call(
                lambda: obj._oleobj_.Invoke(
                    obj._oleobj_.GetIDsOfNames(name),
                    0,
                    pythoncom.DISPATCH_METHOD,
                    True,
                    *args,
                )
            )

        def open_document(app, path):
            return win32com.client.Dispatch(
                invoke(call(lambda: app.Documents), "Open", str(path.resolve()), False)
            )

        if dwg.exists() or readback.exists():
            raise FileExistsError("CAD outputs must be new files")
        pythoncom.CoInitialize()
        document = None
        try:
            app = call(
                lambda: win32com.client.Dispatch(
                    pythoncom.GetActiveObject(
                        "AutoCAD.Application.25.1"
                    ).QueryInterface(pythoncom.IID_IDispatch)
                )
            )
            state = win32com.client.Dispatch(invoke(app, "GetAcadState"))
            if not call(lambda: state.IsQuiescent):
                raise RuntimeError(
                    "AutoCAD is busy; finish the active command/dialog before requesting a new CAD job"
                )
            document = open_document(app, source)
            invoke(document, "SaveAs", str(dwg.resolve()))
            close(document)
            document = None
            document = open_document(app, dwg)
            if Path(call(lambda: document.FullName)).resolve() != dwg.resolve():
                raise RuntimeError("AutoCAD did not reopen the requested DWG")
            entities = []
            for index in range(call(lambda: document.ModelSpace.Count)):
                entity = call(
                    lambda index=index: win32com.client.Dispatch(
                        document.ModelSpace._oleobj_.Invoke(
                            0, 0, pythoncom.DISPATCH_METHOD, True, index
                        )
                    )
                )
                types = win32com.client.VARIANT(
                    pythoncom.VT_BYREF | pythoncom.VT_VARIANT, None
                )
                values = win32com.client.VARIANT(
                    pythoncom.VT_BYREF | pythoncom.VT_VARIANT, None
                )
                result = call(
                    lambda entity=entity, types=types, values=values: entity.GetXData(
                        "BUILDING_AI_PLAN", types, values
                    )
                )
                if result is not None:
                    types.value, values.value = result
                record = {
                    "type": call(lambda entity=entity: entity.ObjectName),
                    "layer": call(lambda entity=entity: entity.Layer),
                    "xdata_types": list(types.value or []),
                    "xdata_values": list(values.value or []),
                }
                if call(lambda entity=entity: entity.ObjectName) == "AcDbPolyline":
                    record.update(
                        coordinates=list(call(lambda entity=entity: entity.Coordinates)),
                        closed=bool(call(lambda entity=entity: entity.Closed)),
                        elevation=call(lambda entity=entity: entity.Elevation),
                        area=call(lambda entity=entity: entity.Area),
                    )
                entities.append(record)
            evidence = {
                "version": str(call(lambda: app.Version)),
                "source": "reopened DWG",
                "full_name": str(call(lambda: document.FullName)),
                "entities": entities,
                "units": call(lambda: document.GetVariable("INSUNITS")),
            }
            # This export comes from the reopened DWG, not from the input DXF.
            invoke(document, "SaveAs", str(readback.resolve()), 61)
            close(document)
            document = None
            return evidence
        finally:
            try:
                if document is not None:
                    close(document)
            finally:
                pythoncom.CoUninitialize()
