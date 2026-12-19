import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const load=f=>import(pathToFileURL(f).href);
const {Presentation,PresentationFile}=await load(path.join(process.env.RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs'));
const h=n=>path.join(process.env.SKILL_DIR,'container_tools',n);
const {makeSpeakerNotesParagraphs,finalizePresentation}=await load(h('artifact_tool_utils.mjs'));
const {addSlideNumber,defineLayoutSlot,fillLayoutSlot}=await load(h('native_layout_slots.mjs'));
const questions=JSON.parse(await fs.readFile('docs/questions.json','utf8'));
const dir=path.resolve(process.argv[2]), draft=path.join(dir,'build'),dest=path.join(dir,'final');
for(const f of [draft,dest])await fs.mkdir(f,{recursive:true});
const ppt=Presentation.create({slideSize:{width:1280,height:720}});
const fontPolicy={basis:'design',families:['Arial']};
const bg='#09121E',white='#F4FAFF',sky='#75CEFF',mint='#64F1C1',dim='#BED4E3';
const pos=(left,top,width,height)=>({left,top,width,height});
const style=(pt,color,bold=false)=>({typeface:'Arial',fontSize:pt+'pt',color,bold,wrap:'square',verticalAlignment:'top',autoFit:'none',insets:{top:0,bottom:0,left:0,right:0}});
const m=ppt.masters.add('Answers'), l=ppt.layouts.add('Evidence');l.setParentLayoutId(m.id);m.background.fill=bg;
const header=defineLayoutSlot(l,{name:'Title',type:'title',index:0,position:pos(62,67,1160,87),style:style(32,white,true)});
addSlideNumber(m,{position:pos(1176,660,60,40),style:style(13,dim)});
for (const [i,[q,zh,n,metric,why,limit,answer,src]] of questions.entries()){
 const s=ppt.slides.add(i?{layoutId:l.id}:{});s.background.fill=bg;
 const text=(name,t,x,y,w,ht,size,c,b=false)=>{let s1=s.shapes.add({name,geometry:'textbox',position:pos(x,y,w,ht),fill:'none',line:{fill:'none',width:0,style:'solid'}});s1.text=t;s1.text.style=style(size,c,b)};
 if(!i){
 text('Subtitle','CS440     GROUP 23     Q&A',64,62,800,57,17,sky,true);
 text('Title',q,59,163,1185,108,40,white,true);
 text('Answer',why,64,316,1110,147,24,mint,true);
 text('Case',limit,64,509,1100,156,20,dim);
 }else{
 fillLayoutSlot(s,header,q);
 text('Result',n,59,236,493,97,37,mint,true);
 text('Measure',metric,64,349,445,155,20,sky,true);
 text('Explanation',why,579,219,630,197,19,white);
 text('Limit',limit,579,433,630,211,19,dim);
 }
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[zh,answer],sources:[src]});
}
const candidatePath=path.join(draft,'answers.pptx');
await(await PresentationFile.exportPptx(ppt)).save(candidatePath);
await finalizePresentation({workspaceDir:dir,candidatePath,finalPath:path.join(dest,'CS440_QA.pptx'),explicitTotalSlideCount:6,
 fontPolicy,pythonExecutable:process.env.RUNTIME_PYTHON,integrityValidatorPath:h('inspect_presentation_package_integrity.py'),layoutValidatorPath:h('inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],requiredNativeChartOwnerSlides:[],requiredNativeTableOwnerSlides:[],verifyArtifactToolImport:true,receiptPath:path.join(draft,'qa.validation.json')});
