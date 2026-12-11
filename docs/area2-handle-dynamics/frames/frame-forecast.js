/* Planar movement in millimetres. The ten history rows precede an origin at time zero. */
(function (global) {
  'use strict';
  const step = 0.02;
  const bank = global.FrameWeights;
  const decoded = new Map();
  const loaded = new Map();
  function values(id) {
    if (!decoded.has(id)) {
      const item = bank.tensors[id];
      if (!item) throw new Error('Missing checkpoint tensor');
      const bytes = Uint8Array.from(atob(item.b64), ch => ch.charCodeAt(0));
      const vals = item.type === 'f64' ? new Float64Array(bytes.buffer) : new Float32Array(bytes.buffer);
      if (vals.length !== item.shape.reduce((a,b) => a*b,1)) throw new Error('Invalid checkpoint tensor');
      decoded.set(id,vals);
    }
    return decoded.get(id);
  }
  function seedWeights(population, mode, seed) {
    const tag = population + '/' + mode + '/' + seed;
    if (!loaded.has(tag)) {
      const refs = bank.fits[population]?.seeds[mode+'-'+seed];
      if (!refs) throw new Error('Unknown model or training population');
      loaded.set(tag,Object.fromEntries(Object.entries(refs).map(([key,id])=>[key,values(id)])));
    }
    return loaded.get(tag);
  }
  function linear(x, w, b) {
    const rows = b.length, cols = x.length;
    if (w.length !== rows * cols) throw new Error('Incompatible linear layer');
    return Array.from({length: rows}, (_, r) => {
      let sum = b[r];
      for (let i = 0; i < cols; i++) sum += w[r * cols + i] * x[i];
      return sum;
    });
  }

  function affine(x, w, name) { return linear(x, w[name + '.weight'], w[name + '.bias']); }

  function norm(x, w, name) {
    const mean = x.reduce((total, v) => total + v, 0) / x.length;
    const variance = x.reduce((total, v) => total + (v - mean) ** 2, 0) / x.length;
    const inv = 1 / Math.sqrt(variance + 1e-5);
    return x.map((v, i) => (v - mean) * inv * w[name + '.weight'][i] + w[name + '.bias'][i]);
  }

  function gelu(value) {
    // Evaluate the Gaussian error function for the same GELU variant as the fitted model.
    const a = Math.abs(value) / Math.SQRT2;
    const t = 1 / (1 + 0.3275911 * a);
    const polynomial = (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t;
    return 0.5 * value * (1 + Math.sign(value) * (1 - polynomial * Math.exp(-a * a)));
  }

  function softmax(values) {
    const peak = Math.max(...values);
    const exp = values.map(x => Math.exp(x - peak));
    const total = exp.reduce((a, b) => a + b, 0);
    return exp.map(x => x / total);
  }

  function coefficients(vectors,w) {
    const tokens = vectors.map((v,t) => {
      const scalar = vectors.map(u => Math.asinh(v[0]*u[0]+v[1]*u[1]));
      return affine(scalar, w, 'embed').map((value,j) => value+w.temporal[t*24+j]);
    });
    const projections = tokens.map(v => linear(norm(v, w, 'encoder.norm1'),
      w['encoder.self_attn.in_proj_weight'], w['encoder.self_attn.in_proj_bias']));
    // Only the last token is read out. Its single attention layer still sees every past token.
    const query = projections[projections.length - 1], attended = new Array(24).fill(0);
    for (let head = 0; head < 4; head++) {
      const start = 6 * head;
      const attention = softmax(projections.map(p => {
        let dot = 0;
        for (let j = start; j < start + 6; j++) dot += query[j] * p[24 + j];
        return dot / Math.sqrt(6);
      }));
      for (let t = 0; t < attention.length; t++) {
        for (let j = start; j < start + 6; j++) attended[j] += attention[t] * projections[t][48 + j];
      }
    }
    const finalToken = tokens[tokens.length - 1];
    const hidden = affine(attended, w, 'encoder.self_attn.out_proj').map((v,i) => v + finalToken[i]);
    const inner = affine(norm(hidden, w, 'encoder.norm2'), w, 'encoder.linear1').map(gelu);
    const state = affine(inner, w, 'encoder.linear2').map((v,i) => v + hidden[i]);
    return affine(norm(state,w,'head.0'),w,'head.1');
  }
  function supportedNumber(value) {
    return typeof value === 'number' && Number.isFinite(value) && Number.isFinite(Math.fround(value));
  }
  function checkPairs(rows, name) {
    if (!Array.isArray(rows)) throw new TypeError(name+' must contain planar position pairs.');
    for (let i=0;i<rows.length;i++) {
      const row=rows[i];
      if (!Array.isArray(row) || row.length!==2 || !supportedNumber(row[0]) || !supportedNumber(row[1]))
        throw new RangeError(name+' requires finite x/y values representable in single precision.');
    }
    return rows;
  }
  function checkHistory(rows) {
    checkPairs(rows,'Motion history');
    if (rows.length!==10) throw new RangeError('Supply ten x/y positions relative to the issue position, in millimetres.');
  }
  function transform(rows, degrees, reflected, inverse=false) {
    checkPairs(rows,'Coordinate transformation');
    if (!Number.isFinite(degrees)) throw new RangeError('Angle must be finite.');
    if (typeof reflected!=='boolean' || typeof inverse!=='boolean') throw new TypeError('Reflection and inverse settings must be booleans.');
    const rad=(degrees%360)*Math.PI/180, c=Math.cos(rad), s=Math.sin(rad);
    const converted=rows.map(([x,y])=>{
      if (inverse) {
        const labX=x*c-y*s;
        return [reflected?-labX:labX,x*s+y*c];
      }
      const sx=reflected?-x:x;
      return [sx*c+y*s,-sx*s+y*c];
    });
    return checkPairs(converted,'Transformed coordinates');
  }
  function linearPath(rows,coef) {
    return Array.from({length:5},(_,t)=>[0,1].map(a=>rows.reduce((sum,row,i)=>sum+row[a]*coef[i*5+t],0)));
  }
  function nativeLinear(rows) {
    const refs=bank.native_ridge;
    if (!loaded.has('nativeLinear')) {
      const entries=Object.entries(refs).map(([name,item])=>{
        const b=Uint8Array.from(atob(item.b64),v=>v.charCodeAt(0));
        return [name,item.type==='f64'?new Float64Array(b.buffer):new Float32Array(b.buffer)];
      });
      loaded.set('nativeLinear',Object.fromEntries(entries));
    }
    const w=loaded.get('nativeLinear');
    const flat=rows.flat().map((v,j)=>(v-w.mean[j])/w.scale[j]);
    const path=Array.from({length:10},(_,k)=>flat.reduce((sum,v,j)=>sum+v*w.coefficient[10*j+k],w.intercept[k]));
    return Array.from({length:5},(_,i)=>path.slice(2*i,2*i+2));
  }
  function seedPath(rows,population,mode,seed) {
    checkHistory(rows);
    const w=seedWeights(population,mode,seed);
    const vec=rows.map((row,i)=>row.map((v,a)=>((i===9?0:rows[i+1][a])-v)/w.v_scale[i]));
    // Match the finite domain of the native FP32 dot products, even on a double-precision JS engine.
    if (vec.some(([x,y])=>!supportedNumber(x*x+y*y)))
      throw new RangeError('The size of a motion step exceeds the model’s single-precision range.');
    const coef=coefficients(vec,w);
    const corrections=Array.from({length:5},(_,t)=>[0,1].map(a=>
      vec.reduce((sum,v,i)=>sum+v[a]*coef[10*t+i],0)/Math.sqrt(10)));
    const base=linearPath(rows,w.coef);
    if (mode==='direct') {
      return {path:checkPairs(base.map((v,i)=>v.map((p,a)=>p+w.direct_scale[i]*corrections[i][a])),'Forecast'),drive:null};
    }
    const damping=Math.log1p(Math.exp(w.log_damping[0]));
    let v=rows[9].map(q=>-q/(1000*step)), pos=[0,0], desiredPrev=v;
    const drive=[], path=[];
    for (let t=0;t<5;t++) {
      const desired=base[t].map((q,a)=>(q-(t?base[t-1][a]:0))/(1000*step));
      const f=desired.map((q,a)=>(q*(1+step*damping)-desiredPrev[a])/step+w.force_scale[0]*corrections[t][a]);
      v=v.map((q,a)=>(q+step*f[a])/(1+step*damping));
      pos=pos.map((q,a)=>q+step*v[a]);
      drive.push(f);path.push(pos.map(q=>q*1000));desiredPrev=desired;
    }
    return {path:checkPairs(path,'Forecast'),drive:checkPairs(drive,'Simulated drive'),damping};
  }
  function predict(rows,{population='han',mode='physics',angle=0,reflect=false}={}) {
    checkHistory(rows);
    if (!Object.hasOwn(bank.fits,population) || !['physics','direct'].includes(mode))
      throw new Error('Select a supported training set and forecast method.');
    const x=transform(rows,angle,reflect);
    const base=linearPath(x,values(bank.fits[population].exact_linear));
    const seeds=bank.seeds.map(s=>seedPath(x,population,mode,s));
    const g=bank.fits[population].gain[mode];
    const path=base.map((row,t)=>row.map((v,a)=>v+g*(seeds.reduce((s,m)=>s+m.path[t][a],0)/seeds.length-v)));
    return {path:transform(path,angle,reflect,true),linear:transform(base,angle,reflect,true),
      originalLinear:transform(nativeLinear(x),angle,reflect,true),horizonsMs:[20,40,60,80,100]};
  }
  global.FrameForecast={predict,seedPath,transform};
})(globalThis);
