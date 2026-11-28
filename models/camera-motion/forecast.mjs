import {readFile} from 'node:fs/promises';
import {humanCameraForecast} from './runtime/human-camera.mjs';

const sites={'left-shoulder':11,'right-shoulder':12,'left-elbow':13,'right-elbow':14,'left-wrist':15,'right-wrist':16,
             'left-hip':23,'right-hip':24,'left-knee':25,'right-knee':26,'left-ankle':27,'right-ankle':28};
try{
  const args=process.argv.slice(2);
  if(args.length>1)throw new Error('Run node forecast.mjs [recording.json].');
  const example=JSON.parse(await readFile(args[0]??new URL('./example.json',import.meta.url),'utf8'));
  if(!Object.hasOwn(sites,example.point)||!Array.isArray(example.frames)||!example.frames.every(f=>Array.isArray(f.xy)))
    throw new Error('Supply five frames with time in seconds, image coordinates and a named body point.');
  if(example.frames.some((r,i)=>i>0&&r.t-example.frames[i-1].t>.240000001))throw new Error('Use five consecutive frames within the supported time gap.');
  const result=humanCameraForecast(example.frames,sites[example.point]);
  console.log(JSON.stringify({point:example.point,horizon_ms:120,image_xy:result.position,
                             used_last_point:result.fallback,weights_sha256:result.checkpoint}));
}catch(error){console.error(error.message);process.exitCode=1;}
