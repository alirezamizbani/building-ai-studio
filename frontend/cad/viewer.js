import {AcApDocManager, AcEdOpenMode} from "@mlightcad/cad-simple-viewer";
import {acuiRegisterSimpleUiPlugin, acuiToolbarPreset} from "@mlightcad/cad-simple-ui-plugin";
import {AcGeBox2d} from "@mlightcad/data-model";

let setup;

async function initialize(host) {
  AcApDocManager.createInstance({
    container: host, autoResize: true, baseUrl: new URL("./assets/", import.meta.url).href,
    webworkerFileUrls: {mtextRender: new URL("./assets/mtext-renderer-worker.js", import.meta.url).href},
    useMainThreadDraw: true, disableExport: true,
  });
  const manager = AcApDocManager.instance;
  await acuiRegisterSimpleUiPlugin(manager.pluginManager, {
    host, dockPanel: {defaultOpen: false},
    toolbar: {placement: "right", items: ["select", "pan", "zoom", "layer"].map(acuiToolbarPreset)},
  });
  return manager;
}

export async function showCad(host, drawing, bounds) {
  const manager = await (setup ??= initialize(host));
  const previous = manager.curDocument;
  const bytes = Uint8Array.from(atob(drawing.data), character => character.charCodeAt(0));
  if (!await manager.openDocument(drawing.name, bytes.buffer, {
    mode: AcEdOpenMode.Read, progressiveRendering: false,
  })) throw new Error("DXF rejected by MLightCAD");
  if (previous && previous !== manager.curDocument) await manager.closeDocument(previous);
  const view = manager.curView;
  await view.waitUntilIdle(15_000);
  if (bounds) {
    const [x, y] = bounds.min;
    const [u, v] = bounds.max;
    const pad = Math.max(u - x, v - y, 1) * 0.1;
    view.zoomTo(new AcGeBox2d({x: x - pad, y: y - pad}, {x: u + pad, y: v + pad}), 1.1);
    await view.waitUntilIdle(15_000);
  }
}
