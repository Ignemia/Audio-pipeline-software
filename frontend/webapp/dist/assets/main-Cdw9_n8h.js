var pu=Object.defineProperty;var mu=(n,e,t)=>e in n?pu(n,e,{enumerable:!0,configurable:!0,writable:!0,value:t}):n[e]=t;var gu=(n,e)=>()=>(e||n((e={exports:{}}).exports,e),e.exports);var dt=(n,e,t)=>mu(n,typeof e!="symbol"?e+"":e,t);import{d as kt,o as ee,c as re,a as S,w as Ni,n as ua,t as ae,b as Ve,r as ke,e as wr,f as Qe,F as ht,g as _t,u as K,h as $n,i as Rr,j as Pt,v as Cr,k as bt,l as xa,m as cc,p as Ct,q as vu,s as uo,x as Fi,y as lt,z as gi,A as _u}from"./dynamicsMeters-qpi1SXKy.js";var Zb=gu((Wt,$t)=>{function xu(n){if(!Number.isFinite(n))return"0 Hz";if(n>=1e3){const e=n/1e3;return Number.isInteger(e)?`${e}k`:`${e.toFixed(1)}k`}return`${Math.round(n)}`}const Mu={key:0,class:"ra-text-dim"},fn=kt({__name:"RaHelpButton",props:{item:{}},setup(n){const e=n,t=ke(!1),i=ke({left:"20px",top:"20px"});function r(a){if(e.item&&(t.value=!t.value,t.value&&a.currentTarget instanceof HTMLElement)){const o=a.currentTarget.getBoundingClientRect(),s=Math.min(window.innerWidth-310,Math.max(12,o.left)),l=Math.min(window.innerHeight-160,o.bottom+6);i.value={left:`${s}px`,top:`${l}px`}}}return(a,o)=>(ee(),re("span",{class:"ra-help-wrap",onMouseleave:o[0]||(o[0]=s=>t.value=!1)},[S("button",{type:"button",class:"ra-help-btn",title:"Parameter Help",onClick:Ni(r,["stop"])},"?"),t.value&&n.item?(ee(),re("div",{key:0,class:"ra-help-popover",style:ua(i.value)},[S("strong",null,ae(n.item.title),1),S("p",null,ae(n.item.text),1),n.item.tip?(ee(),re("p",Mu,ae(n.item.tip),1)):Ve("",!0)],4)):Ve("",!0)],32))}}),Su=["id"],yu=["id"],bu={class:"ra-modal__header"},Eu={class:"ra-flex-row"},Tu=["id"],Au={class:"ra-modal__body"},wu={key:0,class:"ra-modal__footer"},vs=kt({__name:"RaModal",props:{open:{type:Boolean},title:{},modalId:{default:void 0},panelId:{default:void 0},titleId:{default:void 0},wide:{type:Boolean,default:!1}},emits:["close"],setup(n,{emit:e}){const t=e;return(i,r)=>n.open?(ee(),re("div",{key:0,id:n.modalId,class:"ra-modal",role:"dialog","aria-modal":"true"},[S("div",{class:"ra-modal__backdrop",onClick:r[0]||(r[0]=a=>t("close"))}),S("div",{id:n.panelId,class:Qe(["ra-modal__panel",{"is-wide":n.wide}])},[S("div",bu,[S("div",Eu,[S("h3",{id:n.titleId,class:"ra-modal__title"},ae(n.title),9,Tu),wr(i.$slots,"header-extra")]),wr(i.$slots,"header-actions")]),S("div",Au,[wr(i.$slots,"default")]),i.$slots.footer?(ee(),re("div",wu,[wr(i.$slots,"footer")])):Ve("",!0)],10,yu)],8,Su)):Ve("",!0)}}),Ru=["id","title"],Cu=["id"],Pu=["id"],Ra=kt({__name:"RaPillBadge",props:{label:{},tone:{default:"neutral"},title:{default:""},pillId:{default:void 0},dotId:{default:void 0},labelId:{default:void 0}},setup(n){return(e,t)=>(ee(),re("span",{id:n.pillId,class:Qe(["ra-pill",`is-${n.tone}`]),title:n.title},[S("span",{id:n.dotId,class:"ra-pill__dot"},null,8,Cu),S("span",{id:n.labelId},ae(n.label),9,Pu)],10,Ru))}}),Du=["href"],Lu=kt({__name:"RaToast",props:{visible:{type:Boolean},message:{},variant:{},linkHref:{},linkLabel:{}},setup(n){return(e,t)=>n.visible?(ee(),re("div",{key:0,id:"live-toast",class:Qe(["ra-toast",n.variant?`is-${n.variant}`:""])},[S("span",null,ae(n.message),1),n.linkHref&&n.linkLabel?(ee(),re("a",{key:0,class:"ra-btn ra-btn--sm ra-btn--primary",href:n.linkHref},ae(n.linkLabel),9,Du)):Ve("",!0)],2)):Ve("",!0)}}),Iu=4,uc=["input","anc_input","anc_filter","aec","gate","denoise","hpf","comp","eq","limiter","output"],Uu=["input","anc_filter","aec","gate","denoise","hpf","comp","eq","limiter","output"],Lt={DETECT_MODE_RMS:"RMS",DEFAULT_THRESH_DB:-20,DEFAULT_RATIO:3.5,DEFAULT_KNEE_DB:6,DEFAULT_ATTACK_MS:12,DEFAULT_RELEASE_MS:100,DEFAULT_LOOKAHEAD_MS:0,DEFAULT_MAKEUP_DB:2.5,DEFAULT_WHISPER_BOOST_DB:4.5,DEFAULT_YELL_TAME_PCT:45,DEFAULT_TARGET_VOL_DB:0,DEFAULT_RMS_WINDOW_MS:10,DEFAULT_SIDECHAIN_HPF_HZ:100,DEFAULT_AUTO_RELEASE:!0},rn={REACTION_FAST:"fast",REACTION_SMOOTH:"smooth",DEFAULT_CEILING_DB:-1,DEFAULT_RELEASE_MS:35,DEFAULT_LOOKAHEAD_MS:1.5,DEFAULT_HOLD_MS:.5,DEFAULT_TRUE_PEAK:!0,DEFAULT_AUTO_RELEASE:!0},dc={input:{id:"input",domId:"node-input",title:"Mic Input",category:"io",accentColor:"#38bdf8",removable:!1},anc_input:{id:"anc_input",domId:"node-anc-input",title:"ANC Ref Mic",category:"anc",accentColor:"#38bdf8",removable:!0},anc_filter:{id:"anc_filter",domId:"node-anc-filter",title:"Adaptive ANC",category:"anc",accentColor:"#11cdef",removable:!0},aec:{id:"aec",domId:"node-aec",title:"Echo Cancel (AEC)",category:"aec",accentColor:"#7789f2",removable:!0},gate:{id:"gate",domId:"node-gate",title:"Noise Gate",category:"dynamics",accentColor:"#2dce89",removable:!0},denoise:{id:"denoise",domId:"node-denoise",title:"AI Denoiser",category:"ai",accentColor:"#f472b6",removable:!0},hpf:{id:"hpf",domId:"node-hpf",title:"High-Pass Filter",category:"filter",accentColor:"#fbbf24",removable:!0},comp:{id:"comp",domId:"node-comp",title:"Compressor",category:"dynamics",accentColor:"#fb6340",removable:!0},eq:{id:"eq",domId:"node-eq",title:"Graphic EQ & RTA",category:"filter",accentColor:"#5e72e4",removable:!0},limiter:{id:"limiter",domId:"node-limiter",title:"Peak Limiter",category:"dynamics",accentColor:"#f5365c",removable:!0},output:{id:"output",domId:"node-output",title:"Virtual Output",category:"io",accentColor:"#2dce89",removable:!1}};function Nu(){return{input:{dev:"Default Microphone",trim:0,bypassed:!1,dcBlock:!0,phaseInvert:!1,gainSmoothMs:5},aec:{mode:"basic",cancelSpeakerLoop:!0,refDevice:"default",aecStrength:75,tailMs:128,delayMode:"auto",manualDelayMs:0,stepSize:.45,dtdSensitivity:.55,resDepthDb:18,gainFloorDb:-24,dereverbEnabled:!1,dereverbStrength:45,roomRt60Ms:450,earlyReflectMs:32,divergenceGuard:!0,bypassed:!1},anc_input:{mode:"basic",dev:"Rear Ambient Mic",trim:0,delayComp:2.5,phaseInvert:!1,bypassed:!1},anc_filter:{mode:"basic",strength:85,depthDb:-18,phaseAlign:0,leakProtect:45,filterBand:"Full Band (40 Hz - 8 kHz)",filterOrder:"128 Taps (NLMS)",muStep:.015,bypassed:!1},gate:{mode:"basic",thresh:-48,closeThresh:-54,attack:2,hold:150,release:200,floor:-40,detectMode:"RMS",rmsWindowMs:15,sidechainEnabled:!0,sidechainHpfHz:250,sidechainLpfHz:4500,autoFloorMargin:!0,bypassed:!1},denoise:{mode:"basic",model:"RNNoise",limit:28,quality:"float32",hopSize:"10 ms (480 spl)",sampleLength:"5 seconds",vadThresh:.5,bypassed:!1},hpf:{mode:"basic",cutoff:85,slope:"18 dB/oct",qFactor:.707,bypassed:!1},comp:{mode:"basic",thresh:Lt.DEFAULT_THRESH_DB,ratio:Lt.DEFAULT_RATIO,knee:Lt.DEFAULT_KNEE_DB,attack:Lt.DEFAULT_ATTACK_MS,release:Lt.DEFAULT_RELEASE_MS,lookahead:Lt.DEFAULT_LOOKAHEAD_MS,makeup:Lt.DEFAULT_MAKEUP_DB,whisperBoost:Lt.DEFAULT_WHISPER_BOOST_DB,yellTame:Lt.DEFAULT_YELL_TAME_PCT,targetVol:Lt.DEFAULT_TARGET_VOL_DB,detectMode:Lt.DETECT_MODE_RMS,rmsWindowMs:Lt.DEFAULT_RMS_WINDOW_MS,sidechainHpfHz:Lt.DEFAULT_SIDECHAIN_HPF_HZ,autoRelease:Lt.DEFAULT_AUTO_RELEASE,bypassed:!1},eq:{mode:"basic",bandCount:10,frequencies:[31,63,125,250,500,1e3,2e3,4e3,8e3,16e3],gains:[-14,-8,-5,-6,-2,1,4,6,2.5,0],curveType:"bezier",lockHorizontal:!0,lockVertical:!1,outGain:0,bypassed:!1},limiter:{mode:"basic",ceiling:rn.DEFAULT_CEILING_DB,release:rn.DEFAULT_RELEASE_MS,lookahead:rn.DEFAULT_LOOKAHEAD_MS,holdMs:rn.DEFAULT_HOLD_MS,reactionMode:rn.REACTION_FAST,truePeak:rn.DEFAULT_TRUE_PEAK,autoRelease:rn.DEFAULT_AUTO_RELEASE,bypassed:!1},output:{dest:"VB-Cable In",gain:0,outputCap:0,gainSmoothMs:5,bypassed:!1}}}function Fu(){return{appMode:"basic",activeOverarching:"close_balanced",hardwareTier:"high",mic:"Default Microphone",inputDeviceIndex:null,phones:"Default Output",buffer:"128"}}function hc(){return{input:{x:24,y:74},anc_input:{x:24,y:248},anc_filter:{x:230,y:158},aec:{x:438,y:74},gate:{x:646,y:74},denoise:{x:854,y:74},hpf:{x:230,y:318},comp:{x:438,y:318},eq:{x:646,y:318},limiter:{x:854,y:318},output:{x:1062,y:196}}}function fc(){return[{id:"def_1",fromNode:"input",fromPin:"pin-out",toNode:"aec",toPin:"pin-in",isAnc:!1},{id:"def_2",fromNode:"aec",fromPin:"pin-out",toNode:"gate",toPin:"pin-in",isAnc:!1},{id:"def_3",fromNode:"gate",fromPin:"pin-out",toNode:"denoise",toPin:"pin-in",isAnc:!1},{id:"def_4",fromNode:"denoise",fromPin:"pin-out",toNode:"hpf",toPin:"pin-in",isAnc:!1},{id:"def_5",fromNode:"hpf",fromPin:"pin-out",toNode:"comp",toPin:"pin-in",isAnc:!1},{id:"def_6",fromNode:"comp",fromPin:"pin-out",toNode:"eq",toPin:"pin-in",isAnc:!1},{id:"def_7",fromNode:"eq",fromPin:"pin-out",toNode:"limiter",toPin:"pin-in",isAnc:!1},{id:"def_8",fromNode:"limiter",fromPin:"pin-out",toNode:"output",toPin:"pin-in",isAnc:!1}]}const Ou={balanced:{label:"Balanced Streamer · Natural Speaking Dynamics",values:{thresh:-20,ratio:3.5,knee:6,attack:12,release:100,lookahead:0,makeup:2.5,whisperBoost:4.5,yellTame:45,targetVol:0,detectMode:"RMS",rmsWindowMs:10,sidechainHpfHz:100,autoRelease:!0}},uniform:{label:"Uniform Vocal · Boost Whispers & Cap Yells",values:{thresh:-24,ratio:4.5,knee:8,attack:8,release:90,lookahead:0,makeup:4,whisperBoost:7,yellTame:70,targetVol:0,detectMode:"RMS",rmsWindowMs:10,sidechainHpfHz:100,autoRelease:!0}},whispers:{label:"Boost Whispers · Late Night & Quiet Speech",values:{thresh:-26,ratio:3.5,knee:10,attack:12,release:110,lookahead:0,makeup:4.5,whisperBoost:9,yellTame:35,targetVol:0,detectMode:"RMS",rmsWindowMs:12,sidechainHpfHz:100,autoRelease:!0}},yells:{label:"Limit Yells · Rage Screams & Laugh Tamer",values:{thresh:-16,ratio:7,knee:4,attack:4,release:65,lookahead:0,makeup:1.5,whisperBoost:1.5,yellTame:90,targetVol:0,detectMode:"RMS",rmsWindowMs:5,sidechainHpfHz:120,autoRelease:!0}},broadcast:{label:"Pro Broadcast Radio · Tight FM Presence",values:{thresh:-21,ratio:4,knee:8,attack:10,release:110,lookahead:0,makeup:3.5,whisperBoost:4,yellTame:60,targetVol:0,detectMode:"RMS",rmsWindowMs:10,sidechainHpfHz:90,autoRelease:!0}},gentle:{label:"Gentle Natural Voice · Minimal Leveling",values:{thresh:-15,ratio:2.2,knee:6,attack:18,release:130,lookahead:0,makeup:1,whisperBoost:0,yellTame:15,targetVol:0,detectMode:"RMS",rmsWindowMs:15,sidechainHpfHz:80,autoRelease:!0}}},Bu={gamer_scream:{label:"Gamer Scream Shield (-1.0 dBTP · Fast 35 ms)",values:{ceiling:-1,lookahead:1.5,holdMs:.5,release:35,reactionMode:"fast",truePeak:!0,autoRelease:!0}},opus_discord_safe:{label:"Opus / Discord Safe (-1.5 dBTP · Encoder Headroom)",values:{ceiling:-1.5,lookahead:1.5,holdMs:.75,release:40,reactionMode:"fast",truePeak:!0,autoRelease:!0}},headphone_safe:{label:"Headphone / IEM Ear Guard (-3.0 dBTP · Ultra-Safe)",values:{ceiling:-3,lookahead:2,holdMs:1,release:50,reactionMode:"fast",truePeak:!0,autoRelease:!0}},broadcast_master:{label:"Uniform Broadcast Master (-1.0 dBTP · Smooth 75 ms)",values:{ceiling:-1,lookahead:3,holdMs:1,release:75,reactionMode:"smooth",truePeak:!0,autoRelease:!0}},loud_max:{label:"Maximum Digital Loudness (-0.3 dBTP · True Peak)",values:{ceiling:-.3,lookahead:1,holdMs:.5,release:40,reactionMode:"fast",truePeak:!0,autoRelease:!0}}},ku=[{db:-18,label:"Natural Broadcast (-18 dB)"},{db:-40,label:"Clean Room (-40 dB)"},{db:-80,label:"Hard Mute (-80 dB)"}],zu=[{db:-3,label:"Headphones (-3.0)"},{db:-1.5,label:"Opus / Discord (-1.5)"},{db:-1,label:"Gamer / Broadcast (-1.0)"},{db:-.3,label:"Loud Max (-0.3)"}],da={close_balanced:{label:"Mic Close · Balanced",summary:"Tuned for mics 5–10 cm from mouth with 85 Hz HPF, -40 dB Gate, RNNoise, 3.2:1 compression, and +6 dB presence.",apply:n=>{Object.assign(n.hpf,{cutoff:85,slope:"18 dB/oct"}),Object.assign(n.gate,{thresh:-40,closeThresh:-46,floor:-75}),Object.assign(n.denoise,{model:"RNNoise",limit:28}),Object.assign(n.comp,{thresh:-18,ratio:3.2,makeup:3.5,whisperBoost:5,yellTame:50,targetVol:0}),Object.assign(n.eq,{bandCount:10,frequencies:[31,63,125,250,500,1e3,2e3,4e3,8e3,16e3],gains:[-14,-8,-5,-6,-2,1,4,6,2.5,0]}),Object.assign(n.limiter,{ceiling:-1,reactionMode:rn.REACTION_FAST,release:35,lookahead:1.5,holdMs:.5}),n.input.trim=0}},close_noisy:{label:"Mic Close · Noisy Room / Keyboard",summary:"Close speech near mechanical keyboards or fans: -36 dB fast gate, 35 dB RNNoise, 3.5:1 compression, click roll-off.",apply:n=>{Object.assign(n.hpf,{cutoff:90,slope:"18 dB/oct"}),Object.assign(n.gate,{thresh:-36,closeThresh:-44,floor:-85}),Object.assign(n.denoise,{model:"RNNoise",limit:35}),Object.assign(n.comp,{thresh:-20,ratio:3.5,makeup:4,whisperBoost:5.5,yellTame:60,targetVol:0}),Object.assign(n.eq,{bandCount:10,frequencies:[31,63,125,250,500,1e3,2e3,4e3,8e3,16e3],gains:[-14,-8,-5.5,-6,-3,1,4.5,6,1.5,-2]}),Object.assign(n.limiter,{ceiling:-1,reactionMode:rn.REACTION_FAST,release:35,lookahead:1.5,holdMs:.5}),n.input.trim=0}},far_quiet:{label:"Mic Further (30–50cm) · Quiet Room",summary:"Desk mics 30–50 cm away: +5 dB preamp lift, sensitive -48 dB Gate, 65 Hz HPF, +6.5 dB makeup, chest warmth.",apply:n=>{n.input.trim=5,Object.assign(n.hpf,{cutoff:65,slope:"12 dB/oct"}),Object.assign(n.gate,{thresh:-48,closeThresh:-54,hold:150,release:200,floor:-40}),Object.assign(n.denoise,{model:"RNNoise",limit:22}),Object.assign(n.comp,{thresh:-26,ratio:4.5,makeup:6.5,whisperBoost:8,yellTame:55,targetVol:0}),Object.assign(n.eq,{bandCount:10,frequencies:[31,63,125,250,500,1e3,2e3,4e3,8e3,16e3],gains:[-6,0,5.5,4,-5,-2,3,6,2,-3]}),Object.assign(n.limiter,{ceiling:-.5,reactionMode:rn.REACTION_SMOOTH,release:75,lookahead:3,holdMs:1})}},broadcast_pro:{label:"Pro Broadcast Studio",summary:"Radio presence: 75 Hz HPF, transparent RNNoise, 4:1 soft-knee compression, -1 dBTP limiter.",apply:n=>{Object.assign(n.hpf,{cutoff:75,slope:"12 dB/oct"}),Object.assign(n.gate,{thresh:-44,closeThresh:-50,floor:-70}),Object.assign(n.denoise,{model:"RNNoise",limit:24}),Object.assign(n.comp,{thresh:-22,ratio:4,makeup:5,knee:8,whisperBoost:6.5,yellTame:55,targetVol:0}),Object.assign(n.eq,{bandCount:10,frequencies:[31,63,125,250,500,1e3,2e3,4e3,8e3,16e3],gains:[-12,-6,4.5,-4.5,-2.5,0,3.5,6,3,-1]}),Object.assign(n.limiter,{ceiling:-.5,reactionMode:rn.REACTION_SMOOTH,release:75,lookahead:3,holdMs:1}),n.input.trim=0}},custom:{label:"Custom",summary:"Custom per-node tuning active.",apply:null}};function Hu(n){return n==="comp"?Ou:n==="limiter"?Bu:{}}const Gu={class:"ra-ctrl-stack"},Vu={class:"ra-ctrl-grid"},Wu={class:"ra-ctrl-row"},$u={class:"ra-ctrl-row"},Xu={class:"ra-ctrl-card"},qu=["value"],Yu={id:"overarching-summary",class:"ra-text-dim"},ju={class:"ra-ctrl-card"},Ku={class:"ra-ctrl-grid"},Zu=["value"],Ju=["value"],Qu=["value"],ed=["value"],td={class:"ra-ctrl-card"},nd={class:"ra-ctrl-row"},id={class:"ra-flex-row"},rd=["disabled"],ad=["disabled"],sd=["disabled"],od={key:0,class:"ra-ctrl-stack"},ld={id:"import-report-summary"},cd={id:"import-report-notes"},ud=kt({__name:"GlobalSettingsModal",props:{open:{type:Boolean},globalState:{},inputDevices:{},playbackOutputs:{},online:{type:Boolean},importReport:{}},emits:["close","apply-preset","save-snapshot","reset-all","export-settings","import-file","close-report"],setup(n,{emit:e}){const t=n,i=e,r=ke(null),a=ke(t.globalState.activeOverarching),o=bt(()=>{var c;return((c=da[a.value])==null?void 0:c.summary)??""});function s(){var c;(c=r.value)==null||c.click()}function l(c){var h;const u=c.target,f=(h=u.files)==null?void 0:h[0];f&&i("import-file",f),u.value=""}return(c,u)=>(ee(),re(ht,null,[_t(K(vs),{open:n.open,title:"Global Setup & Profile Presets","modal-id":"global-modal",onClose:u[11]||(u[11]=f=>i("close"))},{footer:$n(()=>[S("button",{type:"button",class:"ra-btn",onClick:u[9]||(u[9]=f=>i("close"))},"Close"),S("button",{type:"button",class:"ra-btn ra-btn--primary",onClick:u[10]||(u[10]=f=>{i("save-snapshot"),i("close")})},"Apply & Persist")]),default:$n(()=>[S("div",Gu,[S("div",Vu,[S("div",{id:"card-mode-basic",class:"ra-ctrl-card",onClick:u[0]||(u[0]=f=>n.globalState.appMode="basic")},[S("div",Wu,[u[14]||(u[14]=S("strong",null,"Basic Mode",-1)),S("span",{class:Qe(["ra-pill",{"is-accent":n.globalState.appMode==="basic"}])},ae(n.globalState.appMode==="basic"?"ACTIVE":""),3)]),u[15]||(u[15]=S("p",{class:"ra-text-dim"},"Macro sliders focused on real-world voice clarity and simplicity.",-1))]),S("div",{id:"card-mode-adv",class:"ra-ctrl-card",onClick:u[1]||(u[1]=f=>n.globalState.appMode="adv")},[S("div",$u,[u[16]||(u[16]=S("strong",null,"Advanced Mode",-1)),S("span",{class:Qe(["ra-pill",{"is-accent":n.globalState.appMode==="adv"}])},ae(n.globalState.appMode==="adv"?"ACTIVE":""),3)]),u[17]||(u[17]=S("p",{class:"ra-text-dim"},"Exposes full DSP time constants, Q factors, and sidechain filters.",-1))])]),S("div",Xu,[u[18]||(u[18]=S("label",{for:"global-overarching-select"},"Overarching Pipeline Preset",-1)),Rr(S("select",{id:"global-overarching-select","onUpdate:modelValue":u[2]||(u[2]=f=>a.value=f),class:"ra-field-input",onChange:u[3]||(u[3]=f=>i("apply-preset",a.value))},[(ee(!0),re(ht,null,Pt(K(da),(f,h)=>(ee(),re("option",{key:h,value:h},ae(f.label),9,qu))),128))],544),[[Cr,a.value]]),S("p",Yu,ae(o.value),1)]),S("div",ju,[S("div",Ku,[S("div",null,[u[19]||(u[19]=S("label",{for:"cfg-mic"},"Input Microphone",-1)),Rr(S("select",{id:"cfg-mic","onUpdate:modelValue":u[4]||(u[4]=f=>n.globalState.mic=f),class:"ra-field-input"},[n.inputDevices.length===0?(ee(),re("option",{key:0,value:n.globalState.mic},ae(n.globalState.mic),9,Zu)):Ve("",!0),(ee(!0),re(ht,null,Pt(n.inputDevices,f=>(ee(),re("option",{key:f.index,value:f.name},ae(f.name),9,Ju))),128))],512),[[Cr,n.globalState.mic]])]),S("div",null,[u[20]||(u[20]=S("label",{for:"cfg-phones"},"Monitor Headphones",-1)),Rr(S("select",{id:"cfg-phones","onUpdate:modelValue":u[5]||(u[5]=f=>n.globalState.phones=f),class:"ra-field-input"},[n.playbackOutputs.length===0?(ee(),re("option",{key:0,value:n.globalState.phones},ae(n.globalState.phones),9,Qu)):Ve("",!0),(ee(!0),re(ht,null,Pt(n.playbackOutputs,f=>(ee(),re("option",{key:f.index,value:f.name},ae(f.name),9,ed))),128))],512),[[Cr,n.globalState.phones]])]),S("div",null,[u[22]||(u[22]=S("label",{for:"cfg-buffer"},"Block Size (samples)",-1)),Rr(S("select",{id:"cfg-buffer","onUpdate:modelValue":u[6]||(u[6]=f=>n.globalState.buffer=f),class:"ra-field-input"},[...u[21]||(u[21]=[S("option",{value:"64"},"64 (1.3 ms)",-1),S("option",{value:"128"},"128 (2.7 ms)",-1),S("option",{value:"256"},"256 (5.3 ms)",-1),S("option",{value:"512"},"512 (10.7 ms)",-1)])],512),[[Cr,n.globalState.buffer]])])])]),S("div",td,[S("div",nd,[u[23]||(u[23]=S("span",{id:"settings-storage-path",class:"ra-text-dim"},"Local JSON config store · Auto-migrated schema",-1)),S("div",id,[S("button",{id:"btn-export-settings",type:"button",class:"ra-btn ra-btn--sm",disabled:!n.online,onClick:u[7]||(u[7]=f=>i("export-settings"))},"Export JSON",8,rd),S("button",{id:"btn-import-settings",type:"button",class:"ra-btn ra-btn--sm",disabled:!n.online,onClick:s},"Import JSON",8,ad),S("button",{type:"button",class:"ra-btn ra-btn--sm ra-btn--danger",disabled:!n.online,onClick:u[8]||(u[8]=f=>i("reset-all"))},"Factory Reset",8,sd),S("input",{id:"settings-import-input",ref_key:"fileInputRef",ref:r,type:"file",accept:".json",style:{display:"none"},onChange:l},null,544)])])])])]),_:1},8,["open"]),_t(K(vs),{open:!!n.importReport,title:"Settings Import Report","modal-id":"import-report-modal",onClose:u[13]||(u[13]=f=>i("close-report"))},{footer:$n(()=>[S("button",{type:"button",class:"ra-btn ra-btn--primary",onClick:u[12]||(u[12]=f=>i("close-report"))},"Done")]),default:$n(()=>[n.importReport?(ee(),re("div",od,[S("p",ld,ae(n.importReport.summary),1),S("ul",cd,[(ee(!0),re(ht,null,Pt(n.importReport.notes,(f,h)=>(ee(),re("li",{key:h},ae(f),1))),128))]),u[24]||(u[24]=S("div",{id:"import-report-groups"},null,-1))])):Ve("",!0)]),_:1},8,["open"])],64))}}),pn={aecStrength:{title:"Echo Cancellation Strength",text:"Overall NLMS adaptive suppression intensity against speaker bleed into your microphone."},cancelSpeakerLoop:{title:"Cancel Speaker Bleed",text:"Subdues game/voice speaker audio picked up by the microphone before voice gating."},dereverbEnabled:{title:"Spectral Dereverb",text:"Tames late room reflections on untreated desks and bare walls."},gateThresh:{title:"Gate Open Threshold",text:"Signal level (dBFS) required to open the noise gate and let speech pass."},gateCloseThresh:{title:"Gate Close Threshold (Hysteresis)",text:"Lower threshold where the gate closes again; prevents fluttering at quiet endings."},gateFloor:{title:"Attenuation Floor",text:"Maximum attenuation applied while the gate is closed (-18 dB keeps subtle room ambiance; -80 dB hard mutes)."},compWhisperBoost:{title:"Boost Whispers",text:"Raises threshold/ratio balance and makeup gain to bring soft speech closer to speaking volume."},compYellTame:{title:"Tame Yells & Laughs",text:"Controls upward slope / fast attack response when shouting peaks hit the compressor."},limiterCeiling:{title:"True-Peak Ceiling",text:"Absolute maximum output peak (dBTP) guaranteed not to exceed downstream encoder headroom."},hpfCutoff:{title:"High-Pass Cutoff Frequency",text:"Removes desk bumps, HVAC rumble, and plosive sub-bass below the vocal fundamental."},denoiseLimit:{title:"Suppression Attenuation Limit",text:"Caps maximum AI noise reduction depth to avoid watery speech artifacts."}},dd={key:0,class:"ra-ctrl-stack"},hd={class:"ra-ctrl-card"},fd={class:"ra-ctrl-row"},pd={class:"ra-mono"},md=["value"],gd={class:"ra-ctrl-row"},vd={class:"ra-mono"},_d=["value"],xd={class:"ra-meter-bar"},Md={class:"ra-ctrl-row"},Sd={id:"gate-live-close-marker",class:"ra-text-dim"},yd={id:"gate-live-eff-open-marker",class:"ra-text-dim"},bd={id:"gate-live-floor-marker",class:"ra-text-dim"},Ed={id:"gate-live-gr",class:"ra-mono"},Td={class:"ra-preset-bar"},Ad=["onClick"],wd={key:0,class:"ra-ctrl-grid"},Rd={class:"ra-ctrl-row"},Cd={class:"ra-mono"},Pd=["value"],Dd={class:"ra-ctrl-row"},Ld={class:"ra-mono"},Id=["value"],Ud={class:"ra-ctrl-row"},Nd={class:"ra-mono"},Fd=["value"],Od={key:1,class:"ra-ctrl-stack"},Bd={class:"ra-ctrl-grid"},kd={class:"ra-ctrl-card"},zd={class:"ra-ctrl-row"},Hd={class:"ra-mono"},Gd=["value"],Vd={class:"ra-ctrl-row"},Wd={class:"ra-mono"},$d=["value"],Xd={class:"ra-ctrl-row"},qd={class:"ra-mono"},Yd={class:"ra-ctrl-card"},jd={class:"ra-ctrl-row"},Kd={class:"ra-mono"},Zd=["value"],Jd={class:"ra-ctrl-row"},Qd={class:"ra-mono"},eh=["value"],th={key:2,class:"ra-ctrl-stack"},nh={class:"ra-ctrl-card"},ih={class:"ra-ctrl-row"},rh={class:"ra-mono"},ah=["value"],sh={class:"ra-preset-bar"},oh=["onClick"],lh={class:"ra-ctrl-row"},ch={class:"ra-flex-row"},uh={class:"ra-ctrl-row"},dh={class:"ra-mono"},hh=["value"],fh={class:"ra-ctrl-row"},ph={class:"ra-mono"},mh=["value"],gh=kt({__name:"NodePanelDynamics",props:{nodeId:{},state:{},mode:{},telemetry:{}},emits:["param-change","calibrate-gate"],setup(n,{emit:e}){const t=n,i=e,r=ke(null),a=bt(()=>{var h;return Math.max(0,Math.min(100,(Number(((h=t.telemetry)==null?void 0:h.env_db)??-70)+80)/80*100))}),o=bt(()=>{var h;return Number(((h=t.telemetry)==null?void 0:h.gr_db)??0).toFixed(1)}),s=bt(()=>{var h;return Number(((h=t.telemetry)==null?void 0:h.gr_db)??0).toFixed(1)});function l(h){t.state.whisperBoost=h,t.state.thresh=Math.max(-36,Math.min(-12,-16-h*1.1)),t.state.makeup=Math.max(0,Math.min(12,h*.75)),i("param-change")}function c(h){t.state.yellTame=h,t.state.ratio=Number((2+h/100*6).toFixed(1)),t.state.attack=Number((18-h/100*14).toFixed(1)),i("param-change")}function u(h){t.state.reactionMode=h,h==="fast"?(t.state.lookahead=1.5,t.state.holdMs=.5,t.state.release=35):(t.state.lookahead=3,t.state.holdMs=1,t.state.release=75),i("param-change")}function f(){var h;t.nodeId==="comp"&&vu(r.value,Number(t.state.thresh??-20),Number(t.state.ratio??3.5),Number(t.state.knee??6),Number(((h=t.telemetry)==null?void 0:h.input_db)??-24))}return xa(f),cc(()=>[t.nodeId,t.state.thresh,t.state.ratio,t.state.knee,t.telemetry],f),(h,p)=>n.nodeId==="gate"?(ee(),re("div",dd,[S("div",hd,[S("div",fd,[S("span",null,[p[15]||(p[15]=Ct("Room Threshold ",-1)),_t(K(fn),{item:K(pn).gateThresh},null,8,["item"])]),S("span",pd,ae(Number(n.state.thresh??-48).toFixed(1))+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-80",max:"0",step:"0.5",value:Number(n.state.thresh??-48),onInput:p[0]||(p[0]=g=>{n.state.thresh=parseFloat(g.target.value),i("param-change")})},null,40,md),S("div",gd,[S("span",null,[p[16]||(p[16]=Ct("Close Hysteresis ",-1)),_t(K(fn),{item:K(pn).gateCloseThresh},null,8,["item"])]),S("span",vd,ae(Number(n.state.closeThresh??-54).toFixed(1))+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-85",max:"-5",step:"0.5",value:Number(n.state.closeThresh??-54),onInput:p[1]||(p[1]=g=>{n.state.closeThresh=parseFloat(g.target.value),i("param-change")})},null,40,_d),S("div",xd,[S("div",{class:"ra-meter-bar__fill",style:ua({width:`${a.value}%`})},null,4)]),S("div",Md,[S("span",Sd,"Close "+ae(n.state.closeThresh)+" dB",1),S("span",yd,"Open "+ae(n.state.thresh)+" dB",1),S("span",bd,"Floor "+ae(n.state.floor)+" dB",1),S("span",Ed,"GR "+ae(o.value)+" dB",1)]),S("div",Td,[S("button",{id:"btn-gate-calibrate",type:"button",class:"ra-btn ra-btn--primary ra-btn--sm",onClick:p[2]||(p[2]=g=>i("calibrate-gate"))}," Calibrate Room Noise Floor "),(ee(!0),re(ht,null,Pt(K(ku),g=>(ee(),re("button",{key:g.db,type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--success":Number(n.state.floor)===g.db}]),onClick:M=>{n.state.floor=g.db,i("param-change")}},ae(g.label),11,Ad))),128))]),n.mode==="adv"?(ee(),re("div",wd,[S("div",null,[S("div",Rd,[p[17]||(p[17]=S("span",null,"Attack",-1)),S("span",Cd,ae(n.state.attack)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0.5",max:"30",step:"0.5",value:Number(n.state.attack??2),onInput:p[3]||(p[3]=g=>{n.state.attack=parseFloat(g.target.value),i("param-change")})},null,40,Pd)]),S("div",null,[S("div",Dd,[p[18]||(p[18]=S("span",null,"Hold",-1)),S("span",Ld,ae(n.state.hold)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"10",max:"500",step:"10",value:Number(n.state.hold??150),onInput:p[4]||(p[4]=g=>{n.state.hold=parseInt(g.target.value,10),i("param-change")})},null,40,Id)]),S("div",null,[S("div",Ud,[p[19]||(p[19]=S("span",null,"Release",-1)),S("span",Nd,ae(n.state.release)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"20",max:"1000",step:"10",value:Number(n.state.release??200),onInput:p[5]||(p[5]=g=>{n.state.release=parseInt(g.target.value,10),i("param-change")})},null,40,Fd)])])):Ve("",!0)])])):n.nodeId==="comp"?(ee(),re("div",Od,[S("div",Bd,[S("div",kd,[S("div",zd,[S("span",null,[p[20]||(p[20]=Ct("Boost Whispers ",-1)),_t(K(fn),{item:K(pn).compWhisperBoost},null,8,["item"])]),S("span",Hd,"+"+ae(Number(n.state.whisperBoost??4.5).toFixed(1))+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0",max:"12",step:"0.5",value:Number(n.state.whisperBoost??4.5),onInput:p[6]||(p[6]=g=>l(parseFloat(g.target.value)))},null,40,Gd),S("div",Vd,[S("span",null,[p[21]||(p[21]=Ct("Tame Yells ",-1)),_t(K(fn),{item:K(pn).compYellTame},null,8,["item"])]),S("span",Wd,ae(Math.round(Number(n.state.yellTame??45)))+"%",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0",max:"100",step:"1",value:Number(n.state.yellTame??45),onInput:p[7]||(p[7]=g=>c(parseFloat(g.target.value)))},null,40,$d),S("div",Xd,[p[22]||(p[22]=S("span",null,"Gain Reduction",-1)),S("span",qd,ae(s.value)+" dB",1)])]),S("div",Yd,[S("canvas",{ref_key:"compCanvasRef",ref:r,width:"240",height:"140"},null,512),n.mode==="adv"?(ee(),re(ht,{key:0},[S("div",jd,[p[23]||(p[23]=S("span",null,"Threshold",-1)),S("span",Kd,ae(n.state.thresh)+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-45",max:"-5",step:"0.5",value:Number(n.state.thresh??-20),onInput:p[8]||(p[8]=g=>{n.state.thresh=parseFloat(g.target.value),i("param-change")})},null,40,Zd),S("div",Jd,[p[24]||(p[24]=S("span",null,"Ratio",-1)),S("span",Qd,ae(n.state.ratio)+":1",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"1.2",max:"12",step:"0.1",value:Number(n.state.ratio??3.5),onInput:p[9]||(p[9]=g=>{n.state.ratio=parseFloat(g.target.value),i("param-change")})},null,40,eh)],64)):Ve("",!0)])])])):n.nodeId==="limiter"?(ee(),re("div",th,[S("div",nh,[S("div",ih,[S("span",null,[p[25]||(p[25]=Ct("Ceiling ",-1)),_t(K(fn),{item:K(pn).limiterCeiling},null,8,["item"])]),S("span",rh,ae(Number(n.state.ceiling??-1).toFixed(1))+" dBTP",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-6",max:"0",step:"0.1",value:Number(n.state.ceiling??-1),onInput:p[10]||(p[10]=g=>{n.state.ceiling=parseFloat(g.target.value),i("param-change")})},null,40,ah),S("div",sh,[(ee(!0),re(ht,null,Pt(K(zu),g=>(ee(),re("button",{key:g.db,type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":Number(n.state.ceiling)===g.db}]),onClick:M=>{n.state.ceiling=g.db,i("param-change")}},ae(g.label),11,oh))),128))]),S("div",lh,[p[26]||(p[26]=S("span",null,"Reaction Style",-1)),S("div",ch,[S("button",{type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.state.reactionMode==="fast"}]),onClick:p[11]||(p[11]=g=>u("fast"))},"Fast Shield",2),S("button",{type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.state.reactionMode==="smooth"}]),onClick:p[12]||(p[12]=g=>u("smooth"))},"Smooth Master",2)])]),n.mode==="adv"?(ee(),re(ht,{key:0},[S("div",uh,[p[27]||(p[27]=S("span",null,"Lookahead",-1)),S("span",dh,ae(n.state.lookahead)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0",max:"5",step:"0.25",value:Number(n.state.lookahead??1.5),onInput:p[13]||(p[13]=g=>{n.state.lookahead=parseFloat(g.target.value),i("param-change")})},null,40,hh),S("div",fh,[p[28]||(p[28]=S("span",null,"Release",-1)),S("span",ph,ae(n.state.release)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"10",max:"250",step:"5",value:Number(n.state.release??35),onInput:p[14]||(p[14]=g=>{n.state.release=parseFloat(g.target.value),i("param-change")})},null,40,mh)],64)):Ve("",!0)])])):Ve("",!0)}}),vh=8,_h=10,ha=vh*_h;function Do(n){const e=[];for(let r=0;r<n;r++){const a=n<=1?.5:r/(n-1),o=31*Math.pow(16e3/31,a);e.push(o>=1e3?Math.round(o/10)*10:Math.round(o))}return e}function xh(n,e=85){if(!n)return;const t=n.getContext("2d");if(!t)return;const i=n.width,r=n.height;t.clearRect(0,0,i,r),t.strokeStyle="rgba(255,255,255,0.06)",t.lineWidth=1,t.beginPath(),t.moveTo(0,r*.25),t.lineTo(i,r*.25),t.stroke();const a=20,o=500,s=c=>Math.log10(Math.max(a,Math.min(o,c))/a)/Math.log10(o/a)*i;t.beginPath();for(let c=0;c<=i;c+=2){const u=c/i,h=a*Math.pow(o/a,u)/Math.max(20,e),p=1/Math.sqrt(1+Math.pow(1/h,6)),g=20*Math.log10(Math.max(.01,p)),M=Math.max(-24,Math.min(0,g)),m=r*.25+-M/24*(r*.65);c===0?t.moveTo(c,m):t.lineTo(c,m)}t.strokeStyle="#fbbf24",t.lineWidth=2.2,t.stroke();const l=s(e);t.strokeStyle="rgba(251, 191, 36, 0.45)",t.setLineDash([4,3]),t.beginPath(),t.moveTo(l,0),t.lineTo(l,r),t.stroke(),t.setLineDash([])}function Mh(n,e,t,i,r,a){if(!n)return[];const o=window.devicePixelRatio||1,s=Math.max(200,n.clientWidth||540),l=Math.max(120,n.clientHeight||200);(n.width!==s*o||n.height!==l*o)&&(n.width=s*o,n.height=l*o);const c=n.getContext("2d");if(!c)return[];c.save(),c.scale(o,o),c.clearRect(0,0,s,l);const u=l*.5,f=20,h=2e4,p=d=>Math.log10(Math.max(f,Math.min(h,d))/f)/Math.log10(h/f)*s,g=d=>u-Math.max(-18,Math.min(18,d))/18*(l*.42);c.strokeStyle="rgba(255,255,255,0.06)",c.lineWidth=1;for(const d of[-12,-6,0,6,12]){const b=g(d);c.beginPath(),c.moveTo(0,b),c.lineTo(s,b),c.stroke()}const M=s/ha;for(let d=0;d<ha;d++){const T=Math.max(0,Math.min(1,r[d]??.08))*(l*.72);c.fillStyle=d>55?"rgba(94, 114, 228, 0.32)":"rgba(56, 189, 248, 0.25)",c.fillRect(d*M+.5,l-T,Math.max(1,M-1.5),T)}const m=e.map((d,b)=>({x:p(d),y:g(t[b]??0),freq:d,gain:t[b]??0}));if(m.length>0){c.beginPath(),c.moveTo(m[0].x,m[0].y);for(let d=0;d<m.length-1;d++){const b=m[d],T=m[d+1];if(i==="stepped")c.lineTo(T.x,b.y),c.lineTo(T.x,T.y);else if(i==="linear")c.lineTo(T.x,T.y);else{const v=(b.x+T.x)*.5;c.bezierCurveTo(v,b.y,v,T.y,T.x,T.y)}}c.strokeStyle="#7789f2",c.lineWidth=2.4,c.stroke();for(let d=0;d<m.length;d++){const b=m[d],T=a===d;c.beginPath(),c.arc(b.x,b.y,T?6.5:5,0,Math.PI*2),c.fillStyle=T?"#38bdf8":"#5e72e4",c.fill(),c.strokeStyle="#ffffff",c.lineWidth=1.5,c.stroke()}}return c.restore(),m}const Sh={key:0,class:"ra-ctrl-stack"},yh={class:"ra-ctrl-card"},bh={class:"ra-ctrl-row"},Eh={class:"ra-mono"},Th=["value"],Ah={class:"ra-preset-bar"},wh={key:0,class:"ra-ctrl-row"},Rh=["value"],Ch={key:1,class:"ra-ctrl-stack"},Ph={class:"ra-preset-bar"},Dh={class:"ra-eq-faders"},Lh={class:"ra-mono"},Ih=["value","onInput"],Uh={key:2,class:"ra-ctrl-stack"},Nh={class:"ra-ctrl-card"},Fh={class:"ra-ctrl-row"},Oh=["value"],Bh=["disabled"],kh={class:"ra-ctrl-row"},zh={class:"ra-mono"},Hh=["value"],Gh={class:"ra-ctrl-row"},Vh={class:"ra-mono"},Wh=["value"],$h=kt({__name:"NodePanelFiltering",props:{nodeId:{},state:{},mode:{},hardwareTier:{},telemetry:{}},emits:["param-change"],setup(n,{emit:e}){const t=n,i=e,r=ke(null),a=ke(null),o=new Array(ha).fill(.08),s=ke(null),l=ke(null);let c=[],u=0;function f(){t.nodeId==="hpf"&&xh(r.value,Number(t.state.cutoff??85))}function h(){var d;if(t.nodeId!=="eq")return;const m=(d=t.telemetry)==null?void 0:d.rta_bands;for(let b=0;b<ha;b++){const T=m&&m.length>0?Number(m[b%m.length]??.12):.08+Math.abs(Math.sin(performance.now()*.002+b*.28))*.18;o[b]=o[b]*.72+T*.28}c=Mh(a.value,t.state.frequencies??[],t.state.gains??[],String(t.state.curveType??"bezier"),o,l.value),u=requestAnimationFrame(h)}function p(m){const d=a.value;if(!d)return;const b=d.getBoundingClientRect(),T=m.clientX-b.left,v=m.clientY-b.top;let D=null,w=18;c.forEach((R,L)=>{const E=Math.hypot(R.x-T,R.y-v);E<w&&(w=E,D=L)}),s.value=D}function g(m){const d=a.value;if(!d)return;const b=d.getBoundingClientRect(),T=m.clientX-b.left,v=m.clientY-b.top;if(s.value===null){let R=null;c.forEach((L,E)=>{Math.hypot(L.x-T,L.y-v)<14&&(R=E)}),l.value=R;return}const D=[...t.state.gains??[]],w=(b.height*.5-v)/(b.height*.42)*18;D[s.value]=Math.max(-18,Math.min(18,Math.round(w*2)/2)),t.state.gains=D,i("param-change")}function M(m){t.state.bandCount=m,t.state.frequencies=Do(m),t.state.gains=new Array(m).fill(0),i("param-change")}return xa(()=>{f(),t.nodeId==="eq"&&(u=requestAnimationFrame(h))}),uo(()=>{u&&cancelAnimationFrame(u)}),cc(()=>[t.nodeId,t.state.cutoff],f),(m,d)=>n.nodeId==="hpf"?(ee(),re("div",Sh,[S("div",yh,[S("canvas",{ref_key:"hpfCanvasRef",ref:r,width:"460",height:"120"},null,512),S("div",bh,[S("span",null,[d[14]||(d[14]=Ct("Cutoff ",-1)),_t(K(fn),{item:K(pn).hpfCutoff},null,8,["item"])]),S("span",Eh,ae(n.state.cutoff)+" Hz",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"20",max:"300",step:"5",value:Number(n.state.cutoff??85),onInput:d[0]||(d[0]=b=>{n.state.cutoff=parseInt(b.target.value,10),i("param-change")})},null,40,Th),S("div",Ah,[S("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:d[1]||(d[1]=b=>{n.state.cutoff=65,i("param-change")})},"65 Hz Warm"),S("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:d[2]||(d[2]=b=>{n.state.cutoff=85,i("param-change")})},"85 Hz Vocal"),S("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:d[3]||(d[3]=b=>{n.state.cutoff=110,i("param-change")})},"110 Hz Tight")]),n.mode==="adv"?(ee(),re("div",wh,[d[16]||(d[16]=S("span",null,"Filter Slope",-1)),S("select",{class:"ra-field-input",value:String(n.state.slope??"18 dB/oct"),onChange:d[4]||(d[4]=b=>{n.state.slope=b.target.value,i("param-change")})},[...d[15]||(d[15]=[S("option",null,"12 dB/oct",-1),S("option",null,"18 dB/oct",-1),S("option",null,"24 dB/oct",-1)])],40,Rh)])):Ve("",!0)])])):n.nodeId==="eq"?(ee(),re("div",Ch,[S("div",Ph,[S("button",{type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.state.bandCount===5}]),onClick:d[5]||(d[5]=b=>M(5))},"5 Band",2),S("button",{type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.state.bandCount===10}]),onClick:d[6]||(d[6]=b=>M(10))},"10 Band",2),S("button",{type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.state.curveType==="bezier"}]),onClick:d[7]||(d[7]=b=>{n.state.curveType="bezier",i("param-change")})},"Bezier",2),S("button",{type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.state.curveType==="linear"}]),onClick:d[8]||(d[8]=b=>{n.state.curveType="linear",i("param-change")})},"Linear",2),S("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:d[9]||(d[9]=b=>{n.state.frequencies=K(Do)(Number(n.state.bandCount??10)),i("param-change")})},"Reset Freqs")]),S("canvas",{id:"eq-canvas",ref_key:"eqCanvasRef",ref:a,class:"ra-eq-canvas",onPointerdown:p,onPointermove:g,onPointerup:d[10]||(d[10]=b=>s.value=null)},null,544),S("div",Dh,[(ee(!0),re(ht,null,Pt(n.state.frequencies,(b,T)=>(ee(),re("div",{key:T,class:"ra-eq-band"},[S("span",Lh,ae((n.state.gains[T]??0).toFixed(1)),1),S("input",{type:"range",min:"-18",max:"18",step:"0.5",value:n.state.gains[T]??0,onInput:v=>{n.state.gains[T]=parseFloat(v.target.value),i("param-change")}},null,40,Ih),S("span",null,ae(K(xu)(b)),1)]))),128))])])):n.nodeId==="denoise"?(ee(),re("div",Uh,[S("div",Nh,[S("div",Fh,[S("span",null,"AI Model (Hardware: "+ae(n.hardwareTier.toUpperCase())+")",1),S("select",{class:"ra-field-input",value:String(n.state.model??"RNNoise"),onChange:d[11]||(d[11]=b=>{n.state.model=b.target.value,i("param-change")})},[d[17]||(d[17]=S("option",{value:"RNNoise"},"RNNoise (Low CPU · Real-Time)",-1)),S("option",{value:"DeepFilterNet",disabled:n.hardwareTier==="budget"},"DeepFilterNet (Heavy Studio)",8,Bh)],40,Oh)]),S("div",kh,[S("span",null,[d[18]||(d[18]=Ct("Suppression Cap ",-1)),_t(K(fn),{item:K(pn).denoiseLimit},null,8,["item"])]),S("span",zh,ae(n.state.limit)+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0",max:"60",step:"1",value:Number(n.state.limit??28),onInput:d[12]||(d[12]=b=>{n.state.limit=parseInt(b.target.value,10),i("param-change")})},null,40,Hh),n.mode==="adv"?(ee(),re(ht,{key:0},[S("div",Gh,[d[19]||(d[19]=S("span",null,"VAD Gate Threshold",-1)),S("span",Vh,ae(Number(n.state.vadThresh??.5).toFixed(2)),1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0.05",max:"0.95",step:"0.05",value:Number(n.state.vadThresh??.5),onInput:d[13]||(d[13]=b=>{n.state.vadThresh=parseFloat(b.target.value),i("param-change")})},null,40,Wh)],64)):Ve("",!0)])])):Ve("",!0)}}),Xh={key:0,class:"ra-ctrl-stack"},qh={class:"ra-ctrl-card"},Yh={class:"ra-ctrl-row"},jh=["value"],Kh=["value"],Zh=["value"],Jh={class:"ra-ctrl-row"},Qh={class:"ra-mono"},ef=["value"],tf={class:"ra-ctrl-row"},nf=["checked"],rf={class:"ra-ctrl-row"},af=["checked"],sf={class:"ra-ctrl-row"},of={class:"ra-mono"},lf=["value"],cf={key:1,class:"ra-ctrl-stack"},uf={id:"aec-diag-howl",class:"ra-banner-warn"},df={class:"ra-ctrl-row"},hf={class:"ra-ctrl-row"},ff=["checked"],pf={class:"ra-ctrl-grid"},mf={class:"ra-ctrl-card"},gf={class:"ra-ctrl-row"},vf=["checked"],_f={class:"ra-ctrl-row"},xf={class:"ra-mono"},Mf=["value"],Sf={class:"ra-ctrl-row"},yf=["checked"],bf={key:0,class:"ra-ctrl-row"},Ef={class:"ra-mono"},Tf=["value"],Af={class:"ra-ctrl-card"},wf=["value"],Rf=["value"],Cf={class:"ra-ctrl-row"},Pf={class:"ra-mono"},Df={class:"ra-ctrl-row"},Lf={class:"ra-mono"},If=["value"],Uf={class:"ra-ctrl-row"},Nf={class:"ra-mono"},Ff=["value"],Of={key:2,class:"ra-ctrl-stack"},Bf={class:"ra-ctrl-card"},kf={class:"ra-ctrl-row"},zf={class:"ra-mono"},Hf=["value"],Gf={class:"ra-ctrl-row"},Vf={class:"ra-mono"},Wf=["value"],$f={class:"ra-ctrl-row"},Xf={class:"ra-mono"},qf=["value"],Yf={class:"ra-ctrl-row"},jf={class:"ra-mono"},Kf=["value"],Zf={key:3,class:"ra-ctrl-stack"},Jf={class:"ra-ctrl-card"},Qf={class:"ra-ctrl-row"},ep={class:"ra-mono"},tp=["value"],np=["value"],ip={class:"ra-ctrl-row"},rp={class:"ra-mono"},ap=["value"],sp={class:"ra-ctrl-row"},op={class:"ra-mono"},lp=["value"],cp=kt({__name:"NodePanelIoAecAnc",props:{nodeId:{},state:{},mode:{},inputDevices:{},playbackOutputs:{},loopbackDevices:{},echoBurstPlaying:{type:Boolean},keepAecOnMonitor:{type:Boolean},telemetry:{}},emits:["param-change","input-mic-change","toggle-echo-burst","sync-loopback","toggle-keep-aec"],setup(n,{emit:e}){const t=n,i=e,r=bt(()=>{var o;return Number(((o=t.telemetry)==null?void 0:o.erle_db)??0).toFixed(1)}),a=bt(()=>{var o;return!!((o=t.telemetry)!=null&&o.howl_detected)});return(o,s)=>n.nodeId==="input"?(ee(),re("div",Xh,[S("div",qh,[S("div",Yh,[s[21]||(s[21]=S("label",{for:"input-mic-select"},"Microphone Input",-1)),S("select",{id:"input-mic-select",class:"ra-field-input",value:String(n.state.dev??""),onChange:s[0]||(s[0]=l=>{n.state.dev=l.target.value,i("input-mic-change",String(n.state.dev)),i("param-change")})},[n.inputDevices.length===0?(ee(),re("option",{key:0,value:String(n.state.dev??"Default Microphone")},ae(n.state.dev),9,Kh)):Ve("",!0),(ee(!0),re(ht,null,Pt(n.inputDevices,l=>(ee(),re("option",{key:l.index,value:l.name},ae(l.name),9,Zh))),128))],40,jh)]),S("div",Jh,[s[22]||(s[22]=S("span",null,"Digital Preamp Trim",-1)),S("span",Qh,ae(Number(n.state.trim??0).toFixed(1))+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-18",max:"24",step:"0.5",value:Number(n.state.trim??0),onInput:s[1]||(s[1]=l=>{n.state.trim=parseFloat(l.target.value),i("param-change")})},null,40,ef),n.mode==="adv"?(ee(),re(ht,{key:0},[S("label",tf,[S("input",{type:"checkbox",checked:!!n.state.dcBlock,onChange:s[2]||(s[2]=l=>{n.state.dcBlock=l.target.checked,i("param-change")})},null,40,nf),s[23]||(s[23]=Ct(" DC Offset Block Filter",-1))]),S("label",rf,[S("input",{type:"checkbox",checked:!!n.state.phaseInvert,onChange:s[3]||(s[3]=l=>{n.state.phaseInvert=l.target.checked,i("param-change")})},null,40,af),s[24]||(s[24]=Ct(" Invert Polarity (180 deg)",-1))]),S("div",sf,[s[25]||(s[25]=S("span",null,"Gain Smooth (ms)",-1)),S("span",of,ae(n.state.gainSmoothMs??5)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"1",max:"50",step:"1",value:Number(n.state.gainSmoothMs??5),onInput:s[4]||(s[4]=l=>{n.state.gainSmoothMs=parseFloat(l.target.value),i("param-change")})},null,40,lf)],64)):Ve("",!0)])])):n.nodeId==="aec"?(ee(),re("div",cf,[S("div",uf,[S("div",df,[S("span",null,ae(a.value?"Feedback risk detected — verify headphones or enable Keep AEC during Solo.":"STANDBY (NO SPEAKER REF) — select loopback output or run Echo Test Burst to verify cancellation."),1),S("label",hf,[S("input",{type:"checkbox",checked:n.keepAecOnMonitor,onChange:s[5]||(s[5]=l=>i("toggle-keep-aec",l.target.checked))},null,40,ff),s[26]||(s[26]=Ct(" Keep AEC",-1))])])]),S("div",pf,[S("div",mf,[S("div",gf,[S("span",null,[s[27]||(s[27]=Ct("Speaker Bleed Cancel ",-1)),_t(K(fn),{item:K(pn).cancelSpeakerLoop},null,8,["item"])]),S("input",{type:"checkbox",checked:!!n.state.cancelSpeakerLoop,onChange:s[6]||(s[6]=l=>{n.state.cancelSpeakerLoop=l.target.checked,i("param-change")})},null,40,vf)]),S("div",_f,[S("span",null,[s[28]||(s[28]=Ct("AEC Strength ",-1)),_t(K(fn),{item:K(pn).aecStrength},null,8,["item"])]),S("span",xf,ae(n.state.aecStrength??75)+"%",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0",max:"100",step:"1",value:Number(n.state.aecStrength??75),onInput:s[7]||(s[7]=l=>{n.state.aecStrength=parseFloat(l.target.value),i("param-change")})},null,40,Mf),S("div",Sf,[S("span",null,[s[29]||(s[29]=Ct("Spectral Dereverb ",-1)),_t(K(fn),{item:K(pn).dereverbEnabled},null,8,["item"])]),S("input",{type:"checkbox",checked:!!n.state.dereverbEnabled,onChange:s[8]||(s[8]=l=>{n.state.dereverbEnabled=l.target.checked,i("param-change")})},null,40,yf)]),n.state.dereverbEnabled?(ee(),re("div",bf,[s[30]||(s[30]=S("span",null,"Dereverb Amount",-1)),S("span",Ef,ae(n.state.dereverbStrength??45)+"%",1)])):Ve("",!0),n.state.dereverbEnabled?(ee(),re("input",{key:1,type:"range",class:"ra-ctrl-slider",min:"0",max:"100",step:"1",value:Number(n.state.dereverbStrength??45),onInput:s[9]||(s[9]=l=>{n.state.dereverbStrength=parseFloat(l.target.value),i("param-change")})},null,40,Tf)):Ve("",!0)]),S("div",Af,[s[35]||(s[35]=S("label",{for:"aec-ref-device-select"},"WASAPI Loopback Reference",-1)),S("select",{id:"aec-ref-device-select",class:"ra-field-input",value:String(n.state.refDevice??"default"),onChange:s[10]||(s[10]=l=>{n.state.refDevice=l.target.value,i("sync-loopback",String(n.state.refDevice),!!n.state.cancelSpeakerLoop),i("param-change")})},[s[31]||(s[31]=S("option",{value:"default"},"System Default Playback",-1)),(ee(!0),re(ht,null,Pt(n.loopbackDevices,l=>(ee(),re("option",{key:l.index,value:String(l.index)},ae(l.name),9,Rf))),128))],40,wf),S("div",Cf,[s[32]||(s[32]=S("span",null,"Measured ERLE",-1)),S("span",Pf,ae(r.value)+" dB",1)]),S("button",{id:"btn-aec-echo-burst",type:"button",class:"ra-btn ra-btn--primary",onClick:s[11]||(s[11]=l=>i("toggle-echo-burst"))},ae(n.echoBurstPlaying?"Stop Echo Test Burst":"Play Echo Test Burst"),1),n.mode==="adv"?(ee(),re(ht,{key:0},[S("div",Df,[s[33]||(s[33]=S("span",null,"Filter Tail (ms)",-1)),S("span",Lf,ae(n.state.tailMs??128)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"32",max:"256",step:"16",value:Number(n.state.tailMs??128),onInput:s[12]||(s[12]=l=>{n.state.tailMs=parseFloat(l.target.value),i("param-change")})},null,40,If),S("div",Uf,[s[34]||(s[34]=S("span",null,"DTD Sensitivity",-1)),S("span",Nf,ae(Number(n.state.dtdSensitivity??.55).toFixed(2)),1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0.1",max:"0.95",step:"0.05",value:Number(n.state.dtdSensitivity??.55),onInput:s[13]||(s[13]=l=>{n.state.dtdSensitivity=parseFloat(l.target.value),i("param-change")})},null,40,Ff)],64)):Ve("",!0)])])])):n.nodeId==="anc_input"||n.nodeId==="anc_filter"?(ee(),re("div",Of,[S("div",Bf,[n.nodeId==="anc_input"?(ee(),re(ht,{key:0},[S("div",kf,[s[36]||(s[36]=S("span",null,"Ref Mic Trim",-1)),S("span",zf,ae(n.state.trim??0)+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-18",max:"18",step:"0.5",value:Number(n.state.trim??0),onInput:s[14]||(s[14]=l=>{n.state.trim=parseFloat(l.target.value),i("param-change")})},null,40,Hf),S("div",Gf,[s[37]||(s[37]=S("span",null,"Acoustic Delay Comp",-1)),S("span",Vf,ae(n.state.delayComp??2.5)+" ms",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0",max:"15",step:"0.1",value:Number(n.state.delayComp??2.5),onInput:s[15]||(s[15]=l=>{n.state.delayComp=parseFloat(l.target.value),i("param-change")})},null,40,Wf)],64)):(ee(),re(ht,{key:1},[S("div",$f,[s[38]||(s[38]=S("span",null,"Cancellation Depth",-1)),S("span",Xf,ae(n.state.depthDb??-18)+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-36",max:"0",step:"1",value:Number(n.state.depthDb??-18),onInput:s[16]||(s[16]=l=>{n.state.depthDb=parseFloat(l.target.value),i("param-change")})},null,40,qf),S("div",Yf,[s[39]||(s[39]=S("span",null,"Leakage Protection",-1)),S("span",jf,ae(n.state.leakProtect??45)+"%",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"0",max:"100",step:"1",value:Number(n.state.leakProtect??45),onInput:s[17]||(s[17]=l=>{n.state.leakProtect=parseInt(l.target.value,10),i("param-change")})},null,40,Kf)],64))])])):n.nodeId==="output"?(ee(),re("div",Zf,[S("div",Jf,[S("div",Qf,[s[40]||(s[40]=S("span",null,"Virtual Output Destination",-1)),S("span",ep,ae(n.state.dest),1)]),n.playbackOutputs.length>0?(ee(),re("select",{key:0,class:"ra-field-input",value:String(n.state.dest??""),onChange:s[18]||(s[18]=l=>{n.state.dest=l.target.value,i("param-change")})},[(ee(!0),re(ht,null,Pt(n.playbackOutputs,l=>(ee(),re("option",{key:l.index,value:l.name},ae(l.name),9,np))),128))],40,tp)):Ve("",!0),S("div",ip,[s[41]||(s[41]=S("span",null,"Master Output Gain",-1)),S("span",rp,ae(Number(n.state.gain??0).toFixed(1))+" dB",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-24",max:"12",step:"0.5",value:Number(n.state.gain??0),onInput:s[19]||(s[19]=l=>{n.state.gain=parseFloat(l.target.value),i("param-change")})},null,40,ap),S("div",sp,[s[42]||(s[42]=S("span",null,"Output Hard Ceiling",-1)),S("span",op,ae(Number(n.state.outputCap??0).toFixed(1))+" dBFS",1)]),S("input",{type:"range",class:"ra-ctrl-slider",min:"-12",max:"0",step:"0.1",value:Number(n.state.outputCap??0),onInput:s[20]||(s[20]=l=>{n.state.outputCap=parseFloat(l.target.value),i("param-change")})},null,40,lp)])])):Ve("",!0)}}),up={id:"popup-mode-toggle",class:"ra-flex-row"},dp={id:"popup-rec-label"},hp={key:0,id:"popup-node-body",class:"ra-ctrl-stack"},fp={key:0,class:"ra-preset-bar"},pp=["value"],mp=["value"],gp=kt({__name:"NodeModal",props:{nodeId:{},tempState:{},globalMode:{},hardwareTier:{},inputDevices:{},playbackOutputs:{},loopbackDevices:{},echoBurstPlaying:{type:Boolean},recordingActive:{type:Boolean},keepAecOnMonitor:{type:Boolean},telemetry:{}},emits:["close","apply","param-change","input-mic-change","toggle-echo-burst","sync-loopback","toggle-keep-aec","calibrate-gate","toggle-record"],setup(n,{emit:e}){var l;const t=n,i=e,r=ke(((l=t.tempState)==null?void 0:l.mode)??t.globalMode),a=bt(()=>t.nodeId?dc[t.nodeId]:null),o=bt(()=>t.nodeId?Hu(t.nodeId):{});function s(c){!t.tempState||!c||!o.value[c]||(Object.assign(t.tempState,o.value[c].values),t.tempState._activePreset=c,i("param-change"))}return(c,u)=>{var f;return ee(),Fi(K(vs),{open:!!(n.nodeId&&n.tempState),title:((f=a.value)==null?void 0:f.title)??"Node","modal-id":"node-modal","panel-id":"node-modal-window","title-id":"popup-node-title",onClose:u[15]||(u[15]=h=>i("close"))},{"header-extra":$n(()=>[S("div",up,[S("button",{id:"btn-mode-basic",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="basic"}]),onClick:u[0]||(u[0]=h=>r.value="basic")},"Basic",2),S("button",{id:"btn-mode-adv",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="adv"}]),onClick:u[1]||(u[1]=h=>r.value="adv")},"Advanced",2)])]),"header-actions":$n(()=>[n.tempState?(ee(),re("button",{key:0,id:"popup-bypass-btn",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--danger":n.tempState.bypassed}]),onClick:u[2]||(u[2]=h=>{n.tempState.bypassed=!n.tempState.bypassed,i("param-change")})},ae(n.tempState.bypassed?"Bypassed":"Active"),3)):Ve("",!0),S("button",{id:"popup-rec-btn",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--danger":n.recordingActive}]),onClick:u[3]||(u[3]=h=>i("toggle-record"))},[S("span",dp,ae(n.recordingActive?"Stop Rec":"Solo Rec"),1)],2),u[16]||(u[16]=S("a",{id:"popup-review-btn",href:"review.html",class:"ra-btn ra-btn--sm"},"Review A/B",-1))]),footer:$n(()=>[S("button",{type:"button",class:"ra-btn",onClick:u[13]||(u[13]=h=>i("close"))},"Cancel"),S("button",{type:"button",class:"ra-btn ra-btn--primary",onClick:u[14]||(u[14]=h=>i("apply"))},"Apply & Save")]),default:$n(()=>[n.nodeId&&n.tempState?(ee(),re("div",hp,[Object.keys(o.value).length>0?(ee(),re("div",fp,[u[18]||(u[18]=S("span",{class:"ra-text-dim"},"Preset:",-1)),S("select",{class:"ra-field-input",value:String(n.tempState._activePreset??""),onChange:u[4]||(u[4]=h=>s(h.target.value))},[u[17]||(u[17]=S("option",{value:""},"Custom / Select Preset",-1)),(ee(!0),re(ht,null,Pt(o.value,(h,p)=>(ee(),re("option",{key:p,value:p},ae(h.label),9,mp))),128))],40,pp)])):Ve("",!0),["input","aec","anc_input","anc_filter","output"].includes(n.nodeId)?(ee(),Fi(cp,{key:1,"node-id":n.nodeId,state:n.tempState,mode:r.value,"input-devices":n.inputDevices,"playback-outputs":n.playbackOutputs,"loopback-devices":n.loopbackDevices,"echo-burst-playing":n.echoBurstPlaying,"keep-aec-on-monitor":n.keepAecOnMonitor,telemetry:n.telemetry,onParamChange:u[5]||(u[5]=h=>i("param-change")),onInputMicChange:u[6]||(u[6]=h=>i("input-mic-change",h)),onToggleEchoBurst:u[7]||(u[7]=h=>i("toggle-echo-burst")),onSyncLoopback:u[8]||(u[8]=(h,p)=>i("sync-loopback",h,p)),onToggleKeepAec:u[9]||(u[9]=h=>i("toggle-keep-aec",h))},null,8,["node-id","state","mode","input-devices","playback-outputs","loopback-devices","echo-burst-playing","keep-aec-on-monitor","telemetry"])):["gate","comp","limiter"].includes(n.nodeId)?(ee(),Fi(gh,{key:2,"node-id":n.nodeId,state:n.tempState,mode:r.value,telemetry:n.telemetry,onParamChange:u[10]||(u[10]=h=>i("param-change")),onCalibrateGate:u[11]||(u[11]=h=>i("calibrate-gate"))},null,8,["node-id","state","mode","telemetry"])):(ee(),Fi($h,{key:3,"node-id":n.nodeId,state:n.tempState,mode:r.value,"hardware-tier":n.hardwareTier,telemetry:n.telemetry,onParamChange:u[12]||(u[12]=h=>i("param-change"))},null,8,["node-id","state","mode","hardware-tier","telemetry"]))])):Ve("",!0)]),_:1},8,["open","title"])}}});/**
 * @license
 * Copyright 2010-2024 Three.js Authors
 * SPDX-License-Identifier: MIT
 */const ho="170",vp=0,Lo=1,_p=2,pc=1,xp=2,Tn=3,jn=0,Ft=1,wn=2,Xn=0,Bi=1,Io=2,Uo=3,No=4,Mp=5,oi=100,Sp=101,yp=102,bp=103,Ep=104,Tp=200,Ap=201,wp=202,Rp=203,_s=204,xs=205,Cp=206,Pp=207,Dp=208,Lp=209,Ip=210,Up=211,Np=212,Fp=213,Op=214,Ms=0,Ss=1,ys=2,Hi=3,bs=4,Es=5,Ts=6,As=7,mc=0,Bp=1,kp=2,qn=0,zp=1,Hp=2,Gp=3,Vp=4,Wp=5,$p=6,Xp=7,gc=300,Gi=301,Vi=302,ws=303,Rs=304,Ma=306,Cs=1e3,ci=1001,Ps=1002,on=1003,qp=1004,Pr=1005,mn=1006,Ca=1007,ui=1008,Ln=1009,vc=1010,_c=1011,gr=1012,fo=1013,hi=1014,Rn=1015,xr=1016,po=1017,mo=1018,Wi=1020,xc=35902,Mc=1021,Sc=1022,sn=1023,yc=1024,bc=1025,ki=1026,$i=1027,Ec=1028,go=1029,Tc=1030,vo=1031,_o=1033,na=33776,ia=33777,ra=33778,aa=33779,Ds=35840,Ls=35841,Is=35842,Us=35843,Ns=36196,Fs=37492,Os=37496,Bs=37808,ks=37809,zs=37810,Hs=37811,Gs=37812,Vs=37813,Ws=37814,$s=37815,Xs=37816,qs=37817,Ys=37818,js=37819,Ks=37820,Zs=37821,sa=36492,Js=36494,Qs=36495,Ac=36283,eo=36284,to=36285,no=36286,Yp=3200,jp=3201,Kp=0,Zp=1,Wn="",Kt="srgb",ji="srgb-linear",Sa="linear",Je="srgb",Mi=7680,Fo=519,Jp=512,Qp=513,em=514,wc=515,tm=516,nm=517,im=518,rm=519,Oo=35044,Bo="300 es",Cn=2e3,fa=2001;class Ki{addEventListener(e,t){this._listeners===void 0&&(this._listeners={});const i=this._listeners;i[e]===void 0&&(i[e]=[]),i[e].indexOf(t)===-1&&i[e].push(t)}hasEventListener(e,t){if(this._listeners===void 0)return!1;const i=this._listeners;return i[e]!==void 0&&i[e].indexOf(t)!==-1}removeEventListener(e,t){if(this._listeners===void 0)return;const r=this._listeners[e];if(r!==void 0){const a=r.indexOf(t);a!==-1&&r.splice(a,1)}}dispatchEvent(e){if(this._listeners===void 0)return;const i=this._listeners[e.type];if(i!==void 0){e.target=this;const r=i.slice(0);for(let a=0,o=r.length;a<o;a++)r[a].call(this,e);e.target=null}}}const Tt=["00","01","02","03","04","05","06","07","08","09","0a","0b","0c","0d","0e","0f","10","11","12","13","14","15","16","17","18","19","1a","1b","1c","1d","1e","1f","20","21","22","23","24","25","26","27","28","29","2a","2b","2c","2d","2e","2f","30","31","32","33","34","35","36","37","38","39","3a","3b","3c","3d","3e","3f","40","41","42","43","44","45","46","47","48","49","4a","4b","4c","4d","4e","4f","50","51","52","53","54","55","56","57","58","59","5a","5b","5c","5d","5e","5f","60","61","62","63","64","65","66","67","68","69","6a","6b","6c","6d","6e","6f","70","71","72","73","74","75","76","77","78","79","7a","7b","7c","7d","7e","7f","80","81","82","83","84","85","86","87","88","89","8a","8b","8c","8d","8e","8f","90","91","92","93","94","95","96","97","98","99","9a","9b","9c","9d","9e","9f","a0","a1","a2","a3","a4","a5","a6","a7","a8","a9","aa","ab","ac","ad","ae","af","b0","b1","b2","b3","b4","b5","b6","b7","b8","b9","ba","bb","bc","bd","be","bf","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","ca","cb","cc","cd","ce","cf","d0","d1","d2","d3","d4","d5","d6","d7","d8","d9","da","db","dc","dd","de","df","e0","e1","e2","e3","e4","e5","e6","e7","e8","e9","ea","eb","ec","ed","ee","ef","f0","f1","f2","f3","f4","f5","f6","f7","f8","f9","fa","fb","fc","fd","fe","ff"],Pa=Math.PI/180,io=180/Math.PI;function Mr(){const n=Math.random()*4294967295|0,e=Math.random()*4294967295|0,t=Math.random()*4294967295|0,i=Math.random()*4294967295|0;return(Tt[n&255]+Tt[n>>8&255]+Tt[n>>16&255]+Tt[n>>24&255]+"-"+Tt[e&255]+Tt[e>>8&255]+"-"+Tt[e>>16&15|64]+Tt[e>>24&255]+"-"+Tt[t&63|128]+Tt[t>>8&255]+"-"+Tt[t>>16&255]+Tt[t>>24&255]+Tt[i&255]+Tt[i>>8&255]+Tt[i>>16&255]+Tt[i>>24&255]).toLowerCase()}function Nt(n,e,t){return Math.max(e,Math.min(t,n))}function am(n,e){return(n%e+e)%e}function Da(n,e,t){return(1-t)*n+t*e}function rr(n,e){switch(e.constructor){case Float32Array:return n;case Uint32Array:return n/4294967295;case Uint16Array:return n/65535;case Uint8Array:return n/255;case Int32Array:return Math.max(n/2147483647,-1);case Int16Array:return Math.max(n/32767,-1);case Int8Array:return Math.max(n/127,-1);default:throw new Error("Invalid component type.")}}function It(n,e){switch(e.constructor){case Float32Array:return n;case Uint32Array:return Math.round(n*4294967295);case Uint16Array:return Math.round(n*65535);case Uint8Array:return Math.round(n*255);case Int32Array:return Math.round(n*2147483647);case Int16Array:return Math.round(n*32767);case Int8Array:return Math.round(n*127);default:throw new Error("Invalid component type.")}}class tt{constructor(e=0,t=0){tt.prototype.isVector2=!0,this.x=e,this.y=t}get width(){return this.x}set width(e){this.x=e}get height(){return this.y}set height(e){this.y=e}set(e,t){return this.x=e,this.y=t,this}setScalar(e){return this.x=e,this.y=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setComponent(e,t){switch(e){case 0:this.x=t;break;case 1:this.y=t;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y)}copy(e){return this.x=e.x,this.y=e.y,this}add(e){return this.x+=e.x,this.y+=e.y,this}addScalar(e){return this.x+=e,this.y+=e,this}addVectors(e,t){return this.x=e.x+t.x,this.y=e.y+t.y,this}addScaledVector(e,t){return this.x+=e.x*t,this.y+=e.y*t,this}sub(e){return this.x-=e.x,this.y-=e.y,this}subScalar(e){return this.x-=e,this.y-=e,this}subVectors(e,t){return this.x=e.x-t.x,this.y=e.y-t.y,this}multiply(e){return this.x*=e.x,this.y*=e.y,this}multiplyScalar(e){return this.x*=e,this.y*=e,this}divide(e){return this.x/=e.x,this.y/=e.y,this}divideScalar(e){return this.multiplyScalar(1/e)}applyMatrix3(e){const t=this.x,i=this.y,r=e.elements;return this.x=r[0]*t+r[3]*i+r[6],this.y=r[1]*t+r[4]*i+r[7],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this}clamp(e,t){return this.x=Math.max(e.x,Math.min(t.x,this.x)),this.y=Math.max(e.y,Math.min(t.y,this.y)),this}clampScalar(e,t){return this.x=Math.max(e,Math.min(t,this.x)),this.y=Math.max(e,Math.min(t,this.y)),this}clampLength(e,t){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(t,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(e){return this.x*e.x+this.y*e.y}cross(e){return this.x*e.y-this.y*e.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(e){const t=Math.sqrt(this.lengthSq()*e.lengthSq());if(t===0)return Math.PI/2;const i=this.dot(e)/t;return Math.acos(Nt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const t=this.x-e.x,i=this.y-e.y;return t*t+i*i}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,t){return this.x+=(e.x-this.x)*t,this.y+=(e.y-this.y)*t,this}lerpVectors(e,t,i){return this.x=e.x+(t.x-e.x)*i,this.y=e.y+(t.y-e.y)*i,this}equals(e){return e.x===this.x&&e.y===this.y}fromArray(e,t=0){return this.x=e[t],this.y=e[t+1],this}toArray(e=[],t=0){return e[t]=this.x,e[t+1]=this.y,e}fromBufferAttribute(e,t){return this.x=e.getX(t),this.y=e.getY(t),this}rotateAround(e,t){const i=Math.cos(t),r=Math.sin(t),a=this.x-e.x,o=this.y-e.y;return this.x=a*i-o*r+e.x,this.y=a*r+o*i+e.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}}class Ue{constructor(e,t,i,r,a,o,s,l,c){Ue.prototype.isMatrix3=!0,this.elements=[1,0,0,0,1,0,0,0,1],e!==void 0&&this.set(e,t,i,r,a,o,s,l,c)}set(e,t,i,r,a,o,s,l,c){const u=this.elements;return u[0]=e,u[1]=r,u[2]=s,u[3]=t,u[4]=a,u[5]=l,u[6]=i,u[7]=o,u[8]=c,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(e){const t=this.elements,i=e.elements;return t[0]=i[0],t[1]=i[1],t[2]=i[2],t[3]=i[3],t[4]=i[4],t[5]=i[5],t[6]=i[6],t[7]=i[7],t[8]=i[8],this}extractBasis(e,t,i){return e.setFromMatrix3Column(this,0),t.setFromMatrix3Column(this,1),i.setFromMatrix3Column(this,2),this}setFromMatrix4(e){const t=e.elements;return this.set(t[0],t[4],t[8],t[1],t[5],t[9],t[2],t[6],t[10]),this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,t){const i=e.elements,r=t.elements,a=this.elements,o=i[0],s=i[3],l=i[6],c=i[1],u=i[4],f=i[7],h=i[2],p=i[5],g=i[8],M=r[0],m=r[3],d=r[6],b=r[1],T=r[4],v=r[7],D=r[2],w=r[5],R=r[8];return a[0]=o*M+s*b+l*D,a[3]=o*m+s*T+l*w,a[6]=o*d+s*v+l*R,a[1]=c*M+u*b+f*D,a[4]=c*m+u*T+f*w,a[7]=c*d+u*v+f*R,a[2]=h*M+p*b+g*D,a[5]=h*m+p*T+g*w,a[8]=h*d+p*v+g*R,this}multiplyScalar(e){const t=this.elements;return t[0]*=e,t[3]*=e,t[6]*=e,t[1]*=e,t[4]*=e,t[7]*=e,t[2]*=e,t[5]*=e,t[8]*=e,this}determinant(){const e=this.elements,t=e[0],i=e[1],r=e[2],a=e[3],o=e[4],s=e[5],l=e[6],c=e[7],u=e[8];return t*o*u-t*s*c-i*a*u+i*s*l+r*a*c-r*o*l}invert(){const e=this.elements,t=e[0],i=e[1],r=e[2],a=e[3],o=e[4],s=e[5],l=e[6],c=e[7],u=e[8],f=u*o-s*c,h=s*l-u*a,p=c*a-o*l,g=t*f+i*h+r*p;if(g===0)return this.set(0,0,0,0,0,0,0,0,0);const M=1/g;return e[0]=f*M,e[1]=(r*c-u*i)*M,e[2]=(s*i-r*o)*M,e[3]=h*M,e[4]=(u*t-r*l)*M,e[5]=(r*a-s*t)*M,e[6]=p*M,e[7]=(i*l-c*t)*M,e[8]=(o*t-i*a)*M,this}transpose(){let e;const t=this.elements;return e=t[1],t[1]=t[3],t[3]=e,e=t[2],t[2]=t[6],t[6]=e,e=t[5],t[5]=t[7],t[7]=e,this}getNormalMatrix(e){return this.setFromMatrix4(e).invert().transpose()}transposeIntoArray(e){const t=this.elements;return e[0]=t[0],e[1]=t[3],e[2]=t[6],e[3]=t[1],e[4]=t[4],e[5]=t[7],e[6]=t[2],e[7]=t[5],e[8]=t[8],this}setUvTransform(e,t,i,r,a,o,s){const l=Math.cos(a),c=Math.sin(a);return this.set(i*l,i*c,-i*(l*o+c*s)+o+e,-r*c,r*l,-r*(-c*o+l*s)+s+t,0,0,1),this}scale(e,t){return this.premultiply(La.makeScale(e,t)),this}rotate(e){return this.premultiply(La.makeRotation(-e)),this}translate(e,t){return this.premultiply(La.makeTranslation(e,t)),this}makeTranslation(e,t){return e.isVector2?this.set(1,0,e.x,0,1,e.y,0,0,1):this.set(1,0,e,0,1,t,0,0,1),this}makeRotation(e){const t=Math.cos(e),i=Math.sin(e);return this.set(t,-i,0,i,t,0,0,0,1),this}makeScale(e,t){return this.set(e,0,0,0,t,0,0,0,1),this}equals(e){const t=this.elements,i=e.elements;for(let r=0;r<9;r++)if(t[r]!==i[r])return!1;return!0}fromArray(e,t=0){for(let i=0;i<9;i++)this.elements[i]=e[i+t];return this}toArray(e=[],t=0){const i=this.elements;return e[t]=i[0],e[t+1]=i[1],e[t+2]=i[2],e[t+3]=i[3],e[t+4]=i[4],e[t+5]=i[5],e[t+6]=i[6],e[t+7]=i[7],e[t+8]=i[8],e}clone(){return new this.constructor().fromArray(this.elements)}}const La=new Ue;function Rc(n){for(let e=n.length-1;e>=0;--e)if(n[e]>=65535)return!0;return!1}function pa(n){return document.createElementNS("http://www.w3.org/1999/xhtml",n)}function sm(){const n=pa("canvas");return n.style.display="block",n}const ko={};function hr(n){n in ko||(ko[n]=!0,console.warn(n))}function om(n,e,t){return new Promise(function(i,r){function a(){switch(n.clientWaitSync(e,n.SYNC_FLUSH_COMMANDS_BIT,0)){case n.WAIT_FAILED:r();break;case n.TIMEOUT_EXPIRED:setTimeout(a,t);break;default:i()}}setTimeout(a,t)})}function lm(n){const e=n.elements;e[2]=.5*e[2]+.5*e[3],e[6]=.5*e[6]+.5*e[7],e[10]=.5*e[10]+.5*e[11],e[14]=.5*e[14]+.5*e[15]}function cm(n){const e=n.elements;e[11]===-1?(e[10]=-e[10]-1,e[14]=-e[14]):(e[10]=-e[10],e[14]=-e[14]+1)}const Xe={enabled:!0,workingColorSpace:ji,spaces:{},convert:function(n,e,t){return this.enabled===!1||e===t||!e||!t||(this.spaces[e].transfer===Je&&(n.r=Dn(n.r),n.g=Dn(n.g),n.b=Dn(n.b)),this.spaces[e].primaries!==this.spaces[t].primaries&&(n.applyMatrix3(this.spaces[e].toXYZ),n.applyMatrix3(this.spaces[t].fromXYZ)),this.spaces[t].transfer===Je&&(n.r=zi(n.r),n.g=zi(n.g),n.b=zi(n.b))),n},fromWorkingColorSpace:function(n,e){return this.convert(n,this.workingColorSpace,e)},toWorkingColorSpace:function(n,e){return this.convert(n,e,this.workingColorSpace)},getPrimaries:function(n){return this.spaces[n].primaries},getTransfer:function(n){return n===Wn?Sa:this.spaces[n].transfer},getLuminanceCoefficients:function(n,e=this.workingColorSpace){return n.fromArray(this.spaces[e].luminanceCoefficients)},define:function(n){Object.assign(this.spaces,n)},_getMatrix:function(n,e,t){return n.copy(this.spaces[e].toXYZ).multiply(this.spaces[t].fromXYZ)},_getDrawingBufferColorSpace:function(n){return this.spaces[n].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(n=this.workingColorSpace){return this.spaces[n].workingColorSpaceConfig.unpackColorSpace}};function Dn(n){return n<.04045?n*.0773993808:Math.pow(n*.9478672986+.0521327014,2.4)}function zi(n){return n<.0031308?n*12.92:1.055*Math.pow(n,.41666)-.055}const zo=[.64,.33,.3,.6,.15,.06],Ho=[.2126,.7152,.0722],Go=[.3127,.329],Vo=new Ue().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),Wo=new Ue().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);Xe.define({[ji]:{primaries:zo,whitePoint:Go,transfer:Sa,toXYZ:Vo,fromXYZ:Wo,luminanceCoefficients:Ho,workingColorSpaceConfig:{unpackColorSpace:Kt},outputColorSpaceConfig:{drawingBufferColorSpace:Kt}},[Kt]:{primaries:zo,whitePoint:Go,transfer:Je,toXYZ:Vo,fromXYZ:Wo,luminanceCoefficients:Ho,outputColorSpaceConfig:{drawingBufferColorSpace:Kt}}});let Si;class um{static getDataURL(e){if(/^data:/i.test(e.src)||typeof HTMLCanvasElement>"u")return e.src;let t;if(e instanceof HTMLCanvasElement)t=e;else{Si===void 0&&(Si=pa("canvas")),Si.width=e.width,Si.height=e.height;const i=Si.getContext("2d");e instanceof ImageData?i.putImageData(e,0,0):i.drawImage(e,0,0,e.width,e.height),t=Si}return t.width>2048||t.height>2048?(console.warn("THREE.ImageUtils.getDataURL: Image converted to jpg for performance reasons",e),t.toDataURL("image/jpeg",.6)):t.toDataURL("image/png")}static sRGBToLinear(e){if(typeof HTMLImageElement<"u"&&e instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&e instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&e instanceof ImageBitmap){const t=pa("canvas");t.width=e.width,t.height=e.height;const i=t.getContext("2d");i.drawImage(e,0,0,e.width,e.height);const r=i.getImageData(0,0,e.width,e.height),a=r.data;for(let o=0;o<a.length;o++)a[o]=Dn(a[o]/255)*255;return i.putImageData(r,0,0),t}else if(e.data){const t=e.data.slice(0);for(let i=0;i<t.length;i++)t instanceof Uint8Array||t instanceof Uint8ClampedArray?t[i]=Math.floor(Dn(t[i]/255)*255):t[i]=Dn(t[i]);return{data:t,width:e.width,height:e.height}}else return console.warn("THREE.ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied."),e}}let dm=0;class Cc{constructor(e=null){this.isSource=!0,Object.defineProperty(this,"id",{value:dm++}),this.uuid=Mr(),this.data=e,this.dataReady=!0,this.version=0}set needsUpdate(e){e===!0&&this.version++}toJSON(e){const t=e===void 0||typeof e=="string";if(!t&&e.images[this.uuid]!==void 0)return e.images[this.uuid];const i={uuid:this.uuid,url:""},r=this.data;if(r!==null){let a;if(Array.isArray(r)){a=[];for(let o=0,s=r.length;o<s;o++)r[o].isDataTexture?a.push(Ia(r[o].image)):a.push(Ia(r[o]))}else a=Ia(r);i.url=a}return t||(e.images[this.uuid]=i),i}}function Ia(n){return typeof HTMLImageElement<"u"&&n instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&n instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&n instanceof ImageBitmap?um.getDataURL(n):n.data?{data:Array.from(n.data),width:n.width,height:n.height,type:n.data.constructor.name}:(console.warn("THREE.Texture: Unable to serialize Texture."),{})}let hm=0;class Ot extends Ki{constructor(e=Ot.DEFAULT_IMAGE,t=Ot.DEFAULT_MAPPING,i=ci,r=ci,a=mn,o=ui,s=sn,l=Ln,c=Ot.DEFAULT_ANISOTROPY,u=Wn){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:hm++}),this.uuid=Mr(),this.name="",this.source=new Cc(e),this.mipmaps=[],this.mapping=t,this.channel=0,this.wrapS=i,this.wrapT=r,this.magFilter=a,this.minFilter=o,this.anisotropy=c,this.format=s,this.internalFormat=null,this.type=l,this.offset=new tt(0,0),this.repeat=new tt(1,1),this.center=new tt(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new Ue,this.generateMipmaps=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=u,this.userData={},this.version=0,this.onUpdate=null,this.isRenderTargetTexture=!1,this.pmremVersion=0}get image(){return this.source.data}set image(e=null){this.source.data=e}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}clone(){return new this.constructor().copy(this)}copy(e){return this.name=e.name,this.source=e.source,this.mipmaps=e.mipmaps.slice(0),this.mapping=e.mapping,this.channel=e.channel,this.wrapS=e.wrapS,this.wrapT=e.wrapT,this.magFilter=e.magFilter,this.minFilter=e.minFilter,this.anisotropy=e.anisotropy,this.format=e.format,this.internalFormat=e.internalFormat,this.type=e.type,this.offset.copy(e.offset),this.repeat.copy(e.repeat),this.center.copy(e.center),this.rotation=e.rotation,this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrix.copy(e.matrix),this.generateMipmaps=e.generateMipmaps,this.premultiplyAlpha=e.premultiplyAlpha,this.flipY=e.flipY,this.unpackAlignment=e.unpackAlignment,this.colorSpace=e.colorSpace,this.userData=JSON.parse(JSON.stringify(e.userData)),this.needsUpdate=!0,this}toJSON(e){const t=e===void 0||typeof e=="string";if(!t&&e.textures[this.uuid]!==void 0)return e.textures[this.uuid];const i={metadata:{version:4.6,type:"Texture",generator:"Texture.toJSON"},uuid:this.uuid,name:this.name,image:this.source.toJSON(e).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(i.userData=this.userData),t||(e.textures[this.uuid]=i),i}dispose(){this.dispatchEvent({type:"dispose"})}transformUv(e){if(this.mapping!==gc)return e;if(e.applyMatrix3(this.matrix),e.x<0||e.x>1)switch(this.wrapS){case Cs:e.x=e.x-Math.floor(e.x);break;case ci:e.x=e.x<0?0:1;break;case Ps:Math.abs(Math.floor(e.x)%2)===1?e.x=Math.ceil(e.x)-e.x:e.x=e.x-Math.floor(e.x);break}if(e.y<0||e.y>1)switch(this.wrapT){case Cs:e.y=e.y-Math.floor(e.y);break;case ci:e.y=e.y<0?0:1;break;case Ps:Math.abs(Math.floor(e.y)%2)===1?e.y=Math.ceil(e.y)-e.y:e.y=e.y-Math.floor(e.y);break}return this.flipY&&(e.y=1-e.y),e}set needsUpdate(e){e===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(e){e===!0&&this.pmremVersion++}}Ot.DEFAULT_IMAGE=null;Ot.DEFAULT_MAPPING=gc;Ot.DEFAULT_ANISOTROPY=1;class mt{constructor(e=0,t=0,i=0,r=1){mt.prototype.isVector4=!0,this.x=e,this.y=t,this.z=i,this.w=r}get width(){return this.z}set width(e){this.z=e}get height(){return this.w}set height(e){this.w=e}set(e,t,i,r){return this.x=e,this.y=t,this.z=i,this.w=r,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this.w=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setW(e){return this.w=e,this}setComponent(e,t){switch(e){case 0:this.x=t;break;case 1:this.y=t;break;case 2:this.z=t;break;case 3:this.w=t;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this.w=e.w!==void 0?e.w:1,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this.w+=e.w,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this.w+=e,this}addVectors(e,t){return this.x=e.x+t.x,this.y=e.y+t.y,this.z=e.z+t.z,this.w=e.w+t.w,this}addScaledVector(e,t){return this.x+=e.x*t,this.y+=e.y*t,this.z+=e.z*t,this.w+=e.w*t,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this.w-=e.w,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this.w-=e,this}subVectors(e,t){return this.x=e.x-t.x,this.y=e.y-t.y,this.z=e.z-t.z,this.w=e.w-t.w,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this.w*=e.w,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this.w*=e,this}applyMatrix4(e){const t=this.x,i=this.y,r=this.z,a=this.w,o=e.elements;return this.x=o[0]*t+o[4]*i+o[8]*r+o[12]*a,this.y=o[1]*t+o[5]*i+o[9]*r+o[13]*a,this.z=o[2]*t+o[6]*i+o[10]*r+o[14]*a,this.w=o[3]*t+o[7]*i+o[11]*r+o[15]*a,this}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this.w/=e.w,this}divideScalar(e){return this.multiplyScalar(1/e)}setAxisAngleFromQuaternion(e){this.w=2*Math.acos(e.w);const t=Math.sqrt(1-e.w*e.w);return t<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=e.x/t,this.y=e.y/t,this.z=e.z/t),this}setAxisAngleFromRotationMatrix(e){let t,i,r,a;const l=e.elements,c=l[0],u=l[4],f=l[8],h=l[1],p=l[5],g=l[9],M=l[2],m=l[6],d=l[10];if(Math.abs(u-h)<.01&&Math.abs(f-M)<.01&&Math.abs(g-m)<.01){if(Math.abs(u+h)<.1&&Math.abs(f+M)<.1&&Math.abs(g+m)<.1&&Math.abs(c+p+d-3)<.1)return this.set(1,0,0,0),this;t=Math.PI;const T=(c+1)/2,v=(p+1)/2,D=(d+1)/2,w=(u+h)/4,R=(f+M)/4,L=(g+m)/4;return T>v&&T>D?T<.01?(i=0,r=.707106781,a=.707106781):(i=Math.sqrt(T),r=w/i,a=R/i):v>D?v<.01?(i=.707106781,r=0,a=.707106781):(r=Math.sqrt(v),i=w/r,a=L/r):D<.01?(i=.707106781,r=.707106781,a=0):(a=Math.sqrt(D),i=R/a,r=L/a),this.set(i,r,a,t),this}let b=Math.sqrt((m-g)*(m-g)+(f-M)*(f-M)+(h-u)*(h-u));return Math.abs(b)<.001&&(b=1),this.x=(m-g)/b,this.y=(f-M)/b,this.z=(h-u)/b,this.w=Math.acos((c+p+d-1)/2),this}setFromMatrixPosition(e){const t=e.elements;return this.x=t[12],this.y=t[13],this.z=t[14],this.w=t[15],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this.w=Math.min(this.w,e.w),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this.w=Math.max(this.w,e.w),this}clamp(e,t){return this.x=Math.max(e.x,Math.min(t.x,this.x)),this.y=Math.max(e.y,Math.min(t.y,this.y)),this.z=Math.max(e.z,Math.min(t.z,this.z)),this.w=Math.max(e.w,Math.min(t.w,this.w)),this}clampScalar(e,t){return this.x=Math.max(e,Math.min(t,this.x)),this.y=Math.max(e,Math.min(t,this.y)),this.z=Math.max(e,Math.min(t,this.z)),this.w=Math.max(e,Math.min(t,this.w)),this}clampLength(e,t){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(t,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z+this.w*e.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,t){return this.x+=(e.x-this.x)*t,this.y+=(e.y-this.y)*t,this.z+=(e.z-this.z)*t,this.w+=(e.w-this.w)*t,this}lerpVectors(e,t,i){return this.x=e.x+(t.x-e.x)*i,this.y=e.y+(t.y-e.y)*i,this.z=e.z+(t.z-e.z)*i,this.w=e.w+(t.w-e.w)*i,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z&&e.w===this.w}fromArray(e,t=0){return this.x=e[t],this.y=e[t+1],this.z=e[t+2],this.w=e[t+3],this}toArray(e=[],t=0){return e[t]=this.x,e[t+1]=this.y,e[t+2]=this.z,e[t+3]=this.w,e}fromBufferAttribute(e,t){return this.x=e.getX(t),this.y=e.getY(t),this.z=e.getZ(t),this.w=e.getW(t),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}}class fm extends Ki{constructor(e=1,t=1,i={}){super(),this.isRenderTarget=!0,this.width=e,this.height=t,this.depth=1,this.scissor=new mt(0,0,e,t),this.scissorTest=!1,this.viewport=new mt(0,0,e,t);const r={width:e,height:t,depth:1};i=Object.assign({generateMipmaps:!1,internalFormat:null,minFilter:mn,depthBuffer:!0,stencilBuffer:!1,resolveDepthBuffer:!0,resolveStencilBuffer:!0,depthTexture:null,samples:0,count:1},i);const a=new Ot(r,i.mapping,i.wrapS,i.wrapT,i.magFilter,i.minFilter,i.format,i.type,i.anisotropy,i.colorSpace);a.flipY=!1,a.generateMipmaps=i.generateMipmaps,a.internalFormat=i.internalFormat,this.textures=[];const o=i.count;for(let s=0;s<o;s++)this.textures[s]=a.clone(),this.textures[s].isRenderTargetTexture=!0;this.depthBuffer=i.depthBuffer,this.stencilBuffer=i.stencilBuffer,this.resolveDepthBuffer=i.resolveDepthBuffer,this.resolveStencilBuffer=i.resolveStencilBuffer,this.depthTexture=i.depthTexture,this.samples=i.samples}get texture(){return this.textures[0]}set texture(e){this.textures[0]=e}setSize(e,t,i=1){if(this.width!==e||this.height!==t||this.depth!==i){this.width=e,this.height=t,this.depth=i;for(let r=0,a=this.textures.length;r<a;r++)this.textures[r].image.width=e,this.textures[r].image.height=t,this.textures[r].image.depth=i;this.dispose()}this.viewport.set(0,0,e,t),this.scissor.set(0,0,e,t)}clone(){return new this.constructor().copy(this)}copy(e){this.width=e.width,this.height=e.height,this.depth=e.depth,this.scissor.copy(e.scissor),this.scissorTest=e.scissorTest,this.viewport.copy(e.viewport),this.textures.length=0;for(let i=0,r=e.textures.length;i<r;i++)this.textures[i]=e.textures[i].clone(),this.textures[i].isRenderTargetTexture=!0;const t=Object.assign({},e.texture.image);return this.texture.source=new Cc(t),this.depthBuffer=e.depthBuffer,this.stencilBuffer=e.stencilBuffer,this.resolveDepthBuffer=e.resolveDepthBuffer,this.resolveStencilBuffer=e.resolveStencilBuffer,e.depthTexture!==null&&(this.depthTexture=e.depthTexture.clone()),this.samples=e.samples,this}dispose(){this.dispatchEvent({type:"dispose"})}}class fi extends fm{constructor(e=1,t=1,i={}){super(e,t,i),this.isWebGLRenderTarget=!0}}class Pc extends Ot{constructor(e=null,t=1,i=1,r=1){super(null),this.isDataArrayTexture=!0,this.image={data:e,width:t,height:i,depth:r},this.magFilter=on,this.minFilter=on,this.wrapR=ci,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1,this.layerUpdates=new Set}addLayerUpdate(e){this.layerUpdates.add(e)}clearLayerUpdates(){this.layerUpdates.clear()}}class pm extends Ot{constructor(e=null,t=1,i=1,r=1){super(null),this.isData3DTexture=!0,this.image={data:e,width:t,height:i,depth:r},this.magFilter=on,this.minFilter=on,this.wrapR=ci,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}}class Sr{constructor(e=0,t=0,i=0,r=1){this.isQuaternion=!0,this._x=e,this._y=t,this._z=i,this._w=r}static slerpFlat(e,t,i,r,a,o,s){let l=i[r+0],c=i[r+1],u=i[r+2],f=i[r+3];const h=a[o+0],p=a[o+1],g=a[o+2],M=a[o+3];if(s===0){e[t+0]=l,e[t+1]=c,e[t+2]=u,e[t+3]=f;return}if(s===1){e[t+0]=h,e[t+1]=p,e[t+2]=g,e[t+3]=M;return}if(f!==M||l!==h||c!==p||u!==g){let m=1-s;const d=l*h+c*p+u*g+f*M,b=d>=0?1:-1,T=1-d*d;if(T>Number.EPSILON){const D=Math.sqrt(T),w=Math.atan2(D,d*b);m=Math.sin(m*w)/D,s=Math.sin(s*w)/D}const v=s*b;if(l=l*m+h*v,c=c*m+p*v,u=u*m+g*v,f=f*m+M*v,m===1-s){const D=1/Math.sqrt(l*l+c*c+u*u+f*f);l*=D,c*=D,u*=D,f*=D}}e[t]=l,e[t+1]=c,e[t+2]=u,e[t+3]=f}static multiplyQuaternionsFlat(e,t,i,r,a,o){const s=i[r],l=i[r+1],c=i[r+2],u=i[r+3],f=a[o],h=a[o+1],p=a[o+2],g=a[o+3];return e[t]=s*g+u*f+l*p-c*h,e[t+1]=l*g+u*h+c*f-s*p,e[t+2]=c*g+u*p+s*h-l*f,e[t+3]=u*g-s*f-l*h-c*p,e}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get w(){return this._w}set w(e){this._w=e,this._onChangeCallback()}set(e,t,i,r){return this._x=e,this._y=t,this._z=i,this._w=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(e){return this._x=e.x,this._y=e.y,this._z=e.z,this._w=e.w,this._onChangeCallback(),this}setFromEuler(e,t=!0){const i=e._x,r=e._y,a=e._z,o=e._order,s=Math.cos,l=Math.sin,c=s(i/2),u=s(r/2),f=s(a/2),h=l(i/2),p=l(r/2),g=l(a/2);switch(o){case"XYZ":this._x=h*u*f+c*p*g,this._y=c*p*f-h*u*g,this._z=c*u*g+h*p*f,this._w=c*u*f-h*p*g;break;case"YXZ":this._x=h*u*f+c*p*g,this._y=c*p*f-h*u*g,this._z=c*u*g-h*p*f,this._w=c*u*f+h*p*g;break;case"ZXY":this._x=h*u*f-c*p*g,this._y=c*p*f+h*u*g,this._z=c*u*g+h*p*f,this._w=c*u*f-h*p*g;break;case"ZYX":this._x=h*u*f-c*p*g,this._y=c*p*f+h*u*g,this._z=c*u*g-h*p*f,this._w=c*u*f+h*p*g;break;case"YZX":this._x=h*u*f+c*p*g,this._y=c*p*f+h*u*g,this._z=c*u*g-h*p*f,this._w=c*u*f-h*p*g;break;case"XZY":this._x=h*u*f-c*p*g,this._y=c*p*f-h*u*g,this._z=c*u*g+h*p*f,this._w=c*u*f+h*p*g;break;default:console.warn("THREE.Quaternion: .setFromEuler() encountered an unknown order: "+o)}return t===!0&&this._onChangeCallback(),this}setFromAxisAngle(e,t){const i=t/2,r=Math.sin(i);return this._x=e.x*r,this._y=e.y*r,this._z=e.z*r,this._w=Math.cos(i),this._onChangeCallback(),this}setFromRotationMatrix(e){const t=e.elements,i=t[0],r=t[4],a=t[8],o=t[1],s=t[5],l=t[9],c=t[2],u=t[6],f=t[10],h=i+s+f;if(h>0){const p=.5/Math.sqrt(h+1);this._w=.25/p,this._x=(u-l)*p,this._y=(a-c)*p,this._z=(o-r)*p}else if(i>s&&i>f){const p=2*Math.sqrt(1+i-s-f);this._w=(u-l)/p,this._x=.25*p,this._y=(r+o)/p,this._z=(a+c)/p}else if(s>f){const p=2*Math.sqrt(1+s-i-f);this._w=(a-c)/p,this._x=(r+o)/p,this._y=.25*p,this._z=(l+u)/p}else{const p=2*Math.sqrt(1+f-i-s);this._w=(o-r)/p,this._x=(a+c)/p,this._y=(l+u)/p,this._z=.25*p}return this._onChangeCallback(),this}setFromUnitVectors(e,t){let i=e.dot(t)+1;return i<Number.EPSILON?(i=0,Math.abs(e.x)>Math.abs(e.z)?(this._x=-e.y,this._y=e.x,this._z=0,this._w=i):(this._x=0,this._y=-e.z,this._z=e.y,this._w=i)):(this._x=e.y*t.z-e.z*t.y,this._y=e.z*t.x-e.x*t.z,this._z=e.x*t.y-e.y*t.x,this._w=i),this.normalize()}angleTo(e){return 2*Math.acos(Math.abs(Nt(this.dot(e),-1,1)))}rotateTowards(e,t){const i=this.angleTo(e);if(i===0)return this;const r=Math.min(1,t/i);return this.slerp(e,r),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(e){return this._x*e._x+this._y*e._y+this._z*e._z+this._w*e._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let e=this.length();return e===0?(this._x=0,this._y=0,this._z=0,this._w=1):(e=1/e,this._x=this._x*e,this._y=this._y*e,this._z=this._z*e,this._w=this._w*e),this._onChangeCallback(),this}multiply(e){return this.multiplyQuaternions(this,e)}premultiply(e){return this.multiplyQuaternions(e,this)}multiplyQuaternions(e,t){const i=e._x,r=e._y,a=e._z,o=e._w,s=t._x,l=t._y,c=t._z,u=t._w;return this._x=i*u+o*s+r*c-a*l,this._y=r*u+o*l+a*s-i*c,this._z=a*u+o*c+i*l-r*s,this._w=o*u-i*s-r*l-a*c,this._onChangeCallback(),this}slerp(e,t){if(t===0)return this;if(t===1)return this.copy(e);const i=this._x,r=this._y,a=this._z,o=this._w;let s=o*e._w+i*e._x+r*e._y+a*e._z;if(s<0?(this._w=-e._w,this._x=-e._x,this._y=-e._y,this._z=-e._z,s=-s):this.copy(e),s>=1)return this._w=o,this._x=i,this._y=r,this._z=a,this;const l=1-s*s;if(l<=Number.EPSILON){const p=1-t;return this._w=p*o+t*this._w,this._x=p*i+t*this._x,this._y=p*r+t*this._y,this._z=p*a+t*this._z,this.normalize(),this}const c=Math.sqrt(l),u=Math.atan2(c,s),f=Math.sin((1-t)*u)/c,h=Math.sin(t*u)/c;return this._w=o*f+this._w*h,this._x=i*f+this._x*h,this._y=r*f+this._y*h,this._z=a*f+this._z*h,this._onChangeCallback(),this}slerpQuaternions(e,t,i){return this.copy(e).slerp(t,i)}random(){const e=2*Math.PI*Math.random(),t=2*Math.PI*Math.random(),i=Math.random(),r=Math.sqrt(1-i),a=Math.sqrt(i);return this.set(r*Math.sin(e),r*Math.cos(e),a*Math.sin(t),a*Math.cos(t))}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._w===this._w}fromArray(e,t=0){return this._x=e[t],this._y=e[t+1],this._z=e[t+2],this._w=e[t+3],this._onChangeCallback(),this}toArray(e=[],t=0){return e[t]=this._x,e[t+1]=this._y,e[t+2]=this._z,e[t+3]=this._w,e}fromBufferAttribute(e,t){return this._x=e.getX(t),this._y=e.getY(t),this._z=e.getZ(t),this._w=e.getW(t),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}}class k{constructor(e=0,t=0,i=0){k.prototype.isVector3=!0,this.x=e,this.y=t,this.z=i}set(e,t,i){return i===void 0&&(i=this.z),this.x=e,this.y=t,this.z=i,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setComponent(e,t){switch(e){case 0:this.x=t;break;case 1:this.y=t;break;case 2:this.z=t;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this}addVectors(e,t){return this.x=e.x+t.x,this.y=e.y+t.y,this.z=e.z+t.z,this}addScaledVector(e,t){return this.x+=e.x*t,this.y+=e.y*t,this.z+=e.z*t,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this}subVectors(e,t){return this.x=e.x-t.x,this.y=e.y-t.y,this.z=e.z-t.z,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this}multiplyVectors(e,t){return this.x=e.x*t.x,this.y=e.y*t.y,this.z=e.z*t.z,this}applyEuler(e){return this.applyQuaternion($o.setFromEuler(e))}applyAxisAngle(e,t){return this.applyQuaternion($o.setFromAxisAngle(e,t))}applyMatrix3(e){const t=this.x,i=this.y,r=this.z,a=e.elements;return this.x=a[0]*t+a[3]*i+a[6]*r,this.y=a[1]*t+a[4]*i+a[7]*r,this.z=a[2]*t+a[5]*i+a[8]*r,this}applyNormalMatrix(e){return this.applyMatrix3(e).normalize()}applyMatrix4(e){const t=this.x,i=this.y,r=this.z,a=e.elements,o=1/(a[3]*t+a[7]*i+a[11]*r+a[15]);return this.x=(a[0]*t+a[4]*i+a[8]*r+a[12])*o,this.y=(a[1]*t+a[5]*i+a[9]*r+a[13])*o,this.z=(a[2]*t+a[6]*i+a[10]*r+a[14])*o,this}applyQuaternion(e){const t=this.x,i=this.y,r=this.z,a=e.x,o=e.y,s=e.z,l=e.w,c=2*(o*r-s*i),u=2*(s*t-a*r),f=2*(a*i-o*t);return this.x=t+l*c+o*f-s*u,this.y=i+l*u+s*c-a*f,this.z=r+l*f+a*u-o*c,this}project(e){return this.applyMatrix4(e.matrixWorldInverse).applyMatrix4(e.projectionMatrix)}unproject(e){return this.applyMatrix4(e.projectionMatrixInverse).applyMatrix4(e.matrixWorld)}transformDirection(e){const t=this.x,i=this.y,r=this.z,a=e.elements;return this.x=a[0]*t+a[4]*i+a[8]*r,this.y=a[1]*t+a[5]*i+a[9]*r,this.z=a[2]*t+a[6]*i+a[10]*r,this.normalize()}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this}divideScalar(e){return this.multiplyScalar(1/e)}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this}clamp(e,t){return this.x=Math.max(e.x,Math.min(t.x,this.x)),this.y=Math.max(e.y,Math.min(t.y,this.y)),this.z=Math.max(e.z,Math.min(t.z,this.z)),this}clampScalar(e,t){return this.x=Math.max(e,Math.min(t,this.x)),this.y=Math.max(e,Math.min(t,this.y)),this.z=Math.max(e,Math.min(t,this.z)),this}clampLength(e,t){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(t,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,t){return this.x+=(e.x-this.x)*t,this.y+=(e.y-this.y)*t,this.z+=(e.z-this.z)*t,this}lerpVectors(e,t,i){return this.x=e.x+(t.x-e.x)*i,this.y=e.y+(t.y-e.y)*i,this.z=e.z+(t.z-e.z)*i,this}cross(e){return this.crossVectors(this,e)}crossVectors(e,t){const i=e.x,r=e.y,a=e.z,o=t.x,s=t.y,l=t.z;return this.x=r*l-a*s,this.y=a*o-i*l,this.z=i*s-r*o,this}projectOnVector(e){const t=e.lengthSq();if(t===0)return this.set(0,0,0);const i=e.dot(this)/t;return this.copy(e).multiplyScalar(i)}projectOnPlane(e){return Ua.copy(this).projectOnVector(e),this.sub(Ua)}reflect(e){return this.sub(Ua.copy(e).multiplyScalar(2*this.dot(e)))}angleTo(e){const t=Math.sqrt(this.lengthSq()*e.lengthSq());if(t===0)return Math.PI/2;const i=this.dot(e)/t;return Math.acos(Nt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const t=this.x-e.x,i=this.y-e.y,r=this.z-e.z;return t*t+i*i+r*r}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)+Math.abs(this.z-e.z)}setFromSpherical(e){return this.setFromSphericalCoords(e.radius,e.phi,e.theta)}setFromSphericalCoords(e,t,i){const r=Math.sin(t)*e;return this.x=r*Math.sin(i),this.y=Math.cos(t)*e,this.z=r*Math.cos(i),this}setFromCylindrical(e){return this.setFromCylindricalCoords(e.radius,e.theta,e.y)}setFromCylindricalCoords(e,t,i){return this.x=e*Math.sin(t),this.y=i,this.z=e*Math.cos(t),this}setFromMatrixPosition(e){const t=e.elements;return this.x=t[12],this.y=t[13],this.z=t[14],this}setFromMatrixScale(e){const t=this.setFromMatrixColumn(e,0).length(),i=this.setFromMatrixColumn(e,1).length(),r=this.setFromMatrixColumn(e,2).length();return this.x=t,this.y=i,this.z=r,this}setFromMatrixColumn(e,t){return this.fromArray(e.elements,t*4)}setFromMatrix3Column(e,t){return this.fromArray(e.elements,t*3)}setFromEuler(e){return this.x=e._x,this.y=e._y,this.z=e._z,this}setFromColor(e){return this.x=e.r,this.y=e.g,this.z=e.b,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z}fromArray(e,t=0){return this.x=e[t],this.y=e[t+1],this.z=e[t+2],this}toArray(e=[],t=0){return e[t]=this.x,e[t+1]=this.y,e[t+2]=this.z,e}fromBufferAttribute(e,t){return this.x=e.getX(t),this.y=e.getY(t),this.z=e.getZ(t),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){const e=Math.random()*Math.PI*2,t=Math.random()*2-1,i=Math.sqrt(1-t*t);return this.x=i*Math.cos(e),this.y=t,this.z=i*Math.sin(e),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}}const Ua=new k,$o=new Sr;class yr{constructor(e=new k(1/0,1/0,1/0),t=new k(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=e,this.max=t}set(e,t){return this.min.copy(e),this.max.copy(t),this}setFromArray(e){this.makeEmpty();for(let t=0,i=e.length;t<i;t+=3)this.expandByPoint(en.fromArray(e,t));return this}setFromBufferAttribute(e){this.makeEmpty();for(let t=0,i=e.count;t<i;t++)this.expandByPoint(en.fromBufferAttribute(e,t));return this}setFromPoints(e){this.makeEmpty();for(let t=0,i=e.length;t<i;t++)this.expandByPoint(e[t]);return this}setFromCenterAndSize(e,t){const i=en.copy(t).multiplyScalar(.5);return this.min.copy(e).sub(i),this.max.copy(e).add(i),this}setFromObject(e,t=!1){return this.makeEmpty(),this.expandByObject(e,t)}clone(){return new this.constructor().copy(this)}copy(e){return this.min.copy(e.min),this.max.copy(e.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(e){return this.isEmpty()?e.set(0,0,0):e.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(e){return this.isEmpty()?e.set(0,0,0):e.subVectors(this.max,this.min)}expandByPoint(e){return this.min.min(e),this.max.max(e),this}expandByVector(e){return this.min.sub(e),this.max.add(e),this}expandByScalar(e){return this.min.addScalar(-e),this.max.addScalar(e),this}expandByObject(e,t=!1){e.updateWorldMatrix(!1,!1);const i=e.geometry;if(i!==void 0){const a=i.getAttribute("position");if(t===!0&&a!==void 0&&e.isInstancedMesh!==!0)for(let o=0,s=a.count;o<s;o++)e.isMesh===!0?e.getVertexPosition(o,en):en.fromBufferAttribute(a,o),en.applyMatrix4(e.matrixWorld),this.expandByPoint(en);else e.boundingBox!==void 0?(e.boundingBox===null&&e.computeBoundingBox(),Dr.copy(e.boundingBox)):(i.boundingBox===null&&i.computeBoundingBox(),Dr.copy(i.boundingBox)),Dr.applyMatrix4(e.matrixWorld),this.union(Dr)}const r=e.children;for(let a=0,o=r.length;a<o;a++)this.expandByObject(r[a],t);return this}containsPoint(e){return e.x>=this.min.x&&e.x<=this.max.x&&e.y>=this.min.y&&e.y<=this.max.y&&e.z>=this.min.z&&e.z<=this.max.z}containsBox(e){return this.min.x<=e.min.x&&e.max.x<=this.max.x&&this.min.y<=e.min.y&&e.max.y<=this.max.y&&this.min.z<=e.min.z&&e.max.z<=this.max.z}getParameter(e,t){return t.set((e.x-this.min.x)/(this.max.x-this.min.x),(e.y-this.min.y)/(this.max.y-this.min.y),(e.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(e){return e.max.x>=this.min.x&&e.min.x<=this.max.x&&e.max.y>=this.min.y&&e.min.y<=this.max.y&&e.max.z>=this.min.z&&e.min.z<=this.max.z}intersectsSphere(e){return this.clampPoint(e.center,en),en.distanceToSquared(e.center)<=e.radius*e.radius}intersectsPlane(e){let t,i;return e.normal.x>0?(t=e.normal.x*this.min.x,i=e.normal.x*this.max.x):(t=e.normal.x*this.max.x,i=e.normal.x*this.min.x),e.normal.y>0?(t+=e.normal.y*this.min.y,i+=e.normal.y*this.max.y):(t+=e.normal.y*this.max.y,i+=e.normal.y*this.min.y),e.normal.z>0?(t+=e.normal.z*this.min.z,i+=e.normal.z*this.max.z):(t+=e.normal.z*this.max.z,i+=e.normal.z*this.min.z),t<=-e.constant&&i>=-e.constant}intersectsTriangle(e){if(this.isEmpty())return!1;this.getCenter(ar),Lr.subVectors(this.max,ar),yi.subVectors(e.a,ar),bi.subVectors(e.b,ar),Ei.subVectors(e.c,ar),Bn.subVectors(bi,yi),kn.subVectors(Ei,bi),Jn.subVectors(yi,Ei);let t=[0,-Bn.z,Bn.y,0,-kn.z,kn.y,0,-Jn.z,Jn.y,Bn.z,0,-Bn.x,kn.z,0,-kn.x,Jn.z,0,-Jn.x,-Bn.y,Bn.x,0,-kn.y,kn.x,0,-Jn.y,Jn.x,0];return!Na(t,yi,bi,Ei,Lr)||(t=[1,0,0,0,1,0,0,0,1],!Na(t,yi,bi,Ei,Lr))?!1:(Ir.crossVectors(Bn,kn),t=[Ir.x,Ir.y,Ir.z],Na(t,yi,bi,Ei,Lr))}clampPoint(e,t){return t.copy(e).clamp(this.min,this.max)}distanceToPoint(e){return this.clampPoint(e,en).distanceTo(e)}getBoundingSphere(e){return this.isEmpty()?e.makeEmpty():(this.getCenter(e.center),e.radius=this.getSize(en).length()*.5),e}intersect(e){return this.min.max(e.min),this.max.min(e.max),this.isEmpty()&&this.makeEmpty(),this}union(e){return this.min.min(e.min),this.max.max(e.max),this}applyMatrix4(e){return this.isEmpty()?this:(_n[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(e),_n[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(e),_n[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(e),_n[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(e),_n[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(e),_n[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(e),_n[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(e),_n[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(e),this.setFromPoints(_n),this)}translate(e){return this.min.add(e),this.max.add(e),this}equals(e){return e.min.equals(this.min)&&e.max.equals(this.max)}}const _n=[new k,new k,new k,new k,new k,new k,new k,new k],en=new k,Dr=new yr,yi=new k,bi=new k,Ei=new k,Bn=new k,kn=new k,Jn=new k,ar=new k,Lr=new k,Ir=new k,Qn=new k;function Na(n,e,t,i,r){for(let a=0,o=n.length-3;a<=o;a+=3){Qn.fromArray(n,a);const s=r.x*Math.abs(Qn.x)+r.y*Math.abs(Qn.y)+r.z*Math.abs(Qn.z),l=e.dot(Qn),c=t.dot(Qn),u=i.dot(Qn);if(Math.max(-Math.max(l,c,u),Math.min(l,c,u))>s)return!1}return!0}const mm=new yr,sr=new k,Fa=new k;class ya{constructor(e=new k,t=-1){this.isSphere=!0,this.center=e,this.radius=t}set(e,t){return this.center.copy(e),this.radius=t,this}setFromPoints(e,t){const i=this.center;t!==void 0?i.copy(t):mm.setFromPoints(e).getCenter(i);let r=0;for(let a=0,o=e.length;a<o;a++)r=Math.max(r,i.distanceToSquared(e[a]));return this.radius=Math.sqrt(r),this}copy(e){return this.center.copy(e.center),this.radius=e.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(e){return e.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(e){return e.distanceTo(this.center)-this.radius}intersectsSphere(e){const t=this.radius+e.radius;return e.center.distanceToSquared(this.center)<=t*t}intersectsBox(e){return e.intersectsSphere(this)}intersectsPlane(e){return Math.abs(e.distanceToPoint(this.center))<=this.radius}clampPoint(e,t){const i=this.center.distanceToSquared(e);return t.copy(e),i>this.radius*this.radius&&(t.sub(this.center).normalize(),t.multiplyScalar(this.radius).add(this.center)),t}getBoundingBox(e){return this.isEmpty()?(e.makeEmpty(),e):(e.set(this.center,this.center),e.expandByScalar(this.radius),e)}applyMatrix4(e){return this.center.applyMatrix4(e),this.radius=this.radius*e.getMaxScaleOnAxis(),this}translate(e){return this.center.add(e),this}expandByPoint(e){if(this.isEmpty())return this.center.copy(e),this.radius=0,this;sr.subVectors(e,this.center);const t=sr.lengthSq();if(t>this.radius*this.radius){const i=Math.sqrt(t),r=(i-this.radius)*.5;this.center.addScaledVector(sr,r/i),this.radius+=r}return this}union(e){return e.isEmpty()?this:this.isEmpty()?(this.copy(e),this):(this.center.equals(e.center)===!0?this.radius=Math.max(this.radius,e.radius):(Fa.subVectors(e.center,this.center).setLength(e.radius),this.expandByPoint(sr.copy(e.center).add(Fa)),this.expandByPoint(sr.copy(e.center).sub(Fa))),this)}equals(e){return e.center.equals(this.center)&&e.radius===this.radius}clone(){return new this.constructor().copy(this)}}const xn=new k,Oa=new k,Ur=new k,zn=new k,Ba=new k,Nr=new k,ka=new k;class Dc{constructor(e=new k,t=new k(0,0,-1)){this.origin=e,this.direction=t}set(e,t){return this.origin.copy(e),this.direction.copy(t),this}copy(e){return this.origin.copy(e.origin),this.direction.copy(e.direction),this}at(e,t){return t.copy(this.origin).addScaledVector(this.direction,e)}lookAt(e){return this.direction.copy(e).sub(this.origin).normalize(),this}recast(e){return this.origin.copy(this.at(e,xn)),this}closestPointToPoint(e,t){t.subVectors(e,this.origin);const i=t.dot(this.direction);return i<0?t.copy(this.origin):t.copy(this.origin).addScaledVector(this.direction,i)}distanceToPoint(e){return Math.sqrt(this.distanceSqToPoint(e))}distanceSqToPoint(e){const t=xn.subVectors(e,this.origin).dot(this.direction);return t<0?this.origin.distanceToSquared(e):(xn.copy(this.origin).addScaledVector(this.direction,t),xn.distanceToSquared(e))}distanceSqToSegment(e,t,i,r){Oa.copy(e).add(t).multiplyScalar(.5),Ur.copy(t).sub(e).normalize(),zn.copy(this.origin).sub(Oa);const a=e.distanceTo(t)*.5,o=-this.direction.dot(Ur),s=zn.dot(this.direction),l=-zn.dot(Ur),c=zn.lengthSq(),u=Math.abs(1-o*o);let f,h,p,g;if(u>0)if(f=o*l-s,h=o*s-l,g=a*u,f>=0)if(h>=-g)if(h<=g){const M=1/u;f*=M,h*=M,p=f*(f+o*h+2*s)+h*(o*f+h+2*l)+c}else h=a,f=Math.max(0,-(o*h+s)),p=-f*f+h*(h+2*l)+c;else h=-a,f=Math.max(0,-(o*h+s)),p=-f*f+h*(h+2*l)+c;else h<=-g?(f=Math.max(0,-(-o*a+s)),h=f>0?-a:Math.min(Math.max(-a,-l),a),p=-f*f+h*(h+2*l)+c):h<=g?(f=0,h=Math.min(Math.max(-a,-l),a),p=h*(h+2*l)+c):(f=Math.max(0,-(o*a+s)),h=f>0?a:Math.min(Math.max(-a,-l),a),p=-f*f+h*(h+2*l)+c);else h=o>0?-a:a,f=Math.max(0,-(o*h+s)),p=-f*f+h*(h+2*l)+c;return i&&i.copy(this.origin).addScaledVector(this.direction,f),r&&r.copy(Oa).addScaledVector(Ur,h),p}intersectSphere(e,t){xn.subVectors(e.center,this.origin);const i=xn.dot(this.direction),r=xn.dot(xn)-i*i,a=e.radius*e.radius;if(r>a)return null;const o=Math.sqrt(a-r),s=i-o,l=i+o;return l<0?null:s<0?this.at(l,t):this.at(s,t)}intersectsSphere(e){return this.distanceSqToPoint(e.center)<=e.radius*e.radius}distanceToPlane(e){const t=e.normal.dot(this.direction);if(t===0)return e.distanceToPoint(this.origin)===0?0:null;const i=-(this.origin.dot(e.normal)+e.constant)/t;return i>=0?i:null}intersectPlane(e,t){const i=this.distanceToPlane(e);return i===null?null:this.at(i,t)}intersectsPlane(e){const t=e.distanceToPoint(this.origin);return t===0||e.normal.dot(this.direction)*t<0}intersectBox(e,t){let i,r,a,o,s,l;const c=1/this.direction.x,u=1/this.direction.y,f=1/this.direction.z,h=this.origin;return c>=0?(i=(e.min.x-h.x)*c,r=(e.max.x-h.x)*c):(i=(e.max.x-h.x)*c,r=(e.min.x-h.x)*c),u>=0?(a=(e.min.y-h.y)*u,o=(e.max.y-h.y)*u):(a=(e.max.y-h.y)*u,o=(e.min.y-h.y)*u),i>o||a>r||((a>i||isNaN(i))&&(i=a),(o<r||isNaN(r))&&(r=o),f>=0?(s=(e.min.z-h.z)*f,l=(e.max.z-h.z)*f):(s=(e.max.z-h.z)*f,l=(e.min.z-h.z)*f),i>l||s>r)||((s>i||i!==i)&&(i=s),(l<r||r!==r)&&(r=l),r<0)?null:this.at(i>=0?i:r,t)}intersectsBox(e){return this.intersectBox(e,xn)!==null}intersectTriangle(e,t,i,r,a){Ba.subVectors(t,e),Nr.subVectors(i,e),ka.crossVectors(Ba,Nr);let o=this.direction.dot(ka),s;if(o>0){if(r)return null;s=1}else if(o<0)s=-1,o=-o;else return null;zn.subVectors(this.origin,e);const l=s*this.direction.dot(Nr.crossVectors(zn,Nr));if(l<0)return null;const c=s*this.direction.dot(Ba.cross(zn));if(c<0||l+c>o)return null;const u=-s*zn.dot(ka);return u<0?null:this.at(u/o,a)}applyMatrix4(e){return this.origin.applyMatrix4(e),this.direction.transformDirection(e),this}equals(e){return e.origin.equals(this.origin)&&e.direction.equals(this.direction)}clone(){return new this.constructor().copy(this)}}class gt{constructor(e,t,i,r,a,o,s,l,c,u,f,h,p,g,M,m){gt.prototype.isMatrix4=!0,this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],e!==void 0&&this.set(e,t,i,r,a,o,s,l,c,u,f,h,p,g,M,m)}set(e,t,i,r,a,o,s,l,c,u,f,h,p,g,M,m){const d=this.elements;return d[0]=e,d[4]=t,d[8]=i,d[12]=r,d[1]=a,d[5]=o,d[9]=s,d[13]=l,d[2]=c,d[6]=u,d[10]=f,d[14]=h,d[3]=p,d[7]=g,d[11]=M,d[15]=m,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new gt().fromArray(this.elements)}copy(e){const t=this.elements,i=e.elements;return t[0]=i[0],t[1]=i[1],t[2]=i[2],t[3]=i[3],t[4]=i[4],t[5]=i[5],t[6]=i[6],t[7]=i[7],t[8]=i[8],t[9]=i[9],t[10]=i[10],t[11]=i[11],t[12]=i[12],t[13]=i[13],t[14]=i[14],t[15]=i[15],this}copyPosition(e){const t=this.elements,i=e.elements;return t[12]=i[12],t[13]=i[13],t[14]=i[14],this}setFromMatrix3(e){const t=e.elements;return this.set(t[0],t[3],t[6],0,t[1],t[4],t[7],0,t[2],t[5],t[8],0,0,0,0,1),this}extractBasis(e,t,i){return e.setFromMatrixColumn(this,0),t.setFromMatrixColumn(this,1),i.setFromMatrixColumn(this,2),this}makeBasis(e,t,i){return this.set(e.x,t.x,i.x,0,e.y,t.y,i.y,0,e.z,t.z,i.z,0,0,0,0,1),this}extractRotation(e){const t=this.elements,i=e.elements,r=1/Ti.setFromMatrixColumn(e,0).length(),a=1/Ti.setFromMatrixColumn(e,1).length(),o=1/Ti.setFromMatrixColumn(e,2).length();return t[0]=i[0]*r,t[1]=i[1]*r,t[2]=i[2]*r,t[3]=0,t[4]=i[4]*a,t[5]=i[5]*a,t[6]=i[6]*a,t[7]=0,t[8]=i[8]*o,t[9]=i[9]*o,t[10]=i[10]*o,t[11]=0,t[12]=0,t[13]=0,t[14]=0,t[15]=1,this}makeRotationFromEuler(e){const t=this.elements,i=e.x,r=e.y,a=e.z,o=Math.cos(i),s=Math.sin(i),l=Math.cos(r),c=Math.sin(r),u=Math.cos(a),f=Math.sin(a);if(e.order==="XYZ"){const h=o*u,p=o*f,g=s*u,M=s*f;t[0]=l*u,t[4]=-l*f,t[8]=c,t[1]=p+g*c,t[5]=h-M*c,t[9]=-s*l,t[2]=M-h*c,t[6]=g+p*c,t[10]=o*l}else if(e.order==="YXZ"){const h=l*u,p=l*f,g=c*u,M=c*f;t[0]=h+M*s,t[4]=g*s-p,t[8]=o*c,t[1]=o*f,t[5]=o*u,t[9]=-s,t[2]=p*s-g,t[6]=M+h*s,t[10]=o*l}else if(e.order==="ZXY"){const h=l*u,p=l*f,g=c*u,M=c*f;t[0]=h-M*s,t[4]=-o*f,t[8]=g+p*s,t[1]=p+g*s,t[5]=o*u,t[9]=M-h*s,t[2]=-o*c,t[6]=s,t[10]=o*l}else if(e.order==="ZYX"){const h=o*u,p=o*f,g=s*u,M=s*f;t[0]=l*u,t[4]=g*c-p,t[8]=h*c+M,t[1]=l*f,t[5]=M*c+h,t[9]=p*c-g,t[2]=-c,t[6]=s*l,t[10]=o*l}else if(e.order==="YZX"){const h=o*l,p=o*c,g=s*l,M=s*c;t[0]=l*u,t[4]=M-h*f,t[8]=g*f+p,t[1]=f,t[5]=o*u,t[9]=-s*u,t[2]=-c*u,t[6]=p*f+g,t[10]=h-M*f}else if(e.order==="XZY"){const h=o*l,p=o*c,g=s*l,M=s*c;t[0]=l*u,t[4]=-f,t[8]=c*u,t[1]=h*f+M,t[5]=o*u,t[9]=p*f-g,t[2]=g*f-p,t[6]=s*u,t[10]=M*f+h}return t[3]=0,t[7]=0,t[11]=0,t[12]=0,t[13]=0,t[14]=0,t[15]=1,this}makeRotationFromQuaternion(e){return this.compose(gm,e,vm)}lookAt(e,t,i){const r=this.elements;return Ht.subVectors(e,t),Ht.lengthSq()===0&&(Ht.z=1),Ht.normalize(),Hn.crossVectors(i,Ht),Hn.lengthSq()===0&&(Math.abs(i.z)===1?Ht.x+=1e-4:Ht.z+=1e-4,Ht.normalize(),Hn.crossVectors(i,Ht)),Hn.normalize(),Fr.crossVectors(Ht,Hn),r[0]=Hn.x,r[4]=Fr.x,r[8]=Ht.x,r[1]=Hn.y,r[5]=Fr.y,r[9]=Ht.y,r[2]=Hn.z,r[6]=Fr.z,r[10]=Ht.z,this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,t){const i=e.elements,r=t.elements,a=this.elements,o=i[0],s=i[4],l=i[8],c=i[12],u=i[1],f=i[5],h=i[9],p=i[13],g=i[2],M=i[6],m=i[10],d=i[14],b=i[3],T=i[7],v=i[11],D=i[15],w=r[0],R=r[4],L=r[8],E=r[12],y=r[1],C=r[5],q=r[9],z=r[13],$=r[2],J=r[6],V=r[10],ne=r[14],G=r[3],le=r[7],pe=r[11],Ee=r[15];return a[0]=o*w+s*y+l*$+c*G,a[4]=o*R+s*C+l*J+c*le,a[8]=o*L+s*q+l*V+c*pe,a[12]=o*E+s*z+l*ne+c*Ee,a[1]=u*w+f*y+h*$+p*G,a[5]=u*R+f*C+h*J+p*le,a[9]=u*L+f*q+h*V+p*pe,a[13]=u*E+f*z+h*ne+p*Ee,a[2]=g*w+M*y+m*$+d*G,a[6]=g*R+M*C+m*J+d*le,a[10]=g*L+M*q+m*V+d*pe,a[14]=g*E+M*z+m*ne+d*Ee,a[3]=b*w+T*y+v*$+D*G,a[7]=b*R+T*C+v*J+D*le,a[11]=b*L+T*q+v*V+D*pe,a[15]=b*E+T*z+v*ne+D*Ee,this}multiplyScalar(e){const t=this.elements;return t[0]*=e,t[4]*=e,t[8]*=e,t[12]*=e,t[1]*=e,t[5]*=e,t[9]*=e,t[13]*=e,t[2]*=e,t[6]*=e,t[10]*=e,t[14]*=e,t[3]*=e,t[7]*=e,t[11]*=e,t[15]*=e,this}determinant(){const e=this.elements,t=e[0],i=e[4],r=e[8],a=e[12],o=e[1],s=e[5],l=e[9],c=e[13],u=e[2],f=e[6],h=e[10],p=e[14],g=e[3],M=e[7],m=e[11],d=e[15];return g*(+a*l*f-r*c*f-a*s*h+i*c*h+r*s*p-i*l*p)+M*(+t*l*p-t*c*h+a*o*h-r*o*p+r*c*u-a*l*u)+m*(+t*c*f-t*s*p-a*o*f+i*o*p+a*s*u-i*c*u)+d*(-r*s*u-t*l*f+t*s*h+r*o*f-i*o*h+i*l*u)}transpose(){const e=this.elements;let t;return t=e[1],e[1]=e[4],e[4]=t,t=e[2],e[2]=e[8],e[8]=t,t=e[6],e[6]=e[9],e[9]=t,t=e[3],e[3]=e[12],e[12]=t,t=e[7],e[7]=e[13],e[13]=t,t=e[11],e[11]=e[14],e[14]=t,this}setPosition(e,t,i){const r=this.elements;return e.isVector3?(r[12]=e.x,r[13]=e.y,r[14]=e.z):(r[12]=e,r[13]=t,r[14]=i),this}invert(){const e=this.elements,t=e[0],i=e[1],r=e[2],a=e[3],o=e[4],s=e[5],l=e[6],c=e[7],u=e[8],f=e[9],h=e[10],p=e[11],g=e[12],M=e[13],m=e[14],d=e[15],b=f*m*c-M*h*c+M*l*p-s*m*p-f*l*d+s*h*d,T=g*h*c-u*m*c-g*l*p+o*m*p+u*l*d-o*h*d,v=u*M*c-g*f*c+g*s*p-o*M*p-u*s*d+o*f*d,D=g*f*l-u*M*l-g*s*h+o*M*h+u*s*m-o*f*m,w=t*b+i*T+r*v+a*D;if(w===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);const R=1/w;return e[0]=b*R,e[1]=(M*h*a-f*m*a-M*r*p+i*m*p+f*r*d-i*h*d)*R,e[2]=(s*m*a-M*l*a+M*r*c-i*m*c-s*r*d+i*l*d)*R,e[3]=(f*l*a-s*h*a-f*r*c+i*h*c+s*r*p-i*l*p)*R,e[4]=T*R,e[5]=(u*m*a-g*h*a+g*r*p-t*m*p-u*r*d+t*h*d)*R,e[6]=(g*l*a-o*m*a-g*r*c+t*m*c+o*r*d-t*l*d)*R,e[7]=(o*h*a-u*l*a+u*r*c-t*h*c-o*r*p+t*l*p)*R,e[8]=v*R,e[9]=(g*f*a-u*M*a-g*i*p+t*M*p+u*i*d-t*f*d)*R,e[10]=(o*M*a-g*s*a+g*i*c-t*M*c-o*i*d+t*s*d)*R,e[11]=(u*s*a-o*f*a-u*i*c+t*f*c+o*i*p-t*s*p)*R,e[12]=D*R,e[13]=(u*M*r-g*f*r+g*i*h-t*M*h-u*i*m+t*f*m)*R,e[14]=(g*s*r-o*M*r-g*i*l+t*M*l+o*i*m-t*s*m)*R,e[15]=(o*f*r-u*s*r+u*i*l-t*f*l-o*i*h+t*s*h)*R,this}scale(e){const t=this.elements,i=e.x,r=e.y,a=e.z;return t[0]*=i,t[4]*=r,t[8]*=a,t[1]*=i,t[5]*=r,t[9]*=a,t[2]*=i,t[6]*=r,t[10]*=a,t[3]*=i,t[7]*=r,t[11]*=a,this}getMaxScaleOnAxis(){const e=this.elements,t=e[0]*e[0]+e[1]*e[1]+e[2]*e[2],i=e[4]*e[4]+e[5]*e[5]+e[6]*e[6],r=e[8]*e[8]+e[9]*e[9]+e[10]*e[10];return Math.sqrt(Math.max(t,i,r))}makeTranslation(e,t,i){return e.isVector3?this.set(1,0,0,e.x,0,1,0,e.y,0,0,1,e.z,0,0,0,1):this.set(1,0,0,e,0,1,0,t,0,0,1,i,0,0,0,1),this}makeRotationX(e){const t=Math.cos(e),i=Math.sin(e);return this.set(1,0,0,0,0,t,-i,0,0,i,t,0,0,0,0,1),this}makeRotationY(e){const t=Math.cos(e),i=Math.sin(e);return this.set(t,0,i,0,0,1,0,0,-i,0,t,0,0,0,0,1),this}makeRotationZ(e){const t=Math.cos(e),i=Math.sin(e);return this.set(t,-i,0,0,i,t,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(e,t){const i=Math.cos(t),r=Math.sin(t),a=1-i,o=e.x,s=e.y,l=e.z,c=a*o,u=a*s;return this.set(c*o+i,c*s-r*l,c*l+r*s,0,c*s+r*l,u*s+i,u*l-r*o,0,c*l-r*s,u*l+r*o,a*l*l+i,0,0,0,0,1),this}makeScale(e,t,i){return this.set(e,0,0,0,0,t,0,0,0,0,i,0,0,0,0,1),this}makeShear(e,t,i,r,a,o){return this.set(1,i,a,0,e,1,o,0,t,r,1,0,0,0,0,1),this}compose(e,t,i){const r=this.elements,a=t._x,o=t._y,s=t._z,l=t._w,c=a+a,u=o+o,f=s+s,h=a*c,p=a*u,g=a*f,M=o*u,m=o*f,d=s*f,b=l*c,T=l*u,v=l*f,D=i.x,w=i.y,R=i.z;return r[0]=(1-(M+d))*D,r[1]=(p+v)*D,r[2]=(g-T)*D,r[3]=0,r[4]=(p-v)*w,r[5]=(1-(h+d))*w,r[6]=(m+b)*w,r[7]=0,r[8]=(g+T)*R,r[9]=(m-b)*R,r[10]=(1-(h+M))*R,r[11]=0,r[12]=e.x,r[13]=e.y,r[14]=e.z,r[15]=1,this}decompose(e,t,i){const r=this.elements;let a=Ti.set(r[0],r[1],r[2]).length();const o=Ti.set(r[4],r[5],r[6]).length(),s=Ti.set(r[8],r[9],r[10]).length();this.determinant()<0&&(a=-a),e.x=r[12],e.y=r[13],e.z=r[14],tn.copy(this);const c=1/a,u=1/o,f=1/s;return tn.elements[0]*=c,tn.elements[1]*=c,tn.elements[2]*=c,tn.elements[4]*=u,tn.elements[5]*=u,tn.elements[6]*=u,tn.elements[8]*=f,tn.elements[9]*=f,tn.elements[10]*=f,t.setFromRotationMatrix(tn),i.x=a,i.y=o,i.z=s,this}makePerspective(e,t,i,r,a,o,s=Cn){const l=this.elements,c=2*a/(t-e),u=2*a/(i-r),f=(t+e)/(t-e),h=(i+r)/(i-r);let p,g;if(s===Cn)p=-(o+a)/(o-a),g=-2*o*a/(o-a);else if(s===fa)p=-o/(o-a),g=-o*a/(o-a);else throw new Error("THREE.Matrix4.makePerspective(): Invalid coordinate system: "+s);return l[0]=c,l[4]=0,l[8]=f,l[12]=0,l[1]=0,l[5]=u,l[9]=h,l[13]=0,l[2]=0,l[6]=0,l[10]=p,l[14]=g,l[3]=0,l[7]=0,l[11]=-1,l[15]=0,this}makeOrthographic(e,t,i,r,a,o,s=Cn){const l=this.elements,c=1/(t-e),u=1/(i-r),f=1/(o-a),h=(t+e)*c,p=(i+r)*u;let g,M;if(s===Cn)g=(o+a)*f,M=-2*f;else if(s===fa)g=a*f,M=-1*f;else throw new Error("THREE.Matrix4.makeOrthographic(): Invalid coordinate system: "+s);return l[0]=2*c,l[4]=0,l[8]=0,l[12]=-h,l[1]=0,l[5]=2*u,l[9]=0,l[13]=-p,l[2]=0,l[6]=0,l[10]=M,l[14]=-g,l[3]=0,l[7]=0,l[11]=0,l[15]=1,this}equals(e){const t=this.elements,i=e.elements;for(let r=0;r<16;r++)if(t[r]!==i[r])return!1;return!0}fromArray(e,t=0){for(let i=0;i<16;i++)this.elements[i]=e[i+t];return this}toArray(e=[],t=0){const i=this.elements;return e[t]=i[0],e[t+1]=i[1],e[t+2]=i[2],e[t+3]=i[3],e[t+4]=i[4],e[t+5]=i[5],e[t+6]=i[6],e[t+7]=i[7],e[t+8]=i[8],e[t+9]=i[9],e[t+10]=i[10],e[t+11]=i[11],e[t+12]=i[12],e[t+13]=i[13],e[t+14]=i[14],e[t+15]=i[15],e}}const Ti=new k,tn=new gt,gm=new k(0,0,0),vm=new k(1,1,1),Hn=new k,Fr=new k,Ht=new k,Xo=new gt,qo=new Sr;class In{constructor(e=0,t=0,i=0,r=In.DEFAULT_ORDER){this.isEuler=!0,this._x=e,this._y=t,this._z=i,this._order=r}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get order(){return this._order}set order(e){this._order=e,this._onChangeCallback()}set(e,t,i,r=this._order){return this._x=e,this._y=t,this._z=i,this._order=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(e){return this._x=e._x,this._y=e._y,this._z=e._z,this._order=e._order,this._onChangeCallback(),this}setFromRotationMatrix(e,t=this._order,i=!0){const r=e.elements,a=r[0],o=r[4],s=r[8],l=r[1],c=r[5],u=r[9],f=r[2],h=r[6],p=r[10];switch(t){case"XYZ":this._y=Math.asin(Nt(s,-1,1)),Math.abs(s)<.9999999?(this._x=Math.atan2(-u,p),this._z=Math.atan2(-o,a)):(this._x=Math.atan2(h,c),this._z=0);break;case"YXZ":this._x=Math.asin(-Nt(u,-1,1)),Math.abs(u)<.9999999?(this._y=Math.atan2(s,p),this._z=Math.atan2(l,c)):(this._y=Math.atan2(-f,a),this._z=0);break;case"ZXY":this._x=Math.asin(Nt(h,-1,1)),Math.abs(h)<.9999999?(this._y=Math.atan2(-f,p),this._z=Math.atan2(-o,c)):(this._y=0,this._z=Math.atan2(l,a));break;case"ZYX":this._y=Math.asin(-Nt(f,-1,1)),Math.abs(f)<.9999999?(this._x=Math.atan2(h,p),this._z=Math.atan2(l,a)):(this._x=0,this._z=Math.atan2(-o,c));break;case"YZX":this._z=Math.asin(Nt(l,-1,1)),Math.abs(l)<.9999999?(this._x=Math.atan2(-u,c),this._y=Math.atan2(-f,a)):(this._x=0,this._y=Math.atan2(s,p));break;case"XZY":this._z=Math.asin(-Nt(o,-1,1)),Math.abs(o)<.9999999?(this._x=Math.atan2(h,c),this._y=Math.atan2(s,a)):(this._x=Math.atan2(-u,p),this._y=0);break;default:console.warn("THREE.Euler: .setFromRotationMatrix() encountered an unknown order: "+t)}return this._order=t,i===!0&&this._onChangeCallback(),this}setFromQuaternion(e,t,i){return Xo.makeRotationFromQuaternion(e),this.setFromRotationMatrix(Xo,t,i)}setFromVector3(e,t=this._order){return this.set(e.x,e.y,e.z,t)}reorder(e){return qo.setFromEuler(this),this.setFromQuaternion(qo,e)}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._order===this._order}fromArray(e){return this._x=e[0],this._y=e[1],this._z=e[2],e[3]!==void 0&&(this._order=e[3]),this._onChangeCallback(),this}toArray(e=[],t=0){return e[t]=this._x,e[t+1]=this._y,e[t+2]=this._z,e[t+3]=this._order,e}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}}In.DEFAULT_ORDER="XYZ";class Lc{constructor(){this.mask=1}set(e){this.mask=(1<<e|0)>>>0}enable(e){this.mask|=1<<e|0}enableAll(){this.mask=-1}toggle(e){this.mask^=1<<e|0}disable(e){this.mask&=~(1<<e|0)}disableAll(){this.mask=0}test(e){return(this.mask&e.mask)!==0}isEnabled(e){return(this.mask&(1<<e|0))!==0}}let _m=0;const Yo=new k,Ai=new Sr,Mn=new gt,Or=new k,or=new k,xm=new k,Mm=new Sr,jo=new k(1,0,0),Ko=new k(0,1,0),Zo=new k(0,0,1),Jo={type:"added"},Sm={type:"removed"},wi={type:"childadded",child:null},za={type:"childremoved",child:null};class Bt extends Ki{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:_m++}),this.uuid=Mr(),this.name="",this.type="Object3D",this.parent=null,this.children=[],this.up=Bt.DEFAULT_UP.clone();const e=new k,t=new In,i=new Sr,r=new k(1,1,1);function a(){i.setFromEuler(t,!1)}function o(){t.setFromQuaternion(i,void 0,!1)}t._onChange(a),i._onChange(o),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:e},rotation:{configurable:!0,enumerable:!0,value:t},quaternion:{configurable:!0,enumerable:!0,value:i},scale:{configurable:!0,enumerable:!0,value:r},modelViewMatrix:{value:new gt},normalMatrix:{value:new Ue}}),this.matrix=new gt,this.matrixWorld=new gt,this.matrixAutoUpdate=Bt.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=Bt.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new Lc,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.userData={}}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(e){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(e),this.matrix.decompose(this.position,this.quaternion,this.scale)}applyQuaternion(e){return this.quaternion.premultiply(e),this}setRotationFromAxisAngle(e,t){this.quaternion.setFromAxisAngle(e,t)}setRotationFromEuler(e){this.quaternion.setFromEuler(e,!0)}setRotationFromMatrix(e){this.quaternion.setFromRotationMatrix(e)}setRotationFromQuaternion(e){this.quaternion.copy(e)}rotateOnAxis(e,t){return Ai.setFromAxisAngle(e,t),this.quaternion.multiply(Ai),this}rotateOnWorldAxis(e,t){return Ai.setFromAxisAngle(e,t),this.quaternion.premultiply(Ai),this}rotateX(e){return this.rotateOnAxis(jo,e)}rotateY(e){return this.rotateOnAxis(Ko,e)}rotateZ(e){return this.rotateOnAxis(Zo,e)}translateOnAxis(e,t){return Yo.copy(e).applyQuaternion(this.quaternion),this.position.add(Yo.multiplyScalar(t)),this}translateX(e){return this.translateOnAxis(jo,e)}translateY(e){return this.translateOnAxis(Ko,e)}translateZ(e){return this.translateOnAxis(Zo,e)}localToWorld(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(this.matrixWorld)}worldToLocal(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(Mn.copy(this.matrixWorld).invert())}lookAt(e,t,i){e.isVector3?Or.copy(e):Or.set(e,t,i);const r=this.parent;this.updateWorldMatrix(!0,!1),or.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?Mn.lookAt(or,Or,this.up):Mn.lookAt(Or,or,this.up),this.quaternion.setFromRotationMatrix(Mn),r&&(Mn.extractRotation(r.matrixWorld),Ai.setFromRotationMatrix(Mn),this.quaternion.premultiply(Ai.invert()))}add(e){if(arguments.length>1){for(let t=0;t<arguments.length;t++)this.add(arguments[t]);return this}return e===this?(console.error("THREE.Object3D.add: object can't be added as a child of itself.",e),this):(e&&e.isObject3D?(e.removeFromParent(),e.parent=this,this.children.push(e),e.dispatchEvent(Jo),wi.child=e,this.dispatchEvent(wi),wi.child=null):console.error("THREE.Object3D.add: object not an instance of THREE.Object3D.",e),this)}remove(e){if(arguments.length>1){for(let i=0;i<arguments.length;i++)this.remove(arguments[i]);return this}const t=this.children.indexOf(e);return t!==-1&&(e.parent=null,this.children.splice(t,1),e.dispatchEvent(Sm),za.child=e,this.dispatchEvent(za),za.child=null),this}removeFromParent(){const e=this.parent;return e!==null&&e.remove(this),this}clear(){return this.remove(...this.children)}attach(e){return this.updateWorldMatrix(!0,!1),Mn.copy(this.matrixWorld).invert(),e.parent!==null&&(e.parent.updateWorldMatrix(!0,!1),Mn.multiply(e.parent.matrixWorld)),e.applyMatrix4(Mn),e.removeFromParent(),e.parent=this,this.children.push(e),e.updateWorldMatrix(!1,!0),e.dispatchEvent(Jo),wi.child=e,this.dispatchEvent(wi),wi.child=null,this}getObjectById(e){return this.getObjectByProperty("id",e)}getObjectByName(e){return this.getObjectByProperty("name",e)}getObjectByProperty(e,t){if(this[e]===t)return this;for(let i=0,r=this.children.length;i<r;i++){const o=this.children[i].getObjectByProperty(e,t);if(o!==void 0)return o}}getObjectsByProperty(e,t,i=[]){this[e]===t&&i.push(this);const r=this.children;for(let a=0,o=r.length;a<o;a++)r[a].getObjectsByProperty(e,t,i);return i}getWorldPosition(e){return this.updateWorldMatrix(!0,!1),e.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(or,e,xm),e}getWorldScale(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(or,Mm,e),e}getWorldDirection(e){this.updateWorldMatrix(!0,!1);const t=this.matrixWorld.elements;return e.set(t[8],t[9],t[10]).normalize()}raycast(){}traverse(e){e(this);const t=this.children;for(let i=0,r=t.length;i<r;i++)t[i].traverse(e)}traverseVisible(e){if(this.visible===!1)return;e(this);const t=this.children;for(let i=0,r=t.length;i<r;i++)t[i].traverseVisible(e)}traverseAncestors(e){const t=this.parent;t!==null&&(e(t),t.traverseAncestors(e))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale),this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(e){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||e)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,e=!0);const t=this.children;for(let i=0,r=t.length;i<r;i++)t[i].updateMatrixWorld(e)}updateWorldMatrix(e,t){const i=this.parent;if(e===!0&&i!==null&&i.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),t===!0){const r=this.children;for(let a=0,o=r.length;a<o;a++)r[a].updateWorldMatrix(!1,!0)}}toJSON(e){const t=e===void 0||typeof e=="string",i={};t&&(e={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},i.metadata={version:4.6,type:"Object",generator:"Object3D.toJSON"});const r={};r.uuid=this.uuid,r.type=this.type,this.name!==""&&(r.name=this.name),this.castShadow===!0&&(r.castShadow=!0),this.receiveShadow===!0&&(r.receiveShadow=!0),this.visible===!1&&(r.visible=!1),this.frustumCulled===!1&&(r.frustumCulled=!1),this.renderOrder!==0&&(r.renderOrder=this.renderOrder),Object.keys(this.userData).length>0&&(r.userData=this.userData),r.layers=this.layers.mask,r.matrix=this.matrix.toArray(),r.up=this.up.toArray(),this.matrixAutoUpdate===!1&&(r.matrixAutoUpdate=!1),this.isInstancedMesh&&(r.type="InstancedMesh",r.count=this.count,r.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(r.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(r.type="BatchedMesh",r.perObjectFrustumCulled=this.perObjectFrustumCulled,r.sortObjects=this.sortObjects,r.drawRanges=this._drawRanges,r.reservedRanges=this._reservedRanges,r.visibility=this._visibility,r.active=this._active,r.bounds=this._bounds.map(s=>({boxInitialized:s.boxInitialized,boxMin:s.box.min.toArray(),boxMax:s.box.max.toArray(),sphereInitialized:s.sphereInitialized,sphereRadius:s.sphere.radius,sphereCenter:s.sphere.center.toArray()})),r.maxInstanceCount=this._maxInstanceCount,r.maxVertexCount=this._maxVertexCount,r.maxIndexCount=this._maxIndexCount,r.geometryInitialized=this._geometryInitialized,r.geometryCount=this._geometryCount,r.matricesTexture=this._matricesTexture.toJSON(e),this._colorsTexture!==null&&(r.colorsTexture=this._colorsTexture.toJSON(e)),this.boundingSphere!==null&&(r.boundingSphere={center:r.boundingSphere.center.toArray(),radius:r.boundingSphere.radius}),this.boundingBox!==null&&(r.boundingBox={min:r.boundingBox.min.toArray(),max:r.boundingBox.max.toArray()}));function a(s,l){return s[l.uuid]===void 0&&(s[l.uuid]=l.toJSON(e)),l.uuid}if(this.isScene)this.background&&(this.background.isColor?r.background=this.background.toJSON():this.background.isTexture&&(r.background=this.background.toJSON(e).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(r.environment=this.environment.toJSON(e).uuid);else if(this.isMesh||this.isLine||this.isPoints){r.geometry=a(e.geometries,this.geometry);const s=this.geometry.parameters;if(s!==void 0&&s.shapes!==void 0){const l=s.shapes;if(Array.isArray(l))for(let c=0,u=l.length;c<u;c++){const f=l[c];a(e.shapes,f)}else a(e.shapes,l)}}if(this.isSkinnedMesh&&(r.bindMode=this.bindMode,r.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(a(e.skeletons,this.skeleton),r.skeleton=this.skeleton.uuid)),this.material!==void 0)if(Array.isArray(this.material)){const s=[];for(let l=0,c=this.material.length;l<c;l++)s.push(a(e.materials,this.material[l]));r.material=s}else r.material=a(e.materials,this.material);if(this.children.length>0){r.children=[];for(let s=0;s<this.children.length;s++)r.children.push(this.children[s].toJSON(e).object)}if(this.animations.length>0){r.animations=[];for(let s=0;s<this.animations.length;s++){const l=this.animations[s];r.animations.push(a(e.animations,l))}}if(t){const s=o(e.geometries),l=o(e.materials),c=o(e.textures),u=o(e.images),f=o(e.shapes),h=o(e.skeletons),p=o(e.animations),g=o(e.nodes);s.length>0&&(i.geometries=s),l.length>0&&(i.materials=l),c.length>0&&(i.textures=c),u.length>0&&(i.images=u),f.length>0&&(i.shapes=f),h.length>0&&(i.skeletons=h),p.length>0&&(i.animations=p),g.length>0&&(i.nodes=g)}return i.object=r,i;function o(s){const l=[];for(const c in s){const u=s[c];delete u.metadata,l.push(u)}return l}}clone(e){return new this.constructor().copy(this,e)}copy(e,t=!0){if(this.name=e.name,this.up.copy(e.up),this.position.copy(e.position),this.rotation.order=e.rotation.order,this.quaternion.copy(e.quaternion),this.scale.copy(e.scale),this.matrix.copy(e.matrix),this.matrixWorld.copy(e.matrixWorld),this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrixWorldAutoUpdate=e.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=e.matrixWorldNeedsUpdate,this.layers.mask=e.layers.mask,this.visible=e.visible,this.castShadow=e.castShadow,this.receiveShadow=e.receiveShadow,this.frustumCulled=e.frustumCulled,this.renderOrder=e.renderOrder,this.animations=e.animations.slice(),this.userData=JSON.parse(JSON.stringify(e.userData)),t===!0)for(let i=0;i<e.children.length;i++){const r=e.children[i];this.add(r.clone())}return this}}Bt.DEFAULT_UP=new k(0,1,0);Bt.DEFAULT_MATRIX_AUTO_UPDATE=!0;Bt.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;const nn=new k,Sn=new k,Ha=new k,yn=new k,Ri=new k,Ci=new k,Qo=new k,Ga=new k,Va=new k,Wa=new k,$a=new mt,Xa=new mt,qa=new mt;class an{constructor(e=new k,t=new k,i=new k){this.a=e,this.b=t,this.c=i}static getNormal(e,t,i,r){r.subVectors(i,t),nn.subVectors(e,t),r.cross(nn);const a=r.lengthSq();return a>0?r.multiplyScalar(1/Math.sqrt(a)):r.set(0,0,0)}static getBarycoord(e,t,i,r,a){nn.subVectors(r,t),Sn.subVectors(i,t),Ha.subVectors(e,t);const o=nn.dot(nn),s=nn.dot(Sn),l=nn.dot(Ha),c=Sn.dot(Sn),u=Sn.dot(Ha),f=o*c-s*s;if(f===0)return a.set(0,0,0),null;const h=1/f,p=(c*l-s*u)*h,g=(o*u-s*l)*h;return a.set(1-p-g,g,p)}static containsPoint(e,t,i,r){return this.getBarycoord(e,t,i,r,yn)===null?!1:yn.x>=0&&yn.y>=0&&yn.x+yn.y<=1}static getInterpolation(e,t,i,r,a,o,s,l){return this.getBarycoord(e,t,i,r,yn)===null?(l.x=0,l.y=0,"z"in l&&(l.z=0),"w"in l&&(l.w=0),null):(l.setScalar(0),l.addScaledVector(a,yn.x),l.addScaledVector(o,yn.y),l.addScaledVector(s,yn.z),l)}static getInterpolatedAttribute(e,t,i,r,a,o){return $a.setScalar(0),Xa.setScalar(0),qa.setScalar(0),$a.fromBufferAttribute(e,t),Xa.fromBufferAttribute(e,i),qa.fromBufferAttribute(e,r),o.setScalar(0),o.addScaledVector($a,a.x),o.addScaledVector(Xa,a.y),o.addScaledVector(qa,a.z),o}static isFrontFacing(e,t,i,r){return nn.subVectors(i,t),Sn.subVectors(e,t),nn.cross(Sn).dot(r)<0}set(e,t,i){return this.a.copy(e),this.b.copy(t),this.c.copy(i),this}setFromPointsAndIndices(e,t,i,r){return this.a.copy(e[t]),this.b.copy(e[i]),this.c.copy(e[r]),this}setFromAttributeAndIndices(e,t,i,r){return this.a.fromBufferAttribute(e,t),this.b.fromBufferAttribute(e,i),this.c.fromBufferAttribute(e,r),this}clone(){return new this.constructor().copy(this)}copy(e){return this.a.copy(e.a),this.b.copy(e.b),this.c.copy(e.c),this}getArea(){return nn.subVectors(this.c,this.b),Sn.subVectors(this.a,this.b),nn.cross(Sn).length()*.5}getMidpoint(e){return e.addVectors(this.a,this.b).add(this.c).multiplyScalar(1/3)}getNormal(e){return an.getNormal(this.a,this.b,this.c,e)}getPlane(e){return e.setFromCoplanarPoints(this.a,this.b,this.c)}getBarycoord(e,t){return an.getBarycoord(e,this.a,this.b,this.c,t)}getInterpolation(e,t,i,r,a){return an.getInterpolation(e,this.a,this.b,this.c,t,i,r,a)}containsPoint(e){return an.containsPoint(e,this.a,this.b,this.c)}isFrontFacing(e){return an.isFrontFacing(this.a,this.b,this.c,e)}intersectsBox(e){return e.intersectsTriangle(this)}closestPointToPoint(e,t){const i=this.a,r=this.b,a=this.c;let o,s;Ri.subVectors(r,i),Ci.subVectors(a,i),Ga.subVectors(e,i);const l=Ri.dot(Ga),c=Ci.dot(Ga);if(l<=0&&c<=0)return t.copy(i);Va.subVectors(e,r);const u=Ri.dot(Va),f=Ci.dot(Va);if(u>=0&&f<=u)return t.copy(r);const h=l*f-u*c;if(h<=0&&l>=0&&u<=0)return o=l/(l-u),t.copy(i).addScaledVector(Ri,o);Wa.subVectors(e,a);const p=Ri.dot(Wa),g=Ci.dot(Wa);if(g>=0&&p<=g)return t.copy(a);const M=p*c-l*g;if(M<=0&&c>=0&&g<=0)return s=c/(c-g),t.copy(i).addScaledVector(Ci,s);const m=u*g-p*f;if(m<=0&&f-u>=0&&p-g>=0)return Qo.subVectors(a,r),s=(f-u)/(f-u+(p-g)),t.copy(r).addScaledVector(Qo,s);const d=1/(m+M+h);return o=M*d,s=h*d,t.copy(i).addScaledVector(Ri,o).addScaledVector(Ci,s)}equals(e){return e.a.equals(this.a)&&e.b.equals(this.b)&&e.c.equals(this.c)}}const Ic={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},Gn={h:0,s:0,l:0},Br={h:0,s:0,l:0};function Ya(n,e,t){return t<0&&(t+=1),t>1&&(t-=1),t<1/6?n+(e-n)*6*t:t<1/2?e:t<2/3?n+(e-n)*6*(2/3-t):n}class Ze{constructor(e,t,i){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(e,t,i)}set(e,t,i){if(t===void 0&&i===void 0){const r=e;r&&r.isColor?this.copy(r):typeof r=="number"?this.setHex(r):typeof r=="string"&&this.setStyle(r)}else this.setRGB(e,t,i);return this}setScalar(e){return this.r=e,this.g=e,this.b=e,this}setHex(e,t=Kt){return e=Math.floor(e),this.r=(e>>16&255)/255,this.g=(e>>8&255)/255,this.b=(e&255)/255,Xe.toWorkingColorSpace(this,t),this}setRGB(e,t,i,r=Xe.workingColorSpace){return this.r=e,this.g=t,this.b=i,Xe.toWorkingColorSpace(this,r),this}setHSL(e,t,i,r=Xe.workingColorSpace){if(e=am(e,1),t=Nt(t,0,1),i=Nt(i,0,1),t===0)this.r=this.g=this.b=i;else{const a=i<=.5?i*(1+t):i+t-i*t,o=2*i-a;this.r=Ya(o,a,e+1/3),this.g=Ya(o,a,e),this.b=Ya(o,a,e-1/3)}return Xe.toWorkingColorSpace(this,r),this}setStyle(e,t=Kt){function i(a){a!==void 0&&parseFloat(a)<1&&console.warn("THREE.Color: Alpha component of "+e+" will be ignored.")}let r;if(r=/^(\w+)\(([^\)]*)\)/.exec(e)){let a;const o=r[1],s=r[2];switch(o){case"rgb":case"rgba":if(a=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(s))return i(a[4]),this.setRGB(Math.min(255,parseInt(a[1],10))/255,Math.min(255,parseInt(a[2],10))/255,Math.min(255,parseInt(a[3],10))/255,t);if(a=/^\s*(\d+)\%\s*,\s*(\d+)\%\s*,\s*(\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(s))return i(a[4]),this.setRGB(Math.min(100,parseInt(a[1],10))/100,Math.min(100,parseInt(a[2],10))/100,Math.min(100,parseInt(a[3],10))/100,t);break;case"hsl":case"hsla":if(a=/^\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\%\s*,\s*(\d*\.?\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(s))return i(a[4]),this.setHSL(parseFloat(a[1])/360,parseFloat(a[2])/100,parseFloat(a[3])/100,t);break;default:console.warn("THREE.Color: Unknown color model "+e)}}else if(r=/^\#([A-Fa-f\d]+)$/.exec(e)){const a=r[1],o=a.length;if(o===3)return this.setRGB(parseInt(a.charAt(0),16)/15,parseInt(a.charAt(1),16)/15,parseInt(a.charAt(2),16)/15,t);if(o===6)return this.setHex(parseInt(a,16),t);console.warn("THREE.Color: Invalid hex color "+e)}else if(e&&e.length>0)return this.setColorName(e,t);return this}setColorName(e,t=Kt){const i=Ic[e.toLowerCase()];return i!==void 0?this.setHex(i,t):console.warn("THREE.Color: Unknown color "+e),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(e){return this.r=e.r,this.g=e.g,this.b=e.b,this}copySRGBToLinear(e){return this.r=Dn(e.r),this.g=Dn(e.g),this.b=Dn(e.b),this}copyLinearToSRGB(e){return this.r=zi(e.r),this.g=zi(e.g),this.b=zi(e.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(e=Kt){return Xe.fromWorkingColorSpace(At.copy(this),e),Math.round(Nt(At.r*255,0,255))*65536+Math.round(Nt(At.g*255,0,255))*256+Math.round(Nt(At.b*255,0,255))}getHexString(e=Kt){return("000000"+this.getHex(e).toString(16)).slice(-6)}getHSL(e,t=Xe.workingColorSpace){Xe.fromWorkingColorSpace(At.copy(this),t);const i=At.r,r=At.g,a=At.b,o=Math.max(i,r,a),s=Math.min(i,r,a);let l,c;const u=(s+o)/2;if(s===o)l=0,c=0;else{const f=o-s;switch(c=u<=.5?f/(o+s):f/(2-o-s),o){case i:l=(r-a)/f+(r<a?6:0);break;case r:l=(a-i)/f+2;break;case a:l=(i-r)/f+4;break}l/=6}return e.h=l,e.s=c,e.l=u,e}getRGB(e,t=Xe.workingColorSpace){return Xe.fromWorkingColorSpace(At.copy(this),t),e.r=At.r,e.g=At.g,e.b=At.b,e}getStyle(e=Kt){Xe.fromWorkingColorSpace(At.copy(this),e);const t=At.r,i=At.g,r=At.b;return e!==Kt?`color(${e} ${t.toFixed(3)} ${i.toFixed(3)} ${r.toFixed(3)})`:`rgb(${Math.round(t*255)},${Math.round(i*255)},${Math.round(r*255)})`}offsetHSL(e,t,i){return this.getHSL(Gn),this.setHSL(Gn.h+e,Gn.s+t,Gn.l+i)}add(e){return this.r+=e.r,this.g+=e.g,this.b+=e.b,this}addColors(e,t){return this.r=e.r+t.r,this.g=e.g+t.g,this.b=e.b+t.b,this}addScalar(e){return this.r+=e,this.g+=e,this.b+=e,this}sub(e){return this.r=Math.max(0,this.r-e.r),this.g=Math.max(0,this.g-e.g),this.b=Math.max(0,this.b-e.b),this}multiply(e){return this.r*=e.r,this.g*=e.g,this.b*=e.b,this}multiplyScalar(e){return this.r*=e,this.g*=e,this.b*=e,this}lerp(e,t){return this.r+=(e.r-this.r)*t,this.g+=(e.g-this.g)*t,this.b+=(e.b-this.b)*t,this}lerpColors(e,t,i){return this.r=e.r+(t.r-e.r)*i,this.g=e.g+(t.g-e.g)*i,this.b=e.b+(t.b-e.b)*i,this}lerpHSL(e,t){this.getHSL(Gn),e.getHSL(Br);const i=Da(Gn.h,Br.h,t),r=Da(Gn.s,Br.s,t),a=Da(Gn.l,Br.l,t);return this.setHSL(i,r,a),this}setFromVector3(e){return this.r=e.x,this.g=e.y,this.b=e.z,this}applyMatrix3(e){const t=this.r,i=this.g,r=this.b,a=e.elements;return this.r=a[0]*t+a[3]*i+a[6]*r,this.g=a[1]*t+a[4]*i+a[7]*r,this.b=a[2]*t+a[5]*i+a[8]*r,this}equals(e){return e.r===this.r&&e.g===this.g&&e.b===this.b}fromArray(e,t=0){return this.r=e[t],this.g=e[t+1],this.b=e[t+2],this}toArray(e=[],t=0){return e[t]=this.r,e[t+1]=this.g,e[t+2]=this.b,e}fromBufferAttribute(e,t){return this.r=e.getX(t),this.g=e.getY(t),this.b=e.getZ(t),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}}const At=new Ze;Ze.NAMES=Ic;let ym=0;class br extends Ki{static get type(){return"Material"}get type(){return this.constructor.type}set type(e){}constructor(){super(),this.isMaterial=!0,Object.defineProperty(this,"id",{value:ym++}),this.uuid=Mr(),this.name="",this.blending=Bi,this.side=jn,this.vertexColors=!1,this.opacity=1,this.transparent=!1,this.alphaHash=!1,this.blendSrc=_s,this.blendDst=xs,this.blendEquation=oi,this.blendSrcAlpha=null,this.blendDstAlpha=null,this.blendEquationAlpha=null,this.blendColor=new Ze(0,0,0),this.blendAlpha=0,this.depthFunc=Hi,this.depthTest=!0,this.depthWrite=!0,this.stencilWriteMask=255,this.stencilFunc=Fo,this.stencilRef=0,this.stencilFuncMask=255,this.stencilFail=Mi,this.stencilZFail=Mi,this.stencilZPass=Mi,this.stencilWrite=!1,this.clippingPlanes=null,this.clipIntersection=!1,this.clipShadows=!1,this.shadowSide=null,this.colorWrite=!0,this.precision=null,this.polygonOffset=!1,this.polygonOffsetFactor=0,this.polygonOffsetUnits=0,this.dithering=!1,this.alphaToCoverage=!1,this.premultipliedAlpha=!1,this.forceSinglePass=!1,this.visible=!0,this.toneMapped=!0,this.userData={},this.version=0,this._alphaTest=0}get alphaTest(){return this._alphaTest}set alphaTest(e){this._alphaTest>0!=e>0&&this.version++,this._alphaTest=e}onBeforeRender(){}onBeforeCompile(){}customProgramCacheKey(){return this.onBeforeCompile.toString()}setValues(e){if(e!==void 0)for(const t in e){const i=e[t];if(i===void 0){console.warn(`THREE.Material: parameter '${t}' has value of undefined.`);continue}const r=this[t];if(r===void 0){console.warn(`THREE.Material: '${t}' is not a property of THREE.${this.type}.`);continue}r&&r.isColor?r.set(i):r&&r.isVector3&&i&&i.isVector3?r.copy(i):this[t]=i}}toJSON(e){const t=e===void 0||typeof e=="string";t&&(e={textures:{},images:{}});const i={metadata:{version:4.6,type:"Material",generator:"Material.toJSON"}};i.uuid=this.uuid,i.type=this.type,this.name!==""&&(i.name=this.name),this.color&&this.color.isColor&&(i.color=this.color.getHex()),this.roughness!==void 0&&(i.roughness=this.roughness),this.metalness!==void 0&&(i.metalness=this.metalness),this.sheen!==void 0&&(i.sheen=this.sheen),this.sheenColor&&this.sheenColor.isColor&&(i.sheenColor=this.sheenColor.getHex()),this.sheenRoughness!==void 0&&(i.sheenRoughness=this.sheenRoughness),this.emissive&&this.emissive.isColor&&(i.emissive=this.emissive.getHex()),this.emissiveIntensity!==void 0&&this.emissiveIntensity!==1&&(i.emissiveIntensity=this.emissiveIntensity),this.specular&&this.specular.isColor&&(i.specular=this.specular.getHex()),this.specularIntensity!==void 0&&(i.specularIntensity=this.specularIntensity),this.specularColor&&this.specularColor.isColor&&(i.specularColor=this.specularColor.getHex()),this.shininess!==void 0&&(i.shininess=this.shininess),this.clearcoat!==void 0&&(i.clearcoat=this.clearcoat),this.clearcoatRoughness!==void 0&&(i.clearcoatRoughness=this.clearcoatRoughness),this.clearcoatMap&&this.clearcoatMap.isTexture&&(i.clearcoatMap=this.clearcoatMap.toJSON(e).uuid),this.clearcoatRoughnessMap&&this.clearcoatRoughnessMap.isTexture&&(i.clearcoatRoughnessMap=this.clearcoatRoughnessMap.toJSON(e).uuid),this.clearcoatNormalMap&&this.clearcoatNormalMap.isTexture&&(i.clearcoatNormalMap=this.clearcoatNormalMap.toJSON(e).uuid,i.clearcoatNormalScale=this.clearcoatNormalScale.toArray()),this.dispersion!==void 0&&(i.dispersion=this.dispersion),this.iridescence!==void 0&&(i.iridescence=this.iridescence),this.iridescenceIOR!==void 0&&(i.iridescenceIOR=this.iridescenceIOR),this.iridescenceThicknessRange!==void 0&&(i.iridescenceThicknessRange=this.iridescenceThicknessRange),this.iridescenceMap&&this.iridescenceMap.isTexture&&(i.iridescenceMap=this.iridescenceMap.toJSON(e).uuid),this.iridescenceThicknessMap&&this.iridescenceThicknessMap.isTexture&&(i.iridescenceThicknessMap=this.iridescenceThicknessMap.toJSON(e).uuid),this.anisotropy!==void 0&&(i.anisotropy=this.anisotropy),this.anisotropyRotation!==void 0&&(i.anisotropyRotation=this.anisotropyRotation),this.anisotropyMap&&this.anisotropyMap.isTexture&&(i.anisotropyMap=this.anisotropyMap.toJSON(e).uuid),this.map&&this.map.isTexture&&(i.map=this.map.toJSON(e).uuid),this.matcap&&this.matcap.isTexture&&(i.matcap=this.matcap.toJSON(e).uuid),this.alphaMap&&this.alphaMap.isTexture&&(i.alphaMap=this.alphaMap.toJSON(e).uuid),this.lightMap&&this.lightMap.isTexture&&(i.lightMap=this.lightMap.toJSON(e).uuid,i.lightMapIntensity=this.lightMapIntensity),this.aoMap&&this.aoMap.isTexture&&(i.aoMap=this.aoMap.toJSON(e).uuid,i.aoMapIntensity=this.aoMapIntensity),this.bumpMap&&this.bumpMap.isTexture&&(i.bumpMap=this.bumpMap.toJSON(e).uuid,i.bumpScale=this.bumpScale),this.normalMap&&this.normalMap.isTexture&&(i.normalMap=this.normalMap.toJSON(e).uuid,i.normalMapType=this.normalMapType,i.normalScale=this.normalScale.toArray()),this.displacementMap&&this.displacementMap.isTexture&&(i.displacementMap=this.displacementMap.toJSON(e).uuid,i.displacementScale=this.displacementScale,i.displacementBias=this.displacementBias),this.roughnessMap&&this.roughnessMap.isTexture&&(i.roughnessMap=this.roughnessMap.toJSON(e).uuid),this.metalnessMap&&this.metalnessMap.isTexture&&(i.metalnessMap=this.metalnessMap.toJSON(e).uuid),this.emissiveMap&&this.emissiveMap.isTexture&&(i.emissiveMap=this.emissiveMap.toJSON(e).uuid),this.specularMap&&this.specularMap.isTexture&&(i.specularMap=this.specularMap.toJSON(e).uuid),this.specularIntensityMap&&this.specularIntensityMap.isTexture&&(i.specularIntensityMap=this.specularIntensityMap.toJSON(e).uuid),this.specularColorMap&&this.specularColorMap.isTexture&&(i.specularColorMap=this.specularColorMap.toJSON(e).uuid),this.envMap&&this.envMap.isTexture&&(i.envMap=this.envMap.toJSON(e).uuid,this.combine!==void 0&&(i.combine=this.combine)),this.envMapRotation!==void 0&&(i.envMapRotation=this.envMapRotation.toArray()),this.envMapIntensity!==void 0&&(i.envMapIntensity=this.envMapIntensity),this.reflectivity!==void 0&&(i.reflectivity=this.reflectivity),this.refractionRatio!==void 0&&(i.refractionRatio=this.refractionRatio),this.gradientMap&&this.gradientMap.isTexture&&(i.gradientMap=this.gradientMap.toJSON(e).uuid),this.transmission!==void 0&&(i.transmission=this.transmission),this.transmissionMap&&this.transmissionMap.isTexture&&(i.transmissionMap=this.transmissionMap.toJSON(e).uuid),this.thickness!==void 0&&(i.thickness=this.thickness),this.thicknessMap&&this.thicknessMap.isTexture&&(i.thicknessMap=this.thicknessMap.toJSON(e).uuid),this.attenuationDistance!==void 0&&this.attenuationDistance!==1/0&&(i.attenuationDistance=this.attenuationDistance),this.attenuationColor!==void 0&&(i.attenuationColor=this.attenuationColor.getHex()),this.size!==void 0&&(i.size=this.size),this.shadowSide!==null&&(i.shadowSide=this.shadowSide),this.sizeAttenuation!==void 0&&(i.sizeAttenuation=this.sizeAttenuation),this.blending!==Bi&&(i.blending=this.blending),this.side!==jn&&(i.side=this.side),this.vertexColors===!0&&(i.vertexColors=!0),this.opacity<1&&(i.opacity=this.opacity),this.transparent===!0&&(i.transparent=!0),this.blendSrc!==_s&&(i.blendSrc=this.blendSrc),this.blendDst!==xs&&(i.blendDst=this.blendDst),this.blendEquation!==oi&&(i.blendEquation=this.blendEquation),this.blendSrcAlpha!==null&&(i.blendSrcAlpha=this.blendSrcAlpha),this.blendDstAlpha!==null&&(i.blendDstAlpha=this.blendDstAlpha),this.blendEquationAlpha!==null&&(i.blendEquationAlpha=this.blendEquationAlpha),this.blendColor&&this.blendColor.isColor&&(i.blendColor=this.blendColor.getHex()),this.blendAlpha!==0&&(i.blendAlpha=this.blendAlpha),this.depthFunc!==Hi&&(i.depthFunc=this.depthFunc),this.depthTest===!1&&(i.depthTest=this.depthTest),this.depthWrite===!1&&(i.depthWrite=this.depthWrite),this.colorWrite===!1&&(i.colorWrite=this.colorWrite),this.stencilWriteMask!==255&&(i.stencilWriteMask=this.stencilWriteMask),this.stencilFunc!==Fo&&(i.stencilFunc=this.stencilFunc),this.stencilRef!==0&&(i.stencilRef=this.stencilRef),this.stencilFuncMask!==255&&(i.stencilFuncMask=this.stencilFuncMask),this.stencilFail!==Mi&&(i.stencilFail=this.stencilFail),this.stencilZFail!==Mi&&(i.stencilZFail=this.stencilZFail),this.stencilZPass!==Mi&&(i.stencilZPass=this.stencilZPass),this.stencilWrite===!0&&(i.stencilWrite=this.stencilWrite),this.rotation!==void 0&&this.rotation!==0&&(i.rotation=this.rotation),this.polygonOffset===!0&&(i.polygonOffset=!0),this.polygonOffsetFactor!==0&&(i.polygonOffsetFactor=this.polygonOffsetFactor),this.polygonOffsetUnits!==0&&(i.polygonOffsetUnits=this.polygonOffsetUnits),this.linewidth!==void 0&&this.linewidth!==1&&(i.linewidth=this.linewidth),this.dashSize!==void 0&&(i.dashSize=this.dashSize),this.gapSize!==void 0&&(i.gapSize=this.gapSize),this.scale!==void 0&&(i.scale=this.scale),this.dithering===!0&&(i.dithering=!0),this.alphaTest>0&&(i.alphaTest=this.alphaTest),this.alphaHash===!0&&(i.alphaHash=!0),this.alphaToCoverage===!0&&(i.alphaToCoverage=!0),this.premultipliedAlpha===!0&&(i.premultipliedAlpha=!0),this.forceSinglePass===!0&&(i.forceSinglePass=!0),this.wireframe===!0&&(i.wireframe=!0),this.wireframeLinewidth>1&&(i.wireframeLinewidth=this.wireframeLinewidth),this.wireframeLinecap!=="round"&&(i.wireframeLinecap=this.wireframeLinecap),this.wireframeLinejoin!=="round"&&(i.wireframeLinejoin=this.wireframeLinejoin),this.flatShading===!0&&(i.flatShading=!0),this.visible===!1&&(i.visible=!1),this.toneMapped===!1&&(i.toneMapped=!1),this.fog===!1&&(i.fog=!1),Object.keys(this.userData).length>0&&(i.userData=this.userData);function r(a){const o=[];for(const s in a){const l=a[s];delete l.metadata,o.push(l)}return o}if(t){const a=r(e.textures),o=r(e.images);a.length>0&&(i.textures=a),o.length>0&&(i.images=o)}return i}clone(){return new this.constructor().copy(this)}copy(e){this.name=e.name,this.blending=e.blending,this.side=e.side,this.vertexColors=e.vertexColors,this.opacity=e.opacity,this.transparent=e.transparent,this.blendSrc=e.blendSrc,this.blendDst=e.blendDst,this.blendEquation=e.blendEquation,this.blendSrcAlpha=e.blendSrcAlpha,this.blendDstAlpha=e.blendDstAlpha,this.blendEquationAlpha=e.blendEquationAlpha,this.blendColor.copy(e.blendColor),this.blendAlpha=e.blendAlpha,this.depthFunc=e.depthFunc,this.depthTest=e.depthTest,this.depthWrite=e.depthWrite,this.stencilWriteMask=e.stencilWriteMask,this.stencilFunc=e.stencilFunc,this.stencilRef=e.stencilRef,this.stencilFuncMask=e.stencilFuncMask,this.stencilFail=e.stencilFail,this.stencilZFail=e.stencilZFail,this.stencilZPass=e.stencilZPass,this.stencilWrite=e.stencilWrite;const t=e.clippingPlanes;let i=null;if(t!==null){const r=t.length;i=new Array(r);for(let a=0;a!==r;++a)i[a]=t[a].clone()}return this.clippingPlanes=i,this.clipIntersection=e.clipIntersection,this.clipShadows=e.clipShadows,this.shadowSide=e.shadowSide,this.colorWrite=e.colorWrite,this.precision=e.precision,this.polygonOffset=e.polygonOffset,this.polygonOffsetFactor=e.polygonOffsetFactor,this.polygonOffsetUnits=e.polygonOffsetUnits,this.dithering=e.dithering,this.alphaTest=e.alphaTest,this.alphaHash=e.alphaHash,this.alphaToCoverage=e.alphaToCoverage,this.premultipliedAlpha=e.premultipliedAlpha,this.forceSinglePass=e.forceSinglePass,this.visible=e.visible,this.toneMapped=e.toneMapped,this.userData=JSON.parse(JSON.stringify(e.userData)),this}dispose(){this.dispatchEvent({type:"dispose"})}set needsUpdate(e){e===!0&&this.version++}onBuild(){console.warn("Material: onBuild() has been removed.")}}class Uc extends br{static get type(){return"MeshBasicMaterial"}constructor(e){super(),this.isMeshBasicMaterial=!0,this.color=new Ze(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new In,this.combine=mc,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(e)}copy(e){return super.copy(e),this.color.copy(e.color),this.map=e.map,this.lightMap=e.lightMap,this.lightMapIntensity=e.lightMapIntensity,this.aoMap=e.aoMap,this.aoMapIntensity=e.aoMapIntensity,this.specularMap=e.specularMap,this.alphaMap=e.alphaMap,this.envMap=e.envMap,this.envMapRotation.copy(e.envMapRotation),this.combine=e.combine,this.reflectivity=e.reflectivity,this.refractionRatio=e.refractionRatio,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.wireframeLinecap=e.wireframeLinecap,this.wireframeLinejoin=e.wireframeLinejoin,this.fog=e.fog,this}}const vt=new k,kr=new tt;class ln{constructor(e,t,i=!1){if(Array.isArray(e))throw new TypeError("THREE.BufferAttribute: array should be a Typed Array.");this.isBufferAttribute=!0,this.name="",this.array=e,this.itemSize=t,this.count=e!==void 0?e.length/t:0,this.normalized=i,this.usage=Oo,this.updateRanges=[],this.gpuType=Rn,this.version=0}onUploadCallback(){}set needsUpdate(e){e===!0&&this.version++}setUsage(e){return this.usage=e,this}addUpdateRange(e,t){this.updateRanges.push({start:e,count:t})}clearUpdateRanges(){this.updateRanges.length=0}copy(e){return this.name=e.name,this.array=new e.array.constructor(e.array),this.itemSize=e.itemSize,this.count=e.count,this.normalized=e.normalized,this.usage=e.usage,this.gpuType=e.gpuType,this}copyAt(e,t,i){e*=this.itemSize,i*=t.itemSize;for(let r=0,a=this.itemSize;r<a;r++)this.array[e+r]=t.array[i+r];return this}copyArray(e){return this.array.set(e),this}applyMatrix3(e){if(this.itemSize===2)for(let t=0,i=this.count;t<i;t++)kr.fromBufferAttribute(this,t),kr.applyMatrix3(e),this.setXY(t,kr.x,kr.y);else if(this.itemSize===3)for(let t=0,i=this.count;t<i;t++)vt.fromBufferAttribute(this,t),vt.applyMatrix3(e),this.setXYZ(t,vt.x,vt.y,vt.z);return this}applyMatrix4(e){for(let t=0,i=this.count;t<i;t++)vt.fromBufferAttribute(this,t),vt.applyMatrix4(e),this.setXYZ(t,vt.x,vt.y,vt.z);return this}applyNormalMatrix(e){for(let t=0,i=this.count;t<i;t++)vt.fromBufferAttribute(this,t),vt.applyNormalMatrix(e),this.setXYZ(t,vt.x,vt.y,vt.z);return this}transformDirection(e){for(let t=0,i=this.count;t<i;t++)vt.fromBufferAttribute(this,t),vt.transformDirection(e),this.setXYZ(t,vt.x,vt.y,vt.z);return this}set(e,t=0){return this.array.set(e,t),this}getComponent(e,t){let i=this.array[e*this.itemSize+t];return this.normalized&&(i=rr(i,this.array)),i}setComponent(e,t,i){return this.normalized&&(i=It(i,this.array)),this.array[e*this.itemSize+t]=i,this}getX(e){let t=this.array[e*this.itemSize];return this.normalized&&(t=rr(t,this.array)),t}setX(e,t){return this.normalized&&(t=It(t,this.array)),this.array[e*this.itemSize]=t,this}getY(e){let t=this.array[e*this.itemSize+1];return this.normalized&&(t=rr(t,this.array)),t}setY(e,t){return this.normalized&&(t=It(t,this.array)),this.array[e*this.itemSize+1]=t,this}getZ(e){let t=this.array[e*this.itemSize+2];return this.normalized&&(t=rr(t,this.array)),t}setZ(e,t){return this.normalized&&(t=It(t,this.array)),this.array[e*this.itemSize+2]=t,this}getW(e){let t=this.array[e*this.itemSize+3];return this.normalized&&(t=rr(t,this.array)),t}setW(e,t){return this.normalized&&(t=It(t,this.array)),this.array[e*this.itemSize+3]=t,this}setXY(e,t,i){return e*=this.itemSize,this.normalized&&(t=It(t,this.array),i=It(i,this.array)),this.array[e+0]=t,this.array[e+1]=i,this}setXYZ(e,t,i,r){return e*=this.itemSize,this.normalized&&(t=It(t,this.array),i=It(i,this.array),r=It(r,this.array)),this.array[e+0]=t,this.array[e+1]=i,this.array[e+2]=r,this}setXYZW(e,t,i,r,a){return e*=this.itemSize,this.normalized&&(t=It(t,this.array),i=It(i,this.array),r=It(r,this.array),a=It(a,this.array)),this.array[e+0]=t,this.array[e+1]=i,this.array[e+2]=r,this.array[e+3]=a,this}onUpload(e){return this.onUploadCallback=e,this}clone(){return new this.constructor(this.array,this.itemSize).copy(this)}toJSON(){const e={itemSize:this.itemSize,type:this.array.constructor.name,array:Array.from(this.array),normalized:this.normalized};return this.name!==""&&(e.name=this.name),this.usage!==Oo&&(e.usage=this.usage),e}}class Nc extends ln{constructor(e,t,i){super(new Uint16Array(e),t,i)}}class Fc extends ln{constructor(e,t,i){super(new Uint32Array(e),t,i)}}class di extends ln{constructor(e,t,i){super(new Float32Array(e),t,i)}}let bm=0;const Yt=new gt,ja=new Bt,Pi=new k,Gt=new yr,lr=new yr,yt=new k;class Un extends Ki{constructor(){super(),this.isBufferGeometry=!0,Object.defineProperty(this,"id",{value:bm++}),this.uuid=Mr(),this.name="",this.type="BufferGeometry",this.index=null,this.indirect=null,this.attributes={},this.morphAttributes={},this.morphTargetsRelative=!1,this.groups=[],this.boundingBox=null,this.boundingSphere=null,this.drawRange={start:0,count:1/0},this.userData={}}getIndex(){return this.index}setIndex(e){return Array.isArray(e)?this.index=new(Rc(e)?Fc:Nc)(e,1):this.index=e,this}setIndirect(e){return this.indirect=e,this}getIndirect(){return this.indirect}getAttribute(e){return this.attributes[e]}setAttribute(e,t){return this.attributes[e]=t,this}deleteAttribute(e){return delete this.attributes[e],this}hasAttribute(e){return this.attributes[e]!==void 0}addGroup(e,t,i=0){this.groups.push({start:e,count:t,materialIndex:i})}clearGroups(){this.groups=[]}setDrawRange(e,t){this.drawRange.start=e,this.drawRange.count=t}applyMatrix4(e){const t=this.attributes.position;t!==void 0&&(t.applyMatrix4(e),t.needsUpdate=!0);const i=this.attributes.normal;if(i!==void 0){const a=new Ue().getNormalMatrix(e);i.applyNormalMatrix(a),i.needsUpdate=!0}const r=this.attributes.tangent;return r!==void 0&&(r.transformDirection(e),r.needsUpdate=!0),this.boundingBox!==null&&this.computeBoundingBox(),this.boundingSphere!==null&&this.computeBoundingSphere(),this}applyQuaternion(e){return Yt.makeRotationFromQuaternion(e),this.applyMatrix4(Yt),this}rotateX(e){return Yt.makeRotationX(e),this.applyMatrix4(Yt),this}rotateY(e){return Yt.makeRotationY(e),this.applyMatrix4(Yt),this}rotateZ(e){return Yt.makeRotationZ(e),this.applyMatrix4(Yt),this}translate(e,t,i){return Yt.makeTranslation(e,t,i),this.applyMatrix4(Yt),this}scale(e,t,i){return Yt.makeScale(e,t,i),this.applyMatrix4(Yt),this}lookAt(e){return ja.lookAt(e),ja.updateMatrix(),this.applyMatrix4(ja.matrix),this}center(){return this.computeBoundingBox(),this.boundingBox.getCenter(Pi).negate(),this.translate(Pi.x,Pi.y,Pi.z),this}setFromPoints(e){const t=this.getAttribute("position");if(t===void 0){const i=[];for(let r=0,a=e.length;r<a;r++){const o=e[r];i.push(o.x,o.y,o.z||0)}this.setAttribute("position",new di(i,3))}else{for(let i=0,r=t.count;i<r;i++){const a=e[i];t.setXYZ(i,a.x,a.y,a.z||0)}e.length>t.count&&console.warn("THREE.BufferGeometry: Buffer size too small for points data. Use .dispose() and create a new geometry."),t.needsUpdate=!0}return this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new yr);const e=this.attributes.position,t=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingBox(): GLBufferAttribute requires a manual bounding box.",this),this.boundingBox.set(new k(-1/0,-1/0,-1/0),new k(1/0,1/0,1/0));return}if(e!==void 0){if(this.boundingBox.setFromBufferAttribute(e),t)for(let i=0,r=t.length;i<r;i++){const a=t[i];Gt.setFromBufferAttribute(a),this.morphTargetsRelative?(yt.addVectors(this.boundingBox.min,Gt.min),this.boundingBox.expandByPoint(yt),yt.addVectors(this.boundingBox.max,Gt.max),this.boundingBox.expandByPoint(yt)):(this.boundingBox.expandByPoint(Gt.min),this.boundingBox.expandByPoint(Gt.max))}}else this.boundingBox.makeEmpty();(isNaN(this.boundingBox.min.x)||isNaN(this.boundingBox.min.y)||isNaN(this.boundingBox.min.z))&&console.error('THREE.BufferGeometry.computeBoundingBox(): Computed min/max have NaN values. The "position" attribute is likely to have NaN values.',this)}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new ya);const e=this.attributes.position,t=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingSphere(): GLBufferAttribute requires a manual bounding sphere.",this),this.boundingSphere.set(new k,1/0);return}if(e){const i=this.boundingSphere.center;if(Gt.setFromBufferAttribute(e),t)for(let a=0,o=t.length;a<o;a++){const s=t[a];lr.setFromBufferAttribute(s),this.morphTargetsRelative?(yt.addVectors(Gt.min,lr.min),Gt.expandByPoint(yt),yt.addVectors(Gt.max,lr.max),Gt.expandByPoint(yt)):(Gt.expandByPoint(lr.min),Gt.expandByPoint(lr.max))}Gt.getCenter(i);let r=0;for(let a=0,o=e.count;a<o;a++)yt.fromBufferAttribute(e,a),r=Math.max(r,i.distanceToSquared(yt));if(t)for(let a=0,o=t.length;a<o;a++){const s=t[a],l=this.morphTargetsRelative;for(let c=0,u=s.count;c<u;c++)yt.fromBufferAttribute(s,c),l&&(Pi.fromBufferAttribute(e,c),yt.add(Pi)),r=Math.max(r,i.distanceToSquared(yt))}this.boundingSphere.radius=Math.sqrt(r),isNaN(this.boundingSphere.radius)&&console.error('THREE.BufferGeometry.computeBoundingSphere(): Computed radius is NaN. The "position" attribute is likely to have NaN values.',this)}}computeTangents(){const e=this.index,t=this.attributes;if(e===null||t.position===void 0||t.normal===void 0||t.uv===void 0){console.error("THREE.BufferGeometry: .computeTangents() failed. Missing required attributes (index, position, normal or uv)");return}const i=t.position,r=t.normal,a=t.uv;this.hasAttribute("tangent")===!1&&this.setAttribute("tangent",new ln(new Float32Array(4*i.count),4));const o=this.getAttribute("tangent"),s=[],l=[];for(let L=0;L<i.count;L++)s[L]=new k,l[L]=new k;const c=new k,u=new k,f=new k,h=new tt,p=new tt,g=new tt,M=new k,m=new k;function d(L,E,y){c.fromBufferAttribute(i,L),u.fromBufferAttribute(i,E),f.fromBufferAttribute(i,y),h.fromBufferAttribute(a,L),p.fromBufferAttribute(a,E),g.fromBufferAttribute(a,y),u.sub(c),f.sub(c),p.sub(h),g.sub(h);const C=1/(p.x*g.y-g.x*p.y);isFinite(C)&&(M.copy(u).multiplyScalar(g.y).addScaledVector(f,-p.y).multiplyScalar(C),m.copy(f).multiplyScalar(p.x).addScaledVector(u,-g.x).multiplyScalar(C),s[L].add(M),s[E].add(M),s[y].add(M),l[L].add(m),l[E].add(m),l[y].add(m))}let b=this.groups;b.length===0&&(b=[{start:0,count:e.count}]);for(let L=0,E=b.length;L<E;++L){const y=b[L],C=y.start,q=y.count;for(let z=C,$=C+q;z<$;z+=3)d(e.getX(z+0),e.getX(z+1),e.getX(z+2))}const T=new k,v=new k,D=new k,w=new k;function R(L){D.fromBufferAttribute(r,L),w.copy(D);const E=s[L];T.copy(E),T.sub(D.multiplyScalar(D.dot(E))).normalize(),v.crossVectors(w,E);const C=v.dot(l[L])<0?-1:1;o.setXYZW(L,T.x,T.y,T.z,C)}for(let L=0,E=b.length;L<E;++L){const y=b[L],C=y.start,q=y.count;for(let z=C,$=C+q;z<$;z+=3)R(e.getX(z+0)),R(e.getX(z+1)),R(e.getX(z+2))}}computeVertexNormals(){const e=this.index,t=this.getAttribute("position");if(t!==void 0){let i=this.getAttribute("normal");if(i===void 0)i=new ln(new Float32Array(t.count*3),3),this.setAttribute("normal",i);else for(let h=0,p=i.count;h<p;h++)i.setXYZ(h,0,0,0);const r=new k,a=new k,o=new k,s=new k,l=new k,c=new k,u=new k,f=new k;if(e)for(let h=0,p=e.count;h<p;h+=3){const g=e.getX(h+0),M=e.getX(h+1),m=e.getX(h+2);r.fromBufferAttribute(t,g),a.fromBufferAttribute(t,M),o.fromBufferAttribute(t,m),u.subVectors(o,a),f.subVectors(r,a),u.cross(f),s.fromBufferAttribute(i,g),l.fromBufferAttribute(i,M),c.fromBufferAttribute(i,m),s.add(u),l.add(u),c.add(u),i.setXYZ(g,s.x,s.y,s.z),i.setXYZ(M,l.x,l.y,l.z),i.setXYZ(m,c.x,c.y,c.z)}else for(let h=0,p=t.count;h<p;h+=3)r.fromBufferAttribute(t,h+0),a.fromBufferAttribute(t,h+1),o.fromBufferAttribute(t,h+2),u.subVectors(o,a),f.subVectors(r,a),u.cross(f),i.setXYZ(h+0,u.x,u.y,u.z),i.setXYZ(h+1,u.x,u.y,u.z),i.setXYZ(h+2,u.x,u.y,u.z);this.normalizeNormals(),i.needsUpdate=!0}}normalizeNormals(){const e=this.attributes.normal;for(let t=0,i=e.count;t<i;t++)yt.fromBufferAttribute(e,t),yt.normalize(),e.setXYZ(t,yt.x,yt.y,yt.z)}toNonIndexed(){function e(s,l){const c=s.array,u=s.itemSize,f=s.normalized,h=new c.constructor(l.length*u);let p=0,g=0;for(let M=0,m=l.length;M<m;M++){s.isInterleavedBufferAttribute?p=l[M]*s.data.stride+s.offset:p=l[M]*u;for(let d=0;d<u;d++)h[g++]=c[p++]}return new ln(h,u,f)}if(this.index===null)return console.warn("THREE.BufferGeometry.toNonIndexed(): BufferGeometry is already non-indexed."),this;const t=new Un,i=this.index.array,r=this.attributes;for(const s in r){const l=r[s],c=e(l,i);t.setAttribute(s,c)}const a=this.morphAttributes;for(const s in a){const l=[],c=a[s];for(let u=0,f=c.length;u<f;u++){const h=c[u],p=e(h,i);l.push(p)}t.morphAttributes[s]=l}t.morphTargetsRelative=this.morphTargetsRelative;const o=this.groups;for(let s=0,l=o.length;s<l;s++){const c=o[s];t.addGroup(c.start,c.count,c.materialIndex)}return t}toJSON(){const e={metadata:{version:4.6,type:"BufferGeometry",generator:"BufferGeometry.toJSON"}};if(e.uuid=this.uuid,e.type=this.type,this.name!==""&&(e.name=this.name),Object.keys(this.userData).length>0&&(e.userData=this.userData),this.parameters!==void 0){const l=this.parameters;for(const c in l)l[c]!==void 0&&(e[c]=l[c]);return e}e.data={attributes:{}};const t=this.index;t!==null&&(e.data.index={type:t.array.constructor.name,array:Array.prototype.slice.call(t.array)});const i=this.attributes;for(const l in i){const c=i[l];e.data.attributes[l]=c.toJSON(e.data)}const r={};let a=!1;for(const l in this.morphAttributes){const c=this.morphAttributes[l],u=[];for(let f=0,h=c.length;f<h;f++){const p=c[f];u.push(p.toJSON(e.data))}u.length>0&&(r[l]=u,a=!0)}a&&(e.data.morphAttributes=r,e.data.morphTargetsRelative=this.morphTargetsRelative);const o=this.groups;o.length>0&&(e.data.groups=JSON.parse(JSON.stringify(o)));const s=this.boundingSphere;return s!==null&&(e.data.boundingSphere={center:s.center.toArray(),radius:s.radius}),e}clone(){return new this.constructor().copy(this)}copy(e){this.index=null,this.attributes={},this.morphAttributes={},this.groups=[],this.boundingBox=null,this.boundingSphere=null;const t={};this.name=e.name;const i=e.index;i!==null&&this.setIndex(i.clone(t));const r=e.attributes;for(const c in r){const u=r[c];this.setAttribute(c,u.clone(t))}const a=e.morphAttributes;for(const c in a){const u=[],f=a[c];for(let h=0,p=f.length;h<p;h++)u.push(f[h].clone(t));this.morphAttributes[c]=u}this.morphTargetsRelative=e.morphTargetsRelative;const o=e.groups;for(let c=0,u=o.length;c<u;c++){const f=o[c];this.addGroup(f.start,f.count,f.materialIndex)}const s=e.boundingBox;s!==null&&(this.boundingBox=s.clone());const l=e.boundingSphere;return l!==null&&(this.boundingSphere=l.clone()),this.drawRange.start=e.drawRange.start,this.drawRange.count=e.drawRange.count,this.userData=e.userData,this}dispose(){this.dispatchEvent({type:"dispose"})}}const el=new gt,ei=new Dc,zr=new ya,tl=new k,Hr=new k,Gr=new k,Vr=new k,Ka=new k,Wr=new k,nl=new k,$r=new k;class Pn extends Bt{constructor(e=new Un,t=new Uc){super(),this.isMesh=!0,this.type="Mesh",this.geometry=e,this.material=t,this.updateMorphTargets()}copy(e,t){return super.copy(e,t),e.morphTargetInfluences!==void 0&&(this.morphTargetInfluences=e.morphTargetInfluences.slice()),e.morphTargetDictionary!==void 0&&(this.morphTargetDictionary=Object.assign({},e.morphTargetDictionary)),this.material=Array.isArray(e.material)?e.material.slice():e.material,this.geometry=e.geometry,this}updateMorphTargets(){const t=this.geometry.morphAttributes,i=Object.keys(t);if(i.length>0){const r=t[i[0]];if(r!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let a=0,o=r.length;a<o;a++){const s=r[a].name||String(a);this.morphTargetInfluences.push(0),this.morphTargetDictionary[s]=a}}}}getVertexPosition(e,t){const i=this.geometry,r=i.attributes.position,a=i.morphAttributes.position,o=i.morphTargetsRelative;t.fromBufferAttribute(r,e);const s=this.morphTargetInfluences;if(a&&s){Wr.set(0,0,0);for(let l=0,c=a.length;l<c;l++){const u=s[l],f=a[l];u!==0&&(Ka.fromBufferAttribute(f,e),o?Wr.addScaledVector(Ka,u):Wr.addScaledVector(Ka.sub(t),u))}t.add(Wr)}return t}raycast(e,t){const i=this.geometry,r=this.material,a=this.matrixWorld;r!==void 0&&(i.boundingSphere===null&&i.computeBoundingSphere(),zr.copy(i.boundingSphere),zr.applyMatrix4(a),ei.copy(e.ray).recast(e.near),!(zr.containsPoint(ei.origin)===!1&&(ei.intersectSphere(zr,tl)===null||ei.origin.distanceToSquared(tl)>(e.far-e.near)**2))&&(el.copy(a).invert(),ei.copy(e.ray).applyMatrix4(el),!(i.boundingBox!==null&&ei.intersectsBox(i.boundingBox)===!1)&&this._computeIntersections(e,t,ei)))}_computeIntersections(e,t,i){let r;const a=this.geometry,o=this.material,s=a.index,l=a.attributes.position,c=a.attributes.uv,u=a.attributes.uv1,f=a.attributes.normal,h=a.groups,p=a.drawRange;if(s!==null)if(Array.isArray(o))for(let g=0,M=h.length;g<M;g++){const m=h[g],d=o[m.materialIndex],b=Math.max(m.start,p.start),T=Math.min(s.count,Math.min(m.start+m.count,p.start+p.count));for(let v=b,D=T;v<D;v+=3){const w=s.getX(v),R=s.getX(v+1),L=s.getX(v+2);r=Xr(this,d,e,i,c,u,f,w,R,L),r&&(r.faceIndex=Math.floor(v/3),r.face.materialIndex=m.materialIndex,t.push(r))}}else{const g=Math.max(0,p.start),M=Math.min(s.count,p.start+p.count);for(let m=g,d=M;m<d;m+=3){const b=s.getX(m),T=s.getX(m+1),v=s.getX(m+2);r=Xr(this,o,e,i,c,u,f,b,T,v),r&&(r.faceIndex=Math.floor(m/3),t.push(r))}}else if(l!==void 0)if(Array.isArray(o))for(let g=0,M=h.length;g<M;g++){const m=h[g],d=o[m.materialIndex],b=Math.max(m.start,p.start),T=Math.min(l.count,Math.min(m.start+m.count,p.start+p.count));for(let v=b,D=T;v<D;v+=3){const w=v,R=v+1,L=v+2;r=Xr(this,d,e,i,c,u,f,w,R,L),r&&(r.faceIndex=Math.floor(v/3),r.face.materialIndex=m.materialIndex,t.push(r))}}else{const g=Math.max(0,p.start),M=Math.min(l.count,p.start+p.count);for(let m=g,d=M;m<d;m+=3){const b=m,T=m+1,v=m+2;r=Xr(this,o,e,i,c,u,f,b,T,v),r&&(r.faceIndex=Math.floor(m/3),t.push(r))}}}}function Em(n,e,t,i,r,a,o,s){let l;if(e.side===Ft?l=i.intersectTriangle(o,a,r,!0,s):l=i.intersectTriangle(r,a,o,e.side===jn,s),l===null)return null;$r.copy(s),$r.applyMatrix4(n.matrixWorld);const c=t.ray.origin.distanceTo($r);return c<t.near||c>t.far?null:{distance:c,point:$r.clone(),object:n}}function Xr(n,e,t,i,r,a,o,s,l,c){n.getVertexPosition(s,Hr),n.getVertexPosition(l,Gr),n.getVertexPosition(c,Vr);const u=Em(n,e,t,i,Hr,Gr,Vr,nl);if(u){const f=new k;an.getBarycoord(nl,Hr,Gr,Vr,f),r&&(u.uv=an.getInterpolatedAttribute(r,s,l,c,f,new tt)),a&&(u.uv1=an.getInterpolatedAttribute(a,s,l,c,f,new tt)),o&&(u.normal=an.getInterpolatedAttribute(o,s,l,c,f,new k),u.normal.dot(i.direction)>0&&u.normal.multiplyScalar(-1));const h={a:s,b:l,c,normal:new k,materialIndex:0};an.getNormal(Hr,Gr,Vr,h.normal),u.face=h,u.barycoord=f}return u}class Er extends Un{constructor(e=1,t=1,i=1,r=1,a=1,o=1){super(),this.type="BoxGeometry",this.parameters={width:e,height:t,depth:i,widthSegments:r,heightSegments:a,depthSegments:o};const s=this;r=Math.floor(r),a=Math.floor(a),o=Math.floor(o);const l=[],c=[],u=[],f=[];let h=0,p=0;g("z","y","x",-1,-1,i,t,e,o,a,0),g("z","y","x",1,-1,i,t,-e,o,a,1),g("x","z","y",1,1,e,i,t,r,o,2),g("x","z","y",1,-1,e,i,-t,r,o,3),g("x","y","z",1,-1,e,t,i,r,a,4),g("x","y","z",-1,-1,e,t,-i,r,a,5),this.setIndex(l),this.setAttribute("position",new di(c,3)),this.setAttribute("normal",new di(u,3)),this.setAttribute("uv",new di(f,2));function g(M,m,d,b,T,v,D,w,R,L,E){const y=v/R,C=D/L,q=v/2,z=D/2,$=w/2,J=R+1,V=L+1;let ne=0,G=0;const le=new k;for(let pe=0;pe<V;pe++){const Ee=pe*C-z;for(let Oe=0;Oe<J;Oe++){const et=Oe*y-q;le[M]=et*b,le[m]=Ee*T,le[d]=$,c.push(le.x,le.y,le.z),le[M]=0,le[m]=0,le[d]=w>0?1:-1,u.push(le.x,le.y,le.z),f.push(Oe/R),f.push(1-pe/L),ne+=1}}for(let pe=0;pe<L;pe++)for(let Ee=0;Ee<R;Ee++){const Oe=h+Ee+J*pe,et=h+Ee+J*(pe+1),X=h+(Ee+1)+J*(pe+1),ie=h+(Ee+1)+J*pe;l.push(Oe,et,ie),l.push(et,X,ie),G+=6}s.addGroup(p,G,E),p+=G,h+=ne}}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new Er(e.width,e.height,e.depth,e.widthSegments,e.heightSegments,e.depthSegments)}}function Xi(n){const e={};for(const t in n){e[t]={};for(const i in n[t]){const r=n[t][i];r&&(r.isColor||r.isMatrix3||r.isMatrix4||r.isVector2||r.isVector3||r.isVector4||r.isTexture||r.isQuaternion)?r.isRenderTargetTexture?(console.warn("UniformsUtils: Textures of render targets cannot be cloned via cloneUniforms() or mergeUniforms()."),e[t][i]=null):e[t][i]=r.clone():Array.isArray(r)?e[t][i]=r.slice():e[t][i]=r}}return e}function Rt(n){const e={};for(let t=0;t<n.length;t++){const i=Xi(n[t]);for(const r in i)e[r]=i[r]}return e}function Tm(n){const e=[];for(let t=0;t<n.length;t++)e.push(n[t].clone());return e}function Oc(n){const e=n.getRenderTarget();return e===null?n.outputColorSpace:e.isXRRenderTarget===!0?e.texture.colorSpace:Xe.workingColorSpace}const Am={clone:Xi,merge:Rt};var wm=`void main() {
	gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,Rm=`void main() {
	gl_FragColor = vec4( 1.0, 0.0, 0.0, 1.0 );
}`;class Kn extends br{static get type(){return"ShaderMaterial"}constructor(e){super(),this.isShaderMaterial=!0,this.defines={},this.uniforms={},this.uniformsGroups=[],this.vertexShader=wm,this.fragmentShader=Rm,this.linewidth=1,this.wireframe=!1,this.wireframeLinewidth=1,this.fog=!1,this.lights=!1,this.clipping=!1,this.forceSinglePass=!0,this.extensions={clipCullDistance:!1,multiDraw:!1},this.defaultAttributeValues={color:[1,1,1],uv:[0,0],uv1:[0,0]},this.index0AttributeName=void 0,this.uniformsNeedUpdate=!1,this.glslVersion=null,e!==void 0&&this.setValues(e)}copy(e){return super.copy(e),this.fragmentShader=e.fragmentShader,this.vertexShader=e.vertexShader,this.uniforms=Xi(e.uniforms),this.uniformsGroups=Tm(e.uniformsGroups),this.defines=Object.assign({},e.defines),this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.fog=e.fog,this.lights=e.lights,this.clipping=e.clipping,this.extensions=Object.assign({},e.extensions),this.glslVersion=e.glslVersion,this}toJSON(e){const t=super.toJSON(e);t.glslVersion=this.glslVersion,t.uniforms={};for(const r in this.uniforms){const o=this.uniforms[r].value;o&&o.isTexture?t.uniforms[r]={type:"t",value:o.toJSON(e).uuid}:o&&o.isColor?t.uniforms[r]={type:"c",value:o.getHex()}:o&&o.isVector2?t.uniforms[r]={type:"v2",value:o.toArray()}:o&&o.isVector3?t.uniforms[r]={type:"v3",value:o.toArray()}:o&&o.isVector4?t.uniforms[r]={type:"v4",value:o.toArray()}:o&&o.isMatrix3?t.uniforms[r]={type:"m3",value:o.toArray()}:o&&o.isMatrix4?t.uniforms[r]={type:"m4",value:o.toArray()}:t.uniforms[r]={value:o}}Object.keys(this.defines).length>0&&(t.defines=this.defines),t.vertexShader=this.vertexShader,t.fragmentShader=this.fragmentShader,t.lights=this.lights,t.clipping=this.clipping;const i={};for(const r in this.extensions)this.extensions[r]===!0&&(i[r]=!0);return Object.keys(i).length>0&&(t.extensions=i),t}}class Bc extends Bt{constructor(){super(),this.isCamera=!0,this.type="Camera",this.matrixWorldInverse=new gt,this.projectionMatrix=new gt,this.projectionMatrixInverse=new gt,this.coordinateSystem=Cn}copy(e,t){return super.copy(e,t),this.matrixWorldInverse.copy(e.matrixWorldInverse),this.projectionMatrix.copy(e.projectionMatrix),this.projectionMatrixInverse.copy(e.projectionMatrixInverse),this.coordinateSystem=e.coordinateSystem,this}getWorldDirection(e){return super.getWorldDirection(e).negate()}updateMatrixWorld(e){super.updateMatrixWorld(e),this.matrixWorldInverse.copy(this.matrixWorld).invert()}updateWorldMatrix(e,t){super.updateWorldMatrix(e,t),this.matrixWorldInverse.copy(this.matrixWorld).invert()}clone(){return new this.constructor().copy(this)}}const Vn=new k,il=new tt,rl=new tt;class Zt extends Bc{constructor(e=50,t=1,i=.1,r=2e3){super(),this.isPerspectiveCamera=!0,this.type="PerspectiveCamera",this.fov=e,this.zoom=1,this.near=i,this.far=r,this.focus=10,this.aspect=t,this.view=null,this.filmGauge=35,this.filmOffset=0,this.updateProjectionMatrix()}copy(e,t){return super.copy(e,t),this.fov=e.fov,this.zoom=e.zoom,this.near=e.near,this.far=e.far,this.focus=e.focus,this.aspect=e.aspect,this.view=e.view===null?null:Object.assign({},e.view),this.filmGauge=e.filmGauge,this.filmOffset=e.filmOffset,this}setFocalLength(e){const t=.5*this.getFilmHeight()/e;this.fov=io*2*Math.atan(t),this.updateProjectionMatrix()}getFocalLength(){const e=Math.tan(Pa*.5*this.fov);return .5*this.getFilmHeight()/e}getEffectiveFOV(){return io*2*Math.atan(Math.tan(Pa*.5*this.fov)/this.zoom)}getFilmWidth(){return this.filmGauge*Math.min(this.aspect,1)}getFilmHeight(){return this.filmGauge/Math.max(this.aspect,1)}getViewBounds(e,t,i){Vn.set(-1,-1,.5).applyMatrix4(this.projectionMatrixInverse),t.set(Vn.x,Vn.y).multiplyScalar(-e/Vn.z),Vn.set(1,1,.5).applyMatrix4(this.projectionMatrixInverse),i.set(Vn.x,Vn.y).multiplyScalar(-e/Vn.z)}getViewSize(e,t){return this.getViewBounds(e,il,rl),t.subVectors(rl,il)}setViewOffset(e,t,i,r,a,o){this.aspect=e/t,this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=t,this.view.offsetX=i,this.view.offsetY=r,this.view.width=a,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=this.near;let t=e*Math.tan(Pa*.5*this.fov)/this.zoom,i=2*t,r=this.aspect*i,a=-.5*r;const o=this.view;if(this.view!==null&&this.view.enabled){const l=o.fullWidth,c=o.fullHeight;a+=o.offsetX*r/l,t-=o.offsetY*i/c,r*=o.width/l,i*=o.height/c}const s=this.filmOffset;s!==0&&(a+=e*s/this.getFilmWidth()),this.projectionMatrix.makePerspective(a,a+r,t,t-i,e,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const t=super.toJSON(e);return t.object.fov=this.fov,t.object.zoom=this.zoom,t.object.near=this.near,t.object.far=this.far,t.object.focus=this.focus,t.object.aspect=this.aspect,this.view!==null&&(t.object.view=Object.assign({},this.view)),t.object.filmGauge=this.filmGauge,t.object.filmOffset=this.filmOffset,t}}const Di=-90,Li=1;class Cm extends Bt{constructor(e,t,i){super(),this.type="CubeCamera",this.renderTarget=i,this.coordinateSystem=null,this.activeMipmapLevel=0;const r=new Zt(Di,Li,e,t);r.layers=this.layers,this.add(r);const a=new Zt(Di,Li,e,t);a.layers=this.layers,this.add(a);const o=new Zt(Di,Li,e,t);o.layers=this.layers,this.add(o);const s=new Zt(Di,Li,e,t);s.layers=this.layers,this.add(s);const l=new Zt(Di,Li,e,t);l.layers=this.layers,this.add(l);const c=new Zt(Di,Li,e,t);c.layers=this.layers,this.add(c)}updateCoordinateSystem(){const e=this.coordinateSystem,t=this.children.concat(),[i,r,a,o,s,l]=t;for(const c of t)this.remove(c);if(e===Cn)i.up.set(0,1,0),i.lookAt(1,0,0),r.up.set(0,1,0),r.lookAt(-1,0,0),a.up.set(0,0,-1),a.lookAt(0,1,0),o.up.set(0,0,1),o.lookAt(0,-1,0),s.up.set(0,1,0),s.lookAt(0,0,1),l.up.set(0,1,0),l.lookAt(0,0,-1);else if(e===fa)i.up.set(0,-1,0),i.lookAt(-1,0,0),r.up.set(0,-1,0),r.lookAt(1,0,0),a.up.set(0,0,1),a.lookAt(0,1,0),o.up.set(0,0,-1),o.lookAt(0,-1,0),s.up.set(0,-1,0),s.lookAt(0,0,1),l.up.set(0,-1,0),l.lookAt(0,0,-1);else throw new Error("THREE.CubeCamera.updateCoordinateSystem(): Invalid coordinate system: "+e);for(const c of t)this.add(c),c.updateMatrixWorld()}update(e,t){this.parent===null&&this.updateMatrixWorld();const{renderTarget:i,activeMipmapLevel:r}=this;this.coordinateSystem!==e.coordinateSystem&&(this.coordinateSystem=e.coordinateSystem,this.updateCoordinateSystem());const[a,o,s,l,c,u]=this.children,f=e.getRenderTarget(),h=e.getActiveCubeFace(),p=e.getActiveMipmapLevel(),g=e.xr.enabled;e.xr.enabled=!1;const M=i.texture.generateMipmaps;i.texture.generateMipmaps=!1,e.setRenderTarget(i,0,r),e.render(t,a),e.setRenderTarget(i,1,r),e.render(t,o),e.setRenderTarget(i,2,r),e.render(t,s),e.setRenderTarget(i,3,r),e.render(t,l),e.setRenderTarget(i,4,r),e.render(t,c),i.texture.generateMipmaps=M,e.setRenderTarget(i,5,r),e.render(t,u),e.setRenderTarget(f,h,p),e.xr.enabled=g,i.texture.needsPMREMUpdate=!0}}class kc extends Ot{constructor(e,t,i,r,a,o,s,l,c,u){e=e!==void 0?e:[],t=t!==void 0?t:Gi,super(e,t,i,r,a,o,s,l,c,u),this.isCubeTexture=!0,this.flipY=!1}get images(){return this.image}set images(e){this.image=e}}class Pm extends fi{constructor(e=1,t={}){super(e,e,t),this.isWebGLCubeRenderTarget=!0;const i={width:e,height:e,depth:1},r=[i,i,i,i,i,i];this.texture=new kc(r,t.mapping,t.wrapS,t.wrapT,t.magFilter,t.minFilter,t.format,t.type,t.anisotropy,t.colorSpace),this.texture.isRenderTargetTexture=!0,this.texture.generateMipmaps=t.generateMipmaps!==void 0?t.generateMipmaps:!1,this.texture.minFilter=t.minFilter!==void 0?t.minFilter:mn}fromEquirectangularTexture(e,t){this.texture.type=t.type,this.texture.colorSpace=t.colorSpace,this.texture.generateMipmaps=t.generateMipmaps,this.texture.minFilter=t.minFilter,this.texture.magFilter=t.magFilter;const i={uniforms:{tEquirect:{value:null}},vertexShader:`

				varying vec3 vWorldDirection;

				vec3 transformDirection( in vec3 dir, in mat4 matrix ) {

					return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );

				}

				void main() {

					vWorldDirection = transformDirection( position, modelMatrix );

					#include <begin_vertex>
					#include <project_vertex>

				}
			`,fragmentShader:`

				uniform sampler2D tEquirect;

				varying vec3 vWorldDirection;

				#include <common>

				void main() {

					vec3 direction = normalize( vWorldDirection );

					vec2 sampleUV = equirectUv( direction );

					gl_FragColor = texture2D( tEquirect, sampleUV );

				}
			`},r=new Er(5,5,5),a=new Kn({name:"CubemapFromEquirect",uniforms:Xi(i.uniforms),vertexShader:i.vertexShader,fragmentShader:i.fragmentShader,side:Ft,blending:Xn});a.uniforms.tEquirect.value=t;const o=new Pn(r,a),s=t.minFilter;return t.minFilter===ui&&(t.minFilter=mn),new Cm(1,10,this).update(e,o),t.minFilter=s,o.geometry.dispose(),o.material.dispose(),this}clear(e,t,i,r){const a=e.getRenderTarget();for(let o=0;o<6;o++)e.setRenderTarget(this,o),e.clear(t,i,r);e.setRenderTarget(a)}}const Za=new k,Dm=new k,Lm=new Ue;class ri{constructor(e=new k(1,0,0),t=0){this.isPlane=!0,this.normal=e,this.constant=t}set(e,t){return this.normal.copy(e),this.constant=t,this}setComponents(e,t,i,r){return this.normal.set(e,t,i),this.constant=r,this}setFromNormalAndCoplanarPoint(e,t){return this.normal.copy(e),this.constant=-t.dot(this.normal),this}setFromCoplanarPoints(e,t,i){const r=Za.subVectors(i,t).cross(Dm.subVectors(e,t)).normalize();return this.setFromNormalAndCoplanarPoint(r,e),this}copy(e){return this.normal.copy(e.normal),this.constant=e.constant,this}normalize(){const e=1/this.normal.length();return this.normal.multiplyScalar(e),this.constant*=e,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(e){return this.normal.dot(e)+this.constant}distanceToSphere(e){return this.distanceToPoint(e.center)-e.radius}projectPoint(e,t){return t.copy(e).addScaledVector(this.normal,-this.distanceToPoint(e))}intersectLine(e,t){const i=e.delta(Za),r=this.normal.dot(i);if(r===0)return this.distanceToPoint(e.start)===0?t.copy(e.start):null;const a=-(e.start.dot(this.normal)+this.constant)/r;return a<0||a>1?null:t.copy(e.start).addScaledVector(i,a)}intersectsLine(e){const t=this.distanceToPoint(e.start),i=this.distanceToPoint(e.end);return t<0&&i>0||i<0&&t>0}intersectsBox(e){return e.intersectsPlane(this)}intersectsSphere(e){return e.intersectsPlane(this)}coplanarPoint(e){return e.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(e,t){const i=t||Lm.getNormalMatrix(e),r=this.coplanarPoint(Za).applyMatrix4(e),a=this.normal.applyMatrix3(i).normalize();return this.constant=-r.dot(a),this}translate(e){return this.constant-=e.dot(this.normal),this}equals(e){return e.normal.equals(this.normal)&&e.constant===this.constant}clone(){return new this.constructor().copy(this)}}const ti=new ya,qr=new k;class zc{constructor(e=new ri,t=new ri,i=new ri,r=new ri,a=new ri,o=new ri){this.planes=[e,t,i,r,a,o]}set(e,t,i,r,a,o){const s=this.planes;return s[0].copy(e),s[1].copy(t),s[2].copy(i),s[3].copy(r),s[4].copy(a),s[5].copy(o),this}copy(e){const t=this.planes;for(let i=0;i<6;i++)t[i].copy(e.planes[i]);return this}setFromProjectionMatrix(e,t=Cn){const i=this.planes,r=e.elements,a=r[0],o=r[1],s=r[2],l=r[3],c=r[4],u=r[5],f=r[6],h=r[7],p=r[8],g=r[9],M=r[10],m=r[11],d=r[12],b=r[13],T=r[14],v=r[15];if(i[0].setComponents(l-a,h-c,m-p,v-d).normalize(),i[1].setComponents(l+a,h+c,m+p,v+d).normalize(),i[2].setComponents(l+o,h+u,m+g,v+b).normalize(),i[3].setComponents(l-o,h-u,m-g,v-b).normalize(),i[4].setComponents(l-s,h-f,m-M,v-T).normalize(),t===Cn)i[5].setComponents(l+s,h+f,m+M,v+T).normalize();else if(t===fa)i[5].setComponents(s,f,M,T).normalize();else throw new Error("THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: "+t);return this}intersectsObject(e){if(e.boundingSphere!==void 0)e.boundingSphere===null&&e.computeBoundingSphere(),ti.copy(e.boundingSphere).applyMatrix4(e.matrixWorld);else{const t=e.geometry;t.boundingSphere===null&&t.computeBoundingSphere(),ti.copy(t.boundingSphere).applyMatrix4(e.matrixWorld)}return this.intersectsSphere(ti)}intersectsSprite(e){return ti.center.set(0,0,0),ti.radius=.7071067811865476,ti.applyMatrix4(e.matrixWorld),this.intersectsSphere(ti)}intersectsSphere(e){const t=this.planes,i=e.center,r=-e.radius;for(let a=0;a<6;a++)if(t[a].distanceToPoint(i)<r)return!1;return!0}intersectsBox(e){const t=this.planes;for(let i=0;i<6;i++){const r=t[i];if(qr.x=r.normal.x>0?e.max.x:e.min.x,qr.y=r.normal.y>0?e.max.y:e.min.y,qr.z=r.normal.z>0?e.max.z:e.min.z,r.distanceToPoint(qr)<0)return!1}return!0}containsPoint(e){const t=this.planes;for(let i=0;i<6;i++)if(t[i].distanceToPoint(e)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}}function Hc(){let n=null,e=!1,t=null,i=null;function r(a,o){t(a,o),i=n.requestAnimationFrame(r)}return{start:function(){e!==!0&&t!==null&&(i=n.requestAnimationFrame(r),e=!0)},stop:function(){n.cancelAnimationFrame(i),e=!1},setAnimationLoop:function(a){t=a},setContext:function(a){n=a}}}function Im(n){const e=new WeakMap;function t(s,l){const c=s.array,u=s.usage,f=c.byteLength,h=n.createBuffer();n.bindBuffer(l,h),n.bufferData(l,c,u),s.onUploadCallback();let p;if(c instanceof Float32Array)p=n.FLOAT;else if(c instanceof Uint16Array)s.isFloat16BufferAttribute?p=n.HALF_FLOAT:p=n.UNSIGNED_SHORT;else if(c instanceof Int16Array)p=n.SHORT;else if(c instanceof Uint32Array)p=n.UNSIGNED_INT;else if(c instanceof Int32Array)p=n.INT;else if(c instanceof Int8Array)p=n.BYTE;else if(c instanceof Uint8Array)p=n.UNSIGNED_BYTE;else if(c instanceof Uint8ClampedArray)p=n.UNSIGNED_BYTE;else throw new Error("THREE.WebGLAttributes: Unsupported buffer data format: "+c);return{buffer:h,type:p,bytesPerElement:c.BYTES_PER_ELEMENT,version:s.version,size:f}}function i(s,l,c){const u=l.array,f=l.updateRanges;if(n.bindBuffer(c,s),f.length===0)n.bufferSubData(c,0,u);else{f.sort((p,g)=>p.start-g.start);let h=0;for(let p=1;p<f.length;p++){const g=f[h],M=f[p];M.start<=g.start+g.count+1?g.count=Math.max(g.count,M.start+M.count-g.start):(++h,f[h]=M)}f.length=h+1;for(let p=0,g=f.length;p<g;p++){const M=f[p];n.bufferSubData(c,M.start*u.BYTES_PER_ELEMENT,u,M.start,M.count)}l.clearUpdateRanges()}l.onUploadCallback()}function r(s){return s.isInterleavedBufferAttribute&&(s=s.data),e.get(s)}function a(s){s.isInterleavedBufferAttribute&&(s=s.data);const l=e.get(s);l&&(n.deleteBuffer(l.buffer),e.delete(s))}function o(s,l){if(s.isInterleavedBufferAttribute&&(s=s.data),s.isGLBufferAttribute){const u=e.get(s);(!u||u.version<s.version)&&e.set(s,{buffer:s.buffer,type:s.type,bytesPerElement:s.elementSize,version:s.version});return}const c=e.get(s);if(c===void 0)e.set(s,t(s,l));else if(c.version<s.version){if(c.size!==s.array.byteLength)throw new Error("THREE.WebGLAttributes: The size of the buffer attribute's array buffer does not match the original size. Resizing buffer attributes is not supported.");i(c.buffer,s,l),c.version=s.version}}return{get:r,remove:a,update:o}}class ba extends Un{constructor(e=1,t=1,i=1,r=1){super(),this.type="PlaneGeometry",this.parameters={width:e,height:t,widthSegments:i,heightSegments:r};const a=e/2,o=t/2,s=Math.floor(i),l=Math.floor(r),c=s+1,u=l+1,f=e/s,h=t/l,p=[],g=[],M=[],m=[];for(let d=0;d<u;d++){const b=d*h-o;for(let T=0;T<c;T++){const v=T*f-a;g.push(v,-b,0),M.push(0,0,1),m.push(T/s),m.push(1-d/l)}}for(let d=0;d<l;d++)for(let b=0;b<s;b++){const T=b+c*d,v=b+c*(d+1),D=b+1+c*(d+1),w=b+1+c*d;p.push(T,v,w),p.push(v,D,w)}this.setIndex(p),this.setAttribute("position",new di(g,3)),this.setAttribute("normal",new di(M,3)),this.setAttribute("uv",new di(m,2))}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new ba(e.width,e.height,e.widthSegments,e.heightSegments)}}var Um=`#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif`,Nm=`#ifdef USE_ALPHAHASH
	const float ALPHA_HASH_SCALE = 0.05;
	float hash2D( vec2 value ) {
		return fract( 1.0e4 * sin( 17.0 * value.x + 0.1 * value.y ) * ( 0.1 + abs( sin( 13.0 * value.y + value.x ) ) ) );
	}
	float hash3D( vec3 value ) {
		return hash2D( vec2( hash2D( value.xy ), value.z ) );
	}
	float getAlphaHashThreshold( vec3 position ) {
		float maxDeriv = max(
			length( dFdx( position.xyz ) ),
			length( dFdy( position.xyz ) )
		);
		float pixScale = 1.0 / ( ALPHA_HASH_SCALE * maxDeriv );
		vec2 pixScales = vec2(
			exp2( floor( log2( pixScale ) ) ),
			exp2( ceil( log2( pixScale ) ) )
		);
		vec2 alpha = vec2(
			hash3D( floor( pixScales.x * position.xyz ) ),
			hash3D( floor( pixScales.y * position.xyz ) )
		);
		float lerpFactor = fract( log2( pixScale ) );
		float x = ( 1.0 - lerpFactor ) * alpha.x + lerpFactor * alpha.y;
		float a = min( lerpFactor, 1.0 - lerpFactor );
		vec3 cases = vec3(
			x * x / ( 2.0 * a * ( 1.0 - a ) ),
			( x - 0.5 * a ) / ( 1.0 - a ),
			1.0 - ( ( 1.0 - x ) * ( 1.0 - x ) / ( 2.0 * a * ( 1.0 - a ) ) )
		);
		float threshold = ( x < ( 1.0 - a ) )
			? ( ( x < a ) ? cases.x : cases.y )
			: cases.z;
		return clamp( threshold , 1.0e-6, 1.0 );
	}
#endif`,Fm=`#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif`,Om=`#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,Bm=`#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif`,km=`#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif`,zm=`#ifdef USE_AOMAP
	float ambientOcclusion = ( texture2D( aoMap, vAoMapUv ).r - 1.0 ) * aoMapIntensity + 1.0;
	reflectedLight.indirectDiffuse *= ambientOcclusion;
	#if defined( USE_CLEARCOAT ) 
		clearcoatSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_SHEEN ) 
		sheenSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD )
		float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
		reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNV, ambientOcclusion, material.roughness );
	#endif
#endif`,Hm=`#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif`,Gm=`#ifdef USE_BATCHING
	#if ! defined( GL_ANGLE_multi_draw )
	#define gl_DrawID _gl_DrawID
	uniform int _gl_DrawID;
	#endif
	uniform highp sampler2D batchingTexture;
	uniform highp usampler2D batchingIdTexture;
	mat4 getBatchingMatrix( const in float i ) {
		int size = textureSize( batchingTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( batchingTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( batchingTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( batchingTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( batchingTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
	float getIndirectIndex( const in int i ) {
		int size = textureSize( batchingIdTexture, 0 ).x;
		int x = i % size;
		int y = i / size;
		return float( texelFetch( batchingIdTexture, ivec2( x, y ), 0 ).r );
	}
#endif
#ifdef USE_BATCHING_COLOR
	uniform sampler2D batchingColorTexture;
	vec3 getBatchingColor( const in float i ) {
		int size = textureSize( batchingColorTexture, 0 ).x;
		int j = int( i );
		int x = j % size;
		int y = j / size;
		return texelFetch( batchingColorTexture, ivec2( x, y ), 0 ).rgb;
	}
#endif`,Vm=`#ifdef USE_BATCHING
	mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
#endif`,Wm=`vec3 transformed = vec3( position );
#ifdef USE_ALPHAHASH
	vPosition = vec3( position );
#endif`,$m=`vec3 objectNormal = vec3( normal );
#ifdef USE_TANGENT
	vec3 objectTangent = vec3( tangent.xyz );
#endif`,Xm=`float G_BlinnPhong_Implicit( ) {
	return 0.25;
}
float D_BlinnPhong( const in float shininess, const in float dotNH ) {
	return RECIPROCAL_PI * ( shininess * 0.5 + 1.0 ) * pow( dotNH, shininess );
}
vec3 BRDF_BlinnPhong( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in vec3 specularColor, const in float shininess ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( specularColor, 1.0, dotVH );
	float G = G_BlinnPhong_Implicit( );
	float D = D_BlinnPhong( shininess, dotNH );
	return F * ( G * D );
} // validated`,qm=`#ifdef USE_IRIDESCENCE
	const mat3 XYZ_TO_REC709 = mat3(
		 3.2404542, -0.9692660,  0.0556434,
		-1.5371385,  1.8760108, -0.2040259,
		-0.4985314,  0.0415560,  1.0572252
	);
	vec3 Fresnel0ToIor( vec3 fresnel0 ) {
		vec3 sqrtF0 = sqrt( fresnel0 );
		return ( vec3( 1.0 ) + sqrtF0 ) / ( vec3( 1.0 ) - sqrtF0 );
	}
	vec3 IorToFresnel0( vec3 transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - vec3( incidentIor ) ) / ( transmittedIor + vec3( incidentIor ) ) );
	}
	float IorToFresnel0( float transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - incidentIor ) / ( transmittedIor + incidentIor ));
	}
	vec3 evalSensitivity( float OPD, vec3 shift ) {
		float phase = 2.0 * PI * OPD * 1.0e-9;
		vec3 val = vec3( 5.4856e-13, 4.4201e-13, 5.2481e-13 );
		vec3 pos = vec3( 1.6810e+06, 1.7953e+06, 2.2084e+06 );
		vec3 var = vec3( 4.3278e+09, 9.3046e+09, 6.6121e+09 );
		vec3 xyz = val * sqrt( 2.0 * PI * var ) * cos( pos * phase + shift ) * exp( - pow2( phase ) * var );
		xyz.x += 9.7470e-14 * sqrt( 2.0 * PI * 4.5282e+09 ) * cos( 2.2399e+06 * phase + shift[ 0 ] ) * exp( - 4.5282e+09 * pow2( phase ) );
		xyz /= 1.0685e-7;
		vec3 rgb = XYZ_TO_REC709 * xyz;
		return rgb;
	}
	vec3 evalIridescence( float outsideIOR, float eta2, float cosTheta1, float thinFilmThickness, vec3 baseF0 ) {
		vec3 I;
		float iridescenceIOR = mix( outsideIOR, eta2, smoothstep( 0.0, 0.03, thinFilmThickness ) );
		float sinTheta2Sq = pow2( outsideIOR / iridescenceIOR ) * ( 1.0 - pow2( cosTheta1 ) );
		float cosTheta2Sq = 1.0 - sinTheta2Sq;
		if ( cosTheta2Sq < 0.0 ) {
			return vec3( 1.0 );
		}
		float cosTheta2 = sqrt( cosTheta2Sq );
		float R0 = IorToFresnel0( iridescenceIOR, outsideIOR );
		float R12 = F_Schlick( R0, 1.0, cosTheta1 );
		float T121 = 1.0 - R12;
		float phi12 = 0.0;
		if ( iridescenceIOR < outsideIOR ) phi12 = PI;
		float phi21 = PI - phi12;
		vec3 baseIOR = Fresnel0ToIor( clamp( baseF0, 0.0, 0.9999 ) );		vec3 R1 = IorToFresnel0( baseIOR, iridescenceIOR );
		vec3 R23 = F_Schlick( R1, 1.0, cosTheta2 );
		vec3 phi23 = vec3( 0.0 );
		if ( baseIOR[ 0 ] < iridescenceIOR ) phi23[ 0 ] = PI;
		if ( baseIOR[ 1 ] < iridescenceIOR ) phi23[ 1 ] = PI;
		if ( baseIOR[ 2 ] < iridescenceIOR ) phi23[ 2 ] = PI;
		float OPD = 2.0 * iridescenceIOR * thinFilmThickness * cosTheta2;
		vec3 phi = vec3( phi21 ) + phi23;
		vec3 R123 = clamp( R12 * R23, 1e-5, 0.9999 );
		vec3 r123 = sqrt( R123 );
		vec3 Rs = pow2( T121 ) * R23 / ( vec3( 1.0 ) - R123 );
		vec3 C0 = R12 + Rs;
		I = C0;
		vec3 Cm = Rs - T121;
		for ( int m = 1; m <= 2; ++ m ) {
			Cm *= r123;
			vec3 Sm = 2.0 * evalSensitivity( float( m ) * OPD, float( m ) * phi );
			I += Cm * Sm;
		}
		return max( I, vec3( 0.0 ) );
	}
#endif`,Ym=`#ifdef USE_BUMPMAP
	uniform sampler2D bumpMap;
	uniform float bumpScale;
	vec2 dHdxy_fwd() {
		vec2 dSTdx = dFdx( vBumpMapUv );
		vec2 dSTdy = dFdy( vBumpMapUv );
		float Hll = bumpScale * texture2D( bumpMap, vBumpMapUv ).x;
		float dBx = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdx ).x - Hll;
		float dBy = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdy ).x - Hll;
		return vec2( dBx, dBy );
	}
	vec3 perturbNormalArb( vec3 surf_pos, vec3 surf_norm, vec2 dHdxy, float faceDirection ) {
		vec3 vSigmaX = normalize( dFdx( surf_pos.xyz ) );
		vec3 vSigmaY = normalize( dFdy( surf_pos.xyz ) );
		vec3 vN = surf_norm;
		vec3 R1 = cross( vSigmaY, vN );
		vec3 R2 = cross( vN, vSigmaX );
		float fDet = dot( vSigmaX, R1 ) * faceDirection;
		vec3 vGrad = sign( fDet ) * ( dHdxy.x * R1 + dHdxy.y * R2 );
		return normalize( abs( fDet ) * surf_norm - vGrad );
	}
#endif`,jm=`#if NUM_CLIPPING_PLANES > 0
	vec4 plane;
	#ifdef ALPHA_TO_COVERAGE
		float distanceToPlane, distanceGradient;
		float clipOpacity = 1.0;
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
			distanceGradient = fwidth( distanceToPlane ) / 2.0;
			clipOpacity *= smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			if ( clipOpacity == 0.0 ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			float unionClipOpacity = 1.0;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
				distanceGradient = fwidth( distanceToPlane ) / 2.0;
				unionClipOpacity *= 1.0 - smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			}
			#pragma unroll_loop_end
			clipOpacity *= 1.0 - unionClipOpacity;
		#endif
		diffuseColor.a *= clipOpacity;
		if ( diffuseColor.a == 0.0 ) discard;
	#else
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			if ( dot( vClipPosition, plane.xyz ) > plane.w ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			bool clipped = true;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				clipped = ( dot( vClipPosition, plane.xyz ) > plane.w ) && clipped;
			}
			#pragma unroll_loop_end
			if ( clipped ) discard;
		#endif
	#endif
#endif`,Km=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ NUM_CLIPPING_PLANES ];
#endif`,Zm=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
#endif`,Jm=`#if NUM_CLIPPING_PLANES > 0
	vClipPosition = - mvPosition.xyz;
#endif`,Qm=`#if defined( USE_COLOR_ALPHA )
	diffuseColor *= vColor;
#elif defined( USE_COLOR )
	diffuseColor.rgb *= vColor;
#endif`,eg=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR )
	varying vec3 vColor;
#endif`,tg=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	varying vec3 vColor;
#endif`,ng=`#if defined( USE_COLOR_ALPHA )
	vColor = vec4( 1.0 );
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	vColor = vec3( 1.0 );
#endif
#ifdef USE_COLOR
	vColor *= color;
#endif
#ifdef USE_INSTANCING_COLOR
	vColor.xyz *= instanceColor.xyz;
#endif
#ifdef USE_BATCHING_COLOR
	vec3 batchingColor = getBatchingColor( getIndirectIndex( gl_DrawID ) );
	vColor.xyz *= batchingColor.xyz;
#endif`,ig=`#define PI 3.141592653589793
#define PI2 6.283185307179586
#define PI_HALF 1.5707963267948966
#define RECIPROCAL_PI 0.3183098861837907
#define RECIPROCAL_PI2 0.15915494309189535
#define EPSILON 1e-6
#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
#define whiteComplement( a ) ( 1.0 - saturate( a ) )
float pow2( const in float x ) { return x*x; }
vec3 pow2( const in vec3 x ) { return x*x; }
float pow3( const in float x ) { return x*x*x; }
float pow4( const in float x ) { float x2 = x*x; return x2*x2; }
float max3( const in vec3 v ) { return max( max( v.x, v.y ), v.z ); }
float average( const in vec3 v ) { return dot( v, vec3( 0.3333333 ) ); }
highp float rand( const in vec2 uv ) {
	const highp float a = 12.9898, b = 78.233, c = 43758.5453;
	highp float dt = dot( uv.xy, vec2( a,b ) ), sn = mod( dt, PI );
	return fract( sin( sn ) * c );
}
#ifdef HIGH_PRECISION
	float precisionSafeLength( vec3 v ) { return length( v ); }
#else
	float precisionSafeLength( vec3 v ) {
		float maxComponent = max3( abs( v ) );
		return length( v / maxComponent ) * maxComponent;
	}
#endif
struct IncidentLight {
	vec3 color;
	vec3 direction;
	bool visible;
};
struct ReflectedLight {
	vec3 directDiffuse;
	vec3 directSpecular;
	vec3 indirectDiffuse;
	vec3 indirectSpecular;
};
#ifdef USE_ALPHAHASH
	varying vec3 vPosition;
#endif
vec3 transformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );
}
vec3 inverseTransformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( vec4( dir, 0.0 ) * matrix ).xyz );
}
mat3 transposeMat3( const in mat3 m ) {
	mat3 tmp;
	tmp[ 0 ] = vec3( m[ 0 ].x, m[ 1 ].x, m[ 2 ].x );
	tmp[ 1 ] = vec3( m[ 0 ].y, m[ 1 ].y, m[ 2 ].y );
	tmp[ 2 ] = vec3( m[ 0 ].z, m[ 1 ].z, m[ 2 ].z );
	return tmp;
}
bool isPerspectiveMatrix( mat4 m ) {
	return m[ 2 ][ 3 ] == - 1.0;
}
vec2 equirectUv( in vec3 dir ) {
	float u = atan( dir.z, dir.x ) * RECIPROCAL_PI2 + 0.5;
	float v = asin( clamp( dir.y, - 1.0, 1.0 ) ) * RECIPROCAL_PI + 0.5;
	return vec2( u, v );
}
vec3 BRDF_Lambert( const in vec3 diffuseColor ) {
	return RECIPROCAL_PI * diffuseColor;
}
vec3 F_Schlick( const in vec3 f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
}
float F_Schlick( const in float f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
} // validated`,rg=`#ifdef ENVMAP_TYPE_CUBE_UV
	#define cubeUV_minMipLevel 4.0
	#define cubeUV_minTileSize 16.0
	float getFace( vec3 direction ) {
		vec3 absDirection = abs( direction );
		float face = - 1.0;
		if ( absDirection.x > absDirection.z ) {
			if ( absDirection.x > absDirection.y )
				face = direction.x > 0.0 ? 0.0 : 3.0;
			else
				face = direction.y > 0.0 ? 1.0 : 4.0;
		} else {
			if ( absDirection.z > absDirection.y )
				face = direction.z > 0.0 ? 2.0 : 5.0;
			else
				face = direction.y > 0.0 ? 1.0 : 4.0;
		}
		return face;
	}
	vec2 getUV( vec3 direction, float face ) {
		vec2 uv;
		if ( face == 0.0 ) {
			uv = vec2( direction.z, direction.y ) / abs( direction.x );
		} else if ( face == 1.0 ) {
			uv = vec2( - direction.x, - direction.z ) / abs( direction.y );
		} else if ( face == 2.0 ) {
			uv = vec2( - direction.x, direction.y ) / abs( direction.z );
		} else if ( face == 3.0 ) {
			uv = vec2( - direction.z, direction.y ) / abs( direction.x );
		} else if ( face == 4.0 ) {
			uv = vec2( - direction.x, direction.z ) / abs( direction.y );
		} else {
			uv = vec2( direction.x, direction.y ) / abs( direction.z );
		}
		return 0.5 * ( uv + 1.0 );
	}
	vec3 bilinearCubeUV( sampler2D envMap, vec3 direction, float mipInt ) {
		float face = getFace( direction );
		float filterInt = max( cubeUV_minMipLevel - mipInt, 0.0 );
		mipInt = max( mipInt, cubeUV_minMipLevel );
		float faceSize = exp2( mipInt );
		highp vec2 uv = getUV( direction, face ) * ( faceSize - 2.0 ) + 1.0;
		if ( face > 2.0 ) {
			uv.y += faceSize;
			face -= 3.0;
		}
		uv.x += face * faceSize;
		uv.x += filterInt * 3.0 * cubeUV_minTileSize;
		uv.y += 4.0 * ( exp2( CUBEUV_MAX_MIP ) - faceSize );
		uv.x *= CUBEUV_TEXEL_WIDTH;
		uv.y *= CUBEUV_TEXEL_HEIGHT;
		#ifdef texture2DGradEXT
			return texture2DGradEXT( envMap, uv, vec2( 0.0 ), vec2( 0.0 ) ).rgb;
		#else
			return texture2D( envMap, uv ).rgb;
		#endif
	}
	#define cubeUV_r0 1.0
	#define cubeUV_m0 - 2.0
	#define cubeUV_r1 0.8
	#define cubeUV_m1 - 1.0
	#define cubeUV_r4 0.4
	#define cubeUV_m4 2.0
	#define cubeUV_r5 0.305
	#define cubeUV_m5 3.0
	#define cubeUV_r6 0.21
	#define cubeUV_m6 4.0
	float roughnessToMip( float roughness ) {
		float mip = 0.0;
		if ( roughness >= cubeUV_r1 ) {
			mip = ( cubeUV_r0 - roughness ) * ( cubeUV_m1 - cubeUV_m0 ) / ( cubeUV_r0 - cubeUV_r1 ) + cubeUV_m0;
		} else if ( roughness >= cubeUV_r4 ) {
			mip = ( cubeUV_r1 - roughness ) * ( cubeUV_m4 - cubeUV_m1 ) / ( cubeUV_r1 - cubeUV_r4 ) + cubeUV_m1;
		} else if ( roughness >= cubeUV_r5 ) {
			mip = ( cubeUV_r4 - roughness ) * ( cubeUV_m5 - cubeUV_m4 ) / ( cubeUV_r4 - cubeUV_r5 ) + cubeUV_m4;
		} else if ( roughness >= cubeUV_r6 ) {
			mip = ( cubeUV_r5 - roughness ) * ( cubeUV_m6 - cubeUV_m5 ) / ( cubeUV_r5 - cubeUV_r6 ) + cubeUV_m5;
		} else {
			mip = - 2.0 * log2( 1.16 * roughness );		}
		return mip;
	}
	vec4 textureCubeUV( sampler2D envMap, vec3 sampleDir, float roughness ) {
		float mip = clamp( roughnessToMip( roughness ), cubeUV_m0, CUBEUV_MAX_MIP );
		float mipF = fract( mip );
		float mipInt = floor( mip );
		vec3 color0 = bilinearCubeUV( envMap, sampleDir, mipInt );
		if ( mipF == 0.0 ) {
			return vec4( color0, 1.0 );
		} else {
			vec3 color1 = bilinearCubeUV( envMap, sampleDir, mipInt + 1.0 );
			return vec4( mix( color0, color1, mipF ), 1.0 );
		}
	}
#endif`,ag=`vec3 transformedNormal = objectNormal;
#ifdef USE_TANGENT
	vec3 transformedTangent = objectTangent;
#endif
#ifdef USE_BATCHING
	mat3 bm = mat3( batchingMatrix );
	transformedNormal /= vec3( dot( bm[ 0 ], bm[ 0 ] ), dot( bm[ 1 ], bm[ 1 ] ), dot( bm[ 2 ], bm[ 2 ] ) );
	transformedNormal = bm * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = bm * transformedTangent;
	#endif
#endif
#ifdef USE_INSTANCING
	mat3 im = mat3( instanceMatrix );
	transformedNormal /= vec3( dot( im[ 0 ], im[ 0 ] ), dot( im[ 1 ], im[ 1 ] ), dot( im[ 2 ], im[ 2 ] ) );
	transformedNormal = im * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = im * transformedTangent;
	#endif
#endif
transformedNormal = normalMatrix * transformedNormal;
#ifdef FLIP_SIDED
	transformedNormal = - transformedNormal;
#endif
#ifdef USE_TANGENT
	transformedTangent = ( modelViewMatrix * vec4( transformedTangent, 0.0 ) ).xyz;
	#ifdef FLIP_SIDED
		transformedTangent = - transformedTangent;
	#endif
#endif`,sg=`#ifdef USE_DISPLACEMENTMAP
	uniform sampler2D displacementMap;
	uniform float displacementScale;
	uniform float displacementBias;
#endif`,og=`#ifdef USE_DISPLACEMENTMAP
	transformed += normalize( objectNormal ) * ( texture2D( displacementMap, vDisplacementMapUv ).x * displacementScale + displacementBias );
#endif`,lg=`#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif`,cg=`#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif`,ug="gl_FragColor = linearToOutputTexel( gl_FragColor );",dg=`vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}`,hg=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vec3 cameraToFrag;
		if ( isOrthographic ) {
			cameraToFrag = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToFrag = normalize( vWorldPosition - cameraPosition );
		}
		vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vec3 reflectVec = reflect( cameraToFrag, worldNormal );
		#else
			vec3 reflectVec = refract( cameraToFrag, worldNormal, refractionRatio );
		#endif
	#else
		vec3 reflectVec = vReflect;
	#endif
	#ifdef ENVMAP_TYPE_CUBE
		vec4 envColor = textureCube( envMap, envMapRotation * vec3( flipEnvMap * reflectVec.x, reflectVec.yz ) );
	#else
		vec4 envColor = vec4( 0.0 );
	#endif
	#ifdef ENVMAP_BLENDING_MULTIPLY
		outgoingLight = mix( outgoingLight, outgoingLight * envColor.xyz, specularStrength * reflectivity );
	#elif defined( ENVMAP_BLENDING_MIX )
		outgoingLight = mix( outgoingLight, envColor.xyz, specularStrength * reflectivity );
	#elif defined( ENVMAP_BLENDING_ADD )
		outgoingLight += envColor.xyz * specularStrength * reflectivity;
	#endif
#endif`,fg=`#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform float flipEnvMap;
	uniform mat3 envMapRotation;
	#ifdef ENVMAP_TYPE_CUBE
		uniform samplerCube envMap;
	#else
		uniform sampler2D envMap;
	#endif
	
#endif`,pg=`#ifdef USE_ENVMAP
	uniform float reflectivity;
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		varying vec3 vWorldPosition;
		uniform float refractionRatio;
	#else
		varying vec3 vReflect;
	#endif
#endif`,mg=`#ifdef USE_ENVMAP
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		
		varying vec3 vWorldPosition;
	#else
		varying vec3 vReflect;
		uniform float refractionRatio;
	#endif
#endif`,gg=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vWorldPosition = worldPosition.xyz;
	#else
		vec3 cameraToVertex;
		if ( isOrthographic ) {
			cameraToVertex = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToVertex = normalize( worldPosition.xyz - cameraPosition );
		}
		vec3 worldNormal = inverseTransformDirection( transformedNormal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vReflect = reflect( cameraToVertex, worldNormal );
		#else
			vReflect = refract( cameraToVertex, worldNormal, refractionRatio );
		#endif
	#endif
#endif`,vg=`#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
#endif`,_g=`#ifdef USE_FOG
	varying float vFogDepth;
#endif`,xg=`#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`,Mg=`#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`,Sg=`#ifdef USE_GRADIENTMAP
	uniform sampler2D gradientMap;
#endif
vec3 getGradientIrradiance( vec3 normal, vec3 lightDirection ) {
	float dotNL = dot( normal, lightDirection );
	vec2 coord = vec2( dotNL * 0.5 + 0.5, 0.0 );
	#ifdef USE_GRADIENTMAP
		return vec3( texture2D( gradientMap, coord ).r );
	#else
		vec2 fw = fwidth( coord ) * 0.5;
		return mix( vec3( 0.7 ), vec3( 1.0 ), smoothstep( 0.7 - fw.x, 0.7 + fw.x, coord.x ) );
	#endif
}`,yg=`#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif`,bg=`LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;`,Eg=`varying vec3 vViewPosition;
struct LambertMaterial {
	vec3 diffuseColor;
	float specularStrength;
};
void RE_Direct_Lambert( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Lambert( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Lambert
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert`,Tg=`uniform bool receiveShadow;
uniform vec3 ambientLightColor;
#if defined( USE_LIGHT_PROBES )
	uniform vec3 lightProbe[ 9 ];
#endif
vec3 shGetIrradianceAt( in vec3 normal, in vec3 shCoefficients[ 9 ] ) {
	float x = normal.x, y = normal.y, z = normal.z;
	vec3 result = shCoefficients[ 0 ] * 0.886227;
	result += shCoefficients[ 1 ] * 2.0 * 0.511664 * y;
	result += shCoefficients[ 2 ] * 2.0 * 0.511664 * z;
	result += shCoefficients[ 3 ] * 2.0 * 0.511664 * x;
	result += shCoefficients[ 4 ] * 2.0 * 0.429043 * x * y;
	result += shCoefficients[ 5 ] * 2.0 * 0.429043 * y * z;
	result += shCoefficients[ 6 ] * ( 0.743125 * z * z - 0.247708 );
	result += shCoefficients[ 7 ] * 2.0 * 0.429043 * x * z;
	result += shCoefficients[ 8 ] * 0.429043 * ( x * x - y * y );
	return result;
}
vec3 getLightProbeIrradiance( const in vec3 lightProbe[ 9 ], const in vec3 normal ) {
	vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
	vec3 irradiance = shGetIrradianceAt( worldNormal, lightProbe );
	return irradiance;
}
vec3 getAmbientLightIrradiance( const in vec3 ambientLightColor ) {
	vec3 irradiance = ambientLightColor;
	return irradiance;
}
float getDistanceAttenuation( const in float lightDistance, const in float cutoffDistance, const in float decayExponent ) {
	float distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), 0.01 );
	if ( cutoffDistance > 0.0 ) {
		distanceFalloff *= pow2( saturate( 1.0 - pow4( lightDistance / cutoffDistance ) ) );
	}
	return distanceFalloff;
}
float getSpotAttenuation( const in float coneCosine, const in float penumbraCosine, const in float angleCosine ) {
	return smoothstep( coneCosine, penumbraCosine, angleCosine );
}
#if NUM_DIR_LIGHTS > 0
	struct DirectionalLight {
		vec3 direction;
		vec3 color;
	};
	uniform DirectionalLight directionalLights[ NUM_DIR_LIGHTS ];
	void getDirectionalLightInfo( const in DirectionalLight directionalLight, out IncidentLight light ) {
		light.color = directionalLight.color;
		light.direction = directionalLight.direction;
		light.visible = true;
	}
#endif
#if NUM_POINT_LIGHTS > 0
	struct PointLight {
		vec3 position;
		vec3 color;
		float distance;
		float decay;
	};
	uniform PointLight pointLights[ NUM_POINT_LIGHTS ];
	void getPointLightInfo( const in PointLight pointLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = pointLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float lightDistance = length( lVector );
		light.color = pointLight.color;
		light.color *= getDistanceAttenuation( lightDistance, pointLight.distance, pointLight.decay );
		light.visible = ( light.color != vec3( 0.0 ) );
	}
#endif
#if NUM_SPOT_LIGHTS > 0
	struct SpotLight {
		vec3 position;
		vec3 direction;
		vec3 color;
		float distance;
		float decay;
		float coneCos;
		float penumbraCos;
	};
	uniform SpotLight spotLights[ NUM_SPOT_LIGHTS ];
	void getSpotLightInfo( const in SpotLight spotLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = spotLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float angleCos = dot( light.direction, spotLight.direction );
		float spotAttenuation = getSpotAttenuation( spotLight.coneCos, spotLight.penumbraCos, angleCos );
		if ( spotAttenuation > 0.0 ) {
			float lightDistance = length( lVector );
			light.color = spotLight.color * spotAttenuation;
			light.color *= getDistanceAttenuation( lightDistance, spotLight.distance, spotLight.decay );
			light.visible = ( light.color != vec3( 0.0 ) );
		} else {
			light.color = vec3( 0.0 );
			light.visible = false;
		}
	}
#endif
#if NUM_RECT_AREA_LIGHTS > 0
	struct RectAreaLight {
		vec3 color;
		vec3 position;
		vec3 halfWidth;
		vec3 halfHeight;
	};
	uniform sampler2D ltc_1;	uniform sampler2D ltc_2;
	uniform RectAreaLight rectAreaLights[ NUM_RECT_AREA_LIGHTS ];
#endif
#if NUM_HEMI_LIGHTS > 0
	struct HemisphereLight {
		vec3 direction;
		vec3 skyColor;
		vec3 groundColor;
	};
	uniform HemisphereLight hemisphereLights[ NUM_HEMI_LIGHTS ];
	vec3 getHemisphereLightIrradiance( const in HemisphereLight hemiLight, const in vec3 normal ) {
		float dotNL = dot( normal, hemiLight.direction );
		float hemiDiffuseWeight = 0.5 * dotNL + 0.5;
		vec3 irradiance = mix( hemiLight.groundColor, hemiLight.skyColor, hemiDiffuseWeight );
		return irradiance;
	}
#endif`,Ag=`#ifdef USE_ENVMAP
	vec3 getIBLIrradiance( const in vec3 normal ) {
		#ifdef ENVMAP_TYPE_CUBE_UV
			vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
			vec4 envMapColor = textureCubeUV( envMap, envMapRotation * worldNormal, 1.0 );
			return PI * envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	vec3 getIBLRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness ) {
		#ifdef ENVMAP_TYPE_CUBE_UV
			vec3 reflectVec = reflect( - viewDir, normal );
			reflectVec = normalize( mix( reflectVec, normal, roughness * roughness) );
			reflectVec = inverseTransformDirection( reflectVec, viewMatrix );
			vec4 envMapColor = textureCubeUV( envMap, envMapRotation * reflectVec, roughness );
			return envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	#ifdef USE_ANISOTROPY
		vec3 getIBLAnisotropyRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy ) {
			#ifdef ENVMAP_TYPE_CUBE_UV
				vec3 bentNormal = cross( bitangent, viewDir );
				bentNormal = normalize( cross( bentNormal, bitangent ) );
				bentNormal = normalize( mix( bentNormal, normal, pow2( pow2( 1.0 - anisotropy * ( 1.0 - roughness ) ) ) ) );
				return getIBLRadiance( viewDir, bentNormal, roughness );
			#else
				return vec3( 0.0 );
			#endif
		}
	#endif
#endif`,wg=`ToonMaterial material;
material.diffuseColor = diffuseColor.rgb;`,Rg=`varying vec3 vViewPosition;
struct ToonMaterial {
	vec3 diffuseColor;
};
void RE_Direct_Toon( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	vec3 irradiance = getGradientIrradiance( geometryNormal, directLight.direction ) * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Toon( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Toon
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Toon`,Cg=`BlinnPhongMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularColor = specular;
material.specularShininess = shininess;
material.specularStrength = specularStrength;`,Pg=`varying vec3 vViewPosition;
struct BlinnPhongMaterial {
	vec3 diffuseColor;
	vec3 specularColor;
	float specularShininess;
	float specularStrength;
};
void RE_Direct_BlinnPhong( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
	reflectedLight.directSpecular += irradiance * BRDF_BlinnPhong( directLight.direction, geometryViewDir, geometryNormal, material.specularColor, material.specularShininess ) * material.specularStrength;
}
void RE_IndirectDiffuse_BlinnPhong( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_BlinnPhong
#define RE_IndirectDiffuse		RE_IndirectDiffuse_BlinnPhong`,Dg=`PhysicalMaterial material;
material.diffuseColor = diffuseColor.rgb * ( 1.0 - metalnessFactor );
vec3 dxy = max( abs( dFdx( nonPerturbedNormal ) ), abs( dFdy( nonPerturbedNormal ) ) );
float geometryRoughness = max( max( dxy.x, dxy.y ), dxy.z );
material.roughness = max( roughnessFactor, 0.0525 );material.roughness += geometryRoughness;
material.roughness = min( material.roughness, 1.0 );
#ifdef IOR
	material.ior = ior;
	#ifdef USE_SPECULAR
		float specularIntensityFactor = specularIntensity;
		vec3 specularColorFactor = specularColor;
		#ifdef USE_SPECULAR_COLORMAP
			specularColorFactor *= texture2D( specularColorMap, vSpecularColorMapUv ).rgb;
		#endif
		#ifdef USE_SPECULAR_INTENSITYMAP
			specularIntensityFactor *= texture2D( specularIntensityMap, vSpecularIntensityMapUv ).a;
		#endif
		material.specularF90 = mix( specularIntensityFactor, 1.0, metalnessFactor );
	#else
		float specularIntensityFactor = 1.0;
		vec3 specularColorFactor = vec3( 1.0 );
		material.specularF90 = 1.0;
	#endif
	material.specularColor = mix( min( pow2( ( material.ior - 1.0 ) / ( material.ior + 1.0 ) ) * specularColorFactor, vec3( 1.0 ) ) * specularIntensityFactor, diffuseColor.rgb, metalnessFactor );
#else
	material.specularColor = mix( vec3( 0.04 ), diffuseColor.rgb, metalnessFactor );
	material.specularF90 = 1.0;
#endif
#ifdef USE_CLEARCOAT
	material.clearcoat = clearcoat;
	material.clearcoatRoughness = clearcoatRoughness;
	material.clearcoatF0 = vec3( 0.04 );
	material.clearcoatF90 = 1.0;
	#ifdef USE_CLEARCOATMAP
		material.clearcoat *= texture2D( clearcoatMap, vClearcoatMapUv ).x;
	#endif
	#ifdef USE_CLEARCOAT_ROUGHNESSMAP
		material.clearcoatRoughness *= texture2D( clearcoatRoughnessMap, vClearcoatRoughnessMapUv ).y;
	#endif
	material.clearcoat = saturate( material.clearcoat );	material.clearcoatRoughness = max( material.clearcoatRoughness, 0.0525 );
	material.clearcoatRoughness += geometryRoughness;
	material.clearcoatRoughness = min( material.clearcoatRoughness, 1.0 );
#endif
#ifdef USE_DISPERSION
	material.dispersion = dispersion;
#endif
#ifdef USE_IRIDESCENCE
	material.iridescence = iridescence;
	material.iridescenceIOR = iridescenceIOR;
	#ifdef USE_IRIDESCENCEMAP
		material.iridescence *= texture2D( iridescenceMap, vIridescenceMapUv ).r;
	#endif
	#ifdef USE_IRIDESCENCE_THICKNESSMAP
		material.iridescenceThickness = (iridescenceThicknessMaximum - iridescenceThicknessMinimum) * texture2D( iridescenceThicknessMap, vIridescenceThicknessMapUv ).g + iridescenceThicknessMinimum;
	#else
		material.iridescenceThickness = iridescenceThicknessMaximum;
	#endif
#endif
#ifdef USE_SHEEN
	material.sheenColor = sheenColor;
	#ifdef USE_SHEEN_COLORMAP
		material.sheenColor *= texture2D( sheenColorMap, vSheenColorMapUv ).rgb;
	#endif
	material.sheenRoughness = clamp( sheenRoughness, 0.07, 1.0 );
	#ifdef USE_SHEEN_ROUGHNESSMAP
		material.sheenRoughness *= texture2D( sheenRoughnessMap, vSheenRoughnessMapUv ).a;
	#endif
#endif
#ifdef USE_ANISOTROPY
	#ifdef USE_ANISOTROPYMAP
		mat2 anisotropyMat = mat2( anisotropyVector.x, anisotropyVector.y, - anisotropyVector.y, anisotropyVector.x );
		vec3 anisotropyPolar = texture2D( anisotropyMap, vAnisotropyMapUv ).rgb;
		vec2 anisotropyV = anisotropyMat * normalize( 2.0 * anisotropyPolar.rg - vec2( 1.0 ) ) * anisotropyPolar.b;
	#else
		vec2 anisotropyV = anisotropyVector;
	#endif
	material.anisotropy = length( anisotropyV );
	if( material.anisotropy == 0.0 ) {
		anisotropyV = vec2( 1.0, 0.0 );
	} else {
		anisotropyV /= material.anisotropy;
		material.anisotropy = saturate( material.anisotropy );
	}
	material.alphaT = mix( pow2( material.roughness ), 1.0, pow2( material.anisotropy ) );
	material.anisotropyT = tbn[ 0 ] * anisotropyV.x + tbn[ 1 ] * anisotropyV.y;
	material.anisotropyB = tbn[ 1 ] * anisotropyV.x - tbn[ 0 ] * anisotropyV.y;
#endif`,Lg=`struct PhysicalMaterial {
	vec3 diffuseColor;
	float roughness;
	vec3 specularColor;
	float specularF90;
	float dispersion;
	#ifdef USE_CLEARCOAT
		float clearcoat;
		float clearcoatRoughness;
		vec3 clearcoatF0;
		float clearcoatF90;
	#endif
	#ifdef USE_IRIDESCENCE
		float iridescence;
		float iridescenceIOR;
		float iridescenceThickness;
		vec3 iridescenceFresnel;
		vec3 iridescenceF0;
	#endif
	#ifdef USE_SHEEN
		vec3 sheenColor;
		float sheenRoughness;
	#endif
	#ifdef IOR
		float ior;
	#endif
	#ifdef USE_TRANSMISSION
		float transmission;
		float transmissionAlpha;
		float thickness;
		float attenuationDistance;
		vec3 attenuationColor;
	#endif
	#ifdef USE_ANISOTROPY
		float anisotropy;
		float alphaT;
		vec3 anisotropyT;
		vec3 anisotropyB;
	#endif
};
vec3 clearcoatSpecularDirect = vec3( 0.0 );
vec3 clearcoatSpecularIndirect = vec3( 0.0 );
vec3 sheenSpecularDirect = vec3( 0.0 );
vec3 sheenSpecularIndirect = vec3(0.0 );
vec3 Schlick_to_F0( const in vec3 f, const in float f90, const in float dotVH ) {
    float x = clamp( 1.0 - dotVH, 0.0, 1.0 );
    float x2 = x * x;
    float x5 = clamp( x * x2 * x2, 0.0, 0.9999 );
    return ( f - vec3( f90 ) * x5 ) / ( 1.0 - x5 );
}
float V_GGX_SmithCorrelated( const in float alpha, const in float dotNL, const in float dotNV ) {
	float a2 = pow2( alpha );
	float gv = dotNL * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNV ) );
	float gl = dotNV * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNL ) );
	return 0.5 / max( gv + gl, EPSILON );
}
float D_GGX( const in float alpha, const in float dotNH ) {
	float a2 = pow2( alpha );
	float denom = pow2( dotNH ) * ( a2 - 1.0 ) + 1.0;
	return RECIPROCAL_PI * a2 / pow2( denom );
}
#ifdef USE_ANISOTROPY
	float V_GGX_SmithCorrelated_Anisotropic( const in float alphaT, const in float alphaB, const in float dotTV, const in float dotBV, const in float dotTL, const in float dotBL, const in float dotNV, const in float dotNL ) {
		float gv = dotNL * length( vec3( alphaT * dotTV, alphaB * dotBV, dotNV ) );
		float gl = dotNV * length( vec3( alphaT * dotTL, alphaB * dotBL, dotNL ) );
		float v = 0.5 / ( gv + gl );
		return saturate(v);
	}
	float D_GGX_Anisotropic( const in float alphaT, const in float alphaB, const in float dotNH, const in float dotTH, const in float dotBH ) {
		float a2 = alphaT * alphaB;
		highp vec3 v = vec3( alphaB * dotTH, alphaT * dotBH, a2 * dotNH );
		highp float v2 = dot( v, v );
		float w2 = a2 / v2;
		return RECIPROCAL_PI * a2 * pow2 ( w2 );
	}
#endif
#ifdef USE_CLEARCOAT
	vec3 BRDF_GGX_Clearcoat( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material) {
		vec3 f0 = material.clearcoatF0;
		float f90 = material.clearcoatF90;
		float roughness = material.clearcoatRoughness;
		float alpha = pow2( roughness );
		vec3 halfDir = normalize( lightDir + viewDir );
		float dotNL = saturate( dot( normal, lightDir ) );
		float dotNV = saturate( dot( normal, viewDir ) );
		float dotNH = saturate( dot( normal, halfDir ) );
		float dotVH = saturate( dot( viewDir, halfDir ) );
		vec3 F = F_Schlick( f0, f90, dotVH );
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
		return F * ( V * D );
	}
#endif
vec3 BRDF_GGX( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material ) {
	vec3 f0 = material.specularColor;
	float f90 = material.specularF90;
	float roughness = material.roughness;
	float alpha = pow2( roughness );
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( f0, f90, dotVH );
	#ifdef USE_IRIDESCENCE
		F = mix( F, material.iridescenceFresnel, material.iridescence );
	#endif
	#ifdef USE_ANISOTROPY
		float dotTL = dot( material.anisotropyT, lightDir );
		float dotTV = dot( material.anisotropyT, viewDir );
		float dotTH = dot( material.anisotropyT, halfDir );
		float dotBL = dot( material.anisotropyB, lightDir );
		float dotBV = dot( material.anisotropyB, viewDir );
		float dotBH = dot( material.anisotropyB, halfDir );
		float V = V_GGX_SmithCorrelated_Anisotropic( material.alphaT, alpha, dotTV, dotBV, dotTL, dotBL, dotNV, dotNL );
		float D = D_GGX_Anisotropic( material.alphaT, alpha, dotNH, dotTH, dotBH );
	#else
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
	#endif
	return F * ( V * D );
}
vec2 LTC_Uv( const in vec3 N, const in vec3 V, const in float roughness ) {
	const float LUT_SIZE = 64.0;
	const float LUT_SCALE = ( LUT_SIZE - 1.0 ) / LUT_SIZE;
	const float LUT_BIAS = 0.5 / LUT_SIZE;
	float dotNV = saturate( dot( N, V ) );
	vec2 uv = vec2( roughness, sqrt( 1.0 - dotNV ) );
	uv = uv * LUT_SCALE + LUT_BIAS;
	return uv;
}
float LTC_ClippedSphereFormFactor( const in vec3 f ) {
	float l = length( f );
	return max( ( l * l + f.z ) / ( l + 1.0 ), 0.0 );
}
vec3 LTC_EdgeVectorFormFactor( const in vec3 v1, const in vec3 v2 ) {
	float x = dot( v1, v2 );
	float y = abs( x );
	float a = 0.8543985 + ( 0.4965155 + 0.0145206 * y ) * y;
	float b = 3.4175940 + ( 4.1616724 + y ) * y;
	float v = a / b;
	float theta_sintheta = ( x > 0.0 ) ? v : 0.5 * inversesqrt( max( 1.0 - x * x, 1e-7 ) ) - v;
	return cross( v1, v2 ) * theta_sintheta;
}
vec3 LTC_Evaluate( const in vec3 N, const in vec3 V, const in vec3 P, const in mat3 mInv, const in vec3 rectCoords[ 4 ] ) {
	vec3 v1 = rectCoords[ 1 ] - rectCoords[ 0 ];
	vec3 v2 = rectCoords[ 3 ] - rectCoords[ 0 ];
	vec3 lightNormal = cross( v1, v2 );
	if( dot( lightNormal, P - rectCoords[ 0 ] ) < 0.0 ) return vec3( 0.0 );
	vec3 T1, T2;
	T1 = normalize( V - N * dot( V, N ) );
	T2 = - cross( N, T1 );
	mat3 mat = mInv * transposeMat3( mat3( T1, T2, N ) );
	vec3 coords[ 4 ];
	coords[ 0 ] = mat * ( rectCoords[ 0 ] - P );
	coords[ 1 ] = mat * ( rectCoords[ 1 ] - P );
	coords[ 2 ] = mat * ( rectCoords[ 2 ] - P );
	coords[ 3 ] = mat * ( rectCoords[ 3 ] - P );
	coords[ 0 ] = normalize( coords[ 0 ] );
	coords[ 1 ] = normalize( coords[ 1 ] );
	coords[ 2 ] = normalize( coords[ 2 ] );
	coords[ 3 ] = normalize( coords[ 3 ] );
	vec3 vectorFormFactor = vec3( 0.0 );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 0 ], coords[ 1 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 1 ], coords[ 2 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 2 ], coords[ 3 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 3 ], coords[ 0 ] );
	float result = LTC_ClippedSphereFormFactor( vectorFormFactor );
	return vec3( result );
}
#if defined( USE_SHEEN )
float D_Charlie( float roughness, float dotNH ) {
	float alpha = pow2( roughness );
	float invAlpha = 1.0 / alpha;
	float cos2h = dotNH * dotNH;
	float sin2h = max( 1.0 - cos2h, 0.0078125 );
	return ( 2.0 + invAlpha ) * pow( sin2h, invAlpha * 0.5 ) / ( 2.0 * PI );
}
float V_Neubelt( float dotNV, float dotNL ) {
	return saturate( 1.0 / ( 4.0 * ( dotNL + dotNV - dotNL * dotNV ) ) );
}
vec3 BRDF_Sheen( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, vec3 sheenColor, const in float sheenRoughness ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float D = D_Charlie( sheenRoughness, dotNH );
	float V = V_Neubelt( dotNV, dotNL );
	return sheenColor * ( D * V );
}
#endif
float IBLSheenBRDF( const in vec3 normal, const in vec3 viewDir, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	float r2 = roughness * roughness;
	float a = roughness < 0.25 ? -339.2 * r2 + 161.4 * roughness - 25.9 : -8.48 * r2 + 14.3 * roughness - 9.95;
	float b = roughness < 0.25 ? 44.0 * r2 - 23.7 * roughness + 3.26 : 1.97 * r2 - 3.27 * roughness + 0.72;
	float DG = exp( a * dotNV + b ) + ( roughness < 0.25 ? 0.0 : 0.1 * ( roughness - 0.25 ) );
	return saturate( DG * RECIPROCAL_PI );
}
vec2 DFGApprox( const in vec3 normal, const in vec3 viewDir, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	const vec4 c0 = vec4( - 1, - 0.0275, - 0.572, 0.022 );
	const vec4 c1 = vec4( 1, 0.0425, 1.04, - 0.04 );
	vec4 r = roughness * c0 + c1;
	float a004 = min( r.x * r.x, exp2( - 9.28 * dotNV ) ) * r.x + r.y;
	vec2 fab = vec2( - 1.04, 1.04 ) * a004 + r.zw;
	return fab;
}
vec3 EnvironmentBRDF( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float roughness ) {
	vec2 fab = DFGApprox( normal, viewDir, roughness );
	return specularColor * fab.x + specularF90 * fab.y;
}
#ifdef USE_IRIDESCENCE
void computeMultiscatteringIridescence( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float iridescence, const in vec3 iridescenceF0, const in float roughness, inout vec3 singleScatter, inout vec3 multiScatter ) {
#else
void computeMultiscattering( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float roughness, inout vec3 singleScatter, inout vec3 multiScatter ) {
#endif
	vec2 fab = DFGApprox( normal, viewDir, roughness );
	#ifdef USE_IRIDESCENCE
		vec3 Fr = mix( specularColor, iridescenceF0, iridescence );
	#else
		vec3 Fr = specularColor;
	#endif
	vec3 FssEss = Fr * fab.x + specularF90 * fab.y;
	float Ess = fab.x + fab.y;
	float Ems = 1.0 - Ess;
	vec3 Favg = Fr + ( 1.0 - Fr ) * 0.047619;	vec3 Fms = FssEss * Favg / ( 1.0 - Ems * Favg );
	singleScatter += FssEss;
	multiScatter += Fms * Ems;
}
#if NUM_RECT_AREA_LIGHTS > 0
	void RE_Direct_RectArea_Physical( const in RectAreaLight rectAreaLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
		vec3 normal = geometryNormal;
		vec3 viewDir = geometryViewDir;
		vec3 position = geometryPosition;
		vec3 lightPos = rectAreaLight.position;
		vec3 halfWidth = rectAreaLight.halfWidth;
		vec3 halfHeight = rectAreaLight.halfHeight;
		vec3 lightColor = rectAreaLight.color;
		float roughness = material.roughness;
		vec3 rectCoords[ 4 ];
		rectCoords[ 0 ] = lightPos + halfWidth - halfHeight;		rectCoords[ 1 ] = lightPos - halfWidth - halfHeight;
		rectCoords[ 2 ] = lightPos - halfWidth + halfHeight;
		rectCoords[ 3 ] = lightPos + halfWidth + halfHeight;
		vec2 uv = LTC_Uv( normal, viewDir, roughness );
		vec4 t1 = texture2D( ltc_1, uv );
		vec4 t2 = texture2D( ltc_2, uv );
		mat3 mInv = mat3(
			vec3( t1.x, 0, t1.y ),
			vec3(    0, 1,    0 ),
			vec3( t1.z, 0, t1.w )
		);
		vec3 fresnel = ( material.specularColor * t2.x + ( vec3( 1.0 ) - material.specularColor ) * t2.y );
		reflectedLight.directSpecular += lightColor * fresnel * LTC_Evaluate( normal, viewDir, position, mInv, rectCoords );
		reflectedLight.directDiffuse += lightColor * material.diffuseColor * LTC_Evaluate( normal, viewDir, position, mat3( 1.0 ), rectCoords );
	}
#endif
void RE_Direct_Physical( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	#ifdef USE_CLEARCOAT
		float dotNLcc = saturate( dot( geometryClearcoatNormal, directLight.direction ) );
		vec3 ccIrradiance = dotNLcc * directLight.color;
		clearcoatSpecularDirect += ccIrradiance * BRDF_GGX_Clearcoat( directLight.direction, geometryViewDir, geometryClearcoatNormal, material );
	#endif
	#ifdef USE_SHEEN
		sheenSpecularDirect += irradiance * BRDF_Sheen( directLight.direction, geometryViewDir, geometryNormal, material.sheenColor, material.sheenRoughness );
	#endif
	reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Physical( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectSpecular_Physical( const in vec3 radiance, const in vec3 irradiance, const in vec3 clearcoatRadiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight) {
	#ifdef USE_CLEARCOAT
		clearcoatSpecularIndirect += clearcoatRadiance * EnvironmentBRDF( geometryClearcoatNormal, geometryViewDir, material.clearcoatF0, material.clearcoatF90, material.clearcoatRoughness );
	#endif
	#ifdef USE_SHEEN
		sheenSpecularIndirect += irradiance * material.sheenColor * IBLSheenBRDF( geometryNormal, geometryViewDir, material.sheenRoughness );
	#endif
	vec3 singleScattering = vec3( 0.0 );
	vec3 multiScattering = vec3( 0.0 );
	vec3 cosineWeightedIrradiance = irradiance * RECIPROCAL_PI;
	#ifdef USE_IRIDESCENCE
		computeMultiscatteringIridescence( geometryNormal, geometryViewDir, material.specularColor, material.specularF90, material.iridescence, material.iridescenceFresnel, material.roughness, singleScattering, multiScattering );
	#else
		computeMultiscattering( geometryNormal, geometryViewDir, material.specularColor, material.specularF90, material.roughness, singleScattering, multiScattering );
	#endif
	vec3 totalScattering = singleScattering + multiScattering;
	vec3 diffuse = material.diffuseColor * ( 1.0 - max( max( totalScattering.r, totalScattering.g ), totalScattering.b ) );
	reflectedLight.indirectSpecular += radiance * singleScattering;
	reflectedLight.indirectSpecular += multiScattering * cosineWeightedIrradiance;
	reflectedLight.indirectDiffuse += diffuse * cosineWeightedIrradiance;
}
#define RE_Direct				RE_Direct_Physical
#define RE_Direct_RectArea		RE_Direct_RectArea_Physical
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Physical
#define RE_IndirectSpecular		RE_IndirectSpecular_Physical
float computeSpecularOcclusion( const in float dotNV, const in float ambientOcclusion, const in float roughness ) {
	return saturate( pow( dotNV + ambientOcclusion, exp2( - 16.0 * roughness - 1.0 ) ) - 1.0 + ambientOcclusion );
}`,Ig=`
vec3 geometryPosition = - vViewPosition;
vec3 geometryNormal = normal;
vec3 geometryViewDir = ( isOrthographic ) ? vec3( 0, 0, 1 ) : normalize( vViewPosition );
vec3 geometryClearcoatNormal = vec3( 0.0 );
#ifdef USE_CLEARCOAT
	geometryClearcoatNormal = clearcoatNormal;
#endif
#ifdef USE_IRIDESCENCE
	float dotNVi = saturate( dot( normal, geometryViewDir ) );
	if ( material.iridescenceThickness == 0.0 ) {
		material.iridescence = 0.0;
	} else {
		material.iridescence = saturate( material.iridescence );
	}
	if ( material.iridescence > 0.0 ) {
		material.iridescenceFresnel = evalIridescence( 1.0, material.iridescenceIOR, dotNVi, material.iridescenceThickness, material.specularColor );
		material.iridescenceF0 = Schlick_to_F0( material.iridescenceFresnel, 1.0, dotNVi );
	}
#endif
IncidentLight directLight;
#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )
	PointLight pointLight;
	#if defined( USE_SHADOWMAP ) && NUM_POINT_LIGHT_SHADOWS > 0
	PointLightShadow pointLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHTS; i ++ ) {
		pointLight = pointLights[ i ];
		getPointLightInfo( pointLight, geometryPosition, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_POINT_LIGHT_SHADOWS )
		pointLightShadow = pointLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getPointShadow( pointShadowMap[ i ], pointLightShadow.shadowMapSize, pointLightShadow.shadowIntensity, pointLightShadow.shadowBias, pointLightShadow.shadowRadius, vPointShadowCoord[ i ], pointLightShadow.shadowCameraNear, pointLightShadow.shadowCameraFar ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_SPOT_LIGHTS > 0 ) && defined( RE_Direct )
	SpotLight spotLight;
	vec4 spotColor;
	vec3 spotLightCoord;
	bool inSpotLightMap;
	#if defined( USE_SHADOWMAP ) && NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHTS; i ++ ) {
		spotLight = spotLights[ i ];
		getSpotLightInfo( spotLight, geometryPosition, directLight );
		#if ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#define SPOT_LIGHT_MAP_INDEX UNROLLED_LOOP_INDEX
		#elif ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		#define SPOT_LIGHT_MAP_INDEX NUM_SPOT_LIGHT_MAPS
		#else
		#define SPOT_LIGHT_MAP_INDEX ( UNROLLED_LOOP_INDEX - NUM_SPOT_LIGHT_SHADOWS + NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#endif
		#if ( SPOT_LIGHT_MAP_INDEX < NUM_SPOT_LIGHT_MAPS )
			spotLightCoord = vSpotLightCoord[ i ].xyz / vSpotLightCoord[ i ].w;
			inSpotLightMap = all( lessThan( abs( spotLightCoord * 2. - 1. ), vec3( 1.0 ) ) );
			spotColor = texture2D( spotLightMap[ SPOT_LIGHT_MAP_INDEX ], spotLightCoord.xy );
			directLight.color = inSpotLightMap ? directLight.color * spotColor.rgb : directLight.color;
		#endif
		#undef SPOT_LIGHT_MAP_INDEX
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		spotLightShadow = spotLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( spotShadowMap[ i ], spotLightShadow.shadowMapSize, spotLightShadow.shadowIntensity, spotLightShadow.shadowBias, spotLightShadow.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
	DirectionalLight directionalLight;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHTS; i ++ ) {
		directionalLight = directionalLights[ i ];
		getDirectionalLightInfo( directionalLight, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS )
		directionalLightShadow = directionalLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_RECT_AREA_LIGHTS > 0 ) && defined( RE_Direct_RectArea )
	RectAreaLight rectAreaLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_RECT_AREA_LIGHTS; i ++ ) {
		rectAreaLight = rectAreaLights[ i ];
		RE_Direct_RectArea( rectAreaLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if defined( RE_IndirectDiffuse )
	vec3 iblIrradiance = vec3( 0.0 );
	vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );
	#if defined( USE_LIGHT_PROBES )
		irradiance += getLightProbeIrradiance( lightProbe, geometryNormal );
	#endif
	#if ( NUM_HEMI_LIGHTS > 0 )
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_HEMI_LIGHTS; i ++ ) {
			irradiance += getHemisphereLightIrradiance( hemisphereLights[ i ], geometryNormal );
		}
		#pragma unroll_loop_end
	#endif
#endif
#if defined( RE_IndirectSpecular )
	vec3 radiance = vec3( 0.0 );
	vec3 clearcoatRadiance = vec3( 0.0 );
#endif`,Ug=`#if defined( RE_IndirectDiffuse )
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;
		irradiance += lightMapIrradiance;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD ) && defined( ENVMAP_TYPE_CUBE_UV )
		iblIrradiance += getIBLIrradiance( geometryNormal );
	#endif
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
	#ifdef USE_ANISOTROPY
		radiance += getIBLAnisotropyRadiance( geometryViewDir, geometryNormal, material.roughness, material.anisotropyB, material.anisotropy );
	#else
		radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
	#endif
	#ifdef USE_CLEARCOAT
		clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );
	#endif
#endif`,Ng=`#if defined( RE_IndirectDiffuse )
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif`,Fg=`#if defined( USE_LOGDEPTHBUF )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif`,Og=`#if defined( USE_LOGDEPTHBUF )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,Bg=`#ifdef USE_LOGDEPTHBUF
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,kg=`#ifdef USE_LOGDEPTHBUF
	vFragDepth = 1.0 + gl_Position.w;
	vIsPerspective = float( isPerspectiveMatrix( projectionMatrix ) );
#endif`,zg=`#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif`,Hg=`#ifdef USE_MAP
	uniform sampler2D map;
#endif`,Gg=`#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
	#if defined( USE_POINTS_UV )
		vec2 uv = vUv;
	#else
		vec2 uv = ( uvTransform * vec3( gl_PointCoord.x, 1.0 - gl_PointCoord.y, 1 ) ).xy;
	#endif
#endif
#ifdef USE_MAP
	diffuseColor *= texture2D( map, uv );
#endif
#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, uv ).g;
#endif`,Vg=`#if defined( USE_POINTS_UV )
	varying vec2 vUv;
#else
	#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
		uniform mat3 uvTransform;
	#endif
#endif
#ifdef USE_MAP
	uniform sampler2D map;
#endif
#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,Wg=`float metalnessFactor = metalness;
#ifdef USE_METALNESSMAP
	vec4 texelMetalness = texture2D( metalnessMap, vMetalnessMapUv );
	metalnessFactor *= texelMetalness.b;
#endif`,$g=`#ifdef USE_METALNESSMAP
	uniform sampler2D metalnessMap;
#endif`,Xg=`#ifdef USE_INSTANCING_MORPH
	float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	float morphTargetBaseInfluence = texelFetch( morphTexture, ivec2( 0, gl_InstanceID ), 0 ).r;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		morphTargetInfluences[i] =  texelFetch( morphTexture, ivec2( i + 1, gl_InstanceID ), 0 ).r;
	}
#endif`,qg=`#if defined( USE_MORPHCOLORS )
	vColor *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		#if defined( USE_COLOR_ALPHA )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ) * morphTargetInfluences[ i ];
		#elif defined( USE_COLOR )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ).rgb * morphTargetInfluences[ i ];
		#endif
	}
#endif`,Yg=`#ifdef USE_MORPHNORMALS
	objectNormal *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) objectNormal += getMorph( gl_VertexID, i, 1 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,jg=`#ifdef USE_MORPHTARGETS
	#ifndef USE_INSTANCING_MORPH
		uniform float morphTargetBaseInfluence;
		uniform float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	#endif
	uniform sampler2DArray morphTargetsTexture;
	uniform ivec2 morphTargetsTextureSize;
	vec4 getMorph( const in int vertexIndex, const in int morphTargetIndex, const in int offset ) {
		int texelIndex = vertexIndex * MORPHTARGETS_TEXTURE_STRIDE + offset;
		int y = texelIndex / morphTargetsTextureSize.x;
		int x = texelIndex - y * morphTargetsTextureSize.x;
		ivec3 morphUV = ivec3( x, y, morphTargetIndex );
		return texelFetch( morphTargetsTexture, morphUV, 0 );
	}
#endif`,Kg=`#ifdef USE_MORPHTARGETS
	transformed *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) transformed += getMorph( gl_VertexID, i, 0 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,Zg=`float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
#ifdef FLAT_SHADED
	vec3 fdx = dFdx( vViewPosition );
	vec3 fdy = dFdy( vViewPosition );
	vec3 normal = normalize( cross( fdx, fdy ) );
#else
	vec3 normal = normalize( vNormal );
	#ifdef DOUBLE_SIDED
		normal *= faceDirection;
	#endif
#endif
#if defined( USE_NORMALMAP_TANGENTSPACE ) || defined( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY )
	#ifdef USE_TANGENT
		mat3 tbn = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn = getTangentFrame( - vViewPosition, normal,
		#if defined( USE_NORMALMAP )
			vNormalMapUv
		#elif defined( USE_CLEARCOAT_NORMALMAP )
			vClearcoatNormalMapUv
		#else
			vUv
		#endif
		);
	#endif
	#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
		tbn[0] *= faceDirection;
		tbn[1] *= faceDirection;
	#endif
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	#ifdef USE_TANGENT
		mat3 tbn2 = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn2 = getTangentFrame( - vViewPosition, normal, vClearcoatNormalMapUv );
	#endif
	#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
		tbn2[0] *= faceDirection;
		tbn2[1] *= faceDirection;
	#endif
#endif
vec3 nonPerturbedNormal = normal;`,Jg=`#ifdef USE_NORMALMAP_OBJECTSPACE
	normal = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	#ifdef FLIP_SIDED
		normal = - normal;
	#endif
	#ifdef DOUBLE_SIDED
		normal = normal * faceDirection;
	#endif
	normal = normalize( normalMatrix * normal );
#elif defined( USE_NORMALMAP_TANGENTSPACE )
	vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	mapN.xy *= normalScale;
	normal = normalize( tbn * mapN );
#elif defined( USE_BUMPMAP )
	normal = perturbNormalArb( - vViewPosition, normal, dHdxy_fwd(), faceDirection );
#endif`,Qg=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,ev=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,tv=`#ifndef FLAT_SHADED
	vNormal = normalize( transformedNormal );
	#ifdef USE_TANGENT
		vTangent = normalize( transformedTangent );
		vBitangent = normalize( cross( vNormal, vTangent ) * tangent.w );
	#endif
#endif`,nv=`#ifdef USE_NORMALMAP
	uniform sampler2D normalMap;
	uniform vec2 normalScale;
#endif
#ifdef USE_NORMALMAP_OBJECTSPACE
	uniform mat3 normalMatrix;
#endif
#if ! defined ( USE_TANGENT ) && ( defined ( USE_NORMALMAP_TANGENTSPACE ) || defined ( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY ) )
	mat3 getTangentFrame( vec3 eye_pos, vec3 surf_norm, vec2 uv ) {
		vec3 q0 = dFdx( eye_pos.xyz );
		vec3 q1 = dFdy( eye_pos.xyz );
		vec2 st0 = dFdx( uv.st );
		vec2 st1 = dFdy( uv.st );
		vec3 N = surf_norm;
		vec3 q1perp = cross( q1, N );
		vec3 q0perp = cross( N, q0 );
		vec3 T = q1perp * st0.x + q0perp * st1.x;
		vec3 B = q1perp * st0.y + q0perp * st1.y;
		float det = max( dot( T, T ), dot( B, B ) );
		float scale = ( det == 0.0 ) ? 0.0 : inversesqrt( det );
		return mat3( T * scale, B * scale, N );
	}
#endif`,iv=`#ifdef USE_CLEARCOAT
	vec3 clearcoatNormal = nonPerturbedNormal;
#endif`,rv=`#ifdef USE_CLEARCOAT_NORMALMAP
	vec3 clearcoatMapN = texture2D( clearcoatNormalMap, vClearcoatNormalMapUv ).xyz * 2.0 - 1.0;
	clearcoatMapN.xy *= clearcoatNormalScale;
	clearcoatNormal = normalize( tbn2 * clearcoatMapN );
#endif`,av=`#ifdef USE_CLEARCOATMAP
	uniform sampler2D clearcoatMap;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform sampler2D clearcoatNormalMap;
	uniform vec2 clearcoatNormalScale;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform sampler2D clearcoatRoughnessMap;
#endif`,sv=`#ifdef USE_IRIDESCENCEMAP
	uniform sampler2D iridescenceMap;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform sampler2D iridescenceThicknessMap;
#endif`,ov=`#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`,lv=`vec3 packNormalToRGB( const in vec3 normal ) {
	return normalize( normal ) * 0.5 + 0.5;
}
vec3 unpackRGBToNormal( const in vec3 rgb ) {
	return 2.0 * rgb.xyz - 1.0;
}
const float PackUpscale = 256. / 255.;const float UnpackDownscale = 255. / 256.;const float ShiftRight8 = 1. / 256.;
const float Inv255 = 1. / 255.;
const vec4 PackFactors = vec4( 1.0, 256.0, 256.0 * 256.0, 256.0 * 256.0 * 256.0 );
const vec2 UnpackFactors2 = vec2( UnpackDownscale, 1.0 / PackFactors.g );
const vec3 UnpackFactors3 = vec3( UnpackDownscale / PackFactors.rg, 1.0 / PackFactors.b );
const vec4 UnpackFactors4 = vec4( UnpackDownscale / PackFactors.rgb, 1.0 / PackFactors.a );
vec4 packDepthToRGBA( const in float v ) {
	if( v <= 0.0 )
		return vec4( 0., 0., 0., 0. );
	if( v >= 1.0 )
		return vec4( 1., 1., 1., 1. );
	float vuf;
	float af = modf( v * PackFactors.a, vuf );
	float bf = modf( vuf * ShiftRight8, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec4( vuf * Inv255, gf * PackUpscale, bf * PackUpscale, af );
}
vec3 packDepthToRGB( const in float v ) {
	if( v <= 0.0 )
		return vec3( 0., 0., 0. );
	if( v >= 1.0 )
		return vec3( 1., 1., 1. );
	float vuf;
	float bf = modf( v * PackFactors.b, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec3( vuf * Inv255, gf * PackUpscale, bf );
}
vec2 packDepthToRG( const in float v ) {
	if( v <= 0.0 )
		return vec2( 0., 0. );
	if( v >= 1.0 )
		return vec2( 1., 1. );
	float vuf;
	float gf = modf( v * 256., vuf );
	return vec2( vuf * Inv255, gf );
}
float unpackRGBAToDepth( const in vec4 v ) {
	return dot( v, UnpackFactors4 );
}
float unpackRGBToDepth( const in vec3 v ) {
	return dot( v, UnpackFactors3 );
}
float unpackRGToDepth( const in vec2 v ) {
	return v.r * UnpackFactors2.r + v.g * UnpackFactors2.g;
}
vec4 pack2HalfToRGBA( const in vec2 v ) {
	vec4 r = vec4( v.x, fract( v.x * 255.0 ), v.y, fract( v.y * 255.0 ) );
	return vec4( r.x - r.y / 255.0, r.y, r.z - r.w / 255.0, r.w );
}
vec2 unpackRGBATo2Half( const in vec4 v ) {
	return vec2( v.x + ( v.y / 255.0 ), v.z + ( v.w / 255.0 ) );
}
float viewZToOrthographicDepth( const in float viewZ, const in float near, const in float far ) {
	return ( viewZ + near ) / ( near - far );
}
float orthographicDepthToViewZ( const in float depth, const in float near, const in float far ) {
	return depth * ( near - far ) - near;
}
float viewZToPerspectiveDepth( const in float viewZ, const in float near, const in float far ) {
	return ( ( near + viewZ ) * far ) / ( ( far - near ) * viewZ );
}
float perspectiveDepthToViewZ( const in float depth, const in float near, const in float far ) {
	return ( near * far ) / ( ( far - near ) * depth - far );
}`,cv=`#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif`,uv=`vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
	mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
	mvPosition = instanceMatrix * mvPosition;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`,dv=`#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif`,hv=`#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif`,fv=`float roughnessFactor = roughness;
#ifdef USE_ROUGHNESSMAP
	vec4 texelRoughness = texture2D( roughnessMap, vRoughnessMapUv );
	roughnessFactor *= texelRoughness.g;
#endif`,pv=`#ifdef USE_ROUGHNESSMAP
	uniform sampler2D roughnessMap;
#endif`,mv=`#if NUM_SPOT_LIGHT_COORDS > 0
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#if NUM_SPOT_LIGHT_MAPS > 0
	uniform sampler2D spotLightMap[ NUM_SPOT_LIGHT_MAPS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform sampler2D directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		uniform sampler2D spotShadowMap[ NUM_SPOT_LIGHT_SHADOWS ];
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		uniform sampler2D pointShadowMap[ NUM_POINT_LIGHT_SHADOWS ];
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
	float texture2DCompare( sampler2D depths, vec2 uv, float compare ) {
		return step( compare, unpackRGBAToDepth( texture2D( depths, uv ) ) );
	}
	vec2 texture2DDistribution( sampler2D shadow, vec2 uv ) {
		return unpackRGBATo2Half( texture2D( shadow, uv ) );
	}
	float VSMShadow (sampler2D shadow, vec2 uv, float compare ){
		float occlusion = 1.0;
		vec2 distribution = texture2DDistribution( shadow, uv );
		float hard_shadow = step( compare , distribution.x );
		if (hard_shadow != 1.0 ) {
			float distance = compare - distribution.x ;
			float variance = max( 0.00000, distribution.y * distribution.y );
			float softness_probability = variance / (variance + distance * distance );			softness_probability = clamp( ( softness_probability - 0.3 ) / ( 0.95 - 0.3 ), 0.0, 1.0 );			occlusion = clamp( max( hard_shadow, softness_probability ), 0.0, 1.0 );
		}
		return occlusion;
	}
	float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
		float shadow = 1.0;
		shadowCoord.xyz /= shadowCoord.w;
		shadowCoord.z += shadowBias;
		bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
		bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
		if ( frustumTest ) {
		#if defined( SHADOWMAP_TYPE_PCF )
			vec2 texelSize = vec2( 1.0 ) / shadowMapSize;
			float dx0 = - texelSize.x * shadowRadius;
			float dy0 = - texelSize.y * shadowRadius;
			float dx1 = + texelSize.x * shadowRadius;
			float dy1 = + texelSize.y * shadowRadius;
			float dx2 = dx0 / 2.0;
			float dy2 = dy0 / 2.0;
			float dx3 = dx1 / 2.0;
			float dy3 = dy1 / 2.0;
			shadow = (
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, dy1 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy1 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, dy1 ), shadowCoord.z )
			) * ( 1.0 / 17.0 );
		#elif defined( SHADOWMAP_TYPE_PCF_SOFT )
			vec2 texelSize = vec2( 1.0 ) / shadowMapSize;
			float dx = texelSize.x;
			float dy = texelSize.y;
			vec2 uv = shadowCoord.xy;
			vec2 f = fract( uv * shadowMapSize + 0.5 );
			uv -= f * texelSize;
			shadow = (
				texture2DCompare( shadowMap, uv, shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + vec2( dx, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + vec2( 0.0, dy ), shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + texelSize, shadowCoord.z ) +
				mix( texture2DCompare( shadowMap, uv + vec2( -dx, 0.0 ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, 0.0 ), shadowCoord.z ),
					 f.x ) +
				mix( texture2DCompare( shadowMap, uv + vec2( -dx, dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, dy ), shadowCoord.z ),
					 f.x ) +
				mix( texture2DCompare( shadowMap, uv + vec2( 0.0, -dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 0.0, 2.0 * dy ), shadowCoord.z ),
					 f.y ) +
				mix( texture2DCompare( shadowMap, uv + vec2( dx, -dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( dx, 2.0 * dy ), shadowCoord.z ),
					 f.y ) +
				mix( mix( texture2DCompare( shadowMap, uv + vec2( -dx, -dy ), shadowCoord.z ),
						  texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, -dy ), shadowCoord.z ),
						  f.x ),
					 mix( texture2DCompare( shadowMap, uv + vec2( -dx, 2.0 * dy ), shadowCoord.z ),
						  texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, 2.0 * dy ), shadowCoord.z ),
						  f.x ),
					 f.y )
			) * ( 1.0 / 9.0 );
		#elif defined( SHADOWMAP_TYPE_VSM )
			shadow = VSMShadow( shadowMap, shadowCoord.xy, shadowCoord.z );
		#else
			shadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );
		#endif
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
	vec2 cubeToUV( vec3 v, float texelSizeY ) {
		vec3 absV = abs( v );
		float scaleToCube = 1.0 / max( absV.x, max( absV.y, absV.z ) );
		absV *= scaleToCube;
		v *= scaleToCube * ( 1.0 - 2.0 * texelSizeY );
		vec2 planar = v.xy;
		float almostATexel = 1.5 * texelSizeY;
		float almostOne = 1.0 - almostATexel;
		if ( absV.z >= almostOne ) {
			if ( v.z > 0.0 )
				planar.x = 4.0 - v.x;
		} else if ( absV.x >= almostOne ) {
			float signX = sign( v.x );
			planar.x = v.z * signX + 2.0 * signX;
		} else if ( absV.y >= almostOne ) {
			float signY = sign( v.y );
			planar.x = v.x + 2.0 * signY + 2.0;
			planar.y = v.z * signY - 2.0;
		}
		return vec2( 0.125, 0.25 ) * planar + vec2( 0.375, 0.75 );
	}
	float getPointShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord, float shadowCameraNear, float shadowCameraFar ) {
		float shadow = 1.0;
		vec3 lightToPosition = shadowCoord.xyz;
		
		float lightToPositionLength = length( lightToPosition );
		if ( lightToPositionLength - shadowCameraFar <= 0.0 && lightToPositionLength - shadowCameraNear >= 0.0 ) {
			float dp = ( lightToPositionLength - shadowCameraNear ) / ( shadowCameraFar - shadowCameraNear );			dp += shadowBias;
			vec3 bd3D = normalize( lightToPosition );
			vec2 texelSize = vec2( 1.0 ) / ( shadowMapSize * vec2( 4.0, 2.0 ) );
			#if defined( SHADOWMAP_TYPE_PCF ) || defined( SHADOWMAP_TYPE_PCF_SOFT ) || defined( SHADOWMAP_TYPE_VSM )
				vec2 offset = vec2( - 1, 1 ) * shadowRadius * texelSize.y;
				shadow = (
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xyy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yyy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xyx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yyx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xxy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yxy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xxx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yxx, texelSize.y ), dp )
				) * ( 1.0 / 9.0 );
			#else
				shadow = texture2DCompare( shadowMap, cubeToUV( bd3D, texelSize.y ), dp );
			#endif
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
#endif`,gv=`#if NUM_SPOT_LIGHT_COORDS > 0
	uniform mat4 spotLightMatrix[ NUM_SPOT_LIGHT_COORDS ];
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		uniform mat4 pointShadowMatrix[ NUM_POINT_LIGHT_SHADOWS ];
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
#endif`,vv=`#if ( defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 || NUM_POINT_LIGHT_SHADOWS > 0 ) ) || ( NUM_SPOT_LIGHT_COORDS > 0 )
	vec3 shadowWorldNormal = inverseTransformDirection( transformedNormal, viewMatrix );
	vec4 shadowWorldPosition;
#endif
#if defined( USE_SHADOWMAP )
	#if NUM_DIR_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias, 0 );
			vDirectionalShadowCoord[ i ] = directionalShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * pointLightShadows[ i ].shadowNormalBias, 0 );
			vPointShadowCoord[ i ] = pointShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
#endif
#if NUM_SPOT_LIGHT_COORDS > 0
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_COORDS; i ++ ) {
		shadowWorldPosition = worldPosition;
		#if ( defined( USE_SHADOWMAP ) && UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
			shadowWorldPosition.xyz += shadowWorldNormal * spotLightShadows[ i ].shadowNormalBias;
		#endif
		vSpotLightCoord[ i ] = spotLightMatrix[ i ] * shadowWorldPosition;
	}
	#pragma unroll_loop_end
#endif`,_v=`float getShadowMask() {
	float shadow = 1.0;
	#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
		directionalLight = directionalLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( directionalShadowMap[ i ], directionalLight.shadowMapSize, directionalLight.shadowIntensity, directionalLight.shadowBias, directionalLight.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_SHADOWS; i ++ ) {
		spotLight = spotLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( spotShadowMap[ i ], spotLight.shadowMapSize, spotLight.shadowIntensity, spotLight.shadowBias, spotLight.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
	PointLightShadow pointLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
		pointLight = pointLightShadows[ i ];
		shadow *= receiveShadow ? getPointShadow( pointShadowMap[ i ], pointLight.shadowMapSize, pointLight.shadowIntensity, pointLight.shadowBias, pointLight.shadowRadius, vPointShadowCoord[ i ], pointLight.shadowCameraNear, pointLight.shadowCameraFar ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#endif
	return shadow;
}`,xv=`#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x );
	mat4 boneMatY = getBoneMatrix( skinIndex.y );
	mat4 boneMatZ = getBoneMatrix( skinIndex.z );
	mat4 boneMatW = getBoneMatrix( skinIndex.w );
#endif`,Mv=`#ifdef USE_SKINNING
	uniform mat4 bindMatrix;
	uniform mat4 bindMatrixInverse;
	uniform highp sampler2D boneTexture;
	mat4 getBoneMatrix( const in float i ) {
		int size = textureSize( boneTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( boneTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( boneTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( boneTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( boneTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
#endif`,Sv=`#ifdef USE_SKINNING
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 );
	vec4 skinned = vec4( 0.0 );
	skinned += boneMatX * skinVertex * skinWeight.x;
	skinned += boneMatY * skinVertex * skinWeight.y;
	skinned += boneMatZ * skinVertex * skinWeight.z;
	skinned += boneMatW * skinVertex * skinWeight.w;
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`,yv=`#ifdef USE_SKINNING
	mat4 skinMatrix = mat4( 0.0 );
	skinMatrix += skinWeight.x * boneMatX;
	skinMatrix += skinWeight.y * boneMatY;
	skinMatrix += skinWeight.z * boneMatZ;
	skinMatrix += skinWeight.w * boneMatW;
	skinMatrix = bindMatrixInverse * skinMatrix * bindMatrix;
	objectNormal = vec4( skinMatrix * vec4( objectNormal, 0.0 ) ).xyz;
	#ifdef USE_TANGENT
		objectTangent = vec4( skinMatrix * vec4( objectTangent, 0.0 ) ).xyz;
	#endif
#endif`,bv=`float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif`,Ev=`#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif`,Tv=`#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif`,Av=`#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
uniform float toneMappingExposure;
vec3 LinearToneMapping( vec3 color ) {
	return saturate( toneMappingExposure * color );
}
vec3 ReinhardToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	return saturate( color / ( vec3( 1.0 ) + color ) );
}
vec3 CineonToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	color = max( vec3( 0.0 ), color - 0.004 );
	return pow( ( color * ( 6.2 * color + 0.5 ) ) / ( color * ( 6.2 * color + 1.7 ) + 0.06 ), vec3( 2.2 ) );
}
vec3 RRTAndODTFit( vec3 v ) {
	vec3 a = v * ( v + 0.0245786 ) - 0.000090537;
	vec3 b = v * ( 0.983729 * v + 0.4329510 ) + 0.238081;
	return a / b;
}
vec3 ACESFilmicToneMapping( vec3 color ) {
	const mat3 ACESInputMat = mat3(
		vec3( 0.59719, 0.07600, 0.02840 ),		vec3( 0.35458, 0.90834, 0.13383 ),
		vec3( 0.04823, 0.01566, 0.83777 )
	);
	const mat3 ACESOutputMat = mat3(
		vec3(  1.60475, -0.10208, -0.00327 ),		vec3( -0.53108,  1.10813, -0.07276 ),
		vec3( -0.07367, -0.00605,  1.07602 )
	);
	color *= toneMappingExposure / 0.6;
	color = ACESInputMat * color;
	color = RRTAndODTFit( color );
	color = ACESOutputMat * color;
	return saturate( color );
}
const mat3 LINEAR_REC2020_TO_LINEAR_SRGB = mat3(
	vec3( 1.6605, - 0.1246, - 0.0182 ),
	vec3( - 0.5876, 1.1329, - 0.1006 ),
	vec3( - 0.0728, - 0.0083, 1.1187 )
);
const mat3 LINEAR_SRGB_TO_LINEAR_REC2020 = mat3(
	vec3( 0.6274, 0.0691, 0.0164 ),
	vec3( 0.3293, 0.9195, 0.0880 ),
	vec3( 0.0433, 0.0113, 0.8956 )
);
vec3 agxDefaultContrastApprox( vec3 x ) {
	vec3 x2 = x * x;
	vec3 x4 = x2 * x2;
	return + 15.5 * x4 * x2
		- 40.14 * x4 * x
		+ 31.96 * x4
		- 6.868 * x2 * x
		+ 0.4298 * x2
		+ 0.1191 * x
		- 0.00232;
}
vec3 AgXToneMapping( vec3 color ) {
	const mat3 AgXInsetMatrix = mat3(
		vec3( 0.856627153315983, 0.137318972929847, 0.11189821299995 ),
		vec3( 0.0951212405381588, 0.761241990602591, 0.0767994186031903 ),
		vec3( 0.0482516061458583, 0.101439036467562, 0.811302368396859 )
	);
	const mat3 AgXOutsetMatrix = mat3(
		vec3( 1.1271005818144368, - 0.1413297634984383, - 0.14132976349843826 ),
		vec3( - 0.11060664309660323, 1.157823702216272, - 0.11060664309660294 ),
		vec3( - 0.016493938717834573, - 0.016493938717834257, 1.2519364065950405 )
	);
	const float AgxMinEv = - 12.47393;	const float AgxMaxEv = 4.026069;
	color *= toneMappingExposure;
	color = LINEAR_SRGB_TO_LINEAR_REC2020 * color;
	color = AgXInsetMatrix * color;
	color = max( color, 1e-10 );	color = log2( color );
	color = ( color - AgxMinEv ) / ( AgxMaxEv - AgxMinEv );
	color = clamp( color, 0.0, 1.0 );
	color = agxDefaultContrastApprox( color );
	color = AgXOutsetMatrix * color;
	color = pow( max( vec3( 0.0 ), color ), vec3( 2.2 ) );
	color = LINEAR_REC2020_TO_LINEAR_SRGB * color;
	color = clamp( color, 0.0, 1.0 );
	return color;
}
vec3 NeutralToneMapping( vec3 color ) {
	const float StartCompression = 0.8 - 0.04;
	const float Desaturation = 0.15;
	color *= toneMappingExposure;
	float x = min( color.r, min( color.g, color.b ) );
	float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
	color -= offset;
	float peak = max( color.r, max( color.g, color.b ) );
	if ( peak < StartCompression ) return color;
	float d = 1. - StartCompression;
	float newPeak = 1. - d * d / ( peak + d - StartCompression );
	color *= newPeak / peak;
	float g = 1. - 1. / ( Desaturation * ( peak - newPeak ) + 1. );
	return mix( color, vec3( newPeak ), g );
}
vec3 CustomToneMapping( vec3 color ) { return color; }`,wv=`#ifdef USE_TRANSMISSION
	material.transmission = transmission;
	material.transmissionAlpha = 1.0;
	material.thickness = thickness;
	material.attenuationDistance = attenuationDistance;
	material.attenuationColor = attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		material.transmission *= texture2D( transmissionMap, vTransmissionMapUv ).r;
	#endif
	#ifdef USE_THICKNESSMAP
		material.thickness *= texture2D( thicknessMap, vThicknessMapUv ).g;
	#endif
	vec3 pos = vWorldPosition;
	vec3 v = normalize( cameraPosition - pos );
	vec3 n = inverseTransformDirection( normal, viewMatrix );
	vec4 transmitted = getIBLVolumeRefraction(
		n, v, material.roughness, material.diffuseColor, material.specularColor, material.specularF90,
		pos, modelMatrix, viewMatrix, projectionMatrix, material.dispersion, material.ior, material.thickness,
		material.attenuationColor, material.attenuationDistance );
	material.transmissionAlpha = mix( material.transmissionAlpha, transmitted.a, material.transmission );
	totalDiffuse = mix( totalDiffuse, transmitted.rgb, material.transmission );
#endif`,Rv=`#ifdef USE_TRANSMISSION
	uniform float transmission;
	uniform float thickness;
	uniform float attenuationDistance;
	uniform vec3 attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		uniform sampler2D transmissionMap;
	#endif
	#ifdef USE_THICKNESSMAP
		uniform sampler2D thicknessMap;
	#endif
	uniform vec2 transmissionSamplerSize;
	uniform sampler2D transmissionSamplerMap;
	uniform mat4 modelMatrix;
	uniform mat4 projectionMatrix;
	varying vec3 vWorldPosition;
	float w0( float a ) {
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - a + 3.0 ) - 3.0 ) + 1.0 );
	}
	float w1( float a ) {
		return ( 1.0 / 6.0 ) * ( a *  a * ( 3.0 * a - 6.0 ) + 4.0 );
	}
	float w2( float a ){
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - 3.0 * a + 3.0 ) + 3.0 ) + 1.0 );
	}
	float w3( float a ) {
		return ( 1.0 / 6.0 ) * ( a * a * a );
	}
	float g0( float a ) {
		return w0( a ) + w1( a );
	}
	float g1( float a ) {
		return w2( a ) + w3( a );
	}
	float h0( float a ) {
		return - 1.0 + w1( a ) / ( w0( a ) + w1( a ) );
	}
	float h1( float a ) {
		return 1.0 + w3( a ) / ( w2( a ) + w3( a ) );
	}
	vec4 bicubic( sampler2D tex, vec2 uv, vec4 texelSize, float lod ) {
		uv = uv * texelSize.zw + 0.5;
		vec2 iuv = floor( uv );
		vec2 fuv = fract( uv );
		float g0x = g0( fuv.x );
		float g1x = g1( fuv.x );
		float h0x = h0( fuv.x );
		float h1x = h1( fuv.x );
		float h0y = h0( fuv.y );
		float h1y = h1( fuv.y );
		vec2 p0 = ( vec2( iuv.x + h0x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p1 = ( vec2( iuv.x + h1x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p2 = ( vec2( iuv.x + h0x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		vec2 p3 = ( vec2( iuv.x + h1x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		return g0( fuv.y ) * ( g0x * textureLod( tex, p0, lod ) + g1x * textureLod( tex, p1, lod ) ) +
			g1( fuv.y ) * ( g0x * textureLod( tex, p2, lod ) + g1x * textureLod( tex, p3, lod ) );
	}
	vec4 textureBicubic( sampler2D sampler, vec2 uv, float lod ) {
		vec2 fLodSize = vec2( textureSize( sampler, int( lod ) ) );
		vec2 cLodSize = vec2( textureSize( sampler, int( lod + 1.0 ) ) );
		vec2 fLodSizeInv = 1.0 / fLodSize;
		vec2 cLodSizeInv = 1.0 / cLodSize;
		vec4 fSample = bicubic( sampler, uv, vec4( fLodSizeInv, fLodSize ), floor( lod ) );
		vec4 cSample = bicubic( sampler, uv, vec4( cLodSizeInv, cLodSize ), ceil( lod ) );
		return mix( fSample, cSample, fract( lod ) );
	}
	vec3 getVolumeTransmissionRay( const in vec3 n, const in vec3 v, const in float thickness, const in float ior, const in mat4 modelMatrix ) {
		vec3 refractionVector = refract( - v, normalize( n ), 1.0 / ior );
		vec3 modelScale;
		modelScale.x = length( vec3( modelMatrix[ 0 ].xyz ) );
		modelScale.y = length( vec3( modelMatrix[ 1 ].xyz ) );
		modelScale.z = length( vec3( modelMatrix[ 2 ].xyz ) );
		return normalize( refractionVector ) * thickness * modelScale;
	}
	float applyIorToRoughness( const in float roughness, const in float ior ) {
		return roughness * clamp( ior * 2.0 - 2.0, 0.0, 1.0 );
	}
	vec4 getTransmissionSample( const in vec2 fragCoord, const in float roughness, const in float ior ) {
		float lod = log2( transmissionSamplerSize.x ) * applyIorToRoughness( roughness, ior );
		return textureBicubic( transmissionSamplerMap, fragCoord.xy, lod );
	}
	vec3 volumeAttenuation( const in float transmissionDistance, const in vec3 attenuationColor, const in float attenuationDistance ) {
		if ( isinf( attenuationDistance ) ) {
			return vec3( 1.0 );
		} else {
			vec3 attenuationCoefficient = -log( attenuationColor ) / attenuationDistance;
			vec3 transmittance = exp( - attenuationCoefficient * transmissionDistance );			return transmittance;
		}
	}
	vec4 getIBLVolumeRefraction( const in vec3 n, const in vec3 v, const in float roughness, const in vec3 diffuseColor,
		const in vec3 specularColor, const in float specularF90, const in vec3 position, const in mat4 modelMatrix,
		const in mat4 viewMatrix, const in mat4 projMatrix, const in float dispersion, const in float ior, const in float thickness,
		const in vec3 attenuationColor, const in float attenuationDistance ) {
		vec4 transmittedLight;
		vec3 transmittance;
		#ifdef USE_DISPERSION
			float halfSpread = ( ior - 1.0 ) * 0.025 * dispersion;
			vec3 iors = vec3( ior - halfSpread, ior, ior + halfSpread );
			for ( int i = 0; i < 3; i ++ ) {
				vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, iors[ i ], modelMatrix );
				vec3 refractedRayExit = position + transmissionRay;
		
				vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
				vec2 refractionCoords = ndcPos.xy / ndcPos.w;
				refractionCoords += 1.0;
				refractionCoords /= 2.0;
		
				vec4 transmissionSample = getTransmissionSample( refractionCoords, roughness, iors[ i ] );
				transmittedLight[ i ] = transmissionSample[ i ];
				transmittedLight.a += transmissionSample.a;
				transmittance[ i ] = diffuseColor[ i ] * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance )[ i ];
			}
			transmittedLight.a /= 3.0;
		
		#else
		
			vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, ior, modelMatrix );
			vec3 refractedRayExit = position + transmissionRay;
			vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
			vec2 refractionCoords = ndcPos.xy / ndcPos.w;
			refractionCoords += 1.0;
			refractionCoords /= 2.0;
			transmittedLight = getTransmissionSample( refractionCoords, roughness, ior );
			transmittance = diffuseColor * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance );
		
		#endif
		vec3 attenuatedColor = transmittance * transmittedLight.rgb;
		vec3 F = EnvironmentBRDF( n, v, specularColor, specularF90, roughness );
		float transmittanceFactor = ( transmittance.r + transmittance.g + transmittance.b ) / 3.0;
		return vec4( ( 1.0 - F ) * attenuatedColor, 1.0 - ( 1.0 - transmittedLight.a ) * transmittanceFactor );
	}
#endif`,Cv=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_SPECULARMAP
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,Pv=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	uniform mat3 mapTransform;
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	uniform mat3 alphaMapTransform;
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	uniform mat3 lightMapTransform;
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	uniform mat3 aoMapTransform;
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	uniform mat3 bumpMapTransform;
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	uniform mat3 normalMapTransform;
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_DISPLACEMENTMAP
	uniform mat3 displacementMapTransform;
	varying vec2 vDisplacementMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	uniform mat3 emissiveMapTransform;
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	uniform mat3 metalnessMapTransform;
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	uniform mat3 roughnessMapTransform;
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	uniform mat3 anisotropyMapTransform;
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	uniform mat3 clearcoatMapTransform;
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform mat3 clearcoatNormalMapTransform;
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform mat3 clearcoatRoughnessMapTransform;
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	uniform mat3 sheenColorMapTransform;
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	uniform mat3 sheenRoughnessMapTransform;
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	uniform mat3 iridescenceMapTransform;
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform mat3 iridescenceThicknessMapTransform;
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SPECULARMAP
	uniform mat3 specularMapTransform;
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	uniform mat3 specularColorMapTransform;
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	uniform mat3 specularIntensityMapTransform;
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,Dv=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	vUv = vec3( uv, 1 ).xy;
#endif
#ifdef USE_MAP
	vMapUv = ( mapTransform * vec3( MAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ALPHAMAP
	vAlphaMapUv = ( alphaMapTransform * vec3( ALPHAMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_LIGHTMAP
	vLightMapUv = ( lightMapTransform * vec3( LIGHTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_AOMAP
	vAoMapUv = ( aoMapTransform * vec3( AOMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_BUMPMAP
	vBumpMapUv = ( bumpMapTransform * vec3( BUMPMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_NORMALMAP
	vNormalMapUv = ( normalMapTransform * vec3( NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_DISPLACEMENTMAP
	vDisplacementMapUv = ( displacementMapTransform * vec3( DISPLACEMENTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_EMISSIVEMAP
	vEmissiveMapUv = ( emissiveMapTransform * vec3( EMISSIVEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_METALNESSMAP
	vMetalnessMapUv = ( metalnessMapTransform * vec3( METALNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ROUGHNESSMAP
	vRoughnessMapUv = ( roughnessMapTransform * vec3( ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ANISOTROPYMAP
	vAnisotropyMapUv = ( anisotropyMapTransform * vec3( ANISOTROPYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOATMAP
	vClearcoatMapUv = ( clearcoatMapTransform * vec3( CLEARCOATMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	vClearcoatNormalMapUv = ( clearcoatNormalMapTransform * vec3( CLEARCOAT_NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	vClearcoatRoughnessMapUv = ( clearcoatRoughnessMapTransform * vec3( CLEARCOAT_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCEMAP
	vIridescenceMapUv = ( iridescenceMapTransform * vec3( IRIDESCENCEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	vIridescenceThicknessMapUv = ( iridescenceThicknessMapTransform * vec3( IRIDESCENCE_THICKNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_COLORMAP
	vSheenColorMapUv = ( sheenColorMapTransform * vec3( SHEEN_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	vSheenRoughnessMapUv = ( sheenRoughnessMapTransform * vec3( SHEEN_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULARMAP
	vSpecularMapUv = ( specularMapTransform * vec3( SPECULARMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_COLORMAP
	vSpecularColorMapUv = ( specularColorMapTransform * vec3( SPECULAR_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	vSpecularIntensityMapUv = ( specularIntensityMapTransform * vec3( SPECULAR_INTENSITYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_TRANSMISSIONMAP
	vTransmissionMapUv = ( transmissionMapTransform * vec3( TRANSMISSIONMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_THICKNESSMAP
	vThicknessMapUv = ( thicknessMapTransform * vec3( THICKNESSMAP_UV, 1 ) ).xy;
#endif`,Lv=`#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
	vec4 worldPosition = vec4( transformed, 1.0 );
	#ifdef USE_BATCHING
		worldPosition = batchingMatrix * worldPosition;
	#endif
	#ifdef USE_INSTANCING
		worldPosition = instanceMatrix * worldPosition;
	#endif
	worldPosition = modelMatrix * worldPosition;
#endif`;const Iv=`varying vec2 vUv;
uniform mat3 uvTransform;
void main() {
	vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`,Uv=`uniform sampler2D t2D;
uniform float backgroundIntensity;
varying vec2 vUv;
void main() {
	vec4 texColor = texture2D( t2D, vUv );
	#ifdef DECODE_VIDEO_TEXTURE
		texColor = vec4( mix( pow( texColor.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), texColor.rgb * 0.0773993808, vec3( lessThanEqual( texColor.rgb, vec3( 0.04045 ) ) ) ), texColor.w );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,Nv=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,Fv=`#ifdef ENVMAP_TYPE_CUBE
	uniform samplerCube envMap;
#elif defined( ENVMAP_TYPE_CUBE_UV )
	uniform sampler2D envMap;
#endif
uniform float flipEnvMap;
uniform float backgroundBlurriness;
uniform float backgroundIntensity;
uniform mat3 backgroundRotation;
varying vec3 vWorldDirection;
#include <cube_uv_reflection_fragment>
void main() {
	#ifdef ENVMAP_TYPE_CUBE
		vec4 texColor = textureCube( envMap, backgroundRotation * vec3( flipEnvMap * vWorldDirection.x, vWorldDirection.yz ) );
	#elif defined( ENVMAP_TYPE_CUBE_UV )
		vec4 texColor = textureCubeUV( envMap, backgroundRotation * vWorldDirection, backgroundBlurriness );
	#else
		vec4 texColor = vec4( 0.0, 0.0, 0.0, 1.0 );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,Ov=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,Bv=`uniform samplerCube tCube;
uniform float tFlip;
uniform float opacity;
varying vec3 vWorldDirection;
void main() {
	vec4 texColor = textureCube( tCube, vec3( tFlip * vWorldDirection.x, vWorldDirection.yz ) );
	gl_FragColor = texColor;
	gl_FragColor.a *= opacity;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,kv=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
varying vec2 vHighPrecisionZW;
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vHighPrecisionZW = gl_Position.zw;
}`,zv=`#if DEPTH_PACKING == 3200
	uniform float opacity;
#endif
#include <common>
#include <packing>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
varying vec2 vHighPrecisionZW;
void main() {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#if DEPTH_PACKING == 3200
		diffuseColor.a = opacity;
	#endif
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <logdepthbuf_fragment>
	float fragCoordZ = 0.5 * vHighPrecisionZW[0] / vHighPrecisionZW[1] + 0.5;
	#if DEPTH_PACKING == 3200
		gl_FragColor = vec4( vec3( 1.0 - fragCoordZ ), opacity );
	#elif DEPTH_PACKING == 3201
		gl_FragColor = packDepthToRGBA( fragCoordZ );
	#elif DEPTH_PACKING == 3202
		gl_FragColor = vec4( packDepthToRGB( fragCoordZ ), 1.0 );
	#elif DEPTH_PACKING == 3203
		gl_FragColor = vec4( packDepthToRG( fragCoordZ ), 0.0, 1.0 );
	#endif
}`,Hv=`#define DISTANCE
varying vec3 vWorldPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <worldpos_vertex>
	#include <clipping_planes_vertex>
	vWorldPosition = worldPosition.xyz;
}`,Gv=`#define DISTANCE
uniform vec3 referencePosition;
uniform float nearDistance;
uniform float farDistance;
varying vec3 vWorldPosition;
#include <common>
#include <packing>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <clipping_planes_pars_fragment>
void main () {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	float dist = length( vWorldPosition - referencePosition );
	dist = ( dist - nearDistance ) / ( farDistance - nearDistance );
	dist = saturate( dist );
	gl_FragColor = packDepthToRGBA( dist );
}`,Vv=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
}`,Wv=`uniform sampler2D tEquirect;
varying vec3 vWorldDirection;
#include <common>
void main() {
	vec3 direction = normalize( vWorldDirection );
	vec2 sampleUV = equirectUv( direction );
	gl_FragColor = texture2D( tEquirect, sampleUV );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,$v=`uniform float scale;
attribute float lineDistance;
varying float vLineDistance;
#include <common>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	vLineDistance = scale * lineDistance;
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,Xv=`uniform vec3 diffuse;
uniform float opacity;
uniform float dashSize;
uniform float totalSize;
varying float vLineDistance;
#include <common>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	if ( mod( vLineDistance, totalSize ) > dashSize ) {
		discard;
	}
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,qv=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinbase_vertex>
		#include <skinnormal_vertex>
		#include <defaultnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <fog_vertex>
}`,Yv=`uniform vec3 diffuse;
uniform float opacity;
#ifndef FLAT_SHADED
	varying vec3 vNormal;
#endif
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		reflectedLight.indirectDiffuse += lightMapTexel.rgb * lightMapIntensity * RECIPROCAL_PI;
	#else
		reflectedLight.indirectDiffuse += vec3( 1.0 );
	#endif
	#include <aomap_fragment>
	reflectedLight.indirectDiffuse *= diffuseColor.rgb;
	vec3 outgoingLight = reflectedLight.indirectDiffuse;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,jv=`#define LAMBERT
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,Kv=`#define LAMBERT
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_lambert_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_lambert_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,Zv=`#define MATCAP
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <displacementmap_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
	vViewPosition = - mvPosition.xyz;
}`,Jv=`#define MATCAP
uniform vec3 diffuse;
uniform float opacity;
uniform sampler2D matcap;
varying vec3 vViewPosition;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	vec3 viewDir = normalize( vViewPosition );
	vec3 x = normalize( vec3( viewDir.z, 0.0, - viewDir.x ) );
	vec3 y = cross( viewDir, x );
	vec2 uv = vec2( dot( x, normal ), dot( y, normal ) ) * 0.495 + 0.5;
	#ifdef USE_MATCAP
		vec4 matcapColor = texture2D( matcap, uv );
	#else
		vec4 matcapColor = vec4( vec3( mix( 0.2, 0.8, uv.y ) ), 1.0 );
	#endif
	vec3 outgoingLight = diffuseColor.rgb * matcapColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,Qv=`#define NORMAL
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	vViewPosition = - mvPosition.xyz;
#endif
}`,e_=`#define NORMAL
uniform float opacity;
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <packing>
#include <uv_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( 0.0, 0.0, 0.0, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	gl_FragColor = vec4( packNormalToRGB( normal ), diffuseColor.a );
	#ifdef OPAQUE
		gl_FragColor.a = 1.0;
	#endif
}`,t_=`#define PHONG
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,n_=`#define PHONG
uniform vec3 diffuse;
uniform vec3 emissive;
uniform vec3 specular;
uniform float shininess;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_phong_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_phong_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + reflectedLight.directSpecular + reflectedLight.indirectSpecular + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,i_=`#define STANDARD
varying vec3 vViewPosition;
#ifdef USE_TRANSMISSION
	varying vec3 vWorldPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
#ifdef USE_TRANSMISSION
	vWorldPosition = worldPosition.xyz;
#endif
}`,r_=`#define STANDARD
#ifdef PHYSICAL
	#define IOR
	#define USE_SPECULAR
#endif
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float roughness;
uniform float metalness;
uniform float opacity;
#ifdef IOR
	uniform float ior;
#endif
#ifdef USE_SPECULAR
	uniform float specularIntensity;
	uniform vec3 specularColor;
	#ifdef USE_SPECULAR_COLORMAP
		uniform sampler2D specularColorMap;
	#endif
	#ifdef USE_SPECULAR_INTENSITYMAP
		uniform sampler2D specularIntensityMap;
	#endif
#endif
#ifdef USE_CLEARCOAT
	uniform float clearcoat;
	uniform float clearcoatRoughness;
#endif
#ifdef USE_DISPERSION
	uniform float dispersion;
#endif
#ifdef USE_IRIDESCENCE
	uniform float iridescence;
	uniform float iridescenceIOR;
	uniform float iridescenceThicknessMinimum;
	uniform float iridescenceThicknessMaximum;
#endif
#ifdef USE_SHEEN
	uniform vec3 sheenColor;
	uniform float sheenRoughness;
	#ifdef USE_SHEEN_COLORMAP
		uniform sampler2D sheenColorMap;
	#endif
	#ifdef USE_SHEEN_ROUGHNESSMAP
		uniform sampler2D sheenRoughnessMap;
	#endif
#endif
#ifdef USE_ANISOTROPY
	uniform vec2 anisotropyVector;
	#ifdef USE_ANISOTROPYMAP
		uniform sampler2D anisotropyMap;
	#endif
#endif
varying vec3 vViewPosition;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <iridescence_fragment>
#include <cube_uv_reflection_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_physical_pars_fragment>
#include <fog_pars_fragment>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_physical_pars_fragment>
#include <transmission_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <clearcoat_pars_fragment>
#include <iridescence_pars_fragment>
#include <roughnessmap_pars_fragment>
#include <metalnessmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <roughnessmap_fragment>
	#include <metalnessmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <clearcoat_normal_fragment_begin>
	#include <clearcoat_normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_physical_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 totalDiffuse = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;
	vec3 totalSpecular = reflectedLight.directSpecular + reflectedLight.indirectSpecular;
	#include <transmission_fragment>
	vec3 outgoingLight = totalDiffuse + totalSpecular + totalEmissiveRadiance;
	#ifdef USE_SHEEN
		float sheenEnergyComp = 1.0 - 0.157 * max3( material.sheenColor );
		outgoingLight = outgoingLight * sheenEnergyComp + sheenSpecularDirect + sheenSpecularIndirect;
	#endif
	#ifdef USE_CLEARCOAT
		float dotNVcc = saturate( dot( geometryClearcoatNormal, geometryViewDir ) );
		vec3 Fcc = F_Schlick( material.clearcoatF0, material.clearcoatF90, dotNVcc );
		outgoingLight = outgoingLight * ( 1.0 - material.clearcoat * Fcc ) + ( clearcoatSpecularDirect + clearcoatSpecularIndirect ) * material.clearcoat;
	#endif
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,a_=`#define TOON
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,s_=`#define TOON
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <gradientmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_toon_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_toon_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,o_=`uniform float size;
uniform float scale;
#include <common>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
#ifdef USE_POINTS_UV
	varying vec2 vUv;
	uniform mat3 uvTransform;
#endif
void main() {
	#ifdef USE_POINTS_UV
		vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	#endif
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	gl_PointSize = size;
	#ifdef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) gl_PointSize *= ( scale / - mvPosition.z );
	#endif
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <fog_vertex>
}`,l_=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <color_pars_fragment>
#include <map_particle_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_particle_fragment>
	#include <color_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,c_=`#include <common>
#include <batching_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <shadowmap_pars_vertex>
void main() {
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,u_=`uniform vec3 color;
uniform float opacity;
#include <common>
#include <packing>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <logdepthbuf_pars_fragment>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
void main() {
	#include <logdepthbuf_fragment>
	gl_FragColor = vec4( color, opacity * ( 1.0 - getShadowMask() ) );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`,d_=`uniform float rotation;
uniform vec2 center;
#include <common>
#include <uv_pars_vertex>
#include <fog_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	vec4 mvPosition = modelViewMatrix[ 3 ];
	vec2 scale = vec2( length( modelMatrix[ 0 ].xyz ), length( modelMatrix[ 1 ].xyz ) );
	#ifndef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) scale *= - mvPosition.z;
	#endif
	vec2 alignedPosition = ( position.xy - ( center - vec2( 0.5 ) ) ) * scale;
	vec2 rotatedPosition;
	rotatedPosition.x = cos( rotation ) * alignedPosition.x - sin( rotation ) * alignedPosition.y;
	rotatedPosition.y = sin( rotation ) * alignedPosition.x + cos( rotation ) * alignedPosition.y;
	mvPosition.xy += rotatedPosition;
	gl_Position = projectionMatrix * mvPosition;
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,h_=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`,Fe={alphahash_fragment:Um,alphahash_pars_fragment:Nm,alphamap_fragment:Fm,alphamap_pars_fragment:Om,alphatest_fragment:Bm,alphatest_pars_fragment:km,aomap_fragment:zm,aomap_pars_fragment:Hm,batching_pars_vertex:Gm,batching_vertex:Vm,begin_vertex:Wm,beginnormal_vertex:$m,bsdfs:Xm,iridescence_fragment:qm,bumpmap_pars_fragment:Ym,clipping_planes_fragment:jm,clipping_planes_pars_fragment:Km,clipping_planes_pars_vertex:Zm,clipping_planes_vertex:Jm,color_fragment:Qm,color_pars_fragment:eg,color_pars_vertex:tg,color_vertex:ng,common:ig,cube_uv_reflection_fragment:rg,defaultnormal_vertex:ag,displacementmap_pars_vertex:sg,displacementmap_vertex:og,emissivemap_fragment:lg,emissivemap_pars_fragment:cg,colorspace_fragment:ug,colorspace_pars_fragment:dg,envmap_fragment:hg,envmap_common_pars_fragment:fg,envmap_pars_fragment:pg,envmap_pars_vertex:mg,envmap_physical_pars_fragment:Ag,envmap_vertex:gg,fog_vertex:vg,fog_pars_vertex:_g,fog_fragment:xg,fog_pars_fragment:Mg,gradientmap_pars_fragment:Sg,lightmap_pars_fragment:yg,lights_lambert_fragment:bg,lights_lambert_pars_fragment:Eg,lights_pars_begin:Tg,lights_toon_fragment:wg,lights_toon_pars_fragment:Rg,lights_phong_fragment:Cg,lights_phong_pars_fragment:Pg,lights_physical_fragment:Dg,lights_physical_pars_fragment:Lg,lights_fragment_begin:Ig,lights_fragment_maps:Ug,lights_fragment_end:Ng,logdepthbuf_fragment:Fg,logdepthbuf_pars_fragment:Og,logdepthbuf_pars_vertex:Bg,logdepthbuf_vertex:kg,map_fragment:zg,map_pars_fragment:Hg,map_particle_fragment:Gg,map_particle_pars_fragment:Vg,metalnessmap_fragment:Wg,metalnessmap_pars_fragment:$g,morphinstance_vertex:Xg,morphcolor_vertex:qg,morphnormal_vertex:Yg,morphtarget_pars_vertex:jg,morphtarget_vertex:Kg,normal_fragment_begin:Zg,normal_fragment_maps:Jg,normal_pars_fragment:Qg,normal_pars_vertex:ev,normal_vertex:tv,normalmap_pars_fragment:nv,clearcoat_normal_fragment_begin:iv,clearcoat_normal_fragment_maps:rv,clearcoat_pars_fragment:av,iridescence_pars_fragment:sv,opaque_fragment:ov,packing:lv,premultiplied_alpha_fragment:cv,project_vertex:uv,dithering_fragment:dv,dithering_pars_fragment:hv,roughnessmap_fragment:fv,roughnessmap_pars_fragment:pv,shadowmap_pars_fragment:mv,shadowmap_pars_vertex:gv,shadowmap_vertex:vv,shadowmask_pars_fragment:_v,skinbase_vertex:xv,skinning_pars_vertex:Mv,skinning_vertex:Sv,skinnormal_vertex:yv,specularmap_fragment:bv,specularmap_pars_fragment:Ev,tonemapping_fragment:Tv,tonemapping_pars_fragment:Av,transmission_fragment:wv,transmission_pars_fragment:Rv,uv_pars_fragment:Cv,uv_pars_vertex:Pv,uv_vertex:Dv,worldpos_vertex:Lv,background_vert:Iv,background_frag:Uv,backgroundCube_vert:Nv,backgroundCube_frag:Fv,cube_vert:Ov,cube_frag:Bv,depth_vert:kv,depth_frag:zv,distanceRGBA_vert:Hv,distanceRGBA_frag:Gv,equirect_vert:Vv,equirect_frag:Wv,linedashed_vert:$v,linedashed_frag:Xv,meshbasic_vert:qv,meshbasic_frag:Yv,meshlambert_vert:jv,meshlambert_frag:Kv,meshmatcap_vert:Zv,meshmatcap_frag:Jv,meshnormal_vert:Qv,meshnormal_frag:e_,meshphong_vert:t_,meshphong_frag:n_,meshphysical_vert:i_,meshphysical_frag:r_,meshtoon_vert:a_,meshtoon_frag:s_,points_vert:o_,points_frag:l_,shadow_vert:c_,shadow_frag:u_,sprite_vert:d_,sprite_frag:h_},se={common:{diffuse:{value:new Ze(16777215)},opacity:{value:1},map:{value:null},mapTransform:{value:new Ue},alphaMap:{value:null},alphaMapTransform:{value:new Ue},alphaTest:{value:0}},specularmap:{specularMap:{value:null},specularMapTransform:{value:new Ue}},envmap:{envMap:{value:null},envMapRotation:{value:new Ue},flipEnvMap:{value:-1},reflectivity:{value:1},ior:{value:1.5},refractionRatio:{value:.98}},aomap:{aoMap:{value:null},aoMapIntensity:{value:1},aoMapTransform:{value:new Ue}},lightmap:{lightMap:{value:null},lightMapIntensity:{value:1},lightMapTransform:{value:new Ue}},bumpmap:{bumpMap:{value:null},bumpMapTransform:{value:new Ue},bumpScale:{value:1}},normalmap:{normalMap:{value:null},normalMapTransform:{value:new Ue},normalScale:{value:new tt(1,1)}},displacementmap:{displacementMap:{value:null},displacementMapTransform:{value:new Ue},displacementScale:{value:1},displacementBias:{value:0}},emissivemap:{emissiveMap:{value:null},emissiveMapTransform:{value:new Ue}},metalnessmap:{metalnessMap:{value:null},metalnessMapTransform:{value:new Ue}},roughnessmap:{roughnessMap:{value:null},roughnessMapTransform:{value:new Ue}},gradientmap:{gradientMap:{value:null}},fog:{fogDensity:{value:25e-5},fogNear:{value:1},fogFar:{value:2e3},fogColor:{value:new Ze(16777215)}},lights:{ambientLightColor:{value:[]},lightProbe:{value:[]},directionalLights:{value:[],properties:{direction:{},color:{}}},directionalLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},directionalShadowMap:{value:[]},directionalShadowMatrix:{value:[]},spotLights:{value:[],properties:{color:{},position:{},direction:{},distance:{},coneCos:{},penumbraCos:{},decay:{}}},spotLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},spotLightMap:{value:[]},spotShadowMap:{value:[]},spotLightMatrix:{value:[]},pointLights:{value:[],properties:{color:{},position:{},decay:{},distance:{}}},pointLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{},shadowCameraNear:{},shadowCameraFar:{}}},pointShadowMap:{value:[]},pointShadowMatrix:{value:[]},hemisphereLights:{value:[],properties:{direction:{},skyColor:{},groundColor:{}}},rectAreaLights:{value:[],properties:{color:{},position:{},width:{},height:{}}},ltc_1:{value:null},ltc_2:{value:null}},points:{diffuse:{value:new Ze(16777215)},opacity:{value:1},size:{value:1},scale:{value:1},map:{value:null},alphaMap:{value:null},alphaMapTransform:{value:new Ue},alphaTest:{value:0},uvTransform:{value:new Ue}},sprite:{diffuse:{value:new Ze(16777215)},opacity:{value:1},center:{value:new tt(.5,.5)},rotation:{value:0},map:{value:null},mapTransform:{value:new Ue},alphaMap:{value:null},alphaMapTransform:{value:new Ue},alphaTest:{value:0}}},hn={basic:{uniforms:Rt([se.common,se.specularmap,se.envmap,se.aomap,se.lightmap,se.fog]),vertexShader:Fe.meshbasic_vert,fragmentShader:Fe.meshbasic_frag},lambert:{uniforms:Rt([se.common,se.specularmap,se.envmap,se.aomap,se.lightmap,se.emissivemap,se.bumpmap,se.normalmap,se.displacementmap,se.fog,se.lights,{emissive:{value:new Ze(0)}}]),vertexShader:Fe.meshlambert_vert,fragmentShader:Fe.meshlambert_frag},phong:{uniforms:Rt([se.common,se.specularmap,se.envmap,se.aomap,se.lightmap,se.emissivemap,se.bumpmap,se.normalmap,se.displacementmap,se.fog,se.lights,{emissive:{value:new Ze(0)},specular:{value:new Ze(1118481)},shininess:{value:30}}]),vertexShader:Fe.meshphong_vert,fragmentShader:Fe.meshphong_frag},standard:{uniforms:Rt([se.common,se.envmap,se.aomap,se.lightmap,se.emissivemap,se.bumpmap,se.normalmap,se.displacementmap,se.roughnessmap,se.metalnessmap,se.fog,se.lights,{emissive:{value:new Ze(0)},roughness:{value:1},metalness:{value:0},envMapIntensity:{value:1}}]),vertexShader:Fe.meshphysical_vert,fragmentShader:Fe.meshphysical_frag},toon:{uniforms:Rt([se.common,se.aomap,se.lightmap,se.emissivemap,se.bumpmap,se.normalmap,se.displacementmap,se.gradientmap,se.fog,se.lights,{emissive:{value:new Ze(0)}}]),vertexShader:Fe.meshtoon_vert,fragmentShader:Fe.meshtoon_frag},matcap:{uniforms:Rt([se.common,se.bumpmap,se.normalmap,se.displacementmap,se.fog,{matcap:{value:null}}]),vertexShader:Fe.meshmatcap_vert,fragmentShader:Fe.meshmatcap_frag},points:{uniforms:Rt([se.points,se.fog]),vertexShader:Fe.points_vert,fragmentShader:Fe.points_frag},dashed:{uniforms:Rt([se.common,se.fog,{scale:{value:1},dashSize:{value:1},totalSize:{value:2}}]),vertexShader:Fe.linedashed_vert,fragmentShader:Fe.linedashed_frag},depth:{uniforms:Rt([se.common,se.displacementmap]),vertexShader:Fe.depth_vert,fragmentShader:Fe.depth_frag},normal:{uniforms:Rt([se.common,se.bumpmap,se.normalmap,se.displacementmap,{opacity:{value:1}}]),vertexShader:Fe.meshnormal_vert,fragmentShader:Fe.meshnormal_frag},sprite:{uniforms:Rt([se.sprite,se.fog]),vertexShader:Fe.sprite_vert,fragmentShader:Fe.sprite_frag},background:{uniforms:{uvTransform:{value:new Ue},t2D:{value:null},backgroundIntensity:{value:1}},vertexShader:Fe.background_vert,fragmentShader:Fe.background_frag},backgroundCube:{uniforms:{envMap:{value:null},flipEnvMap:{value:-1},backgroundBlurriness:{value:0},backgroundIntensity:{value:1},backgroundRotation:{value:new Ue}},vertexShader:Fe.backgroundCube_vert,fragmentShader:Fe.backgroundCube_frag},cube:{uniforms:{tCube:{value:null},tFlip:{value:-1},opacity:{value:1}},vertexShader:Fe.cube_vert,fragmentShader:Fe.cube_frag},equirect:{uniforms:{tEquirect:{value:null}},vertexShader:Fe.equirect_vert,fragmentShader:Fe.equirect_frag},distanceRGBA:{uniforms:Rt([se.common,se.displacementmap,{referencePosition:{value:new k},nearDistance:{value:1},farDistance:{value:1e3}}]),vertexShader:Fe.distanceRGBA_vert,fragmentShader:Fe.distanceRGBA_frag},shadow:{uniforms:Rt([se.lights,se.fog,{color:{value:new Ze(0)},opacity:{value:1}}]),vertexShader:Fe.shadow_vert,fragmentShader:Fe.shadow_frag}};hn.physical={uniforms:Rt([hn.standard.uniforms,{clearcoat:{value:0},clearcoatMap:{value:null},clearcoatMapTransform:{value:new Ue},clearcoatNormalMap:{value:null},clearcoatNormalMapTransform:{value:new Ue},clearcoatNormalScale:{value:new tt(1,1)},clearcoatRoughness:{value:0},clearcoatRoughnessMap:{value:null},clearcoatRoughnessMapTransform:{value:new Ue},dispersion:{value:0},iridescence:{value:0},iridescenceMap:{value:null},iridescenceMapTransform:{value:new Ue},iridescenceIOR:{value:1.3},iridescenceThicknessMinimum:{value:100},iridescenceThicknessMaximum:{value:400},iridescenceThicknessMap:{value:null},iridescenceThicknessMapTransform:{value:new Ue},sheen:{value:0},sheenColor:{value:new Ze(0)},sheenColorMap:{value:null},sheenColorMapTransform:{value:new Ue},sheenRoughness:{value:1},sheenRoughnessMap:{value:null},sheenRoughnessMapTransform:{value:new Ue},transmission:{value:0},transmissionMap:{value:null},transmissionMapTransform:{value:new Ue},transmissionSamplerSize:{value:new tt},transmissionSamplerMap:{value:null},thickness:{value:0},thicknessMap:{value:null},thicknessMapTransform:{value:new Ue},attenuationDistance:{value:0},attenuationColor:{value:new Ze(0)},specularColor:{value:new Ze(1,1,1)},specularColorMap:{value:null},specularColorMapTransform:{value:new Ue},specularIntensity:{value:1},specularIntensityMap:{value:null},specularIntensityMapTransform:{value:new Ue},anisotropyVector:{value:new tt},anisotropyMap:{value:null},anisotropyMapTransform:{value:new Ue}}]),vertexShader:Fe.meshphysical_vert,fragmentShader:Fe.meshphysical_frag};const Yr={r:0,b:0,g:0},ni=new In,f_=new gt;function p_(n,e,t,i,r,a,o){const s=new Ze(0);let l=a===!0?0:1,c,u,f=null,h=0,p=null;function g(b){let T=b.isScene===!0?b.background:null;return T&&T.isTexture&&(T=(b.backgroundBlurriness>0?t:e).get(T)),T}function M(b){let T=!1;const v=g(b);v===null?d(s,l):v&&v.isColor&&(d(v,1),T=!0);const D=n.xr.getEnvironmentBlendMode();D==="additive"?i.buffers.color.setClear(0,0,0,1,o):D==="alpha-blend"&&i.buffers.color.setClear(0,0,0,0,o),(n.autoClear||T)&&(i.buffers.depth.setTest(!0),i.buffers.depth.setMask(!0),i.buffers.color.setMask(!0),n.clear(n.autoClearColor,n.autoClearDepth,n.autoClearStencil))}function m(b,T){const v=g(T);v&&(v.isCubeTexture||v.mapping===Ma)?(u===void 0&&(u=new Pn(new Er(1,1,1),new Kn({name:"BackgroundCubeMaterial",uniforms:Xi(hn.backgroundCube.uniforms),vertexShader:hn.backgroundCube.vertexShader,fragmentShader:hn.backgroundCube.fragmentShader,side:Ft,depthTest:!1,depthWrite:!1,fog:!1})),u.geometry.deleteAttribute("normal"),u.geometry.deleteAttribute("uv"),u.onBeforeRender=function(D,w,R){this.matrixWorld.copyPosition(R.matrixWorld)},Object.defineProperty(u.material,"envMap",{get:function(){return this.uniforms.envMap.value}}),r.update(u)),ni.copy(T.backgroundRotation),ni.x*=-1,ni.y*=-1,ni.z*=-1,v.isCubeTexture&&v.isRenderTargetTexture===!1&&(ni.y*=-1,ni.z*=-1),u.material.uniforms.envMap.value=v,u.material.uniforms.flipEnvMap.value=v.isCubeTexture&&v.isRenderTargetTexture===!1?-1:1,u.material.uniforms.backgroundBlurriness.value=T.backgroundBlurriness,u.material.uniforms.backgroundIntensity.value=T.backgroundIntensity,u.material.uniforms.backgroundRotation.value.setFromMatrix4(f_.makeRotationFromEuler(ni)),u.material.toneMapped=Xe.getTransfer(v.colorSpace)!==Je,(f!==v||h!==v.version||p!==n.toneMapping)&&(u.material.needsUpdate=!0,f=v,h=v.version,p=n.toneMapping),u.layers.enableAll(),b.unshift(u,u.geometry,u.material,0,0,null)):v&&v.isTexture&&(c===void 0&&(c=new Pn(new ba(2,2),new Kn({name:"BackgroundMaterial",uniforms:Xi(hn.background.uniforms),vertexShader:hn.background.vertexShader,fragmentShader:hn.background.fragmentShader,side:jn,depthTest:!1,depthWrite:!1,fog:!1})),c.geometry.deleteAttribute("normal"),Object.defineProperty(c.material,"map",{get:function(){return this.uniforms.t2D.value}}),r.update(c)),c.material.uniforms.t2D.value=v,c.material.uniforms.backgroundIntensity.value=T.backgroundIntensity,c.material.toneMapped=Xe.getTransfer(v.colorSpace)!==Je,v.matrixAutoUpdate===!0&&v.updateMatrix(),c.material.uniforms.uvTransform.value.copy(v.matrix),(f!==v||h!==v.version||p!==n.toneMapping)&&(c.material.needsUpdate=!0,f=v,h=v.version,p=n.toneMapping),c.layers.enableAll(),b.unshift(c,c.geometry,c.material,0,0,null))}function d(b,T){b.getRGB(Yr,Oc(n)),i.buffers.color.setClear(Yr.r,Yr.g,Yr.b,T,o)}return{getClearColor:function(){return s},setClearColor:function(b,T=1){s.set(b),l=T,d(s,l)},getClearAlpha:function(){return l},setClearAlpha:function(b){l=b,d(s,l)},render:M,addToRenderList:m}}function m_(n,e){const t=n.getParameter(n.MAX_VERTEX_ATTRIBS),i={},r=h(null);let a=r,o=!1;function s(y,C,q,z,$){let J=!1;const V=f(z,q,C);a!==V&&(a=V,c(a.object)),J=p(y,z,q,$),J&&g(y,z,q,$),$!==null&&e.update($,n.ELEMENT_ARRAY_BUFFER),(J||o)&&(o=!1,v(y,C,q,z),$!==null&&n.bindBuffer(n.ELEMENT_ARRAY_BUFFER,e.get($).buffer))}function l(){return n.createVertexArray()}function c(y){return n.bindVertexArray(y)}function u(y){return n.deleteVertexArray(y)}function f(y,C,q){const z=q.wireframe===!0;let $=i[y.id];$===void 0&&($={},i[y.id]=$);let J=$[C.id];J===void 0&&(J={},$[C.id]=J);let V=J[z];return V===void 0&&(V=h(l()),J[z]=V),V}function h(y){const C=[],q=[],z=[];for(let $=0;$<t;$++)C[$]=0,q[$]=0,z[$]=0;return{geometry:null,program:null,wireframe:!1,newAttributes:C,enabledAttributes:q,attributeDivisors:z,object:y,attributes:{},index:null}}function p(y,C,q,z){const $=a.attributes,J=C.attributes;let V=0;const ne=q.getAttributes();for(const G in ne)if(ne[G].location>=0){const pe=$[G];let Ee=J[G];if(Ee===void 0&&(G==="instanceMatrix"&&y.instanceMatrix&&(Ee=y.instanceMatrix),G==="instanceColor"&&y.instanceColor&&(Ee=y.instanceColor)),pe===void 0||pe.attribute!==Ee||Ee&&pe.data!==Ee.data)return!0;V++}return a.attributesNum!==V||a.index!==z}function g(y,C,q,z){const $={},J=C.attributes;let V=0;const ne=q.getAttributes();for(const G in ne)if(ne[G].location>=0){let pe=J[G];pe===void 0&&(G==="instanceMatrix"&&y.instanceMatrix&&(pe=y.instanceMatrix),G==="instanceColor"&&y.instanceColor&&(pe=y.instanceColor));const Ee={};Ee.attribute=pe,pe&&pe.data&&(Ee.data=pe.data),$[G]=Ee,V++}a.attributes=$,a.attributesNum=V,a.index=z}function M(){const y=a.newAttributes;for(let C=0,q=y.length;C<q;C++)y[C]=0}function m(y){d(y,0)}function d(y,C){const q=a.newAttributes,z=a.enabledAttributes,$=a.attributeDivisors;q[y]=1,z[y]===0&&(n.enableVertexAttribArray(y),z[y]=1),$[y]!==C&&(n.vertexAttribDivisor(y,C),$[y]=C)}function b(){const y=a.newAttributes,C=a.enabledAttributes;for(let q=0,z=C.length;q<z;q++)C[q]!==y[q]&&(n.disableVertexAttribArray(q),C[q]=0)}function T(y,C,q,z,$,J,V){V===!0?n.vertexAttribIPointer(y,C,q,$,J):n.vertexAttribPointer(y,C,q,z,$,J)}function v(y,C,q,z){M();const $=z.attributes,J=q.getAttributes(),V=C.defaultAttributeValues;for(const ne in J){const G=J[ne];if(G.location>=0){let le=$[ne];if(le===void 0&&(ne==="instanceMatrix"&&y.instanceMatrix&&(le=y.instanceMatrix),ne==="instanceColor"&&y.instanceColor&&(le=y.instanceColor)),le!==void 0){const pe=le.normalized,Ee=le.itemSize,Oe=e.get(le);if(Oe===void 0)continue;const et=Oe.buffer,X=Oe.type,ie=Oe.bytesPerElement,Se=X===n.INT||X===n.UNSIGNED_INT||le.gpuType===fo;if(le.isInterleavedBufferAttribute){const ce=le.data,Re=ce.stride,De=le.offset;if(ce.isInstancedInterleavedBuffer){for(let Be=0;Be<G.locationSize;Be++)d(G.location+Be,ce.meshPerAttribute);y.isInstancedMesh!==!0&&z._maxInstanceCount===void 0&&(z._maxInstanceCount=ce.meshPerAttribute*ce.count)}else for(let Be=0;Be<G.locationSize;Be++)m(G.location+Be);n.bindBuffer(n.ARRAY_BUFFER,et);for(let Be=0;Be<G.locationSize;Be++)T(G.location+Be,Ee/G.locationSize,X,pe,Re*ie,(De+Ee/G.locationSize*Be)*ie,Se)}else{if(le.isInstancedBufferAttribute){for(let ce=0;ce<G.locationSize;ce++)d(G.location+ce,le.meshPerAttribute);y.isInstancedMesh!==!0&&z._maxInstanceCount===void 0&&(z._maxInstanceCount=le.meshPerAttribute*le.count)}else for(let ce=0;ce<G.locationSize;ce++)m(G.location+ce);n.bindBuffer(n.ARRAY_BUFFER,et);for(let ce=0;ce<G.locationSize;ce++)T(G.location+ce,Ee/G.locationSize,X,pe,Ee*ie,Ee/G.locationSize*ce*ie,Se)}}else if(V!==void 0){const pe=V[ne];if(pe!==void 0)switch(pe.length){case 2:n.vertexAttrib2fv(G.location,pe);break;case 3:n.vertexAttrib3fv(G.location,pe);break;case 4:n.vertexAttrib4fv(G.location,pe);break;default:n.vertexAttrib1fv(G.location,pe)}}}}b()}function D(){L();for(const y in i){const C=i[y];for(const q in C){const z=C[q];for(const $ in z)u(z[$].object),delete z[$];delete C[q]}delete i[y]}}function w(y){if(i[y.id]===void 0)return;const C=i[y.id];for(const q in C){const z=C[q];for(const $ in z)u(z[$].object),delete z[$];delete C[q]}delete i[y.id]}function R(y){for(const C in i){const q=i[C];if(q[y.id]===void 0)continue;const z=q[y.id];for(const $ in z)u(z[$].object),delete z[$];delete q[y.id]}}function L(){E(),o=!0,a!==r&&(a=r,c(a.object))}function E(){r.geometry=null,r.program=null,r.wireframe=!1}return{setup:s,reset:L,resetDefaultState:E,dispose:D,releaseStatesOfGeometry:w,releaseStatesOfProgram:R,initAttributes:M,enableAttribute:m,disableUnusedAttributes:b}}function g_(n,e,t){let i;function r(c){i=c}function a(c,u){n.drawArrays(i,c,u),t.update(u,i,1)}function o(c,u,f){f!==0&&(n.drawArraysInstanced(i,c,u,f),t.update(u,i,f))}function s(c,u,f){if(f===0)return;e.get("WEBGL_multi_draw").multiDrawArraysWEBGL(i,c,0,u,0,f);let p=0;for(let g=0;g<f;g++)p+=u[g];t.update(p,i,1)}function l(c,u,f,h){if(f===0)return;const p=e.get("WEBGL_multi_draw");if(p===null)for(let g=0;g<c.length;g++)o(c[g],u[g],h[g]);else{p.multiDrawArraysInstancedWEBGL(i,c,0,u,0,h,0,f);let g=0;for(let M=0;M<f;M++)g+=u[M]*h[M];t.update(g,i,1)}}this.setMode=r,this.render=a,this.renderInstances=o,this.renderMultiDraw=s,this.renderMultiDrawInstances=l}function v_(n,e,t,i){let r;function a(){if(r!==void 0)return r;if(e.has("EXT_texture_filter_anisotropic")===!0){const R=e.get("EXT_texture_filter_anisotropic");r=n.getParameter(R.MAX_TEXTURE_MAX_ANISOTROPY_EXT)}else r=0;return r}function o(R){return!(R!==sn&&i.convert(R)!==n.getParameter(n.IMPLEMENTATION_COLOR_READ_FORMAT))}function s(R){const L=R===xr&&(e.has("EXT_color_buffer_half_float")||e.has("EXT_color_buffer_float"));return!(R!==Ln&&i.convert(R)!==n.getParameter(n.IMPLEMENTATION_COLOR_READ_TYPE)&&R!==Rn&&!L)}function l(R){if(R==="highp"){if(n.getShaderPrecisionFormat(n.VERTEX_SHADER,n.HIGH_FLOAT).precision>0&&n.getShaderPrecisionFormat(n.FRAGMENT_SHADER,n.HIGH_FLOAT).precision>0)return"highp";R="mediump"}return R==="mediump"&&n.getShaderPrecisionFormat(n.VERTEX_SHADER,n.MEDIUM_FLOAT).precision>0&&n.getShaderPrecisionFormat(n.FRAGMENT_SHADER,n.MEDIUM_FLOAT).precision>0?"mediump":"lowp"}let c=t.precision!==void 0?t.precision:"highp";const u=l(c);u!==c&&(console.warn("THREE.WebGLRenderer:",c,"not supported, using",u,"instead."),c=u);const f=t.logarithmicDepthBuffer===!0,h=t.reverseDepthBuffer===!0&&e.has("EXT_clip_control"),p=n.getParameter(n.MAX_TEXTURE_IMAGE_UNITS),g=n.getParameter(n.MAX_VERTEX_TEXTURE_IMAGE_UNITS),M=n.getParameter(n.MAX_TEXTURE_SIZE),m=n.getParameter(n.MAX_CUBE_MAP_TEXTURE_SIZE),d=n.getParameter(n.MAX_VERTEX_ATTRIBS),b=n.getParameter(n.MAX_VERTEX_UNIFORM_VECTORS),T=n.getParameter(n.MAX_VARYING_VECTORS),v=n.getParameter(n.MAX_FRAGMENT_UNIFORM_VECTORS),D=g>0,w=n.getParameter(n.MAX_SAMPLES);return{isWebGL2:!0,getMaxAnisotropy:a,getMaxPrecision:l,textureFormatReadable:o,textureTypeReadable:s,precision:c,logarithmicDepthBuffer:f,reverseDepthBuffer:h,maxTextures:p,maxVertexTextures:g,maxTextureSize:M,maxCubemapSize:m,maxAttributes:d,maxVertexUniforms:b,maxVaryings:T,maxFragmentUniforms:v,vertexTextures:D,maxSamples:w}}function __(n){const e=this;let t=null,i=0,r=!1,a=!1;const o=new ri,s=new Ue,l={value:null,needsUpdate:!1};this.uniform=l,this.numPlanes=0,this.numIntersection=0,this.init=function(f,h){const p=f.length!==0||h||i!==0||r;return r=h,i=f.length,p},this.beginShadows=function(){a=!0,u(null)},this.endShadows=function(){a=!1},this.setGlobalState=function(f,h){t=u(f,h,0)},this.setState=function(f,h,p){const g=f.clippingPlanes,M=f.clipIntersection,m=f.clipShadows,d=n.get(f);if(!r||g===null||g.length===0||a&&!m)a?u(null):c();else{const b=a?0:i,T=b*4;let v=d.clippingState||null;l.value=v,v=u(g,h,T,p);for(let D=0;D!==T;++D)v[D]=t[D];d.clippingState=v,this.numIntersection=M?this.numPlanes:0,this.numPlanes+=b}};function c(){l.value!==t&&(l.value=t,l.needsUpdate=i>0),e.numPlanes=i,e.numIntersection=0}function u(f,h,p,g){const M=f!==null?f.length:0;let m=null;if(M!==0){if(m=l.value,g!==!0||m===null){const d=p+M*4,b=h.matrixWorldInverse;s.getNormalMatrix(b),(m===null||m.length<d)&&(m=new Float32Array(d));for(let T=0,v=p;T!==M;++T,v+=4)o.copy(f[T]).applyMatrix4(b,s),o.normal.toArray(m,v),m[v+3]=o.constant}l.value=m,l.needsUpdate=!0}return e.numPlanes=M,e.numIntersection=0,m}}function x_(n){let e=new WeakMap;function t(o,s){return s===ws?o.mapping=Gi:s===Rs&&(o.mapping=Vi),o}function i(o){if(o&&o.isTexture){const s=o.mapping;if(s===ws||s===Rs)if(e.has(o)){const l=e.get(o).texture;return t(l,o.mapping)}else{const l=o.image;if(l&&l.height>0){const c=new Pm(l.height);return c.fromEquirectangularTexture(n,o),e.set(o,c),o.addEventListener("dispose",r),t(c.texture,o.mapping)}else return null}}return o}function r(o){const s=o.target;s.removeEventListener("dispose",r);const l=e.get(s);l!==void 0&&(e.delete(s),l.dispose())}function a(){e=new WeakMap}return{get:i,dispose:a}}class M_ extends Bc{constructor(e=-1,t=1,i=1,r=-1,a=.1,o=2e3){super(),this.isOrthographicCamera=!0,this.type="OrthographicCamera",this.zoom=1,this.view=null,this.left=e,this.right=t,this.top=i,this.bottom=r,this.near=a,this.far=o,this.updateProjectionMatrix()}copy(e,t){return super.copy(e,t),this.left=e.left,this.right=e.right,this.top=e.top,this.bottom=e.bottom,this.near=e.near,this.far=e.far,this.zoom=e.zoom,this.view=e.view===null?null:Object.assign({},e.view),this}setViewOffset(e,t,i,r,a,o){this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=t,this.view.offsetX=i,this.view.offsetY=r,this.view.width=a,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=(this.right-this.left)/(2*this.zoom),t=(this.top-this.bottom)/(2*this.zoom),i=(this.right+this.left)/2,r=(this.top+this.bottom)/2;let a=i-e,o=i+e,s=r+t,l=r-t;if(this.view!==null&&this.view.enabled){const c=(this.right-this.left)/this.view.fullWidth/this.zoom,u=(this.top-this.bottom)/this.view.fullHeight/this.zoom;a+=c*this.view.offsetX,o=a+c*this.view.width,s-=u*this.view.offsetY,l=s-u*this.view.height}this.projectionMatrix.makeOrthographic(a,o,s,l,this.near,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const t=super.toJSON(e);return t.object.zoom=this.zoom,t.object.left=this.left,t.object.right=this.right,t.object.top=this.top,t.object.bottom=this.bottom,t.object.near=this.near,t.object.far=this.far,this.view!==null&&(t.object.view=Object.assign({},this.view)),t}}const Oi=4,al=[.125,.215,.35,.446,.526,.582],li=20,Ja=new M_,sl=new Ze;let Qa=null,es=0,ts=0,ns=!1;const ai=(1+Math.sqrt(5))/2,Ii=1/ai,ol=[new k(-ai,Ii,0),new k(ai,Ii,0),new k(-Ii,0,ai),new k(Ii,0,ai),new k(0,ai,-Ii),new k(0,ai,Ii),new k(-1,1,-1),new k(1,1,-1),new k(-1,1,1),new k(1,1,1)];class ll{constructor(e){this._renderer=e,this._pingPongRenderTarget=null,this._lodMax=0,this._cubeSize=0,this._lodPlanes=[],this._sizeLods=[],this._sigmas=[],this._blurMaterial=null,this._cubemapMaterial=null,this._equirectMaterial=null,this._compileMaterial(this._blurMaterial)}fromScene(e,t=0,i=.1,r=100){Qa=this._renderer.getRenderTarget(),es=this._renderer.getActiveCubeFace(),ts=this._renderer.getActiveMipmapLevel(),ns=this._renderer.xr.enabled,this._renderer.xr.enabled=!1,this._setSize(256);const a=this._allocateTargets();return a.depthBuffer=!0,this._sceneToCubeUV(e,i,r,a),t>0&&this._blur(a,0,0,t),this._applyPMREM(a),this._cleanup(a),a}fromEquirectangular(e,t=null){return this._fromTexture(e,t)}fromCubemap(e,t=null){return this._fromTexture(e,t)}compileCubemapShader(){this._cubemapMaterial===null&&(this._cubemapMaterial=dl(),this._compileMaterial(this._cubemapMaterial))}compileEquirectangularShader(){this._equirectMaterial===null&&(this._equirectMaterial=ul(),this._compileMaterial(this._equirectMaterial))}dispose(){this._dispose(),this._cubemapMaterial!==null&&this._cubemapMaterial.dispose(),this._equirectMaterial!==null&&this._equirectMaterial.dispose()}_setSize(e){this._lodMax=Math.floor(Math.log2(e)),this._cubeSize=Math.pow(2,this._lodMax)}_dispose(){this._blurMaterial!==null&&this._blurMaterial.dispose(),this._pingPongRenderTarget!==null&&this._pingPongRenderTarget.dispose();for(let e=0;e<this._lodPlanes.length;e++)this._lodPlanes[e].dispose()}_cleanup(e){this._renderer.setRenderTarget(Qa,es,ts),this._renderer.xr.enabled=ns,e.scissorTest=!1,jr(e,0,0,e.width,e.height)}_fromTexture(e,t){e.mapping===Gi||e.mapping===Vi?this._setSize(e.image.length===0?16:e.image[0].width||e.image[0].image.width):this._setSize(e.image.width/4),Qa=this._renderer.getRenderTarget(),es=this._renderer.getActiveCubeFace(),ts=this._renderer.getActiveMipmapLevel(),ns=this._renderer.xr.enabled,this._renderer.xr.enabled=!1;const i=t||this._allocateTargets();return this._textureToCubeUV(e,i),this._applyPMREM(i),this._cleanup(i),i}_allocateTargets(){const e=3*Math.max(this._cubeSize,112),t=4*this._cubeSize,i={magFilter:mn,minFilter:mn,generateMipmaps:!1,type:xr,format:sn,colorSpace:ji,depthBuffer:!1},r=cl(e,t,i);if(this._pingPongRenderTarget===null||this._pingPongRenderTarget.width!==e||this._pingPongRenderTarget.height!==t){this._pingPongRenderTarget!==null&&this._dispose(),this._pingPongRenderTarget=cl(e,t,i);const{_lodMax:a}=this;({sizeLods:this._sizeLods,lodPlanes:this._lodPlanes,sigmas:this._sigmas}=S_(a)),this._blurMaterial=y_(a,e,t)}return r}_compileMaterial(e){const t=new Pn(this._lodPlanes[0],e);this._renderer.compile(t,Ja)}_sceneToCubeUV(e,t,i,r){const s=new Zt(90,1,t,i),l=[1,-1,1,1,1,1],c=[1,1,1,-1,-1,-1],u=this._renderer,f=u.autoClear,h=u.toneMapping;u.getClearColor(sl),u.toneMapping=qn,u.autoClear=!1;const p=new Uc({name:"PMREM.Background",side:Ft,depthWrite:!1,depthTest:!1}),g=new Pn(new Er,p);let M=!1;const m=e.background;m?m.isColor&&(p.color.copy(m),e.background=null,M=!0):(p.color.copy(sl),M=!0);for(let d=0;d<6;d++){const b=d%3;b===0?(s.up.set(0,l[d],0),s.lookAt(c[d],0,0)):b===1?(s.up.set(0,0,l[d]),s.lookAt(0,c[d],0)):(s.up.set(0,l[d],0),s.lookAt(0,0,c[d]));const T=this._cubeSize;jr(r,b*T,d>2?T:0,T,T),u.setRenderTarget(r),M&&u.render(g,s),u.render(e,s)}g.geometry.dispose(),g.material.dispose(),u.toneMapping=h,u.autoClear=f,e.background=m}_textureToCubeUV(e,t){const i=this._renderer,r=e.mapping===Gi||e.mapping===Vi;r?(this._cubemapMaterial===null&&(this._cubemapMaterial=dl()),this._cubemapMaterial.uniforms.flipEnvMap.value=e.isRenderTargetTexture===!1?-1:1):this._equirectMaterial===null&&(this._equirectMaterial=ul());const a=r?this._cubemapMaterial:this._equirectMaterial,o=new Pn(this._lodPlanes[0],a),s=a.uniforms;s.envMap.value=e;const l=this._cubeSize;jr(t,0,0,3*l,2*l),i.setRenderTarget(t),i.render(o,Ja)}_applyPMREM(e){const t=this._renderer,i=t.autoClear;t.autoClear=!1;const r=this._lodPlanes.length;for(let a=1;a<r;a++){const o=Math.sqrt(this._sigmas[a]*this._sigmas[a]-this._sigmas[a-1]*this._sigmas[a-1]),s=ol[(r-a-1)%ol.length];this._blur(e,a-1,a,o,s)}t.autoClear=i}_blur(e,t,i,r,a){const o=this._pingPongRenderTarget;this._halfBlur(e,o,t,i,r,"latitudinal",a),this._halfBlur(o,e,i,i,r,"longitudinal",a)}_halfBlur(e,t,i,r,a,o,s){const l=this._renderer,c=this._blurMaterial;o!=="latitudinal"&&o!=="longitudinal"&&console.error("blur direction must be either latitudinal or longitudinal!");const u=3,f=new Pn(this._lodPlanes[r],c),h=c.uniforms,p=this._sizeLods[i]-1,g=isFinite(a)?Math.PI/(2*p):2*Math.PI/(2*li-1),M=a/g,m=isFinite(a)?1+Math.floor(u*M):li;m>li&&console.warn(`sigmaRadians, ${a}, is too large and will clip, as it requested ${m} samples when the maximum is set to ${li}`);const d=[];let b=0;for(let R=0;R<li;++R){const L=R/M,E=Math.exp(-L*L/2);d.push(E),R===0?b+=E:R<m&&(b+=2*E)}for(let R=0;R<d.length;R++)d[R]=d[R]/b;h.envMap.value=e.texture,h.samples.value=m,h.weights.value=d,h.latitudinal.value=o==="latitudinal",s&&(h.poleAxis.value=s);const{_lodMax:T}=this;h.dTheta.value=g,h.mipInt.value=T-i;const v=this._sizeLods[r],D=3*v*(r>T-Oi?r-T+Oi:0),w=4*(this._cubeSize-v);jr(t,D,w,3*v,2*v),l.setRenderTarget(t),l.render(f,Ja)}}function S_(n){const e=[],t=[],i=[];let r=n;const a=n-Oi+1+al.length;for(let o=0;o<a;o++){const s=Math.pow(2,r);t.push(s);let l=1/s;o>n-Oi?l=al[o-n+Oi-1]:o===0&&(l=0),i.push(l);const c=1/(s-2),u=-c,f=1+c,h=[u,u,f,u,f,f,u,u,f,f,u,f],p=6,g=6,M=3,m=2,d=1,b=new Float32Array(M*g*p),T=new Float32Array(m*g*p),v=new Float32Array(d*g*p);for(let w=0;w<p;w++){const R=w%3*2/3-1,L=w>2?0:-1,E=[R,L,0,R+2/3,L,0,R+2/3,L+1,0,R,L,0,R+2/3,L+1,0,R,L+1,0];b.set(E,M*g*w),T.set(h,m*g*w);const y=[w,w,w,w,w,w];v.set(y,d*g*w)}const D=new Un;D.setAttribute("position",new ln(b,M)),D.setAttribute("uv",new ln(T,m)),D.setAttribute("faceIndex",new ln(v,d)),e.push(D),r>Oi&&r--}return{lodPlanes:e,sizeLods:t,sigmas:i}}function cl(n,e,t){const i=new fi(n,e,t);return i.texture.mapping=Ma,i.texture.name="PMREM.cubeUv",i.scissorTest=!0,i}function jr(n,e,t,i,r){n.viewport.set(e,t,i,r),n.scissor.set(e,t,i,r)}function y_(n,e,t){const i=new Float32Array(li),r=new k(0,1,0);return new Kn({name:"SphericalGaussianBlur",defines:{n:li,CUBEUV_TEXEL_WIDTH:1/e,CUBEUV_TEXEL_HEIGHT:1/t,CUBEUV_MAX_MIP:`${n}.0`},uniforms:{envMap:{value:null},samples:{value:1},weights:{value:i},latitudinal:{value:!1},dTheta:{value:0},mipInt:{value:0},poleAxis:{value:r}},vertexShader:xo(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			varying vec3 vOutputDirection;

			uniform sampler2D envMap;
			uniform int samples;
			uniform float weights[ n ];
			uniform bool latitudinal;
			uniform float dTheta;
			uniform float mipInt;
			uniform vec3 poleAxis;

			#define ENVMAP_TYPE_CUBE_UV
			#include <cube_uv_reflection_fragment>

			vec3 getSample( float theta, vec3 axis ) {

				float cosTheta = cos( theta );
				// Rodrigues' axis-angle rotation
				vec3 sampleDirection = vOutputDirection * cosTheta
					+ cross( axis, vOutputDirection ) * sin( theta )
					+ axis * dot( axis, vOutputDirection ) * ( 1.0 - cosTheta );

				return bilinearCubeUV( envMap, sampleDirection, mipInt );

			}

			void main() {

				vec3 axis = latitudinal ? poleAxis : cross( poleAxis, vOutputDirection );

				if ( all( equal( axis, vec3( 0.0 ) ) ) ) {

					axis = vec3( vOutputDirection.z, 0.0, - vOutputDirection.x );

				}

				axis = normalize( axis );

				gl_FragColor = vec4( 0.0, 0.0, 0.0, 1.0 );
				gl_FragColor.rgb += weights[ 0 ] * getSample( 0.0, axis );

				for ( int i = 1; i < n; i++ ) {

					if ( i >= samples ) {

						break;

					}

					float theta = dTheta * float( i );
					gl_FragColor.rgb += weights[ i ] * getSample( -1.0 * theta, axis );
					gl_FragColor.rgb += weights[ i ] * getSample( theta, axis );

				}

			}
		`,blending:Xn,depthTest:!1,depthWrite:!1})}function ul(){return new Kn({name:"EquirectangularToCubeUV",uniforms:{envMap:{value:null}},vertexShader:xo(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			varying vec3 vOutputDirection;

			uniform sampler2D envMap;

			#include <common>

			void main() {

				vec3 outputDirection = normalize( vOutputDirection );
				vec2 uv = equirectUv( outputDirection );

				gl_FragColor = vec4( texture2D ( envMap, uv ).rgb, 1.0 );

			}
		`,blending:Xn,depthTest:!1,depthWrite:!1})}function dl(){return new Kn({name:"CubemapToCubeUV",uniforms:{envMap:{value:null},flipEnvMap:{value:-1}},vertexShader:xo(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			uniform float flipEnvMap;

			varying vec3 vOutputDirection;

			uniform samplerCube envMap;

			void main() {

				gl_FragColor = textureCube( envMap, vec3( flipEnvMap * vOutputDirection.x, vOutputDirection.yz ) );

			}
		`,blending:Xn,depthTest:!1,depthWrite:!1})}function xo(){return`

		precision mediump float;
		precision mediump int;

		attribute float faceIndex;

		varying vec3 vOutputDirection;

		// RH coordinate system; PMREM face-indexing convention
		vec3 getDirection( vec2 uv, float face ) {

			uv = 2.0 * uv - 1.0;

			vec3 direction = vec3( uv, 1.0 );

			if ( face == 0.0 ) {

				direction = direction.zyx; // ( 1, v, u ) pos x

			} else if ( face == 1.0 ) {

				direction = direction.xzy;
				direction.xz *= -1.0; // ( -u, 1, -v ) pos y

			} else if ( face == 2.0 ) {

				direction.x *= -1.0; // ( -u, v, 1 ) pos z

			} else if ( face == 3.0 ) {

				direction = direction.zyx;
				direction.xz *= -1.0; // ( -1, v, -u ) neg x

			} else if ( face == 4.0 ) {

				direction = direction.xzy;
				direction.xy *= -1.0; // ( -u, -1, v ) neg y

			} else if ( face == 5.0 ) {

				direction.z *= -1.0; // ( u, v, -1 ) neg z

			}

			return direction;

		}

		void main() {

			vOutputDirection = getDirection( uv, faceIndex );
			gl_Position = vec4( position, 1.0 );

		}
	`}function b_(n){let e=new WeakMap,t=null;function i(s){if(s&&s.isTexture){const l=s.mapping,c=l===ws||l===Rs,u=l===Gi||l===Vi;if(c||u){let f=e.get(s);const h=f!==void 0?f.texture.pmremVersion:0;if(s.isRenderTargetTexture&&s.pmremVersion!==h)return t===null&&(t=new ll(n)),f=c?t.fromEquirectangular(s,f):t.fromCubemap(s,f),f.texture.pmremVersion=s.pmremVersion,e.set(s,f),f.texture;if(f!==void 0)return f.texture;{const p=s.image;return c&&p&&p.height>0||u&&p&&r(p)?(t===null&&(t=new ll(n)),f=c?t.fromEquirectangular(s):t.fromCubemap(s),f.texture.pmremVersion=s.pmremVersion,e.set(s,f),s.addEventListener("dispose",a),f.texture):null}}}return s}function r(s){let l=0;const c=6;for(let u=0;u<c;u++)s[u]!==void 0&&l++;return l===c}function a(s){const l=s.target;l.removeEventListener("dispose",a);const c=e.get(l);c!==void 0&&(e.delete(l),c.dispose())}function o(){e=new WeakMap,t!==null&&(t.dispose(),t=null)}return{get:i,dispose:o}}function E_(n){const e={};function t(i){if(e[i]!==void 0)return e[i];let r;switch(i){case"WEBGL_depth_texture":r=n.getExtension("WEBGL_depth_texture")||n.getExtension("MOZ_WEBGL_depth_texture")||n.getExtension("WEBKIT_WEBGL_depth_texture");break;case"EXT_texture_filter_anisotropic":r=n.getExtension("EXT_texture_filter_anisotropic")||n.getExtension("MOZ_EXT_texture_filter_anisotropic")||n.getExtension("WEBKIT_EXT_texture_filter_anisotropic");break;case"WEBGL_compressed_texture_s3tc":r=n.getExtension("WEBGL_compressed_texture_s3tc")||n.getExtension("MOZ_WEBGL_compressed_texture_s3tc")||n.getExtension("WEBKIT_WEBGL_compressed_texture_s3tc");break;case"WEBGL_compressed_texture_pvrtc":r=n.getExtension("WEBGL_compressed_texture_pvrtc")||n.getExtension("WEBKIT_WEBGL_compressed_texture_pvrtc");break;default:r=n.getExtension(i)}return e[i]=r,r}return{has:function(i){return t(i)!==null},init:function(){t("EXT_color_buffer_float"),t("WEBGL_clip_cull_distance"),t("OES_texture_float_linear"),t("EXT_color_buffer_half_float"),t("WEBGL_multisampled_render_to_texture"),t("WEBGL_render_shared_exponent")},get:function(i){const r=t(i);return r===null&&hr("THREE.WebGLRenderer: "+i+" extension not supported."),r}}}function T_(n,e,t,i){const r={},a=new WeakMap;function o(f){const h=f.target;h.index!==null&&e.remove(h.index);for(const g in h.attributes)e.remove(h.attributes[g]);for(const g in h.morphAttributes){const M=h.morphAttributes[g];for(let m=0,d=M.length;m<d;m++)e.remove(M[m])}h.removeEventListener("dispose",o),delete r[h.id];const p=a.get(h);p&&(e.remove(p),a.delete(h)),i.releaseStatesOfGeometry(h),h.isInstancedBufferGeometry===!0&&delete h._maxInstanceCount,t.memory.geometries--}function s(f,h){return r[h.id]===!0||(h.addEventListener("dispose",o),r[h.id]=!0,t.memory.geometries++),h}function l(f){const h=f.attributes;for(const g in h)e.update(h[g],n.ARRAY_BUFFER);const p=f.morphAttributes;for(const g in p){const M=p[g];for(let m=0,d=M.length;m<d;m++)e.update(M[m],n.ARRAY_BUFFER)}}function c(f){const h=[],p=f.index,g=f.attributes.position;let M=0;if(p!==null){const b=p.array;M=p.version;for(let T=0,v=b.length;T<v;T+=3){const D=b[T+0],w=b[T+1],R=b[T+2];h.push(D,w,w,R,R,D)}}else if(g!==void 0){const b=g.array;M=g.version;for(let T=0,v=b.length/3-1;T<v;T+=3){const D=T+0,w=T+1,R=T+2;h.push(D,w,w,R,R,D)}}else return;const m=new(Rc(h)?Fc:Nc)(h,1);m.version=M;const d=a.get(f);d&&e.remove(d),a.set(f,m)}function u(f){const h=a.get(f);if(h){const p=f.index;p!==null&&h.version<p.version&&c(f)}else c(f);return a.get(f)}return{get:s,update:l,getWireframeAttribute:u}}function A_(n,e,t){let i;function r(h){i=h}let a,o;function s(h){a=h.type,o=h.bytesPerElement}function l(h,p){n.drawElements(i,p,a,h*o),t.update(p,i,1)}function c(h,p,g){g!==0&&(n.drawElementsInstanced(i,p,a,h*o,g),t.update(p,i,g))}function u(h,p,g){if(g===0)return;e.get("WEBGL_multi_draw").multiDrawElementsWEBGL(i,p,0,a,h,0,g);let m=0;for(let d=0;d<g;d++)m+=p[d];t.update(m,i,1)}function f(h,p,g,M){if(g===0)return;const m=e.get("WEBGL_multi_draw");if(m===null)for(let d=0;d<h.length;d++)c(h[d]/o,p[d],M[d]);else{m.multiDrawElementsInstancedWEBGL(i,p,0,a,h,0,M,0,g);let d=0;for(let b=0;b<g;b++)d+=p[b]*M[b];t.update(d,i,1)}}this.setMode=r,this.setIndex=s,this.render=l,this.renderInstances=c,this.renderMultiDraw=u,this.renderMultiDrawInstances=f}function w_(n){const e={geometries:0,textures:0},t={frame:0,calls:0,triangles:0,points:0,lines:0};function i(a,o,s){switch(t.calls++,o){case n.TRIANGLES:t.triangles+=s*(a/3);break;case n.LINES:t.lines+=s*(a/2);break;case n.LINE_STRIP:t.lines+=s*(a-1);break;case n.LINE_LOOP:t.lines+=s*a;break;case n.POINTS:t.points+=s*a;break;default:console.error("THREE.WebGLInfo: Unknown draw mode:",o);break}}function r(){t.calls=0,t.triangles=0,t.points=0,t.lines=0}return{memory:e,render:t,programs:null,autoReset:!0,reset:r,update:i}}function R_(n,e,t){const i=new WeakMap,r=new mt;function a(o,s,l){const c=o.morphTargetInfluences,u=s.morphAttributes.position||s.morphAttributes.normal||s.morphAttributes.color,f=u!==void 0?u.length:0;let h=i.get(s);if(h===void 0||h.count!==f){let E=function(){R.dispose(),i.delete(s),s.removeEventListener("dispose",E)};h!==void 0&&h.texture.dispose();const p=s.morphAttributes.position!==void 0,g=s.morphAttributes.normal!==void 0,M=s.morphAttributes.color!==void 0,m=s.morphAttributes.position||[],d=s.morphAttributes.normal||[],b=s.morphAttributes.color||[];let T=0;p===!0&&(T=1),g===!0&&(T=2),M===!0&&(T=3);let v=s.attributes.position.count*T,D=1;v>e.maxTextureSize&&(D=Math.ceil(v/e.maxTextureSize),v=e.maxTextureSize);const w=new Float32Array(v*D*4*f),R=new Pc(w,v,D,f);R.type=Rn,R.needsUpdate=!0;const L=T*4;for(let y=0;y<f;y++){const C=m[y],q=d[y],z=b[y],$=v*D*4*y;for(let J=0;J<C.count;J++){const V=J*L;p===!0&&(r.fromBufferAttribute(C,J),w[$+V+0]=r.x,w[$+V+1]=r.y,w[$+V+2]=r.z,w[$+V+3]=0),g===!0&&(r.fromBufferAttribute(q,J),w[$+V+4]=r.x,w[$+V+5]=r.y,w[$+V+6]=r.z,w[$+V+7]=0),M===!0&&(r.fromBufferAttribute(z,J),w[$+V+8]=r.x,w[$+V+9]=r.y,w[$+V+10]=r.z,w[$+V+11]=z.itemSize===4?r.w:1)}}h={count:f,texture:R,size:new tt(v,D)},i.set(s,h),s.addEventListener("dispose",E)}if(o.isInstancedMesh===!0&&o.morphTexture!==null)l.getUniforms().setValue(n,"morphTexture",o.morphTexture,t);else{let p=0;for(let M=0;M<c.length;M++)p+=c[M];const g=s.morphTargetsRelative?1:1-p;l.getUniforms().setValue(n,"morphTargetBaseInfluence",g),l.getUniforms().setValue(n,"morphTargetInfluences",c)}l.getUniforms().setValue(n,"morphTargetsTexture",h.texture,t),l.getUniforms().setValue(n,"morphTargetsTextureSize",h.size)}return{update:a}}function C_(n,e,t,i){let r=new WeakMap;function a(l){const c=i.render.frame,u=l.geometry,f=e.get(l,u);if(r.get(f)!==c&&(e.update(f),r.set(f,c)),l.isInstancedMesh&&(l.hasEventListener("dispose",s)===!1&&l.addEventListener("dispose",s),r.get(l)!==c&&(t.update(l.instanceMatrix,n.ARRAY_BUFFER),l.instanceColor!==null&&t.update(l.instanceColor,n.ARRAY_BUFFER),r.set(l,c))),l.isSkinnedMesh){const h=l.skeleton;r.get(h)!==c&&(h.update(),r.set(h,c))}return f}function o(){r=new WeakMap}function s(l){const c=l.target;c.removeEventListener("dispose",s),t.remove(c.instanceMatrix),c.instanceColor!==null&&t.remove(c.instanceColor)}return{update:a,dispose:o}}class Gc extends Ot{constructor(e,t,i,r,a,o,s,l,c,u=ki){if(u!==ki&&u!==$i)throw new Error("DepthTexture format must be either THREE.DepthFormat or THREE.DepthStencilFormat");i===void 0&&u===ki&&(i=hi),i===void 0&&u===$i&&(i=Wi),super(null,r,a,o,s,l,u,i,c),this.isDepthTexture=!0,this.image={width:e,height:t},this.magFilter=s!==void 0?s:on,this.minFilter=l!==void 0?l:on,this.flipY=!1,this.generateMipmaps=!1,this.compareFunction=null}copy(e){return super.copy(e),this.compareFunction=e.compareFunction,this}toJSON(e){const t=super.toJSON(e);return this.compareFunction!==null&&(t.compareFunction=this.compareFunction),t}}const Vc=new Ot,hl=new Gc(1,1),Wc=new Pc,$c=new pm,Xc=new kc,fl=[],pl=[],ml=new Float32Array(16),gl=new Float32Array(9),vl=new Float32Array(4);function Zi(n,e,t){const i=n[0];if(i<=0||i>0)return n;const r=e*t;let a=fl[r];if(a===void 0&&(a=new Float32Array(r),fl[r]=a),e!==0){i.toArray(a,0);for(let o=1,s=0;o!==e;++o)s+=t,n[o].toArray(a,s)}return a}function Mt(n,e){if(n.length!==e.length)return!1;for(let t=0,i=n.length;t<i;t++)if(n[t]!==e[t])return!1;return!0}function St(n,e){for(let t=0,i=e.length;t<i;t++)n[t]=e[t]}function Ea(n,e){let t=pl[e];t===void 0&&(t=new Int32Array(e),pl[e]=t);for(let i=0;i!==e;++i)t[i]=n.allocateTextureUnit();return t}function P_(n,e){const t=this.cache;t[0]!==e&&(n.uniform1f(this.addr,e),t[0]=e)}function D_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y)&&(n.uniform2f(this.addr,e.x,e.y),t[0]=e.x,t[1]=e.y);else{if(Mt(t,e))return;n.uniform2fv(this.addr,e),St(t,e)}}function L_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y||t[2]!==e.z)&&(n.uniform3f(this.addr,e.x,e.y,e.z),t[0]=e.x,t[1]=e.y,t[2]=e.z);else if(e.r!==void 0)(t[0]!==e.r||t[1]!==e.g||t[2]!==e.b)&&(n.uniform3f(this.addr,e.r,e.g,e.b),t[0]=e.r,t[1]=e.g,t[2]=e.b);else{if(Mt(t,e))return;n.uniform3fv(this.addr,e),St(t,e)}}function I_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y||t[2]!==e.z||t[3]!==e.w)&&(n.uniform4f(this.addr,e.x,e.y,e.z,e.w),t[0]=e.x,t[1]=e.y,t[2]=e.z,t[3]=e.w);else{if(Mt(t,e))return;n.uniform4fv(this.addr,e),St(t,e)}}function U_(n,e){const t=this.cache,i=e.elements;if(i===void 0){if(Mt(t,e))return;n.uniformMatrix2fv(this.addr,!1,e),St(t,e)}else{if(Mt(t,i))return;vl.set(i),n.uniformMatrix2fv(this.addr,!1,vl),St(t,i)}}function N_(n,e){const t=this.cache,i=e.elements;if(i===void 0){if(Mt(t,e))return;n.uniformMatrix3fv(this.addr,!1,e),St(t,e)}else{if(Mt(t,i))return;gl.set(i),n.uniformMatrix3fv(this.addr,!1,gl),St(t,i)}}function F_(n,e){const t=this.cache,i=e.elements;if(i===void 0){if(Mt(t,e))return;n.uniformMatrix4fv(this.addr,!1,e),St(t,e)}else{if(Mt(t,i))return;ml.set(i),n.uniformMatrix4fv(this.addr,!1,ml),St(t,i)}}function O_(n,e){const t=this.cache;t[0]!==e&&(n.uniform1i(this.addr,e),t[0]=e)}function B_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y)&&(n.uniform2i(this.addr,e.x,e.y),t[0]=e.x,t[1]=e.y);else{if(Mt(t,e))return;n.uniform2iv(this.addr,e),St(t,e)}}function k_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y||t[2]!==e.z)&&(n.uniform3i(this.addr,e.x,e.y,e.z),t[0]=e.x,t[1]=e.y,t[2]=e.z);else{if(Mt(t,e))return;n.uniform3iv(this.addr,e),St(t,e)}}function z_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y||t[2]!==e.z||t[3]!==e.w)&&(n.uniform4i(this.addr,e.x,e.y,e.z,e.w),t[0]=e.x,t[1]=e.y,t[2]=e.z,t[3]=e.w);else{if(Mt(t,e))return;n.uniform4iv(this.addr,e),St(t,e)}}function H_(n,e){const t=this.cache;t[0]!==e&&(n.uniform1ui(this.addr,e),t[0]=e)}function G_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y)&&(n.uniform2ui(this.addr,e.x,e.y),t[0]=e.x,t[1]=e.y);else{if(Mt(t,e))return;n.uniform2uiv(this.addr,e),St(t,e)}}function V_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y||t[2]!==e.z)&&(n.uniform3ui(this.addr,e.x,e.y,e.z),t[0]=e.x,t[1]=e.y,t[2]=e.z);else{if(Mt(t,e))return;n.uniform3uiv(this.addr,e),St(t,e)}}function W_(n,e){const t=this.cache;if(e.x!==void 0)(t[0]!==e.x||t[1]!==e.y||t[2]!==e.z||t[3]!==e.w)&&(n.uniform4ui(this.addr,e.x,e.y,e.z,e.w),t[0]=e.x,t[1]=e.y,t[2]=e.z,t[3]=e.w);else{if(Mt(t,e))return;n.uniform4uiv(this.addr,e),St(t,e)}}function $_(n,e,t){const i=this.cache,r=t.allocateTextureUnit();i[0]!==r&&(n.uniform1i(this.addr,r),i[0]=r);let a;this.type===n.SAMPLER_2D_SHADOW?(hl.compareFunction=wc,a=hl):a=Vc,t.setTexture2D(e||a,r)}function X_(n,e,t){const i=this.cache,r=t.allocateTextureUnit();i[0]!==r&&(n.uniform1i(this.addr,r),i[0]=r),t.setTexture3D(e||$c,r)}function q_(n,e,t){const i=this.cache,r=t.allocateTextureUnit();i[0]!==r&&(n.uniform1i(this.addr,r),i[0]=r),t.setTextureCube(e||Xc,r)}function Y_(n,e,t){const i=this.cache,r=t.allocateTextureUnit();i[0]!==r&&(n.uniform1i(this.addr,r),i[0]=r),t.setTexture2DArray(e||Wc,r)}function j_(n){switch(n){case 5126:return P_;case 35664:return D_;case 35665:return L_;case 35666:return I_;case 35674:return U_;case 35675:return N_;case 35676:return F_;case 5124:case 35670:return O_;case 35667:case 35671:return B_;case 35668:case 35672:return k_;case 35669:case 35673:return z_;case 5125:return H_;case 36294:return G_;case 36295:return V_;case 36296:return W_;case 35678:case 36198:case 36298:case 36306:case 35682:return $_;case 35679:case 36299:case 36307:return X_;case 35680:case 36300:case 36308:case 36293:return q_;case 36289:case 36303:case 36311:case 36292:return Y_}}function K_(n,e){n.uniform1fv(this.addr,e)}function Z_(n,e){const t=Zi(e,this.size,2);n.uniform2fv(this.addr,t)}function J_(n,e){const t=Zi(e,this.size,3);n.uniform3fv(this.addr,t)}function Q_(n,e){const t=Zi(e,this.size,4);n.uniform4fv(this.addr,t)}function e0(n,e){const t=Zi(e,this.size,4);n.uniformMatrix2fv(this.addr,!1,t)}function t0(n,e){const t=Zi(e,this.size,9);n.uniformMatrix3fv(this.addr,!1,t)}function n0(n,e){const t=Zi(e,this.size,16);n.uniformMatrix4fv(this.addr,!1,t)}function i0(n,e){n.uniform1iv(this.addr,e)}function r0(n,e){n.uniform2iv(this.addr,e)}function a0(n,e){n.uniform3iv(this.addr,e)}function s0(n,e){n.uniform4iv(this.addr,e)}function o0(n,e){n.uniform1uiv(this.addr,e)}function l0(n,e){n.uniform2uiv(this.addr,e)}function c0(n,e){n.uniform3uiv(this.addr,e)}function u0(n,e){n.uniform4uiv(this.addr,e)}function d0(n,e,t){const i=this.cache,r=e.length,a=Ea(t,r);Mt(i,a)||(n.uniform1iv(this.addr,a),St(i,a));for(let o=0;o!==r;++o)t.setTexture2D(e[o]||Vc,a[o])}function h0(n,e,t){const i=this.cache,r=e.length,a=Ea(t,r);Mt(i,a)||(n.uniform1iv(this.addr,a),St(i,a));for(let o=0;o!==r;++o)t.setTexture3D(e[o]||$c,a[o])}function f0(n,e,t){const i=this.cache,r=e.length,a=Ea(t,r);Mt(i,a)||(n.uniform1iv(this.addr,a),St(i,a));for(let o=0;o!==r;++o)t.setTextureCube(e[o]||Xc,a[o])}function p0(n,e,t){const i=this.cache,r=e.length,a=Ea(t,r);Mt(i,a)||(n.uniform1iv(this.addr,a),St(i,a));for(let o=0;o!==r;++o)t.setTexture2DArray(e[o]||Wc,a[o])}function m0(n){switch(n){case 5126:return K_;case 35664:return Z_;case 35665:return J_;case 35666:return Q_;case 35674:return e0;case 35675:return t0;case 35676:return n0;case 5124:case 35670:return i0;case 35667:case 35671:return r0;case 35668:case 35672:return a0;case 35669:case 35673:return s0;case 5125:return o0;case 36294:return l0;case 36295:return c0;case 36296:return u0;case 35678:case 36198:case 36298:case 36306:case 35682:return d0;case 35679:case 36299:case 36307:return h0;case 35680:case 36300:case 36308:case 36293:return f0;case 36289:case 36303:case 36311:case 36292:return p0}}class g0{constructor(e,t,i){this.id=e,this.addr=i,this.cache=[],this.type=t.type,this.setValue=j_(t.type)}}class v0{constructor(e,t,i){this.id=e,this.addr=i,this.cache=[],this.type=t.type,this.size=t.size,this.setValue=m0(t.type)}}class _0{constructor(e){this.id=e,this.seq=[],this.map={}}setValue(e,t,i){const r=this.seq;for(let a=0,o=r.length;a!==o;++a){const s=r[a];s.setValue(e,t[s.id],i)}}}const is=/(\w+)(\])?(\[|\.)?/g;function _l(n,e){n.seq.push(e),n.map[e.id]=e}function x0(n,e,t){const i=n.name,r=i.length;for(is.lastIndex=0;;){const a=is.exec(i),o=is.lastIndex;let s=a[1];const l=a[2]==="]",c=a[3];if(l&&(s=s|0),c===void 0||c==="["&&o+2===r){_l(t,c===void 0?new g0(s,n,e):new v0(s,n,e));break}else{let f=t.map[s];f===void 0&&(f=new _0(s),_l(t,f)),t=f}}}class oa{constructor(e,t){this.seq=[],this.map={};const i=e.getProgramParameter(t,e.ACTIVE_UNIFORMS);for(let r=0;r<i;++r){const a=e.getActiveUniform(t,r),o=e.getUniformLocation(t,a.name);x0(a,o,this)}}setValue(e,t,i,r){const a=this.map[t];a!==void 0&&a.setValue(e,i,r)}setOptional(e,t,i){const r=t[i];r!==void 0&&this.setValue(e,i,r)}static upload(e,t,i,r){for(let a=0,o=t.length;a!==o;++a){const s=t[a],l=i[s.id];l.needsUpdate!==!1&&s.setValue(e,l.value,r)}}static seqWithValue(e,t){const i=[];for(let r=0,a=e.length;r!==a;++r){const o=e[r];o.id in t&&i.push(o)}return i}}function xl(n,e,t){const i=n.createShader(e);return n.shaderSource(i,t),n.compileShader(i),i}const M0=37297;let S0=0;function y0(n,e){const t=n.split(`
`),i=[],r=Math.max(e-6,0),a=Math.min(e+6,t.length);for(let o=r;o<a;o++){const s=o+1;i.push(`${s===e?">":" "} ${s}: ${t[o]}`)}return i.join(`
`)}const Ml=new Ue;function b0(n){Xe._getMatrix(Ml,Xe.workingColorSpace,n);const e=`mat3( ${Ml.elements.map(t=>t.toFixed(4))} )`;switch(Xe.getTransfer(n)){case Sa:return[e,"LinearTransferOETF"];case Je:return[e,"sRGBTransferOETF"];default:return console.warn("THREE.WebGLProgram: Unsupported color space: ",n),[e,"LinearTransferOETF"]}}function Sl(n,e,t){const i=n.getShaderParameter(e,n.COMPILE_STATUS),r=n.getShaderInfoLog(e).trim();if(i&&r==="")return"";const a=/ERROR: 0:(\d+)/.exec(r);if(a){const o=parseInt(a[1]);return t.toUpperCase()+`

`+r+`

`+y0(n.getShaderSource(e),o)}else return r}function E0(n,e){const t=b0(e);return[`vec4 ${n}( vec4 value ) {`,`	return ${t[1]}( vec4( value.rgb * ${t[0]}, value.a ) );`,"}"].join(`
`)}function T0(n,e){let t;switch(e){case zp:t="Linear";break;case Hp:t="Reinhard";break;case Gp:t="Cineon";break;case Vp:t="ACESFilmic";break;case $p:t="AgX";break;case Xp:t="Neutral";break;case Wp:t="Custom";break;default:console.warn("THREE.WebGLProgram: Unsupported toneMapping:",e),t="Linear"}return"vec3 "+n+"( vec3 color ) { return "+t+"ToneMapping( color ); }"}const Kr=new k;function A0(){Xe.getLuminanceCoefficients(Kr);const n=Kr.x.toFixed(4),e=Kr.y.toFixed(4),t=Kr.z.toFixed(4);return["float luminance( const in vec3 rgb ) {",`	const vec3 weights = vec3( ${n}, ${e}, ${t} );`,"	return dot( weights, rgb );","}"].join(`
`)}function w0(n){return[n.extensionClipCullDistance?"#extension GL_ANGLE_clip_cull_distance : require":"",n.extensionMultiDraw?"#extension GL_ANGLE_multi_draw : require":""].filter(fr).join(`
`)}function R0(n){const e=[];for(const t in n){const i=n[t];i!==!1&&e.push("#define "+t+" "+i)}return e.join(`
`)}function C0(n,e){const t={},i=n.getProgramParameter(e,n.ACTIVE_ATTRIBUTES);for(let r=0;r<i;r++){const a=n.getActiveAttrib(e,r),o=a.name;let s=1;a.type===n.FLOAT_MAT2&&(s=2),a.type===n.FLOAT_MAT3&&(s=3),a.type===n.FLOAT_MAT4&&(s=4),t[o]={type:a.type,location:n.getAttribLocation(e,o),locationSize:s}}return t}function fr(n){return n!==""}function yl(n,e){const t=e.numSpotLightShadows+e.numSpotLightMaps-e.numSpotLightShadowsWithMaps;return n.replace(/NUM_DIR_LIGHTS/g,e.numDirLights).replace(/NUM_SPOT_LIGHTS/g,e.numSpotLights).replace(/NUM_SPOT_LIGHT_MAPS/g,e.numSpotLightMaps).replace(/NUM_SPOT_LIGHT_COORDS/g,t).replace(/NUM_RECT_AREA_LIGHTS/g,e.numRectAreaLights).replace(/NUM_POINT_LIGHTS/g,e.numPointLights).replace(/NUM_HEMI_LIGHTS/g,e.numHemiLights).replace(/NUM_DIR_LIGHT_SHADOWS/g,e.numDirLightShadows).replace(/NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS/g,e.numSpotLightShadowsWithMaps).replace(/NUM_SPOT_LIGHT_SHADOWS/g,e.numSpotLightShadows).replace(/NUM_POINT_LIGHT_SHADOWS/g,e.numPointLightShadows)}function bl(n,e){return n.replace(/NUM_CLIPPING_PLANES/g,e.numClippingPlanes).replace(/UNION_CLIPPING_PLANES/g,e.numClippingPlanes-e.numClipIntersection)}const P0=/^[ \t]*#include +<([\w\d./]+)>/gm;function ro(n){return n.replace(P0,L0)}const D0=new Map;function L0(n,e){let t=Fe[e];if(t===void 0){const i=D0.get(e);if(i!==void 0)t=Fe[i],console.warn('THREE.WebGLRenderer: Shader chunk "%s" has been deprecated. Use "%s" instead.',e,i);else throw new Error("Can not resolve #include <"+e+">")}return ro(t)}const I0=/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g;function El(n){return n.replace(I0,U0)}function U0(n,e,t,i){let r="";for(let a=parseInt(e);a<parseInt(t);a++)r+=i.replace(/\[\s*i\s*\]/g,"[ "+a+" ]").replace(/UNROLLED_LOOP_INDEX/g,a);return r}function Tl(n){let e=`precision ${n.precision} float;
	precision ${n.precision} int;
	precision ${n.precision} sampler2D;
	precision ${n.precision} samplerCube;
	precision ${n.precision} sampler3D;
	precision ${n.precision} sampler2DArray;
	precision ${n.precision} sampler2DShadow;
	precision ${n.precision} samplerCubeShadow;
	precision ${n.precision} sampler2DArrayShadow;
	precision ${n.precision} isampler2D;
	precision ${n.precision} isampler3D;
	precision ${n.precision} isamplerCube;
	precision ${n.precision} isampler2DArray;
	precision ${n.precision} usampler2D;
	precision ${n.precision} usampler3D;
	precision ${n.precision} usamplerCube;
	precision ${n.precision} usampler2DArray;
	`;return n.precision==="highp"?e+=`
#define HIGH_PRECISION`:n.precision==="mediump"?e+=`
#define MEDIUM_PRECISION`:n.precision==="lowp"&&(e+=`
#define LOW_PRECISION`),e}function N0(n){let e="SHADOWMAP_TYPE_BASIC";return n.shadowMapType===pc?e="SHADOWMAP_TYPE_PCF":n.shadowMapType===xp?e="SHADOWMAP_TYPE_PCF_SOFT":n.shadowMapType===Tn&&(e="SHADOWMAP_TYPE_VSM"),e}function F0(n){let e="ENVMAP_TYPE_CUBE";if(n.envMap)switch(n.envMapMode){case Gi:case Vi:e="ENVMAP_TYPE_CUBE";break;case Ma:e="ENVMAP_TYPE_CUBE_UV";break}return e}function O0(n){let e="ENVMAP_MODE_REFLECTION";if(n.envMap)switch(n.envMapMode){case Vi:e="ENVMAP_MODE_REFRACTION";break}return e}function B0(n){let e="ENVMAP_BLENDING_NONE";if(n.envMap)switch(n.combine){case mc:e="ENVMAP_BLENDING_MULTIPLY";break;case Bp:e="ENVMAP_BLENDING_MIX";break;case kp:e="ENVMAP_BLENDING_ADD";break}return e}function k0(n){const e=n.envMapCubeUVHeight;if(e===null)return null;const t=Math.log2(e)-2,i=1/e;return{texelWidth:1/(3*Math.max(Math.pow(2,t),112)),texelHeight:i,maxMip:t}}function z0(n,e,t,i){const r=n.getContext(),a=t.defines;let o=t.vertexShader,s=t.fragmentShader;const l=N0(t),c=F0(t),u=O0(t),f=B0(t),h=k0(t),p=w0(t),g=R0(a),M=r.createProgram();let m,d,b=t.glslVersion?"#version "+t.glslVersion+`
`:"";t.isRawShaderMaterial?(m=["#define SHADER_TYPE "+t.shaderType,"#define SHADER_NAME "+t.shaderName,g].filter(fr).join(`
`),m.length>0&&(m+=`
`),d=["#define SHADER_TYPE "+t.shaderType,"#define SHADER_NAME "+t.shaderName,g].filter(fr).join(`
`),d.length>0&&(d+=`
`)):(m=[Tl(t),"#define SHADER_TYPE "+t.shaderType,"#define SHADER_NAME "+t.shaderName,g,t.extensionClipCullDistance?"#define USE_CLIP_DISTANCE":"",t.batching?"#define USE_BATCHING":"",t.batchingColor?"#define USE_BATCHING_COLOR":"",t.instancing?"#define USE_INSTANCING":"",t.instancingColor?"#define USE_INSTANCING_COLOR":"",t.instancingMorph?"#define USE_INSTANCING_MORPH":"",t.useFog&&t.fog?"#define USE_FOG":"",t.useFog&&t.fogExp2?"#define FOG_EXP2":"",t.map?"#define USE_MAP":"",t.envMap?"#define USE_ENVMAP":"",t.envMap?"#define "+u:"",t.lightMap?"#define USE_LIGHTMAP":"",t.aoMap?"#define USE_AOMAP":"",t.bumpMap?"#define USE_BUMPMAP":"",t.normalMap?"#define USE_NORMALMAP":"",t.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",t.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",t.displacementMap?"#define USE_DISPLACEMENTMAP":"",t.emissiveMap?"#define USE_EMISSIVEMAP":"",t.anisotropy?"#define USE_ANISOTROPY":"",t.anisotropyMap?"#define USE_ANISOTROPYMAP":"",t.clearcoatMap?"#define USE_CLEARCOATMAP":"",t.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",t.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",t.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",t.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",t.specularMap?"#define USE_SPECULARMAP":"",t.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",t.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",t.roughnessMap?"#define USE_ROUGHNESSMAP":"",t.metalnessMap?"#define USE_METALNESSMAP":"",t.alphaMap?"#define USE_ALPHAMAP":"",t.alphaHash?"#define USE_ALPHAHASH":"",t.transmission?"#define USE_TRANSMISSION":"",t.transmissionMap?"#define USE_TRANSMISSIONMAP":"",t.thicknessMap?"#define USE_THICKNESSMAP":"",t.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",t.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",t.mapUv?"#define MAP_UV "+t.mapUv:"",t.alphaMapUv?"#define ALPHAMAP_UV "+t.alphaMapUv:"",t.lightMapUv?"#define LIGHTMAP_UV "+t.lightMapUv:"",t.aoMapUv?"#define AOMAP_UV "+t.aoMapUv:"",t.emissiveMapUv?"#define EMISSIVEMAP_UV "+t.emissiveMapUv:"",t.bumpMapUv?"#define BUMPMAP_UV "+t.bumpMapUv:"",t.normalMapUv?"#define NORMALMAP_UV "+t.normalMapUv:"",t.displacementMapUv?"#define DISPLACEMENTMAP_UV "+t.displacementMapUv:"",t.metalnessMapUv?"#define METALNESSMAP_UV "+t.metalnessMapUv:"",t.roughnessMapUv?"#define ROUGHNESSMAP_UV "+t.roughnessMapUv:"",t.anisotropyMapUv?"#define ANISOTROPYMAP_UV "+t.anisotropyMapUv:"",t.clearcoatMapUv?"#define CLEARCOATMAP_UV "+t.clearcoatMapUv:"",t.clearcoatNormalMapUv?"#define CLEARCOAT_NORMALMAP_UV "+t.clearcoatNormalMapUv:"",t.clearcoatRoughnessMapUv?"#define CLEARCOAT_ROUGHNESSMAP_UV "+t.clearcoatRoughnessMapUv:"",t.iridescenceMapUv?"#define IRIDESCENCEMAP_UV "+t.iridescenceMapUv:"",t.iridescenceThicknessMapUv?"#define IRIDESCENCE_THICKNESSMAP_UV "+t.iridescenceThicknessMapUv:"",t.sheenColorMapUv?"#define SHEEN_COLORMAP_UV "+t.sheenColorMapUv:"",t.sheenRoughnessMapUv?"#define SHEEN_ROUGHNESSMAP_UV "+t.sheenRoughnessMapUv:"",t.specularMapUv?"#define SPECULARMAP_UV "+t.specularMapUv:"",t.specularColorMapUv?"#define SPECULAR_COLORMAP_UV "+t.specularColorMapUv:"",t.specularIntensityMapUv?"#define SPECULAR_INTENSITYMAP_UV "+t.specularIntensityMapUv:"",t.transmissionMapUv?"#define TRANSMISSIONMAP_UV "+t.transmissionMapUv:"",t.thicknessMapUv?"#define THICKNESSMAP_UV "+t.thicknessMapUv:"",t.vertexTangents&&t.flatShading===!1?"#define USE_TANGENT":"",t.vertexColors?"#define USE_COLOR":"",t.vertexAlphas?"#define USE_COLOR_ALPHA":"",t.vertexUv1s?"#define USE_UV1":"",t.vertexUv2s?"#define USE_UV2":"",t.vertexUv3s?"#define USE_UV3":"",t.pointsUvs?"#define USE_POINTS_UV":"",t.flatShading?"#define FLAT_SHADED":"",t.skinning?"#define USE_SKINNING":"",t.morphTargets?"#define USE_MORPHTARGETS":"",t.morphNormals&&t.flatShading===!1?"#define USE_MORPHNORMALS":"",t.morphColors?"#define USE_MORPHCOLORS":"",t.morphTargetsCount>0?"#define MORPHTARGETS_TEXTURE_STRIDE "+t.morphTextureStride:"",t.morphTargetsCount>0?"#define MORPHTARGETS_COUNT "+t.morphTargetsCount:"",t.doubleSided?"#define DOUBLE_SIDED":"",t.flipSided?"#define FLIP_SIDED":"",t.shadowMapEnabled?"#define USE_SHADOWMAP":"",t.shadowMapEnabled?"#define "+l:"",t.sizeAttenuation?"#define USE_SIZEATTENUATION":"",t.numLightProbes>0?"#define USE_LIGHT_PROBES":"",t.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",t.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 modelMatrix;","uniform mat4 modelViewMatrix;","uniform mat4 projectionMatrix;","uniform mat4 viewMatrix;","uniform mat3 normalMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;","#ifdef USE_INSTANCING","	attribute mat4 instanceMatrix;","#endif","#ifdef USE_INSTANCING_COLOR","	attribute vec3 instanceColor;","#endif","#ifdef USE_INSTANCING_MORPH","	uniform sampler2D morphTexture;","#endif","attribute vec3 position;","attribute vec3 normal;","attribute vec2 uv;","#ifdef USE_UV1","	attribute vec2 uv1;","#endif","#ifdef USE_UV2","	attribute vec2 uv2;","#endif","#ifdef USE_UV3","	attribute vec2 uv3;","#endif","#ifdef USE_TANGENT","	attribute vec4 tangent;","#endif","#if defined( USE_COLOR_ALPHA )","	attribute vec4 color;","#elif defined( USE_COLOR )","	attribute vec3 color;","#endif","#ifdef USE_SKINNING","	attribute vec4 skinIndex;","	attribute vec4 skinWeight;","#endif",`
`].filter(fr).join(`
`),d=[Tl(t),"#define SHADER_TYPE "+t.shaderType,"#define SHADER_NAME "+t.shaderName,g,t.useFog&&t.fog?"#define USE_FOG":"",t.useFog&&t.fogExp2?"#define FOG_EXP2":"",t.alphaToCoverage?"#define ALPHA_TO_COVERAGE":"",t.map?"#define USE_MAP":"",t.matcap?"#define USE_MATCAP":"",t.envMap?"#define USE_ENVMAP":"",t.envMap?"#define "+c:"",t.envMap?"#define "+u:"",t.envMap?"#define "+f:"",h?"#define CUBEUV_TEXEL_WIDTH "+h.texelWidth:"",h?"#define CUBEUV_TEXEL_HEIGHT "+h.texelHeight:"",h?"#define CUBEUV_MAX_MIP "+h.maxMip+".0":"",t.lightMap?"#define USE_LIGHTMAP":"",t.aoMap?"#define USE_AOMAP":"",t.bumpMap?"#define USE_BUMPMAP":"",t.normalMap?"#define USE_NORMALMAP":"",t.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",t.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",t.emissiveMap?"#define USE_EMISSIVEMAP":"",t.anisotropy?"#define USE_ANISOTROPY":"",t.anisotropyMap?"#define USE_ANISOTROPYMAP":"",t.clearcoat?"#define USE_CLEARCOAT":"",t.clearcoatMap?"#define USE_CLEARCOATMAP":"",t.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",t.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",t.dispersion?"#define USE_DISPERSION":"",t.iridescence?"#define USE_IRIDESCENCE":"",t.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",t.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",t.specularMap?"#define USE_SPECULARMAP":"",t.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",t.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",t.roughnessMap?"#define USE_ROUGHNESSMAP":"",t.metalnessMap?"#define USE_METALNESSMAP":"",t.alphaMap?"#define USE_ALPHAMAP":"",t.alphaTest?"#define USE_ALPHATEST":"",t.alphaHash?"#define USE_ALPHAHASH":"",t.sheen?"#define USE_SHEEN":"",t.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",t.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",t.transmission?"#define USE_TRANSMISSION":"",t.transmissionMap?"#define USE_TRANSMISSIONMAP":"",t.thicknessMap?"#define USE_THICKNESSMAP":"",t.vertexTangents&&t.flatShading===!1?"#define USE_TANGENT":"",t.vertexColors||t.instancingColor||t.batchingColor?"#define USE_COLOR":"",t.vertexAlphas?"#define USE_COLOR_ALPHA":"",t.vertexUv1s?"#define USE_UV1":"",t.vertexUv2s?"#define USE_UV2":"",t.vertexUv3s?"#define USE_UV3":"",t.pointsUvs?"#define USE_POINTS_UV":"",t.gradientMap?"#define USE_GRADIENTMAP":"",t.flatShading?"#define FLAT_SHADED":"",t.doubleSided?"#define DOUBLE_SIDED":"",t.flipSided?"#define FLIP_SIDED":"",t.shadowMapEnabled?"#define USE_SHADOWMAP":"",t.shadowMapEnabled?"#define "+l:"",t.premultipliedAlpha?"#define PREMULTIPLIED_ALPHA":"",t.numLightProbes>0?"#define USE_LIGHT_PROBES":"",t.decodeVideoTexture?"#define DECODE_VIDEO_TEXTURE":"",t.decodeVideoTextureEmissive?"#define DECODE_VIDEO_TEXTURE_EMISSIVE":"",t.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",t.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 viewMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;",t.toneMapping!==qn?"#define TONE_MAPPING":"",t.toneMapping!==qn?Fe.tonemapping_pars_fragment:"",t.toneMapping!==qn?T0("toneMapping",t.toneMapping):"",t.dithering?"#define DITHERING":"",t.opaque?"#define OPAQUE":"",Fe.colorspace_pars_fragment,E0("linearToOutputTexel",t.outputColorSpace),A0(),t.useDepthPacking?"#define DEPTH_PACKING "+t.depthPacking:"",`
`].filter(fr).join(`
`)),o=ro(o),o=yl(o,t),o=bl(o,t),s=ro(s),s=yl(s,t),s=bl(s,t),o=El(o),s=El(s),t.isRawShaderMaterial!==!0&&(b=`#version 300 es
`,m=[p,"#define attribute in","#define varying out","#define texture2D texture"].join(`
`)+`
`+m,d=["#define varying in",t.glslVersion===Bo?"":"layout(location = 0) out highp vec4 pc_fragColor;",t.glslVersion===Bo?"":"#define gl_FragColor pc_fragColor","#define gl_FragDepthEXT gl_FragDepth","#define texture2D texture","#define textureCube texture","#define texture2DProj textureProj","#define texture2DLodEXT textureLod","#define texture2DProjLodEXT textureProjLod","#define textureCubeLodEXT textureLod","#define texture2DGradEXT textureGrad","#define texture2DProjGradEXT textureProjGrad","#define textureCubeGradEXT textureGrad"].join(`
`)+`
`+d);const T=b+m+o,v=b+d+s,D=xl(r,r.VERTEX_SHADER,T),w=xl(r,r.FRAGMENT_SHADER,v);r.attachShader(M,D),r.attachShader(M,w),t.index0AttributeName!==void 0?r.bindAttribLocation(M,0,t.index0AttributeName):t.morphTargets===!0&&r.bindAttribLocation(M,0,"position"),r.linkProgram(M);function R(C){if(n.debug.checkShaderErrors){const q=r.getProgramInfoLog(M).trim(),z=r.getShaderInfoLog(D).trim(),$=r.getShaderInfoLog(w).trim();let J=!0,V=!0;if(r.getProgramParameter(M,r.LINK_STATUS)===!1)if(J=!1,typeof n.debug.onShaderError=="function")n.debug.onShaderError(r,M,D,w);else{const ne=Sl(r,D,"vertex"),G=Sl(r,w,"fragment");console.error("THREE.WebGLProgram: Shader Error "+r.getError()+" - VALIDATE_STATUS "+r.getProgramParameter(M,r.VALIDATE_STATUS)+`

Material Name: `+C.name+`
Material Type: `+C.type+`

Program Info Log: `+q+`
`+ne+`
`+G)}else q!==""?console.warn("THREE.WebGLProgram: Program Info Log:",q):(z===""||$==="")&&(V=!1);V&&(C.diagnostics={runnable:J,programLog:q,vertexShader:{log:z,prefix:m},fragmentShader:{log:$,prefix:d}})}r.deleteShader(D),r.deleteShader(w),L=new oa(r,M),E=C0(r,M)}let L;this.getUniforms=function(){return L===void 0&&R(this),L};let E;this.getAttributes=function(){return E===void 0&&R(this),E};let y=t.rendererExtensionParallelShaderCompile===!1;return this.isReady=function(){return y===!1&&(y=r.getProgramParameter(M,M0)),y},this.destroy=function(){i.releaseStatesOfProgram(this),r.deleteProgram(M),this.program=void 0},this.type=t.shaderType,this.name=t.shaderName,this.id=S0++,this.cacheKey=e,this.usedTimes=1,this.program=M,this.vertexShader=D,this.fragmentShader=w,this}let H0=0;class G0{constructor(){this.shaderCache=new Map,this.materialCache=new Map}update(e){const t=e.vertexShader,i=e.fragmentShader,r=this._getShaderStage(t),a=this._getShaderStage(i),o=this._getShaderCacheForMaterial(e);return o.has(r)===!1&&(o.add(r),r.usedTimes++),o.has(a)===!1&&(o.add(a),a.usedTimes++),this}remove(e){const t=this.materialCache.get(e);for(const i of t)i.usedTimes--,i.usedTimes===0&&this.shaderCache.delete(i.code);return this.materialCache.delete(e),this}getVertexShaderID(e){return this._getShaderStage(e.vertexShader).id}getFragmentShaderID(e){return this._getShaderStage(e.fragmentShader).id}dispose(){this.shaderCache.clear(),this.materialCache.clear()}_getShaderCacheForMaterial(e){const t=this.materialCache;let i=t.get(e);return i===void 0&&(i=new Set,t.set(e,i)),i}_getShaderStage(e){const t=this.shaderCache;let i=t.get(e);return i===void 0&&(i=new V0(e),t.set(e,i)),i}}class V0{constructor(e){this.id=H0++,this.code=e,this.usedTimes=0}}function W0(n,e,t,i,r,a,o){const s=new Lc,l=new G0,c=new Set,u=[],f=r.logarithmicDepthBuffer,h=r.vertexTextures;let p=r.precision;const g={MeshDepthMaterial:"depth",MeshDistanceMaterial:"distanceRGBA",MeshNormalMaterial:"normal",MeshBasicMaterial:"basic",MeshLambertMaterial:"lambert",MeshPhongMaterial:"phong",MeshToonMaterial:"toon",MeshStandardMaterial:"physical",MeshPhysicalMaterial:"physical",MeshMatcapMaterial:"matcap",LineBasicMaterial:"basic",LineDashedMaterial:"dashed",PointsMaterial:"points",ShadowMaterial:"shadow",SpriteMaterial:"sprite"};function M(E){return c.add(E),E===0?"uv":`uv${E}`}function m(E,y,C,q,z){const $=q.fog,J=z.geometry,V=E.isMeshStandardMaterial?q.environment:null,ne=(E.isMeshStandardMaterial?t:e).get(E.envMap||V),G=ne&&ne.mapping===Ma?ne.image.height:null,le=g[E.type];E.precision!==null&&(p=r.getMaxPrecision(E.precision),p!==E.precision&&console.warn("THREE.WebGLProgram.getParameters:",E.precision,"not supported, using",p,"instead."));const pe=J.morphAttributes.position||J.morphAttributes.normal||J.morphAttributes.color,Ee=pe!==void 0?pe.length:0;let Oe=0;J.morphAttributes.position!==void 0&&(Oe=1),J.morphAttributes.normal!==void 0&&(Oe=2),J.morphAttributes.color!==void 0&&(Oe=3);let et,X,ie,Se;if(le){const Ke=hn[le];et=Ke.vertexShader,X=Ke.fragmentShader}else et=E.vertexShader,X=E.fragmentShader,l.update(E),ie=l.getVertexShaderID(E),Se=l.getFragmentShaderID(E);const ce=n.getRenderTarget(),Re=n.state.buffers.depth.getReversed(),De=z.isInstancedMesh===!0,Be=z.isBatchedMesh===!0,ut=!!E.map,We=!!E.matcap,pt=!!ne,N=!!E.aoMap,Xt=!!E.lightMap,ze=!!E.bumpMap,He=!!E.normalMap,Ae=!!E.displacementMap,at=!!E.emissiveMap,Te=!!E.metalnessMap,A=!!E.roughnessMap,_=E.anisotropy>0,F=E.clearcoat>0,Y=E.dispersion>0,Z=E.iridescence>0,W=E.sheen>0,ye=E.transmission>0,ue=_&&!!E.anisotropyMap,me=F&&!!E.clearcoatMap,$e=F&&!!E.clearcoatNormalMap,Q=F&&!!E.clearcoatRoughnessMap,ge=Z&&!!E.iridescenceMap,we=Z&&!!E.iridescenceThicknessMap,Ce=W&&!!E.sheenColorMap,ve=W&&!!E.sheenRoughnessMap,Ge=!!E.specularMap,Ne=!!E.specularColorMap,nt=!!E.specularIntensityMap,P=ye&&!!E.transmissionMap,oe=ye&&!!E.thicknessMap,H=!!E.gradientMap,j=!!E.alphaMap,fe=E.alphaTest>0,de=!!E.alphaHash,Le=!!E.extensions;let ft=qn;E.toneMapped&&(ce===null||ce.isXRRenderTarget===!0)&&(ft=n.toneMapping);const Et={shaderID:le,shaderType:E.type,shaderName:E.name,vertexShader:et,fragmentShader:X,defines:E.defines,customVertexShaderID:ie,customFragmentShaderID:Se,isRawShaderMaterial:E.isRawShaderMaterial===!0,glslVersion:E.glslVersion,precision:p,batching:Be,batchingColor:Be&&z._colorsTexture!==null,instancing:De,instancingColor:De&&z.instanceColor!==null,instancingMorph:De&&z.morphTexture!==null,supportsVertexTextures:h,outputColorSpace:ce===null?n.outputColorSpace:ce.isXRRenderTarget===!0?ce.texture.colorSpace:ji,alphaToCoverage:!!E.alphaToCoverage,map:ut,matcap:We,envMap:pt,envMapMode:pt&&ne.mapping,envMapCubeUVHeight:G,aoMap:N,lightMap:Xt,bumpMap:ze,normalMap:He,displacementMap:h&&Ae,emissiveMap:at,normalMapObjectSpace:He&&E.normalMapType===Zp,normalMapTangentSpace:He&&E.normalMapType===Kp,metalnessMap:Te,roughnessMap:A,anisotropy:_,anisotropyMap:ue,clearcoat:F,clearcoatMap:me,clearcoatNormalMap:$e,clearcoatRoughnessMap:Q,dispersion:Y,iridescence:Z,iridescenceMap:ge,iridescenceThicknessMap:we,sheen:W,sheenColorMap:Ce,sheenRoughnessMap:ve,specularMap:Ge,specularColorMap:Ne,specularIntensityMap:nt,transmission:ye,transmissionMap:P,thicknessMap:oe,gradientMap:H,opaque:E.transparent===!1&&E.blending===Bi&&E.alphaToCoverage===!1,alphaMap:j,alphaTest:fe,alphaHash:de,combine:E.combine,mapUv:ut&&M(E.map.channel),aoMapUv:N&&M(E.aoMap.channel),lightMapUv:Xt&&M(E.lightMap.channel),bumpMapUv:ze&&M(E.bumpMap.channel),normalMapUv:He&&M(E.normalMap.channel),displacementMapUv:Ae&&M(E.displacementMap.channel),emissiveMapUv:at&&M(E.emissiveMap.channel),metalnessMapUv:Te&&M(E.metalnessMap.channel),roughnessMapUv:A&&M(E.roughnessMap.channel),anisotropyMapUv:ue&&M(E.anisotropyMap.channel),clearcoatMapUv:me&&M(E.clearcoatMap.channel),clearcoatNormalMapUv:$e&&M(E.clearcoatNormalMap.channel),clearcoatRoughnessMapUv:Q&&M(E.clearcoatRoughnessMap.channel),iridescenceMapUv:ge&&M(E.iridescenceMap.channel),iridescenceThicknessMapUv:we&&M(E.iridescenceThicknessMap.channel),sheenColorMapUv:Ce&&M(E.sheenColorMap.channel),sheenRoughnessMapUv:ve&&M(E.sheenRoughnessMap.channel),specularMapUv:Ge&&M(E.specularMap.channel),specularColorMapUv:Ne&&M(E.specularColorMap.channel),specularIntensityMapUv:nt&&M(E.specularIntensityMap.channel),transmissionMapUv:P&&M(E.transmissionMap.channel),thicknessMapUv:oe&&M(E.thicknessMap.channel),alphaMapUv:j&&M(E.alphaMap.channel),vertexTangents:!!J.attributes.tangent&&(He||_),vertexColors:E.vertexColors,vertexAlphas:E.vertexColors===!0&&!!J.attributes.color&&J.attributes.color.itemSize===4,pointsUvs:z.isPoints===!0&&!!J.attributes.uv&&(ut||j),fog:!!$,useFog:E.fog===!0,fogExp2:!!$&&$.isFogExp2,flatShading:E.flatShading===!0,sizeAttenuation:E.sizeAttenuation===!0,logarithmicDepthBuffer:f,reverseDepthBuffer:Re,skinning:z.isSkinnedMesh===!0,morphTargets:J.morphAttributes.position!==void 0,morphNormals:J.morphAttributes.normal!==void 0,morphColors:J.morphAttributes.color!==void 0,morphTargetsCount:Ee,morphTextureStride:Oe,numDirLights:y.directional.length,numPointLights:y.point.length,numSpotLights:y.spot.length,numSpotLightMaps:y.spotLightMap.length,numRectAreaLights:y.rectArea.length,numHemiLights:y.hemi.length,numDirLightShadows:y.directionalShadowMap.length,numPointLightShadows:y.pointShadowMap.length,numSpotLightShadows:y.spotShadowMap.length,numSpotLightShadowsWithMaps:y.numSpotLightShadowsWithMaps,numLightProbes:y.numLightProbes,numClippingPlanes:o.numPlanes,numClipIntersection:o.numIntersection,dithering:E.dithering,shadowMapEnabled:n.shadowMap.enabled&&C.length>0,shadowMapType:n.shadowMap.type,toneMapping:ft,decodeVideoTexture:ut&&E.map.isVideoTexture===!0&&Xe.getTransfer(E.map.colorSpace)===Je,decodeVideoTextureEmissive:at&&E.emissiveMap.isVideoTexture===!0&&Xe.getTransfer(E.emissiveMap.colorSpace)===Je,premultipliedAlpha:E.premultipliedAlpha,doubleSided:E.side===wn,flipSided:E.side===Ft,useDepthPacking:E.depthPacking>=0,depthPacking:E.depthPacking||0,index0AttributeName:E.index0AttributeName,extensionClipCullDistance:Le&&E.extensions.clipCullDistance===!0&&i.has("WEBGL_clip_cull_distance"),extensionMultiDraw:(Le&&E.extensions.multiDraw===!0||Be)&&i.has("WEBGL_multi_draw"),rendererExtensionParallelShaderCompile:i.has("KHR_parallel_shader_compile"),customProgramCacheKey:E.customProgramCacheKey()};return Et.vertexUv1s=c.has(1),Et.vertexUv2s=c.has(2),Et.vertexUv3s=c.has(3),c.clear(),Et}function d(E){const y=[];if(E.shaderID?y.push(E.shaderID):(y.push(E.customVertexShaderID),y.push(E.customFragmentShaderID)),E.defines!==void 0)for(const C in E.defines)y.push(C),y.push(E.defines[C]);return E.isRawShaderMaterial===!1&&(b(y,E),T(y,E),y.push(n.outputColorSpace)),y.push(E.customProgramCacheKey),y.join()}function b(E,y){E.push(y.precision),E.push(y.outputColorSpace),E.push(y.envMapMode),E.push(y.envMapCubeUVHeight),E.push(y.mapUv),E.push(y.alphaMapUv),E.push(y.lightMapUv),E.push(y.aoMapUv),E.push(y.bumpMapUv),E.push(y.normalMapUv),E.push(y.displacementMapUv),E.push(y.emissiveMapUv),E.push(y.metalnessMapUv),E.push(y.roughnessMapUv),E.push(y.anisotropyMapUv),E.push(y.clearcoatMapUv),E.push(y.clearcoatNormalMapUv),E.push(y.clearcoatRoughnessMapUv),E.push(y.iridescenceMapUv),E.push(y.iridescenceThicknessMapUv),E.push(y.sheenColorMapUv),E.push(y.sheenRoughnessMapUv),E.push(y.specularMapUv),E.push(y.specularColorMapUv),E.push(y.specularIntensityMapUv),E.push(y.transmissionMapUv),E.push(y.thicknessMapUv),E.push(y.combine),E.push(y.fogExp2),E.push(y.sizeAttenuation),E.push(y.morphTargetsCount),E.push(y.morphAttributeCount),E.push(y.numDirLights),E.push(y.numPointLights),E.push(y.numSpotLights),E.push(y.numSpotLightMaps),E.push(y.numHemiLights),E.push(y.numRectAreaLights),E.push(y.numDirLightShadows),E.push(y.numPointLightShadows),E.push(y.numSpotLightShadows),E.push(y.numSpotLightShadowsWithMaps),E.push(y.numLightProbes),E.push(y.shadowMapType),E.push(y.toneMapping),E.push(y.numClippingPlanes),E.push(y.numClipIntersection),E.push(y.depthPacking)}function T(E,y){s.disableAll(),y.supportsVertexTextures&&s.enable(0),y.instancing&&s.enable(1),y.instancingColor&&s.enable(2),y.instancingMorph&&s.enable(3),y.matcap&&s.enable(4),y.envMap&&s.enable(5),y.normalMapObjectSpace&&s.enable(6),y.normalMapTangentSpace&&s.enable(7),y.clearcoat&&s.enable(8),y.iridescence&&s.enable(9),y.alphaTest&&s.enable(10),y.vertexColors&&s.enable(11),y.vertexAlphas&&s.enable(12),y.vertexUv1s&&s.enable(13),y.vertexUv2s&&s.enable(14),y.vertexUv3s&&s.enable(15),y.vertexTangents&&s.enable(16),y.anisotropy&&s.enable(17),y.alphaHash&&s.enable(18),y.batching&&s.enable(19),y.dispersion&&s.enable(20),y.batchingColor&&s.enable(21),E.push(s.mask),s.disableAll(),y.fog&&s.enable(0),y.useFog&&s.enable(1),y.flatShading&&s.enable(2),y.logarithmicDepthBuffer&&s.enable(3),y.reverseDepthBuffer&&s.enable(4),y.skinning&&s.enable(5),y.morphTargets&&s.enable(6),y.morphNormals&&s.enable(7),y.morphColors&&s.enable(8),y.premultipliedAlpha&&s.enable(9),y.shadowMapEnabled&&s.enable(10),y.doubleSided&&s.enable(11),y.flipSided&&s.enable(12),y.useDepthPacking&&s.enable(13),y.dithering&&s.enable(14),y.transmission&&s.enable(15),y.sheen&&s.enable(16),y.opaque&&s.enable(17),y.pointsUvs&&s.enable(18),y.decodeVideoTexture&&s.enable(19),y.decodeVideoTextureEmissive&&s.enable(20),y.alphaToCoverage&&s.enable(21),E.push(s.mask)}function v(E){const y=g[E.type];let C;if(y){const q=hn[y];C=Am.clone(q.uniforms)}else C=E.uniforms;return C}function D(E,y){let C;for(let q=0,z=u.length;q<z;q++){const $=u[q];if($.cacheKey===y){C=$,++C.usedTimes;break}}return C===void 0&&(C=new z0(n,y,E,a),u.push(C)),C}function w(E){if(--E.usedTimes===0){const y=u.indexOf(E);u[y]=u[u.length-1],u.pop(),E.destroy()}}function R(E){l.remove(E)}function L(){l.dispose()}return{getParameters:m,getProgramCacheKey:d,getUniforms:v,acquireProgram:D,releaseProgram:w,releaseShaderCache:R,programs:u,dispose:L}}function $0(){let n=new WeakMap;function e(o){return n.has(o)}function t(o){let s=n.get(o);return s===void 0&&(s={},n.set(o,s)),s}function i(o){n.delete(o)}function r(o,s,l){n.get(o)[s]=l}function a(){n=new WeakMap}return{has:e,get:t,remove:i,update:r,dispose:a}}function X0(n,e){return n.groupOrder!==e.groupOrder?n.groupOrder-e.groupOrder:n.renderOrder!==e.renderOrder?n.renderOrder-e.renderOrder:n.material.id!==e.material.id?n.material.id-e.material.id:n.z!==e.z?n.z-e.z:n.id-e.id}function Al(n,e){return n.groupOrder!==e.groupOrder?n.groupOrder-e.groupOrder:n.renderOrder!==e.renderOrder?n.renderOrder-e.renderOrder:n.z!==e.z?e.z-n.z:n.id-e.id}function wl(){const n=[];let e=0;const t=[],i=[],r=[];function a(){e=0,t.length=0,i.length=0,r.length=0}function o(f,h,p,g,M,m){let d=n[e];return d===void 0?(d={id:f.id,object:f,geometry:h,material:p,groupOrder:g,renderOrder:f.renderOrder,z:M,group:m},n[e]=d):(d.id=f.id,d.object=f,d.geometry=h,d.material=p,d.groupOrder=g,d.renderOrder=f.renderOrder,d.z=M,d.group=m),e++,d}function s(f,h,p,g,M,m){const d=o(f,h,p,g,M,m);p.transmission>0?i.push(d):p.transparent===!0?r.push(d):t.push(d)}function l(f,h,p,g,M,m){const d=o(f,h,p,g,M,m);p.transmission>0?i.unshift(d):p.transparent===!0?r.unshift(d):t.unshift(d)}function c(f,h){t.length>1&&t.sort(f||X0),i.length>1&&i.sort(h||Al),r.length>1&&r.sort(h||Al)}function u(){for(let f=e,h=n.length;f<h;f++){const p=n[f];if(p.id===null)break;p.id=null,p.object=null,p.geometry=null,p.material=null,p.group=null}}return{opaque:t,transmissive:i,transparent:r,init:a,push:s,unshift:l,finish:u,sort:c}}function q0(){let n=new WeakMap;function e(i,r){const a=n.get(i);let o;return a===void 0?(o=new wl,n.set(i,[o])):r>=a.length?(o=new wl,a.push(o)):o=a[r],o}function t(){n=new WeakMap}return{get:e,dispose:t}}function Y0(){const n={};return{get:function(e){if(n[e.id]!==void 0)return n[e.id];let t;switch(e.type){case"DirectionalLight":t={direction:new k,color:new Ze};break;case"SpotLight":t={position:new k,direction:new k,color:new Ze,distance:0,coneCos:0,penumbraCos:0,decay:0};break;case"PointLight":t={position:new k,color:new Ze,distance:0,decay:0};break;case"HemisphereLight":t={direction:new k,skyColor:new Ze,groundColor:new Ze};break;case"RectAreaLight":t={color:new Ze,position:new k,halfWidth:new k,halfHeight:new k};break}return n[e.id]=t,t}}}function j0(){const n={};return{get:function(e){if(n[e.id]!==void 0)return n[e.id];let t;switch(e.type){case"DirectionalLight":t={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new tt};break;case"SpotLight":t={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new tt};break;case"PointLight":t={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new tt,shadowCameraNear:1,shadowCameraFar:1e3};break}return n[e.id]=t,t}}}let K0=0;function Z0(n,e){return(e.castShadow?2:0)-(n.castShadow?2:0)+(e.map?1:0)-(n.map?1:0)}function J0(n){const e=new Y0,t=j0(),i={version:0,hash:{directionalLength:-1,pointLength:-1,spotLength:-1,rectAreaLength:-1,hemiLength:-1,numDirectionalShadows:-1,numPointShadows:-1,numSpotShadows:-1,numSpotMaps:-1,numLightProbes:-1},ambient:[0,0,0],probe:[],directional:[],directionalShadow:[],directionalShadowMap:[],directionalShadowMatrix:[],spot:[],spotLightMap:[],spotShadow:[],spotShadowMap:[],spotLightMatrix:[],rectArea:[],rectAreaLTC1:null,rectAreaLTC2:null,point:[],pointShadow:[],pointShadowMap:[],pointShadowMatrix:[],hemi:[],numSpotLightShadowsWithMaps:0,numLightProbes:0};for(let c=0;c<9;c++)i.probe.push(new k);const r=new k,a=new gt,o=new gt;function s(c){let u=0,f=0,h=0;for(let E=0;E<9;E++)i.probe[E].set(0,0,0);let p=0,g=0,M=0,m=0,d=0,b=0,T=0,v=0,D=0,w=0,R=0;c.sort(Z0);for(let E=0,y=c.length;E<y;E++){const C=c[E],q=C.color,z=C.intensity,$=C.distance,J=C.shadow&&C.shadow.map?C.shadow.map.texture:null;if(C.isAmbientLight)u+=q.r*z,f+=q.g*z,h+=q.b*z;else if(C.isLightProbe){for(let V=0;V<9;V++)i.probe[V].addScaledVector(C.sh.coefficients[V],z);R++}else if(C.isDirectionalLight){const V=e.get(C);if(V.color.copy(C.color).multiplyScalar(C.intensity),C.castShadow){const ne=C.shadow,G=t.get(C);G.shadowIntensity=ne.intensity,G.shadowBias=ne.bias,G.shadowNormalBias=ne.normalBias,G.shadowRadius=ne.radius,G.shadowMapSize=ne.mapSize,i.directionalShadow[p]=G,i.directionalShadowMap[p]=J,i.directionalShadowMatrix[p]=C.shadow.matrix,b++}i.directional[p]=V,p++}else if(C.isSpotLight){const V=e.get(C);V.position.setFromMatrixPosition(C.matrixWorld),V.color.copy(q).multiplyScalar(z),V.distance=$,V.coneCos=Math.cos(C.angle),V.penumbraCos=Math.cos(C.angle*(1-C.penumbra)),V.decay=C.decay,i.spot[M]=V;const ne=C.shadow;if(C.map&&(i.spotLightMap[D]=C.map,D++,ne.updateMatrices(C),C.castShadow&&w++),i.spotLightMatrix[M]=ne.matrix,C.castShadow){const G=t.get(C);G.shadowIntensity=ne.intensity,G.shadowBias=ne.bias,G.shadowNormalBias=ne.normalBias,G.shadowRadius=ne.radius,G.shadowMapSize=ne.mapSize,i.spotShadow[M]=G,i.spotShadowMap[M]=J,v++}M++}else if(C.isRectAreaLight){const V=e.get(C);V.color.copy(q).multiplyScalar(z),V.halfWidth.set(C.width*.5,0,0),V.halfHeight.set(0,C.height*.5,0),i.rectArea[m]=V,m++}else if(C.isPointLight){const V=e.get(C);if(V.color.copy(C.color).multiplyScalar(C.intensity),V.distance=C.distance,V.decay=C.decay,C.castShadow){const ne=C.shadow,G=t.get(C);G.shadowIntensity=ne.intensity,G.shadowBias=ne.bias,G.shadowNormalBias=ne.normalBias,G.shadowRadius=ne.radius,G.shadowMapSize=ne.mapSize,G.shadowCameraNear=ne.camera.near,G.shadowCameraFar=ne.camera.far,i.pointShadow[g]=G,i.pointShadowMap[g]=J,i.pointShadowMatrix[g]=C.shadow.matrix,T++}i.point[g]=V,g++}else if(C.isHemisphereLight){const V=e.get(C);V.skyColor.copy(C.color).multiplyScalar(z),V.groundColor.copy(C.groundColor).multiplyScalar(z),i.hemi[d]=V,d++}}m>0&&(n.has("OES_texture_float_linear")===!0?(i.rectAreaLTC1=se.LTC_FLOAT_1,i.rectAreaLTC2=se.LTC_FLOAT_2):(i.rectAreaLTC1=se.LTC_HALF_1,i.rectAreaLTC2=se.LTC_HALF_2)),i.ambient[0]=u,i.ambient[1]=f,i.ambient[2]=h;const L=i.hash;(L.directionalLength!==p||L.pointLength!==g||L.spotLength!==M||L.rectAreaLength!==m||L.hemiLength!==d||L.numDirectionalShadows!==b||L.numPointShadows!==T||L.numSpotShadows!==v||L.numSpotMaps!==D||L.numLightProbes!==R)&&(i.directional.length=p,i.spot.length=M,i.rectArea.length=m,i.point.length=g,i.hemi.length=d,i.directionalShadow.length=b,i.directionalShadowMap.length=b,i.pointShadow.length=T,i.pointShadowMap.length=T,i.spotShadow.length=v,i.spotShadowMap.length=v,i.directionalShadowMatrix.length=b,i.pointShadowMatrix.length=T,i.spotLightMatrix.length=v+D-w,i.spotLightMap.length=D,i.numSpotLightShadowsWithMaps=w,i.numLightProbes=R,L.directionalLength=p,L.pointLength=g,L.spotLength=M,L.rectAreaLength=m,L.hemiLength=d,L.numDirectionalShadows=b,L.numPointShadows=T,L.numSpotShadows=v,L.numSpotMaps=D,L.numLightProbes=R,i.version=K0++)}function l(c,u){let f=0,h=0,p=0,g=0,M=0;const m=u.matrixWorldInverse;for(let d=0,b=c.length;d<b;d++){const T=c[d];if(T.isDirectionalLight){const v=i.directional[f];v.direction.setFromMatrixPosition(T.matrixWorld),r.setFromMatrixPosition(T.target.matrixWorld),v.direction.sub(r),v.direction.transformDirection(m),f++}else if(T.isSpotLight){const v=i.spot[p];v.position.setFromMatrixPosition(T.matrixWorld),v.position.applyMatrix4(m),v.direction.setFromMatrixPosition(T.matrixWorld),r.setFromMatrixPosition(T.target.matrixWorld),v.direction.sub(r),v.direction.transformDirection(m),p++}else if(T.isRectAreaLight){const v=i.rectArea[g];v.position.setFromMatrixPosition(T.matrixWorld),v.position.applyMatrix4(m),o.identity(),a.copy(T.matrixWorld),a.premultiply(m),o.extractRotation(a),v.halfWidth.set(T.width*.5,0,0),v.halfHeight.set(0,T.height*.5,0),v.halfWidth.applyMatrix4(o),v.halfHeight.applyMatrix4(o),g++}else if(T.isPointLight){const v=i.point[h];v.position.setFromMatrixPosition(T.matrixWorld),v.position.applyMatrix4(m),h++}else if(T.isHemisphereLight){const v=i.hemi[M];v.direction.setFromMatrixPosition(T.matrixWorld),v.direction.transformDirection(m),M++}}}return{setup:s,setupView:l,state:i}}function Rl(n){const e=new J0(n),t=[],i=[];function r(u){c.camera=u,t.length=0,i.length=0}function a(u){t.push(u)}function o(u){i.push(u)}function s(){e.setup(t)}function l(u){e.setupView(t,u)}const c={lightsArray:t,shadowsArray:i,camera:null,lights:e,transmissionRenderTarget:{}};return{init:r,state:c,setupLights:s,setupLightsView:l,pushLight:a,pushShadow:o}}function Q0(n){let e=new WeakMap;function t(r,a=0){const o=e.get(r);let s;return o===void 0?(s=new Rl(n),e.set(r,[s])):a>=o.length?(s=new Rl(n),o.push(s)):s=o[a],s}function i(){e=new WeakMap}return{get:t,dispose:i}}class ex extends br{static get type(){return"MeshDepthMaterial"}constructor(e){super(),this.isMeshDepthMaterial=!0,this.depthPacking=Yp,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.setValues(e)}copy(e){return super.copy(e),this.depthPacking=e.depthPacking,this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this}}class tx extends br{static get type(){return"MeshDistanceMaterial"}constructor(e){super(),this.isMeshDistanceMaterial=!0,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.setValues(e)}copy(e){return super.copy(e),this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this}}const nx=`void main() {
	gl_Position = vec4( position, 1.0 );
}`,ix=`uniform sampler2D shadow_pass;
uniform vec2 resolution;
uniform float radius;
#include <packing>
void main() {
	const float samples = float( VSM_SAMPLES );
	float mean = 0.0;
	float squared_mean = 0.0;
	float uvStride = samples <= 1.0 ? 0.0 : 2.0 / ( samples - 1.0 );
	float uvStart = samples <= 1.0 ? 0.0 : - 1.0;
	for ( float i = 0.0; i < samples; i ++ ) {
		float uvOffset = uvStart + i * uvStride;
		#ifdef HORIZONTAL_PASS
			vec2 distribution = unpackRGBATo2Half( texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( uvOffset, 0.0 ) * radius ) / resolution ) );
			mean += distribution.x;
			squared_mean += distribution.y * distribution.y + distribution.x * distribution.x;
		#else
			float depth = unpackRGBAToDepth( texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( 0.0, uvOffset ) * radius ) / resolution ) );
			mean += depth;
			squared_mean += depth * depth;
		#endif
	}
	mean = mean / samples;
	squared_mean = squared_mean / samples;
	float std_dev = sqrt( squared_mean - mean * mean );
	gl_FragColor = pack2HalfToRGBA( vec2( mean, std_dev ) );
}`;function rx(n,e,t){let i=new zc;const r=new tt,a=new tt,o=new mt,s=new ex({depthPacking:jp}),l=new tx,c={},u=t.maxTextureSize,f={[jn]:Ft,[Ft]:jn,[wn]:wn},h=new Kn({defines:{VSM_SAMPLES:8},uniforms:{shadow_pass:{value:null},resolution:{value:new tt},radius:{value:4}},vertexShader:nx,fragmentShader:ix}),p=h.clone();p.defines.HORIZONTAL_PASS=1;const g=new Un;g.setAttribute("position",new ln(new Float32Array([-1,-1,.5,3,-1,.5,-1,3,.5]),3));const M=new Pn(g,h),m=this;this.enabled=!1,this.autoUpdate=!0,this.needsUpdate=!1,this.type=pc;let d=this.type;this.render=function(w,R,L){if(m.enabled===!1||m.autoUpdate===!1&&m.needsUpdate===!1||w.length===0)return;const E=n.getRenderTarget(),y=n.getActiveCubeFace(),C=n.getActiveMipmapLevel(),q=n.state;q.setBlending(Xn),q.buffers.color.setClear(1,1,1,1),q.buffers.depth.setTest(!0),q.setScissorTest(!1);const z=d!==Tn&&this.type===Tn,$=d===Tn&&this.type!==Tn;for(let J=0,V=w.length;J<V;J++){const ne=w[J],G=ne.shadow;if(G===void 0){console.warn("THREE.WebGLShadowMap:",ne,"has no shadow.");continue}if(G.autoUpdate===!1&&G.needsUpdate===!1)continue;r.copy(G.mapSize);const le=G.getFrameExtents();if(r.multiply(le),a.copy(G.mapSize),(r.x>u||r.y>u)&&(r.x>u&&(a.x=Math.floor(u/le.x),r.x=a.x*le.x,G.mapSize.x=a.x),r.y>u&&(a.y=Math.floor(u/le.y),r.y=a.y*le.y,G.mapSize.y=a.y)),G.map===null||z===!0||$===!0){const Ee=this.type!==Tn?{minFilter:on,magFilter:on}:{};G.map!==null&&G.map.dispose(),G.map=new fi(r.x,r.y,Ee),G.map.texture.name=ne.name+".shadowMap",G.camera.updateProjectionMatrix()}n.setRenderTarget(G.map),n.clear();const pe=G.getViewportCount();for(let Ee=0;Ee<pe;Ee++){const Oe=G.getViewport(Ee);o.set(a.x*Oe.x,a.y*Oe.y,a.x*Oe.z,a.y*Oe.w),q.viewport(o),G.updateMatrices(ne,Ee),i=G.getFrustum(),v(R,L,G.camera,ne,this.type)}G.isPointLightShadow!==!0&&this.type===Tn&&b(G,L),G.needsUpdate=!1}d=this.type,m.needsUpdate=!1,n.setRenderTarget(E,y,C)};function b(w,R){const L=e.update(M);h.defines.VSM_SAMPLES!==w.blurSamples&&(h.defines.VSM_SAMPLES=w.blurSamples,p.defines.VSM_SAMPLES=w.blurSamples,h.needsUpdate=!0,p.needsUpdate=!0),w.mapPass===null&&(w.mapPass=new fi(r.x,r.y)),h.uniforms.shadow_pass.value=w.map.texture,h.uniforms.resolution.value=w.mapSize,h.uniforms.radius.value=w.radius,n.setRenderTarget(w.mapPass),n.clear(),n.renderBufferDirect(R,null,L,h,M,null),p.uniforms.shadow_pass.value=w.mapPass.texture,p.uniforms.resolution.value=w.mapSize,p.uniforms.radius.value=w.radius,n.setRenderTarget(w.map),n.clear(),n.renderBufferDirect(R,null,L,p,M,null)}function T(w,R,L,E){let y=null;const C=L.isPointLight===!0?w.customDistanceMaterial:w.customDepthMaterial;if(C!==void 0)y=C;else if(y=L.isPointLight===!0?l:s,n.localClippingEnabled&&R.clipShadows===!0&&Array.isArray(R.clippingPlanes)&&R.clippingPlanes.length!==0||R.displacementMap&&R.displacementScale!==0||R.alphaMap&&R.alphaTest>0||R.map&&R.alphaTest>0){const q=y.uuid,z=R.uuid;let $=c[q];$===void 0&&($={},c[q]=$);let J=$[z];J===void 0&&(J=y.clone(),$[z]=J,R.addEventListener("dispose",D)),y=J}if(y.visible=R.visible,y.wireframe=R.wireframe,E===Tn?y.side=R.shadowSide!==null?R.shadowSide:R.side:y.side=R.shadowSide!==null?R.shadowSide:f[R.side],y.alphaMap=R.alphaMap,y.alphaTest=R.alphaTest,y.map=R.map,y.clipShadows=R.clipShadows,y.clippingPlanes=R.clippingPlanes,y.clipIntersection=R.clipIntersection,y.displacementMap=R.displacementMap,y.displacementScale=R.displacementScale,y.displacementBias=R.displacementBias,y.wireframeLinewidth=R.wireframeLinewidth,y.linewidth=R.linewidth,L.isPointLight===!0&&y.isMeshDistanceMaterial===!0){const q=n.properties.get(y);q.light=L}return y}function v(w,R,L,E,y){if(w.visible===!1)return;if(w.layers.test(R.layers)&&(w.isMesh||w.isLine||w.isPoints)&&(w.castShadow||w.receiveShadow&&y===Tn)&&(!w.frustumCulled||i.intersectsObject(w))){w.modelViewMatrix.multiplyMatrices(L.matrixWorldInverse,w.matrixWorld);const z=e.update(w),$=w.material;if(Array.isArray($)){const J=z.groups;for(let V=0,ne=J.length;V<ne;V++){const G=J[V],le=$[G.materialIndex];if(le&&le.visible){const pe=T(w,le,E,y);w.onBeforeShadow(n,w,R,L,z,pe,G),n.renderBufferDirect(L,null,z,pe,w,G),w.onAfterShadow(n,w,R,L,z,pe,G)}}}else if($.visible){const J=T(w,$,E,y);w.onBeforeShadow(n,w,R,L,z,J,null),n.renderBufferDirect(L,null,z,J,w,null),w.onAfterShadow(n,w,R,L,z,J,null)}}const q=w.children;for(let z=0,$=q.length;z<$;z++)v(q[z],R,L,E,y)}function D(w){w.target.removeEventListener("dispose",D);for(const L in c){const E=c[L],y=w.target.uuid;y in E&&(E[y].dispose(),delete E[y])}}}const ax={[Ms]:Ss,[ys]:Ts,[bs]:As,[Hi]:Es,[Ss]:Ms,[Ts]:ys,[As]:bs,[Es]:Hi};function sx(n,e){function t(){let P=!1;const oe=new mt;let H=null;const j=new mt(0,0,0,0);return{setMask:function(fe){H!==fe&&!P&&(n.colorMask(fe,fe,fe,fe),H=fe)},setLocked:function(fe){P=fe},setClear:function(fe,de,Le,ft,Et){Et===!0&&(fe*=ft,de*=ft,Le*=ft),oe.set(fe,de,Le,ft),j.equals(oe)===!1&&(n.clearColor(fe,de,Le,ft),j.copy(oe))},reset:function(){P=!1,H=null,j.set(-1,0,0,0)}}}function i(){let P=!1,oe=!1,H=null,j=null,fe=null;return{setReversed:function(de){if(oe!==de){const Le=e.get("EXT_clip_control");oe?Le.clipControlEXT(Le.LOWER_LEFT_EXT,Le.ZERO_TO_ONE_EXT):Le.clipControlEXT(Le.LOWER_LEFT_EXT,Le.NEGATIVE_ONE_TO_ONE_EXT);const ft=fe;fe=null,this.setClear(ft)}oe=de},getReversed:function(){return oe},setTest:function(de){de?ce(n.DEPTH_TEST):Re(n.DEPTH_TEST)},setMask:function(de){H!==de&&!P&&(n.depthMask(de),H=de)},setFunc:function(de){if(oe&&(de=ax[de]),j!==de){switch(de){case Ms:n.depthFunc(n.NEVER);break;case Ss:n.depthFunc(n.ALWAYS);break;case ys:n.depthFunc(n.LESS);break;case Hi:n.depthFunc(n.LEQUAL);break;case bs:n.depthFunc(n.EQUAL);break;case Es:n.depthFunc(n.GEQUAL);break;case Ts:n.depthFunc(n.GREATER);break;case As:n.depthFunc(n.NOTEQUAL);break;default:n.depthFunc(n.LEQUAL)}j=de}},setLocked:function(de){P=de},setClear:function(de){fe!==de&&(oe&&(de=1-de),n.clearDepth(de),fe=de)},reset:function(){P=!1,H=null,j=null,fe=null,oe=!1}}}function r(){let P=!1,oe=null,H=null,j=null,fe=null,de=null,Le=null,ft=null,Et=null;return{setTest:function(Ke){P||(Ke?ce(n.STENCIL_TEST):Re(n.STENCIL_TEST))},setMask:function(Ke){oe!==Ke&&!P&&(n.stencilMask(Ke),oe=Ke)},setFunc:function(Ke,Jt,gn){(H!==Ke||j!==Jt||fe!==gn)&&(n.stencilFunc(Ke,Jt,gn),H=Ke,j=Jt,fe=gn)},setOp:function(Ke,Jt,gn){(de!==Ke||Le!==Jt||ft!==gn)&&(n.stencilOp(Ke,Jt,gn),de=Ke,Le=Jt,ft=gn)},setLocked:function(Ke){P=Ke},setClear:function(Ke){Et!==Ke&&(n.clearStencil(Ke),Et=Ke)},reset:function(){P=!1,oe=null,H=null,j=null,fe=null,de=null,Le=null,ft=null,Et=null}}}const a=new t,o=new i,s=new r,l=new WeakMap,c=new WeakMap;let u={},f={},h=new WeakMap,p=[],g=null,M=!1,m=null,d=null,b=null,T=null,v=null,D=null,w=null,R=new Ze(0,0,0),L=0,E=!1,y=null,C=null,q=null,z=null,$=null;const J=n.getParameter(n.MAX_COMBINED_TEXTURE_IMAGE_UNITS);let V=!1,ne=0;const G=n.getParameter(n.VERSION);G.indexOf("WebGL")!==-1?(ne=parseFloat(/^WebGL (\d)/.exec(G)[1]),V=ne>=1):G.indexOf("OpenGL ES")!==-1&&(ne=parseFloat(/^OpenGL ES (\d)/.exec(G)[1]),V=ne>=2);let le=null,pe={};const Ee=n.getParameter(n.SCISSOR_BOX),Oe=n.getParameter(n.VIEWPORT),et=new mt().fromArray(Ee),X=new mt().fromArray(Oe);function ie(P,oe,H,j){const fe=new Uint8Array(4),de=n.createTexture();n.bindTexture(P,de),n.texParameteri(P,n.TEXTURE_MIN_FILTER,n.NEAREST),n.texParameteri(P,n.TEXTURE_MAG_FILTER,n.NEAREST);for(let Le=0;Le<H;Le++)P===n.TEXTURE_3D||P===n.TEXTURE_2D_ARRAY?n.texImage3D(oe,0,n.RGBA,1,1,j,0,n.RGBA,n.UNSIGNED_BYTE,fe):n.texImage2D(oe+Le,0,n.RGBA,1,1,0,n.RGBA,n.UNSIGNED_BYTE,fe);return de}const Se={};Se[n.TEXTURE_2D]=ie(n.TEXTURE_2D,n.TEXTURE_2D,1),Se[n.TEXTURE_CUBE_MAP]=ie(n.TEXTURE_CUBE_MAP,n.TEXTURE_CUBE_MAP_POSITIVE_X,6),Se[n.TEXTURE_2D_ARRAY]=ie(n.TEXTURE_2D_ARRAY,n.TEXTURE_2D_ARRAY,1,1),Se[n.TEXTURE_3D]=ie(n.TEXTURE_3D,n.TEXTURE_3D,1,1),a.setClear(0,0,0,1),o.setClear(1),s.setClear(0),ce(n.DEPTH_TEST),o.setFunc(Hi),ze(!1),He(Lo),ce(n.CULL_FACE),N(Xn);function ce(P){u[P]!==!0&&(n.enable(P),u[P]=!0)}function Re(P){u[P]!==!1&&(n.disable(P),u[P]=!1)}function De(P,oe){return f[P]!==oe?(n.bindFramebuffer(P,oe),f[P]=oe,P===n.DRAW_FRAMEBUFFER&&(f[n.FRAMEBUFFER]=oe),P===n.FRAMEBUFFER&&(f[n.DRAW_FRAMEBUFFER]=oe),!0):!1}function Be(P,oe){let H=p,j=!1;if(P){H=h.get(oe),H===void 0&&(H=[],h.set(oe,H));const fe=P.textures;if(H.length!==fe.length||H[0]!==n.COLOR_ATTACHMENT0){for(let de=0,Le=fe.length;de<Le;de++)H[de]=n.COLOR_ATTACHMENT0+de;H.length=fe.length,j=!0}}else H[0]!==n.BACK&&(H[0]=n.BACK,j=!0);j&&n.drawBuffers(H)}function ut(P){return g!==P?(n.useProgram(P),g=P,!0):!1}const We={[oi]:n.FUNC_ADD,[Sp]:n.FUNC_SUBTRACT,[yp]:n.FUNC_REVERSE_SUBTRACT};We[bp]=n.MIN,We[Ep]=n.MAX;const pt={[Tp]:n.ZERO,[Ap]:n.ONE,[wp]:n.SRC_COLOR,[_s]:n.SRC_ALPHA,[Ip]:n.SRC_ALPHA_SATURATE,[Dp]:n.DST_COLOR,[Cp]:n.DST_ALPHA,[Rp]:n.ONE_MINUS_SRC_COLOR,[xs]:n.ONE_MINUS_SRC_ALPHA,[Lp]:n.ONE_MINUS_DST_COLOR,[Pp]:n.ONE_MINUS_DST_ALPHA,[Up]:n.CONSTANT_COLOR,[Np]:n.ONE_MINUS_CONSTANT_COLOR,[Fp]:n.CONSTANT_ALPHA,[Op]:n.ONE_MINUS_CONSTANT_ALPHA};function N(P,oe,H,j,fe,de,Le,ft,Et,Ke){if(P===Xn){M===!0&&(Re(n.BLEND),M=!1);return}if(M===!1&&(ce(n.BLEND),M=!0),P!==Mp){if(P!==m||Ke!==E){if((d!==oi||v!==oi)&&(n.blendEquation(n.FUNC_ADD),d=oi,v=oi),Ke)switch(P){case Bi:n.blendFuncSeparate(n.ONE,n.ONE_MINUS_SRC_ALPHA,n.ONE,n.ONE_MINUS_SRC_ALPHA);break;case Io:n.blendFunc(n.ONE,n.ONE);break;case Uo:n.blendFuncSeparate(n.ZERO,n.ONE_MINUS_SRC_COLOR,n.ZERO,n.ONE);break;case No:n.blendFuncSeparate(n.ZERO,n.SRC_COLOR,n.ZERO,n.SRC_ALPHA);break;default:console.error("THREE.WebGLState: Invalid blending: ",P);break}else switch(P){case Bi:n.blendFuncSeparate(n.SRC_ALPHA,n.ONE_MINUS_SRC_ALPHA,n.ONE,n.ONE_MINUS_SRC_ALPHA);break;case Io:n.blendFunc(n.SRC_ALPHA,n.ONE);break;case Uo:n.blendFuncSeparate(n.ZERO,n.ONE_MINUS_SRC_COLOR,n.ZERO,n.ONE);break;case No:n.blendFunc(n.ZERO,n.SRC_COLOR);break;default:console.error("THREE.WebGLState: Invalid blending: ",P);break}b=null,T=null,D=null,w=null,R.set(0,0,0),L=0,m=P,E=Ke}return}fe=fe||oe,de=de||H,Le=Le||j,(oe!==d||fe!==v)&&(n.blendEquationSeparate(We[oe],We[fe]),d=oe,v=fe),(H!==b||j!==T||de!==D||Le!==w)&&(n.blendFuncSeparate(pt[H],pt[j],pt[de],pt[Le]),b=H,T=j,D=de,w=Le),(ft.equals(R)===!1||Et!==L)&&(n.blendColor(ft.r,ft.g,ft.b,Et),R.copy(ft),L=Et),m=P,E=!1}function Xt(P,oe){P.side===wn?Re(n.CULL_FACE):ce(n.CULL_FACE);let H=P.side===Ft;oe&&(H=!H),ze(H),P.blending===Bi&&P.transparent===!1?N(Xn):N(P.blending,P.blendEquation,P.blendSrc,P.blendDst,P.blendEquationAlpha,P.blendSrcAlpha,P.blendDstAlpha,P.blendColor,P.blendAlpha,P.premultipliedAlpha),o.setFunc(P.depthFunc),o.setTest(P.depthTest),o.setMask(P.depthWrite),a.setMask(P.colorWrite);const j=P.stencilWrite;s.setTest(j),j&&(s.setMask(P.stencilWriteMask),s.setFunc(P.stencilFunc,P.stencilRef,P.stencilFuncMask),s.setOp(P.stencilFail,P.stencilZFail,P.stencilZPass)),at(P.polygonOffset,P.polygonOffsetFactor,P.polygonOffsetUnits),P.alphaToCoverage===!0?ce(n.SAMPLE_ALPHA_TO_COVERAGE):Re(n.SAMPLE_ALPHA_TO_COVERAGE)}function ze(P){y!==P&&(P?n.frontFace(n.CW):n.frontFace(n.CCW),y=P)}function He(P){P!==vp?(ce(n.CULL_FACE),P!==C&&(P===Lo?n.cullFace(n.BACK):P===_p?n.cullFace(n.FRONT):n.cullFace(n.FRONT_AND_BACK))):Re(n.CULL_FACE),C=P}function Ae(P){P!==q&&(V&&n.lineWidth(P),q=P)}function at(P,oe,H){P?(ce(n.POLYGON_OFFSET_FILL),(z!==oe||$!==H)&&(n.polygonOffset(oe,H),z=oe,$=H)):Re(n.POLYGON_OFFSET_FILL)}function Te(P){P?ce(n.SCISSOR_TEST):Re(n.SCISSOR_TEST)}function A(P){P===void 0&&(P=n.TEXTURE0+J-1),le!==P&&(n.activeTexture(P),le=P)}function _(P,oe,H){H===void 0&&(le===null?H=n.TEXTURE0+J-1:H=le);let j=pe[H];j===void 0&&(j={type:void 0,texture:void 0},pe[H]=j),(j.type!==P||j.texture!==oe)&&(le!==H&&(n.activeTexture(H),le=H),n.bindTexture(P,oe||Se[P]),j.type=P,j.texture=oe)}function F(){const P=pe[le];P!==void 0&&P.type!==void 0&&(n.bindTexture(P.type,null),P.type=void 0,P.texture=void 0)}function Y(){try{n.compressedTexImage2D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function Z(){try{n.compressedTexImage3D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function W(){try{n.texSubImage2D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function ye(){try{n.texSubImage3D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function ue(){try{n.compressedTexSubImage2D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function me(){try{n.compressedTexSubImage3D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function $e(){try{n.texStorage2D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function Q(){try{n.texStorage3D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function ge(){try{n.texImage2D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function we(){try{n.texImage3D.apply(n,arguments)}catch(P){console.error("THREE.WebGLState:",P)}}function Ce(P){et.equals(P)===!1&&(n.scissor(P.x,P.y,P.z,P.w),et.copy(P))}function ve(P){X.equals(P)===!1&&(n.viewport(P.x,P.y,P.z,P.w),X.copy(P))}function Ge(P,oe){let H=c.get(oe);H===void 0&&(H=new WeakMap,c.set(oe,H));let j=H.get(P);j===void 0&&(j=n.getUniformBlockIndex(oe,P.name),H.set(P,j))}function Ne(P,oe){const j=c.get(oe).get(P);l.get(oe)!==j&&(n.uniformBlockBinding(oe,j,P.__bindingPointIndex),l.set(oe,j))}function nt(){n.disable(n.BLEND),n.disable(n.CULL_FACE),n.disable(n.DEPTH_TEST),n.disable(n.POLYGON_OFFSET_FILL),n.disable(n.SCISSOR_TEST),n.disable(n.STENCIL_TEST),n.disable(n.SAMPLE_ALPHA_TO_COVERAGE),n.blendEquation(n.FUNC_ADD),n.blendFunc(n.ONE,n.ZERO),n.blendFuncSeparate(n.ONE,n.ZERO,n.ONE,n.ZERO),n.blendColor(0,0,0,0),n.colorMask(!0,!0,!0,!0),n.clearColor(0,0,0,0),n.depthMask(!0),n.depthFunc(n.LESS),o.setReversed(!1),n.clearDepth(1),n.stencilMask(4294967295),n.stencilFunc(n.ALWAYS,0,4294967295),n.stencilOp(n.KEEP,n.KEEP,n.KEEP),n.clearStencil(0),n.cullFace(n.BACK),n.frontFace(n.CCW),n.polygonOffset(0,0),n.activeTexture(n.TEXTURE0),n.bindFramebuffer(n.FRAMEBUFFER,null),n.bindFramebuffer(n.DRAW_FRAMEBUFFER,null),n.bindFramebuffer(n.READ_FRAMEBUFFER,null),n.useProgram(null),n.lineWidth(1),n.scissor(0,0,n.canvas.width,n.canvas.height),n.viewport(0,0,n.canvas.width,n.canvas.height),u={},le=null,pe={},f={},h=new WeakMap,p=[],g=null,M=!1,m=null,d=null,b=null,T=null,v=null,D=null,w=null,R=new Ze(0,0,0),L=0,E=!1,y=null,C=null,q=null,z=null,$=null,et.set(0,0,n.canvas.width,n.canvas.height),X.set(0,0,n.canvas.width,n.canvas.height),a.reset(),o.reset(),s.reset()}return{buffers:{color:a,depth:o,stencil:s},enable:ce,disable:Re,bindFramebuffer:De,drawBuffers:Be,useProgram:ut,setBlending:N,setMaterial:Xt,setFlipSided:ze,setCullFace:He,setLineWidth:Ae,setPolygonOffset:at,setScissorTest:Te,activeTexture:A,bindTexture:_,unbindTexture:F,compressedTexImage2D:Y,compressedTexImage3D:Z,texImage2D:ge,texImage3D:we,updateUBOMapping:Ge,uniformBlockBinding:Ne,texStorage2D:$e,texStorage3D:Q,texSubImage2D:W,texSubImage3D:ye,compressedTexSubImage2D:ue,compressedTexSubImage3D:me,scissor:Ce,viewport:ve,reset:nt}}function Cl(n,e,t,i){const r=ox(i);switch(t){case Mc:return n*e;case yc:return n*e;case bc:return n*e*2;case Ec:return n*e/r.components*r.byteLength;case go:return n*e/r.components*r.byteLength;case Tc:return n*e*2/r.components*r.byteLength;case vo:return n*e*2/r.components*r.byteLength;case Sc:return n*e*3/r.components*r.byteLength;case sn:return n*e*4/r.components*r.byteLength;case _o:return n*e*4/r.components*r.byteLength;case na:case ia:return Math.floor((n+3)/4)*Math.floor((e+3)/4)*8;case ra:case aa:return Math.floor((n+3)/4)*Math.floor((e+3)/4)*16;case Ls:case Us:return Math.max(n,16)*Math.max(e,8)/4;case Ds:case Is:return Math.max(n,8)*Math.max(e,8)/2;case Ns:case Fs:return Math.floor((n+3)/4)*Math.floor((e+3)/4)*8;case Os:return Math.floor((n+3)/4)*Math.floor((e+3)/4)*16;case Bs:return Math.floor((n+3)/4)*Math.floor((e+3)/4)*16;case ks:return Math.floor((n+4)/5)*Math.floor((e+3)/4)*16;case zs:return Math.floor((n+4)/5)*Math.floor((e+4)/5)*16;case Hs:return Math.floor((n+5)/6)*Math.floor((e+4)/5)*16;case Gs:return Math.floor((n+5)/6)*Math.floor((e+5)/6)*16;case Vs:return Math.floor((n+7)/8)*Math.floor((e+4)/5)*16;case Ws:return Math.floor((n+7)/8)*Math.floor((e+5)/6)*16;case $s:return Math.floor((n+7)/8)*Math.floor((e+7)/8)*16;case Xs:return Math.floor((n+9)/10)*Math.floor((e+4)/5)*16;case qs:return Math.floor((n+9)/10)*Math.floor((e+5)/6)*16;case Ys:return Math.floor((n+9)/10)*Math.floor((e+7)/8)*16;case js:return Math.floor((n+9)/10)*Math.floor((e+9)/10)*16;case Ks:return Math.floor((n+11)/12)*Math.floor((e+9)/10)*16;case Zs:return Math.floor((n+11)/12)*Math.floor((e+11)/12)*16;case sa:case Js:case Qs:return Math.ceil(n/4)*Math.ceil(e/4)*16;case Ac:case eo:return Math.ceil(n/4)*Math.ceil(e/4)*8;case to:case no:return Math.ceil(n/4)*Math.ceil(e/4)*16}throw new Error(`Unable to determine texture byte length for ${t} format.`)}function ox(n){switch(n){case Ln:case vc:return{byteLength:1,components:1};case gr:case _c:case xr:return{byteLength:2,components:1};case po:case mo:return{byteLength:2,components:4};case hi:case fo:case Rn:return{byteLength:4,components:1};case xc:return{byteLength:4,components:3}}throw new Error(`Unknown texture type ${n}.`)}function lx(n,e,t,i,r,a,o){const s=e.has("WEBGL_multisampled_render_to_texture")?e.get("WEBGL_multisampled_render_to_texture"):null,l=typeof navigator>"u"?!1:/OculusBrowser/g.test(navigator.userAgent),c=new tt,u=new WeakMap;let f;const h=new WeakMap;let p=!1;try{p=typeof OffscreenCanvas<"u"&&new OffscreenCanvas(1,1).getContext("2d")!==null}catch{}function g(A,_){return p?new OffscreenCanvas(A,_):pa("canvas")}function M(A,_,F){let Y=1;const Z=Te(A);if((Z.width>F||Z.height>F)&&(Y=F/Math.max(Z.width,Z.height)),Y<1)if(typeof HTMLImageElement<"u"&&A instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&A instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&A instanceof ImageBitmap||typeof VideoFrame<"u"&&A instanceof VideoFrame){const W=Math.floor(Y*Z.width),ye=Math.floor(Y*Z.height);f===void 0&&(f=g(W,ye));const ue=_?g(W,ye):f;return ue.width=W,ue.height=ye,ue.getContext("2d").drawImage(A,0,0,W,ye),console.warn("THREE.WebGLRenderer: Texture has been resized from ("+Z.width+"x"+Z.height+") to ("+W+"x"+ye+")."),ue}else return"data"in A&&console.warn("THREE.WebGLRenderer: Image in DataTexture is too big ("+Z.width+"x"+Z.height+")."),A;return A}function m(A){return A.generateMipmaps}function d(A){n.generateMipmap(A)}function b(A){return A.isWebGLCubeRenderTarget?n.TEXTURE_CUBE_MAP:A.isWebGL3DRenderTarget?n.TEXTURE_3D:A.isWebGLArrayRenderTarget||A.isCompressedArrayTexture?n.TEXTURE_2D_ARRAY:n.TEXTURE_2D}function T(A,_,F,Y,Z=!1){if(A!==null){if(n[A]!==void 0)return n[A];console.warn("THREE.WebGLRenderer: Attempt to use non-existing WebGL internal format '"+A+"'")}let W=_;if(_===n.RED&&(F===n.FLOAT&&(W=n.R32F),F===n.HALF_FLOAT&&(W=n.R16F),F===n.UNSIGNED_BYTE&&(W=n.R8)),_===n.RED_INTEGER&&(F===n.UNSIGNED_BYTE&&(W=n.R8UI),F===n.UNSIGNED_SHORT&&(W=n.R16UI),F===n.UNSIGNED_INT&&(W=n.R32UI),F===n.BYTE&&(W=n.R8I),F===n.SHORT&&(W=n.R16I),F===n.INT&&(W=n.R32I)),_===n.RG&&(F===n.FLOAT&&(W=n.RG32F),F===n.HALF_FLOAT&&(W=n.RG16F),F===n.UNSIGNED_BYTE&&(W=n.RG8)),_===n.RG_INTEGER&&(F===n.UNSIGNED_BYTE&&(W=n.RG8UI),F===n.UNSIGNED_SHORT&&(W=n.RG16UI),F===n.UNSIGNED_INT&&(W=n.RG32UI),F===n.BYTE&&(W=n.RG8I),F===n.SHORT&&(W=n.RG16I),F===n.INT&&(W=n.RG32I)),_===n.RGB_INTEGER&&(F===n.UNSIGNED_BYTE&&(W=n.RGB8UI),F===n.UNSIGNED_SHORT&&(W=n.RGB16UI),F===n.UNSIGNED_INT&&(W=n.RGB32UI),F===n.BYTE&&(W=n.RGB8I),F===n.SHORT&&(W=n.RGB16I),F===n.INT&&(W=n.RGB32I)),_===n.RGBA_INTEGER&&(F===n.UNSIGNED_BYTE&&(W=n.RGBA8UI),F===n.UNSIGNED_SHORT&&(W=n.RGBA16UI),F===n.UNSIGNED_INT&&(W=n.RGBA32UI),F===n.BYTE&&(W=n.RGBA8I),F===n.SHORT&&(W=n.RGBA16I),F===n.INT&&(W=n.RGBA32I)),_===n.RGB&&F===n.UNSIGNED_INT_5_9_9_9_REV&&(W=n.RGB9_E5),_===n.RGBA){const ye=Z?Sa:Xe.getTransfer(Y);F===n.FLOAT&&(W=n.RGBA32F),F===n.HALF_FLOAT&&(W=n.RGBA16F),F===n.UNSIGNED_BYTE&&(W=ye===Je?n.SRGB8_ALPHA8:n.RGBA8),F===n.UNSIGNED_SHORT_4_4_4_4&&(W=n.RGBA4),F===n.UNSIGNED_SHORT_5_5_5_1&&(W=n.RGB5_A1)}return(W===n.R16F||W===n.R32F||W===n.RG16F||W===n.RG32F||W===n.RGBA16F||W===n.RGBA32F)&&e.get("EXT_color_buffer_float"),W}function v(A,_){let F;return A?_===null||_===hi||_===Wi?F=n.DEPTH24_STENCIL8:_===Rn?F=n.DEPTH32F_STENCIL8:_===gr&&(F=n.DEPTH24_STENCIL8,console.warn("DepthTexture: 16 bit depth attachment is not supported with stencil. Using 24-bit attachment.")):_===null||_===hi||_===Wi?F=n.DEPTH_COMPONENT24:_===Rn?F=n.DEPTH_COMPONENT32F:_===gr&&(F=n.DEPTH_COMPONENT16),F}function D(A,_){return m(A)===!0||A.isFramebufferTexture&&A.minFilter!==on&&A.minFilter!==mn?Math.log2(Math.max(_.width,_.height))+1:A.mipmaps!==void 0&&A.mipmaps.length>0?A.mipmaps.length:A.isCompressedTexture&&Array.isArray(A.image)?_.mipmaps.length:1}function w(A){const _=A.target;_.removeEventListener("dispose",w),L(_),_.isVideoTexture&&u.delete(_)}function R(A){const _=A.target;_.removeEventListener("dispose",R),y(_)}function L(A){const _=i.get(A);if(_.__webglInit===void 0)return;const F=A.source,Y=h.get(F);if(Y){const Z=Y[_.__cacheKey];Z.usedTimes--,Z.usedTimes===0&&E(A),Object.keys(Y).length===0&&h.delete(F)}i.remove(A)}function E(A){const _=i.get(A);n.deleteTexture(_.__webglTexture);const F=A.source,Y=h.get(F);delete Y[_.__cacheKey],o.memory.textures--}function y(A){const _=i.get(A);if(A.depthTexture&&(A.depthTexture.dispose(),i.remove(A.depthTexture)),A.isWebGLCubeRenderTarget)for(let Y=0;Y<6;Y++){if(Array.isArray(_.__webglFramebuffer[Y]))for(let Z=0;Z<_.__webglFramebuffer[Y].length;Z++)n.deleteFramebuffer(_.__webglFramebuffer[Y][Z]);else n.deleteFramebuffer(_.__webglFramebuffer[Y]);_.__webglDepthbuffer&&n.deleteRenderbuffer(_.__webglDepthbuffer[Y])}else{if(Array.isArray(_.__webglFramebuffer))for(let Y=0;Y<_.__webglFramebuffer.length;Y++)n.deleteFramebuffer(_.__webglFramebuffer[Y]);else n.deleteFramebuffer(_.__webglFramebuffer);if(_.__webglDepthbuffer&&n.deleteRenderbuffer(_.__webglDepthbuffer),_.__webglMultisampledFramebuffer&&n.deleteFramebuffer(_.__webglMultisampledFramebuffer),_.__webglColorRenderbuffer)for(let Y=0;Y<_.__webglColorRenderbuffer.length;Y++)_.__webglColorRenderbuffer[Y]&&n.deleteRenderbuffer(_.__webglColorRenderbuffer[Y]);_.__webglDepthRenderbuffer&&n.deleteRenderbuffer(_.__webglDepthRenderbuffer)}const F=A.textures;for(let Y=0,Z=F.length;Y<Z;Y++){const W=i.get(F[Y]);W.__webglTexture&&(n.deleteTexture(W.__webglTexture),o.memory.textures--),i.remove(F[Y])}i.remove(A)}let C=0;function q(){C=0}function z(){const A=C;return A>=r.maxTextures&&console.warn("THREE.WebGLTextures: Trying to use "+A+" texture units while this GPU supports only "+r.maxTextures),C+=1,A}function $(A){const _=[];return _.push(A.wrapS),_.push(A.wrapT),_.push(A.wrapR||0),_.push(A.magFilter),_.push(A.minFilter),_.push(A.anisotropy),_.push(A.internalFormat),_.push(A.format),_.push(A.type),_.push(A.generateMipmaps),_.push(A.premultiplyAlpha),_.push(A.flipY),_.push(A.unpackAlignment),_.push(A.colorSpace),_.join()}function J(A,_){const F=i.get(A);if(A.isVideoTexture&&Ae(A),A.isRenderTargetTexture===!1&&A.version>0&&F.__version!==A.version){const Y=A.image;if(Y===null)console.warn("THREE.WebGLRenderer: Texture marked for update but no image data found.");else if(Y.complete===!1)console.warn("THREE.WebGLRenderer: Texture marked for update but image is incomplete");else{X(F,A,_);return}}t.bindTexture(n.TEXTURE_2D,F.__webglTexture,n.TEXTURE0+_)}function V(A,_){const F=i.get(A);if(A.version>0&&F.__version!==A.version){X(F,A,_);return}t.bindTexture(n.TEXTURE_2D_ARRAY,F.__webglTexture,n.TEXTURE0+_)}function ne(A,_){const F=i.get(A);if(A.version>0&&F.__version!==A.version){X(F,A,_);return}t.bindTexture(n.TEXTURE_3D,F.__webglTexture,n.TEXTURE0+_)}function G(A,_){const F=i.get(A);if(A.version>0&&F.__version!==A.version){ie(F,A,_);return}t.bindTexture(n.TEXTURE_CUBE_MAP,F.__webglTexture,n.TEXTURE0+_)}const le={[Cs]:n.REPEAT,[ci]:n.CLAMP_TO_EDGE,[Ps]:n.MIRRORED_REPEAT},pe={[on]:n.NEAREST,[qp]:n.NEAREST_MIPMAP_NEAREST,[Pr]:n.NEAREST_MIPMAP_LINEAR,[mn]:n.LINEAR,[Ca]:n.LINEAR_MIPMAP_NEAREST,[ui]:n.LINEAR_MIPMAP_LINEAR},Ee={[Jp]:n.NEVER,[rm]:n.ALWAYS,[Qp]:n.LESS,[wc]:n.LEQUAL,[em]:n.EQUAL,[im]:n.GEQUAL,[tm]:n.GREATER,[nm]:n.NOTEQUAL};function Oe(A,_){if(_.type===Rn&&e.has("OES_texture_float_linear")===!1&&(_.magFilter===mn||_.magFilter===Ca||_.magFilter===Pr||_.magFilter===ui||_.minFilter===mn||_.minFilter===Ca||_.minFilter===Pr||_.minFilter===ui)&&console.warn("THREE.WebGLRenderer: Unable to use linear filtering with floating point textures. OES_texture_float_linear not supported on this device."),n.texParameteri(A,n.TEXTURE_WRAP_S,le[_.wrapS]),n.texParameteri(A,n.TEXTURE_WRAP_T,le[_.wrapT]),(A===n.TEXTURE_3D||A===n.TEXTURE_2D_ARRAY)&&n.texParameteri(A,n.TEXTURE_WRAP_R,le[_.wrapR]),n.texParameteri(A,n.TEXTURE_MAG_FILTER,pe[_.magFilter]),n.texParameteri(A,n.TEXTURE_MIN_FILTER,pe[_.minFilter]),_.compareFunction&&(n.texParameteri(A,n.TEXTURE_COMPARE_MODE,n.COMPARE_REF_TO_TEXTURE),n.texParameteri(A,n.TEXTURE_COMPARE_FUNC,Ee[_.compareFunction])),e.has("EXT_texture_filter_anisotropic")===!0){if(_.magFilter===on||_.minFilter!==Pr&&_.minFilter!==ui||_.type===Rn&&e.has("OES_texture_float_linear")===!1)return;if(_.anisotropy>1||i.get(_).__currentAnisotropy){const F=e.get("EXT_texture_filter_anisotropic");n.texParameterf(A,F.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(_.anisotropy,r.getMaxAnisotropy())),i.get(_).__currentAnisotropy=_.anisotropy}}}function et(A,_){let F=!1;A.__webglInit===void 0&&(A.__webglInit=!0,_.addEventListener("dispose",w));const Y=_.source;let Z=h.get(Y);Z===void 0&&(Z={},h.set(Y,Z));const W=$(_);if(W!==A.__cacheKey){Z[W]===void 0&&(Z[W]={texture:n.createTexture(),usedTimes:0},o.memory.textures++,F=!0),Z[W].usedTimes++;const ye=Z[A.__cacheKey];ye!==void 0&&(Z[A.__cacheKey].usedTimes--,ye.usedTimes===0&&E(_)),A.__cacheKey=W,A.__webglTexture=Z[W].texture}return F}function X(A,_,F){let Y=n.TEXTURE_2D;(_.isDataArrayTexture||_.isCompressedArrayTexture)&&(Y=n.TEXTURE_2D_ARRAY),_.isData3DTexture&&(Y=n.TEXTURE_3D);const Z=et(A,_),W=_.source;t.bindTexture(Y,A.__webglTexture,n.TEXTURE0+F);const ye=i.get(W);if(W.version!==ye.__version||Z===!0){t.activeTexture(n.TEXTURE0+F);const ue=Xe.getPrimaries(Xe.workingColorSpace),me=_.colorSpace===Wn?null:Xe.getPrimaries(_.colorSpace),$e=_.colorSpace===Wn||ue===me?n.NONE:n.BROWSER_DEFAULT_WEBGL;n.pixelStorei(n.UNPACK_FLIP_Y_WEBGL,_.flipY),n.pixelStorei(n.UNPACK_PREMULTIPLY_ALPHA_WEBGL,_.premultiplyAlpha),n.pixelStorei(n.UNPACK_ALIGNMENT,_.unpackAlignment),n.pixelStorei(n.UNPACK_COLORSPACE_CONVERSION_WEBGL,$e);let Q=M(_.image,!1,r.maxTextureSize);Q=at(_,Q);const ge=a.convert(_.format,_.colorSpace),we=a.convert(_.type);let Ce=T(_.internalFormat,ge,we,_.colorSpace,_.isVideoTexture);Oe(Y,_);let ve;const Ge=_.mipmaps,Ne=_.isVideoTexture!==!0,nt=ye.__version===void 0||Z===!0,P=W.dataReady,oe=D(_,Q);if(_.isDepthTexture)Ce=v(_.format===$i,_.type),nt&&(Ne?t.texStorage2D(n.TEXTURE_2D,1,Ce,Q.width,Q.height):t.texImage2D(n.TEXTURE_2D,0,Ce,Q.width,Q.height,0,ge,we,null));else if(_.isDataTexture)if(Ge.length>0){Ne&&nt&&t.texStorage2D(n.TEXTURE_2D,oe,Ce,Ge[0].width,Ge[0].height);for(let H=0,j=Ge.length;H<j;H++)ve=Ge[H],Ne?P&&t.texSubImage2D(n.TEXTURE_2D,H,0,0,ve.width,ve.height,ge,we,ve.data):t.texImage2D(n.TEXTURE_2D,H,Ce,ve.width,ve.height,0,ge,we,ve.data);_.generateMipmaps=!1}else Ne?(nt&&t.texStorage2D(n.TEXTURE_2D,oe,Ce,Q.width,Q.height),P&&t.texSubImage2D(n.TEXTURE_2D,0,0,0,Q.width,Q.height,ge,we,Q.data)):t.texImage2D(n.TEXTURE_2D,0,Ce,Q.width,Q.height,0,ge,we,Q.data);else if(_.isCompressedTexture)if(_.isCompressedArrayTexture){Ne&&nt&&t.texStorage3D(n.TEXTURE_2D_ARRAY,oe,Ce,Ge[0].width,Ge[0].height,Q.depth);for(let H=0,j=Ge.length;H<j;H++)if(ve=Ge[H],_.format!==sn)if(ge!==null)if(Ne){if(P)if(_.layerUpdates.size>0){const fe=Cl(ve.width,ve.height,_.format,_.type);for(const de of _.layerUpdates){const Le=ve.data.subarray(de*fe/ve.data.BYTES_PER_ELEMENT,(de+1)*fe/ve.data.BYTES_PER_ELEMENT);t.compressedTexSubImage3D(n.TEXTURE_2D_ARRAY,H,0,0,de,ve.width,ve.height,1,ge,Le)}_.clearLayerUpdates()}else t.compressedTexSubImage3D(n.TEXTURE_2D_ARRAY,H,0,0,0,ve.width,ve.height,Q.depth,ge,ve.data)}else t.compressedTexImage3D(n.TEXTURE_2D_ARRAY,H,Ce,ve.width,ve.height,Q.depth,0,ve.data,0,0);else console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()");else Ne?P&&t.texSubImage3D(n.TEXTURE_2D_ARRAY,H,0,0,0,ve.width,ve.height,Q.depth,ge,we,ve.data):t.texImage3D(n.TEXTURE_2D_ARRAY,H,Ce,ve.width,ve.height,Q.depth,0,ge,we,ve.data)}else{Ne&&nt&&t.texStorage2D(n.TEXTURE_2D,oe,Ce,Ge[0].width,Ge[0].height);for(let H=0,j=Ge.length;H<j;H++)ve=Ge[H],_.format!==sn?ge!==null?Ne?P&&t.compressedTexSubImage2D(n.TEXTURE_2D,H,0,0,ve.width,ve.height,ge,ve.data):t.compressedTexImage2D(n.TEXTURE_2D,H,Ce,ve.width,ve.height,0,ve.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()"):Ne?P&&t.texSubImage2D(n.TEXTURE_2D,H,0,0,ve.width,ve.height,ge,we,ve.data):t.texImage2D(n.TEXTURE_2D,H,Ce,ve.width,ve.height,0,ge,we,ve.data)}else if(_.isDataArrayTexture)if(Ne){if(nt&&t.texStorage3D(n.TEXTURE_2D_ARRAY,oe,Ce,Q.width,Q.height,Q.depth),P)if(_.layerUpdates.size>0){const H=Cl(Q.width,Q.height,_.format,_.type);for(const j of _.layerUpdates){const fe=Q.data.subarray(j*H/Q.data.BYTES_PER_ELEMENT,(j+1)*H/Q.data.BYTES_PER_ELEMENT);t.texSubImage3D(n.TEXTURE_2D_ARRAY,0,0,0,j,Q.width,Q.height,1,ge,we,fe)}_.clearLayerUpdates()}else t.texSubImage3D(n.TEXTURE_2D_ARRAY,0,0,0,0,Q.width,Q.height,Q.depth,ge,we,Q.data)}else t.texImage3D(n.TEXTURE_2D_ARRAY,0,Ce,Q.width,Q.height,Q.depth,0,ge,we,Q.data);else if(_.isData3DTexture)Ne?(nt&&t.texStorage3D(n.TEXTURE_3D,oe,Ce,Q.width,Q.height,Q.depth),P&&t.texSubImage3D(n.TEXTURE_3D,0,0,0,0,Q.width,Q.height,Q.depth,ge,we,Q.data)):t.texImage3D(n.TEXTURE_3D,0,Ce,Q.width,Q.height,Q.depth,0,ge,we,Q.data);else if(_.isFramebufferTexture){if(nt)if(Ne)t.texStorage2D(n.TEXTURE_2D,oe,Ce,Q.width,Q.height);else{let H=Q.width,j=Q.height;for(let fe=0;fe<oe;fe++)t.texImage2D(n.TEXTURE_2D,fe,Ce,H,j,0,ge,we,null),H>>=1,j>>=1}}else if(Ge.length>0){if(Ne&&nt){const H=Te(Ge[0]);t.texStorage2D(n.TEXTURE_2D,oe,Ce,H.width,H.height)}for(let H=0,j=Ge.length;H<j;H++)ve=Ge[H],Ne?P&&t.texSubImage2D(n.TEXTURE_2D,H,0,0,ge,we,ve):t.texImage2D(n.TEXTURE_2D,H,Ce,ge,we,ve);_.generateMipmaps=!1}else if(Ne){if(nt){const H=Te(Q);t.texStorage2D(n.TEXTURE_2D,oe,Ce,H.width,H.height)}P&&t.texSubImage2D(n.TEXTURE_2D,0,0,0,ge,we,Q)}else t.texImage2D(n.TEXTURE_2D,0,Ce,ge,we,Q);m(_)&&d(Y),ye.__version=W.version,_.onUpdate&&_.onUpdate(_)}A.__version=_.version}function ie(A,_,F){if(_.image.length!==6)return;const Y=et(A,_),Z=_.source;t.bindTexture(n.TEXTURE_CUBE_MAP,A.__webglTexture,n.TEXTURE0+F);const W=i.get(Z);if(Z.version!==W.__version||Y===!0){t.activeTexture(n.TEXTURE0+F);const ye=Xe.getPrimaries(Xe.workingColorSpace),ue=_.colorSpace===Wn?null:Xe.getPrimaries(_.colorSpace),me=_.colorSpace===Wn||ye===ue?n.NONE:n.BROWSER_DEFAULT_WEBGL;n.pixelStorei(n.UNPACK_FLIP_Y_WEBGL,_.flipY),n.pixelStorei(n.UNPACK_PREMULTIPLY_ALPHA_WEBGL,_.premultiplyAlpha),n.pixelStorei(n.UNPACK_ALIGNMENT,_.unpackAlignment),n.pixelStorei(n.UNPACK_COLORSPACE_CONVERSION_WEBGL,me);const $e=_.isCompressedTexture||_.image[0].isCompressedTexture,Q=_.image[0]&&_.image[0].isDataTexture,ge=[];for(let j=0;j<6;j++)!$e&&!Q?ge[j]=M(_.image[j],!0,r.maxCubemapSize):ge[j]=Q?_.image[j].image:_.image[j],ge[j]=at(_,ge[j]);const we=ge[0],Ce=a.convert(_.format,_.colorSpace),ve=a.convert(_.type),Ge=T(_.internalFormat,Ce,ve,_.colorSpace),Ne=_.isVideoTexture!==!0,nt=W.__version===void 0||Y===!0,P=Z.dataReady;let oe=D(_,we);Oe(n.TEXTURE_CUBE_MAP,_);let H;if($e){Ne&&nt&&t.texStorage2D(n.TEXTURE_CUBE_MAP,oe,Ge,we.width,we.height);for(let j=0;j<6;j++){H=ge[j].mipmaps;for(let fe=0;fe<H.length;fe++){const de=H[fe];_.format!==sn?Ce!==null?Ne?P&&t.compressedTexSubImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe,0,0,de.width,de.height,Ce,de.data):t.compressedTexImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe,Ge,de.width,de.height,0,de.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .setTextureCube()"):Ne?P&&t.texSubImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe,0,0,de.width,de.height,Ce,ve,de.data):t.texImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe,Ge,de.width,de.height,0,Ce,ve,de.data)}}}else{if(H=_.mipmaps,Ne&&nt){H.length>0&&oe++;const j=Te(ge[0]);t.texStorage2D(n.TEXTURE_CUBE_MAP,oe,Ge,j.width,j.height)}for(let j=0;j<6;j++)if(Q){Ne?P&&t.texSubImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,0,0,0,ge[j].width,ge[j].height,Ce,ve,ge[j].data):t.texImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,0,Ge,ge[j].width,ge[j].height,0,Ce,ve,ge[j].data);for(let fe=0;fe<H.length;fe++){const Le=H[fe].image[j].image;Ne?P&&t.texSubImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe+1,0,0,Le.width,Le.height,Ce,ve,Le.data):t.texImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe+1,Ge,Le.width,Le.height,0,Ce,ve,Le.data)}}else{Ne?P&&t.texSubImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,0,0,0,Ce,ve,ge[j]):t.texImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,0,Ge,Ce,ve,ge[j]);for(let fe=0;fe<H.length;fe++){const de=H[fe];Ne?P&&t.texSubImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe+1,0,0,Ce,ve,de.image[j]):t.texImage2D(n.TEXTURE_CUBE_MAP_POSITIVE_X+j,fe+1,Ge,Ce,ve,de.image[j])}}}m(_)&&d(n.TEXTURE_CUBE_MAP),W.__version=Z.version,_.onUpdate&&_.onUpdate(_)}A.__version=_.version}function Se(A,_,F,Y,Z,W){const ye=a.convert(F.format,F.colorSpace),ue=a.convert(F.type),me=T(F.internalFormat,ye,ue,F.colorSpace),$e=i.get(_),Q=i.get(F);if(Q.__renderTarget=_,!$e.__hasExternalTextures){const ge=Math.max(1,_.width>>W),we=Math.max(1,_.height>>W);Z===n.TEXTURE_3D||Z===n.TEXTURE_2D_ARRAY?t.texImage3D(Z,W,me,ge,we,_.depth,0,ye,ue,null):t.texImage2D(Z,W,me,ge,we,0,ye,ue,null)}t.bindFramebuffer(n.FRAMEBUFFER,A),He(_)?s.framebufferTexture2DMultisampleEXT(n.FRAMEBUFFER,Y,Z,Q.__webglTexture,0,ze(_)):(Z===n.TEXTURE_2D||Z>=n.TEXTURE_CUBE_MAP_POSITIVE_X&&Z<=n.TEXTURE_CUBE_MAP_NEGATIVE_Z)&&n.framebufferTexture2D(n.FRAMEBUFFER,Y,Z,Q.__webglTexture,W),t.bindFramebuffer(n.FRAMEBUFFER,null)}function ce(A,_,F){if(n.bindRenderbuffer(n.RENDERBUFFER,A),_.depthBuffer){const Y=_.depthTexture,Z=Y&&Y.isDepthTexture?Y.type:null,W=v(_.stencilBuffer,Z),ye=_.stencilBuffer?n.DEPTH_STENCIL_ATTACHMENT:n.DEPTH_ATTACHMENT,ue=ze(_);He(_)?s.renderbufferStorageMultisampleEXT(n.RENDERBUFFER,ue,W,_.width,_.height):F?n.renderbufferStorageMultisample(n.RENDERBUFFER,ue,W,_.width,_.height):n.renderbufferStorage(n.RENDERBUFFER,W,_.width,_.height),n.framebufferRenderbuffer(n.FRAMEBUFFER,ye,n.RENDERBUFFER,A)}else{const Y=_.textures;for(let Z=0;Z<Y.length;Z++){const W=Y[Z],ye=a.convert(W.format,W.colorSpace),ue=a.convert(W.type),me=T(W.internalFormat,ye,ue,W.colorSpace),$e=ze(_);F&&He(_)===!1?n.renderbufferStorageMultisample(n.RENDERBUFFER,$e,me,_.width,_.height):He(_)?s.renderbufferStorageMultisampleEXT(n.RENDERBUFFER,$e,me,_.width,_.height):n.renderbufferStorage(n.RENDERBUFFER,me,_.width,_.height)}}n.bindRenderbuffer(n.RENDERBUFFER,null)}function Re(A,_){if(_&&_.isWebGLCubeRenderTarget)throw new Error("Depth Texture with cube render targets is not supported");if(t.bindFramebuffer(n.FRAMEBUFFER,A),!(_.depthTexture&&_.depthTexture.isDepthTexture))throw new Error("renderTarget.depthTexture must be an instance of THREE.DepthTexture");const Y=i.get(_.depthTexture);Y.__renderTarget=_,(!Y.__webglTexture||_.depthTexture.image.width!==_.width||_.depthTexture.image.height!==_.height)&&(_.depthTexture.image.width=_.width,_.depthTexture.image.height=_.height,_.depthTexture.needsUpdate=!0),J(_.depthTexture,0);const Z=Y.__webglTexture,W=ze(_);if(_.depthTexture.format===ki)He(_)?s.framebufferTexture2DMultisampleEXT(n.FRAMEBUFFER,n.DEPTH_ATTACHMENT,n.TEXTURE_2D,Z,0,W):n.framebufferTexture2D(n.FRAMEBUFFER,n.DEPTH_ATTACHMENT,n.TEXTURE_2D,Z,0);else if(_.depthTexture.format===$i)He(_)?s.framebufferTexture2DMultisampleEXT(n.FRAMEBUFFER,n.DEPTH_STENCIL_ATTACHMENT,n.TEXTURE_2D,Z,0,W):n.framebufferTexture2D(n.FRAMEBUFFER,n.DEPTH_STENCIL_ATTACHMENT,n.TEXTURE_2D,Z,0);else throw new Error("Unknown depthTexture format")}function De(A){const _=i.get(A),F=A.isWebGLCubeRenderTarget===!0;if(_.__boundDepthTexture!==A.depthTexture){const Y=A.depthTexture;if(_.__depthDisposeCallback&&_.__depthDisposeCallback(),Y){const Z=()=>{delete _.__boundDepthTexture,delete _.__depthDisposeCallback,Y.removeEventListener("dispose",Z)};Y.addEventListener("dispose",Z),_.__depthDisposeCallback=Z}_.__boundDepthTexture=Y}if(A.depthTexture&&!_.__autoAllocateDepthBuffer){if(F)throw new Error("target.depthTexture not supported in Cube render targets");Re(_.__webglFramebuffer,A)}else if(F){_.__webglDepthbuffer=[];for(let Y=0;Y<6;Y++)if(t.bindFramebuffer(n.FRAMEBUFFER,_.__webglFramebuffer[Y]),_.__webglDepthbuffer[Y]===void 0)_.__webglDepthbuffer[Y]=n.createRenderbuffer(),ce(_.__webglDepthbuffer[Y],A,!1);else{const Z=A.stencilBuffer?n.DEPTH_STENCIL_ATTACHMENT:n.DEPTH_ATTACHMENT,W=_.__webglDepthbuffer[Y];n.bindRenderbuffer(n.RENDERBUFFER,W),n.framebufferRenderbuffer(n.FRAMEBUFFER,Z,n.RENDERBUFFER,W)}}else if(t.bindFramebuffer(n.FRAMEBUFFER,_.__webglFramebuffer),_.__webglDepthbuffer===void 0)_.__webglDepthbuffer=n.createRenderbuffer(),ce(_.__webglDepthbuffer,A,!1);else{const Y=A.stencilBuffer?n.DEPTH_STENCIL_ATTACHMENT:n.DEPTH_ATTACHMENT,Z=_.__webglDepthbuffer;n.bindRenderbuffer(n.RENDERBUFFER,Z),n.framebufferRenderbuffer(n.FRAMEBUFFER,Y,n.RENDERBUFFER,Z)}t.bindFramebuffer(n.FRAMEBUFFER,null)}function Be(A,_,F){const Y=i.get(A);_!==void 0&&Se(Y.__webglFramebuffer,A,A.texture,n.COLOR_ATTACHMENT0,n.TEXTURE_2D,0),F!==void 0&&De(A)}function ut(A){const _=A.texture,F=i.get(A),Y=i.get(_);A.addEventListener("dispose",R);const Z=A.textures,W=A.isWebGLCubeRenderTarget===!0,ye=Z.length>1;if(ye||(Y.__webglTexture===void 0&&(Y.__webglTexture=n.createTexture()),Y.__version=_.version,o.memory.textures++),W){F.__webglFramebuffer=[];for(let ue=0;ue<6;ue++)if(_.mipmaps&&_.mipmaps.length>0){F.__webglFramebuffer[ue]=[];for(let me=0;me<_.mipmaps.length;me++)F.__webglFramebuffer[ue][me]=n.createFramebuffer()}else F.__webglFramebuffer[ue]=n.createFramebuffer()}else{if(_.mipmaps&&_.mipmaps.length>0){F.__webglFramebuffer=[];for(let ue=0;ue<_.mipmaps.length;ue++)F.__webglFramebuffer[ue]=n.createFramebuffer()}else F.__webglFramebuffer=n.createFramebuffer();if(ye)for(let ue=0,me=Z.length;ue<me;ue++){const $e=i.get(Z[ue]);$e.__webglTexture===void 0&&($e.__webglTexture=n.createTexture(),o.memory.textures++)}if(A.samples>0&&He(A)===!1){F.__webglMultisampledFramebuffer=n.createFramebuffer(),F.__webglColorRenderbuffer=[],t.bindFramebuffer(n.FRAMEBUFFER,F.__webglMultisampledFramebuffer);for(let ue=0;ue<Z.length;ue++){const me=Z[ue];F.__webglColorRenderbuffer[ue]=n.createRenderbuffer(),n.bindRenderbuffer(n.RENDERBUFFER,F.__webglColorRenderbuffer[ue]);const $e=a.convert(me.format,me.colorSpace),Q=a.convert(me.type),ge=T(me.internalFormat,$e,Q,me.colorSpace,A.isXRRenderTarget===!0),we=ze(A);n.renderbufferStorageMultisample(n.RENDERBUFFER,we,ge,A.width,A.height),n.framebufferRenderbuffer(n.FRAMEBUFFER,n.COLOR_ATTACHMENT0+ue,n.RENDERBUFFER,F.__webglColorRenderbuffer[ue])}n.bindRenderbuffer(n.RENDERBUFFER,null),A.depthBuffer&&(F.__webglDepthRenderbuffer=n.createRenderbuffer(),ce(F.__webglDepthRenderbuffer,A,!0)),t.bindFramebuffer(n.FRAMEBUFFER,null)}}if(W){t.bindTexture(n.TEXTURE_CUBE_MAP,Y.__webglTexture),Oe(n.TEXTURE_CUBE_MAP,_);for(let ue=0;ue<6;ue++)if(_.mipmaps&&_.mipmaps.length>0)for(let me=0;me<_.mipmaps.length;me++)Se(F.__webglFramebuffer[ue][me],A,_,n.COLOR_ATTACHMENT0,n.TEXTURE_CUBE_MAP_POSITIVE_X+ue,me);else Se(F.__webglFramebuffer[ue],A,_,n.COLOR_ATTACHMENT0,n.TEXTURE_CUBE_MAP_POSITIVE_X+ue,0);m(_)&&d(n.TEXTURE_CUBE_MAP),t.unbindTexture()}else if(ye){for(let ue=0,me=Z.length;ue<me;ue++){const $e=Z[ue],Q=i.get($e);t.bindTexture(n.TEXTURE_2D,Q.__webglTexture),Oe(n.TEXTURE_2D,$e),Se(F.__webglFramebuffer,A,$e,n.COLOR_ATTACHMENT0+ue,n.TEXTURE_2D,0),m($e)&&d(n.TEXTURE_2D)}t.unbindTexture()}else{let ue=n.TEXTURE_2D;if((A.isWebGL3DRenderTarget||A.isWebGLArrayRenderTarget)&&(ue=A.isWebGL3DRenderTarget?n.TEXTURE_3D:n.TEXTURE_2D_ARRAY),t.bindTexture(ue,Y.__webglTexture),Oe(ue,_),_.mipmaps&&_.mipmaps.length>0)for(let me=0;me<_.mipmaps.length;me++)Se(F.__webglFramebuffer[me],A,_,n.COLOR_ATTACHMENT0,ue,me);else Se(F.__webglFramebuffer,A,_,n.COLOR_ATTACHMENT0,ue,0);m(_)&&d(ue),t.unbindTexture()}A.depthBuffer&&De(A)}function We(A){const _=A.textures;for(let F=0,Y=_.length;F<Y;F++){const Z=_[F];if(m(Z)){const W=b(A),ye=i.get(Z).__webglTexture;t.bindTexture(W,ye),d(W),t.unbindTexture()}}}const pt=[],N=[];function Xt(A){if(A.samples>0){if(He(A)===!1){const _=A.textures,F=A.width,Y=A.height;let Z=n.COLOR_BUFFER_BIT;const W=A.stencilBuffer?n.DEPTH_STENCIL_ATTACHMENT:n.DEPTH_ATTACHMENT,ye=i.get(A),ue=_.length>1;if(ue)for(let me=0;me<_.length;me++)t.bindFramebuffer(n.FRAMEBUFFER,ye.__webglMultisampledFramebuffer),n.framebufferRenderbuffer(n.FRAMEBUFFER,n.COLOR_ATTACHMENT0+me,n.RENDERBUFFER,null),t.bindFramebuffer(n.FRAMEBUFFER,ye.__webglFramebuffer),n.framebufferTexture2D(n.DRAW_FRAMEBUFFER,n.COLOR_ATTACHMENT0+me,n.TEXTURE_2D,null,0);t.bindFramebuffer(n.READ_FRAMEBUFFER,ye.__webglMultisampledFramebuffer),t.bindFramebuffer(n.DRAW_FRAMEBUFFER,ye.__webglFramebuffer);for(let me=0;me<_.length;me++){if(A.resolveDepthBuffer&&(A.depthBuffer&&(Z|=n.DEPTH_BUFFER_BIT),A.stencilBuffer&&A.resolveStencilBuffer&&(Z|=n.STENCIL_BUFFER_BIT)),ue){n.framebufferRenderbuffer(n.READ_FRAMEBUFFER,n.COLOR_ATTACHMENT0,n.RENDERBUFFER,ye.__webglColorRenderbuffer[me]);const $e=i.get(_[me]).__webglTexture;n.framebufferTexture2D(n.DRAW_FRAMEBUFFER,n.COLOR_ATTACHMENT0,n.TEXTURE_2D,$e,0)}n.blitFramebuffer(0,0,F,Y,0,0,F,Y,Z,n.NEAREST),l===!0&&(pt.length=0,N.length=0,pt.push(n.COLOR_ATTACHMENT0+me),A.depthBuffer&&A.resolveDepthBuffer===!1&&(pt.push(W),N.push(W),n.invalidateFramebuffer(n.DRAW_FRAMEBUFFER,N)),n.invalidateFramebuffer(n.READ_FRAMEBUFFER,pt))}if(t.bindFramebuffer(n.READ_FRAMEBUFFER,null),t.bindFramebuffer(n.DRAW_FRAMEBUFFER,null),ue)for(let me=0;me<_.length;me++){t.bindFramebuffer(n.FRAMEBUFFER,ye.__webglMultisampledFramebuffer),n.framebufferRenderbuffer(n.FRAMEBUFFER,n.COLOR_ATTACHMENT0+me,n.RENDERBUFFER,ye.__webglColorRenderbuffer[me]);const $e=i.get(_[me]).__webglTexture;t.bindFramebuffer(n.FRAMEBUFFER,ye.__webglFramebuffer),n.framebufferTexture2D(n.DRAW_FRAMEBUFFER,n.COLOR_ATTACHMENT0+me,n.TEXTURE_2D,$e,0)}t.bindFramebuffer(n.DRAW_FRAMEBUFFER,ye.__webglMultisampledFramebuffer)}else if(A.depthBuffer&&A.resolveDepthBuffer===!1&&l){const _=A.stencilBuffer?n.DEPTH_STENCIL_ATTACHMENT:n.DEPTH_ATTACHMENT;n.invalidateFramebuffer(n.DRAW_FRAMEBUFFER,[_])}}}function ze(A){return Math.min(r.maxSamples,A.samples)}function He(A){const _=i.get(A);return A.samples>0&&e.has("WEBGL_multisampled_render_to_texture")===!0&&_.__useRenderToTexture!==!1}function Ae(A){const _=o.render.frame;u.get(A)!==_&&(u.set(A,_),A.update())}function at(A,_){const F=A.colorSpace,Y=A.format,Z=A.type;return A.isCompressedTexture===!0||A.isVideoTexture===!0||F!==ji&&F!==Wn&&(Xe.getTransfer(F)===Je?(Y!==sn||Z!==Ln)&&console.warn("THREE.WebGLTextures: sRGB encoded textures have to use RGBAFormat and UnsignedByteType."):console.error("THREE.WebGLTextures: Unsupported texture color space:",F)),_}function Te(A){return typeof HTMLImageElement<"u"&&A instanceof HTMLImageElement?(c.width=A.naturalWidth||A.width,c.height=A.naturalHeight||A.height):typeof VideoFrame<"u"&&A instanceof VideoFrame?(c.width=A.displayWidth,c.height=A.displayHeight):(c.width=A.width,c.height=A.height),c}this.allocateTextureUnit=z,this.resetTextureUnits=q,this.setTexture2D=J,this.setTexture2DArray=V,this.setTexture3D=ne,this.setTextureCube=G,this.rebindTextures=Be,this.setupRenderTarget=ut,this.updateRenderTargetMipmap=We,this.updateMultisampleRenderTarget=Xt,this.setupDepthRenderbuffer=De,this.setupFrameBufferTexture=Se,this.useMultisampledRTT=He}function cx(n,e){function t(i,r=Wn){let a;const o=Xe.getTransfer(r);if(i===Ln)return n.UNSIGNED_BYTE;if(i===po)return n.UNSIGNED_SHORT_4_4_4_4;if(i===mo)return n.UNSIGNED_SHORT_5_5_5_1;if(i===xc)return n.UNSIGNED_INT_5_9_9_9_REV;if(i===vc)return n.BYTE;if(i===_c)return n.SHORT;if(i===gr)return n.UNSIGNED_SHORT;if(i===fo)return n.INT;if(i===hi)return n.UNSIGNED_INT;if(i===Rn)return n.FLOAT;if(i===xr)return n.HALF_FLOAT;if(i===Mc)return n.ALPHA;if(i===Sc)return n.RGB;if(i===sn)return n.RGBA;if(i===yc)return n.LUMINANCE;if(i===bc)return n.LUMINANCE_ALPHA;if(i===ki)return n.DEPTH_COMPONENT;if(i===$i)return n.DEPTH_STENCIL;if(i===Ec)return n.RED;if(i===go)return n.RED_INTEGER;if(i===Tc)return n.RG;if(i===vo)return n.RG_INTEGER;if(i===_o)return n.RGBA_INTEGER;if(i===na||i===ia||i===ra||i===aa)if(o===Je)if(a=e.get("WEBGL_compressed_texture_s3tc_srgb"),a!==null){if(i===na)return a.COMPRESSED_SRGB_S3TC_DXT1_EXT;if(i===ia)return a.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT;if(i===ra)return a.COMPRESSED_SRGB_ALPHA_S3TC_DXT3_EXT;if(i===aa)return a.COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT}else return null;else if(a=e.get("WEBGL_compressed_texture_s3tc"),a!==null){if(i===na)return a.COMPRESSED_RGB_S3TC_DXT1_EXT;if(i===ia)return a.COMPRESSED_RGBA_S3TC_DXT1_EXT;if(i===ra)return a.COMPRESSED_RGBA_S3TC_DXT3_EXT;if(i===aa)return a.COMPRESSED_RGBA_S3TC_DXT5_EXT}else return null;if(i===Ds||i===Ls||i===Is||i===Us)if(a=e.get("WEBGL_compressed_texture_pvrtc"),a!==null){if(i===Ds)return a.COMPRESSED_RGB_PVRTC_4BPPV1_IMG;if(i===Ls)return a.COMPRESSED_RGB_PVRTC_2BPPV1_IMG;if(i===Is)return a.COMPRESSED_RGBA_PVRTC_4BPPV1_IMG;if(i===Us)return a.COMPRESSED_RGBA_PVRTC_2BPPV1_IMG}else return null;if(i===Ns||i===Fs||i===Os)if(a=e.get("WEBGL_compressed_texture_etc"),a!==null){if(i===Ns||i===Fs)return o===Je?a.COMPRESSED_SRGB8_ETC2:a.COMPRESSED_RGB8_ETC2;if(i===Os)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:a.COMPRESSED_RGBA8_ETC2_EAC}else return null;if(i===Bs||i===ks||i===zs||i===Hs||i===Gs||i===Vs||i===Ws||i===$s||i===Xs||i===qs||i===Ys||i===js||i===Ks||i===Zs)if(a=e.get("WEBGL_compressed_texture_astc"),a!==null){if(i===Bs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_4x4_KHR:a.COMPRESSED_RGBA_ASTC_4x4_KHR;if(i===ks)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_5x4_KHR:a.COMPRESSED_RGBA_ASTC_5x4_KHR;if(i===zs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_5x5_KHR:a.COMPRESSED_RGBA_ASTC_5x5_KHR;if(i===Hs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_6x5_KHR:a.COMPRESSED_RGBA_ASTC_6x5_KHR;if(i===Gs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_6x6_KHR:a.COMPRESSED_RGBA_ASTC_6x6_KHR;if(i===Vs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_8x5_KHR:a.COMPRESSED_RGBA_ASTC_8x5_KHR;if(i===Ws)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_8x6_KHR:a.COMPRESSED_RGBA_ASTC_8x6_KHR;if(i===$s)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_8x8_KHR:a.COMPRESSED_RGBA_ASTC_8x8_KHR;if(i===Xs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_10x5_KHR:a.COMPRESSED_RGBA_ASTC_10x5_KHR;if(i===qs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_10x6_KHR:a.COMPRESSED_RGBA_ASTC_10x6_KHR;if(i===Ys)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_10x8_KHR:a.COMPRESSED_RGBA_ASTC_10x8_KHR;if(i===js)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_10x10_KHR:a.COMPRESSED_RGBA_ASTC_10x10_KHR;if(i===Ks)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_12x10_KHR:a.COMPRESSED_RGBA_ASTC_12x10_KHR;if(i===Zs)return o===Je?a.COMPRESSED_SRGB8_ALPHA8_ASTC_12x12_KHR:a.COMPRESSED_RGBA_ASTC_12x12_KHR}else return null;if(i===sa||i===Js||i===Qs)if(a=e.get("EXT_texture_compression_bptc"),a!==null){if(i===sa)return o===Je?a.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT:a.COMPRESSED_RGBA_BPTC_UNORM_EXT;if(i===Js)return a.COMPRESSED_RGB_BPTC_SIGNED_FLOAT_EXT;if(i===Qs)return a.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT}else return null;if(i===Ac||i===eo||i===to||i===no)if(a=e.get("EXT_texture_compression_rgtc"),a!==null){if(i===sa)return a.COMPRESSED_RED_RGTC1_EXT;if(i===eo)return a.COMPRESSED_SIGNED_RED_RGTC1_EXT;if(i===to)return a.COMPRESSED_RED_GREEN_RGTC2_EXT;if(i===no)return a.COMPRESSED_SIGNED_RED_GREEN_RGTC2_EXT}else return null;return i===Wi?n.UNSIGNED_INT_24_8:n[i]!==void 0?n[i]:null}return{convert:t}}class ux extends Zt{constructor(e=[]){super(),this.isArrayCamera=!0,this.cameras=e}}class Zr extends Bt{constructor(){super(),this.isGroup=!0,this.type="Group"}}const dx={type:"move"};class rs{constructor(){this._targetRay=null,this._grip=null,this._hand=null}getHandSpace(){return this._hand===null&&(this._hand=new Zr,this._hand.matrixAutoUpdate=!1,this._hand.visible=!1,this._hand.joints={},this._hand.inputState={pinching:!1}),this._hand}getTargetRaySpace(){return this._targetRay===null&&(this._targetRay=new Zr,this._targetRay.matrixAutoUpdate=!1,this._targetRay.visible=!1,this._targetRay.hasLinearVelocity=!1,this._targetRay.linearVelocity=new k,this._targetRay.hasAngularVelocity=!1,this._targetRay.angularVelocity=new k),this._targetRay}getGripSpace(){return this._grip===null&&(this._grip=new Zr,this._grip.matrixAutoUpdate=!1,this._grip.visible=!1,this._grip.hasLinearVelocity=!1,this._grip.linearVelocity=new k,this._grip.hasAngularVelocity=!1,this._grip.angularVelocity=new k),this._grip}dispatchEvent(e){return this._targetRay!==null&&this._targetRay.dispatchEvent(e),this._grip!==null&&this._grip.dispatchEvent(e),this._hand!==null&&this._hand.dispatchEvent(e),this}connect(e){if(e&&e.hand){const t=this._hand;if(t)for(const i of e.hand.values())this._getHandJoint(t,i)}return this.dispatchEvent({type:"connected",data:e}),this}disconnect(e){return this.dispatchEvent({type:"disconnected",data:e}),this._targetRay!==null&&(this._targetRay.visible=!1),this._grip!==null&&(this._grip.visible=!1),this._hand!==null&&(this._hand.visible=!1),this}update(e,t,i){let r=null,a=null,o=null;const s=this._targetRay,l=this._grip,c=this._hand;if(e&&t.session.visibilityState!=="visible-blurred"){if(c&&e.hand){o=!0;for(const M of e.hand.values()){const m=t.getJointPose(M,i),d=this._getHandJoint(c,M);m!==null&&(d.matrix.fromArray(m.transform.matrix),d.matrix.decompose(d.position,d.rotation,d.scale),d.matrixWorldNeedsUpdate=!0,d.jointRadius=m.radius),d.visible=m!==null}const u=c.joints["index-finger-tip"],f=c.joints["thumb-tip"],h=u.position.distanceTo(f.position),p=.02,g=.005;c.inputState.pinching&&h>p+g?(c.inputState.pinching=!1,this.dispatchEvent({type:"pinchend",handedness:e.handedness,target:this})):!c.inputState.pinching&&h<=p-g&&(c.inputState.pinching=!0,this.dispatchEvent({type:"pinchstart",handedness:e.handedness,target:this}))}else l!==null&&e.gripSpace&&(a=t.getPose(e.gripSpace,i),a!==null&&(l.matrix.fromArray(a.transform.matrix),l.matrix.decompose(l.position,l.rotation,l.scale),l.matrixWorldNeedsUpdate=!0,a.linearVelocity?(l.hasLinearVelocity=!0,l.linearVelocity.copy(a.linearVelocity)):l.hasLinearVelocity=!1,a.angularVelocity?(l.hasAngularVelocity=!0,l.angularVelocity.copy(a.angularVelocity)):l.hasAngularVelocity=!1));s!==null&&(r=t.getPose(e.targetRaySpace,i),r===null&&a!==null&&(r=a),r!==null&&(s.matrix.fromArray(r.transform.matrix),s.matrix.decompose(s.position,s.rotation,s.scale),s.matrixWorldNeedsUpdate=!0,r.linearVelocity?(s.hasLinearVelocity=!0,s.linearVelocity.copy(r.linearVelocity)):s.hasLinearVelocity=!1,r.angularVelocity?(s.hasAngularVelocity=!0,s.angularVelocity.copy(r.angularVelocity)):s.hasAngularVelocity=!1,this.dispatchEvent(dx)))}return s!==null&&(s.visible=r!==null),l!==null&&(l.visible=a!==null),c!==null&&(c.visible=o!==null),this}_getHandJoint(e,t){if(e.joints[t.jointName]===void 0){const i=new Zr;i.matrixAutoUpdate=!1,i.visible=!1,e.joints[t.jointName]=i,e.add(i)}return e.joints[t.jointName]}}const hx=`
void main() {

	gl_Position = vec4( position, 1.0 );

}`,fx=`
uniform sampler2DArray depthColor;
uniform float depthWidth;
uniform float depthHeight;

void main() {

	vec2 coord = vec2( gl_FragCoord.x / depthWidth, gl_FragCoord.y / depthHeight );

	if ( coord.x >= 1.0 ) {

		gl_FragDepth = texture( depthColor, vec3( coord.x - 1.0, coord.y, 1 ) ).r;

	} else {

		gl_FragDepth = texture( depthColor, vec3( coord.x, coord.y, 0 ) ).r;

	}

}`;class px{constructor(){this.texture=null,this.mesh=null,this.depthNear=0,this.depthFar=0}init(e,t,i){if(this.texture===null){const r=new Ot,a=e.properties.get(r);a.__webglTexture=t.texture,(t.depthNear!=i.depthNear||t.depthFar!=i.depthFar)&&(this.depthNear=t.depthNear,this.depthFar=t.depthFar),this.texture=r}}getMesh(e){if(this.texture!==null&&this.mesh===null){const t=e.cameras[0].viewport,i=new Kn({vertexShader:hx,fragmentShader:fx,uniforms:{depthColor:{value:this.texture},depthWidth:{value:t.z},depthHeight:{value:t.w}}});this.mesh=new Pn(new ba(20,20),i)}return this.mesh}reset(){this.texture=null,this.mesh=null}getDepthTexture(){return this.texture}}class mx extends Ki{constructor(e,t){super();const i=this;let r=null,a=1,o=null,s="local-floor",l=1,c=null,u=null,f=null,h=null,p=null,g=null;const M=new px,m=t.getContextAttributes();let d=null,b=null;const T=[],v=[],D=new tt;let w=null;const R=new Zt;R.viewport=new mt;const L=new Zt;L.viewport=new mt;const E=[R,L],y=new ux;let C=null,q=null;this.cameraAutoUpdate=!0,this.enabled=!1,this.isPresenting=!1,this.getController=function(X){let ie=T[X];return ie===void 0&&(ie=new rs,T[X]=ie),ie.getTargetRaySpace()},this.getControllerGrip=function(X){let ie=T[X];return ie===void 0&&(ie=new rs,T[X]=ie),ie.getGripSpace()},this.getHand=function(X){let ie=T[X];return ie===void 0&&(ie=new rs,T[X]=ie),ie.getHandSpace()};function z(X){const ie=v.indexOf(X.inputSource);if(ie===-1)return;const Se=T[ie];Se!==void 0&&(Se.update(X.inputSource,X.frame,c||o),Se.dispatchEvent({type:X.type,data:X.inputSource}))}function $(){r.removeEventListener("select",z),r.removeEventListener("selectstart",z),r.removeEventListener("selectend",z),r.removeEventListener("squeeze",z),r.removeEventListener("squeezestart",z),r.removeEventListener("squeezeend",z),r.removeEventListener("end",$),r.removeEventListener("inputsourceschange",J);for(let X=0;X<T.length;X++){const ie=v[X];ie!==null&&(v[X]=null,T[X].disconnect(ie))}C=null,q=null,M.reset(),e.setRenderTarget(d),p=null,h=null,f=null,r=null,b=null,et.stop(),i.isPresenting=!1,e.setPixelRatio(w),e.setSize(D.width,D.height,!1),i.dispatchEvent({type:"sessionend"})}this.setFramebufferScaleFactor=function(X){a=X,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change framebuffer scale while presenting.")},this.setReferenceSpaceType=function(X){s=X,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change reference space type while presenting.")},this.getReferenceSpace=function(){return c||o},this.setReferenceSpace=function(X){c=X},this.getBaseLayer=function(){return h!==null?h:p},this.getBinding=function(){return f},this.getFrame=function(){return g},this.getSession=function(){return r},this.setSession=async function(X){if(r=X,r!==null){if(d=e.getRenderTarget(),r.addEventListener("select",z),r.addEventListener("selectstart",z),r.addEventListener("selectend",z),r.addEventListener("squeeze",z),r.addEventListener("squeezestart",z),r.addEventListener("squeezeend",z),r.addEventListener("end",$),r.addEventListener("inputsourceschange",J),m.xrCompatible!==!0&&await t.makeXRCompatible(),w=e.getPixelRatio(),e.getSize(D),r.renderState.layers===void 0){const ie={antialias:m.antialias,alpha:!0,depth:m.depth,stencil:m.stencil,framebufferScaleFactor:a};p=new XRWebGLLayer(r,t,ie),r.updateRenderState({baseLayer:p}),e.setPixelRatio(1),e.setSize(p.framebufferWidth,p.framebufferHeight,!1),b=new fi(p.framebufferWidth,p.framebufferHeight,{format:sn,type:Ln,colorSpace:e.outputColorSpace,stencilBuffer:m.stencil})}else{let ie=null,Se=null,ce=null;m.depth&&(ce=m.stencil?t.DEPTH24_STENCIL8:t.DEPTH_COMPONENT24,ie=m.stencil?$i:ki,Se=m.stencil?Wi:hi);const Re={colorFormat:t.RGBA8,depthFormat:ce,scaleFactor:a};f=new XRWebGLBinding(r,t),h=f.createProjectionLayer(Re),r.updateRenderState({layers:[h]}),e.setPixelRatio(1),e.setSize(h.textureWidth,h.textureHeight,!1),b=new fi(h.textureWidth,h.textureHeight,{format:sn,type:Ln,depthTexture:new Gc(h.textureWidth,h.textureHeight,Se,void 0,void 0,void 0,void 0,void 0,void 0,ie),stencilBuffer:m.stencil,colorSpace:e.outputColorSpace,samples:m.antialias?4:0,resolveDepthBuffer:h.ignoreDepthValues===!1})}b.isXRRenderTarget=!0,this.setFoveation(l),c=null,o=await r.requestReferenceSpace(s),et.setContext(r),et.start(),i.isPresenting=!0,i.dispatchEvent({type:"sessionstart"})}},this.getEnvironmentBlendMode=function(){if(r!==null)return r.environmentBlendMode},this.getDepthTexture=function(){return M.getDepthTexture()};function J(X){for(let ie=0;ie<X.removed.length;ie++){const Se=X.removed[ie],ce=v.indexOf(Se);ce>=0&&(v[ce]=null,T[ce].disconnect(Se))}for(let ie=0;ie<X.added.length;ie++){const Se=X.added[ie];let ce=v.indexOf(Se);if(ce===-1){for(let De=0;De<T.length;De++)if(De>=v.length){v.push(Se),ce=De;break}else if(v[De]===null){v[De]=Se,ce=De;break}if(ce===-1)break}const Re=T[ce];Re&&Re.connect(Se)}}const V=new k,ne=new k;function G(X,ie,Se){V.setFromMatrixPosition(ie.matrixWorld),ne.setFromMatrixPosition(Se.matrixWorld);const ce=V.distanceTo(ne),Re=ie.projectionMatrix.elements,De=Se.projectionMatrix.elements,Be=Re[14]/(Re[10]-1),ut=Re[14]/(Re[10]+1),We=(Re[9]+1)/Re[5],pt=(Re[9]-1)/Re[5],N=(Re[8]-1)/Re[0],Xt=(De[8]+1)/De[0],ze=Be*N,He=Be*Xt,Ae=ce/(-N+Xt),at=Ae*-N;if(ie.matrixWorld.decompose(X.position,X.quaternion,X.scale),X.translateX(at),X.translateZ(Ae),X.matrixWorld.compose(X.position,X.quaternion,X.scale),X.matrixWorldInverse.copy(X.matrixWorld).invert(),Re[10]===-1)X.projectionMatrix.copy(ie.projectionMatrix),X.projectionMatrixInverse.copy(ie.projectionMatrixInverse);else{const Te=Be+Ae,A=ut+Ae,_=ze-at,F=He+(ce-at),Y=We*ut/A*Te,Z=pt*ut/A*Te;X.projectionMatrix.makePerspective(_,F,Y,Z,Te,A),X.projectionMatrixInverse.copy(X.projectionMatrix).invert()}}function le(X,ie){ie===null?X.matrixWorld.copy(X.matrix):X.matrixWorld.multiplyMatrices(ie.matrixWorld,X.matrix),X.matrixWorldInverse.copy(X.matrixWorld).invert()}this.updateCamera=function(X){if(r===null)return;let ie=X.near,Se=X.far;M.texture!==null&&(M.depthNear>0&&(ie=M.depthNear),M.depthFar>0&&(Se=M.depthFar)),y.near=L.near=R.near=ie,y.far=L.far=R.far=Se,(C!==y.near||q!==y.far)&&(r.updateRenderState({depthNear:y.near,depthFar:y.far}),C=y.near,q=y.far),R.layers.mask=X.layers.mask|2,L.layers.mask=X.layers.mask|4,y.layers.mask=R.layers.mask|L.layers.mask;const ce=X.parent,Re=y.cameras;le(y,ce);for(let De=0;De<Re.length;De++)le(Re[De],ce);Re.length===2?G(y,R,L):y.projectionMatrix.copy(R.projectionMatrix),pe(X,y,ce)};function pe(X,ie,Se){Se===null?X.matrix.copy(ie.matrixWorld):(X.matrix.copy(Se.matrixWorld),X.matrix.invert(),X.matrix.multiply(ie.matrixWorld)),X.matrix.decompose(X.position,X.quaternion,X.scale),X.updateMatrixWorld(!0),X.projectionMatrix.copy(ie.projectionMatrix),X.projectionMatrixInverse.copy(ie.projectionMatrixInverse),X.isPerspectiveCamera&&(X.fov=io*2*Math.atan(1/X.projectionMatrix.elements[5]),X.zoom=1)}this.getCamera=function(){return y},this.getFoveation=function(){if(!(h===null&&p===null))return l},this.setFoveation=function(X){l=X,h!==null&&(h.fixedFoveation=X),p!==null&&p.fixedFoveation!==void 0&&(p.fixedFoveation=X)},this.hasDepthSensing=function(){return M.texture!==null},this.getDepthSensingMesh=function(){return M.getMesh(y)};let Ee=null;function Oe(X,ie){if(u=ie.getViewerPose(c||o),g=ie,u!==null){const Se=u.views;p!==null&&(e.setRenderTargetFramebuffer(b,p.framebuffer),e.setRenderTarget(b));let ce=!1;Se.length!==y.cameras.length&&(y.cameras.length=0,ce=!0);for(let De=0;De<Se.length;De++){const Be=Se[De];let ut=null;if(p!==null)ut=p.getViewport(Be);else{const pt=f.getViewSubImage(h,Be);ut=pt.viewport,De===0&&(e.setRenderTargetTextures(b,pt.colorTexture,h.ignoreDepthValues?void 0:pt.depthStencilTexture),e.setRenderTarget(b))}let We=E[De];We===void 0&&(We=new Zt,We.layers.enable(De),We.viewport=new mt,E[De]=We),We.matrix.fromArray(Be.transform.matrix),We.matrix.decompose(We.position,We.quaternion,We.scale),We.projectionMatrix.fromArray(Be.projectionMatrix),We.projectionMatrixInverse.copy(We.projectionMatrix).invert(),We.viewport.set(ut.x,ut.y,ut.width,ut.height),De===0&&(y.matrix.copy(We.matrix),y.matrix.decompose(y.position,y.quaternion,y.scale)),ce===!0&&y.cameras.push(We)}const Re=r.enabledFeatures;if(Re&&Re.includes("depth-sensing")){const De=f.getDepthInformation(Se[0]);De&&De.isValid&&De.texture&&M.init(e,De,r.renderState)}}for(let Se=0;Se<T.length;Se++){const ce=v[Se],Re=T[Se];ce!==null&&Re!==void 0&&Re.update(ce,ie,c||o)}Ee&&Ee(X,ie),ie.detectedPlanes&&i.dispatchEvent({type:"planesdetected",data:ie}),g=null}const et=new Hc;et.setAnimationLoop(Oe),this.setAnimationLoop=function(X){Ee=X},this.dispose=function(){}}}const ii=new In,gx=new gt;function vx(n,e){function t(m,d){m.matrixAutoUpdate===!0&&m.updateMatrix(),d.value.copy(m.matrix)}function i(m,d){d.color.getRGB(m.fogColor.value,Oc(n)),d.isFog?(m.fogNear.value=d.near,m.fogFar.value=d.far):d.isFogExp2&&(m.fogDensity.value=d.density)}function r(m,d,b,T,v){d.isMeshBasicMaterial||d.isMeshLambertMaterial?a(m,d):d.isMeshToonMaterial?(a(m,d),f(m,d)):d.isMeshPhongMaterial?(a(m,d),u(m,d)):d.isMeshStandardMaterial?(a(m,d),h(m,d),d.isMeshPhysicalMaterial&&p(m,d,v)):d.isMeshMatcapMaterial?(a(m,d),g(m,d)):d.isMeshDepthMaterial?a(m,d):d.isMeshDistanceMaterial?(a(m,d),M(m,d)):d.isMeshNormalMaterial?a(m,d):d.isLineBasicMaterial?(o(m,d),d.isLineDashedMaterial&&s(m,d)):d.isPointsMaterial?l(m,d,b,T):d.isSpriteMaterial?c(m,d):d.isShadowMaterial?(m.color.value.copy(d.color),m.opacity.value=d.opacity):d.isShaderMaterial&&(d.uniformsNeedUpdate=!1)}function a(m,d){m.opacity.value=d.opacity,d.color&&m.diffuse.value.copy(d.color),d.emissive&&m.emissive.value.copy(d.emissive).multiplyScalar(d.emissiveIntensity),d.map&&(m.map.value=d.map,t(d.map,m.mapTransform)),d.alphaMap&&(m.alphaMap.value=d.alphaMap,t(d.alphaMap,m.alphaMapTransform)),d.bumpMap&&(m.bumpMap.value=d.bumpMap,t(d.bumpMap,m.bumpMapTransform),m.bumpScale.value=d.bumpScale,d.side===Ft&&(m.bumpScale.value*=-1)),d.normalMap&&(m.normalMap.value=d.normalMap,t(d.normalMap,m.normalMapTransform),m.normalScale.value.copy(d.normalScale),d.side===Ft&&m.normalScale.value.negate()),d.displacementMap&&(m.displacementMap.value=d.displacementMap,t(d.displacementMap,m.displacementMapTransform),m.displacementScale.value=d.displacementScale,m.displacementBias.value=d.displacementBias),d.emissiveMap&&(m.emissiveMap.value=d.emissiveMap,t(d.emissiveMap,m.emissiveMapTransform)),d.specularMap&&(m.specularMap.value=d.specularMap,t(d.specularMap,m.specularMapTransform)),d.alphaTest>0&&(m.alphaTest.value=d.alphaTest);const b=e.get(d),T=b.envMap,v=b.envMapRotation;T&&(m.envMap.value=T,ii.copy(v),ii.x*=-1,ii.y*=-1,ii.z*=-1,T.isCubeTexture&&T.isRenderTargetTexture===!1&&(ii.y*=-1,ii.z*=-1),m.envMapRotation.value.setFromMatrix4(gx.makeRotationFromEuler(ii)),m.flipEnvMap.value=T.isCubeTexture&&T.isRenderTargetTexture===!1?-1:1,m.reflectivity.value=d.reflectivity,m.ior.value=d.ior,m.refractionRatio.value=d.refractionRatio),d.lightMap&&(m.lightMap.value=d.lightMap,m.lightMapIntensity.value=d.lightMapIntensity,t(d.lightMap,m.lightMapTransform)),d.aoMap&&(m.aoMap.value=d.aoMap,m.aoMapIntensity.value=d.aoMapIntensity,t(d.aoMap,m.aoMapTransform))}function o(m,d){m.diffuse.value.copy(d.color),m.opacity.value=d.opacity,d.map&&(m.map.value=d.map,t(d.map,m.mapTransform))}function s(m,d){m.dashSize.value=d.dashSize,m.totalSize.value=d.dashSize+d.gapSize,m.scale.value=d.scale}function l(m,d,b,T){m.diffuse.value.copy(d.color),m.opacity.value=d.opacity,m.size.value=d.size*b,m.scale.value=T*.5,d.map&&(m.map.value=d.map,t(d.map,m.uvTransform)),d.alphaMap&&(m.alphaMap.value=d.alphaMap,t(d.alphaMap,m.alphaMapTransform)),d.alphaTest>0&&(m.alphaTest.value=d.alphaTest)}function c(m,d){m.diffuse.value.copy(d.color),m.opacity.value=d.opacity,m.rotation.value=d.rotation,d.map&&(m.map.value=d.map,t(d.map,m.mapTransform)),d.alphaMap&&(m.alphaMap.value=d.alphaMap,t(d.alphaMap,m.alphaMapTransform)),d.alphaTest>0&&(m.alphaTest.value=d.alphaTest)}function u(m,d){m.specular.value.copy(d.specular),m.shininess.value=Math.max(d.shininess,1e-4)}function f(m,d){d.gradientMap&&(m.gradientMap.value=d.gradientMap)}function h(m,d){m.metalness.value=d.metalness,d.metalnessMap&&(m.metalnessMap.value=d.metalnessMap,t(d.metalnessMap,m.metalnessMapTransform)),m.roughness.value=d.roughness,d.roughnessMap&&(m.roughnessMap.value=d.roughnessMap,t(d.roughnessMap,m.roughnessMapTransform)),d.envMap&&(m.envMapIntensity.value=d.envMapIntensity)}function p(m,d,b){m.ior.value=d.ior,d.sheen>0&&(m.sheenColor.value.copy(d.sheenColor).multiplyScalar(d.sheen),m.sheenRoughness.value=d.sheenRoughness,d.sheenColorMap&&(m.sheenColorMap.value=d.sheenColorMap,t(d.sheenColorMap,m.sheenColorMapTransform)),d.sheenRoughnessMap&&(m.sheenRoughnessMap.value=d.sheenRoughnessMap,t(d.sheenRoughnessMap,m.sheenRoughnessMapTransform))),d.clearcoat>0&&(m.clearcoat.value=d.clearcoat,m.clearcoatRoughness.value=d.clearcoatRoughness,d.clearcoatMap&&(m.clearcoatMap.value=d.clearcoatMap,t(d.clearcoatMap,m.clearcoatMapTransform)),d.clearcoatRoughnessMap&&(m.clearcoatRoughnessMap.value=d.clearcoatRoughnessMap,t(d.clearcoatRoughnessMap,m.clearcoatRoughnessMapTransform)),d.clearcoatNormalMap&&(m.clearcoatNormalMap.value=d.clearcoatNormalMap,t(d.clearcoatNormalMap,m.clearcoatNormalMapTransform),m.clearcoatNormalScale.value.copy(d.clearcoatNormalScale),d.side===Ft&&m.clearcoatNormalScale.value.negate())),d.dispersion>0&&(m.dispersion.value=d.dispersion),d.iridescence>0&&(m.iridescence.value=d.iridescence,m.iridescenceIOR.value=d.iridescenceIOR,m.iridescenceThicknessMinimum.value=d.iridescenceThicknessRange[0],m.iridescenceThicknessMaximum.value=d.iridescenceThicknessRange[1],d.iridescenceMap&&(m.iridescenceMap.value=d.iridescenceMap,t(d.iridescenceMap,m.iridescenceMapTransform)),d.iridescenceThicknessMap&&(m.iridescenceThicknessMap.value=d.iridescenceThicknessMap,t(d.iridescenceThicknessMap,m.iridescenceThicknessMapTransform))),d.transmission>0&&(m.transmission.value=d.transmission,m.transmissionSamplerMap.value=b.texture,m.transmissionSamplerSize.value.set(b.width,b.height),d.transmissionMap&&(m.transmissionMap.value=d.transmissionMap,t(d.transmissionMap,m.transmissionMapTransform)),m.thickness.value=d.thickness,d.thicknessMap&&(m.thicknessMap.value=d.thicknessMap,t(d.thicknessMap,m.thicknessMapTransform)),m.attenuationDistance.value=d.attenuationDistance,m.attenuationColor.value.copy(d.attenuationColor)),d.anisotropy>0&&(m.anisotropyVector.value.set(d.anisotropy*Math.cos(d.anisotropyRotation),d.anisotropy*Math.sin(d.anisotropyRotation)),d.anisotropyMap&&(m.anisotropyMap.value=d.anisotropyMap,t(d.anisotropyMap,m.anisotropyMapTransform))),m.specularIntensity.value=d.specularIntensity,m.specularColor.value.copy(d.specularColor),d.specularColorMap&&(m.specularColorMap.value=d.specularColorMap,t(d.specularColorMap,m.specularColorMapTransform)),d.specularIntensityMap&&(m.specularIntensityMap.value=d.specularIntensityMap,t(d.specularIntensityMap,m.specularIntensityMapTransform))}function g(m,d){d.matcap&&(m.matcap.value=d.matcap)}function M(m,d){const b=e.get(d).light;m.referencePosition.value.setFromMatrixPosition(b.matrixWorld),m.nearDistance.value=b.shadow.camera.near,m.farDistance.value=b.shadow.camera.far}return{refreshFogUniforms:i,refreshMaterialUniforms:r}}function _x(n,e,t,i){let r={},a={},o=[];const s=n.getParameter(n.MAX_UNIFORM_BUFFER_BINDINGS);function l(b,T){const v=T.program;i.uniformBlockBinding(b,v)}function c(b,T){let v=r[b.id];v===void 0&&(g(b),v=u(b),r[b.id]=v,b.addEventListener("dispose",m));const D=T.program;i.updateUBOMapping(b,D);const w=e.render.frame;a[b.id]!==w&&(h(b),a[b.id]=w)}function u(b){const T=f();b.__bindingPointIndex=T;const v=n.createBuffer(),D=b.__size,w=b.usage;return n.bindBuffer(n.UNIFORM_BUFFER,v),n.bufferData(n.UNIFORM_BUFFER,D,w),n.bindBuffer(n.UNIFORM_BUFFER,null),n.bindBufferBase(n.UNIFORM_BUFFER,T,v),v}function f(){for(let b=0;b<s;b++)if(o.indexOf(b)===-1)return o.push(b),b;return console.error("THREE.WebGLRenderer: Maximum number of simultaneously usable uniforms groups reached."),0}function h(b){const T=r[b.id],v=b.uniforms,D=b.__cache;n.bindBuffer(n.UNIFORM_BUFFER,T);for(let w=0,R=v.length;w<R;w++){const L=Array.isArray(v[w])?v[w]:[v[w]];for(let E=0,y=L.length;E<y;E++){const C=L[E];if(p(C,w,E,D)===!0){const q=C.__offset,z=Array.isArray(C.value)?C.value:[C.value];let $=0;for(let J=0;J<z.length;J++){const V=z[J],ne=M(V);typeof V=="number"||typeof V=="boolean"?(C.__data[0]=V,n.bufferSubData(n.UNIFORM_BUFFER,q+$,C.__data)):V.isMatrix3?(C.__data[0]=V.elements[0],C.__data[1]=V.elements[1],C.__data[2]=V.elements[2],C.__data[3]=0,C.__data[4]=V.elements[3],C.__data[5]=V.elements[4],C.__data[6]=V.elements[5],C.__data[7]=0,C.__data[8]=V.elements[6],C.__data[9]=V.elements[7],C.__data[10]=V.elements[8],C.__data[11]=0):(V.toArray(C.__data,$),$+=ne.storage/Float32Array.BYTES_PER_ELEMENT)}n.bufferSubData(n.UNIFORM_BUFFER,q,C.__data)}}}n.bindBuffer(n.UNIFORM_BUFFER,null)}function p(b,T,v,D){const w=b.value,R=T+"_"+v;if(D[R]===void 0)return typeof w=="number"||typeof w=="boolean"?D[R]=w:D[R]=w.clone(),!0;{const L=D[R];if(typeof w=="number"||typeof w=="boolean"){if(L!==w)return D[R]=w,!0}else if(L.equals(w)===!1)return L.copy(w),!0}return!1}function g(b){const T=b.uniforms;let v=0;const D=16;for(let R=0,L=T.length;R<L;R++){const E=Array.isArray(T[R])?T[R]:[T[R]];for(let y=0,C=E.length;y<C;y++){const q=E[y],z=Array.isArray(q.value)?q.value:[q.value];for(let $=0,J=z.length;$<J;$++){const V=z[$],ne=M(V),G=v%D,le=G%ne.boundary,pe=G+le;v+=le,pe!==0&&D-pe<ne.storage&&(v+=D-pe),q.__data=new Float32Array(ne.storage/Float32Array.BYTES_PER_ELEMENT),q.__offset=v,v+=ne.storage}}}const w=v%D;return w>0&&(v+=D-w),b.__size=v,b.__cache={},this}function M(b){const T={boundary:0,storage:0};return typeof b=="number"||typeof b=="boolean"?(T.boundary=4,T.storage=4):b.isVector2?(T.boundary=8,T.storage=8):b.isVector3||b.isColor?(T.boundary=16,T.storage=12):b.isVector4?(T.boundary=16,T.storage=16):b.isMatrix3?(T.boundary=48,T.storage=48):b.isMatrix4?(T.boundary=64,T.storage=64):b.isTexture?console.warn("THREE.WebGLRenderer: Texture samplers can not be part of an uniforms group."):console.warn("THREE.WebGLRenderer: Unsupported uniform value type.",b),T}function m(b){const T=b.target;T.removeEventListener("dispose",m);const v=o.indexOf(T.__bindingPointIndex);o.splice(v,1),n.deleteBuffer(r[T.id]),delete r[T.id],delete a[T.id]}function d(){for(const b in r)n.deleteBuffer(r[b]);o=[],r={},a={}}return{bind:l,update:c,dispose:d}}class xx{constructor(e={}){const{canvas:t=sm(),context:i=null,depth:r=!0,stencil:a=!1,alpha:o=!1,antialias:s=!1,premultipliedAlpha:l=!0,preserveDrawingBuffer:c=!1,powerPreference:u="default",failIfMajorPerformanceCaveat:f=!1,reverseDepthBuffer:h=!1}=e;this.isWebGLRenderer=!0;let p;if(i!==null){if(typeof WebGLRenderingContext<"u"&&i instanceof WebGLRenderingContext)throw new Error("THREE.WebGLRenderer: WebGL 1 is not supported since r163.");p=i.getContextAttributes().alpha}else p=o;const g=new Uint32Array(4),M=new Int32Array(4);let m=null,d=null;const b=[],T=[];this.domElement=t,this.debug={checkShaderErrors:!0,onShaderError:null},this.autoClear=!0,this.autoClearColor=!0,this.autoClearDepth=!0,this.autoClearStencil=!0,this.sortObjects=!0,this.clippingPlanes=[],this.localClippingEnabled=!1,this._outputColorSpace=Kt,this.toneMapping=qn,this.toneMappingExposure=1;const v=this;let D=!1,w=0,R=0,L=null,E=-1,y=null;const C=new mt,q=new mt;let z=null;const $=new Ze(0);let J=0,V=t.width,ne=t.height,G=1,le=null,pe=null;const Ee=new mt(0,0,V,ne),Oe=new mt(0,0,V,ne);let et=!1;const X=new zc;let ie=!1,Se=!1;const ce=new gt,Re=new gt,De=new k,Be=new mt,ut={background:null,fog:null,environment:null,overrideMaterial:null,isScene:!0};let We=!1;function pt(){return L===null?G:1}let N=i;function Xt(x,I){return t.getContext(x,I)}try{const x={alpha:!0,depth:r,stencil:a,antialias:s,premultipliedAlpha:l,preserveDrawingBuffer:c,powerPreference:u,failIfMajorPerformanceCaveat:f};if("setAttribute"in t&&t.setAttribute("data-engine",`three.js r${ho}`),t.addEventListener("webglcontextlost",j,!1),t.addEventListener("webglcontextrestored",fe,!1),t.addEventListener("webglcontextcreationerror",de,!1),N===null){const I="webgl2";if(N=Xt(I,x),N===null)throw Xt(I)?new Error("Error creating WebGL context with your selected attributes."):new Error("Error creating WebGL context.")}}catch(x){throw console.error("THREE.WebGLRenderer: "+x.message),x}let ze,He,Ae,at,Te,A,_,F,Y,Z,W,ye,ue,me,$e,Q,ge,we,Ce,ve,Ge,Ne,nt,P;function oe(){ze=new E_(N),ze.init(),Ne=new cx(N,ze),He=new v_(N,ze,e,Ne),Ae=new sx(N,ze),He.reverseDepthBuffer&&h&&Ae.buffers.depth.setReversed(!0),at=new w_(N),Te=new $0,A=new lx(N,ze,Ae,Te,He,Ne,at),_=new x_(v),F=new b_(v),Y=new Im(N),nt=new m_(N,Y),Z=new T_(N,Y,at,nt),W=new C_(N,Z,Y,at),Ce=new R_(N,He,A),Q=new __(Te),ye=new W0(v,_,F,ze,He,nt,Q),ue=new vx(v,Te),me=new q0,$e=new Q0(ze),we=new p_(v,_,F,Ae,W,p,l),ge=new rx(v,W,He),P=new _x(N,at,He,Ae),ve=new g_(N,ze,at),Ge=new A_(N,ze,at),at.programs=ye.programs,v.capabilities=He,v.extensions=ze,v.properties=Te,v.renderLists=me,v.shadowMap=ge,v.state=Ae,v.info=at}oe();const H=new mx(v,N);this.xr=H,this.getContext=function(){return N},this.getContextAttributes=function(){return N.getContextAttributes()},this.forceContextLoss=function(){const x=ze.get("WEBGL_lose_context");x&&x.loseContext()},this.forceContextRestore=function(){const x=ze.get("WEBGL_lose_context");x&&x.restoreContext()},this.getPixelRatio=function(){return G},this.setPixelRatio=function(x){x!==void 0&&(G=x,this.setSize(V,ne,!1))},this.getSize=function(x){return x.set(V,ne)},this.setSize=function(x,I,O=!0){if(H.isPresenting){console.warn("THREE.WebGLRenderer: Can't change size while VR device is presenting.");return}V=x,ne=I,t.width=Math.floor(x*G),t.height=Math.floor(I*G),O===!0&&(t.style.width=x+"px",t.style.height=I+"px"),this.setViewport(0,0,x,I)},this.getDrawingBufferSize=function(x){return x.set(V*G,ne*G).floor()},this.setDrawingBufferSize=function(x,I,O){V=x,ne=I,G=O,t.width=Math.floor(x*O),t.height=Math.floor(I*O),this.setViewport(0,0,x,I)},this.getCurrentViewport=function(x){return x.copy(C)},this.getViewport=function(x){return x.copy(Ee)},this.setViewport=function(x,I,O,B){x.isVector4?Ee.set(x.x,x.y,x.z,x.w):Ee.set(x,I,O,B),Ae.viewport(C.copy(Ee).multiplyScalar(G).round())},this.getScissor=function(x){return x.copy(Oe)},this.setScissor=function(x,I,O,B){x.isVector4?Oe.set(x.x,x.y,x.z,x.w):Oe.set(x,I,O,B),Ae.scissor(q.copy(Oe).multiplyScalar(G).round())},this.getScissorTest=function(){return et},this.setScissorTest=function(x){Ae.setScissorTest(et=x)},this.setOpaqueSort=function(x){le=x},this.setTransparentSort=function(x){pe=x},this.getClearColor=function(x){return x.copy(we.getClearColor())},this.setClearColor=function(){we.setClearColor.apply(we,arguments)},this.getClearAlpha=function(){return we.getClearAlpha()},this.setClearAlpha=function(){we.setClearAlpha.apply(we,arguments)},this.clear=function(x=!0,I=!0,O=!0){let B=0;if(x){let U=!1;if(L!==null){const te=L.texture.format;U=te===_o||te===vo||te===go}if(U){const te=L.texture.type,he=te===Ln||te===hi||te===gr||te===Wi||te===po||te===mo,_e=we.getClearColor(),xe=we.getClearAlpha(),Pe=_e.r,Ie=_e.g,Me=_e.b;he?(g[0]=Pe,g[1]=Ie,g[2]=Me,g[3]=xe,N.clearBufferuiv(N.COLOR,0,g)):(M[0]=Pe,M[1]=Ie,M[2]=Me,M[3]=xe,N.clearBufferiv(N.COLOR,0,M))}else B|=N.COLOR_BUFFER_BIT}I&&(B|=N.DEPTH_BUFFER_BIT),O&&(B|=N.STENCIL_BUFFER_BIT,this.state.buffers.stencil.setMask(4294967295)),N.clear(B)},this.clearColor=function(){this.clear(!0,!1,!1)},this.clearDepth=function(){this.clear(!1,!0,!1)},this.clearStencil=function(){this.clear(!1,!1,!0)},this.dispose=function(){t.removeEventListener("webglcontextlost",j,!1),t.removeEventListener("webglcontextrestored",fe,!1),t.removeEventListener("webglcontextcreationerror",de,!1),me.dispose(),$e.dispose(),Te.dispose(),_.dispose(),F.dispose(),W.dispose(),nt.dispose(),P.dispose(),ye.dispose(),H.dispose(),H.removeEventListener("sessionstart",bo),H.removeEventListener("sessionend",Eo),Zn.stop()};function j(x){x.preventDefault(),console.log("THREE.WebGLRenderer: Context Lost."),D=!0}function fe(){console.log("THREE.WebGLRenderer: Context Restored."),D=!1;const x=at.autoReset,I=ge.enabled,O=ge.autoUpdate,B=ge.needsUpdate,U=ge.type;oe(),at.autoReset=x,ge.enabled=I,ge.autoUpdate=O,ge.needsUpdate=B,ge.type=U}function de(x){console.error("THREE.WebGLRenderer: A WebGL context could not be created. Reason: ",x.statusMessage)}function Le(x){const I=x.target;I.removeEventListener("dispose",Le),ft(I)}function ft(x){Et(x),Te.remove(x)}function Et(x){const I=Te.get(x).programs;I!==void 0&&(I.forEach(function(O){ye.releaseProgram(O)}),x.isShaderMaterial&&ye.releaseShaderCache(x))}this.renderBufferDirect=function(x,I,O,B,U,te){I===null&&(I=ut);const he=U.isMesh&&U.matrixWorld.determinant()<0,_e=du(x,I,O,B,U);Ae.setMaterial(B,he);let xe=O.index,Pe=1;if(B.wireframe===!0){if(xe=Z.getWireframeAttribute(O),xe===void 0)return;Pe=2}const Ie=O.drawRange,Me=O.attributes.position;let qe=Ie.start*Pe,it=(Ie.start+Ie.count)*Pe;te!==null&&(qe=Math.max(qe,te.start*Pe),it=Math.min(it,(te.start+te.count)*Pe)),xe!==null?(qe=Math.max(qe,0),it=Math.min(it,xe.count)):Me!=null&&(qe=Math.max(qe,0),it=Math.min(it,Me.count));const st=it-qe;if(st<0||st===1/0)return;nt.setup(U,B,_e,O,xe);let Dt,Ye=ve;if(xe!==null&&(Dt=Y.get(xe),Ye=Ge,Ye.setIndex(Dt)),U.isMesh)B.wireframe===!0?(Ae.setLineWidth(B.wireframeLinewidth*pt()),Ye.setMode(N.LINES)):Ye.setMode(N.TRIANGLES);else if(U.isLine){let be=B.linewidth;be===void 0&&(be=1),Ae.setLineWidth(be*pt()),U.isLineSegments?Ye.setMode(N.LINES):U.isLineLoop?Ye.setMode(N.LINE_LOOP):Ye.setMode(N.LINE_STRIP)}else U.isPoints?Ye.setMode(N.POINTS):U.isSprite&&Ye.setMode(N.TRIANGLES);if(U.isBatchedMesh)if(U._multiDrawInstances!==null)Ye.renderMultiDrawInstances(U._multiDrawStarts,U._multiDrawCounts,U._multiDrawCount,U._multiDrawInstances);else if(ze.get("WEBGL_multi_draw"))Ye.renderMultiDraw(U._multiDrawStarts,U._multiDrawCounts,U._multiDrawCount);else{const be=U._multiDrawStarts,vn=U._multiDrawCounts,je=U._multiDrawCount,Qt=xe?Y.get(xe).bytesPerElement:1,xi=Te.get(B).currentProgram.getUniforms();for(let zt=0;zt<je;zt++)xi.setValue(N,"_gl_DrawID",zt),Ye.render(be[zt]/Qt,vn[zt])}else if(U.isInstancedMesh)Ye.renderInstances(qe,st,U.count);else if(O.isInstancedBufferGeometry){const be=O._maxInstanceCount!==void 0?O._maxInstanceCount:1/0,vn=Math.min(O.instanceCount,be);Ye.renderInstances(qe,st,vn)}else Ye.render(qe,st)};function Ke(x,I,O){x.transparent===!0&&x.side===wn&&x.forceSinglePass===!1?(x.side=Ft,x.needsUpdate=!0,Ar(x,I,O),x.side=jn,x.needsUpdate=!0,Ar(x,I,O),x.side=wn):Ar(x,I,O)}this.compile=function(x,I,O=null){O===null&&(O=x),d=$e.get(O),d.init(I),T.push(d),O.traverseVisible(function(U){U.isLight&&U.layers.test(I.layers)&&(d.pushLight(U),U.castShadow&&d.pushShadow(U))}),x!==O&&x.traverseVisible(function(U){U.isLight&&U.layers.test(I.layers)&&(d.pushLight(U),U.castShadow&&d.pushShadow(U))}),d.setupLights();const B=new Set;return x.traverse(function(U){if(!(U.isMesh||U.isPoints||U.isLine||U.isSprite))return;const te=U.material;if(te)if(Array.isArray(te))for(let he=0;he<te.length;he++){const _e=te[he];Ke(_e,O,U),B.add(_e)}else Ke(te,O,U),B.add(te)}),T.pop(),d=null,B},this.compileAsync=function(x,I,O=null){const B=this.compile(x,I,O);return new Promise(U=>{function te(){if(B.forEach(function(he){Te.get(he).currentProgram.isReady()&&B.delete(he)}),B.size===0){U(x);return}setTimeout(te,10)}ze.get("KHR_parallel_shader_compile")!==null?te():setTimeout(te,10)})};let Jt=null;function gn(x){Jt&&Jt(x)}function bo(){Zn.stop()}function Eo(){Zn.start()}const Zn=new Hc;Zn.setAnimationLoop(gn),typeof self<"u"&&Zn.setContext(self),this.setAnimationLoop=function(x){Jt=x,H.setAnimationLoop(x),x===null?Zn.stop():Zn.start()},H.addEventListener("sessionstart",bo),H.addEventListener("sessionend",Eo),this.render=function(x,I){if(I!==void 0&&I.isCamera!==!0){console.error("THREE.WebGLRenderer.render: camera is not an instance of THREE.Camera.");return}if(D===!0)return;if(x.matrixWorldAutoUpdate===!0&&x.updateMatrixWorld(),I.parent===null&&I.matrixWorldAutoUpdate===!0&&I.updateMatrixWorld(),H.enabled===!0&&H.isPresenting===!0&&(H.cameraAutoUpdate===!0&&H.updateCamera(I),I=H.getCamera()),x.isScene===!0&&x.onBeforeRender(v,x,I,L),d=$e.get(x,T.length),d.init(I),T.push(d),Re.multiplyMatrices(I.projectionMatrix,I.matrixWorldInverse),X.setFromProjectionMatrix(Re),Se=this.localClippingEnabled,ie=Q.init(this.clippingPlanes,Se),m=me.get(x,b.length),m.init(),b.push(m),H.enabled===!0&&H.isPresenting===!0){const te=v.xr.getDepthSensingMesh();te!==null&&wa(te,I,-1/0,v.sortObjects)}wa(x,I,0,v.sortObjects),m.finish(),v.sortObjects===!0&&m.sort(le,pe),We=H.enabled===!1||H.isPresenting===!1||H.hasDepthSensing()===!1,We&&we.addToRenderList(m,x),this.info.render.frame++,ie===!0&&Q.beginShadows();const O=d.state.shadowsArray;ge.render(O,x,I),ie===!0&&Q.endShadows(),this.info.autoReset===!0&&this.info.reset();const B=m.opaque,U=m.transmissive;if(d.setupLights(),I.isArrayCamera){const te=I.cameras;if(U.length>0)for(let he=0,_e=te.length;he<_e;he++){const xe=te[he];Ao(B,U,x,xe)}We&&we.render(x);for(let he=0,_e=te.length;he<_e;he++){const xe=te[he];To(m,x,xe,xe.viewport)}}else U.length>0&&Ao(B,U,x,I),We&&we.render(x),To(m,x,I);L!==null&&(A.updateMultisampleRenderTarget(L),A.updateRenderTargetMipmap(L)),x.isScene===!0&&x.onAfterRender(v,x,I),nt.resetDefaultState(),E=-1,y=null,T.pop(),T.length>0?(d=T[T.length-1],ie===!0&&Q.setGlobalState(v.clippingPlanes,d.state.camera)):d=null,b.pop(),b.length>0?m=b[b.length-1]:m=null};function wa(x,I,O,B){if(x.visible===!1)return;if(x.layers.test(I.layers)){if(x.isGroup)O=x.renderOrder;else if(x.isLOD)x.autoUpdate===!0&&x.update(I);else if(x.isLight)d.pushLight(x),x.castShadow&&d.pushShadow(x);else if(x.isSprite){if(!x.frustumCulled||X.intersectsSprite(x)){B&&Be.setFromMatrixPosition(x.matrixWorld).applyMatrix4(Re);const he=W.update(x),_e=x.material;_e.visible&&m.push(x,he,_e,O,Be.z,null)}}else if((x.isMesh||x.isLine||x.isPoints)&&(!x.frustumCulled||X.intersectsObject(x))){const he=W.update(x),_e=x.material;if(B&&(x.boundingSphere!==void 0?(x.boundingSphere===null&&x.computeBoundingSphere(),Be.copy(x.boundingSphere.center)):(he.boundingSphere===null&&he.computeBoundingSphere(),Be.copy(he.boundingSphere.center)),Be.applyMatrix4(x.matrixWorld).applyMatrix4(Re)),Array.isArray(_e)){const xe=he.groups;for(let Pe=0,Ie=xe.length;Pe<Ie;Pe++){const Me=xe[Pe],qe=_e[Me.materialIndex];qe&&qe.visible&&m.push(x,he,qe,O,Be.z,Me)}}else _e.visible&&m.push(x,he,_e,O,Be.z,null)}}const te=x.children;for(let he=0,_e=te.length;he<_e;he++)wa(te[he],I,O,B)}function To(x,I,O,B){const U=x.opaque,te=x.transmissive,he=x.transparent;d.setupLightsView(O),ie===!0&&Q.setGlobalState(v.clippingPlanes,O),B&&Ae.viewport(C.copy(B)),U.length>0&&Tr(U,I,O),te.length>0&&Tr(te,I,O),he.length>0&&Tr(he,I,O),Ae.buffers.depth.setTest(!0),Ae.buffers.depth.setMask(!0),Ae.buffers.color.setMask(!0),Ae.setPolygonOffset(!1)}function Ao(x,I,O,B){if((O.isScene===!0?O.overrideMaterial:null)!==null)return;d.state.transmissionRenderTarget[B.id]===void 0&&(d.state.transmissionRenderTarget[B.id]=new fi(1,1,{generateMipmaps:!0,type:ze.has("EXT_color_buffer_half_float")||ze.has("EXT_color_buffer_float")?xr:Ln,minFilter:ui,samples:4,stencilBuffer:a,resolveDepthBuffer:!1,resolveStencilBuffer:!1,colorSpace:Xe.workingColorSpace}));const te=d.state.transmissionRenderTarget[B.id],he=B.viewport||C;te.setSize(he.z,he.w);const _e=v.getRenderTarget();v.setRenderTarget(te),v.getClearColor($),J=v.getClearAlpha(),J<1&&v.setClearColor(16777215,.5),v.clear(),We&&we.render(O);const xe=v.toneMapping;v.toneMapping=qn;const Pe=B.viewport;if(B.viewport!==void 0&&(B.viewport=void 0),d.setupLightsView(B),ie===!0&&Q.setGlobalState(v.clippingPlanes,B),Tr(x,O,B),A.updateMultisampleRenderTarget(te),A.updateRenderTargetMipmap(te),ze.has("WEBGL_multisampled_render_to_texture")===!1){let Ie=!1;for(let Me=0,qe=I.length;Me<qe;Me++){const it=I[Me],st=it.object,Dt=it.geometry,Ye=it.material,be=it.group;if(Ye.side===wn&&st.layers.test(B.layers)){const vn=Ye.side;Ye.side=Ft,Ye.needsUpdate=!0,wo(st,O,B,Dt,Ye,be),Ye.side=vn,Ye.needsUpdate=!0,Ie=!0}}Ie===!0&&(A.updateMultisampleRenderTarget(te),A.updateRenderTargetMipmap(te))}v.setRenderTarget(_e),v.setClearColor($,J),Pe!==void 0&&(B.viewport=Pe),v.toneMapping=xe}function Tr(x,I,O){const B=I.isScene===!0?I.overrideMaterial:null;for(let U=0,te=x.length;U<te;U++){const he=x[U],_e=he.object,xe=he.geometry,Pe=B===null?he.material:B,Ie=he.group;_e.layers.test(O.layers)&&wo(_e,I,O,xe,Pe,Ie)}}function wo(x,I,O,B,U,te){x.onBeforeRender(v,I,O,B,U,te),x.modelViewMatrix.multiplyMatrices(O.matrixWorldInverse,x.matrixWorld),x.normalMatrix.getNormalMatrix(x.modelViewMatrix),U.onBeforeRender(v,I,O,B,x,te),U.transparent===!0&&U.side===wn&&U.forceSinglePass===!1?(U.side=Ft,U.needsUpdate=!0,v.renderBufferDirect(O,I,B,U,x,te),U.side=jn,U.needsUpdate=!0,v.renderBufferDirect(O,I,B,U,x,te),U.side=wn):v.renderBufferDirect(O,I,B,U,x,te),x.onAfterRender(v,I,O,B,U,te)}function Ar(x,I,O){I.isScene!==!0&&(I=ut);const B=Te.get(x),U=d.state.lights,te=d.state.shadowsArray,he=U.state.version,_e=ye.getParameters(x,U.state,te,I,O),xe=ye.getProgramCacheKey(_e);let Pe=B.programs;B.environment=x.isMeshStandardMaterial?I.environment:null,B.fog=I.fog,B.envMap=(x.isMeshStandardMaterial?F:_).get(x.envMap||B.environment),B.envMapRotation=B.environment!==null&&x.envMap===null?I.environmentRotation:x.envMapRotation,Pe===void 0&&(x.addEventListener("dispose",Le),Pe=new Map,B.programs=Pe);let Ie=Pe.get(xe);if(Ie!==void 0){if(B.currentProgram===Ie&&B.lightsStateVersion===he)return Co(x,_e),Ie}else _e.uniforms=ye.getUniforms(x),x.onBeforeCompile(_e,v),Ie=ye.acquireProgram(_e,xe),Pe.set(xe,Ie),B.uniforms=_e.uniforms;const Me=B.uniforms;return(!x.isShaderMaterial&&!x.isRawShaderMaterial||x.clipping===!0)&&(Me.clippingPlanes=Q.uniform),Co(x,_e),B.needsLights=fu(x),B.lightsStateVersion=he,B.needsLights&&(Me.ambientLightColor.value=U.state.ambient,Me.lightProbe.value=U.state.probe,Me.directionalLights.value=U.state.directional,Me.directionalLightShadows.value=U.state.directionalShadow,Me.spotLights.value=U.state.spot,Me.spotLightShadows.value=U.state.spotShadow,Me.rectAreaLights.value=U.state.rectArea,Me.ltc_1.value=U.state.rectAreaLTC1,Me.ltc_2.value=U.state.rectAreaLTC2,Me.pointLights.value=U.state.point,Me.pointLightShadows.value=U.state.pointShadow,Me.hemisphereLights.value=U.state.hemi,Me.directionalShadowMap.value=U.state.directionalShadowMap,Me.directionalShadowMatrix.value=U.state.directionalShadowMatrix,Me.spotShadowMap.value=U.state.spotShadowMap,Me.spotLightMatrix.value=U.state.spotLightMatrix,Me.spotLightMap.value=U.state.spotLightMap,Me.pointShadowMap.value=U.state.pointShadowMap,Me.pointShadowMatrix.value=U.state.pointShadowMatrix),B.currentProgram=Ie,B.uniformsList=null,Ie}function Ro(x){if(x.uniformsList===null){const I=x.currentProgram.getUniforms();x.uniformsList=oa.seqWithValue(I.seq,x.uniforms)}return x.uniformsList}function Co(x,I){const O=Te.get(x);O.outputColorSpace=I.outputColorSpace,O.batching=I.batching,O.batchingColor=I.batchingColor,O.instancing=I.instancing,O.instancingColor=I.instancingColor,O.instancingMorph=I.instancingMorph,O.skinning=I.skinning,O.morphTargets=I.morphTargets,O.morphNormals=I.morphNormals,O.morphColors=I.morphColors,O.morphTargetsCount=I.morphTargetsCount,O.numClippingPlanes=I.numClippingPlanes,O.numIntersection=I.numClipIntersection,O.vertexAlphas=I.vertexAlphas,O.vertexTangents=I.vertexTangents,O.toneMapping=I.toneMapping}function du(x,I,O,B,U){I.isScene!==!0&&(I=ut),A.resetTextureUnits();const te=I.fog,he=B.isMeshStandardMaterial?I.environment:null,_e=L===null?v.outputColorSpace:L.isXRRenderTarget===!0?L.texture.colorSpace:ji,xe=(B.isMeshStandardMaterial?F:_).get(B.envMap||he),Pe=B.vertexColors===!0&&!!O.attributes.color&&O.attributes.color.itemSize===4,Ie=!!O.attributes.tangent&&(!!B.normalMap||B.anisotropy>0),Me=!!O.morphAttributes.position,qe=!!O.morphAttributes.normal,it=!!O.morphAttributes.color;let st=qn;B.toneMapped&&(L===null||L.isXRRenderTarget===!0)&&(st=v.toneMapping);const Dt=O.morphAttributes.position||O.morphAttributes.normal||O.morphAttributes.color,Ye=Dt!==void 0?Dt.length:0,be=Te.get(B),vn=d.state.lights;if(ie===!0&&(Se===!0||x!==y)){const qt=x===y&&B.id===E;Q.setState(B,x,qt)}let je=!1;B.version===be.__version?(be.needsLights&&be.lightsStateVersion!==vn.state.version||be.outputColorSpace!==_e||U.isBatchedMesh&&be.batching===!1||!U.isBatchedMesh&&be.batching===!0||U.isBatchedMesh&&be.batchingColor===!0&&U.colorTexture===null||U.isBatchedMesh&&be.batchingColor===!1&&U.colorTexture!==null||U.isInstancedMesh&&be.instancing===!1||!U.isInstancedMesh&&be.instancing===!0||U.isSkinnedMesh&&be.skinning===!1||!U.isSkinnedMesh&&be.skinning===!0||U.isInstancedMesh&&be.instancingColor===!0&&U.instanceColor===null||U.isInstancedMesh&&be.instancingColor===!1&&U.instanceColor!==null||U.isInstancedMesh&&be.instancingMorph===!0&&U.morphTexture===null||U.isInstancedMesh&&be.instancingMorph===!1&&U.morphTexture!==null||be.envMap!==xe||B.fog===!0&&be.fog!==te||be.numClippingPlanes!==void 0&&(be.numClippingPlanes!==Q.numPlanes||be.numIntersection!==Q.numIntersection)||be.vertexAlphas!==Pe||be.vertexTangents!==Ie||be.morphTargets!==Me||be.morphNormals!==qe||be.morphColors!==it||be.toneMapping!==st||be.morphTargetsCount!==Ye)&&(je=!0):(je=!0,be.__version=B.version);let Qt=be.currentProgram;je===!0&&(Qt=Ar(B,I,U));let xi=!1,zt=!1,nr=!1;const ot=Qt.getUniforms(),un=be.uniforms;if(Ae.useProgram(Qt.program)&&(xi=!0,zt=!0,nr=!0),B.id!==E&&(E=B.id,zt=!0),xi||y!==x){Ae.buffers.depth.getReversed()?(ce.copy(x.projectionMatrix),lm(ce),cm(ce),ot.setValue(N,"projectionMatrix",ce)):ot.setValue(N,"projectionMatrix",x.projectionMatrix),ot.setValue(N,"viewMatrix",x.matrixWorldInverse);const Fn=ot.map.cameraPosition;Fn!==void 0&&Fn.setValue(N,De.setFromMatrixPosition(x.matrixWorld)),He.logarithmicDepthBuffer&&ot.setValue(N,"logDepthBufFC",2/(Math.log(x.far+1)/Math.LN2)),(B.isMeshPhongMaterial||B.isMeshToonMaterial||B.isMeshLambertMaterial||B.isMeshBasicMaterial||B.isMeshStandardMaterial||B.isShaderMaterial)&&ot.setValue(N,"isOrthographic",x.isOrthographicCamera===!0),y!==x&&(y=x,zt=!0,nr=!0)}if(U.isSkinnedMesh){ot.setOptional(N,U,"bindMatrix"),ot.setOptional(N,U,"bindMatrixInverse");const qt=U.skeleton;qt&&(qt.boneTexture===null&&qt.computeBoneTexture(),ot.setValue(N,"boneTexture",qt.boneTexture,A))}U.isBatchedMesh&&(ot.setOptional(N,U,"batchingTexture"),ot.setValue(N,"batchingTexture",U._matricesTexture,A),ot.setOptional(N,U,"batchingIdTexture"),ot.setValue(N,"batchingIdTexture",U._indirectTexture,A),ot.setOptional(N,U,"batchingColorTexture"),U._colorsTexture!==null&&ot.setValue(N,"batchingColorTexture",U._colorsTexture,A));const ir=O.morphAttributes;if((ir.position!==void 0||ir.normal!==void 0||ir.color!==void 0)&&Ce.update(U,O,Qt),(zt||be.receiveShadow!==U.receiveShadow)&&(be.receiveShadow=U.receiveShadow,ot.setValue(N,"receiveShadow",U.receiveShadow)),B.isMeshGouraudMaterial&&B.envMap!==null&&(un.envMap.value=xe,un.flipEnvMap.value=xe.isCubeTexture&&xe.isRenderTargetTexture===!1?-1:1),B.isMeshStandardMaterial&&B.envMap===null&&I.environment!==null&&(un.envMapIntensity.value=I.environmentIntensity),zt&&(ot.setValue(N,"toneMappingExposure",v.toneMappingExposure),be.needsLights&&hu(un,nr),te&&B.fog===!0&&ue.refreshFogUniforms(un,te),ue.refreshMaterialUniforms(un,B,G,ne,d.state.transmissionRenderTarget[x.id]),oa.upload(N,Ro(be),un,A)),B.isShaderMaterial&&B.uniformsNeedUpdate===!0&&(oa.upload(N,Ro(be),un,A),B.uniformsNeedUpdate=!1),B.isSpriteMaterial&&ot.setValue(N,"center",U.center),ot.setValue(N,"modelViewMatrix",U.modelViewMatrix),ot.setValue(N,"normalMatrix",U.normalMatrix),ot.setValue(N,"modelMatrix",U.matrixWorld),B.isShaderMaterial||B.isRawShaderMaterial){const qt=B.uniformsGroups;for(let Fn=0,On=qt.length;Fn<On;Fn++){const Po=qt[Fn];P.update(Po,Qt),P.bind(Po,Qt)}}return Qt}function hu(x,I){x.ambientLightColor.needsUpdate=I,x.lightProbe.needsUpdate=I,x.directionalLights.needsUpdate=I,x.directionalLightShadows.needsUpdate=I,x.pointLights.needsUpdate=I,x.pointLightShadows.needsUpdate=I,x.spotLights.needsUpdate=I,x.spotLightShadows.needsUpdate=I,x.rectAreaLights.needsUpdate=I,x.hemisphereLights.needsUpdate=I}function fu(x){return x.isMeshLambertMaterial||x.isMeshToonMaterial||x.isMeshPhongMaterial||x.isMeshStandardMaterial||x.isShadowMaterial||x.isShaderMaterial&&x.lights===!0}this.getActiveCubeFace=function(){return w},this.getActiveMipmapLevel=function(){return R},this.getRenderTarget=function(){return L},this.setRenderTargetTextures=function(x,I,O){Te.get(x.texture).__webglTexture=I,Te.get(x.depthTexture).__webglTexture=O;const B=Te.get(x);B.__hasExternalTextures=!0,B.__autoAllocateDepthBuffer=O===void 0,B.__autoAllocateDepthBuffer||ze.has("WEBGL_multisampled_render_to_texture")===!0&&(console.warn("THREE.WebGLRenderer: Render-to-texture extension was disabled because an external texture was provided"),B.__useRenderToTexture=!1)},this.setRenderTargetFramebuffer=function(x,I){const O=Te.get(x);O.__webglFramebuffer=I,O.__useDefaultFramebuffer=I===void 0},this.setRenderTarget=function(x,I=0,O=0){L=x,w=I,R=O;let B=!0,U=null,te=!1,he=!1;if(x){const xe=Te.get(x);if(xe.__useDefaultFramebuffer!==void 0)Ae.bindFramebuffer(N.FRAMEBUFFER,null),B=!1;else if(xe.__webglFramebuffer===void 0)A.setupRenderTarget(x);else if(xe.__hasExternalTextures)A.rebindTextures(x,Te.get(x.texture).__webglTexture,Te.get(x.depthTexture).__webglTexture);else if(x.depthBuffer){const Me=x.depthTexture;if(xe.__boundDepthTexture!==Me){if(Me!==null&&Te.has(Me)&&(x.width!==Me.image.width||x.height!==Me.image.height))throw new Error("WebGLRenderTarget: Attached DepthTexture is initialized to the incorrect size.");A.setupDepthRenderbuffer(x)}}const Pe=x.texture;(Pe.isData3DTexture||Pe.isDataArrayTexture||Pe.isCompressedArrayTexture)&&(he=!0);const Ie=Te.get(x).__webglFramebuffer;x.isWebGLCubeRenderTarget?(Array.isArray(Ie[I])?U=Ie[I][O]:U=Ie[I],te=!0):x.samples>0&&A.useMultisampledRTT(x)===!1?U=Te.get(x).__webglMultisampledFramebuffer:Array.isArray(Ie)?U=Ie[O]:U=Ie,C.copy(x.viewport),q.copy(x.scissor),z=x.scissorTest}else C.copy(Ee).multiplyScalar(G).floor(),q.copy(Oe).multiplyScalar(G).floor(),z=et;if(Ae.bindFramebuffer(N.FRAMEBUFFER,U)&&B&&Ae.drawBuffers(x,U),Ae.viewport(C),Ae.scissor(q),Ae.setScissorTest(z),te){const xe=Te.get(x.texture);N.framebufferTexture2D(N.FRAMEBUFFER,N.COLOR_ATTACHMENT0,N.TEXTURE_CUBE_MAP_POSITIVE_X+I,xe.__webglTexture,O)}else if(he){const xe=Te.get(x.texture),Pe=I||0;N.framebufferTextureLayer(N.FRAMEBUFFER,N.COLOR_ATTACHMENT0,xe.__webglTexture,O||0,Pe)}E=-1},this.readRenderTargetPixels=function(x,I,O,B,U,te,he){if(!(x&&x.isWebGLRenderTarget)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");return}let _e=Te.get(x).__webglFramebuffer;if(x.isWebGLCubeRenderTarget&&he!==void 0&&(_e=_e[he]),_e){Ae.bindFramebuffer(N.FRAMEBUFFER,_e);try{const xe=x.texture,Pe=xe.format,Ie=xe.type;if(!He.textureFormatReadable(Pe)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in RGBA or implementation defined format.");return}if(!He.textureTypeReadable(Ie)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in UnsignedByteType or implementation defined type.");return}I>=0&&I<=x.width-B&&O>=0&&O<=x.height-U&&N.readPixels(I,O,B,U,Ne.convert(Pe),Ne.convert(Ie),te)}finally{const xe=L!==null?Te.get(L).__webglFramebuffer:null;Ae.bindFramebuffer(N.FRAMEBUFFER,xe)}}},this.readRenderTargetPixelsAsync=async function(x,I,O,B,U,te,he){if(!(x&&x.isWebGLRenderTarget))throw new Error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");let _e=Te.get(x).__webglFramebuffer;if(x.isWebGLCubeRenderTarget&&he!==void 0&&(_e=_e[he]),_e){const xe=x.texture,Pe=xe.format,Ie=xe.type;if(!He.textureFormatReadable(Pe))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in RGBA or implementation defined format.");if(!He.textureTypeReadable(Ie))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in UnsignedByteType or implementation defined type.");if(I>=0&&I<=x.width-B&&O>=0&&O<=x.height-U){Ae.bindFramebuffer(N.FRAMEBUFFER,_e);const Me=N.createBuffer();N.bindBuffer(N.PIXEL_PACK_BUFFER,Me),N.bufferData(N.PIXEL_PACK_BUFFER,te.byteLength,N.STREAM_READ),N.readPixels(I,O,B,U,Ne.convert(Pe),Ne.convert(Ie),0);const qe=L!==null?Te.get(L).__webglFramebuffer:null;Ae.bindFramebuffer(N.FRAMEBUFFER,qe);const it=N.fenceSync(N.SYNC_GPU_COMMANDS_COMPLETE,0);return N.flush(),await om(N,it,4),N.bindBuffer(N.PIXEL_PACK_BUFFER,Me),N.getBufferSubData(N.PIXEL_PACK_BUFFER,0,te),N.deleteBuffer(Me),N.deleteSync(it),te}else throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: requested read bounds are out of range.")}},this.copyFramebufferToTexture=function(x,I=null,O=0){x.isTexture!==!0&&(hr("WebGLRenderer: copyFramebufferToTexture function signature has changed."),I=arguments[0]||null,x=arguments[1]);const B=Math.pow(2,-O),U=Math.floor(x.image.width*B),te=Math.floor(x.image.height*B),he=I!==null?I.x:0,_e=I!==null?I.y:0;A.setTexture2D(x,0),N.copyTexSubImage2D(N.TEXTURE_2D,O,0,0,he,_e,U,te),Ae.unbindTexture()},this.copyTextureToTexture=function(x,I,O=null,B=null,U=0){x.isTexture!==!0&&(hr("WebGLRenderer: copyTextureToTexture function signature has changed."),B=arguments[0]||null,x=arguments[1],I=arguments[2],U=arguments[3]||0,O=null);let te,he,_e,xe,Pe,Ie,Me,qe,it;const st=x.isCompressedTexture?x.mipmaps[U]:x.image;O!==null?(te=O.max.x-O.min.x,he=O.max.y-O.min.y,_e=O.isBox3?O.max.z-O.min.z:1,xe=O.min.x,Pe=O.min.y,Ie=O.isBox3?O.min.z:0):(te=st.width,he=st.height,_e=st.depth||1,xe=0,Pe=0,Ie=0),B!==null?(Me=B.x,qe=B.y,it=B.z):(Me=0,qe=0,it=0);const Dt=Ne.convert(I.format),Ye=Ne.convert(I.type);let be;I.isData3DTexture?(A.setTexture3D(I,0),be=N.TEXTURE_3D):I.isDataArrayTexture||I.isCompressedArrayTexture?(A.setTexture2DArray(I,0),be=N.TEXTURE_2D_ARRAY):(A.setTexture2D(I,0),be=N.TEXTURE_2D),N.pixelStorei(N.UNPACK_FLIP_Y_WEBGL,I.flipY),N.pixelStorei(N.UNPACK_PREMULTIPLY_ALPHA_WEBGL,I.premultiplyAlpha),N.pixelStorei(N.UNPACK_ALIGNMENT,I.unpackAlignment);const vn=N.getParameter(N.UNPACK_ROW_LENGTH),je=N.getParameter(N.UNPACK_IMAGE_HEIGHT),Qt=N.getParameter(N.UNPACK_SKIP_PIXELS),xi=N.getParameter(N.UNPACK_SKIP_ROWS),zt=N.getParameter(N.UNPACK_SKIP_IMAGES);N.pixelStorei(N.UNPACK_ROW_LENGTH,st.width),N.pixelStorei(N.UNPACK_IMAGE_HEIGHT,st.height),N.pixelStorei(N.UNPACK_SKIP_PIXELS,xe),N.pixelStorei(N.UNPACK_SKIP_ROWS,Pe),N.pixelStorei(N.UNPACK_SKIP_IMAGES,Ie);const nr=x.isDataArrayTexture||x.isData3DTexture,ot=I.isDataArrayTexture||I.isData3DTexture;if(x.isRenderTargetTexture||x.isDepthTexture){const un=Te.get(x),ir=Te.get(I),qt=Te.get(un.__renderTarget),Fn=Te.get(ir.__renderTarget);Ae.bindFramebuffer(N.READ_FRAMEBUFFER,qt.__webglFramebuffer),Ae.bindFramebuffer(N.DRAW_FRAMEBUFFER,Fn.__webglFramebuffer);for(let On=0;On<_e;On++)nr&&N.framebufferTextureLayer(N.READ_FRAMEBUFFER,N.COLOR_ATTACHMENT0,Te.get(x).__webglTexture,U,Ie+On),x.isDepthTexture?(ot&&N.framebufferTextureLayer(N.DRAW_FRAMEBUFFER,N.COLOR_ATTACHMENT0,Te.get(I).__webglTexture,U,it+On),N.blitFramebuffer(xe,Pe,te,he,Me,qe,te,he,N.DEPTH_BUFFER_BIT,N.NEAREST)):ot?N.copyTexSubImage3D(be,U,Me,qe,it+On,xe,Pe,te,he):N.copyTexSubImage2D(be,U,Me,qe,it+On,xe,Pe,te,he);Ae.bindFramebuffer(N.READ_FRAMEBUFFER,null),Ae.bindFramebuffer(N.DRAW_FRAMEBUFFER,null)}else ot?x.isDataTexture||x.isData3DTexture?N.texSubImage3D(be,U,Me,qe,it,te,he,_e,Dt,Ye,st.data):I.isCompressedArrayTexture?N.compressedTexSubImage3D(be,U,Me,qe,it,te,he,_e,Dt,st.data):N.texSubImage3D(be,U,Me,qe,it,te,he,_e,Dt,Ye,st):x.isDataTexture?N.texSubImage2D(N.TEXTURE_2D,U,Me,qe,te,he,Dt,Ye,st.data):x.isCompressedTexture?N.compressedTexSubImage2D(N.TEXTURE_2D,U,Me,qe,st.width,st.height,Dt,st.data):N.texSubImage2D(N.TEXTURE_2D,U,Me,qe,te,he,Dt,Ye,st);N.pixelStorei(N.UNPACK_ROW_LENGTH,vn),N.pixelStorei(N.UNPACK_IMAGE_HEIGHT,je),N.pixelStorei(N.UNPACK_SKIP_PIXELS,Qt),N.pixelStorei(N.UNPACK_SKIP_ROWS,xi),N.pixelStorei(N.UNPACK_SKIP_IMAGES,zt),U===0&&I.generateMipmaps&&N.generateMipmap(be),Ae.unbindTexture()},this.copyTextureToTexture3D=function(x,I,O=null,B=null,U=0){return x.isTexture!==!0&&(hr("WebGLRenderer: copyTextureToTexture3D function signature has changed."),O=arguments[0]||null,B=arguments[1]||null,x=arguments[2],I=arguments[3],U=arguments[4]||0),hr('WebGLRenderer: copyTextureToTexture3D function has been deprecated. Use "copyTextureToTexture" instead.'),this.copyTextureToTexture(x,I,O,B,U)},this.initRenderTarget=function(x){Te.get(x).__webglFramebuffer===void 0&&A.setupRenderTarget(x)},this.initTexture=function(x){x.isCubeTexture?A.setTextureCube(x,0):x.isData3DTexture?A.setTexture3D(x,0):x.isDataArrayTexture||x.isCompressedArrayTexture?A.setTexture2DArray(x,0):A.setTexture2D(x,0),Ae.unbindTexture()},this.resetState=function(){w=0,R=0,L=null,Ae.reset(),nt.reset()},typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}get coordinateSystem(){return Cn}get outputColorSpace(){return this._outputColorSpace}set outputColorSpace(e){this._outputColorSpace=e;const t=this.getContext();t.drawingBufferColorspace=Xe._getDrawingBufferColorSpace(e),t.unpackColorSpace=Xe._getUnpackColorSpace()}}class Mx extends Bt{constructor(){super(),this.isScene=!0,this.type="Scene",this.background=null,this.environment=null,this.fog=null,this.backgroundBlurriness=0,this.backgroundIntensity=1,this.backgroundRotation=new In,this.environmentIntensity=1,this.environmentRotation=new In,this.overrideMaterial=null,typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}copy(e,t){return super.copy(e,t),e.background!==null&&(this.background=e.background.clone()),e.environment!==null&&(this.environment=e.environment.clone()),e.fog!==null&&(this.fog=e.fog.clone()),this.backgroundBlurriness=e.backgroundBlurriness,this.backgroundIntensity=e.backgroundIntensity,this.backgroundRotation.copy(e.backgroundRotation),this.environmentIntensity=e.environmentIntensity,this.environmentRotation.copy(e.environmentRotation),e.overrideMaterial!==null&&(this.overrideMaterial=e.overrideMaterial.clone()),this.matrixAutoUpdate=e.matrixAutoUpdate,this}toJSON(e){const t=super.toJSON(e);return this.fog!==null&&(t.object.fog=this.fog.toJSON()),this.backgroundBlurriness>0&&(t.object.backgroundBlurriness=this.backgroundBlurriness),this.backgroundIntensity!==1&&(t.object.backgroundIntensity=this.backgroundIntensity),t.object.backgroundRotation=this.backgroundRotation.toArray(),this.environmentIntensity!==1&&(t.object.environmentIntensity=this.environmentIntensity),t.object.environmentRotation=this.environmentRotation.toArray(),t}}class qc extends br{static get type(){return"PointsMaterial"}constructor(e){super(),this.isPointsMaterial=!0,this.color=new Ze(16777215),this.map=null,this.alphaMap=null,this.size=1,this.sizeAttenuation=!0,this.fog=!0,this.setValues(e)}copy(e){return super.copy(e),this.color.copy(e.color),this.map=e.map,this.alphaMap=e.alphaMap,this.size=e.size,this.sizeAttenuation=e.sizeAttenuation,this.fog=e.fog,this}}const Pl=new gt,ao=new Dc,Jr=new ya,Qr=new k;class Sx extends Bt{constructor(e=new Un,t=new qc){super(),this.isPoints=!0,this.type="Points",this.geometry=e,this.material=t,this.updateMorphTargets()}copy(e,t){return super.copy(e,t),this.material=Array.isArray(e.material)?e.material.slice():e.material,this.geometry=e.geometry,this}raycast(e,t){const i=this.geometry,r=this.matrixWorld,a=e.params.Points.threshold,o=i.drawRange;if(i.boundingSphere===null&&i.computeBoundingSphere(),Jr.copy(i.boundingSphere),Jr.applyMatrix4(r),Jr.radius+=a,e.ray.intersectsSphere(Jr)===!1)return;Pl.copy(r).invert(),ao.copy(e.ray).applyMatrix4(Pl);const s=a/((this.scale.x+this.scale.y+this.scale.z)/3),l=s*s,c=i.index,f=i.attributes.position;if(c!==null){const h=Math.max(0,o.start),p=Math.min(c.count,o.start+o.count);for(let g=h,M=p;g<M;g++){const m=c.getX(g);Qr.fromBufferAttribute(f,m),Dl(Qr,m,l,r,e,t,this)}}else{const h=Math.max(0,o.start),p=Math.min(f.count,o.start+o.count);for(let g=h,M=p;g<M;g++)Qr.fromBufferAttribute(f,g),Dl(Qr,g,l,r,e,t,this)}}updateMorphTargets(){const t=this.geometry.morphAttributes,i=Object.keys(t);if(i.length>0){const r=t[i[0]];if(r!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let a=0,o=r.length;a<o;a++){const s=r[a].name||String(a);this.morphTargetInfluences.push(0),this.morphTargetDictionary[s]=a}}}}}function Dl(n,e,t,i,r,a,o){const s=ao.distanceSqToPoint(n);if(s<t){const l=new k;ao.closestPointToPoint(n,l),l.applyMatrix4(i);const c=r.ray.origin.distanceTo(l);if(c<r.near||c>r.far)return;a.push({distance:c,distanceToRay:Math.sqrt(s),point:l,index:e,face:null,faceIndex:null,barycoord:null,object:o})}}typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("register",{detail:{revision:ho}}));typeof window<"u"&&(window.__THREE__?console.warn("WARNING: Multiple instances of Three.js being imported."):window.__THREE__=ho);class yx{constructor(){dt(this,"renderer",null);dt(this,"scene",null);dt(this,"camera",null);dt(this,"points",null);dt(this,"rafId",0);dt(this,"level",.08)}mount(e){try{const t=Math.max(320,e.clientWidth),i=Math.max(240,e.clientHeight);this.scene=new Mx,this.camera=new Zt(45,t/i,.1,100),this.camera.position.z=22,this.renderer=new xx({alpha:!0,antialias:!0}),this.renderer.setSize(t,i),this.renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2)),this.renderer.domElement.className="ra-canvas-three",e.appendChild(this.renderer.domElement);const r=180,a=new Float32Array(r*3);for(let c=0;c<r;c++)a[c*3]=(Math.random()-.5)*34,a[c*3+1]=(Math.random()-.5)*18,a[c*3+2]=(Math.random()-.5)*10;const o=new Un;o.setAttribute("position",new ln(a,3));const s=new qc({color:6189796,size:.16,transparent:!0,opacity:.28});this.points=new Sx(o,s),this.scene.add(this.points);const l=c=>{!this.renderer||!this.scene||!this.camera||!this.points||(this.points.rotation.y=c*4e-5*(1+this.level*2),this.points.rotation.x=Math.sin(c*2e-4)*.06,this.renderer.render(this.scene,this.camera),this.rafId=requestAnimationFrame(l))};this.rafId=requestAnimationFrame(l)}catch{}}setEnergy(e){this.level=Math.max(.02,Math.min(1,e))}dispose(){var e;this.rafId&&cancelAnimationFrame(this.rafId),(e=this.renderer)==null||e.dispose(),this.renderer=null}}function bx(n,e){const t=e.x-n.x,i=e.y-n.y;return Math.abs(i)>90&&Math.abs(i)>Math.abs(t)*.38?i>=0?{fromSide:"bottom",toSide:"top"}:{fromSide:"top",toSide:"bottom"}:t>=0?{fromSide:"right",toSide:"left"}:{fromSide:"left",toSide:"right"}}function Ll(n,e,t,i){const r=t[n]??{x:40,y:40},a=178,o=n==="anc_filter"?112:96,s=i==="pin-in-anc"?o*.72:o*.5;return e==="left"?{x:r.x,y:r.y+s}:e==="right"?{x:r.x+a,y:r.y+o*.5}:e==="top"?{x:r.x+a*.5,y:r.y}:{x:r.x+a*.5,y:r.y+o}}function Ex(n,e){const t=e[n.fromNode]??{x:0,y:0},i=e[n.toNode]??{x:200,y:0},{fromSide:r,toSide:a}=bx(t,i),o=Ll(n.fromNode,r,e),s=Ll(n.toNode,a,e,n.toPin),l=Math.hypot(s.x-o.x,s.y-o.y),c=Math.max(15,Math.min(120,l*.4)),u=(p,g)=>g==="right"?{x:p.x+c,y:p.y}:g==="left"?{x:p.x-c,y:p.y}:g==="bottom"?{x:p.x,y:p.y+c}:{x:p.x,y:p.y-c},f=u(o,r),h=u(s,a);return`M ${o.x} ${o.y} C ${f.x} ${f.y}, ${h.x} ${h.y}, ${s.x} ${s.y}`}function Tx(n,e){const t=new Set(n),i=new Map,r=new Map;for(const s of n)i.set(s,0),r.set(s,[]);for(const s of e)t.has(s.fromNode)&&t.has(s.toNode)&&(r.get(s.fromNode).push(s.toNode),i.set(s.toNode,(i.get(s.toNode)??0)+1));const a=n.filter(s=>(i.get(s)??0)===0),o=[];for(;a.length>0;){const s=a.shift();o.push(s);for(const l of r.get(s)??[]){const c=(i.get(l)??0)-1;i.set(l,c),c===0&&a.push(l)}}return o}const Ax=["id"],wx={class:"ra-node-card__actions"},Rx={key:0,class:"ra-node-fault-badge"},Cx=["id"],Px=["id","data-node"],Dx=["id"],Lx=kt({__name:"NodeCard",props:{meta:{},state:{},position:{},hidden:{type:Boolean},locked:{type:Boolean},monitored:{type:Boolean},faultStatus:{},telemetry:{}},emits:["open-modal","toggle-monitor","start-drag","pin-down","pin-up"],setup(n,{emit:e}){const t=n,i=e,r=bt(()=>t.meta.id.replace(/_/g,"-")),a=bt(()=>`stat-${r.value}-badge`),o=bt(()=>{var l;const s=t.state;switch(t.meta.id){case"input":return[{id:"stat-input-dev",k:"Device",v:String(s.dev??"Default").slice(0,14)},{id:"stat-input-trim",k:"Trim",v:`${Number(s.trim??0).toFixed(1)} dB`}];case"aec":return[{id:"stat-aec-mode",k:"Tail",v:`${s.tailMs??128} ms`},{id:"stat-aec-erle",k:"ERLE",v:`${Number(((l=t.telemetry)==null?void 0:l.erle_db)??0).toFixed(1)} dB`}];case"anc_input":return[{id:"stat-ancin-dev",k:"Ref",v:String(s.dev??"Rear").slice(0,12)},{id:"stat-ancin-delay",k:"Delay",v:`${s.delayComp??2.5} ms`}];case"anc_filter":return[{id:"stat-anc-depth",k:"Depth",v:`${s.depthDb??-18} dB`},{id:"stat-anc-match",k:"Strength",v:`${s.strength??85}%`}];case"gate":return[{id:"stat-gate-thresh",k:"Open",v:`${s.thresh??-48} dB`},{id:"stat-gate-rel",k:"Floor",v:`${s.floor??-40} dB`}];case"denoise":return[{id:"stat-denoise-model",k:"Engine",v:String(s.model??"RNNoise")},{id:"stat-denoise-limit",k:"Cap",v:`${s.limit??28} dB`}];case"hpf":return[{id:"stat-hpf-cutoff",k:"Cutoff",v:`${s.cutoff??85} Hz`},{id:"stat-hpf-slope",k:"Slope",v:String(s.slope??"18 dB/oct")}];case"comp":return[{id:"stat-comp-thresh",k:"Ratio",v:`${s.ratio??3.5}:1`},{id:"stat-comp-makeup",k:"Makeup",v:`${s.makeup??2.5} dB`}];case"eq":return[{id:"stat-eq-bands",k:"Bands",v:`${s.bandCount??10}`},{id:"stat-eq-curve",k:"Curve",v:String(s.curveType??"bezier")}];case"limiter":return[{id:"stat-lim-ceil",k:"Ceiling",v:`${s.ceiling??-1} dB`},{id:"stat-lim-rel",k:"Rel",v:`${s.release??35} ms`}];case"output":return[{id:"stat-out-gain",k:"Gain",v:`${Number(s.gain??0).toFixed(1)} dB`},{id:"stat-out-cap",k:"Cap",v:`${s.outputCap??0} dB`}]}});return(s,l)=>(ee(),re("div",{id:n.meta.domId,class:Qe(["ra-node-card",{"is-hidden":n.hidden,"is-bypassed":n.state.bypassed,"is-monitored":n.monitored,"is-faulted":n.faultStatus!=="ok","is-locked":n.locked}]),style:ua({left:`${n.position.x}px`,top:`${n.position.y}px`}),onMousedown:l[6]||(l[6]=c=>i("start-drag",n.meta.id,c)),onDblclick:l[7]||(l[7]=c=>i("open-modal",n.meta.id))},[n.meta.id!=="input"&&n.meta.id!=="anc_input"?(ee(),re("div",{key:0,class:"ra-node-pin is-in",title:"Main Input",onMouseup:l[0]||(l[0]=Ni(c=>i("pin-up",n.meta.id,n.meta.id==="anc_filter"?"pin-in-main":"pin-in"),["stop"]))},null,32)):Ve("",!0),n.meta.id==="anc_filter"?(ee(),re("div",{key:1,class:"ra-node-pin is-in-anc",title:"ANC Reference Input",onMouseup:l[1]||(l[1]=Ni(c=>i("pin-up",n.meta.id,"pin-in-anc"),["stop"]))},null,32)):Ve("",!0),n.meta.id!=="output"?(ee(),re("div",{key:2,class:"ra-node-pin is-out",title:"Output — drag to connect",onMousedown:l[2]||(l[2]=Ni(c=>i("pin-down",n.meta.id,"pin-out",c),["stop"]))},null,32)):Ve("",!0),S("div",{class:"ra-node-card__header",style:ua({borderTop:`2px solid ${n.meta.accentColor}`})},[S("span",{class:"ra-node-card__title",onClick:l[3]||(l[3]=Ni(c=>i("open-modal",n.meta.id),["stop"]))},ae(n.meta.title),1),S("div",wx,[n.faultStatus!=="ok"?(ee(),re("span",Rx,ae(n.faultStatus==="auto_bypass"?"AUTO-BYPASS":"FAULT"),1)):Ve("",!0),S("span",{id:a.value,class:"ra-text-dim"},ae(n.state.bypassed?"BYP":"ON"),9,Cx),S("button",{id:`mon-btn-${n.meta.id}`,type:"button",class:Qe(["ra-node-monitor-btn",{"is-active":n.monitored}]),"data-node":n.meta.id,title:"Audition up to this node",onClick:l[4]||(l[4]=Ni(c=>i("toggle-monitor",n.meta.id),["stop"]))}," 🎧 ",10,Px)])],4),S("div",{class:"ra-node-card__body",onClick:l[5]||(l[5]=c=>i("open-modal",n.meta.id))},[(ee(!0),re(ht,null,Pt(o.value,c=>(ee(),re("div",{key:c.id,class:"ra-node-card__row"},[S("span",null,ae(c.k),1),S("span",{id:c.id,class:"ra-node-card__stat"},ae(c.v),9,Dx)]))),128))])],46,Ax))}}),Ix={class:"ra-canvas-viewport"},Ux={id:"wires-svg",class:"ra-wires-svg"},Nx=["d","onClick"],Fx=["x1","y1","x2","y2"],Ox={id:"nodes-container"},Bx={id:"add-node-wrapper",class:"ra-add-node-bar"},kx={key:0,id:"node-dropup-menu",class:"ra-dropup-menu"},zx=["onClick"],Hx={key:0,class:"ra-text-dim"},Gx=kt({__name:"PipelineCanvas",props:{nodeStates:{},positions:{},activeNodes:{},edges:{},dspHealth:{},telemetry:{},auditionSelectedIds:{},isNodeLocked:{type:Function}},emits:["open-modal","toggle-monitor","add-node","connect-nodes","remove-edge","layout-changed"],setup(n,{emit:e}){const t=n,i=e,r=ke(null),a=ke(!1),o=ke(null),s=ke(null),l=new yx,c=bt(()=>uc.map(b=>dc[b])),u=bt(()=>c.value.filter(b=>!t.activeNodes.has(b.id))),f=bt(()=>t.edges.filter(b=>t.activeNodes.has(b.fromNode)&&t.activeNodes.has(b.toNode)));function h(b){return t.dspHealth?t.dspHealth.bypassed_nodes.includes(b)?"auto_bypass":t.dspHealth.faulted_nodes.includes(b)?"fault":"ok":"ok"}function p(b,T){var v;T.button!==0||(v=T.target)!=null&&v.closest("button, .ra-node-pin")||(o.value={id:b,startX:T.clientX,startY:T.clientY,origX:t.positions[b].x,origY:t.positions[b].y})}function g(b,T,v){var L;const D=(L=r.value)==null?void 0:L.getBoundingClientRect();if(!D)return;const w=v.clientX-D.left,R=v.clientY-D.top;s.value={id:b,startX:w,startY:R,curX:w,curY:R}}function M(b,T){s.value&&(s.value.id!==b&&i("connect-nodes",s.value.id,b,T),s.value=null)}function m(b){if(o.value){const T=b.clientX-o.value.startX,v=b.clientY-o.value.startY;t.positions[o.value.id]={x:Math.max(8,o.value.origX+T),y:Math.max(8,o.value.origY+v)}}if(s.value&&r.value){const T=r.value.getBoundingClientRect();s.value.curX=b.clientX-T.left,s.value.curY=b.clientY-T.top}}function d(){o.value&&(o.value=null,i("layout-changed")),s.value=null}return xa(()=>{r.value&&l.mount(r.value),window.addEventListener("mousemove",m),window.addEventListener("mouseup",d)}),uo(()=>{l.dispose(),window.removeEventListener("mousemove",m),window.removeEventListener("mouseup",d)}),(b,T)=>(ee(),re("main",Ix,[S("div",{id:"canvas-bg",ref_key:"canvasBgRef",ref:r,class:"ra-canvas-bg"},[(ee(),re("svg",Ux,[(ee(!0),re(ht,null,Pt(f.value,v=>(ee(),re("path",{key:v.id,class:Qe(["ra-wire-path",{"is-anc":v.isAnc}]),d:K(Ex)(v,n.positions),onClick:D=>i("remove-edge",v.id)},null,10,Nx))),128)),s.value?(ee(),re("line",{key:0,x1:s.value.startX,y1:s.value.startY,x2:s.value.curX,y2:s.value.curY,stroke:"#38bdf8","stroke-width":"2","stroke-dasharray":"4 4"},null,8,Fx)):Ve("",!0)])),S("div",Ox,[(ee(!0),re(ht,null,Pt(c.value,v=>(ee(),Fi(Lx,{key:v.id,meta:v,state:n.nodeStates[v.id],position:n.positions[v.id],hidden:!n.activeNodes.has(v.id),locked:n.isNodeLocked(v.id),monitored:n.auditionSelectedIds.includes(v.id),"fault-status":h(v.id),telemetry:n.telemetry[v.id],onOpenModal:T[0]||(T[0]=D=>i("open-modal",D)),onToggleMonitor:T[1]||(T[1]=D=>i("toggle-monitor",D)),onStartDrag:p,onPinDown:g,onPinUp:M},null,8,["meta","state","position","hidden","locked","monitored","fault-status","telemetry"]))),128))]),S("div",Bx,[S("button",{id:"btn-add-node",type:"button",class:"ra-btn ra-btn--primary",onClick:T[2]||(T[2]=v=>a.value=!a.value)}," + Add Node "),a.value?(ee(),re("div",kx,[(ee(!0),re(ht,null,Pt(u.value,v=>(ee(),re("button",{key:v.id,type:"button",class:"ra-dropup-item",onClick:D=>{i("add-node",v.id),a.value=!1}},[S("span",null,ae(v.title),1),T[3]||(T[3]=S("span",{class:"ra-text-dim"},"+",-1))],8,zx))),128)),u.value.length===0?(ee(),re("div",Hx,"All pipeline nodes active")):Ve("",!0)])):Ve("",!0)])],512)]))}}),Vx={class:"ra-ribbon"},Wx={class:"ra-ribbon__group"},$x={id:"ribbon-dim-badge",class:"ra-mono"},Xx={class:"ra-ribbon__group"},qx=kt({__name:"TopRibbon",props:{windowSize:{},hardwareTier:{},dimensionsLabel:{}},emits:["set-size","set-tier","reset-wiring"],setup(n,{emit:e}){const t=e;return(i,r)=>(ee(),re("div",Vx,[S("div",Wx,[r[7]||(r[7]=S("span",null,"Viewport:",-1)),S("button",{id:"btn-size-720",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.windowSize==="720"}]),onClick:r[0]||(r[0]=a=>t("set-size","720"))},"720p",2),S("button",{id:"btn-size-1200",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.windowSize==="1200"}]),onClick:r[1]||(r[1]=a=>t("set-size","1200"))},"1200p",2),S("button",{id:"btn-size-1600",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.windowSize==="1600"}]),onClick:r[2]||(r[2]=a=>t("set-size","1600"))},"1600p",2),S("span",$x,ae(n.dimensionsLabel),1)]),S("div",Xx,[r[8]||(r[8]=S("span",null,"Compute Tier:",-1)),S("button",{id:"btn-hw-budget",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.hardwareTier==="budget"}]),onClick:r[3]||(r[3]=a=>t("set-tier","budget"))},"CPU Lite",2),S("button",{id:"btn-hw-mid",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.hardwareTier==="mid"}]),onClick:r[4]||(r[4]=a=>t("set-tier","mid"))},"Balanced",2),S("button",{id:"btn-hw-high",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--primary":n.hardwareTier==="high"}]),onClick:r[5]||(r[5]=a=>t("set-tier","high"))},"GPU Studio",2),S("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:r[6]||(r[6]=a=>t("reset-wiring"))},"Reset Wiring")])]))}}),Yx={class:"ra-header"},jx={class:"ra-header__brand"},Kx={class:"ra-header__controls"},Zx={id:"live-monitor-label"},Jx={id:"live-record-label"},Qx={id:"btn-review-ab",href:"review.html",class:"ra-btn ra-btn--sm"},eM={id:"live-rec-count"},tM={id:"top-bar-preset-label"},nM={id:"top-bar-mode-label"},iM=kt({__name:"WorkstationHeader",props:{online:{type:Boolean},statusText:{},monitorActive:{type:Boolean},recordingActive:{type:Boolean},recordingElapsedSec:{},recordingCount:{},environment:{},dspHealth:{},audition:{},globalState:{}},emits:["toggle-monitor","toggle-record","reset-audition","open-global"],setup(n,{emit:e}){const t=n,i=e,r=bt(()=>t.dspHealth?t.dspHealth.bypassed_nodes.length>0||t.dspHealth.total_failures>0?"danger":t.dspHealth.degraded?"warn":"ok":"neutral"),a=bt(()=>t.dspHealth?t.dspHealth.bypassed_nodes.length>0||t.dspHealth.total_failures>0?"DSP Faults":t.dspHealth.degraded?"DSP Degraded":"DSP Healthy":"DSP Status"),o=bt(()=>{var l;return((l=da[t.globalState.activeOverarching])==null?void 0:l.label)??t.globalState.activeOverarching}),s=bt(()=>t.audition.selected_node_ids.length===1&&t.audition.selected_node_ids[0]==="output"?"Audition: Master Out":`Audition: ${t.audition.selected_node_ids.join(" + ")}`);return(l,c)=>(ee(),re("header",Yx,[S("div",jx,[c[4]||(c[4]=S("span",{class:"ra-header__logo-dot"},null,-1)),c[5]||(c[5]=S("span",null,"ResonantAudio",-1)),_t(K(Ra),{"pill-id":"live-telemetry-pill","dot-id":"live-backend-dot","label-id":"live-telemetry-text",label:n.statusText,tone:n.online?"ok":"warn"},null,8,["label","tone"]),_t(K(Ra),{"pill-id":"dsp-health-pill","dot-id":"dsp-health-dot","label-id":"dsp-health-label",label:a.value,tone:r.value},null,8,["label","tone"]),n.environment.implemented_only?(ee(),Fi(K(Ra),{key:0,"pill-id":"top-bar-env-pill","label-id":"top-bar-env-label",label:n.environment.label,tone:"accent"},null,8,["label"])):Ve("",!0)]),S("div",Kx,[S("button",{id:"btn-live-monitor",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--success":n.monitorActive}]),onClick:c[0]||(c[0]=u=>i("toggle-monitor"))},[S("span",Zx,ae(n.monitorActive?"Stop Monitor":"Live Monitor"),1)],2),S("button",{id:"btn-live-record",type:"button",class:Qe(["ra-btn ra-btn--sm",{"ra-btn--danger":n.recordingActive}]),onClick:c[1]||(c[1]=u=>i("toggle-record"))},[S("span",Jx,ae(n.recordingActive?`Stop (${n.recordingElapsedSec}s)`:"Record A/B"),1)],2),S("a",Qx,[c[6]||(c[6]=Ct(" Review A/B (",-1)),S("span",eM,ae(n.recordingCount),1),c[7]||(c[7]=Ct(") ",-1))]),S("button",{id:"audition-status",type:"button",class:"ra-pill is-accent",onClick:c[2]||(c[2]=u=>i("reset-audition"))},ae(s.value),1),S("button",{id:"top-bar-mode-btn",type:"button",class:"ra-btn ra-btn--sm ra-btn--primary",onClick:c[3]||(c[3]=u=>i("open-global"))},[S("span",tM,ae(o.value),1),S("span",nM,"· "+ae(n.globalState.appMode==="adv"?"Adv":"Basic"),1)])])]))}});var Yc=typeof global=="object"&&global&&global.Object===Object&&global,rM=typeof self=="object"&&self&&self.Object===Object&&self,cn=Yc||rM||Function("return this")(),qi=cn.Symbol,jc=Object.prototype,aM=jc.hasOwnProperty,sM=jc.toString,cr=qi?qi.toStringTag:void 0;function oM(n){var e=aM.call(n,cr),t=n[cr];try{n[cr]=void 0;var i=!0}catch{}var r=sM.call(n);return i&&(e?n[cr]=t:delete n[cr]),r}var lM=Object.prototype,cM=lM.toString;function uM(n){return cM.call(n)}var dM="[object Null]",hM="[object Undefined]",Il=qi?qi.toStringTag:void 0;function Ji(n){return n==null?n===void 0?hM:dM:Il&&Il in Object(n)?oM(n):uM(n)}function Qi(n){return n!=null&&typeof n=="object"}var fM="[object Symbol]";function pM(n){return typeof n=="symbol"||Qi(n)&&Ji(n)==fM}var Mo=Array.isArray,mM=/\s/;function gM(n){for(var e=n.length;e--&&mM.test(n.charAt(e)););return e}var vM=/^\s+/;function _M(n){return n&&n.slice(0,gM(n)+1).replace(vM,"")}function pi(n){var e=typeof n;return n!=null&&(e=="object"||e=="function")}var Ul=NaN,xM=/^[-+]0x[0-9a-f]+$/i,MM=/^0b[01]+$/i,SM=/^0o[0-7]+$/i,yM=parseInt;function Nl(n){if(typeof n=="number")return n;if(pM(n))return Ul;if(pi(n)){var e=typeof n.valueOf=="function"?n.valueOf():n;n=pi(e)?e+"":e}if(typeof n!="string")return n===0?n:+n;n=_M(n);var t=MM.test(n);return t||SM.test(n)?yM(n.slice(2),t?2:8):xM.test(n)?Ul:+n}var bM="[object AsyncFunction]",EM="[object Function]",TM="[object GeneratorFunction]",AM="[object Proxy]";function Kc(n){if(!pi(n))return!1;var e=Ji(n);return e==EM||e==TM||e==bM||e==AM}var as=cn["__core-js_shared__"],Fl=(function(){var n=/[^.]+$/.exec(as&&as.keys&&as.keys.IE_PROTO||"");return n?"Symbol(src)_1."+n:""})();function wM(n){return!!Fl&&Fl in n}var RM=Function.prototype,CM=RM.toString;function vi(n){if(n!=null){try{return CM.call(n)}catch{}try{return n+""}catch{}}return""}var PM=/[\\^$.*+?()[\]{}|]/g,DM=/^\[object .+?Constructor\]$/,LM=Function.prototype,IM=Object.prototype,UM=LM.toString,NM=IM.hasOwnProperty,FM=RegExp("^"+UM.call(NM).replace(PM,"\\$&").replace(/hasOwnProperty|(function).*?(?=\\\()| for .+?(?=\\\])/g,"$1.*?")+"$");function OM(n){if(!pi(n)||wM(n))return!1;var e=Kc(n)?FM:DM;return e.test(vi(n))}function BM(n,e){return n==null?void 0:n[e]}function _i(n,e){var t=BM(n,e);return OM(t)?t:void 0}var so=_i(cn,"WeakMap"),Ol=Object.create,kM=(function(){function n(){}return function(e){if(!pi(e))return{};if(Ol)return Ol(e);n.prototype=e;var t=new n;return n.prototype=void 0,t}})(),Bl=(function(){try{var n=_i(Object,"defineProperty");return n({},"",{}),n}catch{}})();function zM(n,e){for(var t=-1,i=n==null?0:n.length;++t<i&&e(n[t],t,n)!==!1;);return n}var HM=9007199254740991,GM=/^(?:0|[1-9]\d*)$/;function VM(n,e){var t=typeof n;return e=e??HM,!!e&&(t=="number"||t!="symbol"&&GM.test(n))&&n>-1&&n%1==0&&n<e}function WM(n,e,t){e=="__proto__"&&Bl?Bl(n,e,{configurable:!0,enumerable:!0,value:t,writable:!0}):n[e]=t}function Zc(n,e){return n===e||n!==n&&e!==e}var $M=Object.prototype,XM=$M.hasOwnProperty;function qM(n,e,t){var i=n[e];(!(XM.call(n,e)&&Zc(i,t))||t===void 0&&!(e in n))&&WM(n,e,t)}var YM=9007199254740991;function Jc(n){return typeof n=="number"&&n>-1&&n%1==0&&n<=YM}function jM(n){return n!=null&&Jc(n.length)&&!Kc(n)}var KM=Object.prototype;function Qc(n){var e=n&&n.constructor,t=typeof e=="function"&&e.prototype||KM;return n===t}function ZM(n,e){for(var t=-1,i=Array(n);++t<n;)i[t]=e(t);return i}var JM="[object Arguments]";function kl(n){return Qi(n)&&Ji(n)==JM}var eu=Object.prototype,QM=eu.hasOwnProperty,eS=eu.propertyIsEnumerable,tS=kl((function(){return arguments})())?kl:function(n){return Qi(n)&&QM.call(n,"callee")&&!eS.call(n,"callee")};function nS(){return!1}var tu=typeof Wt=="object"&&Wt&&!Wt.nodeType&&Wt,zl=tu&&typeof $t=="object"&&$t&&!$t.nodeType&&$t,iS=zl&&zl.exports===tu,Hl=iS?cn.Buffer:void 0,rS=Hl?Hl.isBuffer:void 0,nu=rS||nS,aS="[object Arguments]",sS="[object Array]",oS="[object Boolean]",lS="[object Date]",cS="[object Error]",uS="[object Function]",dS="[object Map]",hS="[object Number]",fS="[object Object]",pS="[object RegExp]",mS="[object Set]",gS="[object String]",vS="[object WeakMap]",_S="[object ArrayBuffer]",xS="[object DataView]",MS="[object Float32Array]",SS="[object Float64Array]",yS="[object Int8Array]",bS="[object Int16Array]",ES="[object Int32Array]",TS="[object Uint8Array]",AS="[object Uint8ClampedArray]",wS="[object Uint16Array]",RS="[object Uint32Array]",ct={};ct[MS]=ct[SS]=ct[yS]=ct[bS]=ct[ES]=ct[TS]=ct[AS]=ct[wS]=ct[RS]=!0;ct[aS]=ct[sS]=ct[_S]=ct[oS]=ct[xS]=ct[lS]=ct[cS]=ct[uS]=ct[dS]=ct[hS]=ct[fS]=ct[pS]=ct[mS]=ct[gS]=ct[vS]=!1;function CS(n){return Qi(n)&&Jc(n.length)&&!!ct[Ji(n)]}function So(n){return function(e){return n(e)}}var iu=typeof Wt=="object"&&Wt&&!Wt.nodeType&&Wt,pr=iu&&typeof $t=="object"&&$t&&!$t.nodeType&&$t,PS=pr&&pr.exports===iu,ss=PS&&Yc.process,Yi=(function(){try{var n=pr&&pr.require&&pr.require("util").types;return n||ss&&ss.binding&&ss.binding("util")}catch{}})(),Gl=Yi&&Yi.isTypedArray,DS=Gl?So(Gl):CS,LS=Object.prototype,IS=LS.hasOwnProperty;function US(n,e){var t=Mo(n),i=!t&&tS(n),r=!t&&!i&&nu(n),a=!t&&!i&&!r&&DS(n),o=t||i||r||a,s=o?ZM(n.length,String):[],l=s.length;for(var c in n)IS.call(n,c)&&!(o&&(c=="length"||r&&(c=="offset"||c=="parent")||a&&(c=="buffer"||c=="byteLength"||c=="byteOffset")||VM(c,l)))&&s.push(c);return s}function ru(n,e){return function(t){return n(e(t))}}var NS=ru(Object.keys,Object),FS=Object.prototype,OS=FS.hasOwnProperty;function BS(n){if(!Qc(n))return NS(n);var e=[];for(var t in Object(n))OS.call(n,t)&&t!="constructor"&&e.push(t);return e}function kS(n){return jM(n)?US(n):BS(n)}var vr=_i(Object,"create");function zS(){this.__data__=vr?vr(null):{},this.size=0}function HS(n){var e=this.has(n)&&delete this.__data__[n];return this.size-=e?1:0,e}var GS="__lodash_hash_undefined__",VS=Object.prototype,WS=VS.hasOwnProperty;function $S(n){var e=this.__data__;if(vr){var t=e[n];return t===GS?void 0:t}return WS.call(e,n)?e[n]:void 0}var XS=Object.prototype,qS=XS.hasOwnProperty;function YS(n){var e=this.__data__;return vr?e[n]!==void 0:qS.call(e,n)}var jS="__lodash_hash_undefined__";function KS(n,e){var t=this.__data__;return this.size+=this.has(n)?0:1,t[n]=vr&&e===void 0?jS:e,this}function mi(n){var e=-1,t=n==null?0:n.length;for(this.clear();++e<t;){var i=n[e];this.set(i[0],i[1])}}mi.prototype.clear=zS;mi.prototype.delete=HS;mi.prototype.get=$S;mi.prototype.has=YS;mi.prototype.set=KS;function ZS(){this.__data__=[],this.size=0}function Ta(n,e){for(var t=n.length;t--;)if(Zc(n[t][0],e))return t;return-1}var JS=Array.prototype,QS=JS.splice;function ey(n){var e=this.__data__,t=Ta(e,n);if(t<0)return!1;var i=e.length-1;return t==i?e.pop():QS.call(e,t,1),--this.size,!0}function ty(n){var e=this.__data__,t=Ta(e,n);return t<0?void 0:e[t][1]}function ny(n){return Ta(this.__data__,n)>-1}function iy(n,e){var t=this.__data__,i=Ta(t,n);return i<0?(++this.size,t.push([n,e])):t[i][1]=e,this}function Nn(n){var e=-1,t=n==null?0:n.length;for(this.clear();++e<t;){var i=n[e];this.set(i[0],i[1])}}Nn.prototype.clear=ZS;Nn.prototype.delete=ey;Nn.prototype.get=ty;Nn.prototype.has=ny;Nn.prototype.set=iy;var _r=_i(cn,"Map");function ry(){this.size=0,this.__data__={hash:new mi,map:new(_r||Nn),string:new mi}}function ay(n){var e=typeof n;return e=="string"||e=="number"||e=="symbol"||e=="boolean"?n!=="__proto__":n===null}function Aa(n,e){var t=n.__data__;return ay(e)?t[typeof e=="string"?"string":"hash"]:t.map}function sy(n){var e=Aa(this,n).delete(n);return this.size-=e?1:0,e}function oy(n){return Aa(this,n).get(n)}function ly(n){return Aa(this,n).has(n)}function cy(n,e){var t=Aa(this,n),i=t.size;return t.set(n,e),this.size+=t.size==i?0:1,this}function er(n){var e=-1,t=n==null?0:n.length;for(this.clear();++e<t;){var i=n[e];this.set(i[0],i[1])}}er.prototype.clear=ry;er.prototype.delete=sy;er.prototype.get=oy;er.prototype.has=ly;er.prototype.set=cy;function uy(n,e){for(var t=-1,i=e.length,r=n.length;++t<i;)n[r+t]=e[t];return n}var dy=ru(Object.getPrototypeOf,Object);function hy(){this.__data__=new Nn,this.size=0}function fy(n){var e=this.__data__,t=e.delete(n);return this.size=e.size,t}function py(n){return this.__data__.get(n)}function my(n){return this.__data__.has(n)}var gy=200;function vy(n,e){var t=this.__data__;if(t instanceof Nn){var i=t.__data__;if(!_r||i.length<gy-1)return i.push([n,e]),this.size=++t.size,this;t=this.__data__=new er(i)}return t.set(n,e),this.size=t.size,this}function tr(n){var e=this.__data__=new Nn(n);this.size=e.size}tr.prototype.clear=hy;tr.prototype.delete=fy;tr.prototype.get=py;tr.prototype.has=my;tr.prototype.set=vy;var au=typeof Wt=="object"&&Wt&&!Wt.nodeType&&Wt,Vl=au&&typeof $t=="object"&&$t&&!$t.nodeType&&$t,_y=Vl&&Vl.exports===au,Wl=_y?cn.Buffer:void 0;Wl&&Wl.allocUnsafe;function xy(n,e){return n.slice()}function My(n,e){for(var t=-1,i=n==null?0:n.length,r=0,a=[];++t<i;){var o=n[t];e(o,t,n)&&(a[r++]=o)}return a}function Sy(){return[]}var yy=Object.prototype,by=yy.propertyIsEnumerable,$l=Object.getOwnPropertySymbols,Ey=$l?function(n){return n==null?[]:(n=Object(n),My($l(n),function(e){return by.call(n,e)}))}:Sy;function Ty(n,e,t){var i=e(n);return Mo(n)?i:uy(i,t(n))}function Ay(n){return Ty(n,kS,Ey)}var oo=_i(cn,"DataView"),lo=_i(cn,"Promise"),co=_i(cn,"Set"),Xl="[object Map]",wy="[object Object]",ql="[object Promise]",Yl="[object Set]",jl="[object WeakMap]",Kl="[object DataView]",Ry=vi(oo),Cy=vi(_r),Py=vi(lo),Dy=vi(co),Ly=vi(so),An=Ji;(oo&&An(new oo(new ArrayBuffer(1)))!=Kl||_r&&An(new _r)!=Xl||lo&&An(lo.resolve())!=ql||co&&An(new co)!=Yl||so&&An(new so)!=jl)&&(An=function(n){var e=Ji(n),t=e==wy?n.constructor:void 0,i=t?vi(t):"";if(i)switch(i){case Ry:return Kl;case Cy:return Xl;case Py:return ql;case Dy:return Yl;case Ly:return jl}return e});var Iy=Object.prototype,Uy=Iy.hasOwnProperty;function Ny(n){var e=n.length,t=new n.constructor(e);return e&&typeof n[0]=="string"&&Uy.call(n,"index")&&(t.index=n.index,t.input=n.input),t}var Zl=cn.Uint8Array;function yo(n){var e=new n.constructor(n.byteLength);return new Zl(e).set(new Zl(n)),e}function Fy(n,e){var t=yo(n.buffer);return new n.constructor(t,n.byteOffset,n.byteLength)}var Oy=/\w*$/;function By(n){var e=new n.constructor(n.source,Oy.exec(n));return e.lastIndex=n.lastIndex,e}var Jl=qi?qi.prototype:void 0,Ql=Jl?Jl.valueOf:void 0;function ky(n){return Ql?Object(Ql.call(n)):{}}function zy(n,e){var t=yo(n.buffer);return new n.constructor(t,n.byteOffset,n.length)}var Hy="[object Boolean]",Gy="[object Date]",Vy="[object Map]",Wy="[object Number]",$y="[object RegExp]",Xy="[object Set]",qy="[object String]",Yy="[object Symbol]",jy="[object ArrayBuffer]",Ky="[object DataView]",Zy="[object Float32Array]",Jy="[object Float64Array]",Qy="[object Int8Array]",eb="[object Int16Array]",tb="[object Int32Array]",nb="[object Uint8Array]",ib="[object Uint8ClampedArray]",rb="[object Uint16Array]",ab="[object Uint32Array]";function sb(n,e,t){var i=n.constructor;switch(e){case jy:return yo(n);case Hy:case Gy:return new i(+n);case Ky:return Fy(n);case Zy:case Jy:case Qy:case eb:case tb:case nb:case ib:case rb:case ab:return zy(n);case Vy:return new i;case Wy:case qy:return new i(n);case $y:return By(n);case Xy:return new i;case Yy:return ky(n)}}function ob(n){return typeof n.constructor=="function"&&!Qc(n)?kM(dy(n)):{}}var lb="[object Map]";function cb(n){return Qi(n)&&An(n)==lb}var ec=Yi&&Yi.isMap,ub=ec?So(ec):cb,db="[object Set]";function hb(n){return Qi(n)&&An(n)==db}var tc=Yi&&Yi.isSet,fb=tc?So(tc):hb,su="[object Arguments]",pb="[object Array]",mb="[object Boolean]",gb="[object Date]",vb="[object Error]",ou="[object Function]",_b="[object GeneratorFunction]",xb="[object Map]",Mb="[object Number]",lu="[object Object]",Sb="[object RegExp]",yb="[object Set]",bb="[object String]",Eb="[object Symbol]",Tb="[object WeakMap]",Ab="[object ArrayBuffer]",wb="[object DataView]",Rb="[object Float32Array]",Cb="[object Float64Array]",Pb="[object Int8Array]",Db="[object Int16Array]",Lb="[object Int32Array]",Ib="[object Uint8Array]",Ub="[object Uint8ClampedArray]",Nb="[object Uint16Array]",Fb="[object Uint32Array]",rt={};rt[su]=rt[pb]=rt[Ab]=rt[wb]=rt[mb]=rt[gb]=rt[Rb]=rt[Cb]=rt[Pb]=rt[Db]=rt[Lb]=rt[xb]=rt[Mb]=rt[lu]=rt[Sb]=rt[yb]=rt[bb]=rt[Eb]=rt[Ib]=rt[Ub]=rt[Nb]=rt[Fb]=!0;rt[vb]=rt[ou]=rt[Tb]=!1;function la(n,e,t,i,r,a){var o;if(o!==void 0)return o;if(!pi(n))return n;var s=Mo(n);if(s)o=Ny(n);else{var l=An(n),c=l==ou||l==_b;if(nu(n))return xy(n);if(l==lu||l==su||c&&!r)o=c?{}:ob(n);else{if(!rt[l])return r?n:{};o=sb(n,l)}}a||(a=new tr);var u=a.get(n);if(u)return u;a.set(n,o),fb(n)?n.forEach(function(p){o.add(la(p,e,t,p,n,a))}):ub(n)&&n.forEach(function(p,g){o.set(g,la(p,e,t,g,n,a))});var f=Ay,h=s?void 0:f(n);return zM(h||n,function(p,g){h&&(g=p,p=n[g]),qM(o,g,la(p,e,t,g,n,a))}),o}var Ob=1,Bb=4;function ca(n){return la(n,Ob|Bb)}var os=function(){return cn.Date.now()},kb="Expected a function",zb=Math.max,Hb=Math.min;function Gb(n,e,t){var i,r,a,o,s,l,c=0,u=!1,f=!1,h=!0;if(typeof n!="function")throw new TypeError(kb);e=Nl(e)||0,pi(t)&&(u=!!t.leading,f="maxWait"in t,a=f?zb(Nl(t.maxWait)||0,e):a,h="trailing"in t?!!t.trailing:h);function p(w){var R=i,L=r;return i=r=void 0,c=w,o=n.apply(L,R),o}function g(w){return c=w,s=setTimeout(d,e),u?p(w):o}function M(w){var R=w-l,L=w-c,E=e-R;return f?Hb(E,a-L):E}function m(w){var R=w-l,L=w-c;return l===void 0||R>=e||R<0||f&&L>=a}function d(){var w=os();if(m(w))return b(w);s=setTimeout(d,M(w))}function b(w){return s=void 0,h&&i?p(w):(i=r=void 0,o)}function T(){s!==void 0&&clearTimeout(s),c=0,i=l=r=s=void 0}function v(){return s===void 0?o:b(os())}function D(){var w=os(),R=m(w);if(i=arguments,r=this,l=w,R){if(s===void 0)return g(l);if(f)return clearTimeout(s),s=setTimeout(d,e),p(l)}return s===void 0&&(s=setTimeout(d,e)),o}return D.cancel=T,D.flush=v,D}class Vb{constructor(e=null){dt(this,"audioCtx",null);dt(this,"sourceNode",null);dt(this,"playing",!1);dt(this,"onStateChange",null);this.onStateChange=e}isPlaying(){return this.playing}async playBurst(){var s;await this.stop();const e=window.AudioContext||window.webkitAudioContext;(!this.audioCtx||this.audioCtx.state==="closed")&&(this.audioCtx=new e),this.audioCtx.state==="suspended"&&await this.audioCtx.resume();const t=this.audioCtx.sampleRate,i=Math.floor(t*1.6),r=this.audioCtx.createBuffer(1,i,t),a=r.getChannelData(0);for(let l=0;l<i;l++){const c=l/t,u=Math.sin(Math.PI*Math.min(1,c/.08))*(c>1.45?(1.6-c)/.15:1),f=220+2180*(c/1.6),h=(Math.random()*2-1)*.15;a[l]=u*(.35*Math.sin(2*Math.PI*f*c)+h)}const o=this.audioCtx.createBufferSource();o.buffer=r,o.connect(this.audioCtx.destination),this.playing=!0,(s=this.onStateChange)==null||s.call(this,!0),o.onended=()=>{var l;this.playing=!1,this.sourceNode=null,(l=this.onStateChange)==null||l.call(this,!1)},this.sourceNode=o,o.start()}async stop(){var e;if(this.sourceNode){try{this.sourceNode.stop()}catch{}this.sourceNode.disconnect(),this.sourceNode=null}this.playing=!1,(e=this.onStateChange)==null||e.call(this,!1)}}const jt=class jt{constructor(){dt(this,"audioCtx",null);dt(this,"gainNode",null);dt(this,"workletNode",null);dt(this,"workletBlobUrl",null);dt(this,"abortController",null);dt(this,"active",!1);dt(this,"streamSampleRate",jt.SAMPLE_RATE)}isPlaying(){return this.active}async prepareAudioContext(e=jt.SAMPLE_RATE){const t=Number.isFinite(e)&&e>=8e3?e:48e3;if(!this.audioCtx||this.audioCtx.state==="closed"){const i=window.AudioContext||window.webkitAudioContext;try{this.audioCtx=new i({sampleRate:t,latencyHint:"interactive"})}catch{this.audioCtx=new i}this.gainNode=this.audioCtx.createGain(),this.gainNode.gain.value=1,this.gainNode.connect(this.audioCtx.destination),this.workletNode=null}if(this.audioCtx.state==="suspended"&&await this.audioCtx.resume(),!this.workletNode&&this.audioCtx.audioWorklet){if(!this.workletBlobUrl){const i=new Blob([jt.WORKLET_CODE],{type:"application/javascript"});this.workletBlobUrl=URL.createObjectURL(i)}await this.audioCtx.audioWorklet.addModule(this.workletBlobUrl),this.workletNode=new AudioWorkletNode(this.audioCtx,jt.WORKLET_NAME,{numberOfInputs:0,numberOfOutputs:1,outputChannelCount:[1],processorOptions:{streamSampleRate:this.streamSampleRate}}),this.gainNode&&this.workletNode.connect(this.gainNode)}}async start(e=jt.STREAM_URL,t=null){await this.stop(),await this.prepareAudioContext(),this.active=!0,this.abortController=new AbortController;const i=this.abortController.signal;this.consumeStream(e,i,t)}async consumeStream(e,t,i){var r,a;try{const o=await fetch(e,{signal:t,cache:"no-store"});if(!o.ok||!o.body){this.active=!1,i&&i("http_error");return}const s=Number(o.headers.get("X-Audio-Sample-Rate"));Number.isFinite(s)&&s>=8e3&&(this.streamSampleRate=s,(r=this.workletNode)==null||r.port.postMessage({type:"rate",sampleRate:s}));const l=o.body.getReader();let c=new Uint8Array(0);for(;this.active&&!t.aborted;){const{done:u,value:f}=await l.read();if(u)break;if(!f||f.byteLength===0)continue;const h=new Uint8Array(c.byteLength+f.byteLength);h.set(c,0),h.set(f,c.byteLength);const p=h.byteLength-h.byteLength%4;if(c=h.slice(p),p>0){const g=new Float32Array(h.buffer,0,p/4);(a=this.workletNode)==null||a.port.postMessage(new Float32Array(g))}}}catch{!t.aborted&&i&&i("stream_aborted")}finally{this.active=!1}}async stop(){var e;this.active=!1,this.abortController&&(this.abortController.abort(),this.abortController=null),(e=this.workletNode)==null||e.port.postMessage({type:"reset"})}};dt(jt,"SAMPLE_RATE",48e3),dt(jt,"BYTES_PER_SAMPLE",4),dt(jt,"WORKLET_NAME","monitor-ring-processor"),dt(jt,"STREAM_URL","/api/audio/monitor/stream"),dt(jt,"WORKLET_CODE",`
class MonitorRingProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    this.cap = 16384;
    this.mask = this.cap - 1;
    this.ring = new Float32Array(this.cap);
    this.writePos = 0;
    this.readPos = 0;
    this.primed = false;
    this.primeSamples = 768;
    this.maxQueued = 3072;
    this.targetQueued = 1024;
    this.lastOut = 0.0;
    this.srcRate = (options && options.processorOptions && options.processorOptions.streamSampleRate) || sampleRate;
    this.fracPhase = 0.0;
    this.port.onmessage = (ev) => {
      const msg = ev.data;
      if (!msg) return;
      if (msg.type === 'rate' && Number.isFinite(msg.sampleRate)) {
        this.srcRate = msg.sampleRate;
        return;
      }
      if (msg.type === 'reset') {
        this.ring.fill(0);
        this.writePos = 0;
        this.readPos = 0;
        this.primed = false;
        this.lastOut = 0.0;
        this.fracPhase = 0.0;
        return;
      }
      const chunk = msg instanceof Float32Array ? msg : (msg.samples instanceof Float32Array ? msg.samples : null);
      if (!chunk || chunk.length === 0) return;
      const queued = this.writePos - this.readPos;
      if (queued + chunk.length >= this.cap) {
        this.readPos = this.writePos - Math.min(this.targetQueued, queued);
      }
      for (let i = 0; i < chunk.length; i++) {
        this.ring[this.writePos & this.mask] = chunk[i];
        this.writePos++;
      }
      if (!this.primed && (this.writePos - this.readPos) >= this.primeSamples) {
        this.primed = true;
      }
      if ((this.writePos - this.readPos) > this.maxQueued) {
        this.readPos = this.writePos - this.targetQueued;
      }
    };
  }
  process(_inputs, outputs) {
    const out = outputs[0] && outputs[0][0];
    if (!out) return true;
    const avail = this.writePos - this.readPos;
    if (!this.primed || avail < 2) {
      if (this.primed && avail < 2) {
        this.primed = false;
        this.readPos = this.writePos;
      }
      for (let i = 0; i < out.length; i++) {
        this.lastOut *= 0.92;
        out[i] = this.lastOut;
      }
      return true;
    }
    const ratio = this.srcRate / sampleRate;
    if (Math.abs(ratio - 1.0) < 1e-4) {
      for (let i = 0; i < out.length; i++) {
        if (this.readPos < this.writePos) {
          const s = this.ring[this.readPos & this.mask];
          this.readPos++;
          this.lastOut = s;
          out[i] = s;
        } else {
          this.primed = false;
          this.lastOut *= 0.92;
          out[i] = this.lastOut;
        }
      }
      return true;
    }
    for (let i = 0; i < out.length; i++) {
      const idx0 = this.readPos + Math.floor(this.fracPhase);
      if (idx0 + 1 < this.writePos) {
        const alpha = this.fracPhase - Math.floor(this.fracPhase);
        const s0 = this.ring[idx0 & this.mask];
        const s1 = this.ring[(idx0 + 1) & this.mask];
        const s = s0 + (s1 - s0) * alpha;
        this.lastOut = s;
        out[i] = s;
        this.fracPhase += ratio;
        if (this.fracPhase >= 1.0) {
          const adv = Math.floor(this.fracPhase);
          this.readPos += adv;
          this.fracPhase -= adv;
        }
      } else {
        this.primed = false;
        this.readPos = this.writePos;
        this.fracPhase = 0.0;
        this.lastOut *= 0.92;
        out[i] = this.lastOut;
      }
    }
    return true;
  }
}
registerProcessor('monitor-ring-processor', MonitorRingProcessor);
`);let ma=jt;const Ut=gi(Nu()),xt=gi(Fu()),ga=gi(hc()),Yn=gi(new Set(["input","aec","gate","denoise","hpf","comp","eq","limiter","output"])),mr=ke(fc()),wt=ke(!1),ea=ke("Connecting..."),ur=ke(!1),dr=ke(!1),ls=ke(0),cs=ke(0),nc=ke(null),ic=ke(!0),cu=ke(!1),va=gi({mode:"full_workstation",label:"Full Workstation",implemented_only:!1,implemented_nodes:[],locked_nodes:[]}),Vt=gi({mode:"output",selected_node_ids:["output"]}),us=ke(null),rc=ke({}),ac=ke([]),sc=ke([]),oc=ke([]),bn=ke(null),En=ke(null),ds=ke(null),Wb=ke(!1),lc=ke(null),uu=ke(Iu),si=gi({visible:!1,message:"",variant:"info",linkHref:"",linkLabel:""}),hs=new ma,ta=new Vb(n=>{cu.value=n});let fs=null,ps=null,Ui=null,ms=null;function dn(n,e="info",t=3400,i="",r=""){si.message=n,si.variant=e,si.linkHref=i,si.linkLabel=r,si.visible=!0,ms!==null&&window.clearTimeout(ms),ms=window.setTimeout(()=>{si.visible=!1},t)}function _a(n){return!!(va.implemented_only&&va.locked_nodes.includes(n))}function $b(n){return(n.startsWith("node-")?n.slice(5):n).replace(/-/g,"_")}function Xb(){const n=Array.from(Yn).filter(t=>!_a(t)),e=Tx(n,mr.value);return e.length>0?e:Uu.filter(t=>Yn.has(t)&&!_a(t))}function qb(){return Vt.selected_node_ids.length===1&&Vt.selected_node_ids[0]==="output"?Xb():Vt.selected_node_ids.filter(n=>Yn.has(n))}function gs(n){const e=n.schema_version;typeof e=="number"&&e>0&&(uu.value=e);const t=n.global??{};(t.app_mode==="basic"||t.app_mode==="adv")&&(xt.appMode=t.app_mode),typeof t.active_overarching=="string"&&t.active_overarching&&(xt.activeOverarching=t.active_overarching),(t.hardware_tier==="budget"||t.hardware_tier==="mid"||t.hardware_tier==="high")&&(xt.hardwareTier=t.hardware_tier),(typeof t.buffer_size=="number"||typeof t.buffer_size=="string")&&(xt.buffer=String(t.buffer_size)),typeof t.input_device_name=="string"&&t.input_device_name&&(xt.mic=t.input_device_name),typeof t.input_device_index=="number"&&(xt.inputDeviceIndex=t.input_device_index),typeof t.monitor_device_name=="string"&&t.monitor_device_name&&(xt.phones=t.monitor_device_name);const i=n.nodes??{};for(const[o,s]of Object.entries(i)){const l=o;!Ut[l]||!s||(s.params&&typeof s.params=="object"&&Object.assign(Ut[l],ca(s.params)),Ut[l].mode=s.mode==="adv"?"adv":"basic",Ut[l].bypassed=!!s.bypassed,Ut[l]._activePreset=typeof s.active_preset=="string"?s.active_preset:null)}const r=n.graph??{};if(Array.isArray(r.active_nodes)&&r.active_nodes.length>0){Yn.clear();for(const o of r.active_nodes)Yn.add(o)}Array.isArray(r.edges)&&(mr.value=r.edges.map((o,s)=>({id:`hydrated_${s+1}`,fromNode:o.source_id,fromPin:"pin-out",toNode:o.target_id,toPin:o.target_port==="anc"?"pin-in-anc":"pin-in",isAnc:o.target_port==="anc"||o.source_id==="anc_input"})));const a=n.layout??{};if(a.node_positions)for(const[o,s]of Object.entries(a.node_positions)){const l=$b(o);ga[l]&&typeof(s==null?void 0:s.x)=="number"&&typeof(s==null?void 0:s.y)=="number"&&(ga[l]={x:s.x,y:s.y})}}function Yb(){const n=Gb(async(v,D)=>{if(!wt.value)return;const w={};for(const[R,L]of Object.entries(D))R!=="mode"&&R!=="bypassed"&&R!=="_activePreset"&&(w[R]=L);try{await lt.updateNodeParams(v,{params:w,bypassed:!!D.bypassed,mode:D.mode??xt.appMode,active_preset:D._activePreset??null})}catch{}},50);async function e(){var v;if(window.location.protocol==="file:"){ea.value="Offline Mockup";return}try{if(!(await lt.getHealth()).success)throw new Error("unhealthy");wt.value=!0,ea.value="Backend Connected";const[w,R,L]=await Promise.all([lt.getDevices(),lt.getState(),lt.listRecordings()]);ac.value=w.inputs??[],sc.value=w.playback??w.outputs??[],oc.value=w.loopback??[],R.environment&&Object.assign(va,R.environment),R.settings&&gs(R.settings),R.audition&&Object.assign(Vt,R.audition),ur.value=!!R.monitor_active,dr.value=!!R.recording_active,R.dsp_health&&(us.value=R.dsp_health),ls.value=L.count??((v=L.recordings)==null?void 0:v.length)??0,fs=window.setInterval(async()=>{try{const E=await lt.getTelemetrySnapshot();E.nodes&&typeof E.nodes=="object"&&(rc.value=E.nodes)}catch{}},160),ps=window.setInterval(async()=>{try{const E=await lt.getState();E.dsp_health&&(us.value=E.dsp_health)}catch{}},5e3)}catch{wt.value=!1,ea.value="Offline Mode"}}function t(){fs!==null&&window.clearInterval(fs),ps!==null&&window.clearInterval(ps),Ui!==null&&window.clearInterval(Ui),hs.stop(),ta.stop()}function i(v){if(_a(v)){dn(`${v.toUpperCase()} is locked in active environment`,"info");return}bn.value=v,ds.value=ca(Ut[v]),En.value=ca(Ut[v])}async function r(){if(!bn.value||!En.value)return;const v=bn.value;Object.assign(Ut[v],ca(En.value)),await n(v,Ut[v]),bn.value=null,En.value=null}async function a(){bn.value&&ds.value&&await n(bn.value,ds.value),bn.value=null,En.value=null}async function o(){const v=!ur.value;v?await hs.start(ma.STREAM_URL,()=>{ur.value=!1}):await hs.stop(),ur.value=v,wt.value&&await lt.setMonitor(v)}async function s(){var v;if(!wt.value){dn("Backend offline — recording requires Python engine","error");return}if(!dr.value)(await lt.startRecording(Vt.selected_node_ids)).success&&(dr.value=!0,cs.value=0,Ui=window.setInterval(()=>{cs.value+=1},1e3));else{Ui!==null&&window.clearInterval(Ui),Ui=null;const D=await lt.stopRecording();dr.value=!1;const w=await lt.listRecordings();ls.value=w.count??((v=w.recordings)==null?void 0:v.length)??0;const R=D.recording_id??"";nc.value=R||null,dn("Take saved — ready for A/B review","success",4500,"review.html","Open A/B Review")}}async function l(v){const D=new Set(Vt.selected_node_ids);D.has("output")&&D.size===1&&D.clear(),D.has(v)?D.delete(v):D.add(v);const w=D.size===0?["output"]:Array.from(D);ic.value&&w[0]!=="output"&&Yn.has("aec")&&!w.includes("aec")&&w.unshift("aec"),Vt.selected_node_ids=w,Vt.mode=w.length===1&&w[0]==="output"?"output":"multi_subchain",wt.value&&await lt.setAudition(Vt.selected_node_ids,Vt.mode)}async function c(){Vt.selected_node_ids=["output"],Vt.mode="output",wt.value&&await lt.setAudition(["output"],"output")}async function u(){if(!wt.value){dn("Room floor calibration requires live backend","error");return}dn("Measuring room noise floor (1.5s)... Stay quiet!","info",2200);const v=await lt.calibrateGateRoomFloor(1500);v.success&&typeof v.thresh=="number"?(Ut.gate.thresh=v.thresh,typeof v.close_thresh=="number"&&(Ut.gate.closeThresh=v.close_thresh),En.value&&bn.value==="gate"&&(En.value.thresh=v.thresh,typeof v.close_thresh=="number"&&(En.value.closeThresh=v.close_thresh)),dn(`Gate calibrated to ${v.thresh} dB`,"success")):dn(v.message??"Gate calibration failed","error")}async function f(){ta.isPlaying()?await ta.stop():await ta.playBurst()}async function h(v,D=!0){wt.value&&await lt.setLoopback({device_id:v,enabled:D})}async function p(){wt.value&&await lt.updateGraphEdges(lt.mapEdgesToPayload(mr.value))}async function g(v){const D=da[v];D!=null&&D.apply&&D.apply(Ut),xt.activeOverarching=v,wt.value&&await M()}async function M(){if(!wt.value)return!1;const v={};for(const[R,L]of Object.entries(Ut)){const E={};for(const[y,C]of Object.entries(L))y!=="mode"&&y!=="bypassed"&&y!=="_activePreset"&&(E[y]=C);v[R]={enabled:!L.bypassed,bypassed:!!L.bypassed,mode:L.mode??xt.appMode,active_preset:L._activePreset??null,params:E}}const D={schema_version:uu.value,global:{app_mode:xt.appMode,active_overarching:xt.activeOverarching,hardware_tier:xt.hardwareTier,input_device_name:xt.mic,input_device_index:xt.inputDeviceIndex,monitor_device_name:xt.phones,buffer_size:parseInt(xt.buffer,10)},nodes:v,graph:{active_nodes:Array.from(Yn),edges:lt.mapEdgesToPayload(mr.value)},layout:{node_positions:Object.fromEntries(Object.entries(ga).map(([R,L])=>[`node-${R.replace(/_/g,"-")}`,L]))}},w=await lt.putSettings(D);return w.success&&dn("Settings saved","success",2200),!!w.success}async function m(){if(!wt.value)return;const v=await lt.resetSettings();v.success&&v.settings&&(gs(v.settings),dn("Settings reset to defaults","success"))}async function d(){const v=await lt.exportSettings(),D=new Blob([JSON.stringify(v.settings??v,null,2)],{type:"application/json"}),w=document.createElement("a");w.href=URL.createObjectURL(D),w.download="resonant_audio_settings.json",w.click(),URL.revokeObjectURL(w.href)}async function b(v){const D=JSON.parse(await v.text()),w=await lt.importSettings(D.settings??D);w.success&&w.settings?(gs(w.settings),lc.value={summary:w.message??"Settings imported",notes:[],groups:[]}):dn(w.message??"Import rejected","error")}function T(v){xt.hardwareTier=v,wt.value&&lt.updateGlobal({hardware_tier:v})}return{nodeStates:Ut,globalState:xt,nodePositions:ga,activeNodes:Yn,graphEdges:mr,ALL_CANVAS_NODES:uc,online:wt,statusText:ea,monitorActive:ur,recordingActive:dr,recordingCount:ls,recordingElapsedSec:cs,latestRecordingId:nc,keepAecOnMonitor:ic,echoBurstPlaying:cu,environment:va,audition:Vt,dspHealth:us,telemetry:rc,inputDevices:ac,playbackOutputs:sc,loopbackDevices:oc,activeNodeModal:bn,tempNodeState:En,globalModalOpen:Wb,importReport:lc,toastState:si,initWorkstation:e,disposeWorkstation:t,openNodeModal:i,applyNodeModal:r,cancelNodeModal:a,scheduleNodePreview:n,toggleMonitor:o,toggleRecord:s,toggleNodeMonitor:l,resetAuditionToMaster:c,calibrateGateRoomFloor:u,toggleAecEchoTestBurst:f,syncLoopbackDevice:h,syncEdges:p,applyOverarchingPreset:g,syncFullSettingsSnapshot:M,resetAllUserSettings:m,exportUserSettings:d,importUserSettingsFile:b,setHardwareTier:T,isNodeLocked:_a,getAppliedMonitorNodes:qb}}const jb={class:"ra-app-root ra-workstation"},Kb=kt({__name:"AppWorkstation",setup(n){const e=Yb(),t=ke("1200"),i=ke("1280 × 760");function r(f){t.value=f,i.value=f==="720"?"1024 × 640":f==="1600"?"1600 × 920":"1280 × 760"}function a(f){e.activeNodes.add(f),e.syncFullSettingsSnapshot()}function o(f,h,p){e.graphEdges.value.some(M=>M.fromNode===f&&M.toNode===h&&M.toPin===p)||(e.graphEdges.value.push({id:`edge_${Date.now()}`,fromNode:f,fromPin:"pin-out",toNode:h,toPin:p,isAnc:p==="pin-in-anc"||f==="anc_input"}),e.syncEdges())}function s(f){e.graphEdges.value=e.graphEdges.value.filter(h=>h.id!==f),e.syncEdges()}function l(){Object.assign(e.nodePositions,hc()),e.graphEdges.value=fc(),e.syncEdges(),c()}async function c(){if(!e.online.value)return;const f=Object.fromEntries(Object.entries(e.nodePositions).map(([h,p])=>[`node-${h.replace(/_/g,"-")}`,p]));await lt.updateLayout({node_positions:f})}function u(f){e.globalState.mic=f;const h=e.inputDevices.value.find(p=>p.name===f);e.globalState.inputDeviceIndex=h?h.index:null,e.online.value&&h&&lt.updateGlobal({input_device_index:h.index,input_device_name:f})}return xa(()=>{e.initWorkstation()}),uo(()=>{e.disposeWorkstation()}),(f,h)=>(ee(),re("div",jb,[_t(qx,{"window-size":t.value,"hardware-tier":K(e).globalState.hardwareTier,"dimensions-label":i.value,onSetSize:r,onSetTier:K(e).setHardwareTier,onResetWiring:l},null,8,["window-size","hardware-tier","dimensions-label","onSetTier"]),_t(iM,{online:K(e).online.value,"status-text":K(e).statusText.value,"monitor-active":K(e).monitorActive.value,"recording-active":K(e).recordingActive.value,"recording-elapsed-sec":K(e).recordingElapsedSec.value,"recording-count":K(e).recordingCount.value,environment:K(e).environment,"dsp-health":K(e).dspHealth.value,audition:K(e).audition,"global-state":K(e).globalState,onToggleMonitor:K(e).toggleMonitor,onToggleRecord:K(e).toggleRecord,onResetAudition:K(e).resetAuditionToMaster,onOpenGlobal:h[0]||(h[0]=p=>K(e).globalModalOpen.value=!0)},null,8,["online","status-text","monitor-active","recording-active","recording-elapsed-sec","recording-count","environment","dsp-health","audition","global-state","onToggleMonitor","onToggleRecord","onResetAudition"]),_t(Gx,{"node-states":K(e).nodeStates,positions:K(e).nodePositions,"active-nodes":K(e).activeNodes,edges:K(e).graphEdges.value,"dsp-health":K(e).dspHealth.value,telemetry:K(e).telemetry.value,"audition-selected-ids":K(e).audition.selected_node_ids,"is-node-locked":K(e).isNodeLocked,onOpenModal:K(e).openNodeModal,onToggleMonitor:K(e).toggleNodeMonitor,onAddNode:a,onConnectNodes:o,onRemoveEdge:s,onLayoutChanged:c},null,8,["node-states","positions","active-nodes","edges","dsp-health","telemetry","audition-selected-ids","is-node-locked","onOpenModal","onToggleMonitor"]),_t(gp,{"node-id":K(e).activeNodeModal.value,"temp-state":K(e).tempNodeState.value,"global-mode":K(e).globalState.appMode,"hardware-tier":K(e).globalState.hardwareTier,"input-devices":K(e).inputDevices.value,"playback-outputs":K(e).playbackOutputs.value,"loopback-devices":K(e).loopbackDevices.value,"echo-burst-playing":K(e).echoBurstPlaying.value,"recording-active":K(e).recordingActive.value,"keep-aec-on-monitor":K(e).keepAecOnMonitor.value,telemetry:K(e).activeNodeModal.value?K(e).telemetry.value[K(e).activeNodeModal.value]:void 0,onClose:K(e).cancelNodeModal,onApply:K(e).applyNodeModal,onParamChange:h[1]||(h[1]=p=>K(e).activeNodeModal.value&&K(e).tempNodeState.value&&K(e).scheduleNodePreview(K(e).activeNodeModal.value,K(e).tempNodeState.value)),onInputMicChange:u,onToggleEchoBurst:K(e).toggleAecEchoTestBurst,onSyncLoopback:K(e).syncLoopbackDevice,onToggleKeepAec:h[2]||(h[2]=p=>K(e).keepAecOnMonitor.value=p),onCalibrateGate:K(e).calibrateGateRoomFloor,onToggleRecord:K(e).toggleRecord},null,8,["node-id","temp-state","global-mode","hardware-tier","input-devices","playback-outputs","loopback-devices","echo-burst-playing","recording-active","keep-aec-on-monitor","telemetry","onClose","onApply","onToggleEchoBurst","onSyncLoopback","onCalibrateGate","onToggleRecord"]),_t(ud,{open:K(e).globalModalOpen.value,"global-state":K(e).globalState,"input-devices":K(e).inputDevices.value,"playback-outputs":K(e).playbackOutputs.value,online:K(e).online.value,"import-report":K(e).importReport.value,onClose:h[3]||(h[3]=p=>K(e).globalModalOpen.value=!1),onApplyPreset:K(e).applyOverarchingPreset,onSaveSnapshot:K(e).syncFullSettingsSnapshot,onResetAll:K(e).resetAllUserSettings,onExportSettings:K(e).exportUserSettings,onImportFile:K(e).importUserSettingsFile,onCloseReport:h[4]||(h[4]=p=>K(e).importReport.value=null)},null,8,["open","global-state","input-devices","playback-outputs","online","import-report","onApplyPreset","onSaveSnapshot","onResetAll","onExportSettings","onImportFile"]),_t(K(Lu),{visible:K(e).toastState.visible,message:K(e).toastState.message,variant:K(e).toastState.variant,"link-href":K(e).toastState.linkHref,"link-label":K(e).toastState.linkLabel},null,8,["visible","message","variant","link-href","link-label"])]))}});_u(Kb).mount("#ra-workstation-root")});export default Zb();
