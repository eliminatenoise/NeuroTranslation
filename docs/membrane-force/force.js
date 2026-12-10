/* Frozen leave-one-design-out ridge and nested blend. Force in newtons. */
function decodeMeasurements(encoded) {
  const bytes = Uint8Array.from(atob(encoded), ch => ch.charCodeAt(0));
  const data = new DataView(bytes.buffer);
  const groups = new Map();
  for (let pos = 0; pos < bytes.length; pos += 19) {
    const height = data.getUint8(pos + 2);
    const row = {id:data.getUint16(pos,true), p:data.getFloat32(pos+3,true),
      force:data.getFloat32(pos+7,true), sim:data.getFloat64(pos+11,true)};
    if (!groups.has(height)) groups.set(height, []);
    groups.get(height).push(row);
  }
  for (const rows of groups.values()) rows.sort((a,b) => a.p-b.p || a.id-b.id);
  return groups;
}

function pressureLine(design, height) {
  const scale = [70,3,70,70,10,70,10];
  const state = [height,...design.dimensions_mm].map((v,i) => v/scale[i]);
  const terms = [1,...state];
  for (let i=0;i<state.length;i++) {
    for (let j=i;j<state.length;j++) terms.push(state[i]*state[j]);
  }
  let intercept=0, slope=0;
  terms.forEach((term,i) => {
    intercept += term*design.ridge[i];
    slope += term*design.ridge[i+terms.length];
  });
  return {intercept:intercept*30, slope:slope*30/7500};
}

function predictForce(line, alpha, row) {
  const curve = line.intercept + line.slope*row.p;
  return {curve,blend:Number.isFinite(row.sim) ? curve + alpha*(row.sim-curve) : curve};
}
