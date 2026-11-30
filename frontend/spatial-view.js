"use strict";
(() => {
 function bounds(polygon){
  const xs=polygon.vertices.map(p=>Number(p.x)),ys=polygon.vertices.map(p=>Number(p.y));
  const x=Math.min(...xs),y=Math.min(...ys),w=Math.max(...xs)-x,h=Math.max(...ys)-y;
  if(![x,y,w,h].every(Number.isFinite)||w<=0||h<=0)throw new Error("هندسه نمایش معتبر نیست.");
  return {x,y,w,h};
 }
 function frame(snapshot,level){
  if(snapshot.schema_version!==1||snapshot.units!=="m"||snapshot.frame!=="LOCAL_XY_Z_UP")throw new Error("قرارداد نمایش پشتیبانی نمی‌شود.");
  const floor=snapshot.levels.find(f=>f.level===level);
  if(!floor)throw new Error("طبقه در مدل نمایش موجود نیست.");
  const b=bounds(floor.boundary);
  return {boundary:b,spaces:floor.spaces.map(node=>({...node,...bounds(node.polygon)}))};
 }
 window.StudioSpatialView=Object.freeze({frame});
})();
