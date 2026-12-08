import { RAW_LOOK } from './ns-raw-look.mjs';

// World units are metres. The matte work surface sits at the underside of the
// resting posed body. Its height is read from the game's existing body bounds.
const INSPECTION = Object.freeze({
  centreZ: -1.38, roomHalfX: 4.8, roomHalfZ: 6.3, roomHeight: 3.35,
  tableHeight: 0.84, halfWidth: 0.79, halfLength: 1.95, rim: 0.036, thickness: 0.066
});

// The examination deck has a raised metal lip and a padded top. Draw the support and walls behind the specimen;
// none of these surfaces participates in picking, contact or camera collision.
const EXAM_ROOM = Object.freeze({ halfWidth: 0.455, halfLength: 1.08, centreZ: -0.72, supportY: -0.60, floor: -0.83 });
const EXAM_FACES = (() => {
  const faces = [];
  let enclosure = true;
  const face = (points, normal, tone, far = tone, name = 'wall') => {
    const [a,b,c] = points, ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2],vx=c[0]-a[0],vy=c[1]-a[1],vz=c[2]-a[2];
    const order=(uy*vz-uz*vy)*normal[0]+(uz*vx-ux*vz)*normal[1]+(ux*vy-uy*vx)*normal[2];
    const shade = (colour, from) => {
      const p = points[from], q = points[from+1];
      const x = (p[0]+q[0])*.5, y = (p[1]+q[1])*.5, z = (p[2]+q[2])*.5;
      const pool = Math.exp(-((x+.52)**2 * 1.07 + (z+.83)**2 * 1.22));
      const cool = Math.exp(-((x-1.04)**2 + (z+2.07)**2) / 1.54);
      const luminous = /emitter|standby|light tube|corridor light/.test(name);
      const fill = name === 'glazed tile' || name === 'door enamel' ? .42 : .16;
      const light = luminous ? 1 : fill + .54 * pool + .28 * cool + Math.max(-.05, Math.min(.06, y*.045));
      const rgb = parseInt(colour.slice(1),16);
      return '#'+[rgb>>16,(rgb>>8)&255,rgb&255].map((part,i)=>Math.max(0,Math.min(255,Math.round(part*(light + (i===0?.08*pool:i===1?.13*cool:.29*cool))))).toString(16).padStart(2,'0')).join('');
    };
    const lit = shade(tone,0), shaded = shade(far,2);
    const colors=points.map((_,i)=>i<2?lit:shaded);
    if(order<0){points.reverse();colors.reverse();}
    faces.push({points,normal,colors,name,enclosure});
  };
  const flat=(x0,x1,z0,z1,y,tone,far,name)=>face([[x0,y,z1],[x1,y,z1],[x1,y,z0],[x0,y,z0]],[0,1,0],tone,far,name);
  const floor=EXAM_ROOM.floor, x=3.25,z=2.82, ceiling=2.18;
  const panel=(x0,x1,y0,y1,depth,tone,shade=tone,name='wall')=>
    face([[x0,y0,depth],[x1,y0,depth],[x1,y1,depth],[x0,y1,depth]],[0,0,1],tone,shade,name);
  const sidePanel=(depth,z0,z1,y0,y1,tone,shade,name)=>
    face([[depth,y0,z0],[depth,y0,z1],[depth,y1,z1],[depth,y1,z0]],[-Math.sign(depth),0,0],tone,shade,name);
  const casework=(x0,x1,y0,y1,rear,front,tones,name)=>{
    panel(x0,x1,y0,y1,front,tones[0],tones[1],name);
    face([[x0,y0,rear],[x0,y0,front],[x0,y1,front],[x0,y1,rear]],[-1,0,0],tones[1],tones[2],name);
    face([[x1,y0,rear],[x1,y0,front],[x1,y1,front],[x1,y1,rear]],[1,0,0],tones[1],tones[2],name);
    flat(x0,x1,rear,front,y1,tones[2],tones[1],name);
  };
  for (const side of [-1,1]) {
    const fixed=x*side, front=z*side;
    sidePanel(fixed,-z,z,floor,ceiling,'#767c6e','#4e5852','plaster');
    face([[-x,floor,front],[x,floor,front],[x,ceiling,front],[-x,ceiling,front]],[0,0,-side],'#8e8e76','#5b6b64','plaster');
  }
  flat(-x,x,-z,z,floor,'#24292c','#141d22','floor grout');
  const terrazzo = ['#4c5557','#434e51','#596265','#414b50','#4b5558'];
  // Narrow recessed joints catch the surgical lamp across the floor.
  for(let row=-5;row<5;row++)for(let col=-6;col<6;col++) {
    const width=.57, depth=.61, x0=Math.max(-x,col*width+.004), x1=Math.min(x,(col+1)*width-.004);
    const z0=Math.max(-z,row*depth+.004),z1=Math.min(z,(row+1)*depth-.004);
    if(x1>x0&&z1>z0)flat(x0,x1,z0,z1,floor+.001,terrazzo[(col+6+3*(row+5))%terrazzo.length],
      terrazzo[(2*(col+6)+row+5)%terrazzo.length],'terrazzo');
  }
  face([[-x,ceiling,-z],[x,ceiling,-z],[x,ceiling,z],[-x,ceiling,z]],[0,-1,0],'#151e25','#222b31','ceiling');

  // Glazed tiles, recessed grout, and a continuous bumper rail below the plaster.
  const back=-z+.006, tileTop=1.04, tiles=['#bacac7','#c0d1cd','#a6b8b4','#ccd5cb','#aec4c1'];
  panel(-x,x,floor,tileTop,back,'#4b5651','#404d49','grout');
  for(let row=0;row<8;row++){
    const y0=floor+.095+row*.22, y1=y0+.214, offset=row%2*.205;
    for(let col=-9;col<9;col++){
      const left=Math.max(-x,col*.41+offset), right=Math.min(x,(col+1)*.41+offset-.006);
      if(right>left) {
        panel(left,right,y0,y1,back+.001,tiles[(col+8+row*2)%tiles.length],tiles[(col+10+row*2)%tiles.length],'glazed tile');
        panel(left+.001,right-.001,y1-.005,y1-.001,back+.002,'#d5dfd5','#afc6ba','tile bevel');
      }
    }
    for(const side of [-1,1]){
      const wallX=side*(x-.006);
      for(let col=-8;col<8;col++){
        const front=Math.max(-z,col*.435+offset), rear=Math.min(z,(col+1)*.435+offset-.008);
        if(rear>front)sidePanel(wallX,front,rear,y0,y1,tiles[(col+8+row)%tiles.length],'#293b38','glazed tile');
      }
    }
  }
  // An inset black-green tile course ties the old ward walls around the doorway.
  panel(-x,x,.582,.639,back+.005,'#1d3638','#15292f','glazed tile');
  panel(-x,x,.632,.636,back+.006,'#607a79','#425d5b','tile bevel');
  panel(-x,x,floor,floor+.09,back+.004,'#101b1c','#202c2b','skirting');
  panel(-x,x,tileTop-.067,tileTop+.015,back+.008,'#253f3b','#4e7066','bumper rail');
  panel(-x,x,tileTop+.014,tileTop+.027,back+.010,'#a3b49a','#6f8676','enamel trim');
  for(const side of [-1,1]){
    const wallX=side*(x-.014);
    sidePanel(wallX,-z,z,floor,floor+.09,'#101b1c','#172326','skirting');
    sidePanel(wallX,-z,z,tileTop-.055,tileTop+.015,'#232f2e','#485850','bumper rail');
  }

  // A recessed drain breaks the floor pattern beside the operating table.
  flat(1.14,1.38,-1.18,-.94,floor+.002,'#202826','#393c31','drain surround');
  flat(1.156,1.364,-1.164,-.956,floor+.003,'#747362','#404a44','drain metal');
  for(let slit=0;slit<6;slit++){
    const x=1.171+slit*.030;
    flat(x,x+.012,-1.142,-.979,floor+.004,'#161b19','#29312b','drain aperture');
    flat(x+.012,x+.014,-1.142,-.979,floor+.0041,'#94907a','#616d5c','drain metal');
  }

  // The room's opaque envelope ends here. Every fitting below is inside it.
  enclosure = false;
  // One smoked inspection pane square to the bed. Its centre stays quiet behind
  // the reflected anatomy. The narrow glare at the edge comes from the ward light.
  const frame = back + .107, glass = back + .039;
  const paneBottom = floor + .039, paneTop = 1.12, paneWidth = .86;
  panel(-.98,.98,paneBottom-.006,paneTop+.159,back+.026,'#182020','#283230','observation recess');
  panel(-paneWidth,paneWidth,paneBottom,paneTop,glass,'#213237','#101d26','observation glass');
  // Keep the central glass dark behind the two specimens. The old silvering and
  // the shallow steel reveal catch the lit edge of the empty ward on either side.
  const glassLip = frame + .006;
  for (const side of [-1,1]) {
    const inner = side*(paneWidth-.038), outer = side*(paneWidth+.006);
    panel(Math.min(inner,outer),Math.max(inner,outer),paneBottom+.052,paneTop-.011,
      glassLip,'#6b8991','#344e56','observation reveal metal');
    const edge = side*(paneWidth-.034);
    panel(Math.min(inner,edge),Math.max(inner,edge),paneBottom+.052,paneTop-.011,
      glassLip+.001,'#b2c5c5','#597881','glass reflection');
  }
  for (const side of [-1,1]) {
    const along = (lo,hi) => [Math.min(side*lo,side*hi),Math.max(side*lo,side*hi)];
    const [a,b] = along(.55,.801);
    panel(a,b,.72,.734,glass+.004,'#50686b','#344d50','glass reflection');
    const [c,d] = along(.758,.808);
    panel(c,d,.34,.946,glass+.004,'#3f5d60','#233a3d','glass reflection');
    // The margins of the smoked pane catch the empty bed rails beyond it.
    // These fittings disappear into the central shadow behind the specimen.
    const [railStart,railEnd] = along(.57,.829);
    panel(railStart,railEnd,-.306,-.283,glass+.005,'#536a65','#273e3c','glass reflection');
    panel(railStart,railEnd,-.494,-.480,glass+.005,'#344b45','#253c3a','glass reflection');
    for (const post of [.586,.653,.816]) {
      const [l,r] = along(post-.006,post+.006);
      panel(l,r,-.514,-.284,glass+.006,'#3d564e','#2b3f3e','glass reflection');
    }
    const [lipL,lipR] = along(paneWidth-.008,.944);
    casework(lipL,lipR,paneBottom-.021,paneTop+.063,glass,frame,
      ['#788e81','#273933','#8a9887'],'observation frame enamel');
    const [edgeL,edgeR] = along(paneWidth+.004,paneWidth+.015);
    panel(edgeL,edgeR,paneBottom,paneTop,frame+.003,'#bac2b1','#627e72','enamel trim');
    const [railL,railR] = along(.948,1.036);
    casework(railL,railR,floor+.02,paneTop+.107,back+.025,frame-.021,
      ['#3b514c','#202f2d','#708377'],'frame support');
  }
  // Rivet heads and the inward bevel catch a narrow highlight on the enamel.
  for (const side of [-1,1]) for (const y of [paneBottom+.09,.034,.452,.871]) {
    const x = side*.901, depth = frame+.004;
    const screw = [[x-.006,y-.005,depth],[x+.004,y-.007,depth],[x+.007,y+.003,depth],[x-.004,y+.007,depth]];
    face(screw,[0,0,1],'#4a5549','#a1a890','frame rivet metal');
  }
  casework(-.942,.942,paneTop-.013,paneTop+.074,glass,frame,
    ['#8ea091','#384741','#69786a'],'observation frame enamel');
  casework(-.942,.942,paneBottom-.022,paneBottom+.051,glass,frame+.056,
    ['#74867e','#283834','#8c9c8e'],'observation sill metal');
  panel(-.905,.905,paneBottom+.040,paneBottom+.049,frame+.057,'#aeb6a1','#687e72','sill metal');
  // A dim cold source and a standby lamp give the room its own light at rest.
  casework(-.59,.59,.965,1.018,glass,glass+.016,
    ['#2b4446','#18292b','#537778'],'ward light housing');
  panel(-.517,.517,.983,.994,glass+.018,'#6d9898','#456867','ward light tube');
  panel(.943,1.073,.058,.24,frame+.001,'#303a37','#4c5951','call plate');
  panel(.958,1.056,.069,.226,frame+.004,'#746853','#48493c','call plate');
  panel(.985,1.033,.121,.165,frame+.009,'#261513','#3a1f1c','call plate');
  panel(.997,1.021,.132,.154,frame+.013,'#ad4830','#68291d','standby light');

  // The isolation door belongs to the room behind the bedside curtain.
  const doorLeft = -2.04, doorRight = -1.07, door = back + .071;
  casework(doorLeft-.038,doorRight+.039,floor+.008,1.31,back,door,
    ['#606f68','#273c38','#7e8e82'],'door frame enamel');
  panel(doorLeft,doorRight,floor+.026,1.239,door+.005,'#58766d','#395e58','door enamel');
  for (const [left,right] of [[doorLeft+.104,doorLeft+.366],[doorRight-.366,doorRight-.104]]) {
    panel(left-.02,right+.02,.075,1.080,door+.010,'#182d2b','#516960','door gasket');
    panel(left,right,.094,1.060,door+.013,'#667d73','#34544e','opal glass');
    panel(left+.018,right-.018,.967,1.023,door+.015,'#9cac9a','#6b8073','glass reflection');
  }
  panel(doorLeft+.031,doorRight-.030,floor+.035,floor+.171,door+.010,
    '#8d9a90','#40554f','kick plate metal');
  casework(doorRight-.173,doorRight-.063,.008,.050,door+.006,door+.051,
    ['#a6ac9a','#52615a','#b7c0af'],'door handle metal');
  panel(doorLeft+.294,doorRight-.294,1.337,1.385,door+.002,
    '#453631','#283633','status housing');
  panel(doorLeft+.386,doorRight-.386,1.352,1.370,door+.007,
    '#973d29','#792c24','standby light');
  // Cold light leaks through a narrow corridor window in the closed ward door.
  // The three polygons are glass and reflected light, rather than an unlit decal.
  const transomLeft=doorLeft+.136, transomRight=doorRight-.136;
  panel(transomLeft,transomRight,1.091,1.216,door+.014,'#233e42','#355b60','glass reflection');
  panel(transomLeft+.082,transomRight-.082,1.167,1.185,door+.015,'#688e90','#486f7b','corridor light');
  panel(transomLeft+.075,transomRight-.075,1.153,1.165,door+.016,'#436467','#37535c','glass reflection');

  // Two opal viewers and their steel frame distinguish the reading station from the doors.
  const viewerZ = back + .085;
  casework(1.13, 2.41, .77, 1.38, back + .031, viewerZ, ['#536961','#293b3b','#a5ad9c'],'viewer case');
  panel(1.189,2.351,.825,1.311,viewerZ+.005,'#253e3f','#587371','viewer gasket');
  for (const start of [1.202,1.788]) {
    panel(start,start+.548,.839,1.292,viewerZ+.009,'#a0b8ac','#657e77','opal glass');
    panel(start+.015,start+.528,1.255,1.275,viewerZ+.012,'#b3c6b0','#87998c','glass reflection');
    panel(start+.03,start+.49,.865,.873,viewerZ+.015,'#667f74','#9bb1a0','viewer clip');
  }
  panel(2.26,2.343,.788,.802,viewerZ+.015,'#304e48','#3a514a','viewer controls');
  panel(2.312,2.331,.791,.8,viewerZ+.018,'#80a483','#42635b','standby light');

  // The scrub sink and its pipework are visible on a right turn.
  const basinL=1.86, basinR=2.77, basinBack=back+.09, basinFront=back+.48, basinY=.115;
  casework(basinL,basinR,basinY-.16,basinY-.017,basinBack,basinFront,
    ['#64796c','#394a46','#b6bead'],'basin metal');
  panel(basinL,basinR,basinY+.012,basinY+.108,basinBack+.009,'#8eaa95','#556d62','enamel trim');
  for (const [lo,hi,z0,z1] of [
    [basinL,basinR,basinBack,basinBack+.054],
    [basinL,basinR,basinFront-.039,basinFront],
    [basinL,basinL+.041,basinBack+.052,basinFront-.034],
    [basinR-.041,basinR,basinBack+.052,basinFront-.034],
  ]) flat(lo,hi,z0,z1,basinY,'#b1bdac','#788e81','basin metal');
  flat(basinL+.06,basinR-.06,basinBack+.074,basinFront-.059,basinY-.014,
    '#526f65','#334f47','basin metal');
  panel(basinL+.009,basinR-.009,basinY-.025,basinY-.015,basinFront+.002,
    '#a8b8a9','#546c63','basin metal');
  for (const tapX of [2.12,2.48]) {
    const spoutBack=basinBack+.063;
    casework(tapX-.012,tapX+.012,basinY+.005,basinY+.216,spoutBack-.011,spoutBack+.011,
      ['#a6bcaa','#677d71','#dae4cc'],'tap metal');
    casework(tapX-.012,tapX+.012,basinY+.192,basinY+.216,spoutBack,spoutBack+.128,
      ['#abbfaf','#52695f','#c9d4c1'],'tap metal');
    casework(tapX-.012,tapX+.012,basinY+.16,basinY+.214,spoutBack+.109,spoutBack+.131,
      ['#97ab9d','#597166','#c6d1bf'],'tap metal');
  }
  casework(2.29,2.326,floor+.38,basinY-.144,basinBack+.13,basinBack+.166,
    ['#5f7368','#3e5750','#7d9083'],'basin pipe metal');

  // A wall cabinet, pleated curtain and instruments flank the central sightline.
  const cabinet=-1.42, cabinetZ=back+.19;
  casework(cabinet-.37,cabinet+.37,.49,1.23,back+.025,cabinetZ,
    ['#4c5d52','#293c37','#758479'],'cabinet enamel');
  panel(cabinet-.326,cabinet+.326,.552,1.167,cabinetZ+.004,'#202e2d','#3b4c44','cabinet glass');
  for (const y of [.72,.928]) {
    panel(cabinet-.305,cabinet+.307,y,y+.014,cabinetZ+.007,'#526259','#2f3a30','cabinet shelf');
    for (let i=0;i<3;i++) {
      const x=cabinet-.235+i*.16+(y>.9?.04:0);
      panel(x,x+.047,y+.019,y+.088,cabinetZ+.009,'#4c5d52','#31403a','glass jar');
      panel(x-.004,x+.05,y+.088,y+.10,cabinetZ+.010,'#56614c','#46574e','jar cap');
    }
  }
  panel(cabinet-.012,cabinet+.012,.553,1.168,cabinetZ+.013,'#738473','#3b5148','cabinet divider');
  panel(cabinet+.024,cabinet+.043,.827,.94,cabinetZ+.018,'#86987d','#6a7b6c','cabinet handle');
  const curtain=-2.17, screenZ=-2.18;
  panel(curtain-.70,curtain+.17,1.57,1.62,screenZ,'#425257','#293638','curtain track');
  for(let pleat=0;pleat<15;pleat++){
    const left=curtain-.68+pleat*.055, ridge=left+.017, deep=screenZ-.026, crest=screenZ+.034;
    face([[left,-.60,deep],[ridge,-.602,crest],[ridge,1.563,crest],[left,1.563,deep]],
      [-.88,0,.47],'#abb2a0','#68756b','privacy curtain');
    face([[ridge,-.602,crest],[left+.055,-.60,deep],[left+.055,1.563,deep],[ridge,1.563,crest]],
      [.85,0,.53],'#3c5558','#526869','privacy curtain');
    // A sewn hem catches the lamp just above the floor, following each pleat.
    face([[left,-.594,deep],[ridge,-.596,crest],[ridge,-.571,crest],[left,-.569,deep]],
      [-.88,0,.47],'#6f8885','#536566','privacy curtain');
  }
  const trolley=1.13, cartZ=-1.83;
  for(const leg of [trolley-.265,trolley+.265]){
    panel(leg-.018,leg+.018,floor+.08,.145,cartZ,'#546361','#304244','trolley leg');
    panel(leg-.046,leg+.046,floor+.013,floor+.095,cartZ+.03,'#101b20','#253436','trolley wheel');
  }
  // Keep the hanging saline bag in view alongside the monitor.
  const stand = 1.55, standZ = -1.96;
  casework(stand-.010,stand+.010,floor+.060,.714,standZ-.013,standZ,
    ['#829991','#4b635c','#7b9687'],'stand metal');
  casework(stand-.154,stand+.085,.706,.728,standZ-.014,standZ+.005,
    ['#7d9084','#384a45','#829688'],'stand metal');
  casework(stand+.038,stand+.121,.456,.664,standZ-.039,standZ+.014,
    ['#7e9687','#506e62','#9ca897'],'saline bag');
  panel(stand+.077,stand+.083,.659,.715,standZ+.015,'#a4b2a4','#6b8175','stand metal');
  panel(stand+.044,stand+.115,.466,.529,standZ+.016,'#628b83','#8da795','wired glass');
  panel(stand+.049,stand+.111,.526,.558,standZ+.017,'#d4d8bd','#9caba0','saline label');
  panel(stand+.044,stand+.115,.643,.650,standZ+.016,'#c4c7a9','#859e8f','enamel trim');
  panel(stand+.077,stand+.083,.249,.458,standZ+.015,'#9ba98e','#586d60','saline line');
  face([[stand+.077,.250,standZ+.016],[stand+.083,.250,standZ+.016],
         [stand+.130,.127,standZ+.017],[stand+.124,.127,standZ+.017]],
    [0,0,1],'#9ba98e','#586d60','saline line');
  casework(stand-.14,stand+.14,floor+.039,floor+.060,standZ-.015,standZ+.018,
    ['#546461','#36463e','#65736b'],'stand metal');
  casework(stand-.015,stand+.015,floor+.039,floor+.064,standZ-.121,standZ+.123,
    ['#546461','#36463e','#65736b'],'stand metal');
  for (const [x,z] of [[stand-.118,standZ],[stand+.118,standZ],[stand,standZ+.105]])
    casework(x-.018,x+.018,floor+.006,floor+.041,z-.012,z+.015,
      ['#232a28','#1e2826','#374845'],'stand caster');
  for(const y of [floor+.22,-.105,.145]){
    flat(trolley-.306,trolley+.306,cartZ-.39,cartZ+.036,y,'#526457','#344746','trolley tray');
    panel(trolley-.306,trolley+.306,y-.033,y,cartZ+.037,'#182629','#485552','tray lip');
    panel(trolley-.294,trolley+.294,y-.009,y-.002,cartZ+.038,'#a7ab8c','#647b6e','tray edge');
  }
  // The monitor has a recessed glass face and a deep painted-steel shell.
  for (const sign of [-1,1]) {
    const x=trolley+sign*.255, rear=cartZ-.237, front=cartZ-.016;
    face([[x,.152,rear],[x,.152,front],[x,.565,front],[x,.565,rear]],
      [sign,0,0],'#273331','#51645a','monitor case');
  }
  panel(trolley-.255,trolley+.255,.152,.565,cartZ-.015,'#839089','#4d635d','monitor enamel');
  panel(trolley-.222,trolley+.222,.210,.524,cartZ-.007,'#75877a','#223331','monitor bezel');
  flat(trolley-.255,trolley+.255,cartZ-.237,cartZ-.015,.565,'#3c4845','#4b5b54','monitor case');
  panel(trolley-.213,trolley+.213,.219,.517,cartZ,'#183131','#294844','monitor glass');
  face([[trolley-.155,.492,cartZ+.005],[trolley+.197,.492,cartZ+.005],[trolley+.197,.443,cartZ+.005],
    [trolley-.167,.472,cartZ+.005]],[0,0,1],'#263633','#354740','monitor glass');
  for (let i=-3; i<=3; i++) {
    const line=trolley+i*.044;
    panel(line,line+.001,.269,.444,cartZ+.006,'#2d443a','#314941','monitor grid');
  }
  for (let i=0; i<4; i++) {
    const line=.282+i*.045;
    panel(trolley-.176,trolley+.173,line,line+.001,cartZ+.007,'#304940','#2b4138','monitor grid');
  }
  // A powered, flat display belongs to the room. It does not report the game's simulated body signals.
  panel(trolley-.178,trolley+.171,.348,.353,cartZ+.008,'#638b74','#456556','monitor trace');
  panel(trolley+.142,trolley+.153,.348,.353,cartZ+.009,'#a6c9a8','#708f75','monitor trace');
  panel(trolley+.159,trolley+.177,.178,.19,cartZ+.005,'#a47146','#a47146','standby light');
  for (let i=0;i<4;i++) {
    const x=trolley-.167+i*.049;
    panel(x,x+.022,.173,.193,cartZ+.002,'#303d3a','#172625','monitor controls');
    panel(x+.003,x+.019,.191,.198,cartZ+.004,'#a8b6a8','#6f8075','monitor highlight');
  }

  // An angled two-level instrument stand catches the lamp at the edge of the view.
  const trayLeft=-1.40, trayRight=-.86, trayBack=-1.50, trayFront=-1.11, trayY=-.15;
  for (const [tx,tz] of [[trayLeft+.048,trayBack+.035],[trayRight-.048,trayBack+.035],
                          [trayLeft+.048,trayFront-.035],[trayRight-.048,trayFront-.035]]) {
    casework(tx-.010,tx+.010,floor+.045,trayY,tz-.012,tz+.012,['#8a9e94','#43554f','#98a697'],'tray leg metal');
    panel(tx-.027,tx+.027,floor+.014,floor+.061,tz+.018,'#111819','#344544','tray caster');
  }
  for (const level of [trayY-.38,trayY]) {
    casework(trayLeft,trayRight,level-.027,level,trayBack,trayFront,['#537166','#253e36','#94a598'],'steel tray edge');
    panel(trayLeft+.004,trayRight-.004,level-.009,level-.003,trayFront+.002,'#c0c4af','#7b9586','tray edge');
  }
  casework(trayLeft+.095,trayRight-.123,trayY+.003,trayY+.032,trayBack+.047,trayFront-.068,
    ['#617d70','#4b6b5c','#b6c4a9'],'instrument pan');
  flat(trayLeft+.128,trayRight-.151,trayBack+.062,trayFront-.085,trayY+.033,'#596e5f','#9ba89a','pan inset');

  // The folded linen and small tools cast their own edges across the top shelf.
  const linenLeft=trayLeft+.035, linenRight=trayLeft+.145;
  casework(linenLeft,linenRight,trayY+.004,trayY+.024,trayBack+.024,trayFront-.018,
    ['#93957e','#555b49','#a9a58a'],'folded cloth');
  const instrumentY=trayY+.044;
  const instrument = (outline,tone,edge) =>
    face(outline.map(([dx,dz])=>[trayLeft+dx,instrumentY,trayBack+dz]),[0,1,0],tone,edge,'tool metal');
  instrument([[.195,.125],[.322,.133],[.336,.146],[.197,.146]],'#b1b8aa','#61766b');
  instrument([[.320,.133],[.376,.138],[.357,.151],[.332,.151]],'#d4d6bc','#8d9d90');
  // Ring-handled forceps rest open beside the scalpel.
  for(const side of [-1,1]) {
    const ringX=.251+side*.026, ringZ=.230;
    const ringPoint = (step,radius) => [ringX+radius*Math.cos(step*Math.PI/6),ringZ+radius*Math.sin(step*Math.PI/6)];
    for(let i=0;i<12;i++) {
      instrument([ringPoint(i,.023),ringPoint(i+1,.023),ringPoint(i+1,.015),ringPoint(i,.015)],
        i<6?'#c0cbbd':'#87978d','#647970');
    }
    instrument([[ringX-.005,.217],[ringX+.006,.218],[.306-side*.017,.287],[.297-side*.014,.286]],
      '#b2bcaf','#788f81');
  }
  // A shallow enamel basin and rolled towels are visible on the lower shelf.
  const bowlX=trayLeft+.16, bowlZ=trayFront-.085, shelf=trayY-.38;
  const basin=(width,length,y)=>Array.from({length:20},(_,i)=>{
    const a=i*Math.PI/10;
    return [bowlX+width*Math.cos(a),y,bowlZ+length*Math.sin(a)];
  });
  const bowlFoot=basin(.083,.049,shelf+.006), bowlRim=basin(.105,.067,shelf+.054);
  for(let i=0;i<bowlRim.length;i++){
    const j=(i+1)%bowlRim.length, a=(i+.5)*Math.PI/10;
    face([bowlFoot[i],bowlFoot[j],bowlRim[j],bowlRim[i]], [Math.cos(a),.13,Math.sin(a)],
      '#b4baac','#757c71','basin enamel');
  }
  face([...bowlRim],[0,1,0],'#c7cbbc','#89948b','basin enamel');
  face(basin(.094,.056,shelf+.055),[0,1,0],'#687a70','#919d91','basin enamel');
  casework(trayRight-.21,trayRight-.042,shelf+.008,shelf+.053,trayBack+.04,trayFront-.043,
    ['#ada78b','#656856','#979580'],'folded cloth');

  // The jointed examination light has deep glass, a brushed rim and separate reflectors.
  const lamp = [-1.04,.73,-1.44];
  const disk=(radius, depth, tone, shade, detail, cx=lamp[0], cy=lamp[1])=>{
    const points=[];
    for(let i=0;i<24;i++){
      const a=2*Math.PI*i/24;
      points.push([cx+radius*Math.cos(a),cy+radius*.67*Math.sin(a),depth-radius*.54*Math.sin(a)]);
    }
    face(points,[0,.63,.78],tone,shade,detail);
  };
  // The head hangs from a counterbalanced arm. Keep its links and section joints
  // visible against the dark curtain so it reads as part of the room.
  function lampRod(a,b,radius,tones) {
    const direction=b.map((value,i)=>value-a[i]);
    const length=Math.hypot(...direction);
    const edge=Math.hypot(direction[0],direction[1]);
    const u=edge>1e-6 ? [-direction[1]/edge,direction[0]/edge,0] : [1,0,0];
    const v=[-direction[2]*u[1]/length,direction[2]*u[0]/length,edge/length];
    const radial=step=>{
      const angle=step*Math.PI/5;
      return u.map((value,i)=>value*Math.cos(angle)+v[i]*Math.sin(angle));
    };
    for(let step=0;step<10;step++){
      const n0=radial(step),n1=radial(step+1),normal=radial(step+.5);
      const point=(origin,n)=>origin.map((value,i)=>value+radius*n[i]);
      face([point(a,n0),point(a,n1),point(b,n1),point(b,n0)],normal,tones[0],tones[1],'lamp support metal');
    }
  }
  const ceilingMount=[-1.82,ceiling-.015,-1.75];
  const wallPivot=[-1.60,1.14,-1.75];
  const elbowPivot=[-.81,1.01,-1.60];
  const headPivot=[-1.065,.83,-1.58];
  lampRod(ceilingMount,wallPivot,.042,['#a1a299','#414944']);
  lampRod(wallPivot,elbowPivot,.041,['#aca89c','#58635a']);
  lampRod(wallPivot.map((value,i)=>i===1?value-.092:value),
    elbowPivot.map((value,i)=>i===1?value-.076:value),.020,['#827e6d','#4b534c']);
  lampRod(elbowPivot,headPivot,.036,['#9b9b8d','#474541']);
  for(const [px,py,pz] of [wallPivot,elbowPivot]) {
    const metal=['#7e8275','#363f38'];
    lampRod([px,py,pz-.045],[px,py,pz+.049],.061,metal);
    panel(px-.044,px+.044,py-.023,py+.023,pz+.050,'#686d62','#929381','lamp joint');
  }
  const rim=(radius,depth,i)=>{
    const a=2*Math.PI*i/24, s=Math.sin(a);
    return [lamp[0]+radius*Math.cos(a),lamp[1]+radius*.67*s,depth-radius*.54*s];
  };
  for (let i=0;i<24;i++) {
    const theta=2*Math.PI*(i+.5)/24;
    face([rim(.256,lamp[2]-.095,i),rim(.256,lamp[2]-.095,i+1),
          rim(.273,lamp[2]-.026,i+1),rim(.273,lamp[2]-.026,i)],
      [Math.cos(theta),.78*Math.sin(theta),-.63*Math.sin(theta)],
      '#444f49','#8b8373','surgical light rim');
  }
  disk(.273,lamp[2]-.026,'#2a2a25','#6b6757','surgical light case');
  disk(.267,lamp[2]-.009,'#c9cabb','#596053','surgical light rim');
  disk(.251,lamp[2]+.002,'#a4ab9b','#5d5a48','surgical light rim');
  disk(.241,lamp[2]+.008,'#514637','#756650','surgical light rim');
  disk(.229,lamp[2]+.012,'#392c20','#665843','surgical light glass');
  for(let i=0;i<6;i++){
    const a=i*Math.PI/3, sy=Math.sin(a);
    const dx=.143*Math.cos(a),dy=.093*sy, depth=lamp[2]-.076*sy;
    disk(.056,depth+.034,'#a18759','#604c33','lamp reflector',lamp[0]+dx,lamp[1]+dy);
    disk(.044,depth+.043,'#5d492d','#d3ac72','lamp reflector',lamp[0]+dx,lamp[1]+dy);
    disk(.035,depth+.05,'#f0c792','#cbb697','lamp emitter',lamp[0]+dx,lamp[1]+dy);
    disk(.024,depth+.054,'#fff4da','#e2d1ae','lamp emitter',lamp[0]+dx-.007,lamp[1]+dy+.004);
  }
  disk(.038,lamp[2]+.061,'#363833','#c3af83','lamp grip');
  disk(.022,lamp[2]+.089,'#797867','#b3b4a0','lamp grip');
  for(const offset of [-.218,.218]){
    const bolt=lamp[0]+offset;
    disk(.013,lamp[2]+.028,'#1d2524','#454b42','lamp screw',bolt,lamp[1]+.044);
    disk(.008,lamp[2]+.031,'#aab0a0','#767964','lamp screw',bolt,lamp[1]+.044);
  }
  for(const lampZ of [-2.28,.60]){
    const underside=ceiling-.11;
    face([[-.70,underside,lampZ-.13],[.70,underside,lampZ-.13],[.70,underside,lampZ+.13],[-.70,underside,lampZ+.13]],
      [0,-1,0],'#28363b','#414a4b','fluorescent housing');
    face([[-.57,underside-.005,lampZ-.072],[.57,underside-.005,lampZ-.072],[.57,underside-.005,lampZ+.072],[-.57,underside-.005,lampZ+.072]],
      [0,-1,0],'#778780','#374d50','fluorescent diffuser');
  }
  const X=EXAM_ROOM.halfWidth, L=EXAM_ROOM.halfLength, Z=EXAM_ROOM.centreZ;
  const corners=(w,l,cut,y)=>[[-w+cut,y,Z-l],[w-cut,y,Z-l],[w,y,Z-l+cut],[w,y,Z+l-cut],[w-cut,y,Z+l],[-w+cut,y,Z+l],[-w,y,Z+l-cut],[-w,y,Z-l+cut]];
  const ring=(lo,hi,colours,label)=>{
    for(let i=0;i<lo.length;i++){
      const j=(i+1)%lo.length,nx=lo[j][2]-lo[i][2],nz=lo[i][0]-lo[j][0],len=Math.hypot(nx,nz);
      const side=nx<-.5*len?0:nz<-.5*len?1:2;
      face([lo[i],lo[j],hi[j],hi[i]],[nx/len,0,nz/len],colours[side],colours[side],label);
    }
  };
  // The pedestal meets the floor. Its recessed toe and the metal deck lip give two depth cues.
  flat(-.22,.22,Z-.55,Z+.55,floor+.001,'#121a1c','#121a1c','contact');
  const base=corners(.17,.44,.035,floor+.002),foot=corners(.17,.44,.035,floor+.085);
  ring(base,foot,['#1a2223','#20292a','#192123'],'pedestal');
  const post=corners(.15,.41,.032,floor+.086),neck=corners(.15,.41,.032,-.065);
  ring(post,neck,['#2c3535','#313a38','#232c2b'],'pedestal');
  const lower=corners(X-.015,L-.015,.073,-.067),lip=corners(X,L,.08,-.014),top=corners(X,L,.08,0);
  ring(lower,lip,['#485951','#4e5a50','#35433f'],'apron');
  ring(lip,top,['#819085','#939780','#62776b'],'rim');
  face([...lower],[0,-1,0],'#232d2c','#232d2c','underside');
  face([...top],[0,1,0],'#9aa7a8','#62777b','rim');
  // The back, seat and leg pads have independent rolled edges over the steel chassis.
  const sectionCorners=(z0,z1,w,cut,y)=>[
    [-w+cut,y,z0],[w-cut,y,z0],[w,y,z0+cut],[w,y,z1-cut],
    [w-cut,y,z1],[-w+cut,y,z1],[-w,y,z1-cut],[-w,y,z0+cut],
  ];
  const padSegments=[
    [Z-L+.047,Z-.37,'#587577','#3e575d'],
    [Z-.352,Z+.23,'#4e6b71','#345156'],
    [Z+.248,Z+L-.047,'#51696e','#365259'],
  ];
  for (const [z0,z1,light,shade] of padSegments) {
    const padBase=sectionCorners(z0,z1,X-.023,.050,.002);
    const padTop=sectionCorners(z0+.014,z1-.014,X-.040,.041,.017);
    ring(padBase,padTop,['#829082','#546a5d','#435c4e'],'pad bevel');
    face(padTop,[0,1,0],light,shade,'pad');
    for (const side of [-1,1]) {
      const seam=side*(X-.051);
      flat(seam-.0018,seam+.0018,z0+.055,z1-.055,.0175,'#728273','#485f53','pad seam');
    }
  }
  // Two short accessory rails sit beside the pad on solid brackets; they stay below the hands.
  for(const side of [-1,1]){
    const x0=side*X,x1=side*(X+.075),railIn=side*(X+.055);
    for(const z0 of [Z-.37,Z+.62]){
      const lo=Math.min(x0,x1),hi=Math.max(x0,x1);
      flat(lo,hi,z0-.022,z0+.022,-.036,'#374540','#374540','bracket');
    }
    const z0=Z-.54,z1=Z+.76;
    flat(Math.min(railIn,x1),Math.max(railIn,x1),z0,z1,-.025,'#a5b2a7','#586e65','rail');
    flat(x1-.0018,x1+.0018,z0+.01,z1-.01,-.0245,'#c0c8b8','#779388','rail');
    face([[x1,-.053,z0],[x1,-.053,z1],[x1,-.025,z1],[x1,-.025,z0]],[side,0,0],'#35463e','#56645c','rail');
    face([[railIn,-.053,z0],[railIn,-.053,z1],[railIn,-.025,z1],[railIn,-.025,z0]],[-side,0,0],'#34423c','#4a5851','rail');
  }
  return faces;
})();

function examLinear(hex) {
  const v=parseInt(hex.slice(1),16);
  return [v>>16,(v>>8)&255,v&255].map(n=>{const c=n/255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4;});
}

function examSample(eye,dir,supportY) {
  const e=[eye[0],eye[1]-supportY,eye[2]];
  let distance=Infinity, hit=null;
  for(const f of EXAM_FACES) {
    const n=f.normal,den=n[0]*dir[0]+n[1]*dir[1]+n[2]*dir[2];
    if(den>=-1e-9)continue;
    const a=f.points[0], t=((a[0]-e[0])*n[0]+(a[1]-e[1])*n[1]+(a[2]-e[2])*n[2])/den;
    if(t<=0||t>distance+.00001)continue;
    const p=e.map((v,i)=>v+t*dir[i]);
    let inside=true;
    for(let i=0;i<f.points.length;i++){
      const u=f.points[i],v=f.points[(i+1)%f.points.length];
      const ax=v[0]-u[0],ay=v[1]-u[1],az=v[2]-u[2],bx=p[0]-u[0],by=p[1]-u[1],bz=p[2]-u[2];
      if((ay*bz-az*by)*n[0]+(az*bx-ax*bz)*n[1]+(ax*by-ay*bx)*n[2]<-1e-7){inside=false;break;}
    }
    if(inside){distance=t;hit=f;}
  }
  return {colour:examLinear(hit?hit.colors[0]:'#10191c'),meets:hit?hit.name:'wall'};
}

function examBackdrop(THREE,uniforms,fixed) {
  const pos=[],col=[],surface=[],normal=[],polish=[],finish=[];
  for(const f of EXAM_FACES)for(let i=1;i<f.points.length-1;i++)for(const k of [0,i,i+1]){
    pos.push(...f.points[k]);col.push(...examLinear(f.colors[k]));normal.push(...f.normal);
    const luminous=/emitter|trace|standby|light tube/.test(f.name);
    const glazed=/tile|glass|enamel/.test(f.name);
    const steel=/rail|bezel|metal|tray edge|kick plate|light rim|cabinet handle|instrument pan/.test(f.name);
    surface.push(luminous?0:glazed?.35:steel?.21:/grout|window wire/.test(f.name)?.14:.68);
    const vinyl = f.name === 'pad' || f.name === 'pad bevel';
    const cloth = f.name === 'privacy curtain' || f.name === 'folded cloth';
    polish.push(luminous?0:glazed?.92:steel?.82:vinyl?.43:f.name==='terrazzo'?.52:.08);
    const enamel = /enamel|glazed tile/.test(f.name);
    finish.push(luminous ? 0 : vinyl ? 1 : steel ? 2 : f.name === 'terrazzo' ? 3 :
      enamel ? 6 : f.name === 'observation glass' ? 8 : glazed ? 4 : cloth ? 5 : f.name === 'plaster' ? 7 : 0);
  }
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  geometry.setAttribute('color',new THREE.Float32BufferAttribute(col,3));
  geometry.setAttribute('wear',new THREE.Float32BufferAttribute(surface,1));
  geometry.setAttribute('normal',new THREE.Float32BufferAttribute(normal,3));
  geometry.setAttribute('polish',new THREE.Float32BufferAttribute(polish,1));
  geometry.setAttribute('finish',new THREE.Float32BufferAttribute(finish,1));
  const fixedCamera=fixed?new THREE.PerspectiveCamera():null;
  if(fixed)uniforms.uExamClip={value:new THREE.Matrix4()};
  uniforms.uExamPlayer={value:new THREE.Vector4()};
  uniforms.uExamMirror={value:new THREE.Vector4()};
  const material=new THREE.ShaderMaterial({name:'Examination room (display only)',uniforms,
    vertexColors:true,depthWrite:!fixed,depthTest:true,toneMapped:false,fog:false,
    vertexShader:`uniform vec4 uRoom; attribute float wear; attribute float polish; attribute float finish;
varying vec3 examColour, roomPoint, roomNormal, roomFinish;
${fixed?'uniform mat4 uExamClip;':''}
void main(){ vec4 p=vec4(position+vec3(0.,uRoom.w,0.),1.);
  gl_Position=${fixed?'uExamClip':'projectionMatrix*viewMatrix'}*p;
  ${fixed?'gl_Position.z=gl_Position.w;':''}
  examColour=color; roomPoint=position; roomNormal=normal; roomFinish=vec3(wear,polish,finish); }`,
    fragmentShader:`varying vec3 examColour, roomPoint, roomNormal, roomFinish;
uniform vec4 uRoom, uExamPlayer, uExamMirror;
float fleck(vec3 p){
  vec3 q=fract(p*.1031); q+=dot(q,q.yzx+33.33);
  return fract((q.x+q.y)*q.z);
}
float mottled(vec3 p){
  vec3 cell=floor(p), f=fract(p), w=f*f*(3.0-2.0*f);
  float a=mix(fleck(cell),fleck(cell+vec3(1,0,0)),w.x);
  float b=mix(fleck(cell+vec3(0,1,0)),fleck(cell+vec3(1,1,0)),w.x);
  return mix(a,b,w.y);
}
float spill(vec4 strike){
  vec3 d=roomPoint+vec3(0.,uRoom.w,0.)-strike.xyz;
  float r=dot(d,d);
  float facing=.24+.76*max(0.,dot(roomNormal,-d)*inversesqrt(max(r,.0001)));
  return strike.w*facing/(1.+4.8*r+26.*r*r);
}
void main(){
  float grain=fleck(floor(roomPoint*210.0))-.5;
  vec2 plane=abs(roomNormal.y)>.6 ? roomPoint.xz :
    abs(roomNormal.x)>.65 ? roomPoint.zy : roomPoint.xy;
  vec3 surface=vec3(plane,0.);
  float wear=mottled(surface*9.)+.35*mottled(surface*29.)-.64;
  float streak=mottled(surface*vec3(51.,5.2,1.))-.5;
  float filterWidth=max(length(dFdx(roomPoint)),length(dFdy(roomPoint)));
  float detail=1.-smoothstep(.004,.018,filterWidth);
  float broadWear=mottled(surface*3.4);
  float moisture=smoothstep(.67,.93,mottled(surface*vec3(18.,2.6,1.)));
  float materialGrain=.24*grain*detail+.46*wear-.31*broadWear-.19*moisture;
  if(roomFinish.z>.5 && roomFinish.z<1.5) {
    float dimples=mottled(surface*148.)-.5;
    materialGrain=.30*wear+.60*dimples*detail-.23*broadWear;
  } else if(roomFinish.z<2.5 && roomFinish.z>1.5) {
    materialGrain=.42*streak*detail+.37*wear-.27*broadWear;
  } else if(roomFinish.z>2.5 && roomFinish.z<3.5) {
    float chip=step(.83,fleck(vec3(floor(plane*67.),0.)));
    materialGrain=.74*wear+.53*detail*(chip-.17)-.40*broadWear;
  } else if(roomFinish.z>4.5 && roomFinish.z<5.5) {
    float weave=mottled(surface*vec3(180.,36.,1.))-.5;
    materialGrain=.32*wear+.42*detail*weave-.30*broadWear;
  } else if(roomFinish.z>7.5) {
    float smudges=mottled(surface*vec3(23.,5.5,1.));
    materialGrain=.36*wear-.38*smudges-.21*broadWear;
  } else if(roomFinish.z>5.5) {
    // Damp runs break up the old paint without moving with the player's view.
    float damp=smoothstep(.43,.78,mottled(surface*vec3(17.,1.7,1.)));
    float worn=smoothstep(.53,.74,mottled(surface*12.5)+.20*damp);
    float lower=1.-smoothstep(.09,1.42,roomPoint.y);
    float paint=.45*wear+.30*grain*detail-.82*damp*lower-.50*worn;
    materialGrain=roomFinish.z<6.5 ? paint : .42*paint-.54*damp;
  }
  float dirty=clamp(1.+roomFinish.x*materialGrain,.42,1.28);
  float discharge=0.;
  if(uExamPlayer.w>0.) discharge+=spill(uExamPlayer);
  if(uExamMirror.w>0.) discharge+=spill(uExamMirror);
  vec3 lamp=vec3(-1.04,.76,-1.47)-roomPoint;
  float distance2=dot(lamp,lamp);
  vec3 direction=normalize(lamp);
  float cone=smoothstep(.72,.97,dot(direction,normalize(vec3(-.77,.65,-.64))));
  float lampBounce=max(0.,dot(roomNormal,direction))*cone/(.33+distance2);
  vec3 hall=vec3(.40,.97,-2.64)-roomPoint;
  float hallBounce=max(0.,dot(roomNormal,normalize(hall)))/(.48+2.4*dot(hall,hall));
  vec3 pilot=vec3(1.02,.134,-2.63)-roomPoint;
  float pilotBounce=1./(.36+19.*dot(pilot,pilot));
  vec3 eye=cameraPosition-vec3(0.,uRoom.w,0.)-roomPoint;
  vec3 halfVector=normalize(direction+normalize(eye));
  float gloss=pow(max(dot(roomNormal,halfVector),0.),21.)*roomFinish.y;
  vec3 reflection=gloss*max(0.,dot(roomNormal,direction))*vec3(.45,.31,.16)/(1.+2.4*distance2);
  vec3 hallHalf=normalize(normalize(hall)+normalize(eye));
  reflection+=pow(max(dot(roomNormal,hallHalf),0.),36.)*roomFinish.y*hallBounce*vec3(.030,.085,.12);
  float contactShadow=exp(-dot((roomPoint.xz-vec2(0.,-.72))*vec2(3.2,1.08),
                               (roomPoint.xz-vec2(0.,-.72))*vec2(3.2,1.08)));
  float floorShadow=(1.-smoothstep(.035,.16,abs(roomPoint.y+.83)))*contactShadow;
  float lowWall=smoothstep(-.77,-.38,roomPoint.y);
  float alcove=exp(-dot(roomPoint.xz*vec2(.65,.42),roomPoint.xz*vec2(.65,.42)));
  vec3 ambient=examColour*dirty*mix(1.,.61 + .26*lowWall + .13*alcove,roomFinish.x)*(1.-.64*floorShadow);
  // Dark grout and corners let the aged porcelain and steel carry the light.
  float nearFloor=1.-smoothstep(.0,.32,roomPoint.y+.83);
  float wallEdge=smoothstep(1.20,2.90,abs(roomPoint.x))*.48+nearFloor*.25;
  ambient*=1.-wallEdge;
  // A cool fluorescent wash rides the back wall. The restrained warm lamp
  // pool still reads as a second source, even during a short discharge.
  vec2 tubePlane=(roomPoint.xy-vec2(.52,.93))*vec2(.68,2.45);
  float wallWash=exp(-dot(tubePlane,tubePlane))*max(0.,roomNormal.z);
  ambient+=examColour*wallWash*vec3(.03,.17,.29)*(1.-wallEdge);
  float equipmentBay=smoothstep(.84,1.29,roomPoint.x)*max(0.,roomNormal.z);
  ambient*=1.-.36*equipmentBay;
  vec2 floorPool=(roomPoint.xz-vec2(-.58,-.47))*vec2(1.44,.75);
  float warmPool=exp(-dot(floorPool,floorPool))*max(0.,roomNormal.y);
  float floorGloss=(.26+.74*pow(max(dot(roomNormal,halfVector),0.),6.))*smoothstep(.18,.91,roomFinish.y);
  vec2 coolFloor=(roomPoint.xz-vec2(.86,-1.89))*vec2(1.37,.86);
  float coldPool=exp(-dot(coolFloor,coolFloor))*max(0.,roomNormal.y);
  vec3 lampPool=warmPool*floorGloss*vec3(.120,.070,.032)
    + coldPool*floorGloss*vec3(.023,.053,.072);
  // Uneven glaze carries a sliver of the surgical light across the tile and steel.
  float glazedWear=1.-smoothstep(.55,.90,mottled(surface*vec3(10.,37.,1.)));
  reflection*=.74+.26*glazedWear;
  if(roomFinish.z>7.5) {
    float reflectedTube=exp(-abs(roomPoint.y+roomPoint.x*.19-.81)*53.);
    float glassEdge=smoothstep(.48,.83,abs(roomPoint.x));
    reflection+=glassEdge*reflectedTube*vec3(.022,.055,.066)*(.54+.46*glazedWear);
    vec2 wires=mat2(.707,.707,-.707,.707)*roomPoint.xy*16.;
    vec2 range=clamp(fwidth(wires),vec2(.019),vec2(.4));
    vec2 ridge=1.-smoothstep(vec2(.021),vec2(.021)+range,abs(fract(wires)-.5));
    float wireEdge=smoothstep(.56,.79,abs(roomPoint.x))*max(ridge.x,ridge.y);
    reflection+=wireEdge*(1.-max(range.x,range.y))*vec3(.006,.013,.015);
  }
  float polished=roomFinish.y*roomFinish.y;
  float backStrip=exp(-dot((roomPoint.xy-vec2(.64,.56))*vec2(.81,4.9),
                            (roomPoint.xy-vec2(.64,.56))*vec2(.81,4.9)));
  float porcelain=polished*backStrip*max(0.,roomNormal.z)*
    smoothstep(.51,1.0,dot(roomNormal,normalize(eye)));
  vec3 reflected=(roomFinish.x+.45*roomFinish.y)*
    (lampBounce*vec3(.206,.135,.069)+hallBounce*vec3(.026,.093,.107)+
    pilotBounce*vec3(.052,.009,.0016)+min(discharge,1.12)*vec3(.17,.44,.89));
  reflected+=porcelain*vec3(.019,.041,.042);
  vec2 wallFalloff=max(vec2(0.),vec2(.75,.61)-abs(roomPoint.xy-vec2(-1.13,.35)));
  float warmWall=min(1.,4.*wallFalloff.x*wallFalloff.y);
  vec3 wallLight=warmWall*max(0.,roomNormal.z)*max(0.,roomFinish.x-.20)*vec3(.031,.016,.004);
  gl_FragColor=vec4(ambient+reflection+reflected+lampPool+wallLight,1.);
#include <colorspace_fragment>
}`});
  material.depthFunc=THREE.LessEqualDepth;
  const mesh=new THREE.Mesh(geometry,material);
  mesh.name='ns-room backdrop';mesh.frustumCulled=false;mesh.matrixAutoUpdate=false;mesh.matrixWorldAutoUpdate=false;
  mesh.renderOrder=ROOM_ORDER.backdrop;mesh.raycast=()=>{};
  mesh.userData.examinationBackdrop={faces:EXAM_FACES,uniforms};
  function setFixedView(view) {
    if(!fixed)return false;
    fixedCamera.fov=view.fovYDeg;fixedCamera.aspect=view.aspect;
    fixedCamera.position.fromArray(view.eye||[0,0,0]);fixedCamera.rotation.set(view.pitchDeg*Math.PI/180,view.yawDeg*Math.PI/180,0,'YXZ');
    fixedCamera.updateProjectionMatrix();fixedCamera.updateMatrixWorld();
    uniforms.uExamClip.value.multiplyMatrices(fixedCamera.projectionMatrix,fixedCamera.matrixWorldInverse);
    return true;
  }
  return {mesh,uniforms,setFixedView,dispose(){geometry.dispose();material.dispose();}};
}

export const ROOM = Object.freeze({
  examination: EXAM_ROOM,
  inspection: INSPECTION,
  floorY: -0.70, ceilY: 16, wallR: 260,
  centre: Object.freeze([0, -7.5]), bodyAt: Object.freeze([-0.04, -0.23, -0.53]),
  black: RAW_LOOK.on ? RAW_LOOK.room : Object.freeze([0.0008, 0.0009, 0.0011]),


  // is the gradient (brightest under you, fading with distance) at about a third of its strength (0.020, 0.040, 0.042
  // before); no tile lines, no lamps, a wall that is nearly black.

  // of blue-grey: 0.0065, 0.0105, 0.0125 before.)

  pool: Object.freeze({ colour: RAW_LOOK.on && RAW_LOOK.roomPool ? RAW_LOOK.roomPool : Object.freeze([0.0028, 0.003, 0.0034]), radiusM: 19, amb: 0.05 }),
  // Tiles use a low-contrast dark backdrop.
  tile: Object.freeze({ sizeM: 3, groutM: 0.07, dark: 0 }),
  wall: Object.freeze({ colour: Object.freeze([0.0006, 0.0007, 0.0008]), heightM: 30, lobes: 7, uneven: 0.16 }),
  lamps: Object.freeze([Object.freeze([0.3, 4.9, 3.8, 1]), Object.freeze([-5, 9.3, 1.7, 0.75]), Object.freeze([-6.2, 5.1, 1.2, 0.6])]),
  lamp: Object.freeze({ colour: Object.freeze([0, 0, 0]), core: 0.7, coreR: 0.5, disc: 0.3, discIn: 0.45, discOut: 1.25, halo: 0.07, haloR: 2.2 }),
  gloss: Object.freeze({ f0: 0.05, wall: 0.7 }),
  aura: Object.freeze({ colour: Object.freeze([0.72, 0.96, 1]), brain: Object.freeze([0.006, 0.4, 1]), mirror: Object.freeze([0.01, 0.9, 0]), body: Object.freeze([0.01, 0.9, 0]), radii: Object.freeze([7, 0.85, 0.85]) }),
  shade: Object.freeze({ brain: Object.freeze([2, 0]), brainK: 0.75, mirror: Object.freeze([0.37, 0.48]), body: Object.freeze([0.42, 0.56]) }),
  ground: Object.freeze({ radiusM: 13, keep: 0.12 }),
  // 19 November 2026 (plain look): the backdrop's light is steady (it swelled 0.3 with the beat and 0.4 with a movement).
  live: Object.freeze({ beat: 0, beatS: 0.11, active: 0, inS: 0.25, outS: 1.2 }),
  ditherLsb: 0.75,

  // An explicit abyss configuration remains available to the fixed-view renderer.
  abyss: Object.freeze({
    on: false,
    black: Object.freeze([0.0005, 0.0005, 0.0006]),
    glow: Object.freeze({ colour: Object.freeze([0.86, 0.93, 1]), brain: Object.freeze([0.008, 1.1, 0]), mirror: Object.freeze([0.0025, 1.0, 0]), body: Object.freeze([0.0025, 1.0, 0, 1.4, 2.1]) }),
    far: Object.freeze({ light: 0.003, cap: 1 })
  })
});

const f = x => (Number.isInteger(x) ? x.toFixed(1) : String(x));
const v3 = a => `vec3( ${f(a[0])}, ${f(a[1])}, ${f(a[2])} )`;
const AURA_KEYS = Object.freeze(['brain', 'mirror', 'body']);

const ROOM_EXPOSURE = 0.55;
const ROOM_COLOUR = Object.freeze({
  drape: [0.022, 0.041, 0.039], steel: [0.112, 0.124, 0.125],
  base: [0.045, 0.051, 0.052], floor: [0.051, 0.052, 0.050],
  wall: [0.071, 0.077, 0.075], ceiling: [0.073, 0.078, 0.077],
  panel: [0.215, 0.198, 0.162],
  window: [0.080, 0.132, 0.170], stone: [0.047, 0.052, 0.056]
});

const clamp01 = x => Math.min(1, Math.max(0, x));
const smooth01 = (a, b, x) => { const t = clamp01((x-a)/(b-a)); return t*t*(3-2*t); };

// Three pointed lights sit within each recessed bay. The two sides of a
// lancet follow intersecting circles whose centres lie at its spring line.
function lancetEdge(offset, height, halfWidth, spring) {
  const x = Math.abs(offset) + halfWidth;
  const y = Math.max(0, height - spring);
  return Math.max(0.66 - height, Math.sqrt(x*x + y*y) - 2*halfWidth);
}

function windowLight(offset, height, softness = 0.014) {
  const bay = offset - 3.0 * Math.floor(offset / 3.0 + 0.5);
  const flank = Math.abs(bay) - 0.61;
  const opening = Math.min(lancetEdge(bay, height, 0.29, 2.22),
                           lancetEdge(flank, height, 0.19, 1.96));
  const glass = 1 - smooth01(-softness, softness, opening);
  const bevel = 1 - smooth01(0.018, 0.095, Math.abs(opening - 0.055));
  const lead = 0.58 + 0.42 * smooth01(0.012, 0.032, Math.abs(height - 1.35));
  const glow = Math.exp(-2.8*Math.max(0,opening));
  const sky = 0.31 + 0.67*smooth01(0.66,2.70,height + 0.22*bay);
  const rebate = 1 - 0.44*(1-smooth01(0.025,0.18,Math.abs(opening)));
  return {glass: glass * lead * sky * rebate, bevel, glow};
}

/** Rays enter the enclosing box only once when the camera is inside. A free
 * camera can cross a wall or the slab. Use the forward exit face from inside. */
function boxHit(eye, dir, half) {
  let entry = -Infinity, exit = Infinity, entryFace = 0, exitFace = 0;
  for (let i = 0; i < 3; ++i) {
    if (Math.abs(dir[i]) < 1e-7) {
      if (Math.abs(eye[i]) > half[i]) return null;
      continue;
    }
    const t0 = (-half[i] - eye[i]) / dir[i], t1 = (half[i] - eye[i]) / dir[i];
    if (Math.min(t0,t1) > entry) { entry = Math.min(t0,t1); entryFace = i; }
    if (Math.max(t0,t1) < exit) { exit = Math.max(t0,t1); exitFace = i; }
  }
  if (exit < Math.max(0,entry)) return null;
  return entry > 0 ? [entry, entryFace] : [exit, exitFace];
}

function inspectionLight(eye, dir, st, o) {
  const r = o.inspection, h = Number.isFinite(st.floorY) ? st.floorY : o.floorY;
  const origin = [eye[0], eye[1]-h, eye[2]-r.centreZ];
  const box = (centreY, hx, hy, hz) => boxHit([origin[0],origin[1]-centreY,origin[2]],dir,[hx,hy,hz]);
  const room = box(r.roomHeight/2-r.tableHeight, r.roomHalfX, r.roomHeight/2, r.roomHalfZ);
  const slab = box(-r.thickness/2,r.halfWidth,r.thickness/2,r.halfLength);
  const base = box(-r.tableHeight/2,0.34,r.tableHeight/2,0.82);
  let hit = room, part = 'room';
  if (base && (!hit || base[0] < hit[0])) { hit = base; part = 'base'; }
  if (slab && (!hit || slab[0] < hit[0])) { hit = slab; part = 'slab'; }
  if (!hit) return {colour:ROOM_COLOUR.wall.map(v=>v*0.39*ROOM_EXPOSURE),meets:'wall'};
  const x = origin[0]+dir[0]*hit[0], y = origin[1]+dir[1]*hit[0], z = origin[2]+dir[2]*hit[0];
  const light = 0.51+0.56*Math.exp(-((x+0.78)**2*0.16+(z+0.18)**2*0.065));
  const lit = (mat, k, meets) => ({colour:ROOM_COLOUR[mat].map(v=>v*k*ROOM_EXPOSURE),meets});
  if (part === 'base') return lit('base',light*(hit[1]===0?0.61:0.83),'pedestal');
  if (part === 'slab') {
    const top = hit[1]===1 && y > -r.thickness/2;
    const margin = Math.min(r.halfWidth-Math.abs(x),r.halfLength-Math.abs(z));
    if (!top || margin < r.rim) return lit('steel',light*(top?0.90:0.42+0.32*Math.exp(-(((y+0.014)/0.010)**2))),'rim');
    let shade=1;
    for (const sh of (st.shade||[]).slice(1)) {
      if (!sh || !(sh[2]>0)) continue;
      shade *= 1-sh[3]*Math.exp(-((x-sh[0])**2*1.7+(z+r.centreZ-sh[1])**2*0.62)/sh[2]**2);
    }
    const edge = Math.exp(-(((margin-r.rim-0.026)/0.009)**2));
    const folds = Math.exp(-margin*5)*Math.cos(z*11+3*Math.sin(x*5));
    const sheen = windowLight(x + 0.23*z - 0.45, 1.46-0.45*z, 0.19).glass;
    return lit('drape',light*shade*(0.95+0.13*sheen-0.14*edge+0.047*folds),'drape');
  }
  if (hit[1]===1 && y<0) {
    const lightCast = windowLight(x + 0.38*z, 1.68 - 0.40*z, 0.14).glass;
    const shadow = 1-0.47*Math.exp(-(x*x*0.65+z*z*0.19));
    const pool = lit('floor',light*shadow*(0.74 + 0.24*lightCast),'floor');
    pool.colour = pool.colour.map((v,i) => v + ROOM_EXPOSURE*ROOM_COLOUR.window[i]*0.22*lightCast);
    return pool;
  }
  if (hit[1]===1) {
    const panel = Math.max(Math.abs(Math.abs(x)-1.35)-0.25, Math.abs(z)-1.22);
    return panel < 0 ? lit('panel',0.94,'panel') : lit('ceiling',0.64+0.20*Math.exp(-Math.max(0,panel)*1.3),'ceiling');
  }
  const height=y+r.tableHeight;
  const side=hit[1]===0;
  const wash=0.64+0.30*Math.exp(-((height-1.9)**2*0.26+(side?z:x)**2*0.11));
  const cove=0.72+0.28*smooth01(0.02,0.18,height);
  const w = windowLight(side ? z : x, height);
  const plinth = 0.48 + 0.52*smooth01(0.33,0.36,height);
  const wall = lit('wall',(0.43+0.48*w.glow)*wash*cove*plinth*(side?0.82:1),'wall');
  wall.colour = wall.colour.map((v,i) =>
    v + ROOM_EXPOSURE * (ROOM_COLOUR.window[i]*w.glass + ROOM_COLOUR.stone[i]*w.bevel));
  return wall;
}

/** The room's light arriving along one line of sight, in JavaScript: the same arithmetic as the shader (roomGlsl), for
 * tests and checks. eye [x, y, z] (m), dir a unit vector, st { centre: [x, z], gain, shade: [[x, z, r, depth] x 3],
 * aura: [[x, y, z, r] x 3] (brain, mirror body, your body; r 0 or a missing row: none; a row of 13 numbers carries,
 * after x, y, z, 1, the 3x3 matrix (column-major) that takes a world direction into the thing's own measure, where
 * its outline is at 1: the brain is not a ball) }.
 * Returns linear light [r, g, b] and what the line meets ('floor' | 'wall' | 'ceiling': above eye level the wall is
 * dark and the lamp plane is what shows; 'abyss' with ROOM.abyss.on: nothing). Pure. No pixel footprint: the grout is
 * drawn at full sharpness here (footM = 0) unless a footprint in metres is given. */
export function roomLight(eye, dir, st = {}, o = ROOM, footM = 0) {
  if (o===ROOM) return examSample(eye,dir,Number.isFinite(st.floorY)?st.floorY:EXAM_ROOM.supportY);
  const C = st.centre || o.centre, gain = Number.isFinite(st.gain) ? st.gain : 1, shade = st.shade || [], aura = st.aura || [];
  if (isAbyss(o)) {
    const K = o.abyss.black, col = [K[0], K[1], K[2]];
    auraInto(col, eye, dir, aura, o.abyss.glow, gain);
    farInto(col, eye, dir, aura[0], st.size ? st.size[0] : undefined, o.abyss, gain);
    return { colour: col, meets: 'abyss' };
  }
  if (o.inspection) return inspectionLight(eye,dir,st,o);
  const ocx = eye[0] - C[0], ocz = eye[2] - C[1], dx = dir[0], dy = dir[1], dz = dir[2];
  const a = dx * dx + dz * dz, b = ocx * dx + ocz * dz, c = ocx * ocx + ocz * ocz - o.wallR * o.wallR;
  const tW = a > 1e-7 ? (-b + Math.sqrt(Math.max(b * b - a * c, 0))) / a : 1e7;
  const tF = dy < -1e-5 ? (o.floorY - eye[1]) / dy : 1e8;
  const col = [o.black[0], o.black[1], o.black[2]];
  const add = (k, s) => { col[0] += k[0] * s; col[1] += k[1] * s; col[2] += k[2] * s; };
  const smooth = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
  const lamps = (qx, qz) => {
    let l = 0;
    const P = o.lamp;
    for (const L of o.lamps) {
      const d = Math.hypot(qx - L[0], qz - L[1]) / L[2];
      l += L[3] * (P.core * Math.exp(-(d * d) / (P.coreR * P.coreR)) + P.disc * (1 - smooth(P.discIn, P.discOut, d)) + P.halo * Math.exp(-(d * d) / (P.haloR * P.haloR)));
    }
    return l;
  };
  const wall = (h, ang) => gain * Math.exp(-Math.max(h, 0) / o.wall.heightM) * (1 - o.wall.uneven * (0.5 + 0.5 * Math.sin(ang * o.wall.lobes + 2.4 * Math.sin(ang * 3))));
  let meets;
  if (tF < tW) {
    meets = 'floor';
    const px = ocx + dx * tF, pz = ocz + dz * tF;
    let sh = 1;
    for (const s of shade) { if (!s) continue; const qx = px + C[0] - s[0], qz = pz + C[1] - s[1]; sh *= 1 - s[3] * Math.exp(-(qx * qx + qz * qz) / (s[2] * s[2])); }
    const T = o.tile.sizeM, G = o.tile.groutM;
    const dist = u => (0.5 - Math.abs(u / T - Math.floor(u / T) - 0.5)) * T;
    const cov = u => { const w = Math.max(footM, 1e-4); return Math.min(1, Math.max(0, (0.5 * G - dist(u)) / w + 0.5)) * Math.min(1, G / w); };
    let line = Math.max(cov(px), cov(pz));
    line += (2 * G / T - line) * smooth(0.25 * T, 0.7 * T, footM);
    // S23: no ground lines under a body (aura rows 1 and 2: the mirror body and your body)
    // (none for a thing the view point is in or at, i.e. your own body seen from your eyes; the halo has the same rule)
    if (o.ground) for (let i = 1; i < 3; i++) { const A = aura[i]; if (!A || !(A[3] > 0)) continue; const qx = px + C[0] - A[0], qz = pz + C[1] - A[2], away = smooth(1.0, 1.8, Math.hypot(A[0] - eye[0], A[1] - eye[1], A[2] - eye[2]) / A[3]); line *= 1 - away * (1 - o.ground.keep) * Math.exp(-(qx * qx + qz * qz) / (o.ground.radiusM * o.ground.radiusM)); }
    const pool = (o.pool.amb + (1 - o.pool.amb) * Math.exp(-(px * px + pz * pz) / (o.pool.radiusM * o.pool.radiusM))) * gain * sh;
    add(o.pool.colour, pool * (1 - o.tile.dark * line));
    const fres = o.gloss.f0 + (1 - o.gloss.f0) * Math.pow(1 + Math.max(-1, Math.min(0, dy)), 5);
    add(o.wall.colour, fres * o.gloss.wall * wall((tW - tF) * -dy, Math.atan2(ocz + dz * tW, ocx + dx * tW)));
  } else {
    meets = dy > 0 ? 'ceiling' : 'wall';
    add(o.wall.colour, wall(eye[1] + dy * tW - o.floorY, Math.atan2(ocz + dz * tW, ocx + dx * tW)));
    if (dy > 1e-4) { const tC = (o.ceilY - eye[1]) / dy; add(o.lamp.colour, gain * lamps(ocx + dx * tC, ocz + dz * tC)); }
  }
  // the lit air round the three things: brightest along a line that passes through a thing's middle
  auraInto(col, eye, dir, aura, o.aura, gain);
  return { colour: col, meets };
}
/** Whether a room rule draws the abyss (ROOM.abyss.on) instead of the room. Pure. */
export function isAbyss(o = ROOM) { return Boolean(o && o.abyss && o.abyss.on && o.abyss.glow && o.abyss.black); }
/** The abyss's black as a display colour (0xRRGGBB, sRGB), for the clear colour under the backdrop; null when the room
 * is drawn (the caller keeps its own). Pure. */
export function roomClearHex(o = ROOM) {
  if (!isAbyss(o)) return null;
  const c = o.abyss.black.map(v => Math.min(255, Math.max(0, Math.round(srgbOf(v) * 255))));
  return (c[0] << 16) | (c[1] << 8) | c[2];
}
/** How near the view point may come to a thing before its lit air goes: [from, full] in the thing's own size (none
 * with the view point nearer its middle than `from`, all of it from `full` on): a rule row's 4th and 5th numbers, or
 * the halo's own 0.7 and 1.6. Pure. */
const AURA_NEAR = Object.freeze([0.7, 1.6]);
const auraNear = rule => (rule.length >= 5 && rule[4] > rule[3] ? [rule[3], rule[4]] : AURA_NEAR);
/** Adds to col (linear) the lit air round the three things along one line of sight, by `rules` (ROOM.aura or
 * ROOM.abyss.glow: colour, brain, mirror, body). The same arithmetic as the shader's rows. Pure but for col. */
function auraInto(col, eye, dir, aura, rules, gain) {
  const smooth = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
  const dx = dir[0], dy = dir[1], dz = dir[2], k = rules.colour;
  for (let i = 0; i < 3; i++) {
    const A = aura[i], rule = rules[AURA_KEYS[i]];
    if (!A || !(A[3] > 0) || !rule) continue;
    // into the thing's own measure, where its outline is at 1: a ball of radius r, or the 3x3 matrix given after it
    const N = A.length >= 13 ? A : null, r = A[3], wx = A[0] - eye[0], wy = A[1] - eye[1], wz = A[2] - eye[2];
    const tr = (x, y, z) => (N ? [N[4] * x + N[7] * y + N[10] * z, N[5] * x + N[8] * y + N[11] * z, N[6] * x + N[9] * y + N[12] * z] : [x / r, y / r, z / r]);
    const e = tr(wx, wy, wz), d = tr(dx, dy, dz), ed = e[0] * d[0] + e[1] * d[1] + e[2] * d[2], dd = Math.max(d[0] * d[0] + d[1] * d[1] + d[2] * d[2], 1e-9), ee = e[0] * e[0] + e[1] * e[1] + e[2] * e[2];
    const t = Math.max(ed / dd, 0), qx = e[0] - d[0] * t, qy = e[1] - d[1] * t, qz = e[2] - d[2] * t;
    // none from inside the thing, and none on a line that looks away from it (the room stays black there)
    const over = Math.max(Math.sqrt(qx * qx + qy * qy + qz * qz) - rule[2], 0), near = auraNear(rule);
    const s = gain * rule[0] * smooth(near[0], near[1], Math.sqrt(ee)) * smooth(0, 0.3, ed / Math.sqrt(Math.max(ee * dd, 1e-18))) * Math.exp(-(over * over) / (rule[1] * rule[1]));
    col[0] += k[0] * s; col[1] += k[1] * s; col[2] += k[2] * s;
  }
  return col;
}
/** A thing's size (its radius, m) for the abyss's wide light, from its row A ([x, y, z, r], or 13 numbers with the 3x3
 * matrix into its own measure after x, y, z, 1: then its largest half size, 1 / the shortest row of the matrix) unless
 * `given` (> 0) says it. 0: none. Pure. */
export function roomThingSize(A, given) {
  if (given > 0) return given;
  if (!A || !(A[3] > 0)) return 0;
  if (A.length < 13) return A[3];
  const row = i => Math.hypot(A[4 + i], A[7 + i], A[10 + i]), least = Math.min(row(0), row(1), row(2));
  return least > 0 ? 1 / least : 0;
}
/** Adds to col (linear) the abyss's wide light round the brain (ROOM.abyss.far) along one line of sight: A the brain's
 * row, size its radius (roomThingSize). The same arithmetic as the shader. Pure but for col. */
function farInto(col, eye, dir, A, size, abyss, gain) {
  if (!A || !(A[3] > 0)) return col; // no brain given: none (the shader's step on its row)
  const F = abyss.far, R = roomThingSize(A, size);
  if (!F || !(F.light > 0) || !(R > 0)) return col;
  const wx = A[0] - eye[0], wy = A[1] - eye[1], wz = A[2] - eye[2], D = Math.max(Math.hypot(wx, wy, wz), 1e-4);
  const s = gain * F.light * Math.min(R / D, F.cap) * (0.5 + 0.5 * (dir[0] * wx + dir[1] * wy + dir[2] * wz) / D), k = abyss.glow.colour;
  col[0] += k[0] * s; col[1] += k[1] * s; col[2] += k[2] * s;
  return col;
}

/** Linear light -> the display's sRGB value 0..1 (for checks of how bright the room is on screen). Pure. */
export function srgbOf(x) { const v = Math.min(1, Math.max(0, x)); return v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055; }

/** The rows of the lit air round the three things (the shader's side of auraInto), by `rules` (ROOM.aura or
 * ROOM.abyss.glow); they add to `float au`. */
const auraRowsGlsl = rules => AURA_KEYS.map((key, i) => `	{ vec4 A = uRoomAura[ ${i} ]; vec3 e = uRoomAuraN[ ${i} ] * ( A.xyz - eye ), d = uRoomAuraN[ ${i} ] * dir; float ed = dot( e, d ), dd = max( dot( d, d ), 1e-9 ), ee = dot( e, e ); vec3 q = e - d * max( ed / dd, 0.0 ); float over = max( length( q ) - ${f(rules[key][2])}, 0.0 );
		au += ${f(rules[key][0])} * step( 0.5, A.w ) * smoothstep( ${f(auraNear(rules[key])[0])}, ${f(auraNear(rules[key])[1])}, sqrt( ee ) ) * smoothstep( 0.0, 0.3, ed * inversesqrt( max( ee * dd, 1e-18 ) ) ) * exp( - over * over / ${f(rules[key][1] * rules[key][1])} ); }`).join('\n');






// One opaque background triangle draws the shell, the steel slab and its drape.
// No extra scene lights, shadow maps, textures, geometry passes or picking surfaces.
function inspectionGlsl(r) {
  const c = Object.fromEntries(Object.entries(ROOM_COLOUR).map(([name,colour])=>[name,v3(colour.map(v=>v*ROOM_EXPOSURE))]));
  return `uniform vec4 uRoom;
uniform vec4 uRoomShade[3];
float lancetEdge(float offset, float height, float halfWidth, float spring) {
  vec2 arch = vec2(abs(offset) + halfWidth, max(0.0, height-spring));
  return max(0.66-height, length(arch)-2.0*halfWidth);
}
vec3 windowLight(float offset, float height, float softness) {
  float bay = offset - 3.0*floor(offset/3.0+0.5);
  float opening = min(lancetEdge(bay,height,0.29,2.22), lancetEdge(abs(bay)-0.61,height,0.19,1.96));
  float glass = 1.0 - smoothstep(-softness,softness,opening);
  float bevel = 1.0 - smoothstep(0.018,0.095,abs(opening-0.055));
  float lead = 0.58 + 0.42*smoothstep(0.012,0.032,abs(height-1.35));
  float glow=exp(-2.8*max(0.0,opening));
  float sky=0.31+0.67*smoothstep(0.66,2.70,height+0.22*bay);
  float rebate=1.0-0.44*(1.0-smoothstep(0.025,0.18,abs(opening)));
  return vec3(glass*lead*sky*rebate,bevel,glow);
}
vec2 inspectionBox(vec3 e, vec3 d, vec3 b) {
  vec3 signD = vec3(d.x<0.0?-1.0:1.0,d.y<0.0?-1.0:1.0,d.z<0.0?-1.0:1.0);
  vec3 inv = signD / max(abs(d),vec3(0.0000001));
  vec3 t = -e*inv, width = b*abs(inv);
  vec3 nearT = t-width, farT = t+width;
  float enter = max(max(nearT.x,nearT.y),nearT.z);
  float leave = min(min(farT.x,farT.y),farT.z);
  if (leave < max(0.0,enter)) return vec2(1e8,-1.0);
  float distanceM = enter>0.0?enter:leave;
  vec3 axis = enter>0.0?nearT:farT;
  return vec2(distanceM,distanceM==axis.x?0.0:(distanceM==axis.y?1.0:2.0));
}
vec3 nsRoom(vec3 eye, vec3 dir) {
  vec3 e = eye-vec3(0.0,uRoom.w,${f(r.centreZ)});
  vec2 shell = inspectionBox(e-vec3(0.0,${f(r.roomHeight/2-r.tableHeight)},0.0),dir,vec3(${f(r.roomHalfX)},${f(r.roomHeight/2)},${f(r.roomHalfZ)}));
  vec2 slab = inspectionBox(e+vec3(0.0,${f(r.thickness/2)},0.0),dir,vec3(${f(r.halfWidth)},${f(r.thickness/2)},${f(r.halfLength)}));
  vec2 base = inspectionBox(e+vec3(0.0,${f(r.tableHeight/2)},0.0),dir,vec3(0.34,${f(r.tableHeight/2)},0.82));
  float dist = min(slab.x,min(base.x,shell.x));
  if(dist>=1e8) return ${c.wall}*0.39;
  vec3 p = e+dir*dist;
  vec2 k = p.xz+vec2(0.78,0.18);
  float light = 0.51+0.56*exp(-dot(k*k,vec2(0.16,0.065)));
  if (dist==slab.x) {
    float margin = min(${f(r.halfWidth)}-abs(p.x),${f(r.halfLength)}-abs(p.z));
    bool top = slab.y==1.0 && p.y > ${f(-r.thickness/2)};
    float roll = (p.y+0.014)/0.010;
    if (!top || margin<${f(r.rim)}) return ${c.steel}*light*(top?0.90:(0.42+0.32*exp(-roll*roll)));
    float shade=1.0;
    for (int i=1;i<3;i++) {
      vec4 s=uRoomShade[i];
      vec2 q=vec2(p.x,p.z+${f(r.centreZ)})-s.xy;
      shade*=1.0-s.w*exp(-dot(q*q,vec2(1.7,0.62))/max(0.0001,s.z*s.z));
    }
    float hem=(margin-${f(r.rim+0.026)})/0.009;
    float folds=exp(-margin*5.0)*cos(p.z*11.0+3.0*sin(p.x*5.0));
    float sheen=windowLight(p.x+0.23*p.z-0.45,1.46-0.45*p.z,0.19).x;
    return ${c.drape}*light*shade*(0.95+0.13*sheen-0.14*exp(-hem*hem)+0.047*folds);
  }
  if (dist==base.x) return ${c.base}*light*(base.y==0.0?0.61:0.83);
  if (shell.y==1.0 && p.y<0.0) {
    float lightCast=windowLight(p.x+0.38*p.z,1.68-0.40*p.z,0.14).x;
    float shadow=1.0-0.47*exp(-dot(p.xz*p.xz,vec2(0.65,0.19)));
    return ${c.floor}*light*shadow*(0.74+0.24*lightCast)+${c.window}*0.22*lightCast;
  }
  if (shell.y==1.0) {
    float panel=max(abs(abs(p.x)-1.35)-0.25,abs(p.z)-1.22);
    return panel<0.0 ? ${c.panel}*0.94 : ${c.ceiling}*(0.64+0.20*exp(-max(0.0,panel)*1.3));
  }
  float height=p.y+${f(r.tableHeight)};
  vec2 lamp=vec2(height-1.9,shell.y==0.0?p.z:p.x);
  float wash=0.64+0.30*exp(-dot(lamp*lamp,vec2(0.26,0.11)));
  float cove=0.72+0.28*smoothstep(0.02,0.18,height);
  vec3 window=windowLight(shell.y==0.0?p.z:p.x,height,0.014);
  float plinth=0.48+0.52*smoothstep(0.33,0.36,height);
  return ${c.wall}*(0.43+0.48*window.z)*wash*cove*plinth*(shell.y==0.0?0.82:1.0) + ${c.window}*window.x + ${c.stone}*window.y;
}`;
}
export function roomGlsl(o = ROOM) {
  if (isAbyss(o)) {
    const F = o.abyss.far, far = F && F.light > 0;
    return `uniform vec4 uRoom;
uniform vec4 uRoomAura[ 3 ];
uniform mat3 uRoomAuraN[ 3 ];
uniform vec3 uRoomSize;
vec3 nsRoom( vec3 eye, vec3 dir ) {
	float au = 0.0;
${auraRowsGlsl(o.abyss.glow)}${far ? `
	{ // the wide light round the brain: its size in the view x ( 1 + cos ) / 2 of the angle to it
		vec3 w = uRoomAura[ 0 ].xyz - eye; float D = max( length( w ), 1e-4 );
		au += ${f(F.light)} * step( 0.5, uRoomAura[ 0 ].w ) * min( uRoomSize.x / D, ${f(F.cap)} ) * ( 0.5 + 0.5 * dot( dir, w ) / D ); }` : ''}
	return ${v3(o.abyss.black)} + ${v3(o.abyss.glow.colour)} * ( uRoom.z * au );
}`;
  }
  if (o.inspection) return inspectionGlsl(o.inspection);
  const P = o.lamp;
  const lampRows = o.lamps.map(L => `	{ float d = length( q - vec2( ${f(L[0])}, ${f(L[1])} ) ) / ${f(L[2])}; float d2 = d * d;
		l += ${f(L[3])} * ( ${f(P.core)} * exp( - d2 / ${f(P.coreR * P.coreR)} ) + ${f(P.disc)} * ( 1.0 - smoothstep( ${f(P.discIn)}, ${f(P.discOut)}, d ) ) + ${f(P.halo)} * exp( - d2 / ${f(P.haloR * P.haloR)} ) ); }`).join('\n');
  const auraRows = auraRowsGlsl(o.aura);
  return `uniform vec4 uRoom;
uniform vec4 uRoomShade[ 3 ];
uniform vec4 uRoomAura[ 3 ];
uniform mat3 uRoomAuraN[ 3 ];
float nsRoomLamps( vec2 q ) {
	float l = 0.0;
${lampRows}
	return l;
}
float nsRoomWall( float h, float ang, float gain ) {
	return gain * exp( - max( h, 0.0 ) / ${f(o.wall.heightM)} ) * ( 1.0 - ${f(o.wall.uneven)} * ( 0.5 + 0.5 * sin( ang * ${f(o.wall.lobes)} + 2.4 * sin( ang * 3.0 ) ) ) );
}
float nsRoomGrout( float u, float w ) {
	float dist = ( 0.5 - abs( fract( u / ${f(o.tile.sizeM)} ) - 0.5 ) ) * ${f(o.tile.sizeM)};
	return clamp( ( ${f(0.5 * o.tile.groutM)} - dist ) / w + 0.5, 0.0, 1.0 ) * min( 1.0, ${f(o.tile.groutM)} / w );
}
vec3 nsRoom( vec3 eye, vec3 dir ) {
	vec2 C = uRoom.xy, oc = eye.xz - C;
	float gain = uRoom.z;
	float a = dot( dir.xz, dir.xz ), b = dot( oc, dir.xz ), c = dot( oc, oc ) - ${f(o.wallR * o.wallR)};
	float tW = a > 1e-7 ? ( - b + sqrt( max( b * b - a * c, 0.0 ) ) ) / a : 1e7;
	float tF = dir.y < -1e-5 ? ( ${f(o.floorY)} - eye.y ) / dir.y : 1e8;
	vec3 col = ${v3(o.black)};
	// the floor point and its pixel footprint, taken outside the branch (screen derivatives inside one are not defined)
	vec2 p = oc + dir.xz * min( tF, 1e4 );
	vec2 w = max( fwidth( p ), vec2( 1e-4 ) );
	vec2 pw = oc + dir.xz * tW;
	float ang = atan( pw.y, pw.x );
	if ( tF < tW ) {
		float sh = 1.0;
		for ( int i = 0; i < 3; i ++ ) { vec2 q = p + C - uRoomShade[ i ].xy; sh *= 1.0 - uRoomShade[ i ].w * exp( - dot( q, q ) / ( uRoomShade[ i ].z * uRoomShade[ i ].z ) ); }
		float foot = max( w.x, w.y );
		float line = max( nsRoomGrout( p.x, w.x ), nsRoomGrout( p.y, w.y ) );
		line += ( ${f(2 * o.tile.groutM / o.tile.sizeM)} - line ) * smoothstep( ${f(0.25 * o.tile.sizeM)}, ${f(0.7 * o.tile.sizeM)}, foot );
${o.ground ? `		for ( int i = 1; i < 3; i ++ ) { vec2 q = p + C - uRoomAura[ i ].xz; float away = smoothstep( 1.0, 1.8, length( uRoomAuraN[ i ] * ( uRoomAura[ i ].xyz - eye ) ) ); line *= 1.0 - step( 0.5, uRoomAura[ i ].w ) * away * ${f(1 - o.ground.keep)} * exp( - dot( q, q ) / ${f(o.ground.radiusM * o.ground.radiusM)} ); }\n` : ''}		float pool = ( ${f(o.pool.amb)} + ${f(1 - o.pool.amb)} * exp( - dot( p, p ) / ${f(o.pool.radiusM * o.pool.radiusM)} ) ) * gain * sh;
		col += ${v3(o.pool.colour)} * pool * ( 1.0 - ${f(o.tile.dark)} * line );
		float fres = ${f(o.gloss.f0)} + ${f(1 - o.gloss.f0)} * pow( 1.0 + clamp( dir.y, -1.0, 0.0 ), 5.0 );
		col += ${v3(o.wall.colour)} * ( fres * ${f(o.gloss.wall)} * nsRoomWall( ( tW - tF ) * - dir.y, ang, gain ) );
	} else {
		col += ${v3(o.wall.colour)} * nsRoomWall( eye.y + dir.y * tW - ${f(o.floorY)}, ang, gain );
		if ( dir.y > 1e-4 ) col += ${v3(o.lamp.colour)} * ( gain * nsRoomLamps( oc + dir.xz * ( ( ${f(o.ceilY)} - eye.y ) / dir.y ) ) );
	}
	float au = 0.0;
${auraRows}
	col += ${v3(o.aura.colour)} * ( gain * au );
	return col;
}`;
}

const BACKDROP_VS_CAMERA = `varying vec3 vRoomDir;
varying vec3 vRoomEye;
void main() {
	// the line of sight through this corner of the picture, in the world (the camera's own turn, without its place)
	vec3 v = vec3( ( position.x + projectionMatrix[ 2 ][ 0 ] ) / projectionMatrix[ 0 ][ 0 ], ( position.y + projectionMatrix[ 2 ][ 1 ] ) / projectionMatrix[ 1 ][ 1 ], -1.0 );
	vRoomDir = transpose( mat3( viewMatrix ) ) * v;
	vRoomEye = cameraPosition;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`;
const BACKDROP_VS_FIXED = `uniform mat3 uRoomRay;
uniform vec3 uRoomEye;
varying vec3 vRoomDir;
varying vec3 vRoomEye;
void main() {
	vRoomDir = uRoomRay * vec3( position.xy, -1.0 );
	vRoomEye = uRoomEye;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`;
const backdropFs = o => `precision highp float;
varying vec3 vRoomDir;
varying vec3 vRoomEye;
${roomGlsl(o)}
void main() {
	gl_FragColor = vec4( nsRoom( vRoomEye, normalize( vRoomDir ) ), 1.0 );
	#include <colorspace_fragment>
	float n = fract( sin( dot( floor( gl_FragCoord.xy ), vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ) + fract( sin( dot( floor( gl_FragCoord.xy ), vec2( 39.3468, 11.1351 ) ) ) * 24634.6345 ) - 1.0;
	gl_FragColor.rgb = max( gl_FragColor.rgb + n * ${f(o.ditherLsb / 255)}, 0.0 );
}`;

/** The matrix that turns a corner of the picture (x, y in -1..1, with z = -1) into a line of sight in the world, for a
 * view with no camera object of the game's (the loading picture): a look `yawDeg` to the left and `pitchDeg` up from
 * level along -z, `fovYDeg` up and down, at `aspect` (width / height). Column-major 3x3 (9 numbers). Pure. */
export function roomRayMatrix(out, { fovYDeg, aspect, yawDeg = 0, pitchDeg = 0 }) {
  const ty = Math.tan((fovYDeg * Math.PI) / 360), tx = ty * aspect, y = (yawDeg * Math.PI) / 180, p = (pitchDeg * Math.PI) / 180;
  const cy = Math.cos(y), sy = Math.sin(y), cp = Math.cos(p), sp = Math.sin(p);
  // the camera's axes in the world (three's 'YXZ' order: yaw about +y, then pitch about the turned x)
  const right = [cy, 0, -sy], up = [sy * sp, cp, cy * sp], back = [sy * cp, -sp, cy * cp];
  out[0] = right[0] * tx; out[1] = right[1] * tx; out[2] = right[2] * tx;
  out[3] = up[0] * ty; out[4] = up[1] * ty; out[5] = up[2] * ty;
  out[6] = back[0]; out[7] = back[1]; out[8] = back[2];
  return out;
}

/** The backdrop mesh: one triangle that covers the picture, at the far depth. With `fixed` it does not read the
 * camera: its view is set by setFixedView (the loading picture). Returns { mesh, uniforms, setFixedView, dispose }. */
export function createRoomBackdrop({ THREE, fixed = false, o = ROOM } = {}) {
  const uniforms = {
    uRoom: { value: new THREE.Vector4(o.centre[0], o.centre[1], 1, o.floorY) },
    uRoomShade: { value: [new THREE.Vector4(0, 0, 1, 0), new THREE.Vector4(0, 0, 1, 0), new THREE.Vector4(0, 0, 1, 0)] },
    uRoomAura: { value: [new THREE.Vector4(0, 0, 0, 0), new THREE.Vector4(0, 0, 0, 0), new THREE.Vector4(0, 0, 0, 0)] },
    uRoomAuraN: { value: [new THREE.Matrix3(), new THREE.Matrix3(), new THREE.Matrix3()] },
    uRoomSize: { value: new THREE.Vector3(0, 0, 0) } // 21 November 2026 (the abyss): the three things' radii
  };
  if (fixed) { uniforms.uRoomRay = { value: new THREE.Matrix3() }; uniforms.uRoomEye = { value: new THREE.Vector3(0, 0, 0) }; }
  if (o===ROOM) return examBackdrop(THREE,uniforms,fixed);
  const material = new THREE.ShaderMaterial({
    name: 'ns-room backdrop (display only)', uniforms, vertexShader: fixed ? BACKDROP_VS_FIXED : BACKDROP_VS_CAMERA, fragmentShader: backdropFs(o),
    depthTest: true, depthWrite: false, toneMapped: false, fog: false
  });
  if (THREE.LessEqualDepth !== undefined) material.depthFunc = THREE.LessEqualDepth;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'ns-room backdrop'; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.matrixWorldAutoUpdate = false;
  mesh.renderOrder = ROOM_ORDER.backdrop;
  const ray = new Float32Array(9);
  function setFixedView(view) { if (!fixed) return false; roomRayMatrix(ray, view); uniforms.uRoomRay.value.fromArray(ray); if (view.eye) uniforms.uRoomEye.value.fromArray(view.eye); return true; }
  return { mesh, uniforms, setFixedView, dispose() { geometry.dispose(); material.dispose(); } };
}

/** Draw order: the backdrop is the LAST of the solid things (at the far depth, so only where nothing covers it). */
export const ROOM_ORDER = Object.freeze({ backdrop: 1e6 });

/** How bright the room's light is this frame (its gain): 1 at rest, more at the top of a beat and for a moment when a
 * movement is switched on. `beat` is the softened beat 0..1 (roomBeatStep), `level` the eased 0..1 "a movement was
 * switched on" value (roomActiveStep), both kept by the caller. Under reduced motion exactly 1, whatever it is given. Pure. */
export function roomGain(beat = 0, level = 0, o = ROOM, reducedMotion = false) {
  if (reducedMotion) return 1;
  const b = Number.isFinite(beat) ? Math.min(1, Math.max(0, beat)) : 0, l = Number.isFinite(level) ? Math.min(1, Math.max(0, level)) : 0;
  return 1 + o.live.beat * b + o.live.active * l;
}
/** Soften the beat (a quick rise and a slower fall, 0..1) over dtS seconds, so the room's light swells with it and
 * does not flick; 0 under reduced motion. Pure. */
export function roomBeatStep(soft, beat, dtS, reducedMotion = false, o = ROOM) {
  if (reducedMotion) return 0;
  const b = Number.isFinite(beat) ? Math.min(1, Math.max(0, beat)) : 0;
  if (!(dtS > 0)) return soft;
  return soft + (b - soft) * (1 - Math.exp(-dtS / o.live.beatS));
}
/** Ease the "a movement was switched on" level toward 1 (on) or 0 (off) over dtS seconds. Under reduced motion it
 * stays 0: the room's light does not answer at all. Pure. */
export function roomActiveStep(level, on, dtS, reducedMotion = false, o = ROOM) {
  if (reducedMotion) return 0;
  const target = on ? 1 : 0;
  if (!(dtS > 0)) return level;
  const tau = target > level ? o.live.inS : o.live.outS, n = level + (target - level) * (1 - Math.exp(-dtS / tau));
  return Math.abs(target - n) < 0.004 ? target : n;
}

/** The room for the game's scene. Returns { group (add it to the scene), update(frame), setCentre(x, z), state(),
 * dispose() }. update({ dtMs, beat, active, brain, brainShape, mirror, body }): beat 0..1 and
 * active (a movement switched on) from the living brain; brain / mirror / body = world places [x, y, z] or
 * [x, y, z, radius] (or null) for the floor shadows and the halos; brainShape = 9 numbers (a 3x3 matrix, column-major)
 * from the world into the brain's own measure where its outline is at 1 (the brain is not a ball), or null.
 * Writes a handful of uniforms: no allocation. (21 November 2026: with ROOM.abyss.on the same places and sizes feed the
 * abyss's glow and wide light; state() then reports abyss: true, no shadows, and each thing's own measure as `shape`.) */
export function createRoom({ THREE, reducedMotion = false, o = ROOM } = {}) {
  const group = new THREE.Group();
  group.name = 'ns-room (display only)'; group.matrixAutoUpdate = false;
  const backdrop = createRoomBackdrop({ THREE, o });
  group.add(backdrop.mesh);
  if (o===ROOM) {
    const u=backdrop.uniforms.uRoom.value;
    const own=backdrop.uniforms.uExamPlayer.value, mirror=backdrop.uniforms.uExamMirror.value;
    let centreSet=false;
    function setCentre(x,z) {
      if(!Number.isFinite(x)||!Number.isFinite(z))return false;
      u.x=x;u.y=z;centreSet=true;return true;
    }
    function update(fr) {
      if(Number.isFinite(fr?.floorY))u.w=fr.floorY;
      if(!centreSet && fr?.brain)setCentre(fr.brain[0],fr.brain[2]);
    }
    function beginDischarge() { own.w=0; mirror.w=0; }
    function lightDischarge(point, side, gain) {
      if (reducedMotion) return;
      const light=side ? mirror : own;
      if (gain > light.w) light.set(point[0],point[1],point[2],gain);
    }
    function state() {
      return {centre:[u.x,u.y],centreSet,supportY:u.w,inspection:true,gain:1,beat:0,active:0,dust:0,
        shadows:[false,false,false],things:[null,null,null],abyss:false,reducedMotion};
    }
    return {group,update,setCentre,state,beginDischarge,lightDischarge,dispose:backdrop.dispose};
  }

  const U = backdrop.uniforms, shade = U.uRoomShade.value, aura = U.uRoomAura.value, auraN = U.uRoomAuraN.value, auraR = [0, 0, 0], size = U.uRoomSize.value;
  let level = 0, soft = 0, centreSet = false;
  const ok = p => p && p.length >= 3 && Number.isFinite(p[0]) && Number.isFinite(p[1]) && Number.isFinite(p[2]);
  // one thing: its floor shadow (x, z, radius, depth) and its halo (x, y, z, radius)
  // (p: [x, y, z] or [x, y, z, radius]; shape: 9 numbers, the 3x3 matrix (column-major) from the world into the thing's
  // own measure, for a thing that is not a ball)
  const put = (i, p, rule, shadeR, shape) => {
    if (!ok(p)) { shade[i].w = 0; aura[i].w = 0; auraR[i] = 0; size.setComponent(i, 0); return; }
    const r = p.length >= 4 && p[3] > 0 ? p[3] : o.aura.radii[i];
    shade[i].set(p[0], p[2], shadeR > 0 ? shadeR * r : rule[0], rule[1]);
    aura[i].set(p[0], p[1], p[2], 1); auraR[i] = r; size.setComponent(i, r);
    const m = auraN[i].elements;
    if (shape && shape.length >= 9) for (let k = 0; k < 9; k++) m[k] = shape[k];
    else { m[0] = m[4] = m[8] = 1 / r; m[1] = m[2] = m[3] = m[5] = m[6] = m[7] = 0; }
  };
  function setCentre(x, z) { if (!Number.isFinite(x) || !Number.isFinite(z)) return false; U.uRoom.value.x = x; U.uRoom.value.y = z; centreSet = true; return true; }
  function update(fr) {
    const dtS = fr && fr.dtMs > 0 ? Math.min(0.25, fr.dtMs / 1000) : 0;
    level = roomActiveStep(level, Boolean(fr && fr.active > 0), dtS, reducedMotion, o);
    soft = roomBeatStep(soft, fr ? fr.beat : 0, dtS, reducedMotion, o);
    if (Number.isFinite(fr?.floorY)) U.uRoom.value.w = fr.floorY;
    U.uRoom.value.z = roomGain(soft, level, o, reducedMotion);
    // the light's axis is where the brain FIRST stands; it stays there (a lamp does not follow what is moved under it)
    if (!centreSet && fr && ok(fr.brain)) setCentre(fr.brain[0], fr.brain[2]);
    put(0, fr && fr.brain, o.shade.brain, fr && fr.brain && fr.brain.length >= 4 && fr.brain[3] > 0 ? o.shade.brainK : 0, fr && fr.brainShape);
    put(1, fr && fr.mirror, o.shade.mirror, 0, null); put(2, fr && fr.body, o.shade.body, 0, null);
  }
  const r3 = v => Math.round(v * 1000) / 1000;
  function state() {
    const r = U.uRoom.value, room = !isAbyss(o); // (the abyss draws no floor: no shadow is on anything)
    return { centre: [r.x, r.y], centreSet, supportY: r3(r.w), inspection: !!o.inspection && room, gain: r3(r.z), beat: r3(soft), active: r3(level), dust: 0,
      shadows: [room && shade[0].w > 0, room && shade[1].w > 0, room && shade[2].w > 0],
      things: aura.map((a, i) => (a.w > 0 ? { at: [r3(a.x), r3(a.y), r3(a.z)], radiusM: r3(auraR[i]), shadowM: r3(shade[i].z), shape: Array.from(auraN[i].elements, r3) } : null)),
      abyss: isAbyss(o), reducedMotion };
  }
  function dispose() { backdrop.dispose(); }
  return { group, update, setCentre, state, dispose };
}
