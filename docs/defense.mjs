// Rebuild the twelve-page defense in a temporary directory. Run from the checkout root.
// See xx.md for the rendering inputs and local runtime. No network or scene files in the deck.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const load=file=>import(pathToFileURL(file).href);
const {PresentationFile,FileBlob}=await load(path.join(process.env.RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs'));
const dir=path.resolve(process.argv[2]), art=path.join(dir,'art');
const sk=process.env.SKILL_DIR;
const helper=file=>path.join(sk,'container_tools',file);
const {makeSpeakerNotesParagraphs,finalizePresentation}=await load(helper('artifact_tool_utils.mjs'));
const {addSlideNumber,defineLayoutSlot,fillLayoutSlot}=await load(helper('native_layout_slots.mjs'));
const fontPolicy={basis:'design',families:['Arial']};
const source=process.argv[3]||path.resolve('docs/CS440_Defense.pptx');
const deck=await PresentationFile.importPptx(await FileBlob.load(source));
const info=(await deck.inspect({select:'$.slides[*]',include:['id','layout','elements.id','elements.kind','elements.text','notes.text']})).records;
if(info.length!==12)throw Error('Expected twelve source slides');
await fs.writeFile(path.join(dir,'before.json'),JSON.stringify(info));
const draft=path.join(dir,'build'),final=path.join(dir,'final');
for(const folder of [draft,final])await fs.mkdir(folder,{recursive:true});
const bg='#09121E',paper='#F1F6FA',ink='#0B2033',white='#F4FAFF',muted='#B9CDDD',dim='#415C70',mint='#64F1C1',sky='#75CEFF',orange='#FFA675',teal='#006B59';
const pos=(left,top,width,height)=>({left,top,width,height});
const style=(size,color,bold=false,align='left')=>({typeface:'Arial',fontSize:size+'pt',color,bold,alignment:align,verticalAlignment:'top',insets:{top:0,bottom:0,left:0,right:0},wrap:'square',autoFit:'none'});
const layouts={};
for(const dark of [true,false]){
 const label=dark?'Night':'Day';
 const master=deck.masters.add('CS440 '+label), layout=deck.layouts.add('Research '+label);
 layout.setParentLayoutId(master.id);
 master.background.fill=dark?bg:paper;
 const title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:pos(62,51,1160,69),style:style(32,dark?white:ink,true)});
 const sub=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:pos(64,126,1150,49),style:style(17,dark?muted:dim)});
 addSlideNumber(master,{position:pos(1182,664,37,26),style:style(12,dark?muted:dim,true,'right')});
 layouts[label]={layout,title,sub};
}
let s,dark;
function box(name,x,y,w,h,t,size,color,bold=false,align='left'){
 const sh=s.shapes.add({name,geometry:'textbox',position:pos(x,y,w,h),fill:'none',line:{fill:'none',width:0,style:'solid'}});
 sh.text=t;sh.text.style=style(size,color,bold,align);return sh;
}
const timing=["0:00–0:20","0:20–1:05","1:05–1:50","1:50–2:45","2:45–3:35","3:35–4:20","4:20–5:25","5:25–6:20","6:20–7:05","7:05–7:50","7:50–8:35","8:35–9:10"];
function page(i,title,subtitle,foot,cues,sources,night=true){
 dark=night;s=deck.slides.items[i-1];
 for(const e of info[i-1].elements)deck.delete(e.id);
 s.background.fill=dark?bg:paper;
 if(i>1){
  if(title.endsWith('.')||subtitle.endsWith('.'))throw Error(title);
  const L=layouts[dark?'Night':'Day'];
  s.setLayout(L.layout);fillLayoutSlot(s,L.title,title);fillLayoutSlot(s,L.sub,subtitle);
  box('Evidence',64,664,1100,33,foot,11,dark?muted:dim);
 }
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[(i<=5?'Wang':'Luo')+'   '+timing[i-1],...cues],sources});
}
function table(x,y,widths,heights,values,hi=-1,bodySize=17){
 const t=s.tables.add({rows:values.length,columns:widths.length,left:x,top:y,width:widths.reduce((a,b)=>a+b),height:heights.reduce((a,b)=>a+b),values,columnWidths:widths});
 t.styleOptions={headerRow:false,firstColumn:false,bandedRows:false,bandedColumns:false};
 t.borders.assign({style:'solid',fill:dark?'#253D51':'#D0DFE8',width:1});
 values.forEach((row,i)=>{
  t.rows[i].height=heights[i];
  row.forEach((v,j)=>{
   const c=t.getCell(i,j);
   c.fill=i===0?'#173952':(i===hi?(dark?'#113C3B':'#D6EEE8'):(dark?'#0E2132':'#FFFFFF'));
   c.margins={left:15,right:15,top:6,bottom:6};c.anchor='center';
   c.text.style={...style(i?bodySize:14,i?(i===hi?(dark?mint:teal):(dark?white:ink)):white,!i||i===hi,j?'right':'left'),verticalAlignment:'middle',insets:{left:12,right:12,top:4,bottom:4}};
  });
 });
}
function pair(y,t,detail,color,x=837,w=375,size=31){
 box('Result',x,y,w,61,t,size,color,true);
 box('Interpretation',x,y+64,w,94,detail,17,dark?muted:dim);
}
const csv=async name=>{
 const [head,...rows]=(await fs.readFile(name,'utf8')).trim().split(/\r?\n/).map(r=>r.split(','));
 return rows.map(r=>Object.fromEntries(head.map((k,i)=>[k,r[i]])));
};
const avg=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
const talk=JSON.parse(await fs.readFile('docs/talk.json','utf8'));
const media={};
function open(i,sub,foot,source,extra=[],night=true){
 const [title,,,cues]=talk[i-1];
 page(i,title,sub,foot,[...extra,...cues.map(([t,line])=>line)],[source],night);
}
async function motion(i,x,y,w,h,alt){
 const file=i+'.gif',blob=await fs.readFile(path.join(art,file));
 const iw=blob.readUInt16LE(6),ih=blob.readUInt16LE(8),scale=Math.min(w/iw,h/ih);
 const rect=[x+(w-iw*scale)/2,y+(h-ih*scale)/2,iw*scale,ih*scale].map(n=>Math.round(n*100)/100);
 media[i]=rect;
 s.images.add({blob,contentType:'image/gif',alt,fit:'contain',position:pos(...rect)});
}
function label(x,y,w,t,c=white,size=17){box('Comparison',x,y,w,42,t,size,c,true,'center')}
function note(y,t,detail){
 box('Stage',65,y,533,45,t,21,mint,true);
 box('Reason',65,y+46,533,91,detail,17,white);
}

open(1,'','','Group 23. Original VRoid AvatarSample B by pixiv. Mixamo Salsa Dancing, frames 37–55. Blender rendering with scripts/defense/shoe_visibility.py.');
await motion(1,576,0,704,720,'Avatar B performing the salsa step');
box('Course',54,67,509,45,'CS440    COMPUTER GRAPHICS',15,sky,true);
box('Title',50,162,516,152,'One motion,\ndifferent bodies',41,white,true);
box('Subtitle',54,352,493,137,'Can a shoe slide when\nthe ankle stays still?',23,mint,true);
box('Authors',56,526,500,83,'Wang Ruifan    1230027498\nLuo Weicheng    1230024266',17,white);
box('Session',56,647,500,41,'Group 23      18 December 2026',14,muted);

open(2,'We map 22 joint rotations and scale hip travel to each avatar’s leg length','E12. Mixamo Salsa Dancing, frames 74–103. Each avatar uses its original bones, clothing and skin weights.','results/defense/checks/avatars.csv and scripts/defense/loops.py. Original pixiv VRoid samples A, B and C.',['At 0:25 play transfer.mp4 for 7 seconds. If the film fails, compare the three poses here.']);
await motion(2,64,182,885,399,'Original avatars A, B and C executing the same frames');
['Avatar A','Avatar B','Avatar C'].forEach((t,i)=>label(66+i*294,596,293,t,sky));
box('Focus',982,200,233,104,'Follow the\nplanted foot',22,mint,true);
box('Coverage',982,351,237,78,'3,807 frames',23,white,true);
box('Clips',982,445,225,165,'We tested 15 motions on each of the 3 avatars.',18,muted);

open(3,'We varied bone lengths on Xbot and kept the motion and skin weights fixed','E1. Both views show short-leg Xbot running. The numbers describe the uncorrected height across five clips.','config/proportions.json and results/csv/real_e1.csv. The long-leg rig tests the opposite error. These variants share one mesh.');
await motion(3,64,183,692,409,'Xbot running with a gap below the feet, then grounded at the same scale');
label(66,605,343,'Before correction',orange);label(410,605,343,'After grounding',sky);
pair(203,'0.438 m above','Shorter legs leave an air gap under the shoes.',orange,807,397,29);
pair(410,'0.470 m below','Longer legs push the feet into the floor.',white,807,397,29);

open(4,'We detect support first, then recover forward travel and correct the foot position','E2. We use two-bone inverse kinematics. Inherited scale can change the length of the shin as the knee bends.','Report sections 3 and 5.2. scripts/defense/motion_plates.py. Two-bone CCD uses up to 20 iterations.');
note(188,'1   Detect support','Find a low foot whose height changes little between frames.');
note(341,'2   Recover hip motion','Use the median backward motion of the supporting foot to estimate forward travel.');
note(494,'3   Lock the ankle','Rotate the thigh and shin toward the ankle target. Then ground the lowest foot vertex.');
await motion(4,621,193,592,386,'Two-bone ankle lock applied to the Xbot walk');
label(618,594,598,'Xbot during a support interval',sky);

open(5,'We tested 94 configurations before adding the rolling anchor and checking how contact timing changes the score','E1–E4. A valid ankle score needs two consecutive frames of support on the same foot. H is character height.','results/csv/real_e1.csv through real_e4.csv. review/evidence/e1_coverage.csv and e4_frozen.csv.',['On the same 22 walk pairs, L4 drift was 0.04, 19.35 and 32.45 mm for standard, short and long legs. Only two pairs belong to all three masks.','Strict, default and loose gates give 11.074, 0.032 and 6.058 mm on the same eight pairs. Peak reach is 1.0722.','Pass to Luo at 3:35.'],false);
const counts=[['Experiment','Runs','Valid ankle scores']];
for(const [id,name] of ['E1   Body proportions','E2   Pipeline stages','E3   Lock strength','E4   Support thresholds'].entries()){
 const runs=await csv('results/csv/real_e'+(id+1)+'.csv');
 counts.push([name,String(runs.length),String(runs.filter(r=>Number.isFinite(Number(r.m2_foot_sliding))).length)]);
}
table(64,194,[312,95,226],[56,75,75,75,75],counts,-1,16);
box('Figure',747,200,467,45,'Standard Xbot across five clips',18,ink,true);
box('Result',746,273,469,70,'0.210 H to 0.0005 H',24,teal,true);
box('Caption',748,362,457,110,'Mean ankle travel during support fell after correction. The walk alone began at 0.786 H.',16,dim);
box('Undefined',747,495,458,133,'The two scaled running clips had no consecutive support pairs. Their ankle scores remain undefined.',16,ink);
box('Summary',65,581,639,63,'121 of 142 runs have a defined ankle score.',16,dim);

open(6,'The ankle can stay in place while the heel and toe rotate around it','E5. Short-leg Xbot, left foot. The values describe frames 7 to 8 in the walk. We measure median sole displacement.','results/defense/pairs.csv. Even vertex IDs estimate the shift. Odd IDs score drift. IDs can share positions.');
await motion(6,67,183,1146,334,'Fixed and rolling ankle targets on the same walk, with one shared camera');
label(63,525,576,'Fixed ankle',sky,20);label(641,525,576,'Rolling anchor',mint,20);
box('Fixed data',64,586,575,60,'Ankle  0.07 mm      Sole  14.09 mm',18,white,true,'center');
box('Rolling data',640,586,576,60,'Ankle  12.28 mm      Sole  1.44 mm',18,white,true,'center');

open(7,'We compare sole drift in millimetres per adjacent support pair on two rigs at three proportions','E5. The detector selects 80 pairs. We fit even vertex IDs and score odd IDs on the same skin. Some share positions.','Report Table 4 and results/defense/surface.csv. Film from results/defense/contact.mp4.',['At 4:35 play contact.mp4 for 20 seconds and narrate the blue and green bars. Resume this slide at 4:55.']);
const walks=await csv('results/defense/surface.csv');
const driftRows=[['Target timing','Pairs','Fixed (mm)','Rolling (mm)']];
for(const rig of ['Xbot','Soldier']){
 for(const [prop,tag] of [['standard','standard'],['chibi','short'],['longleg','long']]){
  const row=mode=>walks.find(r=>r.rig===rig&&r.motion==='walk'&&r.proportion===prop&&r.method===mode);
  driftRows.push([rig+' '+tag,row('ankle').pairs,...['ankle','roll'].map(m=>Number(row(m).sole_mm_per_pair).toFixed(2))]);
 }
}
table(64,194,[248,97,168,185],[54,56,56,56,56,56,56],driftRows,2,16);
box('Example scope',65,598,699,52,'The video shows the short-leg Xbot walk.',16,muted,true,'center');
box('Focus',809,201,403,76,'Short-leg Xbot',22,mint,true);
box('Cue',810,284,397,105,'Follow the sole through the eight pairs in the video.',18,white);
box('Mean',810,418,403,55,'Six-walk mean',18,muted,true);
box('Drift',809,484,407,79,'7.87 to 1.21 mm',28,mint,true);
box('Difference',810,573,404,55,'84.6% less drift per pair',17,white);

open(8,'We kept the poses fixed and changed only the rule for selecting support frames','E7. Each row gives the mean of six walk averages. The source rule uses heel or forefoot height on the standard rigs.','Report Table 6. results/defense/extension/rescore.csv and results/defense/surface.csv. The 165 pairs include three proportions of 55 source pairs.',[],false);
const sensitivity=[['Contact rule','Pairs','Fixed (mm)','Rolling (mm)','Less drift']];
const scores=await csv('results/defense/extension/rescore.csv');
for(const b of [0,10,20,30]){
 const group=(b?scores:walks).filter(r=>r.motion==='walk'&&(!b||Number(r.band_mm)===b));
 const x=mode=>group.filter(r=>r.method===mode);
 const [a,c]=['ankle','roll'].map(m=>avg(x(m).map(r=>Number(b?r.sole_mm:r.sole_mm_per_pair))));
 sensitivity.push([b?'Source within '+b+' mm':'Target detector',String(x('ankle').reduce((t,r)=>t+Number(r.pairs),0)),a.toFixed(2),c.toFixed(2),((1-c/a)*100).toFixed(1)+'%']);
}
table(64,201,[220,91,131,152],[56,64,64,64,64],sensitivity.map((r,i)=>[i?['','Target','Source 10 mm','Source 20 mm','Source 30 mm'][i]:'Timing',r[1],i?r[2]:'Fixed (mm)',i?r[3]:'Rolling (mm)']),3,15);
const chartText={typeface:'Arial',fontSize:'14pt',fill:ink};
box('Panel heading',684,190,536,43,'Reduction in sole drift',18,ink,true,'center');
s.charts.add('bar',{position:pos(686,238,528,278),hasLegend:false,
 barOptions:{direction:'column',grouping:'clustered',gapWidth:72},
 categories:['Target','10 mm','20 mm','30 mm'],plotAreaFill:paper,chartFill:paper,
 series:[{name:'Reduction in mean drift',values:sensitivity.slice(1).map(r=>parseFloat(r[4])/100),valuesFormatCode:'0.0%',fill:teal}],
 dataLabels:{showValue:true,position:'outEnd',numberFormatCode:'0.0%',numberFormatSourceLinked:false,textStyle:{...chartText,bold:true}},
 xAxis:{textStyle:chartText},yAxis:{min:0,max:1,majorUnit:.5,numberFormatCode:'0%',textStyle:{...chartText,fontSize:'12pt'}}});
box('Finding',66,546,1148,62,'At 20 mm, the measured improvement falls from 84.6% to 5.8%.',22,teal,true);
box('Limits',66,610,1148,44,'Both rules infer contact from geometry. Independent observers have yet to label these frames.',16,dim);

open(9,'The green runner uses sustained height from the source motion to preserve flight','E9. We measured height on 8 Xbot and 6 Soldier run frames above 5 mm. The images show standard Xbot at 24 fps.','Report Tables 5 and 8. results/defense/checks/flight_transfer.csv and extension/release.csv. Source height determines both the target and the score.',['On frame 5 the source clearance is 94.35 mm. The fit reduces knee-angle second differences in five of six walks.']);
await motion(9,64,184,654,388,'Standard Xbot running with per-frame grounding and with source clearance');
label(64,594,326,'Always grounded',sky);label(392,594,326,'Flight preserved',mint);
box('Flight',754,192,454,55,'Source height retained',20,mint,true);
box('Scores',754,262,458,96,'94.4% on Xbot\n94.6% on Soldier',23,white,true);
box('Knee',754,391,458,47,'Smoother releases in walking',19,sky,true);
box('Cost',754,457,454,182,'Knee RMS fell from 7.69 to 6.83 degrees per frame squared. Hand and foot error rose from 0.319% to 0.435% of height.',16,muted);

open(10,'We tested whether selected forearm and hand triangles intersect the torso','E8–E11. On short-leg Soldier the wider limit cleared all 25 flagged walk frames. The comparison uses standard Soldier.','review/evidence/surface_check.csv and results/defense/checks/mesh_guard.csv and holdout.csv. A larger correction may erase intentional contact.');
table(64,192,[154,147,173,159],[56,68,68,68,68],[['Method','Wrist limit','Hit frames','Peak shift'],['Original','None','114 / 249','0 mm'],['Capsule','40 mm','81 / 249','39.83 mm'],['Mesh','40 mm','74 / 249','39.98 mm'],['Mesh','125 mm','0 / 249','107.04 mm']],3,15);
await motion(10,722,189,493,305,'Standard Soldier before arm correction and after mesh correction with a 125 mm limit');
label(719,511,249,'Input',orange,16);label(971,511,247,'125 mm limit',mint,16);
box('Depth',64,546,637,98,'Capsules reduced mean penetration depth from 3.34 to 1.26 mm.',16,white);
box('Holdout',718,569,496,86,'Hits remained in 3 of 183 held-out frames, all during Sprint.',16,sky,true);

open(11,'A transparent part of the dancer’s clothing extended below the shoes','E12. Avatar A, Salsa frames 88–101. We used the same camera for both views. The mean covers all 121 frames.','results/defense/checks/avatars.csv and shoe_A.csv, shoe_B.csv and shoe_C.csv. At frame 92 the gap fell from 55.19 mm to zero by construction.');
await motion(11,64,189,825,334,'Matching shoe views with a gap above the shadow and with the visible sole grounded');
label(62,541,412,'Lowest mesh point',orange);label(475,541,414,'Visible shoe vertices',mint);
box('Gap',916,198,296,61,'51.43 mm',28,orange,true);
box('Before',916,268,293,82,'Mean gap with the old solver',16,muted);
box('After',915,369,295,59,'Under 0.1 mm',24,mint,true);
box('Method',916,442,285,130,'Mean gap after fitting the visible soles',16,white);
box('Caveat',64,605,1150,49,'Shin or shoe intersections across 121 frames each     A  30/121     B  38/121     C  29/121',17,white,true);

open(12,'The sole slides less when the detectors agree and slightly more on the extra pairs selected by source timing','E7. The 20 mm source rule selects 165 pairs. The target detector selects the same 71 plus 9 others.','review/evidence/overlap.csv. Report Table 6 and section 7. Each value averages six walk means.');
table(64,199,[288,100,169,181],[56,81,81],[['Contact frames','Pairs','Fixed (mm)','Rolling (mm)'],['Both detectors','71','5.50','0.87'],['Source only','94','39.47','41.00']],1,16);
box('Takeaway',64,473,733,116,'Measure the sole and report which frames count as support.',24,mint,true);
box('Next',844,209,368,58,'Next test',22,sky,true);
box('Action',844,284,367,211,'Ask independent observers to mark heel and toe contact on new walks, then score the same poses again.',18,white);
box('Thanks',844,546,360,75,'Questions?',31,mint,true);
await fs.writeFile(path.join(dir,'media.json'),JSON.stringify(media));
const candidatePath=path.join(draft,'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
const {execFileSync}=await import('node:child_process');
execFileSync(process.env.RUNTIME_PYTHON,['docs/chart_source.py',candidatePath]);
const version=process.argv[4]||'v1';
const finalPath=path.join(final,version+'.pptx');
const owners=[5,7,8,10,12];
const validate=async()=>await finalizePresentation({
 explicitTotalSlideCount:12,workspaceDir:dir,candidatePath,finalPath,
 pythonExecutable:process.env.RUNTIME_PYTHON,integrityValidatorPath:helper('inspect_presentation_package_integrity.py'),
 layoutValidatorPath:helper('inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12191695,6858000','--validate-bullet-geometry',...owners.flatMap(i=>['--require-native-table-slide',String(i)])],
 requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[8],fontPolicy,
 verifyArtifactToolImport:true,receiptPath:path.join(draft,version+'.validation.json')});
let file=candidatePath;
try{await validate();file=finalPath}catch(e){console.error(String(e).slice(0,4000));process.exitCode=1;}
const saved=await PresentationFile.importPptx(await FileBlob.load(file));
for(const [i,sl] of saved.slides.items.entries()){
 const im=await saved.export({slide:sl,format:'png',scale:1});
 await fs.writeFile(path.join(draft,'page'+(i+1)+'.png'),new Uint8Array(await im.arrayBuffer()));
}
console.log(file);
