/** Track a user-chosen image point across consecutive frames. All coordinates are in image pixels. */
export const profiles={
  precise:{radius:5,coarse:5,levels:3,correlation:.82,ambiguity:.035,roundtrip:1.2,texture:4},
  normal:{radius:4,coarse:6,levels:3,correlation:.72,ambiguity:.025,roundtrip:1.7,texture:3},
  wide:{radius:5,coarse:9,levels:3,correlation:.70,ambiguity:.02,roundtrip:2.0,texture:3},
  fine:{radius:3,coarse:6,levels:2,correlation:.74,ambiguity:.03,roundtrip:1.5,texture:3}
};

export function imagePyramid(gray,width,height,levels=3){
  if(gray.length!==width*height)throw Error('Image dimensions do not match the grayscale data.');
  const result=[{data:gray,w:width,h:height}];
  for(let level=1;level<levels;level++){
    const prev=result[level-1],w=Math.floor(prev.w/2),h=Math.floor(prev.h/2);
    if(w<13||h<13)break;
    const data=new Uint8Array(w*h);
    for(let y=0;y<h;y++){
      let source=2*y*prev.w;
      for(let x=0;x<w;x++,source+=2){
        data[y*w+x]=(prev.data[source]+prev.data[source+1]+prev.data[source+prev.w]+prev.data[source+prev.w+1]+2)>>2;
      }
    }
    result.push({data,w,h});
  }
  return result;
}

export function fromCanvas(data,width,height){
  const g=new Uint8Array(width*height);
  for(let i=0;i<g.length;i++)g[i]=(77*data[4*i]+150*data[4*i+1]+29*data[4*i+2]+128)>>8;
  return imagePyramid(g,width,height);
}

function template(img,x,y,r,floor){
  if(x<r||y<r||x+r>=img.w||y+r>=img.h)return null;
  const size=2*r+1,n=size*size,pattern=new Float32Array(n);
  let sum=0,sq=0,k=0;
  for(let dy=-r;dy<=r;dy++){
    let src=(y+dy)*img.w+x-r;
    for(let dx=0;dx<size;dx++){
      const v=img.data[src++];pattern[k++]=v;sum+=v;sq+=v*v;
    }
  }
  const mag=Math.sqrt(Math.max(0,sq-sum*sum/n));
  if(mag<floor*Math.sqrt(n))return null;
  const avg=sum/n;
  for(let i=0;i<n;i++)pattern[i]=(pattern[i]-avg)/mag;
  return {pattern,n,r,size};
}

function correlation(t,img,x,y){
  if(x<t.r||y<t.r||x+t.r>=img.w||y+t.r>=img.h)return -2;
  let dot=0,sum=0,sq=0,k=0;
  for(let dy=-t.r;dy<=t.r;dy++){
    let src=(y+dy)*img.w+x-t.r;
    for(let dx=0;dx<t.size;dx++){
      const v=img.data[src++];sum+=v;sq+=v*v;dot+=v*t.pattern[k++];
    }
  }
  const variance=sq-sum*sum/t.n;
  return variance>1?dot/Math.sqrt(variance):-2;
}

function subpixel(a,b,c){
  const curve=a-2*b+c;
  if(Math.min(a,c)<-1||curve>=-.00001)return 0;
  return Math.max(-.5,Math.min(.5,(a-c)/(2*curve)));
}

function match(previous,current,x,y,config){
  let dx=0,dy=0,matched=false,finalScore=-2,margin=0;
  for(let level=Math.min(config.levels,previous.length,current.length)-1;level>=0;level--){
    const p=previous[level],q=current[level],scale=2**level;
    // A level averages neighbouring pixels. Convert from their full-resolution centres.
    const cx=Math.round((x+.5)/scale-.5),cy=Math.round((y+.5)/scale-.5);
    const t=template(p,cx,cy,config.radius,config.texture);
    if(!t){if(level===0)return null;continue;}
    const ox=Math.round(cx+dx/scale),oy=Math.round(cy+dy/scale),reach=matched?2:config.coarse;
    let bx=0,by=0,best=-2;const scores=[];
    for(let yy=oy-reach;yy<=oy+reach;yy++)for(let xx=ox-reach;xx<=ox+reach;xx++){
      const value=correlation(t,q,xx,yy);scores.push(value);
      if(value>best){bx=xx;by=yy;best=value;}
    }
    if(best<=-1){if(level===0)return null;continue;}
    let second=-2,k=0;
    for(let yy=oy-reach;yy<=oy+reach;yy++)for(let xx=ox-reach;xx<=ox+reach;xx++,k++)
      if(Math.abs(xx-bx)>1||Math.abs(yy-by)>1)second=Math.max(second,scores[k]);
    margin=best-second;
    dx=(bx-cx)*scale;dy=(by-cy)*scale;finalScore=best;matched=true;
    if(level===0){
      dx+=subpixel(correlation(t,q,bx-1,by),best,correlation(t,q,bx+1,by));
      dy+=subpixel(correlation(t,q,bx,by-1),best,correlation(t,q,bx,by+1));
    }
  }
  return matched?{x:x+dx,y:y+dy,score:finalScore,margin}:null;
}

export function followPoint(previous,current,point,config=profiles.normal){
  if(!previous?.length||!current?.length||previous[0].w!==current[0].w||previous[0].h!==current[0].h||
     !Number.isFinite(point?.x)||!Number.isFinite(point?.y))return null;
  const forward=match(previous,current,point.x,point.y,config);
  if(!forward||forward.score<config.correlation||forward.margin<config.ambiguity)return null;
  const back=match(current,previous,forward.x,forward.y,config);
  if(!back||back.score<config.correlation||Math.hypot(back.x-point.x,back.y-point.y)>config.roundtrip)return null;
  return {x:forward.x,y:forward.y,quality:Math.min(forward.score,back.score)};
}
