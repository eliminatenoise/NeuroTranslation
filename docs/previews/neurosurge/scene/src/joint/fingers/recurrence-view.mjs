import {anatomyView,bones} from './shared.mjs';
import {handPose,jointNames,poseMatrices} from './hand.mjs';

const byId=id=>document.getElementById(id);
async function read(file,method){
  const response=await fetch(file);
  if(!response.ok)throw Error('The recording or anatomy files could not open.');
  return response[method]();
}
function list(id,rows){
  byId(id).replaceChildren(...rows.map(([label,value])=>{
    const row=document.createElement('div'),term=document.createElement('dt'),entry=document.createElement('dd');
    term.textContent=label;entry.textContent=value;row.append(term,entry);return row;
  }));
}
async function openViewer(){
  const [study,rig,meta,buffer]=await Promise.all([
    read(new URL('recurrence-samples.json',import.meta.url),'json'),read(new URL('hand-joints.json',import.meta.url),'json'),
    read(new URL('anatomy.json',bones),'json'),read(new URL('anatomy.bin',bones),'arrayBuffer')]);
  const parts=meta.parts.filter(p=>p.view==='hand'),scene={...meta,parts,codes:['WH'],steps:0};
  const views=['actual','predicted'].map(id=>{
    const matrices=new Float32Array(parts.length*16);
    return {matrices,view:anatomyView(byId(id),'hand',scene,buffer,matrices,[])};
  });
  const people=[...new Set(study.cases.map(c=>c.person))];
  byId('person').replaceChildren(...people.map(v=>new Option('Recording '+v,v)));
  byId('joint').replaceChildren(...jointNames.map((v,i)=>new Option(v,String(i))));
  byId('joint').value='4';
  const degrees=v=>v.toFixed(2)+'°';
  function draw(){
    const records=study.cases.filter(c=>c.person===Number(byId('person').value));
    const slider=byId('sample');slider.max=String(records.length-1);
    const mode=byId('mode').value,row=records[Number(slider.value)],all=row.predictions[mode];
    byId('input-note').textContent={camera:'The forecast uses earlier finger angles estimated from video.',band:'The forecast uses electrical activity recorded by eight forearm electrodes.',all:'The forecast uses finger angles, forearm electrical activity and wrist movement.'}[mode];
    const joint=Number(byId('joint').value),forecast=all[byId('depth').value];
    [row.later,forecast].forEach((angles,i)=>{
      poseMatrices(rig,parts,handPose(angles,study.angles_reference,'right').rightHand,views[i].matrices);
      views[i].view.draw({code:'WH'},{amount:0,side:'right'});
    });
    list('angles',[['At forecast time',degrees(row.now[joint])],['Recorded 0.30 s later',degrees(row.later[joint])],
      ['Five passes',degrees(all.five[joint])],['Eight passes',degrees(all.eight[joint])]]);
    list('errors',[['Five passes',degrees(Math.abs(all.five[joint]-row.later[joint]))],
      ['Eight passes',degrees(Math.abs(all.eight[joint]-row.later[joint]))]]);
    byId('clock').textContent=(Number(slider.value)+1)+' of '+records.length+' · '+(row.issue_ms/1000).toFixed(2)+' s → '+((row.issue_ms+300)/1000).toFixed(2)+' s';
    document.body.dataset.sample=slider.value;
  }
  byId('person').onchange=()=>{byId('sample').value='0';draw();};
  for(const key of ['mode','depth','joint'])byId(key).onchange=draw;
  byId('sample').oninput=draw;
  draw();
  byId('status').textContent=views.every(v=>v.view.available)?'':'3D graphics are unavailable. The numerical readings are shown above.';
  document.body.dataset.ready='1';
}
openViewer().catch(e=>{byId('status').textContent=e.message;});
