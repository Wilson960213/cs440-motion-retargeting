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

page(1,'','','',['If a dancer changes costume, we keep the choreography. What if her legs become half as long? We want one performance to work across several versions of the same avatar.','The original avatar is a VRoid sample. We changed its rest mesh and joint positions to create the two smaller designs.'],['Group 23. AvatarSample A by pixiv, Mixamo motion. scripts/portfolio/avatar_variants.py.']);
await pic('hero.png',485,28,792,660,'One VRoid avatar in original, mini and chibi proportions, all performing the same move');
box('Course',53,69,418,43,'CS440    COMPUTER GRAPHICS',14,sky,true);
box('Title',48,184,430,191,'One dancer,\nthree styles',42,white,true);
box('Subtitle',52,389,418,106,'Motion retargeting from\nMixamo to VRoid',21,mint,true);
box('Authors',54,531,427,80,'Wang Ruifan    1230027498\nLuo Weicheng    1230024266',16,white);
box('Session',54,643,421,38,'Group 23      18 December 2026',14,muted);

page(2,'Can one dance fit three versions of a character?','We map the Mixamo performance onto a VRoid avatar and adapt it to two smaller builds','E12 covers the three original VRoid models. The mini and chibi designs share Avatar A’s mesh topology and weights.',
 ['Play portfolio_demo.mp4 once for 15 seconds. First, follow the source joints and the avatar on the right. The three versions then share a beat. The second dancer is Avatar B.','We transferred 22 joint rotations and adjusted hip travel for leg length. Our check covers three original avatars and 15 clips each. It checks the transfer math. A viewer still has to judge the result.'],['results/defense/checks/avatars.csv. scripts/portfolio/transfer.py. Native VRoid samples A, B and C.']);
await pic('results/portfolio/source_target.jpg',64,191,750,422,'The Mixamo skeleton and the VRoid dancer at the same instant');
box('Action',850,202,360,60,'Watch the feet',25,mint,true);
box('Clip cue',851,278,351,110,'The beat stays the same. Shorter legs change where the shoes land.',18,white);
box('Transfer',851,419,347,67,'22 joints',27,sky,true);
box('Scope',852,492,353,125,'We checked 15 clips on each of 3 VRoid avatars, covering 3,807 frames.',17,muted);

page(3,'Short legs float and long legs sink','We use Xbot to isolate the effect of proportions while keeping the motion and skin weights fixed','E1. The image compares one short-leg pose before and after correction. The mean gaps cover five Xbot clips at 24 fps.',
 ['The dance showed a use case. For a controlled test we changed selected bone lengths on Xbot. The short setting halves the thigh and shin. The long setting increases them by 50 and 55 percent.','Copying the same rotations leaves an air gap or sends the soles into the floor. After grounding, the mean short-leg gap falls below 0.1 millimetres by construction.'],['Report sections 3 and 5.1. config/proportions.json. results/csv/real_e1.csv.']);
await pic('height',64,178,690,453,'Short-leg Xbot floating before correction and grounded after L4');
pair(209,'0.438 m above','Mean sole height for short legs before correction',orange,803,400,29);
pair(410,'0.470 m below','Mean penetration for long legs before correction',sky,803,400,29);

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

page(7,'Keeping arms clear can move the hands too far','The capsule method cut mean depth from 3.34 to 1.26 mm. We then checked the actual arm and torso surfaces','E8 and E10–E11. A hit means selected triangles intersect at a sampled frame. These checks exclude other body regions.',
 ['At the same 40 mm wrist limit, the mesh search leaves 74 hit frames compared with 81 for the capsule method. At 125 mm, it clears the selected regions on all 249 frames.','Short-leg Soldier goes from 25 of 25 to zero at the wider limit. A wrist moves as far as 107.04 mm. Three of 183 held-out frames still have intersections, all in Sprint. Protect intentional hand contact.'],['Report Table 7 and section 6. review/evidence/surface_check.csv. results/defense/checks/mesh_guard.csv and holdout.csv.']);
table(64,192,[218,161,203,176],[56,68,68,68,68],[['Method','Wrist limit','Hit frames','Peak shift'],['Original','None','114 / 249','0 mm'],['Capsule','40 mm','81 / 249','39.83 mm'],['Mesh','40 mm','74 / 249','39.98 mm'],['Mesh','125 mm','0 / 249','107.04 mm']],3,17);
box('Budget',852,206,355,59,'A wider limit',23,mint,true);
box('Soldier',852,284,359,126,'Short-leg Soldier went from 25 hits in 25 walk frames to zero.',18,white);
box('Cost',852,421,354,115,'Moving a wrist by 10.7 cm could break a deliberate touch.',18,orange,true);
box('Holdout',66,567,1142,78,'On two held-out motions, 3 of 183 frames still had hits. All three came from Sprint.',20,sky,true);

page(8,'Forcing the feet to the floor erases clearance','Blue forces contact in every frame. Green transfers the source height when the feet stay above the floor','E9. Eight Xbot frames and six Soldier frames exceed 5 mm. We have no independent contact labels.',
 ['E2. Recovering root travel reduced mean m2 from 0.1589 to 0.0497 H across 13 valid cells. Ankle locking reduced it to 0.0007 H.','Compare the blue and green short-leg runs at frame 5. The source clearance is 94.35 mm. We ignore isolated peaks and any source support flag.','The source clips provide eight and six candidate frames above five millimetres. The ratios describe transferred height, and we have no measure of contact accuracy. We reuse each source at three proportions. Neither clip supplies independent labels.'],['Report Tables 3 and 6, section 6. results/defense/checks/flight_transfer.csv and flight_frames.csv.']);
await pic('flight',64,183,683,445,'Blue grounds every frame. Green retains 94 millimetres of source clearance in this pose.');
box('Flight caption',799,208,406,93,'Share of mean clearance retained during the run',22,white,true);
box('Xbot flight',800,333,407,63,'94.4%   Xbot',29,mint,true);
box('Soldier flight',800,420,407,63,'94.6%   Soldier',29,mint,true);
box('Flight reference',801,522,390,105,'L4 kept about 0% on both clips. This test uses the source height as the reference.',17,muted);

page(9,'An invisible layer held the dancer above the floor','The mesh for the shorts continued below the shoes even where its texture was transparent','E12. Avatar A, Salsa. Both images show frame index 70. The mean covers 121 frames before the body clearance check.',
 ['On the left, the solver grounds a hidden piece of clothing. The dancer still floats. On the right we use the vertices of her shoes. The zero follows directly from fitting those vertices.','This is a height repair. We still need to check sideways slip, which is the next demo.','Backup for E4 on Xbot. Strict, default and loose gates yield 11.074, 0.032 and 6.058 mm on the same eight pairs. Peak reach is 1.0722. We have no independent contact labels.'],['results/defense/checks/avatars.csv. scripts/portfolio/avatar_variants.py. review/evidence/e4_frozen.csv.']);
await pic('shoePair.png',64,187,731,411,'At the same point in the salsa, a shoe floats above its shadow on the left and meets the floor on the right');
box('Before',65,604,356,46,'Original grounding',16,orange,true,'center');
box('After',433,604,359,46,'Shoe-based grounding',16,mint,true,'center');
pair(206,'51.43 mm','Mean absolute gap under the shoes with the original method',orange,832,370,30);
pair(420,'Under 0.1 mm','Fitting the sole fixes height. The shoe can still slide sideways.',mint,832,376,25);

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

page(12,'The dance transfers, but contact needs a closer look','We kept the poses fixed and separated the pairs that both timing rules selected','E7. The source selects 55 pairs, each used at three proportions. Neither rule supplies independent labels.',
 ['Close on the two rows. The 71 shared pairs improve, but the additional 94 source-only pairs get slightly worse.','The target-only group contributes another nine pairs. Each case has equal weight. E5 has just five running pairs. Invite questions about measurement and trade-offs.'],['Report Table 6. review/evidence/overlap.csv, 20 mm. Group 23. github.com/Wilson960213/cs440-motion-retargeting/pull/9']);
table(64,200,[263,99,148,169],[59,83,83],[['Scoring window','Pairs','Fixed (mm)','Rolling (mm)'],['Both rules','71','5.50','0.87'],['Source only','94','39.47','41.00']],1,17);
await pic('results/portfolio/avatar_trio.jpg',768,200,444,250,'The same avatar dancing with three different builds');
box('Next step',66,463,1145,73,'Next we need two observers to mark heel and toe contact independently.',19,white);
box('Thanks',65,543,860,64,'Questions?',30,mint,true);
box('Team',67,612,1055,38,'Wang Ruifan and Luo Weicheng     /     CS440 Group 23',15,muted);
const candidatePath=path.join(draft,'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
const version=process.argv[4]||'v1';
const finalPath=path.join(final,version+'.pptx');
const owners=[5,6,7,12];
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
