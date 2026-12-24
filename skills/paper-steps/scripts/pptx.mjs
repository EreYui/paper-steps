// Local editable PowerPoint renderer. Input is prepared by build.py.
import path from 'node:path';
import fs from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
const [tools,dir]=process.argv.slice(2);
const helper=name=>import(pathToFileURL(path.join(tools,name+'.mjs')).href);
const {importRuntimeModule,requireRuntimeModule}=await helper('runtime_helpers');
const {makeSpeakerNotesParagraphs=plainNotes,finalizePresentation}=await helper('artifact_tool_utils');
// Older Linux installations expose the native placeholder API without the convenience module.
const slotFile=path.join(tools,'native_layout_slots.mjs');
const hasSlotHelper=await fs.access(slotFile).then(()=>true,e=>{if(e.code==='ENOENT')return false;throw e});
const {defineLayoutSlot,fillLayoutSlot}=hasSlotHelper?await helper('native_layout_slots'):{
  defineLayoutSlot(layout,opts){
    const {style,...spec}=opts;
    const item=layout.placeholders.add({...spec,geometry:'textbox',text:spec.name});
    item.text.style=style;
    for (let n=0;n<10;n++) item.levelsStyles.push({level:n,paragraphStyle:{bulletCharacter:'',tabStops:[]}});
    return item;
  },
  fillLayoutSlot(page,item,value){
    return page.placeholders.add({index:item.placeholderIndex,type:item.placeholderType,name:item.name,text:value});
  }
};
function plainNotes({cues,sources}){
  const lines=[...cues,'','出处',...sources].flatMap(s=>s.split(/\r?\n/));
  return lines.map(run=>({runs:run?[{run}]:[]}));
}
const {Presentation,PresentationFile}=await importRuntimeModule('@oai/artifact-tool');
const board=JSON.parse(await fs.readFile(path.join(dir,'draft/board.json'),'utf8'));
const linux=process.platform==='linux';
const sans=process.env.PAPER_STEPS_SANS||(linux?'Noto Sans CJK SC':'PingFang SC');
// Use an explicit typography request only when the caller actually supplied one.
const requestQuote=process.env.PAPER_STEPS_FONT_REQUEST?.trim();
const usePair=!hasSlotHelper||Boolean(requestQuote);
const fonts={
  sans,
  serif:usePair?(process.env.PAPER_STEPS_SERIF||(linux?'Noto Serif CJK SC':'Songti SC')):sans,
  mono:usePair?(process.env.PAPER_STEPS_MONO||(linux?'DejaVu Sans Mono':'Menlo')):sans,
};
const families=[...new Set(Object.values(fonts))];
const fontPolicy=requestQuote&&hasSlotHelper
  ?{basis:'user_request',families,requestQuote}
  :{basis:'design',families};
const p=Presentation.create({slideSize:{width:1280,height:720}});
const line={style:'solid',fill:'none',width:0};
const spot=([left,top,width,height])=>({left,top,width,height});
const pt=n=>(Math.round(n*1.5)/2)+'pt';
const shared=['Title','Section index','Section','Source','Topic','Conclusion'];
function style(o){
 return {typeface:fonts[o.face],fontSize:pt(o.size),bold:o.bold,alignment:o.align,
   color:o.color,insets:0,verticalAlignment:'middle',wrap:'none',autoFit:'none'};
}
function shape(page,geometry,name,position,fill,stroke=line){
 return page.shapes.add({name,geometry,position,fill,line:stroke});
}
const layouts=new Map();
function layoutFor(s){
 const sharedOps=s.ops.filter(o=>shared.includes(o.role));
 const key=s.kind+'-'+sharedOps.some(o=>o.role==='Topic');
 if(!layouts.has(key)){
   const master=p.masters.add('讲解 '+key),layout=p.layouts.add(key),slots={};
   layout.setParentLayoutId(master.id);
   for(let i=0;i<sharedOps.length;i++){
     const o=sharedOps[i];
     slots[o.role]=defineLayoutSlot(layout,{name:o.role,index:i,type:o.role==='Title'?'title':'body',position:spot(o.rect),style:style(o)});
   }
   layouts.set(key,{layout,slots});
 }
 return layouts.get(key);
}
let motif;
async function staticWave(){
 if(motif)return motif;
 const sharp=await requireRuntimeModule('sharp');
 let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 388 152" width="1164" height="456">';
 for(let j=0;j<8;j++)for(let i=0;i<69;i++){
   const x=i*5.6,t=i*.17,y=50+j*6.8+18*Math.sin(t+.15*j)+8*Math.cos(t*1.59+j*.05)+9*Math.sin(.073*i+j*.31);
   svg+='<circle cx="'+(x+3)+'" cy="'+y+'" r="'+(1.53+j*.115)+'" fill="#18766a" opacity="'+(.18+.102*j)+'"/>';
 }
 motif=await sharp(Buffer.from(svg+'</svg>')).png().toBuffer();return motif;
}
const chartPages=[],citations=[];
function addBar(page,o){
 // Native horizontal bars run bottom to top. Reverse labels and values together.
 const pairs=o.values.slice().reverse(),colors=o.colors.slice().reverse();
 const fmt=o.digits?'0.'+'0'.repeat(o.digits):'0';
 const axis={typeface:fonts.sans,fontSize:'14pt',fill:'#444c49'};
 const chart=page.charts.add('bar',{
   position:spot(o.rect),hasLegend:false,titlePlacement:'none',
   categories:pairs.map(d=>d[0]),
   series:[{name:o.measure,values:pairs.map(d=>d[1]),valuesFormatCode:fmt,fill:'#becad4',
     points:colors.map((fill,idx)=>({idx,fill,line:{fill:'#37453f',width:1,style:'solid'}}))}],
   barOptions:{direction:'bar',grouping:'clustered',varyColors:false,gapWidth:55},
   chartFill:'none',chartLine:line,plotAreaFill:'none',plotAreaLine:line,
   xAxis:{textStyle:{...axis,bold:true,fontSize:'16pt'},majorGridlines:null,line:{...line,width:1,fill:'#555d5b'}},
   yAxis:{min:0,max:o.max,textStyle:axis,majorGridlines:{style:'solid',fill:'#d5dad6',width:1}},
   dataLabels:{showValue:true,position:'outEnd',numberFormatCode:fmt,numberFormatSourceLinked:false,showSeriesName:false,
     showCategoryName:false,showPercent:false,showLegendKey:false,showBubbleSize:false,
     textStyle:{typeface:fonts.sans,fontSize:'15pt',bold:true,fill:'#1d211f'}}
 });
 return chart;
}
for(const [i,s] of board.slides.entries()){
 const {layout,slots}=layoutFor(s);
 const page=p.slides.add({layoutId:layout.id});
 page.background.fill=s.bg;
 for(const o of s.ops){
   if(o.point!==undefined&&o.point!==s.select)continue;
   const pos=spot(o.rect),selected=o.select===s.select;
   switch(o.type){
   case 'text': {
     if(slots[o.role]){fillLayoutSlot(page,slots[o.role],o.text);break}
     const t=shape(page,'textbox',o.role||o.text.slice(0,20),pos,'none');
     t.text=o.text;t.text.style=style(selected?{...o,color:'#a65e24'}:o);break;
   }
   case 'rule':shape(page,'rect','分隔线',pos,o.color);break;
   case 'node':shape(page,'ellipse','刻度',pos,selected?'#a65e24':o.color);break;
   case 'box':shape(page,'rect','图中重点 '+(o.index+1),pos,'none',{style:'solid',fill:o.color,width:2.7});break;
   case 'image':{
     const im=board.images[o.key];
     page.images.add({blob:Buffer.from(im.data,'base64'),contentType:im.mime,position:pos,alt:o.alt,fit:'contain'});break;
   }
   case 'wave':page.images.add({blob:await staticWave(),contentType:'image/png',position:pos,alt:'点阵波形',fit:'contain'});break;
   case 'bars':addBar(page,o);chartPages.push(i+1);citations.push(s.source);break;
   default:throw Error('Unknown object '+o.type);
   }
 }
 page.speakerNotes.text=makeSpeakerNotesParagraphs({cues:s.notes,sources:[s.source]});
}
const candidate=path.join(dir,'draft/render.pptx');
await(await PresentationFile.exportPptx(p)).save(candidate);
const opts={requiredNativeChartOwnerSlides:chartPages,requiredNativeTableOwnerSlides:[]};
if(citations.length){
 const JSZip=await requireRuntimeModule('jszip');
 const z=await JSZip.loadAsync(await fs.readFile(candidate));
 const charts=Object.keys(z.files).filter(n=>/\/charts\/chart\d+\.xml$/.test(n)).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
 if(charts.length!==citations.length)throw Error('图表数与来源数不匹配');
 opts.materializeLiteralChartWorkbooks=true;
 opts.chartSources=Object.fromEntries(charts.map((part,k)=>[part,citations[k]]));
}
await finalizePresentation({...opts,workspaceDir:dir,candidatePath:candidate,finalPath:path.join(dir,'checked/deck.pptx'),
 pythonExecutable:process.env.RUNTIME_PYTHON,
 integrityValidatorPath:path.join(tools,'inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(tools,'inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],
 fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(dir,'draft/validation.json')});
