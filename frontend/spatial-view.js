"use strict";
(() => {
 function coordinates(polygon){
  if(!Array.isArray(polygon?.vertices)||polygon.vertices.length<3)throw new Error("چندضلعی معتبر نیست.");
  const points=polygon.vertices.map(p=>[Number(p.x),Number(p.y)]);
  if(points.some(p=>!p.every(Number.isFinite)))throw new Error("مختصات هندسه معتبر نیست.");
  return points;
 }
 function metrics(polygon){
  const points=coordinates(polygon);
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const x=Math.min(...xs),y=Math.min(...ys),w=Math.max(...xs)-x,h=Math.max(...ys)-y;
  let twice=0;
  for(let i=0;i<points.length;i++){
   const a=points[i],b=points[(i+1)%points.length];
   twice+=(a[0]-x)*(b[1]-y)-(b[0]-x)*(a[1]-y);
  }
  const area=Math.abs(twice)/2;
  if(![x,y,w,h,area].every(Number.isFinite)||w<=0||h<=0||area<=0)throw new Error("هندسه نمایش معتبر نیست.");
  return {x,y,w,h,area,polygon};
 }
 // Screen coordinates are local to the displayed level, with north at the top.
 // Bounds are used for zoom only, never as a replacement for polygon geometry.
 function points(polygon,boundary,dx=0,dy=0){
  return coordinates(polygon).map(([x,y])=>`${x+dx-boundary.x},${boundary.y+boundary.h-y-dy}`).join(" ");
 }
 function frame(snapshot,level){
  if(snapshot.schema_version!==1||snapshot.units!=="m"||snapshot.frame!=="LOCAL_XY_Z_UP")throw new Error("قرارداد نمایش پشتیبانی نمی‌شود.");
  const floor=snapshot.levels.find(f=>f.level===level);
  if(!floor)throw new Error("طبقه در مدل نمایش موجود نیست.");
  return {boundary:metrics(floor.boundary),
   spaces:floor.spaces.map(node=>({...node,...metrics(node.polygon)})),
   physicalElements:(floor.physical_elements||[]).map(node=>({...node,...metrics(node.polygon)})),
   relations:floor.relations||[]};
 }
 window.StudioSpatialView=Object.freeze({frame,points,metrics});
})();
