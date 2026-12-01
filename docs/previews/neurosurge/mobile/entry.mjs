import {editionOf} from '../scene/example/edition.mjs';
// Retain existing bookmarks and edition parameters. The old mobile address no
// longer runs a separate game. Both editions open the shared game document.
const original=new URL(location.href), next=new URL('../scene/example/preview.html',original);
next.search=original.search;next.hash=original.hash;
if(!Array.from(next.searchParams.keys()).some(key=>key.trim().toLowerCase()==='edition'))next.searchParams.set('edition','lite');
if(editionOf(next.searchParams)!=='unknown'&&!next.searchParams.has('graphics'))next.searchParams.set('graphics','lightweight');
document.getElementById('play').href=next.href;
location.replace(next.href);
