// Optional editable rebuild. Requires the Codex node runtime with @oai/artifact-tool.
// Run from repo root with RUNTIME_NODE_MODULES pointing to its node_modules.
// This preview uses plain notes. The reviewed deck includes formatted notes.
import fs from "node:fs/promises";
import path from "node:path";
import {pathToFileURL} from "node:url";
const {PresentationFile,FileBlob}=await import(pathToFileURL(path.join(process.env.RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const source=path.resolve("docs/cs440_final_slides.pptx");
const deck=await PresentationFile.importPptx(await FileBlob.load(source));
const snapshot=(await deck.inspect({select:'$.slides[*]',include:['index','id','layout','elements.id','elements.kind','elements.text','elements.name','notes.text']})).records;
function makeSpeakerNotesParagraphs({cues,sources}){
  return ['Notes',...cues,'','','Sources',...sources].join('\n');
}
const data=await fs.readFile("results/defense/surface.csv","utf8");
const walks=data.trim().split(/\r?\n/).map(r=>r.split(',')).filter(r=>r[1]=='walk');
function mean(k,idx=7){let a=walks.filter(r=>r[3]==k);if(a.length!==6)throw Error('cases');return a.reduce((s,r)=>s+Number(r[idx]),0)/a.length}
let lo=mean('ankle').toFixed(2),hi=mean('roll').toFixed(2),gain=(100*(1-mean('roll')/mean('ankle'))).toFixed(1);
function edit(i,num,t){
 const el=snapshot[i-1].elements.find(r=>r.name==='TextBox '+num);
 if(!el)throw Error('shape '+i+' '+num);
 const sh=deck.resolve(el.id);
 sh.text.replace(el.text,t);

 if(i===12 && [6,17,19].includes(num))sh.text.fontSize=16;
 if(i===12 && num===24)sh.text.fontSize=14;
 if(num===1)sh.name="Title";
}
function notes(i,cues,sources){deck.slides.items[i-1].speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources})}
edit(6,1,"E1 shows near-zero ankle drift across all three proportions");
edit(8,1,"E2 separates root travel, ankle locking and grounding");
edit(4,18,"The 142 baseline runs cover 94 configurations, using joint trajectories and deformed mesh vertices. All sample at 24 fps.");
const desc=snapshot[3].elements.find(e=>e.name==='TextBox 12');
deck.resolve(desc.id).text.fontSize=14;
deck.resolve(desc.id).text.replace("20 iterations, 0.4 mm tolerance.","up to 20 iterations.");
deck.resolve(desc.id).text.replace("A foot supports when it is the lower foot, vertical speed < 0.008·H and height < 0.035·H.","A foot supports when its height above the lower foot is < 0.035·H and its per-frame vertical change is < 0.008·H; both feet can qualify in the same frame.");
edit(2,17,'Xbot.glb · 30 fps demo (mild chibi) · root grounding only');
edit(1,6,'142 baseline runs (94 distinct configurations) and four follow-up studies on contact and motion');
edit(5,20,'Arm chains (7 points/segment, 6 intervals from 15%) against a 3D torso capsule of radius 0.1705 m measured from spine-weighted skin; mean max overlap depth.');
edit(5,14,'own bone names — surveyed, not part of the quantitative sweep; VRoid showcase is separate');
edit(5,23,'Horizontal ankle displacement summed over consecutive stance pairs, divided by height, averaged over clips where defined.');
edit(5,30,'Thresholds calibrated on walk by probe_stance.py: v = 0.008, h = 0.035 (fractions of height). 142 runs over 94 configs: E1 45 · E2 75 · E3 10 · E4 12. run yields no consecutive stance pair on chibi/longleg — m2 is NaN, not zero. VRoid showcase is separate, not in E1–E8.');
edit(6,17,'Xbot.glb · 5 real clips · mean over defined clips · m2 = summed ankle displacement over consecutive stance pairs / height');
edit(9,8,'E4 · walk/chibi: default (0.008, 0.035) sits just before the cliff — at (0.016, 0.05) m2 jumps to 0.0679. Coverage: the strictest (0.002, 0.02) has 1 pair and m2 = 0, yet 11.074 mm on the default 8 pairs.');
let s=deck.slides.items[9];
for(let el of snapshot[9].elements.slice(4))deck.delete(el.id);
edit(10,1,'E5 shows how the sole can slide under a fixed ankle');
const img=await fs.readFile('results/defense/comparison.jpg');
s.images.add({blob:img,contentType:'image/jpeg',alt:'Same Xbot walk and chibi proportions in three measured conditions',fit:'contain',position:{left:60,top:128,width:739,height:416}});
function line(name,x,y,w,h,str,size,bold=false,color='#111111'){
 let sh=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',style:'solid',width:0}});
 sh.text=str;
 sh.text.style={typeface:'Arial',fontSize:size+'pt',bold,color,verticalAlignment:'top',insets:{left:0,right:0,top:0,bottom:0},wrap:'square'};
}
line('Panel heading',835,137,390,39,'Mean sole drift per frame pair',17,true);
line('Fixed ankle',835,206,380,35,'Fixed ankle',16);
line('Baseline drift',835,239,360,57,lo+' mm',29,true);
line('Rolling anchor',835,327,380,35,'Rolling anchor',16);
line('New drift',835,362,360,57,hi+' mm',29,true,'#006956');
line('Population',835,440,380,105,'Drift fell by '+gain+'% on 80 detected support pairs. Each of the six walks has equal weight.',14);
line('Interpretation',60,570,1150,76,'Using the standard rigs’ contact times, drift fell by 5.8% across 165 frame pairs.',16);
notes(10,['Play the 20-second contact.mp4. The picture shows one chibi walk. The means on the right cover all six walking cases.','On frames 7 to 8, the fixed ankle moves only 0.07 mm while its sole moves 14.09 mm. Allowing 12.28 mm at the ankle leaves 1.44 mm at the sole.','We use the same 80 detected support pairs. Nearby vertices share skin weights, so the split does not establish generalization.'],['Group 23, E5. results/defense/surface.csv and pairs.csv, walk rows.']);
s=deck.slides.items[10];
for(let el of snapshot[10].elements.slice(4))deck.delete(el.id);
edit(11,1,'A smoother release changes the pose');
const knee=await fs.readFile('results/defense/extension/knee.jpg');
s.images.add({blob:knee,contentType:'image/jpeg',alt:'Two measured left-knee poses at frame 6 of the short-leg Soldier walk',fit:'contain',position:{left:60,top:128,width:739,height:416}});
line('Eleven heading',832,137,386,48,'Six walks at 24 fps',18,true);
line('Knee measure',832,214,389,47,'Knee RMS (° per frame²)',15);
line('Knee values',832,259,383,56,'7.69 to 6.83',28,true,'#006956');
line('Pose cost',832,346,385,52,'End-effector error (% of height)',15);
line('Pose values',832,392,385,60,'0.319% to 0.435%',24,true);
line('Knee caveat',832,477,380,80,'Both knee change and sole drift rose slightly on standard Soldier.',14);
line('Interpretation of timing',60,570,1158,78,'We shift each support target sequence as a unit and adjust the two surrounding frames on each side. Five of the six walks had lower knee angle variation.',16);
notes(11,['The picture shows frame six of one short-leg Soldier walk. Green spreads the change into the swing. Point at frames five and six on the curves.','Across six cases we measured the RMS second difference of both knee angles. This is a motion measure, not a viewer preference test. Mean sole drift changed from 1.208 to 1.085 mm. Only short-leg Soldier had a smaller peak.','The standard rig timing check on slide ten scores the fixed and rolling anchors. The 5.8% result is sensitive to the window and cannot establish the true contact times.'],['Group 23, E6 release.csv and E7 rescore.csv. Kovar et al., 2002, reference 6.']);
edit(12,1,'Contact timing changes the measured benefit');
edit(12,5,'WHAT WE MEASURED');
edit(12,6,'We evaluated the same walking motion twice. The numbers compare a fixed ankle with a rolling anchor across six equally weighted cases.');
edit(12,8,'84.6%');
edit(12,9,'less drift, target timing');
edit(12,11,'5.8%');
edit(12,12,'less drift, source timing');
edit(12,14,'5 pairs');
edit(12,15,'run support in E5');
edit(12,17,'A separate arm adjustment reduced mean skin depth inside a torso capsule from 3.34 to 1.26 mm; the hand moved by up to 39.83 mm. On selected surfaces, intersecting frames fell from 114 to 81 of 249; short-leg Soldier still intersected in all 25 walking frames.');
edit(12,19,'Label new clips independently and check whether viewers prefer the smoother release.');
edit(12,21,'Questions');
edit(12,24,'github.com/Wilson960213/\ncs440-motion-retargeting/pull/9');
notes(12,['In E7 the source timing uses a 20 mm band and repeats 55 source pairs at three proportions. Neither method has independent labels. Five running pairs in E5 cannot support a running claim.','In E8, 12 cases use a torso capsule and a 40 mm hand limit. The proxy does not establish collision-free meshes; a follow-up triangle-intersection check on selected forearm, hand and torso surfaces found intersecting frames in 114 of 249 before and 81 after at weight above 0.5, while short-leg Soldier still intersected in all 25 walking frames. Use the offline lab for questions.'],['Group 23. E5, E7 and E8. See the report, tables 4 through 7, and xx.md.']);
const out=path.resolve(process.argv[2] || 'docs/CS440_preview.pptx');
if(out===source)throw Error('Keep the original base deck');
await (await PresentationFile.exportPptx(deck)).save(out);
console.log(out);
