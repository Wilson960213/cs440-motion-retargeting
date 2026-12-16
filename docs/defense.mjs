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
const source=process.argv[3]||path.join(dir,'source.pptx');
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
const timing=['0:00–0:25','0:25–1:10','1:10–2:10','2:10–2:50','2:50–3:35','3:35–4:20','4:20–5:00','5:00–5:45','5:45–6:25','6:25–7:55','7:55–8:45','8:45–9:10'];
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
async function pic(file,x,y,w,h,alt){
 const blob=await fs.readFile(file.includes('/')?file:path.join(art,file.endsWith('.png')?file:file+'.jpg'));
 s.images.add({blob,contentType:file.endsWith('png')?'image/png':'image/jpeg',alt,fit:'contain',position:pos(x,y,w,h)});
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
const e1=await csv('results/csv/real_e1.csv');
const avg=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
const values=[['Proportions','Clips','Walk pairs','L0 drift / H','L4 drift / H']];
for(const [i,p] of ['standard','chibi','longleg'].entries()){
 const row=['Standard','Short legs','Long legs'][i];
 const group=level=>e1.filter(r=>r.proportion===p&&r.level===level).map(r=>Number(r.m2_foot_sliding)).filter(Number.isFinite);
 const pairs=(await csv('review/evidence/e1_coverage.csv')).find(r=>r.proportion===p&&r.motion==='walk'&&r.level==='L0_naive').pairs;
 values.push([row,String(group('L0_naive').length),pairs,...['L0_naive','L4_full'].map(l=>avg(group(l)).toFixed(4))]);
}

page(1,'','','',['Ask the audience to follow the shoe when the same motion moves to a shorter body. The title image uses two actual Xbot poses.'],['Group 23, CS440 proposal. Blender render of walk frame 8 at two proportions.']);
await pic('cover',560,0,720,720,'Standard and short-leg Xbot in the same walking pose');
box('Course',55,67,494,44,'CS440    COMPUTER GRAPHICS',15,sky,true);
box('Title',49,183,508,284,'Motion Retargeting\nto Anime-Proportioned\nCharacters',33,white,true);
box('Authors',56,526,486,90,'Wang Ruifan    1230027498\nLuo Weicheng    1230024266',17,white);
box('Session',56,645,480,36,'Group 23      18 December 2026',14,muted);

page(2,'Shorter legs can leave both feet above the floor','We replayed the same joint rotations on a short-legged Xbot','E1. The render shows frame 8 of one walk. The mean covers all five Xbot clips at 24 fps.',
 ['Point to the orange character and its shadow. Then show the blue result after horizontal locking and root adjustment.','The older 30 fps walk demo uses milder proportions. Its mean gap is 0.370 m. This slide uses the full 24 fps L4 pipeline.'],['Report section 5.1, Table 2. results/csv/real_e1.csv. Rendered from the 24 fps E1 poses.']);
await pic('height',64,178,690,453,'Short-leg Xbot floating before correction and grounded after L4');
pair(213,'0.438 m','Mean gap before correction on the short-legged rig',orange,810,395,36);
pair(420,'Under 0.1 mm','Mean gap after L4 moves the lowest foot vertex to the floor',mint,810,398,28);

page(3,'We change the proportions before solving the pose','Each method starts with the same target skeleton for that proportion','E1–E4. Xbot has 67 bones and 49,112 triangles. The separate VRoid showcase demonstrates cross-rig transfer.',
 ['The white, blue and green poses share the same clip and frame. In the real GLB path we match short Mixamo names. The fallback uses a joint map.','Scaling a parent also scales its children. We compensate for the inherited scale along each local bone axis.'],['Report sections 3.1–3.2 and Table 1. config/proportions.json. Xbot walk frame 8 after L4.']);
await pic('ratios',64,178,664,450,'Standard, short-leg and long-leg variants in the same walk');
box('Rig text',779,204,435,58,'Three versions of Xbot',23,white,true);
box('Rig changes',779,285,420,142,'The short rig halves the upper and lower leg lengths. Its head scale rises to 1.9 times the original.',18,muted);
box('Long leg',779,471,420,124,'The long rig stretches the thigh by 50% and the shin by 55%.',18,mint,true);

page(4,'The ankle and the sole move differently','L1 shifts the hips. L2 restores forward travel. L3 locks the ankle. L4 grounds the sole','Short-leg Xbot, frames 7 to 8. We measured displacement on the left sole in this single step.',
 ['L1 shifts root height. L2 estimates horizontal travel from the median movement of the supporting foot. L3 runs iterative two-bone CCD. L4 sets height from the skinned foot.','Either foot can qualify relative to the lower foot. Both can qualify together. The speed test uses vertical change per frame.'],['Report sections 3.2–3.4 and section 5.5. src/retarget/real_pipeline.py. scripts/defense/study.py.']);
await pic('shoe',64,186,441,329,'Fixed ankle treatment');
await pic('roll',516,186,441,329,'Rolling target treatment');
box('Fixed label',65,541,435,91,'Fixed ankle\n14.09 mm of sole drift',19,sky,true,'center');
box('Rolling label',520,541,433,91,'Rolling anchor\n1.44 mm of sole drift',19,mint,true,'center');
box('Methods',988,202,229,357,'We adjust the hip and knee with two-bone IK. The foot can still rotate.\n\nThe rolling target offsets motion at the sole.',17,white);

page(5,'The baseline covers 94 distinct configurations','We ran 142 trials on five Xbot clips, including a walk, a run and three stationary clips','E1 is a subset of E2. E3 adds eight configurations and E4 adds eleven. H denotes character height.',
 ['The clips are walk, run, idle, agree and head shake. The proposed jumps, turns and waves remain untested on this rig.','For each foot, sum horizontal ankle distances over consecutive support frames and divide by H. Average defined clips equally. Without a pair the score is undefined.','Hand over to Luo. Ask how much of the measured improvement follows directly from the constraint.'],['Report section 4. review/evidence/e1_coverage.csv and review/CS440_Review.md section 3.1.'],false);
table(64,201,[335,155,181],[66,76,76,76,76],[['Experiment','Runs','Valid m2'],['E1   Proportions','45','39'],['E2   Ablation','75','65'],['E3   Lock strength','10','5'],['E4   Thresholds','12','12']]);
box('Panel heading',791,202,415,50,'What each score measures',20,ink,true);
for(const [i,t] of ['Arm overlap with a torso capsule','Total ankle travel during support, divided by H','Lowest foot vertex above or below the floor','Joint rotation and motion of the hands and feet'].entries()){
 box('Metric',788,278+i*87,51,45,'m'+(i+1),17,teal,true);
 box('Definition',845,278+i*87,370,82,t,16,ink);
}

page(6,'Ankle drift falls on each rig’s own support frames','Each rig selects its own support frames for the table. We also checked one shared set below','E1. L0 copies rotations. L4 adds travel, ankle locking and grounding. H denotes height. The 22 pairs come from standard Xbot.',
 ['Start with the standard row. The five-clip baseline mean is 0.210 H. Walking alone scores 0.786 H.','Run supplies no consecutive support pair on either stylized version. We then reused all 22 standard walk pairs on every rig. Only two pairs belong to all three masks. The 22-pair test includes times the stylized rigs may be swinging.'],['Report Table 2 and Figure 1. results/csv/real_e1.csv. review/evidence/e1_coverage.csv. results/defense/checks/e1_fixed.csv.'],false);
table(64,194,[284,140,208,255,263],[63,75,75,75],values,1,19);
box('Walking example',65,520,1145,63,'Standard Xbot averaged 0.210 H. Its walk alone scored 0.786 H.',23,teal,true);
box('Coverage',66,593,1150,48,'On the 22 standard walk pairs, L4 drift averaged 0.04, 19.35 and 32.45 mm per pair, in row order.',17,dim);

page(7,'Arm correction leaves some intersections','Short-leg Soldier, walk frame 6. We highlighted intersecting surfaces and limited hand motion to 40 mm','E8. We tested selected forearm, hand and torso triangles with skin weights above 0.5 across 249 frames.',
 ['The original leg pipeline leaves arm penetration unchanged. The image shows short-leg Soldier walking at frame 6, with 199 affected arm faces before and 95 after.','All 25 walking frames still contain intersections. A separate run frame reached zero in the selected regions. That single frame cannot establish whole-body clearance.'],['Report Table 7 and section 6. review/evidence/surface_check.csv. results/defense/extension/arms.csv.']);
await pic('collision_before.png',64,189,355,355,'Highlighted arm and torso intersections before correction');
await pic('collision_after.png',430,189,355,355,'Remaining intersections after an eight-degree change on both sides');
box('Before faces',65,561,352,62,'Before   199 arm faces',17,white,true,'center');
box('After faces',431,561,352,62,'After   95 arm faces',17,mint,true,'center');
pair(183,'3.34 to 1.26 mm','Mean depth of skin inside the torso capsule',mint,824,390,24);
pair(355,'114 to 81 frames','Short-leg Soldier still had intersections in 25 of 25 walking frames.',orange,824,398,24);
box('Hand displacement',824,555,396,85,'The largest hand shift was 39.83 mm.',16,white,true);

page(8,'Forcing the feet to the floor erases clearance','Blue forces contact in every frame. Green transfers the source height when the feet stay above the floor','E9. Eight Xbot frames and six Soldier frames exceed 5 mm. We have no independent contact labels.',
 ['E2. Recovering root travel reduced mean m2 from 0.1589 to 0.0497 H across 13 valid cells. Ankle locking reduced it to 0.0007 H.','Compare the blue and green short-leg runs at frame 5. The source clearance is 94.35 mm. We ignore isolated peaks and any source support flag.','The source clips provide eight and six candidate frames above five millimetres. The ratios describe transferred height, and we have no measure of contact accuracy. We reuse each source at three proportions. Neither clip supplies independent labels.'],['Report Tables 3 and 6, section 6. results/defense/checks/flight_transfer.csv and flight_frames.csv.']);
await pic('flight',64,183,683,445,'Blue grounds every frame. Green retains 94 millimetres of source clearance in this pose.');
box('Flight caption',799,208,406,93,'Share of mean clearance retained during the run',22,white,true);
box('Xbot flight',800,333,407,63,'94.4%   Xbot',29,mint,true);
box('Soldier flight',800,420,407,63,'94.6%   Soldier',29,mint,true);
box('Flight reference',801,522,390,105,'L4 kept about 0% on both clips. This test uses the source height as the reference.',17,muted);

page(9,'One measured pair gives a misleading zero','We rescored each result on the same eight pairs from the default detector','E4. Short-leg Xbot walk. The last column gives mean ankle motion per pair. E3 varied lock strength separately.',
 ['E3 varies a constant lock strength, so its near-linear response follows from interpolation.','E4 changes both speed and height thresholds. At the loosest setting the maximum reach ratio is 1.0722. Without independent labels we cannot tell which additional frames were truly airborne.'],['Report section 5.3. review/evidence/e4_frozen.csv. results/csv/real_e3.csv and real_e4.csv.'],false);
table(64,193,[238,239,193,154,326],[62,74,74,74],[['Gate','Speed / height','Pairs','m2','Fixed window (mm)'],['Strict','0.002 / 0.020','1','0','11.074'],['Default','0.008 / 0.035','8','0.000186','0.032'],['Loose','0.016 / 0.050','22','0.067886','6.058']],2,17);
box('Reach',65,516,1145,53,'At the loosest setting, the ankle target exceeded the leg’s reach.',22,teal,true);
box('Limits',66,590,1144,54,'The peak reach ratio was 1.0722. We need independent labels to identify false locks.',17,dim);

page(10,'The rolling anchor reduces mean sole drift','We measured the shoe surface on six walks and held the solved poses fixed for rescoring','E5 and E7. The image shows one short-leg walk. Each of the six cases contributes equally to both comparisons.',
 ['At 6:25 point to the blue ankle. At 6:40 switch to contact.mp4 for 20 seconds and return at 7:00.','On frames 7 to 8, the fixed ankle moves 0.07 mm while its sole moves 14.09 mm. The rolling ankle moves 12.28 mm and its sole moves 1.44 mm.','The image shows clip averages. The headline covers six walks. Distinct vertex subsets estimate and score the correction. Compare both windows.'],['Report Tables 4 and 6. results/defense/pairs.csv, surface.csv and extension/rescore.csv.']);
await pic('results/defense/comparison.jpg',64,189,730,411,'Orange original, blue fixed ankle, green rolling anchor');
box('Mean heading',838,193,378,80,'Mean sole drift per pair',20,white,true);
box('Fixed and rolling',838,281,384,77,'7.87 to 1.21 mm',26,mint,true);
box('Target timing',838,370,373,103,'84.6% less drift on 80 pairs from the target detector.',18,white);
box('Source timing',838,502,380,120,'5.8% less drift on 165 pairs using the source timing.',18,sky,true);

page(11,'A smoother knee release changes the pose','We fitted one offset per support period and adjusted two frames on either side','E6. The image shows one release on short-leg Soldier. The numbers summarize six walks at 24 fps.',
 ['Point to the left knee as the foot comes free. The green pose spreads the correction across adjacent frames.','We measure RMS second differences of knee angles. Five walks improved. Standard Soldier showed slightly higher knee variation and sole drift.'],['Report Table 5. results/defense/extension/release.csv and legs.csv.']);
await pic('results/defense/extension/knee.jpg',64,189,730,411,'Frame six after a hard release and a temporal fit');
pair(207,'7.69 to 6.83','Knee angle variation in degrees per frame squared',mint,837,382,29);
pair(408,'0.319% to 0.435%','End-effector error as a fraction of height',orange,837,385,24);

page(12,'Contact timing changes the measured benefit','We kept the poses fixed and separated the pairs that both timing rules selected','E7. The source selects 55 pairs, each used at three proportions. Neither rule supplies independent labels.',
 ['Close on the two rows. The 71 shared pairs improve, but the additional 94 source-only pairs get slightly worse.','The target-only group contributes another nine pairs. Each case has equal weight. E5 has just five running pairs. Invite questions about measurement and trade-offs.'],['Report Table 6. review/evidence/overlap.csv, 20 mm. Group 23. github.com/Wilson960213/cs440-motion-retargeting/pull/9']);
table(64,200,[330,112,178,193],[64,99,99],[['Scoring window','Pairs','Fixed (mm)','Rolling (mm)'],['Both rules','71','5.50','0.87'],['Source only','94','39.47','41.00']],1,18);
box('Closing label',915,203,282,68,'Next test',23,sky,true);
box('Next step',916,285,287,205,'Have two observers label heel and toe contact on unseen clips before comparing methods.',17,white);
box('Thanks',65,535,860,76,'Questions?',33,mint,true);
box('Team',67,612,1055,38,'Wang Ruifan and Luo Weicheng     /     CS440 Group 23',15,muted);
const candidatePath=path.join(draft,'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
const version=process.argv[4]||'v1';
const finalPath=path.join(final,version+'.pptx');
const owners=[5,6,9,12];
const validate=async()=>await finalizePresentation({
 explicitTotalSlideCount:12,workspaceDir:dir,candidatePath,finalPath,
 pythonExecutable:process.env.RUNTIME_PYTHON,integrityValidatorPath:helper('inspect_presentation_package_integrity.py'),
 layoutValidatorPath:helper('inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12191695,6858000','--validate-bullet-geometry',...owners.flatMap(i=>['--require-native-table-slide',String(i)])],
 requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[],fontPolicy,
 verifyArtifactToolImport:true,receiptPath:path.join(draft,version+'.validation.json')});
let file=candidatePath;
try{await validate();file=finalPath}catch(e){console.error(String(e).slice(0,4000));process.exitCode=1;}
const saved=await PresentationFile.importPptx(await FileBlob.load(file));
for(const [i,sl] of saved.slides.items.entries()){
 const im=await saved.export({slide:sl,format:'png',scale:1});
 await fs.writeFile(path.join(draft,'page'+(i+1)+'.png'),new Uint8Array(await im.arrayBuffer()));
}
console.log(file);
