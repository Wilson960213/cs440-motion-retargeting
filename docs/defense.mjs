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
const values=[['Proportions','Valid clips','Walk pairs','Before / H','After / H']];
for(const [i,p] of ['standard','chibi','longleg'].entries()){
 const row=['Standard','Short legs','Long legs'][i];
 const group=level=>e1.filter(r=>r.proportion===p&&r.level===level).map(r=>Number(r.m2_foot_sliding)).filter(Number.isFinite);
 const pairs=(await csv('review/evidence/e1_coverage.csv')).find(r=>r.proportion===p&&r.motion==='walk'&&r.level==='L0_naive').pairs;
 values.push([row,String(group('L0_naive').length),pairs,...['L0_naive','L4_full'].map(l=>avg(group(l)).toFixed(4))]);
}

page(1,'','','',['Watch the shoe as this dancer turns. If the ankle stays in place, can the shoe still slide? We transferred a Mixamo dance to VRoid avatars and used two test rigs to investigate that question.'],['Group 23. Cover still from scripts/defense/shoe_visibility.py, salsa frame 50 at −42 degrees. VRoid AvatarSample B by pixiv. Salsa Dancing from Mixamo.']);
await pic('B_50_-42.png',576,0,704,720,'Original VRoid avatar B performing the Mixamo salsa step');
box('Course',55,66,500,41,'CS440    COMPUTER GRAPHICS',14,sky,true);
box('Title',51,175,522,152,'Motion retargeting\nfor VRoid avatars',39,white,true);
box('Subtitle',54,365,479,118,'Why does a shoe slide when\nthe ankle stays still?',22,mint,true);
box('Authors',56,532,500,79,'Wang Ruifan    1230027498\nLuo Weicheng    1230024266',16,white);
box('Session',56,644,500,38,'Group 23      18 December 2026',14,muted);

page(2,'How does a Mixamo dance reach a VRoid avatar?','We copy rotations at 22 joints and scale hip movement to match the new leg length','E12. Salsa frame 92 on pixiv Avatar A. The video also shows Avatar B. We tested all three original avatars.',
 ['At 0:30 play transfer.mp4 for 7 seconds. Watch the source skeleton and avatar A turn together. Then avatar B performs the same dance. If playback fails, trace the two feet in the still.','We tested 15 motions on each of three original VRoid avatars. The 3,807 frames let us check joint rotations and shoe height. We still need viewers to judge whether the turns look natural.'],['results/defense/checks/avatars.csv. scripts/portfolio/transfer.py. The opening uses frames 0–119 and 240–329 of results/portfolio/portfolio_demo.mp4.']);
box('Motion source',64,182,360,41,'Mixamo skeleton',18,mint,true,'center');
box('Target rig',449,182,360,41,'VRoid avatar A',18,white,true,'center');
await pic('source92left',64,225,360,405,'Mixamo salsa skeleton at frame 92');
await pic('source92right',449,225,360,405,'Avatar A in the same salsa pose, frame 92');
box('Action',872,204,340,59,'Watch the turn',23,mint,true);
box('Clip cue',873,274,343,105,'Follow the planted shoe as the dancer changes direction.',18,white);
box('Transfer',872,415,345,60,'3,807 frames',27,sky,true);
box('Scope',873,493,333,126,'We checked 15 motions on each of 3 original VRoid avatars.',18,muted);

page(3,'Changing leg length moves the feet off the floor','We varied bone lengths on Xbot while keeping the motion and skin weights fixed','E1. Both images show short-leg Xbot at run frame 16. The numbers are averages before correction across five clips at 24 fps.',
 ['The dance showed a use case. For a controlled test we changed selected bone lengths on Xbot. The short setting halves the thigh and shin. The long setting increases them by 50 and 55 percent.','Copying the same rotations leaves an air gap or sends the soles into the floor. After grounding, the mean short-leg gap falls below 0.1 millimetres by construction.'],['Report sections 3 and 5.1. config/proportions.json. results/csv/real_e1.csv.']);
await pic('short_before',64,182,332,415,'Short-leg Xbot above the floor on run frame 16');
await pic('short_after',416,182,332,415,'Short-leg Xbot after grounding on run frame 16');
box('Before height',64,607,332,42,'Before correction',16,orange,true,'center');
box('After height',416,607,332,42,'After grounding',16,sky,true,'center');
pair(209,'0.438 m above','Short legs leave a gap above the floor.',orange,803,400,29);
pair(410,'0.470 m below','Long legs push the feet into the floor.',white,803,400,29);

page(4,'A fixed ankle still lets the foot rotate','After adjusting hip motion, we use two-bone inverse kinematics for the ankle, then set sole height','E5. Left foot of short-leg Xbot, frames 7 to 8. Both measurements cover the same pair of frames.',
 ['L1 shifts root height. L2 estimates horizontal travel from the median movement of the supporting foot. L3 runs iterative two-bone CCD. L4 sets height from the skinned foot.','Either foot can qualify relative to the lower foot. Both can qualify together. The speed test uses vertical change per frame.'],['Report sections 3.2–3.4 and section 5.5. src/retarget/real_pipeline.py. scripts/defense/study.py.']);
await pic('shoe',64,186,441,329,'Fixed ankle treatment');
await pic('roll',516,186,441,329,'Rolling target treatment');
box('Fixed label',65,527,435,130,'Fixed ankle\nAnkle travel 0.07 mm\nSole drift 14.09 mm',18,sky,true,'center');
box('Rolling label',520,527,433,130,'Rolling anchor\nAnkle travel 12.28 mm\nSole drift 1.44 mm',18,mint,true,'center');
box('Methods',988,202,229,357,'As the foot rolls, the sole moves around the ankle.\n\nWe move the ankle target in the opposite direction to steady the shoe.',17,white);

page(5,'What did we test across 94 configurations?','We ran 142 trials on Xbot using walking, running, idle, nodding and head shaking','E1 repeats part of E2. E3 adds 8 configurations and E4 adds 11. The ankle score needs consecutive support frames.',
 ['The clips are walk, run, idle, agree and head shake. The proposed jumps, turns and waves remain untested on this rig.','For each foot, sum horizontal ankle distances over consecutive support frames and divide by H. Average defined clips equally. Without a pair the score is undefined.','Hand over to Luo. Ask how much of the measured improvement follows directly from the constraint.'],['Report section 4. review/evidence/e1_coverage.csv and review/CS440_Review.md section 3.1.'],false);
table(64,201,[335,155,181],[66,76,76,76,76],[['Experiment','Runs','Valid m2'],['E1   Proportions','45','39'],['E2   Ablation','75','65'],['E3   Lock strength','10','5'],['E4   Thresholds','12','12']]);
box('Panel heading',791,202,415,50,'What each score measures',20,ink,true);
for(const [i,t] of ['Arm overlap with a torso capsule','Horizontal ankle travel in stance divided by height','Lowest foot vertex above or below the floor','Joint rotation and motion of the hands and feet'].entries()){
 box('Metric',788,278+i*87,51,45,'m'+(i+1),17,teal,true);
 box('Definition',845,278+i*87,370,82,t,16,ink);
}

page(6,'Ankle drift falls on the frames each rig selects','Short and long legs have four valid clips because running had no consecutive support frames','E1. Before and after refer to L0 and L4. We divide total ankle travel by height H, then average the valid clips.',
 ['Start with the standard row. The five-clip baseline mean is 0.210 H. Walking alone scores 0.786 H.','Run supplies no consecutive support pair on either stylized version. We then reused all 22 standard walk pairs on every rig. Only two pairs belong to all three masks. The 22-pair test includes times the stylized rigs may be swinging.'],['Report Table 2 and Figure 1. results/csv/real_e1.csv. review/evidence/e1_coverage.csv. results/defense/checks/e1_fixed.csv.'],false);
table(64,194,[284,140,208,255,263],[63,75,75,75],values,1,19);
box('Walking example',65,520,1145,63,'Standard Xbot averaged 0.210 H. Its walk alone scored 0.786 H.',23,teal,true);
box('Coverage',66,593,1150,48,'After correction on the same 22 walk pairs, mean drift was 0.04, 19.35 and 32.45 mm per pair in row order.',17,dim);

page(7,'Avoiding an arm collision can move the wrist 10.7 cm','The capsule model cut mean overlap depth from 3.34 to 1.26 mm. We also counted frames with collisions','E8 and E10–E11. A hit means selected triangles intersect at a sampled frame. These checks exclude other body regions.',
 ['At the same 40 mm wrist limit, the mesh search leaves 74 hit frames compared with 81 for the capsule method. At 125 mm, it clears the selected regions on all 249 frames.','Short-leg Soldier goes from 25 of 25 to zero at the wider limit. A wrist moves as far as 107.04 mm. Three of 183 held-out frames still have intersections, all in Sprint. Protect intentional hand contact.'],['Report Table 7 and section 6. review/evidence/surface_check.csv. results/defense/checks/mesh_guard.csv and holdout.csv.']);
table(64,192,[218,161,203,176],[56,68,68,68,68],[['Method','Wrist limit','Hit frames','Peak shift'],['Original','None','114 / 249','0 mm'],['Capsule','40 mm','81 / 249','39.83 mm'],['Mesh','40 mm','74 / 249','39.98 mm'],['Mesh','125 mm','0 / 249','107.04 mm']],3,17);
box('Budget',852,206,355,59,'A wider limit',23,mint,true);
box('Soldier',852,284,359,126,'For short-leg Soldier, all 25 walk frames had hits at 40 mm. None did at 125 mm.',18,white);
box('Cost',852,421,354,115,'The hand could lose contact with an object it should touch.',18,orange,true);
box('Holdout',66,567,1142,78,'On two held-out motions, 3 of 183 frames still had hits. All three came from Sprint.',20,sky,true);

page(8,'Grounding every frame removes the airborne phase','Blue keeps a foot on the floor. Green preserves the gap when both feet lift off','E9. Standard Xbot at run frame 5. Eight Xbot frames and six Soldier frames exceed 5 mm. We have no independent contact labels.',
 ['E2. Recovering root travel reduced mean m2 from 0.1589 to 0.0497 H across 13 valid cells. Ankle locking reduced it to 0.0007 H.','Compare the blue and green standard Xbot runs at frame 5. The source clearance is 94.35 mm. We ignore isolated peaks and any source support flag.','The source clips provide eight and six candidate frames above five millimetres. The ratios describe transferred height, and we have no measure of contact accuracy. We reuse each source at three proportions. Neither clip supplies independent labels.'],['Report Tables 3 and 6, section 6. results/defense/checks/flight_transfer.csv and flight_frames.csv.']);
await pic('std_floor',64,185,332,385,'Standard Xbot grounded at every frame, including run frame 5');
await pic('std_lift',416,185,332,385,'At frame 5 both feet are airborne with 94.35 mm of clearance');
box('Grounded',64,586,332,56,'Always grounded',17,sky,true,'center');
box('Airborne',416,586,332,56,'Source height',17,mint,true,'center');
box('Flight caption',799,208,406,93,'Share of mean clearance retained during the run',22,white,true);
box('Xbot flight',800,333,407,63,'94.4%   Xbot',29,mint,true);
box('Soldier flight',800,420,407,63,'94.6%   Soldier',29,mint,true);
box('Flight reference',801,522,390,105,'Grounding every frame kept about 0% of the original clearance in both runs.',17,muted);

page(9,'Why did the dancer float above the floor?','The solver used the bottom of a transparent clothing mesh. We switched to the soles of the shoes','E12. We still found intersections between the left and right shoes or shins in 30 of 121 frames. Frame 92 had none.',
 ['On the left, the solver grounds a hidden piece of clothing. The dancer still floats. On the right we use the vertices of her shoes. On frame 92, the gap falls from 55.19 mm to zero by construction. The numbers on the right average all 121 frames.','Moving both legs vertically cannot resolve a collision between them. The next demo checks sideways slip.','Backup for E4 on Xbot. Strict, default and loose gates yield 11.074, 0.032 and 6.058 mm on the same eight pairs. Peak reach is 1.0722. We have no independent contact labels.'],['results/defense/checks/avatars.csv. scripts/defense/shoe_visibility.py. results/defense/checks/shoe_A.csv. review/evidence/e4_frozen.csv.']);
box('Before',64,193,353,42,'Original grounding',17,orange,true,'center');
box('After',441,193,353,42,'Shoe-based grounding',17,mint,true,'center');
await pic('before_92.png',64,241,353,313,'Both shoes are above their shadows, with a minimum gap of 55.19 mm');
await pic('after_92.png',441,241,353,313,'Same pose and camera. The lowest sole now meets the floor.');
box('Pose',64,575,730,64,'Avatar A, salsa frame 92',17,muted,true,'center');
box('Statistic',832,194,380,70,'Mean gap over 121 frames',19,white,true);
pair(278,'51.43 mm','The clothing reached the floor while the shoes floated above it.',orange,832,377,29);
pair(465,'Under 0.1 mm','Fitting the soles fixes height. The foot can still slide sideways.',mint,832,378,25);

page(10,'How much does the rolling anchor reduce sliding?','We kept the poses fixed and changed the rule for choosing which frames count as contact','E5 and E7. The table uses target timing. Each comparison gives equal weight to the six walks, regardless of pair count.',
 ['At 6:25 point to the highlighted short-leg Xbot row. The film shows these eight pairs. At 6:40 play contact.mp4 for 20 seconds and return at 7:00.','Follow the sole as the ankle turns. We estimate foot roll with one group of vertices and measure drift with another. The two groups share the same skinning.','The target detector selects 80 pairs. Source timing uses heel or forefoot proximity within 20 mm, giving 55 source pairs at three proportions. The two rules score the same poses. Neither gives independent contact labels.'],['Report Tables 4 and 6. results/defense/pairs.csv, surface.csv and extension/rescore.csv, band_mm 20.']);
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
box('Window A',809,201,404,46,'Target timing, 80 pairs',18,white,true);
box('Target mean',809,257,408,57,'7.87 to 1.21 mm',25,mint,true);
box('Target change',810,321,404,53,'84.6% less sole drift per pair',17,mint);
box('Window B',809,411,405,46,'Source timing, 165 pairs',18,white,true);
box('Source mean',809,467,409,57,'24.41 to 23.01 mm',25,sky,true);
box('Source change',810,531,404,53,'5.8% less sole drift per pair',17,sky);

page(11,'Smoother knee motion changes the original pose','We spread the correction across two frames on either side of each support period','E6. The image shows one release on short-leg Soldier. The numbers summarize six walks at 24 fps.',
 ['Point to the left knee as the foot comes free. The green pose spreads the correction across adjacent frames.','We measure RMS second differences of knee angles. Five walks improved. Standard Soldier showed slightly higher knee variation and sole drift.'],['Report Table 5. results/defense/extension/release.csv and legs.csv.']);
await pic('results/defense/extension/knee.jpg',64,189,730,411,'Frame six after a hard release and a temporal fit');
pair(207,'7.69 to 6.83','RMS change in knee angular velocity (degrees per frame squared)',mint,837,382,29);
pair(408,'0.319% to 0.435%','Hand and foot deviation from the initial pose, relative to body height',orange,837,385,24);

page(12,'A stationary ankle can hide a sliding shoe','Sole drift fell where the two rules agreed on contact and rose on the extra pairs from source timing','E7. The source rule selected 165 pairs. The target rule selected the same 71 plus 9 others. Neither rule provides human labels.',
 ['Answer the opening question. A foot can rotate about a fixed ankle. Tracking the sole exposes the slip.','Across the 71 shared pairs, drift fell from 5.50 to 0.87 mm. Across 94 extra pairs from source timing it rose from 39.47 to 41.00 mm. The next check is independent heel and toe labels. Invite questions.'],['Report Table 6. review/evidence/overlap.csv, 20 mm. Six cases with equal weight. Group 23. github.com/Wilson960213/cs440-motion-retargeting/pull/9']);
table(64,206,[258,100,173,195],[65,91,91],[['Contact rule','Pairs','Fixed (mm)','Rolling (mm)'],['Both rules','71','5.50','0.87'],['Source only','94','39.47','41.00']],1,18);
box('Measure',66,473,719,70,'Mean sole drift per frame pair across six walks',17,muted);
box('Additional pairs',841,207,365,59,'Why only 5.8%?',24,sky,true);
box('Explanation',843,283,357,161,'Source timing adds 94 pairs. On those frames the shoe moves slightly farther with the rolling anchor.',18,white);
box('Next step',843,455,363,165,'We still need two independent observers to label heel and toe contact.',17,muted);
box('Thanks',64,565,729,68,'Questions?',31,mint,true);
const candidatePath=path.join(draft,'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
const version=process.argv[4]||'v1';
const finalPath=path.join(final,version+'.pptx');
const owners=[5,6,7,10,12];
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
