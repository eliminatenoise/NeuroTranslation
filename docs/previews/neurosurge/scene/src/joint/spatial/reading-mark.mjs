// Underline the word under the pointer without wrapping or changing the document text.
export function bindReadingMark(doc, signal) {
  const win=doc.defaultView;
  const mark=doc.createElement('i');
  mark.setAttribute('aria-hidden','true');
  mark.className='movement-reading-mark';
  mark.style.cssText='position:fixed;pointer-events:none;z-index:1000;height:2px;background:#08644c;box-shadow:0 0 1px #fff;border-radius:2px';
  mark.hidden=true;
  doc.body.append(mark);
  let pinned=null, preview=null;
  const on=(node,type,fn,options={})=>node.addEventListener(type,fn,{...options,signal});
  function wordAt(e) {
    if(!e.target.closest?.('p,li,dt,dd,h1,h2,h3,h4,h5,h6,td,th,figcaption,caption,label,summary,button,a,output,span,small,strong,em,footer,legend') ||
       e.target.closest('canvas,input,textarea,select,[contenteditable="true"],.pose-overlay')) return null;
    const pos=doc.caretPositionFromPoint?.(e.clientX,e.clientY);
    const caret=pos?null:doc.caretRangeFromPoint?.(e.clientX,e.clientY);
    const node=pos?.offsetNode ?? caret?.startContainer;
    if(node?.nodeType!==3 || !e.target.contains(node)) return null;
    const offset=pos?.offset ?? caret.startOffset;
    const text=node.textContent;
    for(const result of text.matchAll(/[^\s]+/gu)) {
      if(offset<result.index || offset>result.index+result[0].length) continue;
      const range=doc.createRange();range.setStart(node,result.index);range.setEnd(node,result.index+result[0].length);
      if([...range.getClientRects()].some(r=>e.clientX>=r.left-1 && e.clientX<=r.right+1 && e.clientY>=r.top && e.clientY<=r.bottom)) return range;
    }
    return null;
  }
  function draw() {
    const range=preview??pinned;
    if(!range?.startContainer.isConnected || !doc.getSelection()?.isCollapsed){mark.hidden=true;return;}
    const r=range.getBoundingClientRect();
    if(!r.width || !r.height){mark.hidden=true;return;}
    mark.hidden=false;
    mark.dataset.mode=preview?'hover':'pinned';
    mark.style.left=r.left+'px';mark.style.top=(r.bottom-1)+'px';mark.style.width=r.width+'px';
  }
  on(doc,'pointermove',e=>{
    if(e.buttons || e.pointerType==='touch'){preview=null;draw();return;}
    preview=wordAt(e);draw();
  },{passive:true});
  on(doc,'pointerout',e=>{if(!e.relatedTarget){preview=null;draw();}});
  on(doc,'click',e=>{
    if(e.target.closest?.('a,button,input,textarea,select,label,summary,[contenteditable="true"]')) return;
    const next=wordAt(e);
    const same=next && pinned && next.startContainer===pinned.startContainer && next.startOffset===pinned.startOffset;
    pinned=same?null:next;preview=null;draw();
  });
  on(doc,'keydown',e=>{if(e.key==='Escape'){pinned=preview=null;draw();}});
  on(doc,'scroll',()=>{preview=null;draw();},{capture:true,passive:true});
  on(win,'resize',()=>{preview=null;draw();});
  on(doc,'selectionchange',draw);
  signal?.addEventListener('abort',()=>mark.remove(),{once:true});
}
