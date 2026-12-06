var fg=(t,e)=>()=>(e||t((e={exports:{}}).exports,e),e.exports);var GP=fg((ai,li)=>{(function(){const e=document.createElement("link").relList;if(e&&e.supports&&e.supports("modulepreload"))return;for(const r of document.querySelectorAll('link[rel="modulepreload"]'))i(r);new MutationObserver(r=>{for(const s of r)if(s.type==="childList")for(const o of s.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&i(o)}).observe(document,{childList:!0,subtree:!0});function n(r){const s={};return r.integrity&&(s.integrity=r.integrity),r.referrerPolicy&&(s.referrerPolicy=r.referrerPolicy),r.crossOrigin==="use-credentials"?s.credentials="include":r.crossOrigin==="anonymous"?s.credentials="omit":s.credentials="same-origin",s}function i(r){if(r.ep)return;r.ep=!0;const s=n(r);fetch(r.href,s)}})();/**
* @vue/shared v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/function Yc(t){const e=Object.create(null);for(const n of t.split(","))e[n]=1;return n=>n in e}const ut={},sr=[],Fn=()=>{},Mh=()=>!1,ga=t=>t.charCodeAt(0)===111&&t.charCodeAt(1)===110&&(t.charCodeAt(2)>122||t.charCodeAt(2)<97),_a=t=>t.startsWith("onUpdate:"),Pt=Object.assign,Kc=(t,e)=>{const n=t.indexOf(e);n>-1&&t.splice(n,1)},dg=Object.prototype.hasOwnProperty,Qe=(t,e)=>dg.call(t,e),Ve=Array.isArray,Ii=t=>rs(t)==="[object Map]",hr=t=>rs(t)==="[object Set]",$u=t=>rs(t)==="[object Date]",Xe=t=>typeof t=="function",yt=t=>typeof t=="string",Hn=t=>typeof t=="symbol",ct=t=>t!==null&&typeof t=="object",Eh=t=>(ct(t)||Xe(t))&&Xe(t.then)&&Xe(t.catch),bh=Object.prototype.toString,rs=t=>bh.call(t),hg=t=>rs(t).slice(8,-1),Th=t=>rs(t)==="[object Object]",Zc=t=>yt(t)&&t!=="NaN"&&t[0]!=="-"&&""+parseInt(t,10)===t,Ls=Yc(",key,ref,ref_for,ref_key,onVnodeBeforeMount,onVnodeMounted,onVnodeBeforeUpdate,onVnodeUpdated,onVnodeBeforeUnmount,onVnodeUnmounted"),pg=1e4,va=t=>{let e=Object.create(null),n=0;return(i=>{const r=e[i];return r!==void 0?r:(++n>pg&&(e=Object.create(null),n=1),e[i]=t(i))})},mg=/-\w/g,Mn=va(t=>t.replace(mg,e=>e.slice(1).toUpperCase())),gg=/\B([A-Z])/g,yr=va(t=>t.replace(gg,"-$1").toLowerCase()),Ah=va(t=>t.charAt(0).toUpperCase()+t.slice(1)),Ha=va(t=>t?`on${Ah(t)}`:""),In=(t,e)=>!Object.is(t,e),Vo=(t,...e)=>{for(let n=0;n<t.length;n++)t[n](...e)},wh=(t,e,n,i=!1)=>{Object.defineProperty(t,e,{configurable:!0,enumerable:!1,writable:i,value:n})},Qs=t=>{const e=parseFloat(t);return isNaN(e)?t:e};let qu;const xa=()=>qu||(qu=typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:typeof global<"u"?global:{});function ss(t){if(Ve(t)){const e={};for(let n=0;n<t.length;n++){const i=t[n],r=yt(i)?Sg(i):ss(i);if(r)for(const s in r)e[s]=r[s]}return e}else if(yt(t)||ct(t))return t}const _g=/;(?![^(]*\))/g,vg=/:([^]+)/,xg=/"(?:[^"\\]|\\[^])*"|'(?:[^'\\]|\\[^])*'|\\[^]|\/\*[^]*?\*\//g;function Sg(t){const e={};return t.replace(xg,n=>n.startsWith("/*")?"":n).split(_g).forEach(n=>{if(n){const i=n.split(vg);i.length>1&&(e[i[0].trim()]=i[1].trim())}}),e}function fn(t){let e="";if(yt(t))e=t;else if(Ve(t))for(let n=0;n<t.length;n++){const i=fn(t[n]);i&&(e+=i+" ")}else if(ct(t))for(const n in t)t[n]&&(e+=n+" ");return e.trim()}const yg="itemscope,allowfullscreen,disablepictureinpicture,disableremoteplayback,formnovalidate,ismap,nomodule,novalidate,playsinline,readonly",Mg=Yc(yg);function Rh(t){return!!t||t===""}function Eg(t,e,n){if(t.length!==e.length)return!1;let i=!0;for(let r=0;i&&r<t.length;r++)i=Fi(t[r],e[r],n);return i}function ju(t,e,n){if(t.size!==e.size)return!1;const i=Array.from(e),r=new Uint8Array(i.length);for(const s of t){let o=-1;for(let a=0;a<i.length;a++)if(!r[a]&&Fi(s,i[a],n)){o=a;break}if(o<0)return!1;r[o]=1}return!0}function bg(t,e,n){let i=Ii(t),r=Ii(e);if(i||r||(i=hr(t),r=hr(e),i||r))return i&&r?ju(t,e,n):!1;const s=Object.keys(t).length,o=Object.keys(e).length;if(s!==o)return!1;for(const a in t){const l=Qe(t,a),c=Qe(e,a);if(l&&!c||!l&&c||!Fi(t[a],e[a],n))return!1}return Ku(t)===Ku(e)}function Yu(t,e,n,i){n||(n=[new Map,new Map]);const[r,s]=n;if(r.has(t)||s.has(e))return r.get(t)===e&&s.get(e)===t;r.set(t,e),s.set(e,t);const o=i(t,e,n);return r.delete(t),s.delete(e),o}function Fi(t,e,n){if(t===e)return!0;let i=$u(t),r=$u(e);return i||r?i&&r?t.getTime()===e.getTime():!1:(i=Hn(t),r=Hn(e),i||r?t===e:(i=Ve(t),r=Ve(e),i||r?i&&r?Yu(t,e,n,Eg):!1:(i=ct(t),r=ct(e),i||r?!i||!r?!1:Yu(t,e,n,bg):String(t)===String(e))))}function Tg(t,e){return t.findIndex(n=>Fi(n,e))}function Ku(t){return Object.getPrototypeOf(t)===null&&t[Symbol.toPrimitive]==null&&typeof t.toString!="function"&&typeof t.valueOf!="function"?rs(t):String(t)}const Ch=t=>!!(t&&t.__v_isRef===!0),Ie=t=>yt(t)?t:t==null?"":Ve(t)||ct(t)&&(t.toString===bh||!Xe(t.toString))?Ch(t)?Ie(t.value):JSON.stringify(t,Ph,2):String(t),Ph=(t,e)=>Ch(e)?Ph(t,e.value):Ii(e)?{[`Map(${e.size})`]:[...e.entries()].reduce((n,[i,r],s)=>(n[ka(i,s)+" =>"]=r,n),{})}:hr(e)?{[`Set(${e.size})`]:[...e.values()].map(n=>ka(n))}:Hn(e)?ka(e):ct(e)&&!Ve(e)&&!Th(e)?String(e):e,ka=(t,e="")=>{var n;return Hn(t)?`Symbol(${(n=t.description)!=null?n:e})`:t};/**
* @vue/reactivity v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/let Tt;class Dh{constructor(e=!1){this.detached=e,this._active=!0,this._on=0,this.effects=[],this.cleanups=[],this._isPaused=!1,this._warnOnRun=!0,this.__v_skip=!0,!e&&Tt&&(Tt.active?(this.parent=Tt,this.index=(Tt.scopes||(Tt.scopes=[])).push(this)-1):(this._active=!1,this._warnOnRun=!1))}get active(){return this._active}pause(){if(this._active){this._isPaused=!0;let e,n;if(this.scopes){const i=this.scopes.slice();for(e=0,n=i.length;e<n;e++)i[e].pause()}for(e=0,n=this.effects.length;e<n;e++)this.effects[e].pause()}}resume(){if(this._active&&this._isPaused){this._isPaused=!1;let e,n;if(this.scopes){const r=this.scopes.slice();for(e=0,n=r.length;e<n;e++)r[e].resume()}const i=this.effects.slice();for(e=0,n=i.length;e<n;e++)i[e].resume()}}run(e){if(this._active){const n=Tt;try{return Tt=this,e()}finally{Tt=n}}}on(){++this._on===1&&(this.prevScope=Tt,Tt=this)}off(){if(this._on>0&&--this._on===0){if(Tt===this)Tt=this.prevScope;else{let e=Tt;for(;e;){if(e.prevScope===this){e.prevScope=this.prevScope;break}e=e.prevScope}}this.prevScope=void 0}}stop(e){if(this._active){this._active=!1;let n,i;for(n=0,i=this.effects.length;n<i;n++)this.effects[n].stop();for(this.effects.length=0,n=0,i=this.cleanups.length;n<i;n++)this.cleanups[n]();if(this.cleanups.length=0,this.scopes){const r=this.scopes.slice();for(n=0,i=r.length;n<i;n++)r[n].stop(!0);this.scopes.length=0}if(!this.detached&&this.parent&&!e){const r=this.parent.scopes.pop();r&&r!==this&&(this.parent.scopes[this.index]=r,r.index=this.index)}this.parent=void 0}}}function Lh(){return Tt}function Ag(t,e=!1){Tt&&(Tt.active?Tt.cleanups.push(t):t())}let pt;const Va=new WeakSet;class Uh{constructor(e){this.fn=e,this.deps=void 0,this.depsTail=void 0,this.flags=5,this.next=void 0,this.cleanup=void 0,this.scheduler=void 0,Tt&&(Tt.active?Tt.effects.push(this):this.flags&=-2)}pause(){this.flags|=64}resume(){this.flags&64&&(this.flags&=-65,Va.has(this)&&(Va.delete(this),this.trigger()))}notify(){this.flags&2&&!(this.flags&32)||this.flags&8||Oh(this)}run(){if(!(this.flags&1))return this.fn();this.flags|=2,Zu(this),Nh(this);const e=pt,n=En;pt=this,En=!0;try{return this.fn()}finally{Fh(this),pt=e,En=n,this.flags&=-3}}stop(){if(this.flags&1){for(let e=this.deps;e;e=e.nextDep)eu(e);this.deps=this.depsTail=void 0,Zu(this),this.onStop&&this.onStop(),this.flags&=-2}}trigger(){this.flags&64?Va.add(this):this.scheduler?this.scheduler():this.runIfDirty()}runIfDirty(){kl(this)&&this.run()}get dirty(){return kl(this)}}let Ih=0,Us,Is;function Oh(t,e=!1){if(t.flags|=8,e){t.next=Is,Is=t;return}t.next=Us,Us=t}function Jc(){Ih++}function Qc(){if(--Ih>0)return;if(Is){let e=Is;for(Is=void 0;e;){const n=e.next;e.next=void 0,e.flags&=-9,e=n}}let t;for(;Us;){let e=Us;for(Us=void 0;e;){const n=e.next;if(e.next=void 0,e.flags&=-9,e.flags&1)try{e.trigger()}catch(i){t||(t=i)}e=n}}if(t)throw t}function Nh(t){for(let e=t.deps;e;e=e.nextDep)e.version=-1,e.prevActiveLink=e.dep.activeLink,e.dep.activeLink=e}function Fh(t){let e,n=t.depsTail,i=n;for(;i;){const r=i.prevDep;i.version===-1?(i===n&&(n=r),eu(i),wg(i)):e=i,i.dep.activeLink=i.prevActiveLink,i.prevActiveLink=void 0,i=r}t.deps=e,t.depsTail=n}function kl(t){for(let e=t.deps;e;e=e.nextDep)if(e.dep.version!==e.version||e.dep.computed&&(Bh(e.dep.computed)||e.dep.version!==e.version))return!0;return!!t._dirty}function Bh(t){if(t.flags&4&&!(t.flags&16)||(t.flags&=-17,t.globalVersion===ks)||(t.globalVersion=ks,!t.isSSR&&t.flags&128&&(!t.deps&&!t._dirty||!kl(t))))return;t.flags|=2;const e=t.dep,n=pt,i=En;pt=t,En=!0;try{Nh(t);const r=t.fn(t._value);(e.version===0||In(r,t._value))&&(t.flags|=128,t._value=r,e.version++)}catch(r){throw e.version++,r}finally{pt=n,En=i,Fh(t),t.flags&=-3}}function eu(t,e=!1){const{dep:n,prevSub:i,nextSub:r}=t;if(i&&(i.nextSub=r,t.prevSub=void 0),r&&(r.prevSub=i,t.nextSub=void 0),n.subs===t&&(n.subs=i,!i&&n.computed)){n.computed.flags&=-5;for(let s=n.computed.deps;s;s=s.nextDep)eu(s,!0)}!e&&!--n.sc&&n.map&&n.map.delete(n.key)}function wg(t){const{prevDep:e,nextDep:n}=t;e&&(e.nextDep=n,t.prevDep=void 0),n&&(n.prevDep=e,t.nextDep=void 0)}let En=!0;const zh=[];function kn(){zh.push(En),En=!1}function Vn(){const t=zh.pop();En=t===void 0?!0:t}function Zu(t){const{cleanup:e}=t;if(t.cleanup=void 0,e){const n=pt;pt=void 0;try{e()}finally{pt=n}}}let ks=0;class Rg{constructor(e,n){this.sub=e,this.dep=n,this.version=n.version,this.nextDep=this.prevDep=this.nextSub=this.prevSub=this.prevActiveLink=void 0}}class tu{constructor(e){this.computed=e,this.version=0,this.activeLink=void 0,this.subs=void 0,this.map=void 0,this.key=void 0,this.sc=0,this.__v_skip=!0}track(e){if(!pt||!En||pt===this.computed)return;let n=this.activeLink;if(n===void 0||n.sub!==pt)n=this.activeLink=new Rg(pt,this),pt.deps?(n.prevDep=pt.depsTail,pt.depsTail.nextDep=n,pt.depsTail=n):pt.deps=pt.depsTail=n,Hh(n);else if(n.version===-1&&(n.version=this.version,n.nextDep)){const i=n.nextDep;i.prevDep=n.prevDep,n.prevDep&&(n.prevDep.nextDep=i),n.prevDep=pt.depsTail,n.nextDep=void 0,pt.depsTail.nextDep=n,pt.depsTail=n,pt.deps===n&&(pt.deps=i)}return n}trigger(e){this.version++,ks++,this.notify(e)}notify(e){Jc();try{for(let n=this.subs;n;n=n.prevSub)n.sub.notify()&&n.sub.dep.notify()}finally{Qc()}}}function Hh(t){if(t.dep.sc++,t.sub.flags&4){const e=t.dep.computed;if(e&&!t.dep.subs){e.flags|=20;for(let i=e.deps;i;i=i.nextDep)Hh(i)}const n=t.dep.subs;n!==t&&(t.prevSub=n,n&&(n.nextSub=t)),t.dep.subs=t}}const Vl=new WeakMap,ur=Symbol(""),Gl=Symbol(""),Yr=Symbol("");function Ot(t,e,n){if(En&&pt){let i=Vl.get(t);i||Vl.set(t,i=new Map);let r=i.get(n);r||(i.set(n,r=new tu),r.map=i,r.key=n),r.track()}}function ni(t,e,n,i,r,s){const o=Vl.get(t);if(!o){ks++;return}const a=l=>{l&&l.trigger()};if(Jc(),e==="clear")o.forEach(a);else{const l=Ve(t),c=l&&Zc(n);if(l&&n==="length"){const u=Number(i);o.forEach((f,h)=>{(h==="length"||h===Yr||!Hn(h)&&h>=u)&&a(f)})}else switch((n!==void 0||o.has(void 0))&&a(o.get(n)),c&&a(o.get(Yr)),e){case"add":l?c&&a(o.get("length")):(a(o.get(ur)),Ii(t)&&a(o.get(Gl)));break;case"delete":l||(a(o.get(ur)),Ii(t)&&a(o.get(Gl)));break;case"set":Ii(t)&&a(o.get(ur));break}}Qc()}function br(t){const e=nt(t);return e===t||(Ot(e,"iterate",Yr),rn(t))?e:Tn(t)?ci(t)?e.map(n=>Bi(on(n))):e.map(Bi):e.map(on)}function Sa(t){return Ot(t=nt(t),"iterate",Yr),t}const Cg=t=>Bi(on(t));function ei(t){return Tn(t)?ci(t)?Cg:Bi:on}const Pg={__proto__:null,[Symbol.iterator](){return Ga(this,Symbol.iterator,ei(this))},concat(...t){return br(this).concat(...t.map(e=>Ve(e)?br(e):e))},entries(){const t=ei(this);return Ga(this,"entries",e=>(e[1]=t(e[1]),e))},every(t,e){return $n(this,"every",t,e,void 0,arguments)},filter(t,e){return $n(this,"filter",t,e,n=>n.map(ei(this)),arguments)},find(t,e){return $n(this,"find",t,e,n=>ei(this)(n),arguments)},findIndex(t,e){return $n(this,"findIndex",t,e,void 0,arguments)},findLast(t,e){return $n(this,"findLast",t,e,n=>ei(this)(n),arguments)},findLastIndex(t,e){return $n(this,"findLastIndex",t,e,void 0,arguments)},forEach(t,e){return $n(this,"forEach",t,e,void 0,arguments)},includes(...t){return Wa(this,"includes",t)},indexOf(...t){return Wa(this,"indexOf",t)},join(t){return br(this).join(t)},lastIndexOf(...t){return Wa(this,"lastIndexOf",t)},map(t,e){return $n(this,"map",t,e,void 0,arguments)},pop(){return gs(this,"pop")},push(...t){return gs(this,"push",t)},reduce(t,...e){return Qu(this,"reduce",t,e)},reduceRight(t,...e){return Qu(this,"reduceRight",t,e)},shift(){return gs(this,"shift")},some(t,e){return $n(this,"some",t,e,void 0,arguments)},splice(...t){return gs(this,"splice",t)},toReversed(){return br(this).toReversed()},toSorted(t){return br(this).toSorted(t)},toSpliced(...t){return br(this).toSpliced(...t)},unshift(...t){return gs(this,"unshift",t)},values(){return Ga(this,"values",ei(this))}};function Ga(t,e,n){const i=Sa(t),r=i[e],s=r.call(i);if(i!==t&&!rn(t)){if(s[Symbol.toStringTag]==="Array Iterator"){const o=Object.create(Object.getPrototypeOf(s));return o.next=()=>Ju(s.next(),n),r!==kh[e]&&Object.defineProperties(o,{return:{get(){const a=s.return;return typeof a=="function"?a.bind(s):a}},throw:{get(){const a=s.throw;return typeof a=="function"?a.bind(s):a}}}),o}s._next=s.next,s.next=()=>Ju(s._next(),n)}return s}function Ju(t,e){return t.done||(t.value=e(t.value)),t}const kh=Array.prototype;function $n(t,e,n,i,r,s){const o=Sa(t),a=o!==t&&!rn(t),l=o[e];if(l!==kh[e]){const f=l.apply(t,s);return a?on(f):f}let c=n;if(o!==t)if(a){const f=ei(t);c=function(h,m){return n.call(this,f(h),m,t)}}else n.length>2&&(c=function(f,h){return n.call(this,f,h,t)});const u=l.call(o,c,i);return a&&r?r(u):u}function Qu(t,e,n,i){const r=Sa(t),s=r!==t&&!rn(t);let o=n,a=!1;if(r!==t)if(s){const c=ei(t);a=i.length===0,o=function(u,f,h){return a&&(a=!1,u=c(u)),n.call(this,u,c(f),h,t)}}else n.length>3&&(o=function(c,u,f){return n.call(this,c,u,f,t)});const l=r[e](o,...i);return a?ei(t)(l):l}function Wa(t,e,n){const i=nt(t);Ot(i,"iterate",Yr);const r=i[e](...n);return(r===-1||r===!1)&&su(n[0])?(n[0]=nt(n[0]),i[e](...n)):r}function gs(t,e,n=[]){kn(),Jc();const i=nt(t)[e].apply(t,n);return Qc(),Vn(),i}const Dg=Yc("__proto__,__v_isRef,__isVue"),Vh=new Set(Object.getOwnPropertyNames(Symbol).filter(t=>t!=="arguments"&&t!=="caller").map(t=>Symbol[t]).filter(Hn));function Lg(t){Hn(t)||(t=String(t));const e=nt(this);return Ot(e,"has",t),e.hasOwnProperty(t)}class Gh{constructor(e=!1,n=!1){this._isReadonly=e,this._isShallow=n}get(e,n,i){if(n==="__v_skip")return e.__v_skip;const r=this._isReadonly,s=this._isShallow;if(n==="__v_isReactive")return!r;if(n==="__v_isReadonly")return r;if(n==="__v_isShallow")return s;if(n==="__v_raw")return i===(r?s?Vg:qh:s?$h:Xh).get(e)||Object.getPrototypeOf(e)===Object.getPrototypeOf(i)?e:void 0;const o=Ve(e);if(!r){let l;if(o&&(l=Pg[n]))return l;if(n==="hasOwnProperty")return Lg}const a=Reflect.get(e,n,Nt(e)?e:i);if((Hn(n)?Vh.has(n):Dg(n))||(r||Ot(e,"get",n),s))return a;if(Nt(a)){const l=o&&Zc(n)?a:a.value;return r&&ct(l)?Xl(l):l}return ct(a)?r?Xl(a):iu(a):a}}class Wh extends Gh{constructor(e=!1){super(!1,e)}set(e,n,i,r){let s=e[n];const o=Ve(e)&&Zc(n);if(!this._isShallow){const c=Tn(s);if(!rn(i)&&!Tn(i)&&(s=nt(s),i=nt(i)),!o&&Nt(s)&&!Nt(i))return c||(s.value=i),!0}const a=o?Number(n)<e.length:Qe(e,n),l=Reflect.set(e,n,i,Nt(e)?e:r);return e===nt(r)&&l&&(a?In(i,s)&&ni(e,"set",n,i):ni(e,"add",n,i)),l}deleteProperty(e,n){const i=Qe(e,n);e[n];const r=Reflect.deleteProperty(e,n);return r&&i&&ni(e,"delete",n,void 0),r}has(e,n){const i=Reflect.has(e,n);return(!Hn(n)||!Vh.has(n))&&Ot(e,"has",n),i}ownKeys(e){return Ot(e,"iterate",Ve(e)?"length":ur),Reflect.ownKeys(e)}}class Ug extends Gh{constructor(e=!1){super(!0,e)}set(e,n){return!0}deleteProperty(e,n){return!0}}const Ig=new Wh,Og=new Ug,Ng=new Wh(!0),Wl=t=>t,ho=t=>Reflect.getPrototypeOf(t);function Fg(t,e,n){return function(...i){const r=this.__v_raw,s=nt(r),o=Ii(s),a=t==="entries"||t===Symbol.iterator&&o,l=t==="keys"&&o,c=r[t](...i),u=n?Wl:e?Bi:on;return!e&&Ot(s,"iterate",l?Gl:ur),Pt(Object.create(c),{next(){const{value:f,done:h}=c.next();return h?{value:f,done:h}:{value:a?[u(f[0]),u(f[1])]:u(f),done:h}}})}}function po(t){return function(...e){return t==="delete"?!1:t==="clear"?void 0:this}}function Bg(t,e){const n={get(r){const s=this.__v_raw,o=nt(s),a=nt(r);t||(In(r,a)&&Ot(o,"get",r),Ot(o,"get",a));const{has:l}=ho(o),c=e?Wl:t?Bi:on;if(l.call(o,r))return c(s.get(r));if(l.call(o,a))return c(s.get(a));s!==o&&s.get(r)},get size(){const r=this.__v_raw;return!t&&Ot(nt(r),"iterate",ur),r.size},has(r){const s=this.__v_raw,o=nt(s),a=nt(r);return t||(In(r,a)&&Ot(o,"has",r),Ot(o,"has",a)),r===a?s.has(r):s.has(r)||s.has(a)},forEach(r,s){const o=this,a=o.__v_raw,l=nt(a),c=e?Wl:t?Bi:on;return!t&&Ot(l,"iterate",ur),a.forEach((u,f)=>r.call(s,c(u),c(f),o))}};return Pt(n,t?{add:po("add"),set:po("set"),delete:po("delete"),clear:po("clear")}:{add(r){const s=nt(this),o=ho(s),a=nt(r),l=!e&&!rn(r)&&!Tn(r)?a:r;return o.has.call(s,l)||In(r,l)&&o.has.call(s,r)||In(a,l)&&o.has.call(s,a)||(s.add(l),ni(s,"add",l,l)),this},set(r,s){!e&&!rn(s)&&!Tn(s)&&(s=nt(s));const o=nt(this),{has:a,get:l}=ho(o);let c=a.call(o,r);c||(r=nt(r),c=a.call(o,r));const u=l.call(o,r);return o.set(r,s),c?In(s,u)&&ni(o,"set",r,s):ni(o,"add",r,s),this},delete(r){const s=nt(this),{has:o,get:a}=ho(s);let l=o.call(s,r);l||(r=nt(r),l=o.call(s,r)),a&&a.call(s,r);const c=s.delete(r);return l&&ni(s,"delete",r,void 0),c},clear(){const r=nt(this),s=r.size!==0,o=r.clear();return s&&ni(r,"clear",void 0,void 0),o}}),["keys","values","entries",Symbol.iterator].forEach(r=>{n[r]=Fg(r,t,e)}),n}function nu(t,e){const n=Bg(t,e);return(i,r,s)=>r==="__v_isReactive"?!t:r==="__v_isReadonly"?t:r==="__v_isShallow"?e:r==="__v_raw"?i:Reflect.get(Qe(n,r)&&r in i?n:i,r,s)}const zg={get:nu(!1,!1)},Hg={get:nu(!1,!0)},kg={get:nu(!0,!1)},Xh=new WeakMap,$h=new WeakMap,qh=new WeakMap,Vg=new WeakMap;function Gg(t){switch(t){case"Object":case"Array":return 1;case"Map":case"Set":case"WeakMap":case"WeakSet":return 2;default:return 0}}function iu(t){return Tn(t)?t:ru(t,!1,Ig,zg,Xh)}function Wg(t){return ru(t,!1,Ng,Hg,$h)}function Xl(t){return ru(t,!0,Og,kg,qh)}function ru(t,e,n,i,r){if(!ct(t)||t.__v_raw&&!(e&&t.__v_isReactive)||t.__v_skip||!Object.isExtensible(t))return t;const s=r.get(t);if(s)return s;const o=Gg(hg(t));if(o===0)return t;const a=new Proxy(t,o===2?i:n);return r.set(t,a),a}function ci(t){return Tn(t)?ci(t.__v_raw):!!(t&&t.__v_isReactive)}function Tn(t){return!!(t&&t.__v_isReadonly)}function rn(t){return!!(t&&t.__v_isShallow)}function su(t){return t?!!t.__v_raw:!1}function nt(t){const e=t&&t.__v_raw;return e?nt(e):t}function Xg(t){return!Qe(t,"__v_skip")&&Object.isExtensible(t)&&wh(t,"__v_skip",!0),t}const on=t=>ct(t)?iu(t):t,Bi=t=>ct(t)?Xl(t):t;function Nt(t){return t?t.__v_isRef===!0:!1}function ri(t){return $g(t,!1)}function $g(t,e){return Nt(t)?t:new qg(t,e)}class qg{constructor(e,n){this.dep=new tu,this.__v_isRef=!0,this.__v_isShallow=!1,this._rawValue=n?e:nt(e),this._value=n?e:on(e),this.__v_isShallow=n}get value(){return this.dep.track(),this._value}set value(e){const n=this._rawValue,i=this.__v_isShallow||rn(e)||Tn(e);e=i?e:nt(e),In(e,n)&&(this._rawValue=e,this._value=i?e:on(e),this.dep.trigger())}}function Ze(t){return Nt(t)?t.value:t}const jg={get:(t,e,n)=>e==="__v_raw"?t:Ze(Reflect.get(t,e,n)),set:(t,e,n,i)=>{const r=t[e];return Nt(r)&&!Nt(n)?(r.value=n,!0):Reflect.set(t,e,n,i)}};function jh(t){return ci(t)?t:new Proxy(t,jg)}class Yg{constructor(e,n,i){this.fn=e,this.setter=n,this._value=void 0,this.dep=new tu(this),this.__v_isRef=!0,this.deps=void 0,this.depsTail=void 0,this.flags=16,this.globalVersion=ks-1,this.next=void 0,this.effect=this,this.__v_isReadonly=!n,this.isSSR=i}notify(){if(this.flags|=16,!(this.flags&8)&&pt!==this)return Oh(this,!0),!0}get value(){const e=this.dep.track();return Bh(this),e&&(e.version=this.dep.version),this._value}set value(e){this.setter&&this.setter(e)}}function Kg(t,e,n=!1){let i,r;return Xe(t)?i=t:(i=t.get,r=t.set),new Yg(i,r,n)}const mo={},ia=new WeakMap;let Qi;function Zg(t,e=!1,n=Qi){if(n){let i=ia.get(n);i||ia.set(n,i=[]),i.push(t)}}function Jg(t,e,n=ut){const{immediate:i,deep:r,once:s,scheduler:o,augmentJob:a,call:l,onStop:c}=n,u=R=>r?R:rn(R)||r===!1||r===0?Pn(R,1):Pn(R);let f,h,m,v,x=!1,p=!1;if(Nt(t)?(h=()=>t.value,x=rn(t)):ci(t)?(h=()=>u(t),x=!0):Ve(t)?(p=!0,x=t.some(R=>ci(R)||rn(R)),h=()=>t.map(R=>{if(Nt(R))return R.value;if(ci(R))return u(R);if(Xe(R))return l?l(R,2):R()})):Xe(t)?e?h=l?()=>l(t,2):t:h=()=>{if(m){kn();try{m()}finally{Vn()}}const R=Qi;Qi=f;try{return l?l(t,3,[v]):t(v)}finally{Qi=R}}:h=Fn,e&&r){const R=h,D=r===!0?1/0:r;h=()=>Pn(R(),p?D+1:D)}const d=Lh(),b=()=>{f.stop(),d&&d.active&&Kc(d.effects,f)};let S=!1;if(s&&e){const R=e;e=(...D)=>{S=!0;try{return R(...D)}finally{b()}}}let g=p?new Array(t.length).fill(mo):mo;const O=R=>{if(!(S||!(f.flags&1)||!f.dirty&&!R))if(e){const D=f.run();if(R||r||x||(p?D.some((I,T)=>In(I,g[T])):In(D,g))){const I=Qi;kn();try{m&&m(),Qi=f;const T=[D,g===mo?void 0:p&&g[0]===mo?[]:g,v];g=D,l?l(e,3,T):e(...T)}finally{Qi=I,Vn()}}}else f.run()};return a&&a(O),f=new Uh(h),f.scheduler=o?()=>o(O,!1):O,v=R=>Zg(R,!1,f),m=f.onStop=()=>{const R=ia.get(f);if(R){if(l)l(R,4);else for(const D of R)D();ia.delete(f)}},c&&(f.onStop=()=>{m(),c()}),e?i?O(!0):g=f.run():o?o(O.bind(null,!0),!0):f.run(),b.pause=f.pause.bind(f),b.resume=f.resume.bind(f),b.stop=b,b}function Pn(t,e=1/0,n){if(e<=0||!ct(t)||t.__v_skip||(n=n||new Map,(n.get(t)||0)>=e))return t;if(n.set(t,e),e--,Nt(t))Pn(t.value,e,n);else if(Ve(t))if(ci(t)&&!Tn(t)&&!rn(t)){const i=nt(t);Ot(i,"iterate",Yr);for(let r=0;r<i.length;r++){const s=i[r];Pn(Nt(s)?s:on(s),e,n)}}else for(let i=0;i<t.length;i++)Pn(t[i],e,n);else if(hr(t)||Ii(t))t.forEach(i=>{Pn(i,e,n)});else if(Th(t)){for(const r in t)Pn(t[r],e,n);const i=nt(t);for(const r of Object.getOwnPropertySymbols(i))Object.prototype.propertyIsEnumerable.call(i,r)&&Pn(t[r],e,n)}return t}/**
* @vue/runtime-core v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/function eo(t,e,n,i){try{return i?t(...i):t()}catch(r){ya(r,e,n)}}function An(t,e,n,i){if(Xe(t)){const r=eo(t,e,n,i);return r&&Eh(r)&&r.catch(s=>{ya(s,e,n,void 0,!0)}),r}if(Ve(t)){const r=[];for(let s=0;s<t.length;s++)r.push(An(t[s],e,n,i));return r}}function ya(t,e,n,i=!0,r=!1){const s=e?e.vnode:null,{errorHandler:o,throwUnhandledErrorInProduction:a}=e&&e.appContext.config||ut;if(e){let l=e.parent;const c=e.proxy,u=`https://vuejs.org/error-reference/#runtime-${n}`;for(;l;){const f=l.ec;if(f&&!l.isUnmounted&&(!r||l.scope.active)){for(let h=0;h<f.length;h++)if(f[h](t,c,u)===!1)return}l=l.parent}if(o){kn(),eo(o,null,10,[t,c,u]),Vn();return}}Qg(t,n,s,i,a)}function Qg(t,e,n,i=!0,r=!1){if(r)throw t;console.error(t)}const Wt=[];let xn=-1;const Dn=[];let Pi=null,Hr=0;const Yh=Promise.resolve();let ra=null;function Kh(t){const e=ra||Yh;return t?e.then(this?t.bind(this):t):e}function e_(t){let e=xn+1,n=Wt.length;for(;e<n;){const i=e+n>>>1,r=Wt[i],s=Vs(r);s<t||s===t&&r.flags&2?e=i+1:n=i}return e}function ou(t){if(!(t.flags&1)){const e=Vs(t),n=Wt[Wt.length-1];!n||!(t.flags&2)&&e>=Vs(n)?Wt.push(t):Wt.splice(e_(e),0,t),t.flags|=1,Zh()}}function Zh(){ra||(ra=Yh.then(ep))}function t_(t){if(!Ve(t))Pi&&t.id===-1?Pi.splice(Hr+1,0,t):t.flags&1||(Dn.push(t),t.flags|=1);else for(let e=0;e<t.length;e++)Dn.push(t[e]);Zh()}function Jh(t,e,n,i=xn+1){for(;i<Wt.length;i++){const r=Wt[i];if(r&&r.flags&2){if(t&&r.id!==t.uid||e!==void 0&&!(r.id>=e))continue;Wt.splice(i,1),i=t?i-1:xn,r.flags&4&&(r.flags&=-2),r(),r.flags&4||(r.flags&=-2)}}}function Qh(t,e,n=0){if(Dn.length){let i=Dn,r=0;if(e){i=[];for(let o=0;o<Dn.length;o++){const a=Dn[o];(a.i!==void 0?!a.i||a.i.uid<n:e.has(a))?Dn[r++]=a:i.push(a)}}const s=[...new Set(i)].sort((o,a)=>Vs(o)-Vs(a));if(Dn.length=r,Pi){for(let o=0;o<s.length;o++)Pi.push(s[o]);return}for(Pi=s,Hr=0;Hr<Pi.length;Hr++){const o=Pi[Hr];o.flags&4&&(o.flags&=-2),o.flags&8||o(),o.flags&=-2}Pi=null,Hr=0}}let Xa=!1;function n_(t,e){if(Xa){t();return}const n=e===void 0?void 0:new Set(Dn);t(),Xa=!0;try{Jh(void 0,e),Qh(void 0,n,e)}finally{Xa=!1}}const Vs=t=>t.id==null?t.flags&2?-1:1/0:t.id;function ep(t){try{for(xn=0;xn<Wt.length;xn++){const e=Wt[xn];e&&!(e.flags&8)&&(e.flags&4&&(e.flags&=-2),eo(e,e.i,e.i?15:14),e.flags&4||(e.flags&=-2))}}finally{for(;xn<Wt.length;xn++){const e=Wt[xn];e&&(e.flags&=-2)}xn=-1,Wt.length=0,Qh(),ra=null,(Wt.length||Dn.length)&&ep()}}let dn=null,tp=null;function sa(t){const e=dn;return dn=t,tp=t&&t.type.__scopeId||null,e}function i_(t,e=dn,n){if(!e||t._n)return t;const i=(...r)=>{i._d&&df(-1);const s=sa(e),o=fr.length;let a;try{a=t(...r)}finally{for(let l=fr.length;l>o;l--)bp();sa(s),i._d&&df(1)}return a};return i._n=!0,i._c=!0,i._d=!0,i}function ef(t,e){if(dn===null)return t;const n=Aa(dn),i=t.dirs||(t.dirs=[]);for(let r=0;r<e.length;r++){let[s,o,a,l=ut]=e[r];s&&(Xe(s)&&(s={mounted:s,updated:s}),s.deep&&Pn(o),i.push({dir:s,instance:n,value:o,oldValue:void 0,arg:a,modifiers:l}))}return t}function Xi(t,e,n,i){let r=t;if(i==="beforeMount")t._mount=t;else if(i==="beforeUpdate"){const a=e&&e._mount;a&&(a._latest=t,t._mount=a)}else if(i==="mounted"){const a=t._latest;t._mount=t._latest=void 0,a&&(r=a,a._mount=void 0)}const s=r.dirs,o=e&&e.dirs;for(let a=0;a<s.length;a++){let l=s[a];o?l.oldValue=o[a].value:i==="mounted"&&l.oldValue!==void 0&&(l=Pt({},l,{oldValue:void 0}));let c=l.dir[i];c&&(kn(),An(c,n,8,[t.el,l,r,e]),Vn())}}function r_(t,e){if($t){let n=$t.provides;const i=$t.parent&&$t.parent.provides;i===n&&(n=$t.provides=Object.create(i)),n[t]=e}}function Go(t,e,n=!1){const i=nv();if(i||Wr){let r=Wr?Wr._context.provides:i?i.parent==null||i.ce?i.vnode.appContext&&i.vnode.appContext.provides:i.parent.provides:void 0;if(r&&t in r)return r[t];if(arguments.length>1)return n&&Xe(e)?e.call(i&&i.proxy):e}}const s_=Symbol.for("v-scx"),o_=()=>Go(s_);function Wo(t,e,n){return np(t,e,n)}function np(t,e,n=ut){const{immediate:i,deep:r,flush:s,once:o}=n,a=Pt({},n),l=e&&i||!e&&s!=="post";let c;if($s){if(s==="sync"){const v=o_();c=v.__watcherHandles||(v.__watcherHandles=[])}else if(!l){const v=()=>{};return v.stop=Fn,v.resume=Fn,v.pause=Fn,v}}let u=$t,f;if(u&&Lh()!==u.scope)if(u.scope.active){const v=u.scope.run(()=>new Dh);v.run(()=>Ag(()=>Promise.resolve().then(()=>{u=null,f&&(f.i=null)}))),a.onStop=()=>v.stop()}else u=null;a.call=(v,x,p)=>An(v,u,x,p);let h=!1;s==="post"?a.scheduler=v=>{v.i=u,Vt(v,u&&u.suspense)}:s!=="sync"&&(h=!0,a.scheduler=(v,x)=>{x?v():ou(v)}),a.augmentJob=v=>{f=v,e&&(v.flags|=4),h&&(v.flags|=2,u&&(v.id=u.uid,v.i=u))};const m=Jg(t,e,a);return $s&&(c?c.push(m):l&&m()),m}function a_(t,e,n){const i=this.proxy,r=yt(t)?t.includes(".")?ip(i,t):()=>i[t]:t.bind(i,i);let s;Xe(e)?s=e:(s=e.handler,n=e);const o=to(this),a=np(r,s.bind(i),n);return o(),a}function ip(t,e){const n=e.split(".");return()=>{let i=t;for(let r=0;r<n.length&&i;r++)i=i[n[r]];return i}}const l_=Symbol("_vte"),Ma=t=>t.__isTeleport,$a=Symbol("_leaveCb");function c_(t){let e=t[0];if(t.length>1){for(const n of t)if(n.type!==wn){e=n;break}}return e}function rp(t){if(!au(t))return Ma(t.type)&&t.children?c_(t.children):t;if(t.component)return t.component.subTree;const{shapeFlag:e,children:n}=t;if(n){if(e&16)return n[0];if(e&32&&Xe(n.default))return n.default()}}function Os(t,e){if(t.shapeFlag&6&&t.component){t.transition=e;const n=t.component.subTree;Os(Ma(n.type)&&rp(n)||n,e)}else if(t.shapeFlag&128){const n=t.suspense;if(n){const i=n.isHydrating?n.pendingBranch:n.activeBranch;i&&Os(i,e.clone(i))}else t.ssContent.transition=e.clone(t.ssContent),t.ssFallback.transition=e.clone(t.ssFallback)}else if(t.transition=e,t.type===it&&Ve(t.children)){const n=fp(t.children,!1);n&&Os(n,e)}}function $l(t){if(t.component)return $l(t.component.subTree);if(t.type===it){const e=Ve(t.children)&&fp(t.children,!1);return e?$l(e):void 0}if(t.type!==wn)return t}function gi(t,e){return Xe(t)?Pt({name:t.name},e,{setup:t}):t}function sp(t){t.ids=[t.ids[0]+t.ids[2]+++"-",0,0]}function tf(t,e){let n;return!!((n=Object.getOwnPropertyDescriptor(t,e))&&!n.configurable)}const oa=new WeakMap;function Ns(t,e,n,i,r=!1){if(Ve(t)){t.forEach((x,p)=>Ns(x,e&&(Ve(e)?e[p]:e),n,i,r));return}if(Fs(i)&&!r){i.shapeFlag&512&&i.type.__asyncResolved&&i.component.subTree.component&&Ns(t,e,n,i.component.subTree);return}const s=i.shapeFlag&4?Aa(i.component):i.el,o=r?null:s,{i:a,r:l}=t,c=e&&e.r,u=a.refs===ut?a.refs={}:a.refs,f=a.setupState,h=nt(f),m=f===ut?Mh:x=>tf(u,x)?!1:Qe(h,x),v=(x,p)=>!(p&&tf(u,p));if(c!=null&&c!==l){if(nf(e),yt(c))u[c]=null,m(c)&&(f[c]=null);else if(Nt(c)){const x=e;v(c,x.k)&&(c.value=null),x.k&&(u[x.k]=null)}}if(Xe(l))eo(l,a,12,[o,u]);else{const x=yt(l),p=Nt(l);if(x||p){const d=()=>{if(t.f){const b=x?m(l)?f[l]:u[l]:v()||!t.k?l.value:u[t.k];if(r)Ve(b)&&Kc(b,s);else if(Ve(b))b.includes(s)||b.push(s);else if(x)u[l]=[s],m(l)&&(f[l]=u[l]);else{const S=[s];v(l,t.k)&&(l.value=S),t.k&&(u[t.k]=S)}}else x?(u[l]=o,m(l)&&(f[l]=o)):p&&(v(l,t.k)&&(l.value=o),t.k&&(u[t.k]=o))};if(o){const b=()=>{d(),oa.delete(t)};b.id=-1,oa.set(t,b),Vt(b,n)}else nf(t),d()}}}function nf(t){const e=oa.get(t);e&&(e.flags|=8,oa.delete(t))}xa().requestIdleCallback;xa().cancelIdleCallback;const Fs=t=>!!t.type.__asyncLoader,au=t=>t.type.__isKeepAlive;function u_(t,e){op(t,"a",e)}function f_(t,e){op(t,"da",e)}function op(t,e,n=$t){const i=t.__wdc||(t.__wdc=()=>{let r=n;for(;r;){if(r.isDeactivated)return;r=r.parent}return t()});if(Gs(e,i,n),n){let r=n.parent;for(;r&&r.parent;)au(r.parent.vnode)&&d_(i,e,n,r),r=r.parent}}function d_(t,e,n,i){const r=Gs(e,t,i,!0),s=Gs("um",()=>Kc(i[e],r),n);s.flags=16}function Gs(t,e,n=$t,i=!1){if(n){const r=n[t]||(n[t]=[]),s=e.__weh||(e.__weh=(...o)=>{kn();const a=to(n),l=An(e,n,t,o);return a(),Vn(),l});return i?r.unshift(s):r.push(s),s}}const _i=t=>(e,n=$t)=>{(!$s||t==="sp")&&Gs(t,(...i)=>e(...i),n)},h_=_i("bm"),Ea=_i("m"),p_=_i("bu"),m_=_i("u"),lu=_i("bum"),g_=_i("um"),__=_i("sp"),v_=_i("rtg"),x_=_i("rtc");function S_(t,e=$t){Gs("ec",t,e)}const y_=Symbol.for("v-ndc");function Rt(t,e,n,i){let r;const s=n,o=Ve(t);if(o||yt(t)){const a=o&&ci(t);let l=!1,c=!1;a&&(l=!rn(t),c=Tn(t),t=Sa(t)),r=new Array(t.length);for(let u=0,f=t.length;u<f;u++)r[u]=e(l?c?Bi(on(t[u])):on(t[u]):t[u],u,void 0,s)}else if(typeof t=="number")if(!Number.isInteger(t)||t<0)r=[];else{r=new Array(t);for(let a=0;a<t;a++)r[a]=e(a+1,a,void 0,s)}else if(ct(t))if(t[Symbol.iterator])r=Array.from(t,(a,l)=>e(a,l,void 0,s));else{const a=Object.keys(t);r=new Array(a.length);for(let l=0,c=a.length;l<c;l++){const u=a[l];r[l]=e(t[u],u,l,s)}}else r=[];return r}const ql=t=>t?Rp(t)?Aa(t):ql(t.parent):null,Bs=Pt(Object.create(null),{$:t=>t,$el:t=>t.vnode.el,$data:t=>t.data,$props:t=>t.props,$attrs:t=>t.attrs,$slots:t=>t.slots,$refs:t=>t.refs,$parent:t=>ql(t.parent),$root:t=>ql(t.root),$host:t=>t.ce,$emit:t=>t.emit,$options:t=>lp(t),$forceUpdate:t=>t.f||(t.f=()=>{ou(t.update)}),$nextTick:t=>t.n||(t.n=Kh.bind(t.proxy)),$watch:t=>a_.bind(t)}),qa=(t,e)=>t!==ut&&!t.__isScriptSetup&&Qe(t,e),M_={get({_:t},e){if(e==="__v_skip")return!0;const{ctx:n,setupState:i,data:r,props:s,accessCache:o,type:a,appContext:l}=t;if(e[0]!=="$"){const h=o[e];if(h!==void 0)switch(h){case 1:return i[e];case 2:return r[e];case 4:return n[e];case 3:return s[e]}else{if(qa(i,e))return o[e]=1,i[e];if(r!==ut&&Qe(r,e))return o[e]=2,r[e];if(Qe(s,e))return o[e]=3,s[e];if(n!==ut&&Qe(n,e))return o[e]=4,n[e];jl&&(o[e]=0)}}const c=Bs[e];let u,f;if(c)return e==="$attrs"&&Ot(t.attrs,"get",""),c(t);if((u=a.__cssModules)&&(u=u[e]))return u;if(n!==ut&&Qe(n,e))return o[e]=4,n[e];if(f=l.config.globalProperties,Qe(f,e))return f[e]},set({_:t},e,n){const{data:i,setupState:r,ctx:s}=t;return qa(r,e)?(r[e]=n,!0):i!==ut&&Qe(i,e)?(i[e]=n,!0):Qe(t.props,e)||e[0]==="$"&&e.slice(1)in t?!1:(s[e]=n,!0)},has({_:{data:t,setupState:e,accessCache:n,ctx:i,appContext:r,props:s,type:o}},a){let l;return!!(n[a]||t!==ut&&a[0]!=="$"&&Qe(t,a)||qa(e,a)||Qe(s,a)||Qe(i,a)||Qe(Bs,a)||Qe(r.config.globalProperties,a)||(l=o.__cssModules)&&l[a])},defineProperty(t,e,n){return n.get!=null?t._.accessCache[e]=0:Qe(n,"value")&&this.set(t,e,n.value,null),Reflect.defineProperty(t,e,n)}};function rf(t){return Ve(t)?t.reduce((e,n)=>(e[n]=null,e),{}):t}let jl=!0;function E_(t){const e=lp(t),n=t.proxy,i=t.ctx;jl=!1,e.beforeCreate&&sf(e.beforeCreate,t,"bc");const{data:r,computed:s,methods:o,watch:a,provide:l,inject:c,created:u,beforeMount:f,mounted:h,beforeUpdate:m,updated:v,activated:x,deactivated:p,beforeDestroy:d,beforeUnmount:b,destroyed:S,unmounted:g,render:O,renderTracked:R,renderTriggered:D,errorCaptured:I,serverPrefetch:T,expose:E,inheritAttrs:L,components:J,directives:W,filters:se}=e;if(c&&b_(c,i,null),o)for(const ee in o){const V=o[ee];Xe(V)&&(i[ee]=V.bind(n))}if(r){const ee=r.call(n,n);ct(ee)&&(t.data=iu(ee))}if(jl=!0,s)for(const ee in s){const V=s[ee],pe=Xe(V)?V.bind(n,n):Xe(V.get)?V.get.bind(n,n):Fn,ve=!Xe(V)&&Xe(V.set)?V.set.bind(n):Fn,Re=Ht({get:pe,set:ve});Object.defineProperty(i,ee,{enumerable:!0,configurable:!0,get:()=>Re.value,set:Be=>Re.value=Be})}if(a)for(const ee in a)ap(a[ee],i,n,ee);if(l){const ee=Xe(l)?l.call(n):l;Reflect.ownKeys(ee).forEach(V=>{r_(V,ee[V])})}u&&sf(u,t,"c");function Z(ee,V){Ve(V)?V.forEach(pe=>ee(pe.bind(n))):V&&ee(V.bind(n))}if(Z(h_,f),Z(Ea,h),Z(p_,m),Z(m_,v),Z(u_,x),Z(f_,p),Z(S_,I),Z(x_,R),Z(v_,D),Z(lu,b),Z(g_,g),Z(__,T),Ve(E))if(E.length){const ee=t.exposed||(t.exposed={});E.forEach(V=>{Object.defineProperty(ee,V,{get:()=>n[V],set:pe=>n[V]=pe,enumerable:!0})})}else t.exposed||(t.exposed={});O&&t.render===Fn&&(t.render=O),L!=null&&(t.inheritAttrs=L),J&&(t.components=J),W&&(t.directives=W),T&&sp(t)}function b_(t,e,n=Fn){Ve(t)&&(t=Yl(t));for(const i in t){const r=t[i];let s;ct(r)?"default"in r?s=Go(r.from||i,r.default,!0):s=Go(r.from||i):s=Go(r),Nt(s)?Object.defineProperty(e,i,{enumerable:!0,configurable:!0,get:()=>s.value,set:o=>s.value=o}):e[i]=s}}function sf(t,e,n){An(Ve(t)?t.map(i=>i.bind(e.proxy)):t.bind(e.proxy),e,n)}function ap(t,e,n,i){let r=i.includes(".")?ip(n,i):()=>n[i];if(yt(t)){const s=e[t];Xe(s)&&Wo(r,s)}else if(Xe(t))Wo(r,t.bind(n));else if(ct(t))if(Ve(t))t.forEach(s=>ap(s,e,n,i));else{const s=Xe(t.handler)?t.handler.bind(n):e[t.handler];Xe(s)&&Wo(r,s,t)}}function lp(t){const e=t.type,{mixins:n,extends:i}=e,{mixins:r,optionsCache:s,config:{optionMergeStrategies:o}}=t.appContext,a=s.get(e);let l;return a?l=a:!r.length&&!n&&!i?l=e:(l={},r.length&&r.forEach(c=>aa(l,c,o,!0)),aa(l,e,o)),ct(e)&&s.set(e,l),l}function aa(t,e,n,i=!1){const{mixins:r,extends:s}=e;s&&aa(t,s,n,!0),r&&r.forEach(o=>aa(t,o,n,!0));for(const o in e)if(!(i&&o==="expose")){const a=T_[o]||n&&n[o];t[o]=a?a(t[o],e[o]):e[o]}return t}const T_={data:of,props:af,emits:af,methods:Rs,computed:Rs,beforeCreate:kt,created:kt,beforeMount:kt,mounted:kt,beforeUpdate:kt,updated:kt,beforeDestroy:kt,beforeUnmount:kt,destroyed:kt,unmounted:kt,activated:kt,deactivated:kt,errorCaptured:kt,serverPrefetch:kt,components:Rs,directives:Rs,watch:w_,provide:of,inject:A_};function of(t,e){return e?t?function(){return Pt(Xe(t)?t.call(this,this):t,Xe(e)?e.call(this,this):e)}:e:t}function A_(t,e){return Rs(Yl(t),Yl(e))}function Yl(t){if(Ve(t)){const e={};for(let n=0;n<t.length;n++)e[t[n]]=t[n];return e}return t}function kt(t,e){return t?[...new Set([].concat(t,e))]:e}function Rs(t,e){return t?Pt(Object.create(null),t,e):e}function af(t,e){return t?Ve(t)&&Ve(e)?[...new Set([...t,...e])]:Pt(Object.create(null),rf(t),rf(e??{})):e}function w_(t,e){if(!t)return e;if(!e)return t;const n=Pt(Object.create(null),t);for(const i in e)n[i]=kt(t[i],e[i]);return n}function cp(){return{app:null,config:{isNativeTag:Mh,performance:!1,globalProperties:{},optionMergeStrategies:{},errorHandler:void 0,warnHandler:void 0,compilerOptions:{}},mixins:[],components:{},directives:{},provides:Object.create(null),optionsCache:new WeakMap,propsCache:new WeakMap,emitsCache:new WeakMap}}let R_=0;function C_(t,e){return function(i,r=null){Xe(i)||(i=Pt({},i)),r!=null&&!ct(r)&&(r=null);const s=cp(),o=new WeakSet,a=[];let l=!1;const c=s.app={_uid:R_++,_component:i,_props:r,_container:null,_context:s,_instance:null,version:lv,get config(){return s.config},set config(u){},use(u,...f){return o.has(u)||(u&&Xe(u.install)?(o.add(u),u.install(c,...f)):Xe(u)&&(o.add(u),u(c,...f))),c},mixin(u){return s.mixins.includes(u)||s.mixins.push(u),c},component(u,f){return f?(s.components[u]=f,c):s.components[u]},directive(u,f){return f?(s.directives[u]=f,c):s.directives[u]},mount(u,f,h){if(!l){const m=c._ceVNode||xt(i,r);return m.appContext=s,h===!0?h="svg":h===!1&&(h=void 0),t(m,u,h),l=!0,c._container=u,u.__vue_app__=c,Aa(m.component)}},onUnmount(u){a.push(u)},unmount(){l&&(An(a,c._instance,16),t(null,c._container),delete c._container.__vue_app__)},provide(u,f){return s.provides[u]=f,c},runWithContext(u){const f=Wr;Wr=c;try{return u()}finally{Wr=f}}};return c}}let Wr=null;const P_=(t,e)=>e==="modelValue"||e==="model-value"?t.modelModifiers:t[`${e}Modifiers`]||t[`${Mn(e)}Modifiers`]||t[`${yr(e)}Modifiers`];function D_(t,e,...n){if(t.isUnmounted)return;const i=t.vnode.props||ut;let r=n;const s=e.startsWith("update:"),o=s&&P_(i,e.slice(7));o&&(o.trim&&(r=n.map(u=>yt(u)?u.trim():u)),o.number&&(r=r.map(Qs)));let a,l=i[a=Ha(e)]||i[a=Ha(Mn(e))];!l&&s&&(l=i[a=Ha(yr(e))]),l&&An(l,t,6,r);const c=i[a+"Once"];if(c){if(!t.emitted)t.emitted={};else if(t.emitted[a])return;t.emitted[a]=!0,An(c,t,6,r)}}const L_=new WeakMap;function up(t,e,n=!1){const i=n?L_:e.emitsCache,r=i.get(t);if(r!==void 0)return r;const s=t.emits;let o={},a=!1;if(!Xe(t)){const l=c=>{const u=up(c,e,!0);u&&(a=!0,Pt(o,u))};!n&&e.mixins.length&&e.mixins.forEach(l),t.extends&&l(t.extends),t.mixins&&t.mixins.forEach(l)}return!s&&!a?(ct(t)&&i.set(t,null),null):(Ve(s)?s.forEach(l=>o[l]=null):Pt(o,s),ct(t)&&i.set(t,o),o)}function ba(t,e){return!t||!ga(e)?!1:(e=e.slice(2),e=e==="Once"?e:e.replace(/Once$/,""),Qe(t,e[0].toLowerCase()+e.slice(1))||Qe(t,yr(e))||Qe(t,e))}function lf(t){const{type:e,vnode:n,proxy:i,withProxy:r,propsOptions:[s],slots:o,attrs:a,emit:l,render:c,renderCache:u,props:f,data:h,setupState:m,ctx:v,inheritAttrs:x}=t,p=sa(t);let d,b;try{if(n.shapeFlag&4){const g=r||i,O=g;d=Ln(c.call(O,g,u,f,m,h,v)),b=a}else{const g=e;d=Ln(g.length>1?g(f,{attrs:a,slots:o,emit:l}):g(f,null)),b=e.props?a:U_(a)}}catch(g){fr.length=0,ya(g,t,1),d=xt(wn)}let S=d;if(b&&x!==!1){const g=Object.keys(b),{shapeFlag:O}=S;g.length&&O&7&&(s&&g.some(_a)&&(b=I_(b,s)),S=Kr(S,b,!1,!0))}if(n.dirs&&(S=Kr(S,null,!1,!0),S.dirs=S.dirs?S.dirs.concat(n.dirs):n.dirs),n.transition){const g=Ma(S.type)&&rp(S)||S;Os(g,n.transition)}return d=S,sa(p),d}function fp(t,e=!0){let n;for(let i=0;i<t.length;i++){const r=t[i];if(fu(r)){if(r.type!==wn||r.children==="v-if"){if(n)return;n=r}}else return}return n}const U_=t=>{let e;for(const n in t)(n==="class"||n==="style"||ga(n))&&((e||(e={}))[n]=t[n]);return e},I_=(t,e)=>{const n={};for(const i in t)(!_a(i)||!(i.slice(9)in e))&&(n[i]=t[i]);return n};function O_(t,e,n){const{props:i,children:r,component:s}=t,{props:o,children:a,patchFlag:l}=e,c=s.emitsOptions;if(e.dirs||e.transition)return!0;if(n&&l>=0){if(l&1024)return!0;if(l&16)return i?cf(i,o,c):!!o;if(l&8){const u=e.dynamicProps;for(let f=0;f<u.length;f++){const h=u[f];if(dp(o,i,h)&&!ba(c,h))return!0}}}else return(r||a)&&(!a||!a.$stable)?!0:i===o?!1:i?o?cf(i,o,c):!0:!!o;return!1}function cf(t,e,n){const i=Object.keys(e);if(i.length!==Object.keys(t).length)return!0;for(let r=0;r<i.length;r++){const s=i[r];if(!Qe(t,s)||dp(e,t,s)&&!ba(n,s))return!0}return!1}function dp(t,e,n){const i=t[n],r=e[n];return n==="style"&&ct(i)&&ct(r)?!Fi(i,r):i!==r}function N_({vnode:t,parent:e,suspense:n},i){for(;e;){const r=e.subTree;if(r.suspense&&r.suspense.activeBranch===t&&(r.suspense.vnode.el=r.el=i,t=r),r===t)(t=e.vnode).el=i,e=e.parent;else break}n&&n.activeBranch===t&&(n.vnode.el=i)}const hp={},pp=()=>Object.create(hp),mp=t=>Object.getPrototypeOf(t)===hp;function F_(t,e,n,i=!1){const r={},s=pp();t.propsDefaults=Object.create(null),gp(t,e,r,s);for(const o in t.propsOptions[0])o in r||(r[o]=void 0);n?t.props=i?r:Wg(r):t.type.props?t.props=r:t.props=s,t.attrs=s}function B_(t,e,n,i){const{props:r,attrs:s,vnode:{patchFlag:o}}=t,a=nt(r),[l]=t.propsOptions;let c=!1;if((i||o>0)&&!(o&16)){if(o&8){const u=t.vnode.dynamicProps;for(let f=0;f<u.length;f++){let h=u[f];if(ba(t.emitsOptions,h))continue;const m=e[h];if(l)if(Qe(s,h))m!==s[h]&&(s[h]=m,c=!0);else{const v=Mn(h);r[v]=Kl(l,a,v,m,t,!1)}else m!==s[h]&&(s[h]=m,c=!0)}}}else{gp(t,e,r,s)&&(c=!0);let u;for(const f in a)(!e||!Qe(e,f)&&((u=yr(f))===f||!Qe(e,u)))&&(l?n&&(n[f]!==void 0||n[u]!==void 0)&&(r[f]=Kl(l,a,f,void 0,t,!0)):delete r[f]);if(s!==a)for(const f in s)(!e||!Qe(e,f))&&(delete s[f],c=!0)}c&&ni(t.attrs,"set","")}function gp(t,e,n,i){const[r,s]=t.propsOptions;let o=!1,a;if(e)for(let l in e){if(Ls(l))continue;const c=e[l];let u;r&&Qe(r,u=Mn(l))?!s||!s.includes(u)?n[u]=c:(a||(a={}))[u]=c:ba(t.emitsOptions,l)||(!(l in i)||c!==i[l])&&(i[l]=c,o=!0)}if(s){const l=nt(n),c=a||ut;for(let u=0;u<s.length;u++){const f=s[u];n[f]=Kl(r,l,f,c[f],t,!Qe(c,f))}}return o}function Kl(t,e,n,i,r,s){const o=t[n];if(o!=null){const a=Qe(o,"default");if(a&&i===void 0){const l=o.default;if(o.type!==Function&&!o.skipFactory&&Xe(l)){const{propsDefaults:c}=r;if(n in c)i=c[n];else{const u=to(r);i=c[n]=l.call(null,e),u()}}else i=l;r.ce&&r.ce._setProp(n,i)}o[0]&&(s&&!a?i=!1:o[1]&&(i===""||i===yr(n))&&(i=!0))}return i}const z_=new WeakMap;function _p(t,e,n=!1){const i=n?z_:e.propsCache,r=i.get(t);if(r)return r;const s=t.props,o={},a=[];let l=!1;if(!Xe(t)){const u=f=>{l=!0;const[h,m]=_p(f,e,!0);Pt(o,h),m&&a.push(...m)};!n&&e.mixins.length&&e.mixins.forEach(u),t.extends&&u(t.extends),t.mixins&&t.mixins.forEach(u)}if(!s&&!l)return ct(t)&&i.set(t,sr),sr;if(Ve(s))for(let u=0;u<s.length;u++){const f=Mn(s[u]);uf(f)&&(o[f]=ut)}else if(s)for(const u in s){const f=Mn(u);if(uf(f)){const h=s[u],m=o[f]=Ve(h)||Xe(h)?{type:h}:Pt({},h),v=m.type;let x=!1,p=!0;if(Ve(v))for(let d=0;d<v.length;++d){const b=v[d],S=Xe(b)&&b.name;if(S==="Boolean"){x=!0;break}else S==="String"&&(p=!1)}else x=Xe(v)&&v.name==="Boolean";m[0]=x,m[1]=p,(x||Qe(m,"default"))&&a.push(f)}}const c=[o,a];return ct(t)&&i.set(t,c),c}function uf(t){return t[0]!=="$"&&!Ls(t)}const cu=t=>t==="_"||t==="_ctx"||t==="$stable",uu=t=>Ve(t)?t.map(Ln):[Ln(t)],H_=(t,e,n)=>{if(e._n)return e;const i=i_((...r)=>uu(e(...r)),n);return i._c=!1,i},vp=(t,e,n)=>{const i=t._ctx;for(const r in t){if(cu(r))continue;const s=t[r];if(Xe(s))e[r]=H_(r,s,i);else if(s!=null){const o=uu(s);e[r]=()=>o}}},xp=(t,e)=>{const n=uu(e);t.slots.default=()=>n},Sp=(t,e,n)=>{for(const i in e)(n||!cu(i))&&(t[i]=e[i])},k_=(t,e,n)=>{const i=t.slots=pp();if(t.vnode.shapeFlag&32){const r=e._;r?(Sp(i,e,n),n&&wh(i,"_",r,!0)):vp(e,i)}else e&&xp(t,e)},V_=(t,e,n)=>{const{vnode:i,slots:r}=t;let s=!0,o=ut;if(i.shapeFlag&32){const a=e._;a?n&&a===1?s=!1:Sp(r,e,n):(s=!e.$stable,vp(e,r)),o=e}else e&&(xp(t,e),o={default:1});if(s)for(const a in r)!cu(a)&&o[a]==null&&delete r[a]},Vt=j_;function G_(t){return W_(t)}function W_(t,e){const n=xa();n.__VUE__=!0;const{insert:i,remove:r,patchProp:s,createElement:o,createText:a,createComment:l,setText:c,setElementText:u,parentNode:f,nextSibling:h,setScopeId:m=Fn,insertStaticContent:v}=t,x=(A,P,k,w=null,te=null,Y=null,re=void 0,q=null,ie=!!P.dynamicChildren)=>{if(A===P)return;A&&!_s(A,P)&&(w=_e(A),Be(A,te,Y,!0),A=null),P.patchFlag===-2&&(ie=!1,P.dynamicChildren=null),P.dynamicChildren&&A&&A.dynamicChildren&&A.dynamicChildren.hasOnce&&(P.dynamicChildren===sr&&(P.dynamicChildren=[]),P.dynamicChildren.hasOnce=!0);const{type:H,ref:y,shapeFlag:_}=P;switch(H){case Ta:p(A,P,k,w);break;case wn:d(A,P,k,w);break;case Ya:A==null&&b(P,k,w,re);break;case it:J(A,P,k,w,te,Y,re,q,ie);break;default:_&1?O(A,P,k,w,te,Y,re,q,ie):_&6?W(A,P,k,w,te,Y,re,q,ie):(_&64||_&128)&&H.process(A,P,k,w,te,Y,re,q,ie,ze)}y!=null&&te?Ns(y,A&&A.ref,Y,P||A,!P):y==null&&A&&A.ref!=null&&Ns(A.ref,null,Y,A,!0)},p=(A,P,k,w)=>{if(A==null)i(P.el=a(P.children),k,w);else{const te=P.el=A.el;P.children!==A.children&&c(te,P.children)}},d=(A,P,k,w)=>{A==null?i(P.el=l(P.children||""),k,w):P.el=A.el},b=(A,P,k,w)=>{[A.el,A.anchor]=v(A.children,P,k,w,A.el,A.anchor)},S=({el:A,anchor:P},k,w)=>{let te;for(;A&&A!==P;)te=h(A),i(A,k,w),A=te;i(P,k,w)},g=({el:A,anchor:P})=>{let k;for(;A&&A!==P;)k=h(A),r(A),A=k;r(P)},O=(A,P,k,w,te,Y,re,q,ie)=>{if(P.type==="svg"?re="svg":P.type==="math"&&(re="mathml"),A==null)R(P,k,w,te,Y,re,q,ie);else{const H=A.el&&A.el._isVueCE?A.el:null;try{H&&H._beginPatch(),T(A,P,te,Y,re,q,ie)}finally{H&&H._endPatch()}}},R=(A,P,k,w,te,Y,re,q)=>{let ie,H;const{props:y,shapeFlag:_,transition:U,dirs:N}=A;if(ie=A.el=o(A.type,Y,y&&y.is,y),_&8?u(ie,A.children):_&16&&I(A.children,ie,null,w,te,ja(A,Y),re,q),N&&Xi(A,null,w,"created"),D(ie,A,A.scopeId,re,w),y){for(const X in y)X!=="value"&&!Ls(X)&&s(ie,X,null,y[X],Y,w);"value"in y&&s(ie,"value",null,y.value,Y),(H=y.onVnodeBeforeMount)&&Cn(H,w,A)}N&&Xi(A,null,w,"beforeMount");const G=X_(te,U);G?U.beforeEnter(ie):U&&!U.persisted&&(ie[q_]=!0),i(ie,P,k),((H=y&&y.onVnodeMounted)||G||N)&&Vt(()=>{try{H&&Cn(H,w,A),G&&U.enter(ie),N&&Xi(A,null,w,"mounted")}finally{}},te)},D=(A,P,k,w,te)=>{if(k&&m(A,k),w)for(let Y=0;Y<w.length;Y++)m(A,w[Y]);if(te){let Y=te.subTree;if(P===Y||Ep(Y.type)&&(Y.ssContent===P||Y.ssFallback===P)){const re=te.vnode;D(A,re,re.scopeId,re.slotScopeIds,te.parent)}}},I=(A,P,k,w,te,Y,re,q,ie=0)=>{for(let H=ie;H<A.length;H++){const y=A[H]=q?ti(A[H]):Ln(A[H]);x(null,y,P,k,w,te,Y,re,q)}},T=(A,P,k,w,te,Y,re)=>{const q=P.el=A.el;let{patchFlag:ie,dynamicChildren:H,dirs:y}=P;ie|=A.patchFlag&16;const _=A.props||ut,U=P.props||ut;let N;if(k&&$i(k,!1),(N=U.onVnodeBeforeUpdate)&&Cn(N,k,P,A),y&&Xi(P,A,k,"beforeUpdate"),k&&$i(k,!0),H&&(!A.dynamicChildren||A.dynamicChildren.length!==H.length)&&(ie=0,re=!1,H=null),(_.innerHTML&&U.innerHTML==null||_.textContent&&U.textContent==null)&&u(q,""),H?E(A.dynamicChildren,H,q,k,w,ja(P,te),Y):re||V(A,P,q,null,k,w,ja(P,te),Y,!1),ie>0){if(ie&16)L(q,_,U,k,te);else if(ie&2&&_.class!==U.class&&s(q,"class",null,U.class,te),ie&4&&s(q,"style",_.style,U.style,te),ie&8){const G=P.dynamicProps;for(let X=0;X<G.length;X++){const de=G[X],ue=_[de],ge=U[de];(ge!==ue||de==="value")&&s(q,de,ue,ge,te,k)}}ie&1&&A.children!==P.children&&u(q,P.children)}else!re&&H==null&&L(q,_,U,k,te);((N=U.onVnodeUpdated)||y)&&Vt(()=>{N&&Cn(N,k,P,A),y&&Xi(P,A,k,"updated")},w)},E=(A,P,k,w,te,Y,re)=>{for(let q=0;q<P.length;q++){const ie=A[q],H=P[q],y=ie.el||zs(ie),_=y&&(ie.type===it||!_s(ie,H)||ie.shapeFlag&198)?f(y):k;x(ie,H,_,null,w,te,Y,re,!0)}},L=(A,P,k,w,te)=>{if(P!==k){if(P!==ut)for(const Y in P)!Ls(Y)&&!(Y in k)&&s(A,Y,P[Y],null,te,w);for(const Y in k){if(Ls(Y))continue;const re=k[Y],q=P[Y];re!==q&&Y!=="value"&&s(A,Y,q,re,te,w)}"value"in k&&s(A,"value",P.value,k.value,te)}},J=(A,P,k,w,te,Y,re,q,ie)=>{const H=P.el=A?A.el:a(""),y=P.anchor=A?A.anchor:a("");let{patchFlag:_,dynamicChildren:U,slotScopeIds:N}=P;N&&(q=q?q.concat(N):N),A==null?(i(H,k,w),i(y,k,w),I(P.children||[],k,y,te,Y,re,q,ie)):_>0&&_&64&&U&&A.dynamicChildren&&A.dynamicChildren.length===U.length?(E(A.dynamicChildren,U,k,te,Y,re,q),(P.key!=null||te&&P===te.subTree)&&yp(A,P,!0)):V(A,P,k,y,te,Y,re,q,ie)},W=(A,P,k,w,te,Y,re,q,ie)=>{P.slotScopeIds=q,A==null?P.shapeFlag&512?te.ctx.activate(P,k,w,re,ie):se(P,k,w,te,Y,re,ie):ae(A,P,ie)},se=(A,P,k,w,te,Y,re)=>{const q=A.component=tv(A,w,te);if(au(A)&&(q.ctx.renderer=ze),iv(q,!1,re),q.asyncDep){if(te&&te.registerDep(q,Z,re,Y),!A.el){const ie=q.subTree=xt(wn);d(null,ie,P,k),A.placeholder=ie.el}}else Z(q,A,P,k,te,Y,re)},ae=(A,P,k)=>{const w=P.component=A.component;if(O_(A,P,k))if(w.asyncDep&&!w.asyncResolved){P.el=A.el,P.placeholder=A.placeholder,ee(w,P,k);return}else w.next=P,w.update();else P.el=A.el,P.placeholder=A.placeholder,w.vnode=P},Z=(A,P,k,w,te,Y,re)=>{const q=()=>{if(A.isMounted){let{next:_,bu:U,u:N,parent:G,vnode:X}=A;{const ce=Mp(A);if(ce){_&&(_.el=X.el,ee(A,_,re)),ce.asyncDep.then(()=>{const ye=()=>{A.job.flags&8||(te&&te.pendingBranch?Vt(ye,te):H())};ye.flags=48,Vt(ye,te)});return}}let de=_,ue;$i(A,!1),_?(_.el=X.el,ee(A,_,re)):_=X,U&&Vo(U),(ue=_.props&&_.props.onVnodeBeforeUpdate)&&Cn(ue,G,_,X),$i(A,!0);const ge=lf(A),He=A.subTree;A.subTree=ge,x(He,ge,f(He.el||zs(He)),_e(He),A,te,Y),_.el=ge.el,de===null&&N_(A,ge.el),N&&Vt(N,te),(ue=_.props&&_.props.onVnodeUpdated)&&Vt(()=>Cn(ue,G,_,X),te)}else{let _;const{el:U,props:N}=P,{bm:G,m:X,parent:de,root:ue,type:ge}=A,He=Fs(P);$i(A,!1),G&&Vo(G),!He&&(_=N&&N.onVnodeBeforeMount)&&Cn(_,de,P),$i(A,!0);{ue.ce&&ue.ce._hasShadowRoot()&&ue.ce._injectChildStyle(ge,A.parent?A.parent.type:void 0);const ce=A.subTree=lf(A);x(null,ce,k,w,A,te,Y),P.el=ce.el}if(X&&Vt(X,te),!He&&(_=N&&N.onVnodeMounted)){const ce=P;Vt(()=>Cn(_,de,ce),te)}(P.shapeFlag&256||de&&Fs(de.vnode)&&de.vnode.shapeFlag&256)&&A.a&&Vt(A.a,te),A.isMounted=!0,P=k=w=null}};A.scope.on();const ie=A.effect=new Uh(q);A.scope.off();const H=A.update=ie.run.bind(ie),y=A.job=ie.runIfDirty.bind(ie);y.i=A,y.id=A.uid,ie.scheduler=()=>ou(y),$i(A,!0),H()},ee=(A,P,k)=>{P.component=A;const w=A.vnode.props;A.vnode=P,A.next=null,B_(A,P.props,w,k),V_(A,P.children,k),kn(),Jh(A),Vn()},V=(A,P,k,w,te,Y,re,q,ie=!1)=>{const H=A&&A.children,y=A?A.shapeFlag:0,_=P.children,{patchFlag:U,shapeFlag:N}=P;if(U>0){if(U&128){ve(H,_,k,w,te,Y,re,q,ie);return}else if(U&256){pe(H,_,k,w,te,Y,re,q,ie);return}}N&8?(y&16&&Ee(H,te,Y),_!==H&&u(k,_)):y&16?N&16?ve(H,_,k,w,te,Y,re,q,ie):Ee(H,te,Y,!0):(y&8&&u(k,""),N&16&&I(_,k,w,te,Y,re,q,ie))},pe=(A,P,k,w,te,Y,re,q,ie)=>{A=A||sr,P=P||sr;const H=A.length,y=P.length,_=Math.min(H,y);let U;for(U=0;U<_;U++){const N=P[U]=ie?ti(P[U]):Ln(P[U]);x(A[U],N,k,null,te,Y,re,q,ie)}H>y?Ee(A,te,Y,!0,!1,_):I(P,k,w,te,Y,re,q,ie,_)},ve=(A,P,k,w,te,Y,re,q,ie)=>{let H=0;const y=P.length;let _=A.length-1,U=y-1;for(;H<=_&&H<=U;){const N=A[H],G=P[H]=ie?ti(P[H]):Ln(P[H]);if(_s(N,G))x(N,G,k,null,te,Y,re,q,ie);else break;H++}for(;H<=_&&H<=U;){const N=A[_],G=P[U]=ie?ti(P[U]):Ln(P[U]);if(_s(N,G))x(N,G,k,null,te,Y,re,q,ie);else break;_--,U--}if(H>_){if(H<=U){const N=U+1,G=N<y?P[N].el:w;for(;H<=U;)x(null,P[H]=ie?ti(P[H]):Ln(P[H]),k,G,te,Y,re,q,ie),H++}}else if(H>U)for(;H<=_;)Be(A[H],te,Y,!0),H++;else{const N=H,G=H,X=new Map;for(H=G;H<=U;H++){const Pe=P[H]=ie?ti(P[H]):Ln(P[H]);Pe.key!=null&&X.set(Pe.key,H)}let de,ue=0;const ge=U-G+1;let He=!1,ce=0;const ye=new Array(ge);for(H=0;H<ge;H++)ye[H]=0;for(H=N;H<=_;H++){const Pe=A[H];if(ue>=ge){Be(Pe,te,Y,!0);continue}let Se;if(Pe.key!=null)Se=X.get(Pe.key);else for(de=G;de<=U;de++)if(ye[de-G]===0&&_s(Pe,P[de])){Se=de;break}Se===void 0?Be(Pe,te,Y,!0):(ye[Se-G]=H+1,Se>=ce?ce=Se:He=!0,x(Pe,P[Se],k,null,te,Y,re,q,ie),ue++)}const ke=He?$_(ye):sr;for(de=ke.length-1,H=ge-1;H>=0;H--){const Pe=G+H,Se=P[Pe],Je=P[Pe+1],We=Pe+1<y?Je.el||zs(Je):w;ye[H]===0?x(null,Se,k,We,te,Y,re,q,ie):He&&(de<0||H!==ke[de]?Re(Se,k,We,2):de--)}}},Re=(A,P,k,w,te=null)=>{const{el:Y,type:re,transition:q,children:ie,shapeFlag:H}=A;if(H&6){Re(A.component.subTree,P,k,w);return}if(H&128){A.suspense.move(P,k,w);return}if(H&64){re.move(A,P,k,ze);return}if(re===it){i(Y,P,k);for(let _=0;_<ie.length;_++)Re(ie[_],P,k,w);i(A.anchor,P,k);return}if(re===Ya){S(A,P,k);return}if(w!==2&&H&1&&q)if(w===0)q.persisted&&!Y[$a]?i(Y,P,k):(q.beforeEnter(Y),i(Y,P,k),Vt(()=>q.enter(Y),te));else{const{leave:_,delayLeave:U,afterLeave:N}=q,G=()=>{A.ctx.isUnmounted?r(Y):i(Y,P,k)},X=()=>{const de=Y._isLeaving||!!Y[$a];Y._isLeaving&&Y[$a](!0),q.persisted&&!de?G():_(Y,()=>{G(),N&&N()})};U?U(Y,G,X):X()}else i(Y,P,k)},Be=(A,P,k,w=!1,te=!1)=>{const{type:Y,props:re,ref:q,children:ie,dynamicChildren:H,shapeFlag:y,patchFlag:_,dirs:U,cacheIndex:N,memo:G}=A;if((_===-2||H&&H.hasOnce)&&(te=!1),q!=null&&(kn(),Ns(q,null,k,A,!0),Vn()),N!=null&&(!A.ctx||A.ctx===P)&&(P.renderCache[N]=void 0),y&256&&P.ctx.deactivate(A))return;const X=y&1&&U,de=!Fs(A);let ue;if(de&&(ue=re&&re.onVnodeBeforeUnmount)&&Cn(ue,P,A),y&6)fe(A.component,k,w);else{if(y&128){A.suspense.unmount(k,w);return}X&&Xi(A,null,P,"beforeUnmount"),y&64?A.type.remove(A,P,k,ze,w):H&&!H.hasOnce&&(Y!==it||_>0&&_&64)?Ee(H,P,k,!1,!0):(Y===it&&_&384||!te&&y&16)&&Ee(ie,P,k),w&&Ke(A)}const ge=G!=null&&N==null;(de&&(ue=re&&re.onVnodeUnmounted)||X||ge)&&Vt(()=>{ue&&Cn(ue,P,A),X&&Xi(A,null,P,"unmounted"),ge&&(A.el=null)},k)},Ke=A=>{const{type:P,el:k,anchor:w,transition:te}=A,Y=P===it;if(Y&&!te){Q(k,w);return}if(P===Ya){g(A),te&&!te.persisted&&te.afterLeave&&te.afterLeave();return}const re=Y?$l(A):A,q=()=>{Y?f(k)&&Q(k,w):r(k),te&&!te.persisted&&te.afterLeave&&te.afterLeave()};if(re&&re.shapeFlag&1&&te&&!te.persisted){const{leave:ie,delayLeave:H}=te,y=re.el,_=()=>ie(y,q);H?H(y,q,_):_()}else q()},Q=(A,P)=>{let k;for(;A!==P;)k=h(A),r(A),A=k;r(P)},fe=(A,P,k)=>{const{bum:w,scope:te,job:Y,subTree:re,um:q,m:ie,a:H}=A;ff(ie),ff(H),w&&Vo(w),te.stop(),Y?(Y.flags|=8,Be(re,A,P,k)):re&&(re.transition=A.vnode.transition,Be(re,A,P,k)),q&&Vt(q,P);const y=()=>{A.isUnmounted=!0};y.flags=16,Vt(y,P)},Ee=(A,P,k,w=!1,te=!1,Y=0)=>{for(let re=Y;re<A.length;re++)Be(A[re],P,k,w,te)},_e=A=>{if(A.shapeFlag&6)return _e(A.component.subTree);if(A.shapeFlag&128)return A.suspense.next();const P=h(A.anchor||A.el),k=P&&P[l_];return k?h(k):P},Fe=(A,P,k)=>{const w=A&&P._vnode?void 0:A&&A.component?A.component.uid:ev();n_(()=>{A==null?P._vnode&&Be(P._vnode,null,null,!0):x(P._vnode||null,A,P,null,null,null,k),P._vnode=A},w)},ze={p:x,um:Be,m:Re,r:Ke,mt:se,mc:I,pc:V,pbc:E,n:_e,o:t};return{render:Fe,hydrate:void 0,createApp:C_(Fe)}}function ja({type:t,props:e},n){return n==="svg"&&t==="foreignObject"||n==="mathml"&&t==="annotation-xml"&&e&&e.encoding&&e.encoding.includes("html")?void 0:n}function $i({effect:t,job:e},n){n?(t.flags|=32,e.flags|=4):(t.flags&=-33,e.flags&=-5)}function X_(t,e){return(!t||t&&!t.pendingBranch)&&e&&!e.persisted}function yp(t,e,n=!1){const i=t.children,r=e.children;if(Ve(i)&&Ve(r))for(let s=0;s<i.length;s++){const o=i[s];let a=r[s];a.shapeFlag&1&&!a.dynamicChildren&&((a.patchFlag<=0||a.patchFlag===32)&&(a=r[s]=ti(r[s]),a.el=o.el),!n&&a.patchFlag!==-2&&yp(o,a)),a.type===Ta&&(a.patchFlag===-1&&(a=r[s]=ti(a)),a.el=o.el),a.type===wn&&!a.el&&(a.el=o.el)}}function $_(t){const e=t.slice(),n=[0];let i,r,s,o,a;const l=t.length;for(i=0;i<l;i++){const c=t[i];if(c!==0){if(r=n[n.length-1],t[r]<c){e[i]=r,n.push(i);continue}for(s=0,o=n.length-1;s<o;)a=s+o>>1,t[n[a]]<c?s=a+1:o=a;c<t[n[s]]&&(s>0&&(e[i]=n[s-1]),n[s]=i)}}for(s=n.length,o=n[s-1];s-- >0;)n[s]=o,o=e[o];return n}function Mp(t){const e=t.subTree.component;if(e)return e.asyncDep&&!e.asyncResolved?e:Mp(e)}function ff(t){if(t)for(let e=0;e<t.length;e++)t[e].flags|=8}function zs(t){if(t.placeholder)return t.placeholder;const e=t.component;if(e)return zs(e.subTree);const n=t.suspense;return n&&n.activeBranch?zs(n.activeBranch):null}const Ep=t=>t.__isSuspense,q_=Symbol("_deferredEnter");function j_(t,e){e&&e.pendingBranch?Ve(t)?e.effects.push(...t):e.effects.push(t):t_(t)}const it=Symbol.for("v-fgt"),Ta=Symbol.for("v-txt"),wn=Symbol.for("v-cmt"),Ya=Symbol.for("v-stc"),fr=[];let nn=null;function Ce(t=!1){fr.push(nn=t?null:[])}function bp(){fr.pop(),nn=fr[fr.length-1]||null}let Ws=1;function df(t,e=!1){Ws+=t,t<0&&nn&&e&&(nn.hasOnce=!0)}function Tp(t){return t.dynamicChildren=Ws>0?nn||sr:null,bp(),Ws>0&&nn&&nn.push(t),t}function Ne(t,e,n,i,r,s){return Tp(oe(t,e,n,i,r,s,!0))}function Di(t,e,n,i,r){return Tp(xt(t,e,n,i,r,!0))}function fu(t){return t?t.__v_isVNode===!0:!1}function _s(t,e){return t.type===e.type&&t.key===e.key}const Ap=({key:t})=>t??null,Xo=({ref:t,ref_key:e,ref_for:n})=>(typeof t=="number"&&(t=""+t),t!=null?yt(t)||Nt(t)||Xe(t)?{i:dn,r:t,k:e,f:!!n}:t:null);function oe(t,e=null,n=null,i=0,r=null,s=t===it?0:1,o=!1,a=!1){const l={__v_isVNode:!0,__v_skip:!0,type:t,props:e,key:e&&Ap(e),ref:e&&Xo(e),scopeId:tp,slotScopeIds:null,children:n,component:null,suspense:null,ssContent:null,ssFallback:null,dirs:null,transition:null,el:null,anchor:null,target:null,targetStart:null,targetAnchor:null,staticCount:0,shapeFlag:s,patchFlag:i,dynamicProps:r,dynamicChildren:null,appContext:null,ctx:dn};return a?(la(l,n),s&128&&t.normalize(l)):n&&(l.shapeFlag|=yt(n)?8:16),Ws>0&&!o&&nn&&(l.patchFlag>0||s&6)&&l.patchFlag!==32&&nn.push(l),l}const xt=Y_;function Y_(t,e=null,n=null,i=0,r=null,s=!1){if((!t||t===y_)&&(t=wn),fu(t)){const a=Kr(t,e,!0);return n&&la(a,n),Ws>0&&!s&&nn&&(a.shapeFlag&6?nn[nn.indexOf(t)]=a:nn.push(a)),a.patchFlag=-2,a}if(av(t)&&(t=t.__vccOpts),e){e=K_(e);let{class:a,style:l}=e;a&&!yt(a)&&(e.class=fn(a)),ct(l)&&(su(l)&&!Ve(l)&&(l=Pt({},l)),e.style=ss(l))}const o=yt(t)?1:Ep(t)?128:Ma(t)?64:ct(t)?4:Xe(t)?2:0;return oe(t,e,n,i,r,o,s,!0)}function K_(t){return t?su(t)?Pt({},t):mp(t)?Pt({},t[Pp]||t):t:null}function Kr(t,e,n=!1,i=!1){const{props:r,ref:s,patchFlag:o,children:a,transition:l}=t,c=e?J_(r||{},e):r,u={__v_isVNode:!0,__v_skip:!0,type:t.type,props:c,key:c&&Ap(c),ref:e&&e.ref?n&&s?Ve(s)?s.concat(Xo(e)):[s,Xo(e)]:Xo(e):s,scopeId:t.scopeId,slotScopeIds:t.slotScopeIds,children:a,target:t.target,targetStart:t.targetStart,targetAnchor:t.targetAnchor,staticCount:t.staticCount,shapeFlag:t.shapeFlag,patchFlag:e&&t.type!==it?o===-1?16:o|16:o,dynamicProps:t.dynamicProps,dynamicChildren:t.dynamicChildren,appContext:t.appContext,dirs:t.dirs,transition:l,component:t.component,suspense:t.suspense,ssContent:t.ssContent&&Kr(t.ssContent),ssFallback:t.ssFallback&&Kr(t.ssFallback),placeholder:t.placeholder,el:t.el,anchor:t.anchor,ctx:t.ctx,ce:t.ce,cacheIndex:t.cacheIndex};return l&&i&&Os(u,l.clone(u)),u}function Z_(t=" ",e=0){return xt(Ta,null,t,e)}function pr(t="",e=!1){return e?(Ce(),Di(wn,null,t)):xt(wn,null,t)}function Ln(t){return t==null||typeof t=="boolean"?xt(wn):Ve(t)?xt(it,null,t.slice()):fu(t)?ti(t):xt(Ta,null,String(t))}function ti(t){return t.el===null&&t.patchFlag!==-1||t.memo?t:Kr(t)}function la(t,e){let n=0;const{shapeFlag:i}=t;if(e==null)e=null;else if(Ve(e))n=16;else if(typeof e=="object")if(i&65){const r=e.default;r&&(r._c&&(r._d=!1),la(t,r()),r._c&&(r._d=!0));return}else{n=32;const r=e._;!r&&!mp(e)?e._ctx=dn:r===3&&dn&&(dn.slots._===1?e._=1:(e._=2,t.patchFlag|=1024))}else if(Xe(e)){if(i&65){la(t,{default:e});return}e={default:e,_ctx:dn},n=32}else e=String(e),i&64?(n=16,e=[Z_(e)]):n=8;t.children=e,t.shapeFlag|=n}function J_(...t){const e={};for(let n=0;n<t.length;n++){const i=t[n];for(const r in i)if(r==="class")e.class!==i.class&&(e.class=fn([e.class,i.class]));else if(r==="style")e.style=ss([e.style,i.style]);else if(ga(r)){const s=e[r],o=i[r];o&&s!==o&&!(Ve(s)&&s.includes(o))?e[r]=s?[].concat(s,o):o:o==null&&s==null&&!_a(r)&&(e[r]=o)}else r!==""&&(e[r]=i[r])}return e}function Cn(t,e,n,i=null){An(t,e,7,[n,i])}const Q_=cp();let wp=0;function ev(){return wp}function tv(t,e,n){const i=t.type,r=(e?e.appContext:t.appContext)||Q_,s={uid:wp++,vnode:t,type:i,parent:e,appContext:r,root:null,next:null,subTree:null,effect:null,update:null,job:null,scope:new Dh(!0),render:null,proxy:null,exposed:null,exposeProxy:null,withProxy:null,provides:e?e.provides:Object.create(r.provides),ids:e?e.ids:["",0,0],accessCache:null,renderCache:[],components:null,directives:null,propsOptions:_p(i,r),emitsOptions:up(i,r),emit:null,emitted:null,propsDefaults:ut,inheritAttrs:i.inheritAttrs,ctx:ut,data:ut,props:ut,attrs:ut,slots:ut,refs:ut,setupState:ut,setupContext:null,suspense:n,suspenseId:n?n.pendingId:0,asyncDep:null,asyncResolved:!1,isMounted:!1,isUnmounted:!1,isDeactivated:!1,bc:null,c:null,bm:null,m:null,bu:null,u:null,um:null,bum:null,da:null,a:null,rtg:null,rtc:null,ec:null,sp:null};return s.ctx={_:s},s.root=e?e.root:s,s.emit=D_.bind(null,s),t.ce&&t.ce(s),s}let $t=null;const nv=()=>$t||dn;let ca,Xs;{const t=xa(),e=(n,i)=>{let r;return(r=t[n])||(r=t[n]=[]),r.push(i),s=>{r.length>1?r.forEach(o=>o(s)):r[0](s)}};ca=e("__VUE_INSTANCE_SETTERS__",n=>$t=n),Xs=e("__VUE_SSR_SETTERS__",n=>$s=n)}const to=t=>{const e=$t;return ca(t),t.scope.on(),()=>{t.scope.off(),ca(e)}},hf=()=>{$t&&$t.scope.off(),ca(null)};function Rp(t){return t.vnode.shapeFlag&4}let $s=!1;function iv(t,e=!1,n=!1){e&&Xs(e);const{props:i,children:r}=t.vnode,s=Rp(t);F_(t,i,s,e),k_(t,r,n||e);const o=s?rv(t,e):void 0;return e&&Xs(!1),o}function rv(t,e){const n=t.type;t.accessCache=Object.create(null),t.proxy=new Proxy(t.ctx,M_);const{setup:i}=n;if(i){kn();const r=t.setupContext=i.length>1?ov(t):null,s=to(t),o=eo(i,t,0,[t.props,r]),a=Eh(o);if(Vn(),s(),(a||t.sp)&&!Fs(t)&&sp(t),a){if(o.then(hf,hf),e)return o.then(l=>{Xs(!0);try{pf(t,l,e)}finally{Xs(!1)}}).catch(l=>{ya(l,t,0,void 0,!0),t.ssrRender=(c,u)=>u("<!---->")});t.asyncDep=o}else pf(t,o)}else Cp(t)}function pf(t,e,n){Xe(e)?t.type.__ssrInlineRender?t.ssrRender=e:t.render=e:ct(e)&&(t.setupState=jh(e)),Cp(t)}function Cp(t,e,n){const i=t.type;t.render||(t.render=i.render||Fn);{const r=to(t);kn();try{E_(t)}finally{Vn(),r()}}}const Pp=Symbol(),sv={get(t,e){return Ot(t,"get",""),e===Pp?t:t[e]}};function ov(t){const e=n=>{t.exposed=n||{}};return{attrs:new Proxy(t.attrs,sv),slots:t.slots,emit:t.emit,expose:e}}function Aa(t){return t.exposed?t.exposeProxy||(t.exposeProxy=new Proxy(jh(Xg(t.exposed)),{get(e,n){if(n in e)return e[n];if(n in Bs)return Bs[n](t)},has(e,n){return n in e||n in Bs}})):t.proxy}function av(t){return Xe(t)&&"__vccOpts"in t}const Ht=(t,e)=>Kg(t,e,$s),lv="3.5.47";/**
* @vue/runtime-dom v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/let Zl;const mf=typeof window<"u"&&window.trustedTypes;if(mf)try{Zl=mf.createPolicy("vue",{createHTML:t=>t})}catch{}const Dp=Zl?t=>Zl.createHTML(t):t=>t,cv="http://www.w3.org/2000/svg",uv="http://www.w3.org/1998/Math/MathML",Qn=typeof document<"u"?document:null,gf=Qn&&Qn.createElement("template"),fv={insert:(t,e,n)=>{e.insertBefore(t,n||null)},remove:t=>{const e=t.parentNode;e&&e.removeChild(t)},createElement:(t,e,n,i)=>{const r=e==="svg"?Qn.createElementNS(cv,t):e==="mathml"?Qn.createElementNS(uv,t):n?Qn.createElement(t,{is:n}):Qn.createElement(t);return t==="select"&&i&&i.multiple!=null&&r.setAttribute("multiple",i.multiple),r},createText:t=>Qn.createTextNode(t),createComment:t=>Qn.createComment(t),setText:(t,e)=>{t.nodeValue=e},setElementText:(t,e)=>{t.textContent=e},parentNode:t=>t.parentNode,nextSibling:t=>t.nextSibling,querySelector:t=>Qn.querySelector(t),setScopeId(t,e){t.setAttribute(e,"")},insertStaticContent(t,e,n,i,r,s){const o=n?n.previousSibling:e.lastChild;if(r&&(r===s||r.nextSibling))for(;e.insertBefore(r.cloneNode(!0),n),!(r===s||!(r=r.nextSibling)););else{gf.innerHTML=Dp(i==="svg"?`<svg>${t}</svg>`:i==="mathml"?`<math>${t}</math>`:t);const a=gf.content;if(i==="svg"||i==="mathml"){const l=a.firstChild;for(;l.firstChild;)a.appendChild(l.firstChild);a.removeChild(l)}e.insertBefore(a,n)}return[o?o.nextSibling:e.firstChild,n?n.previousSibling:e.lastChild]}},dv=Symbol("_vtc");function hv(t,e,n){const i=t[dv];i&&(e=(e?[e,...i]:[...i]).join(" ")),e==null?t.removeAttribute("class"):n?t.setAttribute("class",e):t.className=e}const _f=Symbol("_vod"),pv=Symbol("_vsh"),mv=Symbol(""),gv=/(?:^|;)\s*display\s*:/;function _v(t,e,n){const i=t.style,r=yt(n);let s=!1;if(n&&!r){if(e)if(yt(e))for(const o of e.split(";")){const a=o.slice(0,o.indexOf(":")).trim();n[a]==null&&Cs(i,a,"")}else for(const o in e)n[o]==null&&Cs(i,o,"");for(const o in n){o==="display"&&(s=!0);const a=n[o];a!=null?xv(t,o,!yt(e)&&e?e[o]:void 0,a)||Cs(i,o,a):Cs(i,o,"")}}else if(r){if(e!==n){const o=i[mv];o&&(n+=";"+o),i.cssText=n,s=gv.test(n)}}else e&&t.removeAttribute("style");_f in t&&((!r||e!==n)&&(t[_f]=s?i.display:""),t[pv]&&(i.display="none"))}const go=/\s*!important$/;function Cs(t,e,n){if(Ve(n))n.forEach(i=>Cs(t,e,i));else if(n==null&&(n=""),e.startsWith("--"))go.test(n)?t.setProperty(e,n.replace(go,""),"important"):t.setProperty(e,n);else{const i=vv(t,e);go.test(n)?t.setProperty(yr(i),n.replace(go,""),"important"):t[i]=n}}const vf=["Webkit","Moz","ms"],Ka={};function vv(t,e){const n=Ka[e];if(n)return n;let i=Mn(e);if(i!=="filter"&&i in t)return Ka[e]=i;i=Ah(i);for(let r=0;r<vf.length;r++){const s=vf[r]+i;if(s in t)return Ka[e]=s}return e}function xv(t,e,n,i){return t.tagName==="TEXTAREA"&&(e==="width"||e==="height")&&yt(i)&&n===i}const xf="http://www.w3.org/1999/xlink";function Sf(t,e,n,i,r,s=Mg(e)){i&&e.startsWith("xlink:")?n==null?t.removeAttributeNS(xf,e.slice(6,e.length)):t.setAttributeNS(xf,e,n):n==null||s&&!Rh(n)?t.removeAttribute(e):t.setAttribute(e,s?"":Hn(n)?String(n):n)}function yf(t,e,n,i,r){if(e==="innerHTML"||e==="textContent"){n!=null&&(t[e]=e==="innerHTML"?Dp(n):n);return}const s=t.tagName;if(e==="value"&&s!=="PROGRESS"&&!s.includes("-")){const a=s==="OPTION"?t.getAttribute("value")||"":t.value,l=n==null?t.type==="checkbox"?"on":"":String(n);(a!==l||!("_value"in t))&&(t.value=l),n==null&&t.removeAttribute(e),t._value=n;return}let o=!1;if(n===""||n==null){const a=typeof t[e];a==="boolean"?n=Rh(n):n==null&&a==="string"?(n="",o=!0):a==="number"&&(n=0,o=!0)}try{t[e]=n}catch{}o&&t.removeAttribute(r||e)}function nr(t,e,n,i){t.addEventListener(e,n,i)}function Sv(t,e,n,i){t.removeEventListener(e,n,i)}const Mf=Symbol("_vei");function yv(t,e,n,i,r=null){const s=t[Mf]||(t[Mf]={}),o=s[e];if(i&&o)o.value=i;else{const[a,l]=bv(e);if(i){const c=s[e]=wv(i,r);nr(t,a,c,l)}else o&&(Sv(t,a,o,l),s[e]=void 0)}}const Mv=/(Once|Passive|Capture)$/,Ev=/^on:?(?:Once|Passive|Capture)$/;function bv(t){let e,n;for(;(n=t.match(Mv))&&!Ev.test(t);)e||(e={}),t=t.slice(0,t.length-n[1].length),e[n[1].toLowerCase()]=!0;return[t[2]===":"?t.slice(3):yr(t.slice(2)),e]}let Za=0;const Tv=Promise.resolve(),Av=()=>Za||(Tv.then(()=>Za=0),Za=Date.now());function wv(t,e){const n=i=>{if(!i._vts)i._vts=Date.now();else if(i._vts<=n.attached)return;const r=n.value;if(Ve(r)){const s=i.stopImmediatePropagation;i.stopImmediatePropagation=()=>{s.call(i),i._stopped=!0};const o=r.slice(),a=[i];for(let l=0;l<o.length&&!i._stopped;l++){const c=o[l];c&&An(c,e,5,a)}}else An(r,e,5,[i])};return n.value=t,n.attached=Av(),n}const Ef=t=>t.charCodeAt(0)===111&&t.charCodeAt(1)===110&&t.charCodeAt(2)>96&&t.charCodeAt(2)<123,Rv=(t,e,n,i,r,s)=>{const o=r==="svg";e==="class"?hv(t,i,o):e==="style"?_v(t,n,i):ga(e)?_a(e)||yv(t,e,n,i,s):(e[0]==="."?(e=e.slice(1),!0):e[0]==="^"?(e=e.slice(1),!1):Cv(t,e,i,o))?(yf(t,e,i),!t.tagName.includes("-")&&(e==="value"||e==="checked"||e==="selected")&&Sf(t,e,i,o,s,e!=="value")):t._isVueCE&&(Pv(t,e)||t._def.__asyncLoader&&(/[A-Z]/.test(e)||!yt(i)))?yf(t,Mn(e),i,s,e):(e==="true-value"?t._trueValue=i:e==="false-value"&&(t._falseValue=i),Sf(t,e,i,o))};function Cv(t,e,n,i){if(i)return!!(e==="innerHTML"||e==="textContent"||e in t&&Ef(e)&&Xe(n));if(e==="spellcheck"||e==="draggable"||e==="translate"||e==="autocorrect"||e==="sandbox"&&t.tagName==="IFRAME"||e==="form"||e==="list"&&t.tagName==="INPUT"||e==="type"&&t.tagName==="TEXTAREA")return!1;if(e==="width"||e==="height"){const r=t.tagName;if(r==="IMG"||r==="VIDEO"||r==="CANVAS"||r==="SOURCE")return!1}return Ef(e)&&yt(n)?!1:e in t}function Pv(t,e){const n=t._def.props;if(!n)return!1;const i=Mn(e);return Array.isArray(n)?n.some(r=>Mn(r)===i):Object.keys(n).some(r=>Mn(r)===i)}const ua=t=>{const e=t.props["onUpdate:modelValue"]||!1;return Ve(e)?n=>Vo(e,n):e};function Dv(t){t.target.composing=!0}function bf(t){const e=t.target;e.composing&&(e.composing=!1,e.dispatchEvent(new Event("input")))}const or=Symbol("_assign"),_o=Symbol("_initialValue");function Ja(t,e,n){return e&&(t=t.trim()),n&&(t=Qs(t)),t}const Lv={created(t,{modifiers:{lazy:e,trim:n,number:i}},r){t.parentNode&&(t.type==="text"?t[_o]=t.defaultValue.replace(/[\r\n]/g,""):t.type==="textarea"&&(t[_o]=t.defaultValue.replace(/\r\n?/g,`
`))),t[or]=ua(r);const s=i||r.props&&r.props.type==="number";nr(t,e?"change":"input",o=>{o.target.composing||t[or](Ja(t.value,n,s))}),(n||s)&&nr(t,"change",()=>{t.value=Ja(t.value,n,s)}),e||(nr(t,"compositionstart",Dv),nr(t,"compositionend",bf),nr(t,"change",bf))},mounted(t,{value:e,modifiers:{trim:n,number:i}}){const r=e??"",s=t[_o];delete t[_o],s!==void 0&&(t.type==="text"||t.type==="textarea")&&t.value!==s?t[or](Ja(t.value,n,i)):t.value=r},beforeUpdate(t,{value:e,oldValue:n,modifiers:{lazy:i,trim:r,number:s}},o){if(t[or]=ua(o),t.composing)return;const a=(s||t.type==="number")&&!/^0\d/.test(t.value)?Qs(t.value):t.value,l=e??"";if(a===l)return;const c=t.getRootNode();(c instanceof Document||c instanceof ShadowRoot)&&c.activeElement===t&&t.type!=="range"&&(i&&e===n||r&&t.value.trim()===l)||(t.value=l)}},Uv={deep:!0,created(t,{value:e,modifiers:{number:n}},i){t._modelValue=e,nr(t,"change",()=>{const r=Array.prototype.filter.call(t.options,l=>l.selected).map(l=>n?Qs(fa(l)):fa(l)),s=t.multiple,o=s?hr(t._modelValue)?new Set(r):r:r[0],a=t._pendingValue=[s,s?Ve(o)?r.slice():r:o];try{t[or](o)}finally{Kh(()=>{t._pendingValue===a&&(t._pendingValue=void 0)})}}),t[or]=ua(i)},mounted(t,{value:e,modifiers:{number:n}}){Tf(t,e,n)},beforeUpdate(t,{value:e},n){t._modelValue=e,t[or]=ua(n)},updated(t,{value:e,modifiers:{number:n}}){const i=t._pendingValue;t._pendingValue=void 0,(!i||i[0]!==t.multiple||!Iv(e,i[1],i[0]))&&Tf(t,e,n)}};function Iv(t,e,n){if(!n||Ve(t))return Fi(t,e);if(hr(t)){if(t.size!==e.length)return!1;for(const i of e)if(!t.has(i))return!1;return!0}return!1}function Tf(t,e,n=!1){const i=t.multiple,r=Ve(e);if(!(i&&!r&&!hr(e))){for(let s=0,o=t.options.length;s<o;s++){const a=t.options[s],l=fa(a);if(i)if(r){const c=typeof l;c==="string"||c==="number"?a.selected=e.some(u=>String(u)===String(l)):a.selected=Tg(e,l)>-1}else a.selected=e.has(l)||n&&typeof l=="string"&&e.has(Qs(l));else if(Fi(fa(a),e)){t.selectedIndex!==s&&(t.selectedIndex=s);return}}!i&&t.selectedIndex!==-1&&(t.selectedIndex=-1)}}function fa(t){return"_value"in t?t._value:t.value}const Ov=Pt({patchProp:Rv},fv);let Af;function Nv(){return Af||(Af=G_(Ov))}const Fv=((...t)=>{const e=Nv().createApp(...t),{mount:n}=e;return e.mount=i=>{const r=zv(i);if(!r)return;const s=e._component;!Xe(s)&&!s.render&&!s.template&&(s.template=r.innerHTML),r.nodeType===1&&(r.textContent="");const o=n(r,!1,Bv(r));return r instanceof Element&&(r.removeAttribute("v-cloak"),r.setAttribute("data-v-app","")),o},e});function Bv(t){if(t instanceof SVGElement)return"svg";if(typeof MathMLElement=="function"&&t instanceof MathMLElement)return"mathml"}function zv(t){return yt(t)?document.querySelector(t):t}function Lp(t,e){return function(){return t.apply(e,arguments)}}const{toString:Hv}=Object.prototype,{getPrototypeOf:di}=Object,{iterator:no,toStringTag:Up}=Symbol,hi=(({hasOwnProperty:t})=>(e,n)=>t.call(e,n))(Object.prototype),Ip=t=>typeof t=="string"&&(t==="__proto__"||t==="constructor"||t==="prototype"),wa=(t,e,n)=>t===Object.prototype||!n&&e===null,kv=t=>{if(!Object.isExtensible(t))return!1;const e=Object.getOwnPropertyNames(t);return Object.getOwnPropertySymbols&&e.push(...Object.getOwnPropertySymbols(t)),e.every(n=>{if(Ip(n))return!1;const i=Object.getOwnPropertyDescriptor(t,n);return!!i&&i.configurable&&i.writable===!0})},du=(t,e)=>{let n=t;const i=[];for(;n!=null;){if(i.indexOf(n)!==-1)return!1;i.push(n);const r=di(n);if(wa(n,r,n===t))return!1;if(hi(n,e))return!0;n=r}return!1},Vv=(t,e)=>t!=null&&du(t,e)?t[e]:void 0,Gv=t=>{if(t==null||typeof t!="object"&&typeof t!="function")return t;const e=di(t);if(e===null&&kv(t))return t;const n=Object.create(null),i=Object.create(null),r=[];let s=t;for(;s!=null&&r.indexOf(s)===-1;){r.push(s);const o=s===t?e:di(s);if(wa(s,o,s===t))break;const a=Object.getOwnPropertyNames(s);Object.getOwnPropertySymbols&&a.push(...Object.getOwnPropertySymbols(s));for(const l of a)Ip(l)||hi(i,l)||(n[l]=t[l],i[l]=!0);s=o}return n},hu=(t=>e=>{const n=Hv.call(e);return t[n]||(t[n]=n.slice(8,-1).toLowerCase())})(Object.create(null)),hn=t=>(t=t.toLowerCase(),e=>hu(e)===t),Ra=t=>e=>typeof e===t,{isArray:mr}=Array,gr=Ra("undefined");function os(t){return t!==null&&!gr(t)&&t.constructor!==null&&!gr(t.constructor)&&Kt(t.constructor.isBuffer)&&t.constructor.isBuffer(t)}const Op=hn("ArrayBuffer");function Wv(t){let e;return typeof ArrayBuffer<"u"&&ArrayBuffer.isView?e=ArrayBuffer.isView(t):e=t&&t.buffer&&Op(t.buffer),e}const Xv=Ra("string"),Kt=Ra("function"),$v=Ra("number"),as=t=>t!==null&&typeof t=="object",qv=t=>t===!0||t===!1,$o=t=>{if(!as(t))return!1;const e=di(t);return(e===null||e===Object.prototype||di(e)===null)&&(wa(t,e,!0)||!hi(t,Up)&&!hi(t,no))},jv=t=>{if(!as(t)||os(t))return!1;try{return Object.keys(t).length===0&&Object.getPrototypeOf(t)===Object.prototype}catch{return!1}},Yv=hn("Date"),Kv=hn("File"),Zv=t=>!!(t&&typeof t.uri<"u"),Jv=t=>t&&typeof t.getParts<"u",Qv=hn("Blob"),e0=hn("FileList"),t0=hn("Set"),n0=t=>as(t)&&Kt(t.pipe);function i0(){return typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:typeof global<"u"?global:{}}const wf=i0(),Rf=typeof wf.FormData<"u"?wf.FormData:void 0,r0=t=>{if(!t)return!1;if(Rf&&t instanceof Rf)return!0;const e=di(t);if(!e||e===Object.prototype||!Kt(t.append))return!1;const n=hu(t);return n==="formdata"||n==="object"&&Kt(t.toString)&&t.toString()==="[object FormData]"},s0=hn("URLSearchParams"),[o0,a0,l0,c0]=["ReadableStream","Request","Response","Headers"].map(hn),u0=t=>t.trim?t.trim():t.replace(/^[\s\uFEFF\xA0]+|[\s\uFEFF\xA0]+$/g,"");function io(t,e,{allOwnKeys:n=!1}={}){if(t===null||typeof t>"u")return;let i,r;if(typeof t!="object"&&(t=[t]),mr(t))for(i=0,r=t.length;i<r;i++)e.call(null,t[i],i,t);else{if(os(t))return;const s=n?Object.getOwnPropertyNames(t):Object.keys(t),o=s.length;let a;for(i=0;i<o;i++)a=s[i],e.call(null,t[a],a,t)}}function f0(t,e){if(os(t))return null;e=e.toLowerCase();const n=Object.keys(t);let i=n.length,r;for(;i-- >0;)if(r=n[i],e===r.toLowerCase())return r;return null}const ar=typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:global,Np=t=>!gr(t)&&t!==ar;function Jl(...t){const{caseless:e,skipUndefined:n}=Np(this)&&this||{},i={},r=e?Object.create(null):null,s=(o,a)=>{if(a==="__proto__"||a==="constructor"||a==="prototype")return;let l=a;if(r&&typeof a=="string"){const u=a.toLowerCase(),f=r[u];f!==void 0&&hi(i,f)?l=f:r[u]=a}const c=hi(i,l)?i[l]:void 0;$o(c)&&$o(o)?i[l]=Jl(c,o):$o(o)?i[l]=Jl({},o):mr(o)?i[l]=o.slice():(!n||!gr(o))&&(i[l]=o)};for(let o=0,a=t.length;o<a;o++){const l=t[o];if(!l||os(l)||(io(l,s),typeof l!="object"||mr(l)||!Object.getOwnPropertySymbols))continue;const c=Object.getOwnPropertySymbols(l);for(let u=0;u<c.length;u++){const f=c[u];E0.call(l,f)&&s(l[f],f)}}return i}const d0=(t,e,n,{allOwnKeys:i}={})=>(io(e,(r,s)=>{n&&Kt(r)?Object.defineProperty(t,s,{__proto__:null,value:Lp(r,n),writable:!0,enumerable:!0,configurable:!0}):Object.defineProperty(t,s,{__proto__:null,value:r,writable:!0,enumerable:!0,configurable:!0})},{allOwnKeys:i}),t),h0=t=>(t.charCodeAt(0)===65279&&(t=t.slice(1)),t),p0=(t,e,n,i)=>{t.prototype=Object.create(e.prototype,i),Object.defineProperty(t.prototype,"constructor",{__proto__:null,value:t,writable:!0,enumerable:!1,configurable:!0}),Object.defineProperty(t,"super",{__proto__:null,value:e.prototype}),n&&Object.assign(t.prototype,n)},m0=(t,e,n,i)=>{let r,s,o;const a={};if(e=e||{},t==null)return e;do{for(r=Object.getOwnPropertyNames(t),s=r.length;s-- >0;)o=r[s],(!i||i(o,t,e))&&!a[o]&&(e[o]=t[o],a[o]=!0);t=n!==!1&&di(t)}while(t&&(!n||n(t,e))&&t!==Object.prototype);return e},g0=(t,e,n)=>{t=String(t),(n===void 0||n>t.length)&&(n=t.length),n-=e.length;const i=t.indexOf(e,n);return i!==-1&&i===n},_0=t=>{if(!t)return null;if(mr(t))return t;let e=t.length;if(!Number.isSafeInteger(e)||e<0||e>4294967295)return null;const n=new Set,i=new Set;let r=t;for(;r!=null&&n.size<e;){if(i.has(r))return null;i.add(r);const o=di(r);if(wa(r,o,r===t))break;Object.getOwnPropertyNames(r).forEach(a=>{const l=+a;Number.isInteger(l)&&l>=0&&l<e&&String(l)===a&&hi(r,a)&&n.add(l)}),r=o}if(n.size!==e)return null;const s=new Array(e);for(;e-- >0;)s[e]=t[e];return s},v0=(t=>e=>t&&e instanceof t)(typeof Uint8Array<"u"&&di(Uint8Array)),x0=(t,e)=>{const i=(t&&t[no]).call(t);let r;for(;(r=i.next())&&!r.done;){const s=r.value;e.call(t,s[0],s[1])}},S0=(t,e)=>{let n;const i=[];for(;(n=t.exec(e))!==null;)i.push(n);return i},y0=hn("HTMLFormElement"),M0=t=>t.toLowerCase().replace(/[-_\s]([a-z\d])(\w*)/g,function(n,i,r){return i.toUpperCase()+r}),{propertyIsEnumerable:E0}=Object.prototype,b0=hn("RegExp"),Fp=(t,e)=>{const n=Object.getOwnPropertyDescriptors(t),i={};io(n,(r,s)=>{let o;(o=e(r,s,t))!==!1&&(i[s]=o||r)}),Object.defineProperties(t,i)},T0=t=>{Fp(t,(e,n)=>{if(Kt(t)&&["arguments","caller","callee"].includes(n))return!1;const i=t[n];if(Kt(i)){if(e.enumerable=!1,"writable"in e){e.writable=!1;return}e.set||(e.set=()=>{throw Error("Can not rewrite read-only method '"+n+"'")})}})},A0=(t,e)=>{const n={},i=r=>{r.forEach(s=>{n[s]=!0})};return mr(t)?i(t):i(String(t).split(e)),n},w0=()=>{},R0=(t,e)=>t!=null&&Number.isFinite(t=+t)?t:e;function C0(t){return!!(t&&Kt(t.append)&&t[Up]==="FormData"&&t[no])}const P0=t=>{const e=new WeakSet,n=i=>{if(as(i)){if(e.has(i))return;if(os(i))return i;if(!("toJSON"in i)){e.add(i);let r;if(t0(i)){r=[];for(const s of i){const o=n(s);!gr(o)&&r.push(o)}}else r=mr(i)?[]:{},io(i,(s,o)=>{const a=n(s);!gr(a)&&(r[o]=a)});return e.delete(i),r}}return i};return n(t)},D0=hn("AsyncFunction"),L0=t=>t&&(as(t)||Kt(t))&&Kt(t.then)&&Kt(t.catch),Bp=((t,e)=>t?setImmediate:e?((n,i)=>(ar.addEventListener("message",({source:r,data:s})=>{r===ar&&s===n&&i.length&&i.shift()()},!1),r=>{i.push(r),ar.postMessage(n,"*")}))(`axios@${Math.random()}`,[]):n=>setTimeout(n))(typeof setImmediate=="function",Kt(ar.postMessage)),U0=typeof queueMicrotask<"u"?queueMicrotask.bind(ar):typeof process<"u"&&process.nextTick||Bp,zp=t=>t!=null&&Kt(t[no]),I0=t=>t!=null&&du(t,no)&&zp(t),C={isArray:mr,isArrayBuffer:Op,isBuffer:os,isFormData:r0,isArrayBufferView:Wv,isString:Xv,isNumber:$v,isBoolean:qv,isObject:as,isPlainObject:$o,isEmptyObject:jv,isReadableStream:o0,isRequest:a0,isResponse:l0,isHeaders:c0,isUndefined:gr,isDate:Yv,isFile:Kv,isReactNativeBlob:Zv,isReactNative:Jv,isBlob:Qv,isRegExp:b0,isFunction:Kt,isStream:n0,isURLSearchParams:s0,isTypedArray:v0,isFileList:e0,forEach:io,merge:Jl,extend:d0,trim:u0,stripBOM:h0,inherits:p0,toFlatObject:m0,kindOf:hu,kindOfTest:hn,endsWith:g0,toArray:_0,forEachEntry:x0,matchAll:S0,isHTMLForm:y0,hasOwnProperty:hi,hasOwnProp:hi,hasOwnInPrototypeChain:du,getSafeProp:Vv,toSafeFlatObject:Gv,reduceDescriptors:Fp,freezeMethods:T0,toObjectSet:A0,toCamelCase:M0,noop:w0,toFiniteNumber:R0,findKey:f0,global:ar,isContextDefined:Np,isSpecCompliantForm:C0,toJSONObject:P0,isAsyncFn:D0,isThenable:L0,setImmediate:Bp,asap:U0,isIterable:zp,isSafeIterable:I0},O0=C.toObjectSet(["age","authorization","content-length","content-type","etag","expires","from","host","if-modified-since","if-unmodified-since","last-modified","location","max-forwards","proxy-authorization","referer","retry-after","user-agent"]),N0=t=>{const e=Object.create(null);let n,i,r;return t&&t.split(`
`).forEach(function(o){r=o.indexOf(":"),n=o.substring(0,r).trim().toLowerCase(),i=o.substring(r+1).trim();const a=C.hasOwnProp(e,n);!n||a&&C.hasOwnProp(O0,n)||(n==="set-cookie"?a?e[n].push(i):e[n]=[i]:e[n]=a?e[n]+", "+i:i)}),e};function F0(t){let e=0,n=t.length;for(;e<n;){const i=t.charCodeAt(e);if(i!==9&&i!==32)break;e+=1}for(;n>e;){const i=t.charCodeAt(n-1);if(i!==9&&i!==32)break;n-=1}return e===0&&n===t.length?t:t.slice(e,n)}const B0=new RegExp("[\\u0000-\\u0008\\u000a-\\u001f\\u007f]+","g"),z0=new RegExp("[^\\u0009\\u0020-\\u007e\\u0080-\\u00ff]+","g");function pu(t,e){return C.isArray(t)?t.map(n=>pu(n,e)):F0(String(t).replace(e,""))}const H0=t=>pu(t,B0),k0=t=>pu(t,z0);function Hp(t){const e=Object.create(null);return C.forEach(t.toJSON(),(n,i)=>{e[i]=k0(n)}),e}const Cf=Symbol("internals");function vs(t){return t&&String(t).trim().toLowerCase()}function qo(t){return t===!1||t==null?t:C.isArray(t)?t.map(qo):H0(String(t))}function V0(t){const e=Object.create(null),n=/([^\s,;=]+)\s*(?:=\s*([^,;]+))?/g;let i;for(;i=n.exec(t);)e[i[1]]=i[2];return e}const G0=/^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$/;function Qa(t){let e=0,n=t.length;for(;e<n;){const i=t.charCodeAt(e);if(i!==9&&i!==32)break;e+=1}for(;n>e;){const i=t.charCodeAt(n-1);if(i!==9&&i!==32)break;n-=1}return e===0&&n===t.length?t:t.slice(e,n)}function W0(t){const e=t.length-1;if(e<1||t.charCodeAt(0)!==34||t.charCodeAt(e)!==34)return t;let n="";for(let i=1;i<e;i++){const r=t.charCodeAt(i);if(r===34||r===92&&(i+=1,i>=e))return t;n+=t[i]}return n}function X0(t){const e=Object.create(null),n=String(t);let i=0,r=!1,s=!1;function o(a){const l=Qa(n.slice(i,a)),c=l.indexOf("=");if(c<1)return;const u=Qa(l.slice(0,c));if(!G0.test(u))return;const f=u.toLowerCase();if(f==="__proto__"||f==="constructor"||f==="prototype")return;const h=Qa(l.slice(c+1));e[f]=W0(h)}for(let a=0;a<n.length;a++){const l=n.charCodeAt(a);r?s?s=!1:l===92?s=!0:l===34&&(r=!1):l===34?r=!0:(l===44||l===59)&&(o(a),i=a+1)}return o(n.length),e}const $0=t=>/^[-_a-zA-Z0-9^`|~,!#$%&'*+.]+$/.test(t.trim()),q0="__Proto__",Pf=t=>t==="__proto__"?q0:t;function el(t,e,n,i,r){if(C.isFunction(i))return i.call(t,e,n);if(r&&(e=n),!!C.isString(e)){if(C.isString(i))return e.indexOf(i)!==-1;if(C.isRegExp(i))return i.test(e)}}function j0(t){return t.trim().toLowerCase().replace(/([a-z\d])(\w*)/g,(e,n,i)=>n.toUpperCase()+i)}function Y0(t,e){const n=C.toCamelCase(" "+e);["get","set","has"].forEach(i=>{Object.defineProperty(t,i+n,{__proto__:null,value:function(r,s,o){return this[i].call(this,e,r,s,o)},configurable:!0})})}let Ct=class{constructor(e){e&&this.set(e)}set(e,n,i){const r=this;function s(a,l,c){const u=vs(l);if(!u)return;const f=C.findKey(r,u);(!f||r[f]===void 0||c===!0||c===void 0&&r[f]!==!1)&&(r[Pf(f||l)]=qo(a))}const o=(a,l)=>C.forEach(a,(c,u)=>s(c,u,l));if(C.isPlainObject(e)||e instanceof this.constructor)o(e,n);else if(C.isString(e)&&(e=e.trim())&&!$0(e))o(N0(e),n);else if(C.isObject(e)&&C.isSafeIterable(e)){let a=Object.create(null),l,c;for(const u of e){if(!C.isArray(u))throw new TypeError("Object iterator must return a key-value pair");c=u[0],C.hasOwnProp(a,c)?(l=a[c],a[c]=C.isArray(l)?[...l,u[1]]:[l,u[1]]):a[c]=u[1]}o(a,n)}else e!=null&&s(n,e,i);return this}get(e,n){if(e=vs(e),e){const i=C.findKey(this,e);if(i){const r=this[i];if(!n)return r;if(n===!0)return V0(r);if(C.isFunction(n))return n.call(this,r,i);if(C.isRegExp(n))return n.exec(r);throw new TypeError("parser must be boolean|regexp|function")}}}has(e,n){if(e=vs(e),e){const i=C.findKey(this,e);return!!(i&&this[i]!==void 0&&(!n||el(this,this[i],i,n)))}return!1}delete(e,n){const i=this;let r=!1;function s(o){if(o=vs(o),o){const a=C.findKey(i,o);a&&(!n||el(i,i[a],a,n))&&(delete i[a],r=!0)}}return C.isArray(e)?e.forEach(s):s(e),r}clear(e){const n=Object.keys(this);let i=n.length,r=!1;for(;i--;){const s=n[i];(!e||el(this,this[s],s,e,!0))&&(delete this[s],r=!0)}return r}normalize(e){const n=this,i=Object.create(null);return C.forEach(this,(r,s)=>{const o=C.findKey(i,s);if(o){n[o]=qo(r),delete n[s];return}const a=Pf(e?j0(s):String(s).trim());a!==s&&delete n[s],n[a]=qo(r),i[a]=!0}),this}concat(...e){return this.constructor.concat(this,...e)}toJSON(e){const n=Object.create(null);return C.forEach(this,(i,r)=>{i!=null&&i!==!1&&(n[r]=e&&C.isArray(i)?i.join(", "):i)}),n}[Symbol.iterator](){return Object.entries(this.toJSON())[Symbol.iterator]()}toString(){return Object.entries(this.toJSON()).map(([e,n])=>e+": "+n).join(`
`)}getSetCookie(){const e=this.get("set-cookie");return C.isArray(e)?e:e==null||e===!1?[]:[e]}get[Symbol.toStringTag](){return"AxiosHeaders"}static from(e){return e instanceof this?e:new this(e)}static parseParameters(e){return X0(e)}static concat(e,...n){const i=new this(e);return n.forEach(r=>i.set(r)),i}static accessor(e){const i=(this[Cf]=this[Cf]={accessors:{}}).accessors,r=this.prototype;function s(o){const a=vs(o);i[a]||(Y0(r,o),i[a]=!0)}return C.isArray(e)?e.forEach(s):s(e),this}};Ct.accessor(["Content-Type","Content-Length","Content-Encoding","Accept","Accept-Encoding","User-Agent","Authorization"]);C.reduceDescriptors(Ct.prototype,({value:t},e)=>{let n=e[0].toUpperCase()+e.slice(1);return{get:()=>t,set(i){this[n]=i}}});C.freezeMethods(Ct);const da="[REDACTED ****]";function K0(t){if(C.hasOwnProp(t,"toJSON"))return!0;let e=Object.getPrototypeOf(t);for(;e&&e!==Object.prototype;){if(C.hasOwnProp(e,"toJSON"))return!0;e=Object.getPrototypeOf(e)}return!1}function Z0(t,e){const n=new Set(e.map(s=>String(s).toLowerCase())),i=[],r=s=>{if(s===null||typeof s!="object"||C.isBuffer(s))return s;if(i.indexOf(s)!==-1)return;s instanceof Ct&&(s=s.toJSON()),i.push(s);let o;if(C.isArray(s))o=[],s.forEach((a,l)=>{const c=r(a);C.isUndefined(c)||(o[l]=c)});else{if(!C.isPlainObject(s)&&K0(s))return i.pop(),s;o=Object.create(null);for(const[a,l]of Object.entries(s)){const c=n.has(a.toLowerCase())?da:r(l);C.isUndefined(c)||(o[a]=c)}}return i.pop(),o};return r(t)}function Df(t){try{return String(t)}catch{return""}}function J0(t){return t.errors.map(n=>{try{return n&&n.message?Df(n.message):Df(n)}catch{return""}}).filter(Boolean).join("; ")||t.name||"AggregateError"}const Q0=`
Caused by: `,Ql=Symbol("causeStack");function ex(t,e){const n=C.hasOwnProp(t,Ql)&&t[Ql];return n&&e.endsWith(n)?e.length-n.length:-1}function tx(t,e){try{const n=e&&e.stack;if(typeof n!="string"||!n)return;const i=t.stack;if(typeof i!="string"||!i)return;const r=Q0+n;t.stack=i+r,Object.defineProperty(t,Ql,{__proto__:null,value:r})}catch{}}let he=class kp extends Error{static from(e,n,i,r,s,o){let a=e.message;!a&&C.isArray(e.errors)&&e.errors.length&&(a=J0(e));const l=new kp(a,n||e.code,i,r,s);return Object.defineProperty(l,"cause",{__proto__:null,value:e,writable:!0,enumerable:!1,configurable:!0}),l.name=e.name,tx(l,e),e.status!=null&&l.status==null&&(l.status=e.status),o&&Object.assign(l,o),l}constructor(e,n,i,r,s){super(e),Object.defineProperty(this,"message",{__proto__:null,value:e,enumerable:!0,writable:!0,configurable:!0}),this.name="AxiosError",this.isAxiosError=!0,n&&(this.code=n),i&&(this.config=i),r&&(this.request=r),s&&(this.response=s,this.status=s.status)}toJSON(){const e=this.config,n=e&&C.hasOwnProp(e,"redact")?e.redact:void 0,i=C.isArray(n)&&n.length>0?Z0(e,n):C.toJSONObject(e);return{message:this.message,name:this.name,description:this.description,number:this.number,fileName:this.fileName,lineNumber:this.lineNumber,columnNumber:this.columnNumber,stack:this.stack,config:i,code:this.code,status:this.status}}};he.ERR_BAD_OPTION_VALUE="ERR_BAD_OPTION_VALUE";he.ERR_BAD_OPTION="ERR_BAD_OPTION";he.ECONNABORTED="ECONNABORTED";he.ETIMEDOUT="ETIMEDOUT";he.ECONNREFUSED="ECONNREFUSED";he.ERR_NETWORK="ERR_NETWORK";he.ERR_FR_TOO_MANY_REDIRECTS="ERR_FR_TOO_MANY_REDIRECTS";he.ERR_DEPRECATED="ERR_DEPRECATED";he.ERR_BAD_RESPONSE="ERR_BAD_RESPONSE";he.ERR_BAD_REQUEST="ERR_BAD_REQUEST";he.ERR_CANCELED="ERR_CANCELED";he.ERR_NOT_SUPPORT="ERR_NOT_SUPPORT";he.ERR_INVALID_URL="ERR_INVALID_URL";he.ERR_FORM_DATA_DEPTH_EXCEEDED="ERR_FORM_DATA_DEPTH_EXCEEDED";const nx=null,Vp=100;function ec(t){return C.isPlainObject(t)||C.isArray(t)}function Gp(t){return C.endsWith(t,"[]")?t.slice(0,-2):t}function tl(t,e,n){return t?t.concat(e).map(function(r,s){return r=Gp(r),!n&&s?"["+r+"]":r}).join(n?".":""):e}function ix(t){return C.isArray(t)&&!t.some(ec)}const rx=C.toFlatObject(C,{},null,function(e){return/^is[A-Z]/.test(e)});function Ca(t,e,n){if(!C.isObject(t))throw new TypeError("target must be an object");e=e||new FormData;const i=(b,S)=>{const g=C.getSafeProp(n,b);return C.isUndefined(g)?S:g},r=i("metaTokens",!0),s=i("visitor")||x,o=i("dots",!1),a=i("indexes",!1),l=i("Blob")||typeof Blob<"u"&&Blob,c=i("maxDepth",Vp),u=l&&C.isSpecCompliantForm(e),f=[];if(!C.isFunction(s))throw new TypeError("visitor must be a function");function h(b){if(b===null)return"";if(C.isDate(b))return b.toISOString();if(C.isBoolean(b))return b.toString();if(!u&&C.isBlob(b))throw new he("Blob is not supported. Use a Buffer instead.");if(C.isArrayBuffer(b)||C.isTypedArray(b)){if(u&&typeof l=="function")return new l([b]);throw new he("Blob is not supported. Use a Buffer instead.",he.ERR_NOT_SUPPORT)}return b}function m(b){if(b>c)throw new he("Object is too deeply nested ("+b+" levels). Max depth: "+c,he.ERR_FORM_DATA_DEPTH_EXCEEDED)}function v(b,S){if(c===1/0)return JSON.stringify(b);const g=[];return JSON.stringify(b,function(R,D){if(!C.isObject(D))return D;for(;g.length&&g[g.length-1]!==this;)g.pop();return g.push(D),m(S+g.length-1),D})}function x(b,S,g){let O=b;if(C.isReactNative(e)&&C.isReactNativeBlob(b))return e.append(tl(g,S,o),h(b)),!1;if(b&&!g&&typeof b=="object"){if(C.endsWith(S,"{}"))S=r?S:S.slice(0,-2),b=v(b,1);else if(C.isArray(b)&&ix(b)||(C.isFileList(b)||C.endsWith(S,"[]"))&&(O=C.toArray(b)))return S=Gp(S),O.forEach(function(D,I){!(C.isUndefined(D)||D===null)&&e.append(a===!0?tl([S],I,o):a===null?S:S+"[]",h(D))}),!1}return ec(b)?!0:(e.append(tl(g,S,o),h(b)),!1)}const p=Object.assign(rx,{defaultVisitor:x,convertValue:h,isVisitable:ec});function d(b,S,g=0){if(!C.isUndefined(b)){if(m(g),f.indexOf(b)!==-1)throw new Error("Circular reference detected in "+S.join("."));f.push(b),C.forEach(b,function(R,D){(!(C.isUndefined(R)||R===null)&&s.call(e,R,C.isString(D)?D.trim():D,S,p))===!0&&d(R,S?S.concat(D):[D],g+1)}),f.pop()}}if(!C.isObject(t))throw new TypeError("data must be an object");return d(t),e}function Lf(t){const e={"!":"%21","'":"%27","(":"%28",")":"%29","~":"%7E","%20":"+"};return encodeURIComponent(t).replace(/[!'()~]|%20/g,function(i){return e[i]})}function mu(t,e){this._pairs=[],t&&Ca(t,this,e)}const Wp=mu.prototype;Wp.append=function(e,n){this._pairs.push([e,n])};Wp.toString=function(e){const n=e?i=>e.call(this,i,Lf):Lf;return this._pairs.map(function(r){return n(r[0])+"="+n(r[1])},"").join("&")};function sx(t){return encodeURIComponent(t).replace(/%3A/gi,":").replace(/%24/g,"$").replace(/%2C/gi,",").replace(/%20/g,"+")}function Xp(t,e,n){if(!e)return t;t=t||"";const i=C.isFunction(n)?{serialize:n}:n,r=C.getSafeProp(i,"encode")||sx,s=C.getSafeProp(i,"serialize");let o;if(s?o=s(e,i):o=C.isURLSearchParams(e)?e.toString():new mu(e,i).toString(r),o){const a=t.indexOf("#");a!==-1&&(t=t.slice(0,a)),t+=(t.indexOf("?")===-1?"?":"&")+o}return t}const xs=Symbol("internals");function $p(t){return t?t.length:0}function Uf(t){if(t)for(;t.length&&t[t.length-1]===null;)t.pop()}function ox(t){return typeof t=="string"&&t!==""&&String(Number(t))===t?Number(t):t}function Ss(t,e){const n=t.handlers,i=$p(n);n!==e.handlersRef?(e.handlersRef=n,e.handlerEntries.clear()):i!==e.handlersLength&&(i?e.handlerEntries.forEach(function(s,o){n[s.index]!==s.handler&&e.handlerEntries.delete(o)}):e.handlerEntries.clear()),e.handlersLength=i}class If{constructor(){this.handlers=[],this[xs]={handlersRef:this.handlers,handlersLength:this.handlers.length,handlerEntries:new Map,iterationDepth:0,nextId:0}}use(e,n,i){const r={fulfilled:e,rejected:n,synchronous:i&&C.hasOwnInPrototypeChain(i,"synchronous")?i.synchronous:!1,runWhen:i&&C.hasOwnInPrototypeChain(i,"runWhen")?i.runWhen:null},s=this[xs];this.handlers==null&&(this.handlers=[]),Ss(this,s);const o=s.nextId++;return this.handlers.push(r),s.handlerEntries.set(o,{handler:r,index:this.handlers.length-1}),s.handlersLength=this.handlers.length,o}eject(e){const n=this[xs];Ss(this,n);const i=ox(e),r=n.handlerEntries.get(i);if(r){if(n.handlerEntries.delete(i),this.handlers[r.index]!==r.handler)return;this.handlers[r.index]=null,n.iterationDepth||(Uf(this.handlers),n.handlersLength=this.handlers.length)}}clear(){this.handlers&&(this.handlers=[],Ss(this,this[xs]))}forEach(e){const n=this[xs];Ss(this,n),n.iterationDepth++;try{C.forEach(this.handlers,function(r){r!==null&&e(r)})}finally{--n.iterationDepth||(Ss(this,n),Uf(this.handlers),n.handlersLength=$p(this.handlers))}}}const gu={silentJSONParsing:!0,forcedJSONParsing:!0,clarifyTimeoutError:!1,legacyInterceptorReqResOrdering:!0,advertiseZstdAcceptEncoding:!1,validateStatusUndefinedResolves:!0,encodeBasicAuthUsername:!1},ax=typeof URLSearchParams<"u"?URLSearchParams:mu,lx=typeof FormData<"u"?FormData:null,cx=typeof Blob<"u"?Blob:null,ux={isBrowser:!0,classes:{URLSearchParams:ax,FormData:lx,Blob:cx},protocols:["http","https","file","blob","url","data"]},_u=typeof window<"u"&&typeof document<"u",tc=typeof navigator=="object"&&navigator||void 0,fx=_u&&(!tc||["ReactNative","NativeScript","NS"].indexOf(tc.product)<0),dx=typeof WorkerGlobalScope<"u"&&self instanceof WorkerGlobalScope&&typeof self.importScripts=="function",hx=_u&&window.location.href||"http://localhost",px=Object.freeze(Object.defineProperty({__proto__:null,hasBrowserEnv:_u,hasStandardBrowserEnv:fx,hasStandardBrowserWebWorkerEnv:dx,navigator:tc,origin:hx},Symbol.toStringTag,{value:"Module"})),At={...px,...ux};function mx(t,e){return Ca(t,new At.classes.URLSearchParams,{visitor:function(n,i,r,s){return At.isNode&&C.isBuffer(n)?(this.append(i,n.toString("base64")),!1):s.defaultVisitor.apply(this,arguments)},...e})}const Of=Vp;function qp(t){if(t>Of)throw new he("FormData field is too deeply nested ("+t+" levels). Max depth: "+Of,he.ERR_FORM_DATA_DEPTH_EXCEEDED)}function gx(t){const e=[],n=/[^.[\]]+|\[([^.[\]]*)]/g;let i;for(;(i=n.exec(t))!==null;)qp(e.length),e.push(i[0]==="[]"?"":i[1]||i[0]);return e}function jp(t){const e={},n=Object.keys(t);let i;const r=n.length;let s;for(i=0;i<r;i++)s=n[i],e[s]=t[s];return e}function Yp(t){if(!C.isArray(t))return t;const e=Object.keys(t);return e.length!==t.length||e.some((n,i)=>n!==String(i))?jp(t):t}function _x(t){const e=[t];for(;e.length;){const n=e.pop();Object.keys(n).forEach(i=>{const r=n[i]=Yp(n[i]);(C.isArray(r)||C.isPlainObject(r))&&e.push(r)})}return t}function Kp(t){function e(n,i,r,s){qp(s);let o=n[s++];if(o==="__proto__")return!0;const a=Number.isFinite(+o),l=s>=n.length;return o=!o&&C.isArray(r)?r.length:o,l?(C.hasOwnProp(r,o)?(r[o]=Yp(r[o]),r[o]=C.isArray(r[o])?r[o].concat(i):[r[o],i]):r[o]=i,!a):((!C.hasOwnProp(r,o)||!C.isObject(r[o]))&&(r[o]=[]),e(n,i,r[o],s)&&C.isArray(r[o])&&(r[o]=jp(r[o])),!a)}if(C.isFormData(t)&&C.isFunction(t.entries)){const n={};return C.forEachEntry(t,(i,r)=>{e(gx(i),r,n,0)}),_x(n)}return null}const Zp=Object.freeze(["get","delete","head","options","post","put","patch","purge","link","unlink","query"]),Tr=(t,e)=>t!=null&&C.hasOwnProp(t,e)?t[e]:void 0;function vx(t,e,n){if(C.isString(t))try{return(e||JSON.parse)(t),C.trim(t)}catch(i){if(i.name!=="SyntaxError")throw i}return(n||JSON.stringify)(t)}const ls={transitional:gu,adapter:["xhr","http","fetch"],transformRequest:[function(e,n){const i=n.getContentType()||"",r=i.indexOf("application/json")>-1,s=C.isObject(e);if(s&&C.isHTMLForm(e)&&(e=new FormData(e)),C.isFormData(e))return r?JSON.stringify(Kp(e)):e;if(C.isArrayBuffer(e)||C.isBuffer(e)||C.isStream(e)||C.isFile(e)||C.isBlob(e)||C.isReadableStream(e))return e;if(C.isArrayBufferView(e))return e.buffer;if(C.isURLSearchParams(e))return n.setContentType("application/x-www-form-urlencoded;charset=utf-8",!1),e.toString();let a;if(s){const l=Tr(this,"formSerializer");if(i.indexOf("application/x-www-form-urlencoded")>-1)return mx(e,l).toString();if((a=C.isFileList(e))||i.indexOf("multipart/form-data")>-1){const c=Tr(this,"env"),u=c&&c.FormData;return Ca(a?{"files[]":e}:e,u&&new u,l)}}return s||r?(n.setContentType("application/json",!1),vx(e)):e}],transformResponse:[function(e){const n=Tr(this,"transitional")||ls.transitional,i=n&&n.forcedJSONParsing,r=Tr(this,"responseType"),s=r==="json";if(C.isResponse(e)||C.isReadableStream(e))return e;if(e&&C.isString(e)&&(i&&!r||s)){const a=!(n&&n.silentJSONParsing)&&s;try{return JSON.parse(e,Tr(this,"parseReviver"))}catch(l){if(a)throw l.name==="SyntaxError"?he.from(l,he.ERR_BAD_RESPONSE,this,null,Tr(this,"response")):l}}return e}],timeout:0,xsrfCookieName:"XSRF-TOKEN",xsrfHeaderName:"X-XSRF-TOKEN",maxContentLength:-1,maxBodyLength:-1,env:{FormData:At.classes.FormData,Blob:At.classes.Blob},validateStatus:function(e){return e>=200&&e<300},headers:{common:{Accept:"application/json, text/plain, */*","Content-Type":void 0}}};C.forEach(Zp,t=>{ls.headers[t]={}});function nl(t,e){const n=this||ls,i=e||n,r=Ct.from(i.headers);let s=i.data;return C.forEach(t,function(a){s=a.call(n,s,r.normalize(),e?e.status:void 0)}),r.normalize(),s}function Jp(t){return!!(t&&t.__CANCEL__)}let ro=class extends he{constructor(e,n,i){super(e??"canceled",he.ERR_CANCELED,n,i),this.name="CanceledError",this.__CANCEL__=!0}};function Qp(t,e,n){const i=n.config.validateStatus;!n.status||!i||i(n.status)?t(n):e(new he("Request failed with status code "+n.status,n.status>=400&&n.status<500?he.ERR_BAD_REQUEST:he.ERR_BAD_RESPONSE,n.config,n.request,n))}const xx=/[\t\n\r]/g;function em(t){if(typeof t!="string")return t;let e=0;for(;e<t.length&&t.charCodeAt(e)<=32;)e++;return t.slice(e).replace(xx,"")}function il(t){const e=/^([-+\w]{1,25}):(?:\/\/)?/.exec(t);return e&&e[1].toLowerCase()||""}const Nf=t=>{try{return decodeURIComponent(t)}catch{return t}},tm=At.hasStandardBrowserEnv?{write(t,e,n,i,r,s,o){if(typeof document>"u")return;const a=[`${t}=${encodeURIComponent(e)}`];C.isNumber(n)&&a.push(`expires=${new Date(n).toUTCString()}`),C.isString(i)&&a.push(`path=${i}`),C.isString(r)&&a.push(`domain=${r}`),s===!0&&a.push("secure"),C.isString(o)&&a.push(`SameSite=${o}`),document.cookie=a.join("; ")},read(t){if(typeof document>"u")return null;const e=document.cookie;if(!e)return null;const n=e.split(";");for(let i=0;i<n.length;i++){const r=n[i].replace(/^\s+/,""),s=r.indexOf("=");if(s!==-1&&r.slice(0,s)===t)return Nf(r.slice(s+1))}return null},async readAsync(t){try{const e=typeof window<"u"&&window.cookieStore;if(e&&C.isFunction(e.get)){const n=await e.get(t);return n?Nf(n.value):null}}catch{}return this.read(t)},remove(t){this.write(t,"",Date.now()-864e5,"/")}}:{write(){},read(){return null},async readAsync(){return null},remove(){}};function Sx(t,e){t=t||10;const n=new Array(t),i=new Array(t);let r=0,s=0,o;return e=e!==void 0?e:1e3,function(l){const c=Date.now(),u=i[s];o||(o=c),n[r]=l,i[r]=c;let f=s,h=0;for(;f!==r;)h+=n[f++],f=f%t;if(r=(r+1)%t,r===s&&(s=(s+1)%t),c-o<e)return;const m=u&&c-u;return m?Math.round(h*1e3/m):void 0}}function yx(t,e){let n=0,i=1e3/e,r,s;const o=(u,f=Date.now())=>{n=f,r=null,s&&(clearTimeout(s),s=null),t(...u)};return[(...u)=>{const f=Date.now(),h=f-n;h>=i?o(u,f):(r=u,s||(s=setTimeout(()=>{s=null,o(r)},i-h)))},()=>r&&o(r),(...u)=>o(u)]}const ha=(t,e,n=3)=>{let i=0;const r=Sx(50,250);return yx(s=>{if(!s||!C.isNumber(s.loaded))return;const o=s.loaded,a=s.lengthComputable?s.total:void 0,l=Math.max(0,a!=null?Math.min(o,a):o),c=Math.max(0,l-i),u=r(c);i=Math.max(i,l);const f={loaded:l,total:a,progress:a?l/a:void 0,bytes:c,rate:u||void 0,estimated:u&&a?(a-l)/u:void 0,event:s,lengthComputable:a!=null,[e?"download":"upload"]:!0};t(f)},n)},Ff=(t,e)=>{const n=t!=null;return[i=>e[0]({lengthComputable:n,total:t,loaded:i}),e[1]]},Bf=(t,e=C.asap)=>(...n)=>e(()=>t(...n)),Mx=At.hasStandardBrowserEnv?(t=>e=>(e=new URL(e,document.baseURI||At.origin),t.protocol===e.protocol&&t.host===e.host&&t.port===e.port))(new URL(At.origin)):()=>!0;function Ex(t){return typeof t!="string"?!1:/^([a-z][a-z\d+\-.]*:)?\/\//i.test(t)}function bx(t,e){if(!e)return t;let n=t.length;for(;n>0&&t.charCodeAt(n-1)===47;)n--;return n===0?"/"+e.replace(/^[/\\\t\n\r]+/,""):t.slice(0,n)+"/"+e.replace(/^\/+/,"")}const Tx=/^https?:(?!\/\/)/i;function Ax(t){return t&&t.replace(/(^|&)([^=&]*=)?[^&]+/g,(e,n,i="")=>`${n}${i}${da}`)}function wx(t){const e=t.replace(/^(https?:\/{0,2})[^/?#]*@/i,`$1${da}@`),n=e.indexOf("#"),r=(n===-1?e:e.slice(0,n)).replace(/([?&][^=&#]*=)[^&#]*/g,`$1${da}`);return n===-1?r:`${r}#${Ax(e.slice(n+1))}`}function zf(t,e){if(typeof t=="string"){const n=em(t);if(Tx.test(n))throw new he(`Invalid URL ${JSON.stringify(wx(n))}: missing "//" after protocol`,he.ERR_INVALID_URL,e)}}function nm(t,e,n,i){zf(e,i);let r=!Ex(e);return t&&(r||n===!1)?(zf(t,i),bx(t,e)):e}function Rx(t){const e=[{value:t}],n=new WeakSet,i=new WeakSet;for(;e.length;){const{value:r,done:s}=e.pop();if(!C.isPlainObject(r)&&!C.isArray(r))continue;if(s){n.delete(r);continue}if(n.has(r))throw new he("Circular reference detected in params",he.ERR_BAD_OPTION_VALUE);if(i.has(r))continue;i.add(r),n.add(r),e.push({value:r,done:!0});const o=Object.keys(r);Object.getOwnPropertySymbols&&Object.getOwnPropertyDescriptor&&Object.getOwnPropertySymbols(r).forEach(a=>{const l=Object.getOwnPropertyDescriptor(r,a);l&&l.enumerable&&o.push(a)}),o.forEach(a=>{if(a==="__proto__"||a==="constructor"||a==="prototype"){const l=Object.getOwnPropertyDescriptor(r,a);l&&C.hasOwnProp(l,"value")&&e.push({value:l.value})}else e.push({value:r[a]})})}}const Hf=t=>t instanceof Ct?{...t}:t,nc=t=>Object.getOwnPropertySymbols&&Object.getOwnPropertyDescriptor?Object.keys(t).concat(Object.getOwnPropertySymbols(t).filter(e=>{const n=Object.getOwnPropertyDescriptor(t,e);return n&&n.enumerable})):Object.keys(t);function Cx(t,e){const n=[],i=new WeakMap,r={};function s(a,l){if(!C.isPlainObject(l))return C.isArray(l)?l.slice():l;const c=C.isPlainObject(a)?a:r;let u=i.get(l);if(u||(u=new WeakMap,i.set(l,u)),u.has(c))return u.get(c);const f={};return u.set(c,f),n.push({base:c,source:l,result:f}),f}const o=C.isUndefined(e)?s(void 0,t):s(t,e);for(;n.length;){const{base:a,source:l,result:c}=n.pop(),u=new Set(nc(a)),f=new Set(nc(l));new Set([...u,...f]).forEach(m=>{if(m==="__proto__"||m==="constructor"||m==="prototype")return;const v=f.has(m),x=v?l[m]:void 0,p=(!v||C.isPlainObject(x))&&u.has(m)?a[m]:void 0;c[m]=v?s(p,x):s(void 0,p)})}return Rx(o),o}function zi(t,e,n,i){return C.isPlainObject(t)&&C.isPlainObject(e)?C.merge.call({caseless:i},t,e):C.isPlainObject(e)?C.merge({},e):C.isArray(e)?e.slice():e}function im(t,e,n,i){if(C.isUndefined(e)){if(!C.isUndefined(t))return zi(void 0,t,n,i)}else return zi(t,e,n,i)}function rl(t,e){if(!C.isUndefined(e))return zi(void 0,e)}function _t(t,e){if(C.isUndefined(e)){if(!C.isUndefined(t))return zi(void 0,t)}else return zi(void 0,e)}function Px(t,e,n){const i=C.hasOwnProp(e,"transitional")?e.transitional:void 0;if(!C.isUndefined(i))if(C.isPlainObject(i)){if(C.hasOwnProp(i,n))return i[n]}else return;const r=C.hasOwnProp(t,"transitional")?t.transitional:void 0;if(C.isPlainObject(r)&&C.hasOwnProp(r,n))return r[n]}function ic(t,e,n,i,r){if(C.hasOwnProp(r,n))return zi(t,e);if(C.hasOwnProp(i,n))return zi(void 0,t)}function Dx(t,e,n){return im(Hf(t),Hf(e),n,!0)}const Lx=Object.freeze({__proto__:null,value:Object.prototype.hasOwnProperty,enumerable:!1,writable:!0,configurable:!0}),kf={url:rl,method:rl,data:rl,baseURL:_t,transformRequest:_t,transformResponse:_t,params:Cx,paramsSerializer:_t,timeout:_t,timeoutErrorMessage:_t,withCredentials:_t,withXSRFToken:_t,adapter:_t,responseType:_t,xsrfCookieName:_t,xsrfHeaderName:_t,onUploadProgress:_t,onDownloadProgress:_t,decompress:_t,maxContentLength:_t,maxBodyLength:_t,beforeRedirect:_t,transport:_t,httpAgent:_t,httpsAgent:_t,cancelToken:_t,socketPath:_t,allowedSocketPaths:_t,responseEncoding:_t,validateStatus:ic,headers:Dx};function _r(t,e){t=t||{},e=e||{};const n=Object.create(null);Object.defineProperty(n,"hasOwnProperty",Lx);const i=nc({...t,...e});for(let r=0,s=i.length;r<s;r++){const o=i[r];if(o==="__proto__"||o==="constructor"||o==="prototype")continue;const a=C.hasOwnProp(kf,o)?kf[o]:im,l=C.hasOwnProp(t,o)?t[o]:void 0,c=C.hasOwnProp(e,o)?e[o]:void 0,u=a===ic?a(l,c,o,t,e):a(l,c,o);C.isUndefined(u)&&a!==ic||(n[o]=u)}return C.hasOwnProp(e,"validateStatus")&&C.isUndefined(e.validateStatus)&&Px(t,e,"validateStatusUndefinedResolves")===!1&&(C.hasOwnProp(t,"validateStatus")?n.validateStatus=zi(void 0,t.validateStatus):delete n.validateStatus),n}const Ux=["content-type","content-length"];function Ix(t,e,n){if(n!=="content-only"){t.set(e);return}Object.entries(e||{}).forEach(([i,r])=>{Ux.includes(i.toLowerCase())&&t.set(i,r)})}const Vf=t=>encodeURIComponent(t).replace(/%([0-9A-F]{2})/gi,(e,n)=>String.fromCharCode(parseInt(n,16))),Ox=t=>tm.read(t);function rm(t,e=Ox){const n=_r({},t),i=m=>C.hasOwnProp(n,m)?n[m]:void 0,r=i("data");let s=i("withXSRFToken");const o=i("xsrfHeaderName"),a=i("xsrfCookieName");let l=i("headers");const c=i("auth"),u=i("baseURL"),f=i("allowAbsoluteUrls"),h=i("url");if(n.headers=l=Ct.from(l),n.url=Xp(nm(u,h,f,n),i("params"),i("paramsSerializer")),c){const m=C.getSafeProp(c,"username")||"",v=C.getSafeProp(c,"password")||"",x=i("transitional"),p=x&&C.hasOwnProp(x,"encodeBasicAuthUsername")&&x.encodeBasicAuthUsername===!0;try{l.set("Authorization","Basic "+btoa((p?Vf(m):m)+":"+(v?Vf(v):"")))}catch(d){throw he.from(d,he.ERR_BAD_OPTION_VALUE,t)}}if(C.isFormData(r)){const m=C.getSafeProp(r,"getHeaders");At.hasStandardBrowserEnv||At.hasStandardBrowserWebWorkerEnv||C.isReactNative(r)?l.setContentType(void 0):C.isFunction(m)&&Ix(l,m.call(r),i("formDataHeaderPolicy"))}if(At.hasStandardBrowserEnv&&(C.isFunction(s)&&(s=s(n)),s===!0||s==null&&Mx(n.url))){const v=o&&a&&e(a);v&&l.set(o,v)}return n}const Nx=typeof XMLHttpRequest<"u",Fx=Nx&&function(t){return new Promise(function(n,i){let r;try{const I=At.hasStandardBrowserEnv&&typeof window<"u"&&window.cookieStore;r=I&&C.isFunction(I.get)}catch{}let s;const o=rm(t,r?I=>(s=I,null):void 0);let a=o.data;const l=Ct.from(o.headers).normalize();let{responseType:c,onUploadProgress:u,onDownloadProgress:f}=o,h,m,v,x,p,d,b;function S(){clearTimeout(m);try{p&&p()}catch(I){setTimeout(()=>{throw I})}try{d&&d()}catch(I){setTimeout(()=>{throw I})}g&&(x&&g.removeEventListener("progress",x),g.upload&&(v&&g.upload.removeEventListener("progress",v),p&&g.upload.removeEventListener("loadend",p))),o.cancelToken&&o.cancelToken.unsubscribe(h),o.signal&&o.signal.removeEventListener("abort",h)}let g=new XMLHttpRequest;g.open(o.method.toUpperCase(),o.url,!0),g.timeout=o.timeout;function O(I){if(!g)return;if(g.status===0&&(il(em(o.url))||il(At.origin))!=="file"&&!(g.responseURL&&g.responseURL.startsWith("file:"))){i(new he("Request aborted",he.ECONNABORTED,t,g)),S(),g=null;return}try{I?b&&b(I):d&&d()}catch(J){setTimeout(()=>{throw J})}if(!g)return;const T=Ct.from("getAllResponseHeaders"in g&&g.getAllResponseHeaders()),L={data:!c||c==="text"||c==="json"?g.responseText:g.response,status:g.status,statusText:g.statusText,headers:T,config:t,request:g};Qp(function(W){n(W),S()},function(W){i(W),S()},L),g=null}if("onloadend"in g?g.onloadend=O:g.onreadystatechange=function(){!g||g.readyState!==4||g.status===0&&!(g.responseURL&&g.responseURL.startsWith("file:"))||setTimeout(O)},g.onabort=function(){g&&(i(new he("Request aborted",he.ECONNABORTED,t,g)),S(),g=null)},g.onerror=function(T){const E=T&&T.message?T.message:"Network Error",L=new he(E,he.ERR_NETWORK,t,g);L.event=T||null,i(L),S(),g=null},g.ontimeout=function(){if(!g)return;let T=o.timeout?"timeout of "+o.timeout+"ms exceeded":"timeout exceeded";const E=o.transitional||gu;o.timeoutErrorMessage&&(T=o.timeoutErrorMessage),i(new he(T,E.clarifyTimeoutError?he.ETIMEDOUT:he.ECONNABORTED,t,g)),S(),g=null},a===void 0&&l.setContentType(null),C.isUndefined(o.withCredentials)||(g.withCredentials=!!o.withCredentials),c&&c!=="json"&&(g.responseType=o.responseType),f&&([x,d,b]=ha(f,!0),g.addEventListener("progress",x)),u&&g.upload&&([v,p]=ha(u),g.upload.addEventListener("progress",v),g.upload.addEventListener("loadend",p)),o.cancelToken||o.signal){if(h=I=>{if(!g)return;i(!I||I.type?new ro(null,t,g):I);const T=g;S(),g=null,T.abort()},o.cancelToken&&o.cancelToken.subscribe(h),!g)return;o.signal&&(o.signal.aborted?h():o.signal.addEventListener("abort",h))}if(!g)return;const R=il(o.url);if(R&&!At.protocols.includes(R)){i(new he("Unsupported protocol "+R+":",he.ERR_BAD_REQUEST,t)),S();return}const D=()=>{g&&("setRequestHeader"in g&&C.forEach(Hp(l),function(T,E){g.setRequestHeader(E,T)}),g.send(a||null))};if(s){const I=typeof performance<"u"&&C.isFunction(performance.now)?()=>performance.now():Date.now,T=g.timeout>0?I()+Number(g.timeout):void 0,E=()=>{if(!g)return;const L=g;L.ontimeout(),L.abort()};if(T!==void 0){const L=()=>{const J=T-I();J>0?m=setTimeout(L,Math.min(J,2147483647)):E()};L()}tm.readAsync(s).then(L=>{if(g){if(T!==void 0&&I()>=T){E();return}if(L){const J=C.hasOwnProp(o,"xsrfHeaderName")&&o.xsrfHeaderName;l.set(J,L)}D()}}).catch(L=>{g&&(i(he.from(L,null,t,g)),S(),g=null)})}else D()})},Bx=(t,e)=>{if(t=t?t.filter(Boolean):[],!e&&!t.length)return;const n=new AbortController;let i=!1;const r=function(l){if(!i){i=!0,o();const c=l instanceof Error?l:this.reason;n.abort(c instanceof he?c:new ro(c instanceof Error?c.message:c))}};let s=e&&setTimeout(()=>{s=null,r(new he(`timeout of ${e}ms exceeded`,he.ETIMEDOUT))},e);const o=()=>{t&&(s&&clearTimeout(s),s=null,t.forEach(l=>{const c=C.getSafeProp(l,"unsubscribe");C.isFunction(c)?c.call(l,r):l.removeEventListener("abort",r)}),t=null)};t.forEach(l=>{if(!i){if(l.aborted){r.call(l);return}l.addEventListener("abort",r,{once:!0})}});const{signal:a}=n;return a.unsubscribe=()=>C.asap(o),a},zx=function*(t,e){let n=t.byteLength;if(n<e){yield t;return}let i=0,r;for(;i<n;)r=i+e,yield t.slice(i,r),i=r},Hx=async function*(t,e){for await(const n of kx(t))yield*zx(n,e)},kx=async function*(t){if(t[Symbol.asyncIterator]){yield*t;return}const e=t.getReader();try{for(;;){const{done:n,value:i}=await e.read();if(n)break;yield i}}finally{await e.cancel()}},Gf=(t,e,n,i)=>{const r=Hx(t,e);let s=0,o,a=l=>{o||(o=!0,i&&i(l))};return new ReadableStream({async pull(l){try{const{done:c,value:u}=await r.next();if(c){a(),l.close();return}let f=u.byteLength;if(n){let h=s+=f;n(h)}l.enqueue(new Uint8Array(u))}catch(c){throw r.return().catch(()=>{}),a(c),c}},cancel(l){return a(l),r.return()}},{highWaterMark:2})},Ci=`\r
`,Wf=t=>String(t).replace(/\r\n|\r|\n/g,Ci),Xf=t=>String(t).replace(/[\r\n"]/g,e=>e==="\r"?"%0D":e===`
`?"%0A":"%22"),ys=(t,e)=>{let n=0;for(let i=0;i<t.length;i++){const r=t.charCodeAt(i);e&&(r===13||r===10)?(r===13&&t.charCodeAt(i+1)===10&&i++,n+=2):r<128?n++:r<2048?n+=2:r>=55296&&r<=56319&&t.charCodeAt(i+1)>=56320&&t.charCodeAt(i+1)<=57343?(n+=4,i++):n+=3}return n};class jo extends TypeError{constructor(e,n){super(e),this.name="FormDataError",this.reason=n}}function Vx(t,e,n,i,r){if(!C.isFunction(e))throw new jo("Blob is not supported","blob");if(!C.isString(r)||!/^[A-Za-z0-9'()+_,./:=? -]{1,70}$/.test(r)||/ $/.test(r))throw new jo("Invalid multipart boundary","boundary");const s="--"+r+"--"+Ci;let o=s.length;const a=[],l=u=>{if(o+u>n)throw i()};l(0);for(const[u,f]of t){const h=C.isString(f),m=h?ys(f,!0):f.size;if(!Number.isFinite(m)||m<0)throw new jo("Unsupported FormData part size","part");l(m+ys(u,!0)+(!h&&f.name?ys(f.name,!1):0)+(!h&&f.type?ys(f.type,!1):0));let v="--"+r+Ci+'Content-Disposition: form-data; name="'+Xf(Wf(u))+'"';h||(v+='; filename="'+Xf(C.isString(f.name)?f.name:"blob")+'"'+Ci+"Content-Type: "+String(f.type||"application/octet-stream").replace(/[\r\n]/g,"")),v+=Ci+Ci;const x=ys(v,!1)+m+Ci.length;l(x),o+=x,a.push({header:v,value:f,isString:h})}const c=[];for(const u of a)c.push(u.header,u.isString?Wf(u.value):u.value,Ci);return c.push(s),new e(c,{type:"multipart/form-data; boundary="+r})}function Gx(t,e,n,i,r){if(!C.isFunction(e))throw new he("Blob is not supported",he.ERR_NOT_SUPPORT);if(r===void 0)if(C.isFunction(At.generateString))r="axios-"+At.generateString(36,"0123456789abcdef");else{const s=C.global.crypto;if(!s||!C.isFunction(s.getRandomValues))throw new he("Random byte generation is not supported",he.ERR_NOT_SUPPORT);const o=new Uint8Array(18);s.getRandomValues(o),r="axios-"+Array.from(o,a=>("0"+a.toString(16)).slice(-2)).join("")}try{return Vx(t,e,n,i,r)}catch(s){if(s instanceof jo){const o=s.reason==="boundary"?he.ERR_BAD_OPTION_VALUE:he.ERR_BAD_REQUEST;throw new he(s.message,o)}throw s}}const $f=t=>t>=48&&t<=57||t>=65&&t<=70||t>=97&&t<=102,sm=(t,e,n)=>e+2<n&&$f(t.charCodeAt(e+1))&&$f(t.charCodeAt(e+2)),qf=t=>t<=57?t-48:(t&223)-55,Wx=t=>t>=65&&t<=90||t>=97&&t<=122||t>=48&&t<=57||t===43||t===47||t===45||t===95,Xx=t=>t===9||t===10||t===12||t===13||t===32,$x=t=>{const e=Math.floor(t/4),n=t%4;return e*3+(n===2?1:n===3?2:0)},qx=t=>{const e=t.length;let n=0;return e>0&&t.charCodeAt(e-1)===61&&(n++,e>1&&t.charCodeAt(e-2)===61&&n++),Math.floor((e-n)*3/4)},jx=t=>{const e=t.length;let n=0,i=0,r=!1;for(let s=0;s<e;s++){let o=t.charCodeAt(s);if(o===37&&sm(t,s,e)&&(o=qf(t.charCodeAt(s+1))*16+qf(t.charCodeAt(s+2)),s+=2),!Xx(o)){if(o===61){i++;continue}if(!Wx(o)||i>0){r=!0;continue}n++}}return r||i>2||i>0&&(n+i)%4!==0||n%4===1?qx(t):$x(n)},Yx=(t,e,n)=>{if(!t||typeof t!="string"||!/^data:/i.test(t))return 0;const i=t.indexOf(",");if(i<0)return 0;const r=t.slice(5,i),s=t.slice(i+1);if(n.test(r))return e(s);let a=0;for(let l=0,c=s.length;l<c;l++){const u=s.charCodeAt(l);if(u===37&&sm(s,l,c))a+=1,l+=2;else if(u<128)a+=1;else if(u<2048)a+=2;else if(u>=55296&&u<=56319&&l+1<c){const f=s.charCodeAt(l+1);f>=56320&&f<=57343?(a+=4,l++):a+=3}else a+=3}return a};function Kx(t){const e=typeof t=="string"?t.indexOf("#"):-1;return Yx(e===-1?t:t.slice(0,e),jx,/; *base64[\t\n\f\r ]*$/i)}const vu="1.22.0",jf=64*1024,Yf={cache:"default",redirect:"follow",referrer:"about:client",referrerPolicy:"",mode:"cors",integrity:"",keepalive:!1,priority:"auto",window:null},{isFunction:Vr}=C,Zx=t=>encodeURIComponent(t).replace(/%([0-9A-F]{2})/gi,(e,n)=>String.fromCharCode(parseInt(n,16))),Kf=t=>{if(!C.isString(t))return t;try{return decodeURIComponent(t)}catch{return t}},vo=(t,...e)=>{try{return!!t(...e)}catch{return!1}},om=t=>{try{if(t!==null&&(typeof t=="object"||typeof t=="function")){const e=t.then;Vr(e)&&e.call(t,void 0,C.noop)}}catch{}},Jx=t=>{if(t!=null)try{const e=t.cancel;Vr(e)&&om(e.call(t))}catch{}},Qx=t=>{const e=t.indexOf("://");let n=t;return e!==-1&&(n=n.slice(e+3)),n.includes("@")||n.includes(":")},eS=t=>{const e=C.global!==void 0&&C.global!==null?C.global:globalThis,{ReadableStream:n,TextEncoder:i}=e;t=C.merge.call({skipUndefined:!0},{Request:e.Request,Response:e.Response,Blob:e.Blob},t);const r=C.hasOwnProp(t,"fetch")?t.fetch:void 0,{Request:s,Response:o,Blob:a}=t,l=r?Vr(r):typeof fetch=="function",c=Vr(s),u=Vr(o);if(!l)return!1;const f=l&&Vr(n),h=l&&(typeof i=="function"?(S=>g=>S.encode(g))(new i):async S=>new Uint8Array(await new s(S).arrayBuffer())),m=c&&f&&vo(()=>{let S=!1;const g=new s(At.origin,{body:new n,method:"POST",get duplex(){return S=!0,"half"}}),O=g.headers.has("Content-Type");return g.body!=null&&om(g.body.cancel()),S&&!O}),v=u&&f&&vo(()=>{const S=new o("").body;try{return C.isReadableStream(S)}finally{Jx(S)}}),x=Object.assign(Object.create(null),Yf);c&&!vo(()=>new s(At.origin,x))&&(delete x.cache,vo(()=>new s(At.origin,x))||(x.cache=Yf.cache));const p={stream:v&&(S=>S.body)};l&&["text","arrayBuffer","blob","formData","stream"].forEach(S=>{!p[S]&&(p[S]=(g,O)=>{let R=g&&g[S];if(R)return R.call(g);throw new he(`Response type '${S}' is not supported`,he.ERR_NOT_SUPPORT,O)})});const d=async S=>{if(S==null)return 0;if(C.isBlob(S))return S.size;if(C.isArrayBufferView(S)||C.isArrayBuffer(S))return S.byteLength;if(C.isURLSearchParams(S)&&(S=S+""),C.isString(S))return(await h(S)).byteLength},b=async(S,g)=>{const O=C.toFiniteNumber(S.getContentLength());return O??d(g)};return async S=>{let{url:g,method:O,data:R,signal:D,cancelToken:I,timeout:T,onDownloadProgress:E,onUploadProgress:L,responseType:J,headers:W,withCredentials:se="same-origin",fetchOptions:ae,maxContentLength:Z,maxBodyLength:ee,maxRedirects:V}=rm(S);const pe=C.isNumber(Z)&&Z>-1,ve=C.isNumber(ee)&&ee>-1,Re=we=>C.hasOwnProp(S,we)?S[we]:void 0;let Be=r||fetch;J=J?(J+"").toLowerCase():"text";let Ke=Bx([D,I&&I.toAbortSignal()],T),Q=null;const fe=Ke&&Ke.unsubscribe&&(()=>{Ke.unsubscribe()});let Ee,_e=null,Fe=null;const ze=()=>new he("Request body larger than maxBodyLength limit",he.ERR_BAD_REQUEST,S,Q);try{let we;const A=Re("auth");if(A){const N=C.getSafeProp(A,"username")||"",G=C.getSafeProp(A,"password")||"";we={username:N,password:G}}let P;if(Qx(g)){if(P=new URL(g,At.origin),!we&&(P.username||P.password)){const N=Kf(P.username),G=Kf(P.password);we={username:N,password:G}}(P.username||P.password)&&(P.username="",P.password="",g=P.href)}if(we&&(W.delete("authorization"),W.set("Authorization","Basic "+btoa(Zx((we.username||"")+":"+(we.password||""))))),pe&&P&&P.protocol==="data:"&&Kx(P.href)>Z)throw new he("maxContentLength size of "+Z+" exceeded",he.ERR_BAD_RESPONSE,S,Q);const k=C.isSpecCompliantForm(R)&&Ct.from(Re("headers")).getContentType();let w;if(C.isString(k)&&/^multipart\/form-data(?:\s*;|$)/i.test(k.trim())){const N=Ct.parseParameters(k);C.hasOwnProp(N,"boundary")&&(w=N.boundary)}if(C.isSpecCompliantForm(R)&&O!=="get"&&O!=="head"&&(ve||L&&m||w!==void 0)&&(R=Gx(R,a,ve?ee:1/0,ze,w),W.setContentType(w===void 0?R.type:k),Ee=R.size),ve&&O!=="get"&&O!=="head"){const N=await d(R);if(typeof N=="number"&&isFinite(N)&&(Ee=N,N>ee))throw ze()}const te=ve&&(C.isReadableStream(R)||C.isStream(R)),Y=(N,G,X)=>Gf(N,jf,de=>{if(ve&&de>ee)throw _e=ze();G&&G(de)},X);if(m&&O!=="get"&&O!=="head"&&(L||te)){if(Ee=Ee??await b(W,R),Ee!==0||te){let N=new s(g,{method:"POST",body:R,duplex:"half"}),G;if(C.isFormData(R)&&(G=N.headers.get("content-type"))&&W.setContentType(G),N.body){const[X,de]=L&&Ff(Ee,ha(Bf(L)))||[];R=Y(N.body,X,de)}}}else if(te&&!c&&f&&O!=="get"&&O!=="head")R=Y(R);else if(te&&c&&!m&&O!=="get"&&O!=="head")throw new he("Stream request bodies are not supported by the current fetch implementation",he.ERR_NOT_SUPPORT,S,Q);C.isString(se)||(se=se?"include":"omit");const re=c&&"credentials"in s.prototype;if(C.isFormData(R)){const N=W.getContentType();N&&/^multipart\/form-data/i.test(N)&&!/boundary=/i.test(N)&&W.delete("content-type")}W.set("User-Agent","axios/"+vu,!1);const q=ae==null?ae:Object.assign(Object.create(null),ae);q&&(delete q.body,delete q.headers,delete q.method,delete q.signal,delete q.duplex,delete q.credentials);const ie=Object.assign(Object.create(null),q,{signal:Ke,method:O.toUpperCase(),headers:Hp(W.normalize()),body:R,duplex:"half",credentials:re?se:void 0});c&&(C.forEach(x,(N,G)=>{ie[G]===void 0&&(ie[G]=N)}),ie.signal===void 0&&(ie.signal=null),ie.body===void 0&&(ie.body=null)),V===0&&(ie.redirect="manual",q&&(q.redirect="manual")),Q=c&&new s(g,ie);let H=await(c?Be(Q,q):Be(g,ie));const y=Ct.from(H.headers);if(pe){const N=C.toFiniteNumber(y.getContentLength());if(N!=null&&N>Z)throw new he("maxContentLength size of "+Z+" exceeded",he.ERR_BAD_RESPONSE,S,Q)}const _=v&&(J==="stream"||J==="response");if(v&&H.body&&(E||pe||_&&fe)){const N={};["status","statusText","headers"].forEach(He=>{N[He]=H[He]});const G=C.toFiniteNumber(y.getContentLength()),[X,de]=E&&Ff(G,ha(Bf(E),!0))||[];let ue=0;const ge=He=>{if(pe&&(ue=He,ue>Z))throw Fe=new he("maxContentLength size of "+Z+" exceeded",he.ERR_BAD_RESPONSE,S,Q);X&&X(He)};H=new o(Gf(H.body,jf,ge,()=>{de&&de(),fe&&fe()}),N)}J=J||"text";let U=await p[C.findKey(p,J)||"text"](H,S);if(pe&&!v&&!_){let N;if(U!=null&&(typeof U.byteLength=="number"?N=U.byteLength:typeof U.size=="number"?N=U.size:typeof U=="string"&&(N=typeof i=="function"?new i().encode(U).byteLength:U.length)),typeof N=="number"&&N>Z)throw new he("maxContentLength size of "+Z+" exceeded",he.ERR_BAD_RESPONSE,S,Q)}return!_&&fe&&fe(),await new Promise((N,G)=>{Qp(N,G,{data:U,headers:Ct.from(H.headers),status:H.status,statusText:H.statusText,config:S,request:Q})})}catch(we){if(fe&&fe(),Ke&&Ke.aborted&&Ke.reason instanceof he){const A=Ke.reason;throw A.config=S,Q&&(A.request=Q),we!==A&&Object.defineProperty(A,"cause",{__proto__:null,value:we,writable:!0,enumerable:!1,configurable:!0}),A}if(_e)throw Q&&!_e.request&&(_e.request=Q),_e;if(Fe)throw Fe;if(we instanceof he)throw Q&&!we.request&&(we.request=Q),we;if(we&&we.name==="TypeError"&&/Load failed|fetch/i.test(we.message)){const A=new he("Network Error",he.ERR_NETWORK,S,Q,we&&we.response);throw Object.defineProperty(A,"cause",{__proto__:null,value:we.cause||we,writable:!0,enumerable:!1,configurable:!0}),A}throw he.from(we,we&&we.code,S,Q,we&&we.response)}}},tS=new Map,am=new WeakSet,nS=t=>{const e=eS(t);return e&&am.add(e),e},iS=t=>am.has(t),lm=t=>{const e=Object.create(null),n=t&&C.hasOwnProp(t,"env")&&t.env;["fetch","Request","Response","Blob"].forEach(m=>{n&&C.hasOwnProp(n,m)&&(e[m]=n[m])});const{fetch:i,Request:r,Response:s,Blob:o}=e,a=[r,s,i,o];let l=a.length,c=l,u,f,h=tS;for(;c--;)u=a[c],f=h.get(u),f===void 0&&h.set(u,f=c?new Map:nS(e)),h=f;return f};lm();const qs={http:nx,xhr:Fx,fetch:{get:lm}};C.forEach(qs,(t,e)=>{if(t){try{Object.defineProperty(t,"name",{__proto__:null,value:e})}catch{}Object.defineProperty(t,"adapterName",{__proto__:null,value:e})}});const Zf=t=>`- ${t}`,rS=t=>C.isFunction(t)||t===null||t===!1;function sS(t,e){t=C.isArray(t)?t:[t];const{length:n}=t;let i,r;const s={};for(let o=0;o<n;o++){i=t[o];let a;if(r=i,!rS(i)&&(r=qs[(a=String(i)).toLowerCase()],r===void 0))throw new he(`Unknown adapter '${a}'`);if(r&&(C.isFunction(r)||(r=r.get(e))))break;s[a||"#"+o]=r}if(!r){const o=Object.entries(s).map(([l,c])=>`adapter ${l} `+(c===!1?"is not supported by the environment":"is not available in the build"));let a=n?o.length>1?`since :
`+o.map(Zf).join(`
`):" "+Zf(o[0]):"as no adapter specified";throw new he("There is no suitable adapter to dispatch the request "+a,he.ERR_NOT_SUPPORT)}return r}function oS(t){return!!t&&(t===qs.xhr||t===qs.http||iS(t))}const js={getAdapter:sS,isBuiltinAdapter:oS,adapters:qs};function cm(t,e){const n=C.getSafeProp(t,"url");if(n!=null||C.getSafeProp(t,"baseURL"))return;const i=e(),r=js.adapters.http;if(!(r&&i===r&&C.getSafeProp(t,"socketPath"))&&js.isBuiltinAdapter(i))throw new he(`Invalid URL: url cannot be ${n===null?"null":"undefined"} when baseURL is not set`,he.ERR_INVALID_URL,t)}function sl(t){if(t.cancelToken&&t.cancelToken.throwIfRequested(),t.signal&&t.signal.aborted)throw new ro(null,t)}function aS(){return typeof performance<"u"&&C.isFunction(performance.now)?()=>performance.now():Date.now}function Jf(t,e){return Math.max(0,Math.round(t()-e))}function ol(t){const e=C.toSafeFlatObject(t);sl(e),e.headers=Ct.from(C.getSafeProp(e,"headers")),e.data=nl.call(e,e.transformRequest),["post","put","patch"].indexOf(e.method)!==-1&&e.headers.setContentType("application/x-www-form-urlencoded",!1);const n=js.getAdapter(e.adapter||ls.adapter,e);cm(e,()=>n);const i=aS(),r=i();return n(e).then(function(o){sl(e),o.duration=Jf(i,r),e.response=o;try{o.data=nl.call(e,e.transformResponse,o)}finally{delete e.response}return o.headers=Ct.from(o.headers),o},function(o){if(!Jp(o)&&(sl(e),o&&o.response)){o.response.duration=Jf(i,r),e.response=o.response;try{o.response.data=nl.call(e,e.transformResponse,o.response)}finally{delete e.response}o.response.headers=Ct.from(o.response.headers)}return Promise.reject(o)})}const Pa={};["object","boolean","number","function","string","symbol"].forEach((t,e)=>{Pa[t]=function(i){return typeof i===t||"a"+(e<1?"n ":" ")+t}});const Qf={};Pa.transitional=function(e,n,i){function r(s,o){return"[Axios v"+vu+"] Transitional option '"+s+"'"+o+(i?". "+i:"")}return(s,o,a)=>{if(e===!1)throw new he(r(o," has been removed"+(n?" in "+n:"")),he.ERR_DEPRECATED);return n&&!Qf[o]&&(Qf[o]=!0,console.warn(r(o," has been deprecated since v"+n+" and will be removed in the near future"))),e?e(s,o,a):!0}};Pa.spelling=function(e){return(n,i)=>(console.warn(`${i} is likely a misspelling of ${e}`),!0)};function lS(t,e,n){if(typeof t!="object"||t===null)throw new he("options must be an object",he.ERR_BAD_OPTION_VALUE);const i=Object.keys(t);let r=i.length;for(;r-- >0;){const s=i[r],o=Object.prototype.hasOwnProperty.call(e,s)?e[s]:void 0;if(o){const a=t[s],l=a===void 0||o(a,s,t);if(l!==!0)throw new he("option "+s+" must be "+l,he.ERR_BAD_OPTION_VALUE);continue}if(n!==!0)throw new he("Unknown option "+s,he.ERR_BAD_OPTION)}}const Yo={assertOptions:lS,validators:Pa},Ut=Yo.validators,al=t=>{if(t==null||C.isPlainObject(t)||t instanceof Ct)return!0;try{return C.isObject(t)&&C.getSafeProp(t,Symbol.toStringTag)==="AxiosHeaders"&&["toJSON","set","get","has","delete","clear","normalize","concat","toString",Symbol.iterator].every(e=>C.isFunction(C.getSafeProp(t,e)))}catch{return!1}};let dr=class{constructor(e){this.defaults=e||{},this.interceptors={request:new If,response:new If}}async request(e,n){try{return await this._request(e,n)}catch(i){if(i instanceof Error)try{let r={};Error.captureStackTrace?Error.captureStackTrace(r):r=new Error;const s=r.stack;let o="";if(typeof s=="string"){const a=s.indexOf(`
`);o=a===-1?"":s.slice(a+1)}if(!i.stack)i.stack=o;else if(o){const a=o.indexOf(`
`),l=a===-1?-1:o.indexOf(`
`,a+1),c=l===-1?o:o.slice(l+1),u=String(i.stack),f=ex(i,u),h=f===-1?u:u.slice(0,f),m=f===-1?"":u.slice(f);h.endsWith(c)||(i.stack=h+`
`+o+m)}}catch{}throw i}}_request(e,n){typeof e=="string"?(n=n||{},n.url=e):n=e||{},n=_r(this.defaults,n);const{transitional:i,paramsSerializer:r,headers:s}=n;i!==void 0&&Yo.assertOptions(i,{silentJSONParsing:Ut.transitional(Ut.boolean),forcedJSONParsing:Ut.transitional(Ut.boolean),clarifyTimeoutError:Ut.transitional(Ut.boolean),legacyInterceptorReqResOrdering:Ut.transitional(Ut.boolean),advertiseZstdAcceptEncoding:Ut.transitional(Ut.boolean),validateStatusUndefinedResolves:Ut.transitional(Ut.boolean),encodeBasicAuthUsername:Ut.transitional(Ut.boolean)},!1),r!=null&&(C.isFunction(r)?n.paramsSerializer={serialize:r}:Yo.assertOptions(r,{encode:Ut.function,serialize:Ut.function},!0)),n.allowAbsoluteUrls!==void 0||(C.hasOwnProp(this.defaults,"allowAbsoluteUrls")&&this.defaults.allowAbsoluteUrls!==void 0?n.allowAbsoluteUrls=this.defaults.allowAbsoluteUrls:n.allowAbsoluteUrls=!0),Yo.assertOptions(n,{baseUrl:Ut.spelling("baseURL"),withXsrfToken:Ut.spelling("withXSRFToken")},!0),n.method=(C.getSafeProp(n,"method")||C.getSafeProp(this.defaults,"method")||"get").toLowerCase();const o=C.getSafeProp(s,"common"),a=C.getSafeProp(s,n.method),l=s&&C.merge(al(o)?o:void 0,al(a)?a:void 0);s&&C.forEach(Zp.concat("common"),p=>{al(C.getSafeProp(s,p))&&delete s[p]}),n.headers=Ct.concat(l,s);const c=[];let u=!0;this.interceptors.request.forEach(function(d){if(typeof d.runWhen=="function"&&d.runWhen(n)===!1)return;u=u&&d.synchronous;const b=n.transitional||gu;b&&b.legacyInterceptorReqResOrdering?c.unshift(d.fulfilled,d.rejected):c.push(d.fulfilled,d.rejected)});const f=[];this.interceptors.response.forEach(function(d){f.push(d.fulfilled,d.rejected)});let h,m=0,v;if(!u){const p=[ol.bind(this),void 0];for(p.unshift(...c),p.push(...f),v=p.length,h=Promise.resolve(n);m<v;)h=h.then(p[m++],p[m++]);return h}v=c.length;let x=n;for(;m<v;){const p=c[m++],d=c[m++];try{x=p?p(x):x}catch(b){if(!d){h=Promise.reject(b);break}try{const S=d.call(this,b);C.isThenable(S)&&(h=Promise.resolve(S).then(()=>ol.call(this,x)))}catch(S){h=Promise.reject(S)}break}}if(!h)try{h=ol.call(this,x)}catch(p){h=Promise.reject(p)}for(m=0,v=f.length;m<v;)h=h.then(f[m++],f[m++]);return h}getUri(e){e=_r(this.defaults,e),cm(e,()=>js.getAdapter(e.adapter||ls.adapter,e));const n=nm(e.baseURL,e.url,e.allowAbsoluteUrls,e);return Xp(n,e.params,e.paramsSerializer)}};C.forEach(["delete","get","head","options"],function(e){dr.prototype[e]=async function(n,i){return this.request(_r(i||{},{method:e,url:n,data:i&&C.hasOwnProp(i,"data")?i.data:void 0}))}});C.forEach(["post","put","patch","query"],function(e){function n(i){return async function(s,o,a){return this.request(_r(a||{},{method:e,headers:i?{"Content-Type":"multipart/form-data"}:{},url:s,data:o}))}}dr.prototype[e]=n(),e!=="query"&&(dr.prototype[e+"Form"]=n(!0))});let cS=class um{constructor(e){if(typeof e!="function")throw new TypeError("executor must be a function.");let n;this.promise=new Promise(function(s){n=s});const i=this;this.promise.then(r=>{if(!i._listeners)return;let s=i._listeners.length;for(;s-- >0;)i._listeners[s](r);i._listeners=null}),this.promise.then=r=>{let s;const o=new Promise(a=>{i.subscribe(a),s=a}).then(r);return o.cancel=function(){i.unsubscribe(s)},o},e(function(s,o,a){i.reason||(i.reason=new ro(s,o,a),n(i.reason))})}throwIfRequested(){if(this.reason)throw this.reason}subscribe(e){if(this.reason){e(this.reason);return}this._listeners?this._listeners.push(e):this._listeners=[e]}unsubscribe(e){if(!this._listeners)return;const n=this._listeners.indexOf(e);n!==-1&&this._listeners.splice(n,1)}toAbortSignal(){const e=new AbortController,n=i=>{e.abort(i)};return this.subscribe(n),e.signal.unsubscribe=()=>this.unsubscribe(n),e.signal}static source(){let e;return{token:new um(function(r){e=r}),cancel:e}}};function uS(t){return function(n){return t.apply(null,n)}}function fS(t){return C.isObject(t)&&t.isAxiosError===!0}const Ko={Continue:100,SwitchingProtocols:101,Processing:102,EarlyHints:103,Ok:200,Created:201,Accepted:202,NonAuthoritativeInformation:203,NoContent:204,ResetContent:205,PartialContent:206,MultiStatus:207,AlreadyReported:208,ImUsed:226,MultipleChoices:300,MovedPermanently:301,Found:302,SeeOther:303,NotModified:304,UseProxy:305,Unused:306,TemporaryRedirect:307,PermanentRedirect:308,BadRequest:400,Unauthorized:401,PaymentRequired:402,Forbidden:403,NotFound:404,MethodNotAllowed:405,NotAcceptable:406,ProxyAuthenticationRequired:407,RequestTimeout:408,Conflict:409,Gone:410,LengthRequired:411,PreconditionFailed:412,PayloadTooLarge:413,ContentTooLarge:413,UriTooLong:414,UnsupportedMediaType:415,RangeNotSatisfiable:416,ExpectationFailed:417,ImATeapot:418,MisdirectedRequest:421,UnprocessableEntity:422,UnprocessableContent:422,Locked:423,FailedDependency:424,TooEarly:425,UpgradeRequired:426,PreconditionRequired:428,TooManyRequests:429,RequestHeaderFieldsTooLarge:431,UnavailableForLegalReasons:451,InternalServerError:500,NotImplemented:501,BadGateway:502,ServiceUnavailable:503,GatewayTimeout:504,HttpVersionNotSupported:505,VariantAlsoNegotiates:506,InsufficientStorage:507,LoopDetected:508,NotExtended:510,NetworkAuthenticationRequired:511,WebServerReturnsAnUnknownError:520,WebServerIsDown:521,ConnectionTimedOut:522,OriginIsUnreachable:523,TimeoutOccurred:524,SslHandshakeFailed:525,InvalidSslCertificate:526};Object.entries(Ko).forEach(([t,e])=>{Ko[e]===void 0&&(Ko[e]=t)});function fm(t){const e=new dr(t),n=Lp(dr.prototype.request,e);return C.extend(n,dr.prototype,e,{allOwnKeys:!0}),C.extend(n,e,null,{allOwnKeys:!0}),n.create=function(r){return fm(_r(t,r))},n}const Et=fm(ls);Et.Axios=dr;Et.CanceledError=ro;Et.CancelToken=cS;Et.isCancel=Jp;Et.VERSION=vu;Et.toFormData=Ca;Et.AxiosError=he;Et.Cancel=Et.CanceledError;Et.all=function(e){return Promise.all(e)};Et.spread=uS;Et.isAxiosError=fS;Et.mergeConfig=_r;Et.AxiosHeaders=Ct;Et.formToJSON=t=>Kp(C.isHTMLForm(t)?new FormData(t):t);Et.getAdapter=js.getAdapter;Et.HttpStatusCode=Ko;Et.default=Et;const{Axios:jP,AxiosError:YP,CanceledError:KP,isCancel:ZP,CancelToken:JP,VERSION:QP,all:eD,Cancel:tD,isAxiosError:nD,spread:iD,toFormData:rD,AxiosHeaders:sD,HttpStatusCode:oD,formToJSON:aD,getAdapter:lD,mergeConfig:cD,create:uD}=Et;class dS{constructor(e=""){this.client=Et.create({baseURL:e,timeout:1e4,headers:{"Content-Type":"application/json"}})}async get(e){return(await this.client.get(e)).data}async post(e,n){return(await this.client.post(e,n??{})).data}async put(e,n){return(await this.client.put(e,n??{})).data}async del(e){return(await this.client.delete(e)).data}async getBlob(e){return(await this.client.get(e,{responseType:"blob"})).data}}const kr=new dS(""),ed=new Map;function hS(t){const e=t.strings,n=t.classes.map(([r,s,o,a,l,c,u,f])=>({id:r,name:e[s]??"",module:e[o]??"",file:e[a]??"",line:l,doc:e[c]??"",bases:u.map(h=>e[h]??""),methods:f.map(([h,m,v])=>({name:e[h]??"",signature:e[m]??"()",kind:e[v]??"member"}))})),i=t.edges.map(([r,s,o])=>({srcId:r,dstId:s,kind:e[o]??"uses"}));return{classes:n,edges:i}}async function pS(){const[t,e,n,i,r]=await Promise.all([kr.get("./deck_data/metadata.json"),kr.get("./deck_data/phases.json"),kr.get("./deck_data/milestones.json"),kr.get("./deck_data/uml.bundle.json"),kr.get("./deck_data/modules.bundle.json")]),s=hS(i);return{metadata:t,phases:e,milestones:n,classes:s.classes,edges:s.edges,modules:r.modules}}async function mS(t){const e=ed.get(t);if(e)return e;const n=await kr.get(`./deck_data/cfg/${t}.json`);return ed.set(t,n),n}const gS=new Set(["main","phase","milestones","milestone","uml","module"]);function td(t){const e=t.replace(/^#\/?/,""),[n,i]=e.split("?"),r=gS.has(n)?n:"main",s=new URLSearchParams(i??""),o=s.get("cls");return{page:r,p:s.get("p")??void 0,m:s.get("m")??void 0,mod:s.get("mod")??void 0,cls:o!==null&&Number.isFinite(Number(o))?Number(o):void 0,fn:s.get("fn")??void 0}}function _S(t){const e=new URLSearchParams;t.p&&e.set("p",t.p),t.m&&e.set("m",t.m),t.mod&&e.set("mod",t.mod),t.cls!==void 0&&e.set("cls",String(t.cls)),t.fn&&e.set("fn",t.fn);const n=e.toString();return`#/${t.page}${n?`?${n}`:""}`}function vS(){const t=ri(td(window.location.hash));function e(){t.value=td(window.location.hash)}function n(i){const r=_S(i);window.location.hash!==r?window.location.hash=r:t.value=i}return Ea(()=>{window.addEventListener("hashchange",e),window.location.hash||(window.location.hash="#/main")}),lu(()=>{window.removeEventListener("hashchange",e)}),{nav:t,navigate:n}}/**
 * @license
 * Copyright 2010-2024 Three.js Authors
 * SPDX-License-Identifier: MIT
 */const xu="170",xS=0,nd=1,SS=2,dm=1,yS=2,Jn=3,Hi=0,Zt=1,ii=2,Oi=0,Xr=1,id=2,rd=3,sd=4,MS=5,ir=100,ES=101,bS=102,TS=103,AS=104,wS=200,RS=201,CS=202,PS=203,rc=204,sc=205,DS=206,LS=207,US=208,IS=209,OS=210,NS=211,FS=212,BS=213,zS=214,oc=0,ac=1,lc=2,Zr=3,cc=4,uc=5,fc=6,dc=7,hm=0,HS=1,kS=2,Ni=0,VS=1,GS=2,WS=3,XS=4,$S=5,qS=6,jS=7,pm=300,Jr=301,Qr=302,hc=303,pc=304,Da=306,mc=1e3,lr=1001,gc=1002,bn=1003,YS=1004,xo=1005,On=1006,ll=1007,cr=1008,pi=1009,mm=1010,gm=1011,Ys=1012,Su=1013,vr=1014,si=1015,so=1016,yu=1017,Mu=1018,es=1020,_m=35902,vm=1021,xm=1022,yn=1023,Sm=1024,ym=1025,$r=1026,ts=1027,Mm=1028,Eu=1029,Em=1030,bu=1031,Tu=1033,Zo=33776,Jo=33777,Qo=33778,ea=33779,_c=35840,vc=35841,xc=35842,Sc=35843,yc=36196,Mc=37492,Ec=37496,bc=37808,Tc=37809,Ac=37810,wc=37811,Rc=37812,Cc=37813,Pc=37814,Dc=37815,Lc=37816,Uc=37817,Ic=37818,Oc=37819,Nc=37820,Fc=37821,ta=36492,Bc=36494,zc=36495,bm=36283,Hc=36284,kc=36285,Vc=36286,KS=3200,ZS=3201,JS=0,QS=1,Ui="",cn="srgb",cs="srgb-linear",La="linear",at="srgb",Ar=7680,od=519,ey=512,ty=513,ny=514,Tm=515,iy=516,ry=517,sy=518,oy=519,ad=35044,ld="300 es",oi=2e3,pa=2001;class us{addEventListener(e,n){this._listeners===void 0&&(this._listeners={});const i=this._listeners;i[e]===void 0&&(i[e]=[]),i[e].indexOf(n)===-1&&i[e].push(n)}hasEventListener(e,n){if(this._listeners===void 0)return!1;const i=this._listeners;return i[e]!==void 0&&i[e].indexOf(n)!==-1}removeEventListener(e,n){if(this._listeners===void 0)return;const r=this._listeners[e];if(r!==void 0){const s=r.indexOf(n);s!==-1&&r.splice(s,1)}}dispatchEvent(e){if(this._listeners===void 0)return;const i=this._listeners[e.type];if(i!==void 0){e.target=this;const r=i.slice(0);for(let s=0,o=r.length;s<o;s++)r[s].call(this,e);e.target=null}}}const Bt=["00","01","02","03","04","05","06","07","08","09","0a","0b","0c","0d","0e","0f","10","11","12","13","14","15","16","17","18","19","1a","1b","1c","1d","1e","1f","20","21","22","23","24","25","26","27","28","29","2a","2b","2c","2d","2e","2f","30","31","32","33","34","35","36","37","38","39","3a","3b","3c","3d","3e","3f","40","41","42","43","44","45","46","47","48","49","4a","4b","4c","4d","4e","4f","50","51","52","53","54","55","56","57","58","59","5a","5b","5c","5d","5e","5f","60","61","62","63","64","65","66","67","68","69","6a","6b","6c","6d","6e","6f","70","71","72","73","74","75","76","77","78","79","7a","7b","7c","7d","7e","7f","80","81","82","83","84","85","86","87","88","89","8a","8b","8c","8d","8e","8f","90","91","92","93","94","95","96","97","98","99","9a","9b","9c","9d","9e","9f","a0","a1","a2","a3","a4","a5","a6","a7","a8","a9","aa","ab","ac","ad","ae","af","b0","b1","b2","b3","b4","b5","b6","b7","b8","b9","ba","bb","bc","bd","be","bf","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","ca","cb","cc","cd","ce","cf","d0","d1","d2","d3","d4","d5","d6","d7","d8","d9","da","db","dc","dd","de","df","e0","e1","e2","e3","e4","e5","e6","e7","e8","e9","ea","eb","ec","ed","ee","ef","f0","f1","f2","f3","f4","f5","f6","f7","f8","f9","fa","fb","fc","fd","fe","ff"],cl=Math.PI/180,Gc=180/Math.PI;function oo(){const t=Math.random()*4294967295|0,e=Math.random()*4294967295|0,n=Math.random()*4294967295|0,i=Math.random()*4294967295|0;return(Bt[t&255]+Bt[t>>8&255]+Bt[t>>16&255]+Bt[t>>24&255]+"-"+Bt[e&255]+Bt[e>>8&255]+"-"+Bt[e>>16&15|64]+Bt[e>>24&255]+"-"+Bt[n&63|128]+Bt[n>>8&255]+"-"+Bt[n>>16&255]+Bt[n>>24&255]+Bt[i&255]+Bt[i>>8&255]+Bt[i>>16&255]+Bt[i>>24&255]).toLowerCase()}function Yt(t,e,n){return Math.max(e,Math.min(n,t))}function ay(t,e){return(t%e+e)%e}function ul(t,e,n){return(1-n)*t+n*e}function Ms(t,e){switch(e.constructor){case Float32Array:return t;case Uint32Array:return t/4294967295;case Uint16Array:return t/65535;case Uint8Array:return t/255;case Int32Array:return Math.max(t/2147483647,-1);case Int16Array:return Math.max(t/32767,-1);case Int8Array:return Math.max(t/127,-1);default:throw new Error("Invalid component type.")}}function jt(t,e){switch(e.constructor){case Float32Array:return t;case Uint32Array:return Math.round(t*4294967295);case Uint16Array:return Math.round(t*65535);case Uint8Array:return Math.round(t*255);case Int32Array:return Math.round(t*2147483647);case Int16Array:return Math.round(t*32767);case Int8Array:return Math.round(t*127);default:throw new Error("Invalid component type.")}}class ft{constructor(e=0,n=0){ft.prototype.isVector2=!0,this.x=e,this.y=n}get width(){return this.x}set width(e){this.x=e}get height(){return this.y}set height(e){this.y=e}set(e,n){return this.x=e,this.y=n,this}setScalar(e){return this.x=e,this.y=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y)}copy(e){return this.x=e.x,this.y=e.y,this}add(e){return this.x+=e.x,this.y+=e.y,this}addScalar(e){return this.x+=e,this.y+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this}subScalar(e){return this.x-=e,this.y-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this}multiply(e){return this.x*=e.x,this.y*=e.y,this}multiplyScalar(e){return this.x*=e,this.y*=e,this}divide(e){return this.x/=e.x,this.y/=e.y,this}divideScalar(e){return this.multiplyScalar(1/e)}applyMatrix3(e){const n=this.x,i=this.y,r=e.elements;return this.x=r[0]*n+r[3]*i+r[6],this.y=r[1]*n+r[4]*i+r[7],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(e){return this.x*e.x+this.y*e.y}cross(e){return this.x*e.y-this.y*e.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(e){const n=Math.sqrt(this.lengthSq()*e.lengthSq());if(n===0)return Math.PI/2;const i=this.dot(e)/n;return Math.acos(Yt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const n=this.x-e.x,i=this.y-e.y;return n*n+i*i}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this}equals(e){return e.x===this.x&&e.y===this.y}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this}rotateAround(e,n){const i=Math.cos(n),r=Math.sin(n),s=this.x-e.x,o=this.y-e.y;return this.x=s*i-o*r+e.x,this.y=s*r+o*i+e.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}}class je{constructor(e,n,i,r,s,o,a,l,c){je.prototype.isMatrix3=!0,this.elements=[1,0,0,0,1,0,0,0,1],e!==void 0&&this.set(e,n,i,r,s,o,a,l,c)}set(e,n,i,r,s,o,a,l,c){const u=this.elements;return u[0]=e,u[1]=r,u[2]=a,u[3]=n,u[4]=s,u[5]=l,u[6]=i,u[7]=o,u[8]=c,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(e){const n=this.elements,i=e.elements;return n[0]=i[0],n[1]=i[1],n[2]=i[2],n[3]=i[3],n[4]=i[4],n[5]=i[5],n[6]=i[6],n[7]=i[7],n[8]=i[8],this}extractBasis(e,n,i){return e.setFromMatrix3Column(this,0),n.setFromMatrix3Column(this,1),i.setFromMatrix3Column(this,2),this}setFromMatrix4(e){const n=e.elements;return this.set(n[0],n[4],n[8],n[1],n[5],n[9],n[2],n[6],n[10]),this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,n){const i=e.elements,r=n.elements,s=this.elements,o=i[0],a=i[3],l=i[6],c=i[1],u=i[4],f=i[7],h=i[2],m=i[5],v=i[8],x=r[0],p=r[3],d=r[6],b=r[1],S=r[4],g=r[7],O=r[2],R=r[5],D=r[8];return s[0]=o*x+a*b+l*O,s[3]=o*p+a*S+l*R,s[6]=o*d+a*g+l*D,s[1]=c*x+u*b+f*O,s[4]=c*p+u*S+f*R,s[7]=c*d+u*g+f*D,s[2]=h*x+m*b+v*O,s[5]=h*p+m*S+v*R,s[8]=h*d+m*g+v*D,this}multiplyScalar(e){const n=this.elements;return n[0]*=e,n[3]*=e,n[6]*=e,n[1]*=e,n[4]*=e,n[7]*=e,n[2]*=e,n[5]*=e,n[8]*=e,this}determinant(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8];return n*o*u-n*a*c-i*s*u+i*a*l+r*s*c-r*o*l}invert(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8],f=u*o-a*c,h=a*l-u*s,m=c*s-o*l,v=n*f+i*h+r*m;if(v===0)return this.set(0,0,0,0,0,0,0,0,0);const x=1/v;return e[0]=f*x,e[1]=(r*c-u*i)*x,e[2]=(a*i-r*o)*x,e[3]=h*x,e[4]=(u*n-r*l)*x,e[5]=(r*s-a*n)*x,e[6]=m*x,e[7]=(i*l-c*n)*x,e[8]=(o*n-i*s)*x,this}transpose(){let e;const n=this.elements;return e=n[1],n[1]=n[3],n[3]=e,e=n[2],n[2]=n[6],n[6]=e,e=n[5],n[5]=n[7],n[7]=e,this}getNormalMatrix(e){return this.setFromMatrix4(e).invert().transpose()}transposeIntoArray(e){const n=this.elements;return e[0]=n[0],e[1]=n[3],e[2]=n[6],e[3]=n[1],e[4]=n[4],e[5]=n[7],e[6]=n[2],e[7]=n[5],e[8]=n[8],this}setUvTransform(e,n,i,r,s,o,a){const l=Math.cos(s),c=Math.sin(s);return this.set(i*l,i*c,-i*(l*o+c*a)+o+e,-r*c,r*l,-r*(-c*o+l*a)+a+n,0,0,1),this}scale(e,n){return this.premultiply(fl.makeScale(e,n)),this}rotate(e){return this.premultiply(fl.makeRotation(-e)),this}translate(e,n){return this.premultiply(fl.makeTranslation(e,n)),this}makeTranslation(e,n){return e.isVector2?this.set(1,0,e.x,0,1,e.y,0,0,1):this.set(1,0,e,0,1,n,0,0,1),this}makeRotation(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,-i,0,i,n,0,0,0,1),this}makeScale(e,n){return this.set(e,0,0,0,n,0,0,0,1),this}equals(e){const n=this.elements,i=e.elements;for(let r=0;r<9;r++)if(n[r]!==i[r])return!1;return!0}fromArray(e,n=0){for(let i=0;i<9;i++)this.elements[i]=e[i+n];return this}toArray(e=[],n=0){const i=this.elements;return e[n]=i[0],e[n+1]=i[1],e[n+2]=i[2],e[n+3]=i[3],e[n+4]=i[4],e[n+5]=i[5],e[n+6]=i[6],e[n+7]=i[7],e[n+8]=i[8],e}clone(){return new this.constructor().fromArray(this.elements)}}const fl=new je;function Am(t){for(let e=t.length-1;e>=0;--e)if(t[e]>=65535)return!0;return!1}function ma(t){return document.createElementNS("http://www.w3.org/1999/xhtml",t)}function ly(){const t=ma("canvas");return t.style.display="block",t}const cd={};function Ps(t){t in cd||(cd[t]=!0,console.warn(t))}function cy(t,e,n){return new Promise(function(i,r){function s(){switch(t.clientWaitSync(e,t.SYNC_FLUSH_COMMANDS_BIT,0)){case t.WAIT_FAILED:r();break;case t.TIMEOUT_EXPIRED:setTimeout(s,n);break;default:i()}}setTimeout(s,n)})}function uy(t){const e=t.elements;e[2]=.5*e[2]+.5*e[3],e[6]=.5*e[6]+.5*e[7],e[10]=.5*e[10]+.5*e[11],e[14]=.5*e[14]+.5*e[15]}function fy(t){const e=t.elements;e[11]===-1?(e[10]=-e[10]-1,e[14]=-e[14]):(e[10]=-e[10],e[14]=-e[14]+1)}const et={enabled:!0,workingColorSpace:cs,spaces:{},convert:function(t,e,n){return this.enabled===!1||e===n||!e||!n||(this.spaces[e].transfer===at&&(t.r=ui(t.r),t.g=ui(t.g),t.b=ui(t.b)),this.spaces[e].primaries!==this.spaces[n].primaries&&(t.applyMatrix3(this.spaces[e].toXYZ),t.applyMatrix3(this.spaces[n].fromXYZ)),this.spaces[n].transfer===at&&(t.r=qr(t.r),t.g=qr(t.g),t.b=qr(t.b))),t},fromWorkingColorSpace:function(t,e){return this.convert(t,this.workingColorSpace,e)},toWorkingColorSpace:function(t,e){return this.convert(t,e,this.workingColorSpace)},getPrimaries:function(t){return this.spaces[t].primaries},getTransfer:function(t){return t===Ui?La:this.spaces[t].transfer},getLuminanceCoefficients:function(t,e=this.workingColorSpace){return t.fromArray(this.spaces[e].luminanceCoefficients)},define:function(t){Object.assign(this.spaces,t)},_getMatrix:function(t,e,n){return t.copy(this.spaces[e].toXYZ).multiply(this.spaces[n].fromXYZ)},_getDrawingBufferColorSpace:function(t){return this.spaces[t].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(t=this.workingColorSpace){return this.spaces[t].workingColorSpaceConfig.unpackColorSpace}};function ui(t){return t<.04045?t*.0773993808:Math.pow(t*.9478672986+.0521327014,2.4)}function qr(t){return t<.0031308?t*12.92:1.055*Math.pow(t,.41666)-.055}const ud=[.64,.33,.3,.6,.15,.06],fd=[.2126,.7152,.0722],dd=[.3127,.329],hd=new je().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),pd=new je().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);et.define({[cs]:{primaries:ud,whitePoint:dd,transfer:La,toXYZ:hd,fromXYZ:pd,luminanceCoefficients:fd,workingColorSpaceConfig:{unpackColorSpace:cn},outputColorSpaceConfig:{drawingBufferColorSpace:cn}},[cn]:{primaries:ud,whitePoint:dd,transfer:at,toXYZ:hd,fromXYZ:pd,luminanceCoefficients:fd,outputColorSpaceConfig:{drawingBufferColorSpace:cn}}});let wr;class dy{static getDataURL(e){if(/^data:/i.test(e.src)||typeof HTMLCanvasElement>"u")return e.src;let n;if(e instanceof HTMLCanvasElement)n=e;else{wr===void 0&&(wr=ma("canvas")),wr.width=e.width,wr.height=e.height;const i=wr.getContext("2d");e instanceof ImageData?i.putImageData(e,0,0):i.drawImage(e,0,0,e.width,e.height),n=wr}return n.width>2048||n.height>2048?(console.warn("THREE.ImageUtils.getDataURL: Image converted to jpg for performance reasons",e),n.toDataURL("image/jpeg",.6)):n.toDataURL("image/png")}static sRGBToLinear(e){if(typeof HTMLImageElement<"u"&&e instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&e instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&e instanceof ImageBitmap){const n=ma("canvas");n.width=e.width,n.height=e.height;const i=n.getContext("2d");i.drawImage(e,0,0,e.width,e.height);const r=i.getImageData(0,0,e.width,e.height),s=r.data;for(let o=0;o<s.length;o++)s[o]=ui(s[o]/255)*255;return i.putImageData(r,0,0),n}else if(e.data){const n=e.data.slice(0);for(let i=0;i<n.length;i++)n instanceof Uint8Array||n instanceof Uint8ClampedArray?n[i]=Math.floor(ui(n[i]/255)*255):n[i]=ui(n[i]);return{data:n,width:e.width,height:e.height}}else return console.warn("THREE.ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied."),e}}let hy=0;class wm{constructor(e=null){this.isSource=!0,Object.defineProperty(this,"id",{value:hy++}),this.uuid=oo(),this.data=e,this.dataReady=!0,this.version=0}set needsUpdate(e){e===!0&&this.version++}toJSON(e){const n=e===void 0||typeof e=="string";if(!n&&e.images[this.uuid]!==void 0)return e.images[this.uuid];const i={uuid:this.uuid,url:""},r=this.data;if(r!==null){let s;if(Array.isArray(r)){s=[];for(let o=0,a=r.length;o<a;o++)r[o].isDataTexture?s.push(dl(r[o].image)):s.push(dl(r[o]))}else s=dl(r);i.url=s}return n||(e.images[this.uuid]=i),i}}function dl(t){return typeof HTMLImageElement<"u"&&t instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&t instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&t instanceof ImageBitmap?dy.getDataURL(t):t.data?{data:Array.from(t.data),width:t.width,height:t.height,type:t.data.constructor.name}:(console.warn("THREE.Texture: Unable to serialize Texture."),{})}let py=0;class Jt extends us{constructor(e=Jt.DEFAULT_IMAGE,n=Jt.DEFAULT_MAPPING,i=lr,r=lr,s=On,o=cr,a=yn,l=pi,c=Jt.DEFAULT_ANISOTROPY,u=Ui){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:py++}),this.uuid=oo(),this.name="",this.source=new wm(e),this.mipmaps=[],this.mapping=n,this.channel=0,this.wrapS=i,this.wrapT=r,this.magFilter=s,this.minFilter=o,this.anisotropy=c,this.format=a,this.internalFormat=null,this.type=l,this.offset=new ft(0,0),this.repeat=new ft(1,1),this.center=new ft(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new je,this.generateMipmaps=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=u,this.userData={},this.version=0,this.onUpdate=null,this.isRenderTargetTexture=!1,this.pmremVersion=0}get image(){return this.source.data}set image(e=null){this.source.data=e}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}clone(){return new this.constructor().copy(this)}copy(e){return this.name=e.name,this.source=e.source,this.mipmaps=e.mipmaps.slice(0),this.mapping=e.mapping,this.channel=e.channel,this.wrapS=e.wrapS,this.wrapT=e.wrapT,this.magFilter=e.magFilter,this.minFilter=e.minFilter,this.anisotropy=e.anisotropy,this.format=e.format,this.internalFormat=e.internalFormat,this.type=e.type,this.offset.copy(e.offset),this.repeat.copy(e.repeat),this.center.copy(e.center),this.rotation=e.rotation,this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrix.copy(e.matrix),this.generateMipmaps=e.generateMipmaps,this.premultiplyAlpha=e.premultiplyAlpha,this.flipY=e.flipY,this.unpackAlignment=e.unpackAlignment,this.colorSpace=e.colorSpace,this.userData=JSON.parse(JSON.stringify(e.userData)),this.needsUpdate=!0,this}toJSON(e){const n=e===void 0||typeof e=="string";if(!n&&e.textures[this.uuid]!==void 0)return e.textures[this.uuid];const i={metadata:{version:4.6,type:"Texture",generator:"Texture.toJSON"},uuid:this.uuid,name:this.name,image:this.source.toJSON(e).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(i.userData=this.userData),n||(e.textures[this.uuid]=i),i}dispose(){this.dispatchEvent({type:"dispose"})}transformUv(e){if(this.mapping!==pm)return e;if(e.applyMatrix3(this.matrix),e.x<0||e.x>1)switch(this.wrapS){case mc:e.x=e.x-Math.floor(e.x);break;case lr:e.x=e.x<0?0:1;break;case gc:Math.abs(Math.floor(e.x)%2)===1?e.x=Math.ceil(e.x)-e.x:e.x=e.x-Math.floor(e.x);break}if(e.y<0||e.y>1)switch(this.wrapT){case mc:e.y=e.y-Math.floor(e.y);break;case lr:e.y=e.y<0?0:1;break;case gc:Math.abs(Math.floor(e.y)%2)===1?e.y=Math.ceil(e.y)-e.y:e.y=e.y-Math.floor(e.y);break}return this.flipY&&(e.y=1-e.y),e}set needsUpdate(e){e===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(e){e===!0&&this.pmremVersion++}}Jt.DEFAULT_IMAGE=null;Jt.DEFAULT_MAPPING=pm;Jt.DEFAULT_ANISOTROPY=1;class Mt{constructor(e=0,n=0,i=0,r=1){Mt.prototype.isVector4=!0,this.x=e,this.y=n,this.z=i,this.w=r}get width(){return this.z}set width(e){this.z=e}get height(){return this.w}set height(e){this.w=e}set(e,n,i,r){return this.x=e,this.y=n,this.z=i,this.w=r,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this.w=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setW(e){return this.w=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;case 2:this.z=n;break;case 3:this.w=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this.w=e.w!==void 0?e.w:1,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this.w+=e.w,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this.w+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this.z=e.z+n.z,this.w=e.w+n.w,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this.z+=e.z*n,this.w+=e.w*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this.w-=e.w,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this.w-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this.z=e.z-n.z,this.w=e.w-n.w,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this.w*=e.w,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this.w*=e,this}applyMatrix4(e){const n=this.x,i=this.y,r=this.z,s=this.w,o=e.elements;return this.x=o[0]*n+o[4]*i+o[8]*r+o[12]*s,this.y=o[1]*n+o[5]*i+o[9]*r+o[13]*s,this.z=o[2]*n+o[6]*i+o[10]*r+o[14]*s,this.w=o[3]*n+o[7]*i+o[11]*r+o[15]*s,this}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this.w/=e.w,this}divideScalar(e){return this.multiplyScalar(1/e)}setAxisAngleFromQuaternion(e){this.w=2*Math.acos(e.w);const n=Math.sqrt(1-e.w*e.w);return n<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=e.x/n,this.y=e.y/n,this.z=e.z/n),this}setAxisAngleFromRotationMatrix(e){let n,i,r,s;const l=e.elements,c=l[0],u=l[4],f=l[8],h=l[1],m=l[5],v=l[9],x=l[2],p=l[6],d=l[10];if(Math.abs(u-h)<.01&&Math.abs(f-x)<.01&&Math.abs(v-p)<.01){if(Math.abs(u+h)<.1&&Math.abs(f+x)<.1&&Math.abs(v+p)<.1&&Math.abs(c+m+d-3)<.1)return this.set(1,0,0,0),this;n=Math.PI;const S=(c+1)/2,g=(m+1)/2,O=(d+1)/2,R=(u+h)/4,D=(f+x)/4,I=(v+p)/4;return S>g&&S>O?S<.01?(i=0,r=.707106781,s=.707106781):(i=Math.sqrt(S),r=R/i,s=D/i):g>O?g<.01?(i=.707106781,r=0,s=.707106781):(r=Math.sqrt(g),i=R/r,s=I/r):O<.01?(i=.707106781,r=.707106781,s=0):(s=Math.sqrt(O),i=D/s,r=I/s),this.set(i,r,s,n),this}let b=Math.sqrt((p-v)*(p-v)+(f-x)*(f-x)+(h-u)*(h-u));return Math.abs(b)<.001&&(b=1),this.x=(p-v)/b,this.y=(f-x)/b,this.z=(h-u)/b,this.w=Math.acos((c+m+d-1)/2),this}setFromMatrixPosition(e){const n=e.elements;return this.x=n[12],this.y=n[13],this.z=n[14],this.w=n[15],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this.w=Math.min(this.w,e.w),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this.w=Math.max(this.w,e.w),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this.z=Math.max(e.z,Math.min(n.z,this.z)),this.w=Math.max(e.w,Math.min(n.w,this.w)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this.z=Math.max(e,Math.min(n,this.z)),this.w=Math.max(e,Math.min(n,this.w)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z+this.w*e.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this.z+=(e.z-this.z)*n,this.w+=(e.w-this.w)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this.z=e.z+(n.z-e.z)*i,this.w=e.w+(n.w-e.w)*i,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z&&e.w===this.w}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this.z=e[n+2],this.w=e[n+3],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e[n+2]=this.z,e[n+3]=this.w,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this.z=e.getZ(n),this.w=e.getW(n),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}}class my extends us{constructor(e=1,n=1,i={}){super(),this.isRenderTarget=!0,this.width=e,this.height=n,this.depth=1,this.scissor=new Mt(0,0,e,n),this.scissorTest=!1,this.viewport=new Mt(0,0,e,n);const r={width:e,height:n,depth:1};i=Object.assign({generateMipmaps:!1,internalFormat:null,minFilter:On,depthBuffer:!0,stencilBuffer:!1,resolveDepthBuffer:!0,resolveStencilBuffer:!0,depthTexture:null,samples:0,count:1},i);const s=new Jt(r,i.mapping,i.wrapS,i.wrapT,i.magFilter,i.minFilter,i.format,i.type,i.anisotropy,i.colorSpace);s.flipY=!1,s.generateMipmaps=i.generateMipmaps,s.internalFormat=i.internalFormat,this.textures=[];const o=i.count;for(let a=0;a<o;a++)this.textures[a]=s.clone(),this.textures[a].isRenderTargetTexture=!0;this.depthBuffer=i.depthBuffer,this.stencilBuffer=i.stencilBuffer,this.resolveDepthBuffer=i.resolveDepthBuffer,this.resolveStencilBuffer=i.resolveStencilBuffer,this.depthTexture=i.depthTexture,this.samples=i.samples}get texture(){return this.textures[0]}set texture(e){this.textures[0]=e}setSize(e,n,i=1){if(this.width!==e||this.height!==n||this.depth!==i){this.width=e,this.height=n,this.depth=i;for(let r=0,s=this.textures.length;r<s;r++)this.textures[r].image.width=e,this.textures[r].image.height=n,this.textures[r].image.depth=i;this.dispose()}this.viewport.set(0,0,e,n),this.scissor.set(0,0,e,n)}clone(){return new this.constructor().copy(this)}copy(e){this.width=e.width,this.height=e.height,this.depth=e.depth,this.scissor.copy(e.scissor),this.scissorTest=e.scissorTest,this.viewport.copy(e.viewport),this.textures.length=0;for(let i=0,r=e.textures.length;i<r;i++)this.textures[i]=e.textures[i].clone(),this.textures[i].isRenderTargetTexture=!0;const n=Object.assign({},e.texture.image);return this.texture.source=new wm(n),this.depthBuffer=e.depthBuffer,this.stencilBuffer=e.stencilBuffer,this.resolveDepthBuffer=e.resolveDepthBuffer,this.resolveStencilBuffer=e.resolveStencilBuffer,e.depthTexture!==null&&(this.depthTexture=e.depthTexture.clone()),this.samples=e.samples,this}dispose(){this.dispatchEvent({type:"dispose"})}}class xr extends my{constructor(e=1,n=1,i={}){super(e,n,i),this.isWebGLRenderTarget=!0}}class Rm extends Jt{constructor(e=null,n=1,i=1,r=1){super(null),this.isDataArrayTexture=!0,this.image={data:e,width:n,height:i,depth:r},this.magFilter=bn,this.minFilter=bn,this.wrapR=lr,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1,this.layerUpdates=new Set}addLayerUpdate(e){this.layerUpdates.add(e)}clearLayerUpdates(){this.layerUpdates.clear()}}class gy extends Jt{constructor(e=null,n=1,i=1,r=1){super(null),this.isData3DTexture=!0,this.image={data:e,width:n,height:i,depth:r},this.magFilter=bn,this.minFilter=bn,this.wrapR=lr,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}}class ao{constructor(e=0,n=0,i=0,r=1){this.isQuaternion=!0,this._x=e,this._y=n,this._z=i,this._w=r}static slerpFlat(e,n,i,r,s,o,a){let l=i[r+0],c=i[r+1],u=i[r+2],f=i[r+3];const h=s[o+0],m=s[o+1],v=s[o+2],x=s[o+3];if(a===0){e[n+0]=l,e[n+1]=c,e[n+2]=u,e[n+3]=f;return}if(a===1){e[n+0]=h,e[n+1]=m,e[n+2]=v,e[n+3]=x;return}if(f!==x||l!==h||c!==m||u!==v){let p=1-a;const d=l*h+c*m+u*v+f*x,b=d>=0?1:-1,S=1-d*d;if(S>Number.EPSILON){const O=Math.sqrt(S),R=Math.atan2(O,d*b);p=Math.sin(p*R)/O,a=Math.sin(a*R)/O}const g=a*b;if(l=l*p+h*g,c=c*p+m*g,u=u*p+v*g,f=f*p+x*g,p===1-a){const O=1/Math.sqrt(l*l+c*c+u*u+f*f);l*=O,c*=O,u*=O,f*=O}}e[n]=l,e[n+1]=c,e[n+2]=u,e[n+3]=f}static multiplyQuaternionsFlat(e,n,i,r,s,o){const a=i[r],l=i[r+1],c=i[r+2],u=i[r+3],f=s[o],h=s[o+1],m=s[o+2],v=s[o+3];return e[n]=a*v+u*f+l*m-c*h,e[n+1]=l*v+u*h+c*f-a*m,e[n+2]=c*v+u*m+a*h-l*f,e[n+3]=u*v-a*f-l*h-c*m,e}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get w(){return this._w}set w(e){this._w=e,this._onChangeCallback()}set(e,n,i,r){return this._x=e,this._y=n,this._z=i,this._w=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(e){return this._x=e.x,this._y=e.y,this._z=e.z,this._w=e.w,this._onChangeCallback(),this}setFromEuler(e,n=!0){const i=e._x,r=e._y,s=e._z,o=e._order,a=Math.cos,l=Math.sin,c=a(i/2),u=a(r/2),f=a(s/2),h=l(i/2),m=l(r/2),v=l(s/2);switch(o){case"XYZ":this._x=h*u*f+c*m*v,this._y=c*m*f-h*u*v,this._z=c*u*v+h*m*f,this._w=c*u*f-h*m*v;break;case"YXZ":this._x=h*u*f+c*m*v,this._y=c*m*f-h*u*v,this._z=c*u*v-h*m*f,this._w=c*u*f+h*m*v;break;case"ZXY":this._x=h*u*f-c*m*v,this._y=c*m*f+h*u*v,this._z=c*u*v+h*m*f,this._w=c*u*f-h*m*v;break;case"ZYX":this._x=h*u*f-c*m*v,this._y=c*m*f+h*u*v,this._z=c*u*v-h*m*f,this._w=c*u*f+h*m*v;break;case"YZX":this._x=h*u*f+c*m*v,this._y=c*m*f+h*u*v,this._z=c*u*v-h*m*f,this._w=c*u*f-h*m*v;break;case"XZY":this._x=h*u*f-c*m*v,this._y=c*m*f-h*u*v,this._z=c*u*v+h*m*f,this._w=c*u*f+h*m*v;break;default:console.warn("THREE.Quaternion: .setFromEuler() encountered an unknown order: "+o)}return n===!0&&this._onChangeCallback(),this}setFromAxisAngle(e,n){const i=n/2,r=Math.sin(i);return this._x=e.x*r,this._y=e.y*r,this._z=e.z*r,this._w=Math.cos(i),this._onChangeCallback(),this}setFromRotationMatrix(e){const n=e.elements,i=n[0],r=n[4],s=n[8],o=n[1],a=n[5],l=n[9],c=n[2],u=n[6],f=n[10],h=i+a+f;if(h>0){const m=.5/Math.sqrt(h+1);this._w=.25/m,this._x=(u-l)*m,this._y=(s-c)*m,this._z=(o-r)*m}else if(i>a&&i>f){const m=2*Math.sqrt(1+i-a-f);this._w=(u-l)/m,this._x=.25*m,this._y=(r+o)/m,this._z=(s+c)/m}else if(a>f){const m=2*Math.sqrt(1+a-i-f);this._w=(s-c)/m,this._x=(r+o)/m,this._y=.25*m,this._z=(l+u)/m}else{const m=2*Math.sqrt(1+f-i-a);this._w=(o-r)/m,this._x=(s+c)/m,this._y=(l+u)/m,this._z=.25*m}return this._onChangeCallback(),this}setFromUnitVectors(e,n){let i=e.dot(n)+1;return i<Number.EPSILON?(i=0,Math.abs(e.x)>Math.abs(e.z)?(this._x=-e.y,this._y=e.x,this._z=0,this._w=i):(this._x=0,this._y=-e.z,this._z=e.y,this._w=i)):(this._x=e.y*n.z-e.z*n.y,this._y=e.z*n.x-e.x*n.z,this._z=e.x*n.y-e.y*n.x,this._w=i),this.normalize()}angleTo(e){return 2*Math.acos(Math.abs(Yt(this.dot(e),-1,1)))}rotateTowards(e,n){const i=this.angleTo(e);if(i===0)return this;const r=Math.min(1,n/i);return this.slerp(e,r),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(e){return this._x*e._x+this._y*e._y+this._z*e._z+this._w*e._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let e=this.length();return e===0?(this._x=0,this._y=0,this._z=0,this._w=1):(e=1/e,this._x=this._x*e,this._y=this._y*e,this._z=this._z*e,this._w=this._w*e),this._onChangeCallback(),this}multiply(e){return this.multiplyQuaternions(this,e)}premultiply(e){return this.multiplyQuaternions(e,this)}multiplyQuaternions(e,n){const i=e._x,r=e._y,s=e._z,o=e._w,a=n._x,l=n._y,c=n._z,u=n._w;return this._x=i*u+o*a+r*c-s*l,this._y=r*u+o*l+s*a-i*c,this._z=s*u+o*c+i*l-r*a,this._w=o*u-i*a-r*l-s*c,this._onChangeCallback(),this}slerp(e,n){if(n===0)return this;if(n===1)return this.copy(e);const i=this._x,r=this._y,s=this._z,o=this._w;let a=o*e._w+i*e._x+r*e._y+s*e._z;if(a<0?(this._w=-e._w,this._x=-e._x,this._y=-e._y,this._z=-e._z,a=-a):this.copy(e),a>=1)return this._w=o,this._x=i,this._y=r,this._z=s,this;const l=1-a*a;if(l<=Number.EPSILON){const m=1-n;return this._w=m*o+n*this._w,this._x=m*i+n*this._x,this._y=m*r+n*this._y,this._z=m*s+n*this._z,this.normalize(),this}const c=Math.sqrt(l),u=Math.atan2(c,a),f=Math.sin((1-n)*u)/c,h=Math.sin(n*u)/c;return this._w=o*f+this._w*h,this._x=i*f+this._x*h,this._y=r*f+this._y*h,this._z=s*f+this._z*h,this._onChangeCallback(),this}slerpQuaternions(e,n,i){return this.copy(e).slerp(n,i)}random(){const e=2*Math.PI*Math.random(),n=2*Math.PI*Math.random(),i=Math.random(),r=Math.sqrt(1-i),s=Math.sqrt(i);return this.set(r*Math.sin(e),r*Math.cos(e),s*Math.sin(n),s*Math.cos(n))}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._w===this._w}fromArray(e,n=0){return this._x=e[n],this._y=e[n+1],this._z=e[n+2],this._w=e[n+3],this._onChangeCallback(),this}toArray(e=[],n=0){return e[n]=this._x,e[n+1]=this._y,e[n+2]=this._z,e[n+3]=this._w,e}fromBufferAttribute(e,n){return this._x=e.getX(n),this._y=e.getY(n),this._z=e.getZ(n),this._w=e.getW(n),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}}class ${constructor(e=0,n=0,i=0){$.prototype.isVector3=!0,this.x=e,this.y=n,this.z=i}set(e,n,i){return i===void 0&&(i=this.z),this.x=e,this.y=n,this.z=i,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;case 2:this.z=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this.z=e.z+n.z,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this.z+=e.z*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this.z=e.z-n.z,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this}multiplyVectors(e,n){return this.x=e.x*n.x,this.y=e.y*n.y,this.z=e.z*n.z,this}applyEuler(e){return this.applyQuaternion(md.setFromEuler(e))}applyAxisAngle(e,n){return this.applyQuaternion(md.setFromAxisAngle(e,n))}applyMatrix3(e){const n=this.x,i=this.y,r=this.z,s=e.elements;return this.x=s[0]*n+s[3]*i+s[6]*r,this.y=s[1]*n+s[4]*i+s[7]*r,this.z=s[2]*n+s[5]*i+s[8]*r,this}applyNormalMatrix(e){return this.applyMatrix3(e).normalize()}applyMatrix4(e){const n=this.x,i=this.y,r=this.z,s=e.elements,o=1/(s[3]*n+s[7]*i+s[11]*r+s[15]);return this.x=(s[0]*n+s[4]*i+s[8]*r+s[12])*o,this.y=(s[1]*n+s[5]*i+s[9]*r+s[13])*o,this.z=(s[2]*n+s[6]*i+s[10]*r+s[14])*o,this}applyQuaternion(e){const n=this.x,i=this.y,r=this.z,s=e.x,o=e.y,a=e.z,l=e.w,c=2*(o*r-a*i),u=2*(a*n-s*r),f=2*(s*i-o*n);return this.x=n+l*c+o*f-a*u,this.y=i+l*u+a*c-s*f,this.z=r+l*f+s*u-o*c,this}project(e){return this.applyMatrix4(e.matrixWorldInverse).applyMatrix4(e.projectionMatrix)}unproject(e){return this.applyMatrix4(e.projectionMatrixInverse).applyMatrix4(e.matrixWorld)}transformDirection(e){const n=this.x,i=this.y,r=this.z,s=e.elements;return this.x=s[0]*n+s[4]*i+s[8]*r,this.y=s[1]*n+s[5]*i+s[9]*r,this.z=s[2]*n+s[6]*i+s[10]*r,this.normalize()}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this}divideScalar(e){return this.multiplyScalar(1/e)}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this.z=Math.max(e.z,Math.min(n.z,this.z)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this.z=Math.max(e,Math.min(n,this.z)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this.z+=(e.z-this.z)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this.z=e.z+(n.z-e.z)*i,this}cross(e){return this.crossVectors(this,e)}crossVectors(e,n){const i=e.x,r=e.y,s=e.z,o=n.x,a=n.y,l=n.z;return this.x=r*l-s*a,this.y=s*o-i*l,this.z=i*a-r*o,this}projectOnVector(e){const n=e.lengthSq();if(n===0)return this.set(0,0,0);const i=e.dot(this)/n;return this.copy(e).multiplyScalar(i)}projectOnPlane(e){return hl.copy(this).projectOnVector(e),this.sub(hl)}reflect(e){return this.sub(hl.copy(e).multiplyScalar(2*this.dot(e)))}angleTo(e){const n=Math.sqrt(this.lengthSq()*e.lengthSq());if(n===0)return Math.PI/2;const i=this.dot(e)/n;return Math.acos(Yt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const n=this.x-e.x,i=this.y-e.y,r=this.z-e.z;return n*n+i*i+r*r}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)+Math.abs(this.z-e.z)}setFromSpherical(e){return this.setFromSphericalCoords(e.radius,e.phi,e.theta)}setFromSphericalCoords(e,n,i){const r=Math.sin(n)*e;return this.x=r*Math.sin(i),this.y=Math.cos(n)*e,this.z=r*Math.cos(i),this}setFromCylindrical(e){return this.setFromCylindricalCoords(e.radius,e.theta,e.y)}setFromCylindricalCoords(e,n,i){return this.x=e*Math.sin(n),this.y=i,this.z=e*Math.cos(n),this}setFromMatrixPosition(e){const n=e.elements;return this.x=n[12],this.y=n[13],this.z=n[14],this}setFromMatrixScale(e){const n=this.setFromMatrixColumn(e,0).length(),i=this.setFromMatrixColumn(e,1).length(),r=this.setFromMatrixColumn(e,2).length();return this.x=n,this.y=i,this.z=r,this}setFromMatrixColumn(e,n){return this.fromArray(e.elements,n*4)}setFromMatrix3Column(e,n){return this.fromArray(e.elements,n*3)}setFromEuler(e){return this.x=e._x,this.y=e._y,this.z=e._z,this}setFromColor(e){return this.x=e.r,this.y=e.g,this.z=e.b,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this.z=e[n+2],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e[n+2]=this.z,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this.z=e.getZ(n),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){const e=Math.random()*Math.PI*2,n=Math.random()*2-1,i=Math.sqrt(1-n*n);return this.x=i*Math.cos(e),this.y=n,this.z=i*Math.sin(e),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}}const hl=new $,md=new ao;class lo{constructor(e=new $(1/0,1/0,1/0),n=new $(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=e,this.max=n}set(e,n){return this.min.copy(e),this.max.copy(n),this}setFromArray(e){this.makeEmpty();for(let n=0,i=e.length;n<i;n+=3)this.expandByPoint(gn.fromArray(e,n));return this}setFromBufferAttribute(e){this.makeEmpty();for(let n=0,i=e.count;n<i;n++)this.expandByPoint(gn.fromBufferAttribute(e,n));return this}setFromPoints(e){this.makeEmpty();for(let n=0,i=e.length;n<i;n++)this.expandByPoint(e[n]);return this}setFromCenterAndSize(e,n){const i=gn.copy(n).multiplyScalar(.5);return this.min.copy(e).sub(i),this.max.copy(e).add(i),this}setFromObject(e,n=!1){return this.makeEmpty(),this.expandByObject(e,n)}clone(){return new this.constructor().copy(this)}copy(e){return this.min.copy(e.min),this.max.copy(e.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(e){return this.isEmpty()?e.set(0,0,0):e.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(e){return this.isEmpty()?e.set(0,0,0):e.subVectors(this.max,this.min)}expandByPoint(e){return this.min.min(e),this.max.max(e),this}expandByVector(e){return this.min.sub(e),this.max.add(e),this}expandByScalar(e){return this.min.addScalar(-e),this.max.addScalar(e),this}expandByObject(e,n=!1){e.updateWorldMatrix(!1,!1);const i=e.geometry;if(i!==void 0){const s=i.getAttribute("position");if(n===!0&&s!==void 0&&e.isInstancedMesh!==!0)for(let o=0,a=s.count;o<a;o++)e.isMesh===!0?e.getVertexPosition(o,gn):gn.fromBufferAttribute(s,o),gn.applyMatrix4(e.matrixWorld),this.expandByPoint(gn);else e.boundingBox!==void 0?(e.boundingBox===null&&e.computeBoundingBox(),So.copy(e.boundingBox)):(i.boundingBox===null&&i.computeBoundingBox(),So.copy(i.boundingBox)),So.applyMatrix4(e.matrixWorld),this.union(So)}const r=e.children;for(let s=0,o=r.length;s<o;s++)this.expandByObject(r[s],n);return this}containsPoint(e){return e.x>=this.min.x&&e.x<=this.max.x&&e.y>=this.min.y&&e.y<=this.max.y&&e.z>=this.min.z&&e.z<=this.max.z}containsBox(e){return this.min.x<=e.min.x&&e.max.x<=this.max.x&&this.min.y<=e.min.y&&e.max.y<=this.max.y&&this.min.z<=e.min.z&&e.max.z<=this.max.z}getParameter(e,n){return n.set((e.x-this.min.x)/(this.max.x-this.min.x),(e.y-this.min.y)/(this.max.y-this.min.y),(e.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(e){return e.max.x>=this.min.x&&e.min.x<=this.max.x&&e.max.y>=this.min.y&&e.min.y<=this.max.y&&e.max.z>=this.min.z&&e.min.z<=this.max.z}intersectsSphere(e){return this.clampPoint(e.center,gn),gn.distanceToSquared(e.center)<=e.radius*e.radius}intersectsPlane(e){let n,i;return e.normal.x>0?(n=e.normal.x*this.min.x,i=e.normal.x*this.max.x):(n=e.normal.x*this.max.x,i=e.normal.x*this.min.x),e.normal.y>0?(n+=e.normal.y*this.min.y,i+=e.normal.y*this.max.y):(n+=e.normal.y*this.max.y,i+=e.normal.y*this.min.y),e.normal.z>0?(n+=e.normal.z*this.min.z,i+=e.normal.z*this.max.z):(n+=e.normal.z*this.max.z,i+=e.normal.z*this.min.z),n<=-e.constant&&i>=-e.constant}intersectsTriangle(e){if(this.isEmpty())return!1;this.getCenter(Es),yo.subVectors(this.max,Es),Rr.subVectors(e.a,Es),Cr.subVectors(e.b,Es),Pr.subVectors(e.c,Es),Ei.subVectors(Cr,Rr),bi.subVectors(Pr,Cr),qi.subVectors(Rr,Pr);let n=[0,-Ei.z,Ei.y,0,-bi.z,bi.y,0,-qi.z,qi.y,Ei.z,0,-Ei.x,bi.z,0,-bi.x,qi.z,0,-qi.x,-Ei.y,Ei.x,0,-bi.y,bi.x,0,-qi.y,qi.x,0];return!pl(n,Rr,Cr,Pr,yo)||(n=[1,0,0,0,1,0,0,0,1],!pl(n,Rr,Cr,Pr,yo))?!1:(Mo.crossVectors(Ei,bi),n=[Mo.x,Mo.y,Mo.z],pl(n,Rr,Cr,Pr,yo))}clampPoint(e,n){return n.copy(e).clamp(this.min,this.max)}distanceToPoint(e){return this.clampPoint(e,gn).distanceTo(e)}getBoundingSphere(e){return this.isEmpty()?e.makeEmpty():(this.getCenter(e.center),e.radius=this.getSize(gn).length()*.5),e}intersect(e){return this.min.max(e.min),this.max.min(e.max),this.isEmpty()&&this.makeEmpty(),this}union(e){return this.min.min(e.min),this.max.max(e.max),this}applyMatrix4(e){return this.isEmpty()?this:(qn[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(e),qn[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(e),qn[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(e),qn[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(e),qn[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(e),qn[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(e),qn[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(e),qn[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(e),this.setFromPoints(qn),this)}translate(e){return this.min.add(e),this.max.add(e),this}equals(e){return e.min.equals(this.min)&&e.max.equals(this.max)}}const qn=[new $,new $,new $,new $,new $,new $,new $,new $],gn=new $,So=new lo,Rr=new $,Cr=new $,Pr=new $,Ei=new $,bi=new $,qi=new $,Es=new $,yo=new $,Mo=new $,ji=new $;function pl(t,e,n,i,r){for(let s=0,o=t.length-3;s<=o;s+=3){ji.fromArray(t,s);const a=r.x*Math.abs(ji.x)+r.y*Math.abs(ji.y)+r.z*Math.abs(ji.z),l=e.dot(ji),c=n.dot(ji),u=i.dot(ji);if(Math.max(-Math.max(l,c,u),Math.min(l,c,u))>a)return!1}return!0}const _y=new lo,bs=new $,ml=new $;class Au{constructor(e=new $,n=-1){this.isSphere=!0,this.center=e,this.radius=n}set(e,n){return this.center.copy(e),this.radius=n,this}setFromPoints(e,n){const i=this.center;n!==void 0?i.copy(n):_y.setFromPoints(e).getCenter(i);let r=0;for(let s=0,o=e.length;s<o;s++)r=Math.max(r,i.distanceToSquared(e[s]));return this.radius=Math.sqrt(r),this}copy(e){return this.center.copy(e.center),this.radius=e.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(e){return e.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(e){return e.distanceTo(this.center)-this.radius}intersectsSphere(e){const n=this.radius+e.radius;return e.center.distanceToSquared(this.center)<=n*n}intersectsBox(e){return e.intersectsSphere(this)}intersectsPlane(e){return Math.abs(e.distanceToPoint(this.center))<=this.radius}clampPoint(e,n){const i=this.center.distanceToSquared(e);return n.copy(e),i>this.radius*this.radius&&(n.sub(this.center).normalize(),n.multiplyScalar(this.radius).add(this.center)),n}getBoundingBox(e){return this.isEmpty()?(e.makeEmpty(),e):(e.set(this.center,this.center),e.expandByScalar(this.radius),e)}applyMatrix4(e){return this.center.applyMatrix4(e),this.radius=this.radius*e.getMaxScaleOnAxis(),this}translate(e){return this.center.add(e),this}expandByPoint(e){if(this.isEmpty())return this.center.copy(e),this.radius=0,this;bs.subVectors(e,this.center);const n=bs.lengthSq();if(n>this.radius*this.radius){const i=Math.sqrt(n),r=(i-this.radius)*.5;this.center.addScaledVector(bs,r/i),this.radius+=r}return this}union(e){return e.isEmpty()?this:this.isEmpty()?(this.copy(e),this):(this.center.equals(e.center)===!0?this.radius=Math.max(this.radius,e.radius):(ml.subVectors(e.center,this.center).setLength(e.radius),this.expandByPoint(bs.copy(e.center).add(ml)),this.expandByPoint(bs.copy(e.center).sub(ml))),this)}equals(e){return e.center.equals(this.center)&&e.radius===this.radius}clone(){return new this.constructor().copy(this)}}const jn=new $,gl=new $,Eo=new $,Ti=new $,_l=new $,bo=new $,vl=new $;class vy{constructor(e=new $,n=new $(0,0,-1)){this.origin=e,this.direction=n}set(e,n){return this.origin.copy(e),this.direction.copy(n),this}copy(e){return this.origin.copy(e.origin),this.direction.copy(e.direction),this}at(e,n){return n.copy(this.origin).addScaledVector(this.direction,e)}lookAt(e){return this.direction.copy(e).sub(this.origin).normalize(),this}recast(e){return this.origin.copy(this.at(e,jn)),this}closestPointToPoint(e,n){n.subVectors(e,this.origin);const i=n.dot(this.direction);return i<0?n.copy(this.origin):n.copy(this.origin).addScaledVector(this.direction,i)}distanceToPoint(e){return Math.sqrt(this.distanceSqToPoint(e))}distanceSqToPoint(e){const n=jn.subVectors(e,this.origin).dot(this.direction);return n<0?this.origin.distanceToSquared(e):(jn.copy(this.origin).addScaledVector(this.direction,n),jn.distanceToSquared(e))}distanceSqToSegment(e,n,i,r){gl.copy(e).add(n).multiplyScalar(.5),Eo.copy(n).sub(e).normalize(),Ti.copy(this.origin).sub(gl);const s=e.distanceTo(n)*.5,o=-this.direction.dot(Eo),a=Ti.dot(this.direction),l=-Ti.dot(Eo),c=Ti.lengthSq(),u=Math.abs(1-o*o);let f,h,m,v;if(u>0)if(f=o*l-a,h=o*a-l,v=s*u,f>=0)if(h>=-v)if(h<=v){const x=1/u;f*=x,h*=x,m=f*(f+o*h+2*a)+h*(o*f+h+2*l)+c}else h=s,f=Math.max(0,-(o*h+a)),m=-f*f+h*(h+2*l)+c;else h=-s,f=Math.max(0,-(o*h+a)),m=-f*f+h*(h+2*l)+c;else h<=-v?(f=Math.max(0,-(-o*s+a)),h=f>0?-s:Math.min(Math.max(-s,-l),s),m=-f*f+h*(h+2*l)+c):h<=v?(f=0,h=Math.min(Math.max(-s,-l),s),m=h*(h+2*l)+c):(f=Math.max(0,-(o*s+a)),h=f>0?s:Math.min(Math.max(-s,-l),s),m=-f*f+h*(h+2*l)+c);else h=o>0?-s:s,f=Math.max(0,-(o*h+a)),m=-f*f+h*(h+2*l)+c;return i&&i.copy(this.origin).addScaledVector(this.direction,f),r&&r.copy(gl).addScaledVector(Eo,h),m}intersectSphere(e,n){jn.subVectors(e.center,this.origin);const i=jn.dot(this.direction),r=jn.dot(jn)-i*i,s=e.radius*e.radius;if(r>s)return null;const o=Math.sqrt(s-r),a=i-o,l=i+o;return l<0?null:a<0?this.at(l,n):this.at(a,n)}intersectsSphere(e){return this.distanceSqToPoint(e.center)<=e.radius*e.radius}distanceToPlane(e){const n=e.normal.dot(this.direction);if(n===0)return e.distanceToPoint(this.origin)===0?0:null;const i=-(this.origin.dot(e.normal)+e.constant)/n;return i>=0?i:null}intersectPlane(e,n){const i=this.distanceToPlane(e);return i===null?null:this.at(i,n)}intersectsPlane(e){const n=e.distanceToPoint(this.origin);return n===0||e.normal.dot(this.direction)*n<0}intersectBox(e,n){let i,r,s,o,a,l;const c=1/this.direction.x,u=1/this.direction.y,f=1/this.direction.z,h=this.origin;return c>=0?(i=(e.min.x-h.x)*c,r=(e.max.x-h.x)*c):(i=(e.max.x-h.x)*c,r=(e.min.x-h.x)*c),u>=0?(s=(e.min.y-h.y)*u,o=(e.max.y-h.y)*u):(s=(e.max.y-h.y)*u,o=(e.min.y-h.y)*u),i>o||s>r||((s>i||isNaN(i))&&(i=s),(o<r||isNaN(r))&&(r=o),f>=0?(a=(e.min.z-h.z)*f,l=(e.max.z-h.z)*f):(a=(e.max.z-h.z)*f,l=(e.min.z-h.z)*f),i>l||a>r)||((a>i||i!==i)&&(i=a),(l<r||r!==r)&&(r=l),r<0)?null:this.at(i>=0?i:r,n)}intersectsBox(e){return this.intersectBox(e,jn)!==null}intersectTriangle(e,n,i,r,s){_l.subVectors(n,e),bo.subVectors(i,e),vl.crossVectors(_l,bo);let o=this.direction.dot(vl),a;if(o>0){if(r)return null;a=1}else if(o<0)a=-1,o=-o;else return null;Ti.subVectors(this.origin,e);const l=a*this.direction.dot(bo.crossVectors(Ti,bo));if(l<0)return null;const c=a*this.direction.dot(_l.cross(Ti));if(c<0||l+c>o)return null;const u=-a*Ti.dot(vl);return u<0?null:this.at(u/o,s)}applyMatrix4(e){return this.origin.applyMatrix4(e),this.direction.transformDirection(e),this}equals(e){return e.origin.equals(this.origin)&&e.direction.equals(this.direction)}clone(){return new this.constructor().copy(this)}}class wt{constructor(e,n,i,r,s,o,a,l,c,u,f,h,m,v,x,p){wt.prototype.isMatrix4=!0,this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],e!==void 0&&this.set(e,n,i,r,s,o,a,l,c,u,f,h,m,v,x,p)}set(e,n,i,r,s,o,a,l,c,u,f,h,m,v,x,p){const d=this.elements;return d[0]=e,d[4]=n,d[8]=i,d[12]=r,d[1]=s,d[5]=o,d[9]=a,d[13]=l,d[2]=c,d[6]=u,d[10]=f,d[14]=h,d[3]=m,d[7]=v,d[11]=x,d[15]=p,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new wt().fromArray(this.elements)}copy(e){const n=this.elements,i=e.elements;return n[0]=i[0],n[1]=i[1],n[2]=i[2],n[3]=i[3],n[4]=i[4],n[5]=i[5],n[6]=i[6],n[7]=i[7],n[8]=i[8],n[9]=i[9],n[10]=i[10],n[11]=i[11],n[12]=i[12],n[13]=i[13],n[14]=i[14],n[15]=i[15],this}copyPosition(e){const n=this.elements,i=e.elements;return n[12]=i[12],n[13]=i[13],n[14]=i[14],this}setFromMatrix3(e){const n=e.elements;return this.set(n[0],n[3],n[6],0,n[1],n[4],n[7],0,n[2],n[5],n[8],0,0,0,0,1),this}extractBasis(e,n,i){return e.setFromMatrixColumn(this,0),n.setFromMatrixColumn(this,1),i.setFromMatrixColumn(this,2),this}makeBasis(e,n,i){return this.set(e.x,n.x,i.x,0,e.y,n.y,i.y,0,e.z,n.z,i.z,0,0,0,0,1),this}extractRotation(e){const n=this.elements,i=e.elements,r=1/Dr.setFromMatrixColumn(e,0).length(),s=1/Dr.setFromMatrixColumn(e,1).length(),o=1/Dr.setFromMatrixColumn(e,2).length();return n[0]=i[0]*r,n[1]=i[1]*r,n[2]=i[2]*r,n[3]=0,n[4]=i[4]*s,n[5]=i[5]*s,n[6]=i[6]*s,n[7]=0,n[8]=i[8]*o,n[9]=i[9]*o,n[10]=i[10]*o,n[11]=0,n[12]=0,n[13]=0,n[14]=0,n[15]=1,this}makeRotationFromEuler(e){const n=this.elements,i=e.x,r=e.y,s=e.z,o=Math.cos(i),a=Math.sin(i),l=Math.cos(r),c=Math.sin(r),u=Math.cos(s),f=Math.sin(s);if(e.order==="XYZ"){const h=o*u,m=o*f,v=a*u,x=a*f;n[0]=l*u,n[4]=-l*f,n[8]=c,n[1]=m+v*c,n[5]=h-x*c,n[9]=-a*l,n[2]=x-h*c,n[6]=v+m*c,n[10]=o*l}else if(e.order==="YXZ"){const h=l*u,m=l*f,v=c*u,x=c*f;n[0]=h+x*a,n[4]=v*a-m,n[8]=o*c,n[1]=o*f,n[5]=o*u,n[9]=-a,n[2]=m*a-v,n[6]=x+h*a,n[10]=o*l}else if(e.order==="ZXY"){const h=l*u,m=l*f,v=c*u,x=c*f;n[0]=h-x*a,n[4]=-o*f,n[8]=v+m*a,n[1]=m+v*a,n[5]=o*u,n[9]=x-h*a,n[2]=-o*c,n[6]=a,n[10]=o*l}else if(e.order==="ZYX"){const h=o*u,m=o*f,v=a*u,x=a*f;n[0]=l*u,n[4]=v*c-m,n[8]=h*c+x,n[1]=l*f,n[5]=x*c+h,n[9]=m*c-v,n[2]=-c,n[6]=a*l,n[10]=o*l}else if(e.order==="YZX"){const h=o*l,m=o*c,v=a*l,x=a*c;n[0]=l*u,n[4]=x-h*f,n[8]=v*f+m,n[1]=f,n[5]=o*u,n[9]=-a*u,n[2]=-c*u,n[6]=m*f+v,n[10]=h-x*f}else if(e.order==="XZY"){const h=o*l,m=o*c,v=a*l,x=a*c;n[0]=l*u,n[4]=-f,n[8]=c*u,n[1]=h*f+x,n[5]=o*u,n[9]=m*f-v,n[2]=v*f-m,n[6]=a*u,n[10]=x*f+h}return n[3]=0,n[7]=0,n[11]=0,n[12]=0,n[13]=0,n[14]=0,n[15]=1,this}makeRotationFromQuaternion(e){return this.compose(xy,e,Sy)}lookAt(e,n,i){const r=this.elements;return en.subVectors(e,n),en.lengthSq()===0&&(en.z=1),en.normalize(),Ai.crossVectors(i,en),Ai.lengthSq()===0&&(Math.abs(i.z)===1?en.x+=1e-4:en.z+=1e-4,en.normalize(),Ai.crossVectors(i,en)),Ai.normalize(),To.crossVectors(en,Ai),r[0]=Ai.x,r[4]=To.x,r[8]=en.x,r[1]=Ai.y,r[5]=To.y,r[9]=en.y,r[2]=Ai.z,r[6]=To.z,r[10]=en.z,this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,n){const i=e.elements,r=n.elements,s=this.elements,o=i[0],a=i[4],l=i[8],c=i[12],u=i[1],f=i[5],h=i[9],m=i[13],v=i[2],x=i[6],p=i[10],d=i[14],b=i[3],S=i[7],g=i[11],O=i[15],R=r[0],D=r[4],I=r[8],T=r[12],E=r[1],L=r[5],J=r[9],W=r[13],se=r[2],ae=r[6],Z=r[10],ee=r[14],V=r[3],pe=r[7],ve=r[11],Re=r[15];return s[0]=o*R+a*E+l*se+c*V,s[4]=o*D+a*L+l*ae+c*pe,s[8]=o*I+a*J+l*Z+c*ve,s[12]=o*T+a*W+l*ee+c*Re,s[1]=u*R+f*E+h*se+m*V,s[5]=u*D+f*L+h*ae+m*pe,s[9]=u*I+f*J+h*Z+m*ve,s[13]=u*T+f*W+h*ee+m*Re,s[2]=v*R+x*E+p*se+d*V,s[6]=v*D+x*L+p*ae+d*pe,s[10]=v*I+x*J+p*Z+d*ve,s[14]=v*T+x*W+p*ee+d*Re,s[3]=b*R+S*E+g*se+O*V,s[7]=b*D+S*L+g*ae+O*pe,s[11]=b*I+S*J+g*Z+O*ve,s[15]=b*T+S*W+g*ee+O*Re,this}multiplyScalar(e){const n=this.elements;return n[0]*=e,n[4]*=e,n[8]*=e,n[12]*=e,n[1]*=e,n[5]*=e,n[9]*=e,n[13]*=e,n[2]*=e,n[6]*=e,n[10]*=e,n[14]*=e,n[3]*=e,n[7]*=e,n[11]*=e,n[15]*=e,this}determinant(){const e=this.elements,n=e[0],i=e[4],r=e[8],s=e[12],o=e[1],a=e[5],l=e[9],c=e[13],u=e[2],f=e[6],h=e[10],m=e[14],v=e[3],x=e[7],p=e[11],d=e[15];return v*(+s*l*f-r*c*f-s*a*h+i*c*h+r*a*m-i*l*m)+x*(+n*l*m-n*c*h+s*o*h-r*o*m+r*c*u-s*l*u)+p*(+n*c*f-n*a*m-s*o*f+i*o*m+s*a*u-i*c*u)+d*(-r*a*u-n*l*f+n*a*h+r*o*f-i*o*h+i*l*u)}transpose(){const e=this.elements;let n;return n=e[1],e[1]=e[4],e[4]=n,n=e[2],e[2]=e[8],e[8]=n,n=e[6],e[6]=e[9],e[9]=n,n=e[3],e[3]=e[12],e[12]=n,n=e[7],e[7]=e[13],e[13]=n,n=e[11],e[11]=e[14],e[14]=n,this}setPosition(e,n,i){const r=this.elements;return e.isVector3?(r[12]=e.x,r[13]=e.y,r[14]=e.z):(r[12]=e,r[13]=n,r[14]=i),this}invert(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8],f=e[9],h=e[10],m=e[11],v=e[12],x=e[13],p=e[14],d=e[15],b=f*p*c-x*h*c+x*l*m-a*p*m-f*l*d+a*h*d,S=v*h*c-u*p*c-v*l*m+o*p*m+u*l*d-o*h*d,g=u*x*c-v*f*c+v*a*m-o*x*m-u*a*d+o*f*d,O=v*f*l-u*x*l-v*a*h+o*x*h+u*a*p-o*f*p,R=n*b+i*S+r*g+s*O;if(R===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);const D=1/R;return e[0]=b*D,e[1]=(x*h*s-f*p*s-x*r*m+i*p*m+f*r*d-i*h*d)*D,e[2]=(a*p*s-x*l*s+x*r*c-i*p*c-a*r*d+i*l*d)*D,e[3]=(f*l*s-a*h*s-f*r*c+i*h*c+a*r*m-i*l*m)*D,e[4]=S*D,e[5]=(u*p*s-v*h*s+v*r*m-n*p*m-u*r*d+n*h*d)*D,e[6]=(v*l*s-o*p*s-v*r*c+n*p*c+o*r*d-n*l*d)*D,e[7]=(o*h*s-u*l*s+u*r*c-n*h*c-o*r*m+n*l*m)*D,e[8]=g*D,e[9]=(v*f*s-u*x*s-v*i*m+n*x*m+u*i*d-n*f*d)*D,e[10]=(o*x*s-v*a*s+v*i*c-n*x*c-o*i*d+n*a*d)*D,e[11]=(u*a*s-o*f*s-u*i*c+n*f*c+o*i*m-n*a*m)*D,e[12]=O*D,e[13]=(u*x*r-v*f*r+v*i*h-n*x*h-u*i*p+n*f*p)*D,e[14]=(v*a*r-o*x*r-v*i*l+n*x*l+o*i*p-n*a*p)*D,e[15]=(o*f*r-u*a*r+u*i*l-n*f*l-o*i*h+n*a*h)*D,this}scale(e){const n=this.elements,i=e.x,r=e.y,s=e.z;return n[0]*=i,n[4]*=r,n[8]*=s,n[1]*=i,n[5]*=r,n[9]*=s,n[2]*=i,n[6]*=r,n[10]*=s,n[3]*=i,n[7]*=r,n[11]*=s,this}getMaxScaleOnAxis(){const e=this.elements,n=e[0]*e[0]+e[1]*e[1]+e[2]*e[2],i=e[4]*e[4]+e[5]*e[5]+e[6]*e[6],r=e[8]*e[8]+e[9]*e[9]+e[10]*e[10];return Math.sqrt(Math.max(n,i,r))}makeTranslation(e,n,i){return e.isVector3?this.set(1,0,0,e.x,0,1,0,e.y,0,0,1,e.z,0,0,0,1):this.set(1,0,0,e,0,1,0,n,0,0,1,i,0,0,0,1),this}makeRotationX(e){const n=Math.cos(e),i=Math.sin(e);return this.set(1,0,0,0,0,n,-i,0,0,i,n,0,0,0,0,1),this}makeRotationY(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,0,i,0,0,1,0,0,-i,0,n,0,0,0,0,1),this}makeRotationZ(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,-i,0,0,i,n,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(e,n){const i=Math.cos(n),r=Math.sin(n),s=1-i,o=e.x,a=e.y,l=e.z,c=s*o,u=s*a;return this.set(c*o+i,c*a-r*l,c*l+r*a,0,c*a+r*l,u*a+i,u*l-r*o,0,c*l-r*a,u*l+r*o,s*l*l+i,0,0,0,0,1),this}makeScale(e,n,i){return this.set(e,0,0,0,0,n,0,0,0,0,i,0,0,0,0,1),this}makeShear(e,n,i,r,s,o){return this.set(1,i,s,0,e,1,o,0,n,r,1,0,0,0,0,1),this}compose(e,n,i){const r=this.elements,s=n._x,o=n._y,a=n._z,l=n._w,c=s+s,u=o+o,f=a+a,h=s*c,m=s*u,v=s*f,x=o*u,p=o*f,d=a*f,b=l*c,S=l*u,g=l*f,O=i.x,R=i.y,D=i.z;return r[0]=(1-(x+d))*O,r[1]=(m+g)*O,r[2]=(v-S)*O,r[3]=0,r[4]=(m-g)*R,r[5]=(1-(h+d))*R,r[6]=(p+b)*R,r[7]=0,r[8]=(v+S)*D,r[9]=(p-b)*D,r[10]=(1-(h+x))*D,r[11]=0,r[12]=e.x,r[13]=e.y,r[14]=e.z,r[15]=1,this}decompose(e,n,i){const r=this.elements;let s=Dr.set(r[0],r[1],r[2]).length();const o=Dr.set(r[4],r[5],r[6]).length(),a=Dr.set(r[8],r[9],r[10]).length();this.determinant()<0&&(s=-s),e.x=r[12],e.y=r[13],e.z=r[14],_n.copy(this);const c=1/s,u=1/o,f=1/a;return _n.elements[0]*=c,_n.elements[1]*=c,_n.elements[2]*=c,_n.elements[4]*=u,_n.elements[5]*=u,_n.elements[6]*=u,_n.elements[8]*=f,_n.elements[9]*=f,_n.elements[10]*=f,n.setFromRotationMatrix(_n),i.x=s,i.y=o,i.z=a,this}makePerspective(e,n,i,r,s,o,a=oi){const l=this.elements,c=2*s/(n-e),u=2*s/(i-r),f=(n+e)/(n-e),h=(i+r)/(i-r);let m,v;if(a===oi)m=-(o+s)/(o-s),v=-2*o*s/(o-s);else if(a===pa)m=-o/(o-s),v=-o*s/(o-s);else throw new Error("THREE.Matrix4.makePerspective(): Invalid coordinate system: "+a);return l[0]=c,l[4]=0,l[8]=f,l[12]=0,l[1]=0,l[5]=u,l[9]=h,l[13]=0,l[2]=0,l[6]=0,l[10]=m,l[14]=v,l[3]=0,l[7]=0,l[11]=-1,l[15]=0,this}makeOrthographic(e,n,i,r,s,o,a=oi){const l=this.elements,c=1/(n-e),u=1/(i-r),f=1/(o-s),h=(n+e)*c,m=(i+r)*u;let v,x;if(a===oi)v=(o+s)*f,x=-2*f;else if(a===pa)v=s*f,x=-1*f;else throw new Error("THREE.Matrix4.makeOrthographic(): Invalid coordinate system: "+a);return l[0]=2*c,l[4]=0,l[8]=0,l[12]=-h,l[1]=0,l[5]=2*u,l[9]=0,l[13]=-m,l[2]=0,l[6]=0,l[10]=x,l[14]=-v,l[3]=0,l[7]=0,l[11]=0,l[15]=1,this}equals(e){const n=this.elements,i=e.elements;for(let r=0;r<16;r++)if(n[r]!==i[r])return!1;return!0}fromArray(e,n=0){for(let i=0;i<16;i++)this.elements[i]=e[i+n];return this}toArray(e=[],n=0){const i=this.elements;return e[n]=i[0],e[n+1]=i[1],e[n+2]=i[2],e[n+3]=i[3],e[n+4]=i[4],e[n+5]=i[5],e[n+6]=i[6],e[n+7]=i[7],e[n+8]=i[8],e[n+9]=i[9],e[n+10]=i[10],e[n+11]=i[11],e[n+12]=i[12],e[n+13]=i[13],e[n+14]=i[14],e[n+15]=i[15],e}}const Dr=new $,_n=new wt,xy=new $(0,0,0),Sy=new $(1,1,1),Ai=new $,To=new $,en=new $,gd=new wt,_d=new ao;class mi{constructor(e=0,n=0,i=0,r=mi.DEFAULT_ORDER){this.isEuler=!0,this._x=e,this._y=n,this._z=i,this._order=r}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get order(){return this._order}set order(e){this._order=e,this._onChangeCallback()}set(e,n,i,r=this._order){return this._x=e,this._y=n,this._z=i,this._order=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(e){return this._x=e._x,this._y=e._y,this._z=e._z,this._order=e._order,this._onChangeCallback(),this}setFromRotationMatrix(e,n=this._order,i=!0){const r=e.elements,s=r[0],o=r[4],a=r[8],l=r[1],c=r[5],u=r[9],f=r[2],h=r[6],m=r[10];switch(n){case"XYZ":this._y=Math.asin(Yt(a,-1,1)),Math.abs(a)<.9999999?(this._x=Math.atan2(-u,m),this._z=Math.atan2(-o,s)):(this._x=Math.atan2(h,c),this._z=0);break;case"YXZ":this._x=Math.asin(-Yt(u,-1,1)),Math.abs(u)<.9999999?(this._y=Math.atan2(a,m),this._z=Math.atan2(l,c)):(this._y=Math.atan2(-f,s),this._z=0);break;case"ZXY":this._x=Math.asin(Yt(h,-1,1)),Math.abs(h)<.9999999?(this._y=Math.atan2(-f,m),this._z=Math.atan2(-o,c)):(this._y=0,this._z=Math.atan2(l,s));break;case"ZYX":this._y=Math.asin(-Yt(f,-1,1)),Math.abs(f)<.9999999?(this._x=Math.atan2(h,m),this._z=Math.atan2(l,s)):(this._x=0,this._z=Math.atan2(-o,c));break;case"YZX":this._z=Math.asin(Yt(l,-1,1)),Math.abs(l)<.9999999?(this._x=Math.atan2(-u,c),this._y=Math.atan2(-f,s)):(this._x=0,this._y=Math.atan2(a,m));break;case"XZY":this._z=Math.asin(-Yt(o,-1,1)),Math.abs(o)<.9999999?(this._x=Math.atan2(h,c),this._y=Math.atan2(a,s)):(this._x=Math.atan2(-u,m),this._y=0);break;default:console.warn("THREE.Euler: .setFromRotationMatrix() encountered an unknown order: "+n)}return this._order=n,i===!0&&this._onChangeCallback(),this}setFromQuaternion(e,n,i){return gd.makeRotationFromQuaternion(e),this.setFromRotationMatrix(gd,n,i)}setFromVector3(e,n=this._order){return this.set(e.x,e.y,e.z,n)}reorder(e){return _d.setFromEuler(this),this.setFromQuaternion(_d,e)}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._order===this._order}fromArray(e){return this._x=e[0],this._y=e[1],this._z=e[2],e[3]!==void 0&&(this._order=e[3]),this._onChangeCallback(),this}toArray(e=[],n=0){return e[n]=this._x,e[n+1]=this._y,e[n+2]=this._z,e[n+3]=this._order,e}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}}mi.DEFAULT_ORDER="XYZ";class Cm{constructor(){this.mask=1}set(e){this.mask=(1<<e|0)>>>0}enable(e){this.mask|=1<<e|0}enableAll(){this.mask=-1}toggle(e){this.mask^=1<<e|0}disable(e){this.mask&=~(1<<e|0)}disableAll(){this.mask=0}test(e){return(this.mask&e.mask)!==0}isEnabled(e){return(this.mask&(1<<e|0))!==0}}let yy=0;const vd=new $,Lr=new ao,Yn=new wt,Ao=new $,Ts=new $,My=new $,Ey=new ao,xd=new $(1,0,0),Sd=new $(0,1,0),yd=new $(0,0,1),Md={type:"added"},by={type:"removed"},Ur={type:"childadded",child:null},xl={type:"childremoved",child:null};class sn extends us{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:yy++}),this.uuid=oo(),this.name="",this.type="Object3D",this.parent=null,this.children=[],this.up=sn.DEFAULT_UP.clone();const e=new $,n=new mi,i=new ao,r=new $(1,1,1);function s(){i.setFromEuler(n,!1)}function o(){n.setFromQuaternion(i,void 0,!1)}n._onChange(s),i._onChange(o),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:e},rotation:{configurable:!0,enumerable:!0,value:n},quaternion:{configurable:!0,enumerable:!0,value:i},scale:{configurable:!0,enumerable:!0,value:r},modelViewMatrix:{value:new wt},normalMatrix:{value:new je}}),this.matrix=new wt,this.matrixWorld=new wt,this.matrixAutoUpdate=sn.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=sn.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new Cm,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.userData={}}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(e){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(e),this.matrix.decompose(this.position,this.quaternion,this.scale)}applyQuaternion(e){return this.quaternion.premultiply(e),this}setRotationFromAxisAngle(e,n){this.quaternion.setFromAxisAngle(e,n)}setRotationFromEuler(e){this.quaternion.setFromEuler(e,!0)}setRotationFromMatrix(e){this.quaternion.setFromRotationMatrix(e)}setRotationFromQuaternion(e){this.quaternion.copy(e)}rotateOnAxis(e,n){return Lr.setFromAxisAngle(e,n),this.quaternion.multiply(Lr),this}rotateOnWorldAxis(e,n){return Lr.setFromAxisAngle(e,n),this.quaternion.premultiply(Lr),this}rotateX(e){return this.rotateOnAxis(xd,e)}rotateY(e){return this.rotateOnAxis(Sd,e)}rotateZ(e){return this.rotateOnAxis(yd,e)}translateOnAxis(e,n){return vd.copy(e).applyQuaternion(this.quaternion),this.position.add(vd.multiplyScalar(n)),this}translateX(e){return this.translateOnAxis(xd,e)}translateY(e){return this.translateOnAxis(Sd,e)}translateZ(e){return this.translateOnAxis(yd,e)}localToWorld(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(this.matrixWorld)}worldToLocal(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(Yn.copy(this.matrixWorld).invert())}lookAt(e,n,i){e.isVector3?Ao.copy(e):Ao.set(e,n,i);const r=this.parent;this.updateWorldMatrix(!0,!1),Ts.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?Yn.lookAt(Ts,Ao,this.up):Yn.lookAt(Ao,Ts,this.up),this.quaternion.setFromRotationMatrix(Yn),r&&(Yn.extractRotation(r.matrixWorld),Lr.setFromRotationMatrix(Yn),this.quaternion.premultiply(Lr.invert()))}add(e){if(arguments.length>1){for(let n=0;n<arguments.length;n++)this.add(arguments[n]);return this}return e===this?(console.error("THREE.Object3D.add: object can't be added as a child of itself.",e),this):(e&&e.isObject3D?(e.removeFromParent(),e.parent=this,this.children.push(e),e.dispatchEvent(Md),Ur.child=e,this.dispatchEvent(Ur),Ur.child=null):console.error("THREE.Object3D.add: object not an instance of THREE.Object3D.",e),this)}remove(e){if(arguments.length>1){for(let i=0;i<arguments.length;i++)this.remove(arguments[i]);return this}const n=this.children.indexOf(e);return n!==-1&&(e.parent=null,this.children.splice(n,1),e.dispatchEvent(by),xl.child=e,this.dispatchEvent(xl),xl.child=null),this}removeFromParent(){const e=this.parent;return e!==null&&e.remove(this),this}clear(){return this.remove(...this.children)}attach(e){return this.updateWorldMatrix(!0,!1),Yn.copy(this.matrixWorld).invert(),e.parent!==null&&(e.parent.updateWorldMatrix(!0,!1),Yn.multiply(e.parent.matrixWorld)),e.applyMatrix4(Yn),e.removeFromParent(),e.parent=this,this.children.push(e),e.updateWorldMatrix(!1,!0),e.dispatchEvent(Md),Ur.child=e,this.dispatchEvent(Ur),Ur.child=null,this}getObjectById(e){return this.getObjectByProperty("id",e)}getObjectByName(e){return this.getObjectByProperty("name",e)}getObjectByProperty(e,n){if(this[e]===n)return this;for(let i=0,r=this.children.length;i<r;i++){const o=this.children[i].getObjectByProperty(e,n);if(o!==void 0)return o}}getObjectsByProperty(e,n,i=[]){this[e]===n&&i.push(this);const r=this.children;for(let s=0,o=r.length;s<o;s++)r[s].getObjectsByProperty(e,n,i);return i}getWorldPosition(e){return this.updateWorldMatrix(!0,!1),e.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Ts,e,My),e}getWorldScale(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Ts,Ey,e),e}getWorldDirection(e){this.updateWorldMatrix(!0,!1);const n=this.matrixWorld.elements;return e.set(n[8],n[9],n[10]).normalize()}raycast(){}traverse(e){e(this);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].traverse(e)}traverseVisible(e){if(this.visible===!1)return;e(this);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].traverseVisible(e)}traverseAncestors(e){const n=this.parent;n!==null&&(e(n),n.traverseAncestors(e))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale),this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(e){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||e)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,e=!0);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].updateMatrixWorld(e)}updateWorldMatrix(e,n){const i=this.parent;if(e===!0&&i!==null&&i.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),n===!0){const r=this.children;for(let s=0,o=r.length;s<o;s++)r[s].updateWorldMatrix(!1,!0)}}toJSON(e){const n=e===void 0||typeof e=="string",i={};n&&(e={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},i.metadata={version:4.6,type:"Object",generator:"Object3D.toJSON"});const r={};r.uuid=this.uuid,r.type=this.type,this.name!==""&&(r.name=this.name),this.castShadow===!0&&(r.castShadow=!0),this.receiveShadow===!0&&(r.receiveShadow=!0),this.visible===!1&&(r.visible=!1),this.frustumCulled===!1&&(r.frustumCulled=!1),this.renderOrder!==0&&(r.renderOrder=this.renderOrder),Object.keys(this.userData).length>0&&(r.userData=this.userData),r.layers=this.layers.mask,r.matrix=this.matrix.toArray(),r.up=this.up.toArray(),this.matrixAutoUpdate===!1&&(r.matrixAutoUpdate=!1),this.isInstancedMesh&&(r.type="InstancedMesh",r.count=this.count,r.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(r.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(r.type="BatchedMesh",r.perObjectFrustumCulled=this.perObjectFrustumCulled,r.sortObjects=this.sortObjects,r.drawRanges=this._drawRanges,r.reservedRanges=this._reservedRanges,r.visibility=this._visibility,r.active=this._active,r.bounds=this._bounds.map(a=>({boxInitialized:a.boxInitialized,boxMin:a.box.min.toArray(),boxMax:a.box.max.toArray(),sphereInitialized:a.sphereInitialized,sphereRadius:a.sphere.radius,sphereCenter:a.sphere.center.toArray()})),r.maxInstanceCount=this._maxInstanceCount,r.maxVertexCount=this._maxVertexCount,r.maxIndexCount=this._maxIndexCount,r.geometryInitialized=this._geometryInitialized,r.geometryCount=this._geometryCount,r.matricesTexture=this._matricesTexture.toJSON(e),this._colorsTexture!==null&&(r.colorsTexture=this._colorsTexture.toJSON(e)),this.boundingSphere!==null&&(r.boundingSphere={center:r.boundingSphere.center.toArray(),radius:r.boundingSphere.radius}),this.boundingBox!==null&&(r.boundingBox={min:r.boundingBox.min.toArray(),max:r.boundingBox.max.toArray()}));function s(a,l){return a[l.uuid]===void 0&&(a[l.uuid]=l.toJSON(e)),l.uuid}if(this.isScene)this.background&&(this.background.isColor?r.background=this.background.toJSON():this.background.isTexture&&(r.background=this.background.toJSON(e).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(r.environment=this.environment.toJSON(e).uuid);else if(this.isMesh||this.isLine||this.isPoints){r.geometry=s(e.geometries,this.geometry);const a=this.geometry.parameters;if(a!==void 0&&a.shapes!==void 0){const l=a.shapes;if(Array.isArray(l))for(let c=0,u=l.length;c<u;c++){const f=l[c];s(e.shapes,f)}else s(e.shapes,l)}}if(this.isSkinnedMesh&&(r.bindMode=this.bindMode,r.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(s(e.skeletons,this.skeleton),r.skeleton=this.skeleton.uuid)),this.material!==void 0)if(Array.isArray(this.material)){const a=[];for(let l=0,c=this.material.length;l<c;l++)a.push(s(e.materials,this.material[l]));r.material=a}else r.material=s(e.materials,this.material);if(this.children.length>0){r.children=[];for(let a=0;a<this.children.length;a++)r.children.push(this.children[a].toJSON(e).object)}if(this.animations.length>0){r.animations=[];for(let a=0;a<this.animations.length;a++){const l=this.animations[a];r.animations.push(s(e.animations,l))}}if(n){const a=o(e.geometries),l=o(e.materials),c=o(e.textures),u=o(e.images),f=o(e.shapes),h=o(e.skeletons),m=o(e.animations),v=o(e.nodes);a.length>0&&(i.geometries=a),l.length>0&&(i.materials=l),c.length>0&&(i.textures=c),u.length>0&&(i.images=u),f.length>0&&(i.shapes=f),h.length>0&&(i.skeletons=h),m.length>0&&(i.animations=m),v.length>0&&(i.nodes=v)}return i.object=r,i;function o(a){const l=[];for(const c in a){const u=a[c];delete u.metadata,l.push(u)}return l}}clone(e){return new this.constructor().copy(this,e)}copy(e,n=!0){if(this.name=e.name,this.up.copy(e.up),this.position.copy(e.position),this.rotation.order=e.rotation.order,this.quaternion.copy(e.quaternion),this.scale.copy(e.scale),this.matrix.copy(e.matrix),this.matrixWorld.copy(e.matrixWorld),this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrixWorldAutoUpdate=e.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=e.matrixWorldNeedsUpdate,this.layers.mask=e.layers.mask,this.visible=e.visible,this.castShadow=e.castShadow,this.receiveShadow=e.receiveShadow,this.frustumCulled=e.frustumCulled,this.renderOrder=e.renderOrder,this.animations=e.animations.slice(),this.userData=JSON.parse(JSON.stringify(e.userData)),n===!0)for(let i=0;i<e.children.length;i++){const r=e.children[i];this.add(r.clone())}return this}}sn.DEFAULT_UP=new $(0,1,0);sn.DEFAULT_MATRIX_AUTO_UPDATE=!0;sn.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;const vn=new $,Kn=new $,Sl=new $,Zn=new $,Ir=new $,Or=new $,Ed=new $,yl=new $,Ml=new $,El=new $,bl=new Mt,Tl=new Mt,Al=new Mt;class Sn{constructor(e=new $,n=new $,i=new $){this.a=e,this.b=n,this.c=i}static getNormal(e,n,i,r){r.subVectors(i,n),vn.subVectors(e,n),r.cross(vn);const s=r.lengthSq();return s>0?r.multiplyScalar(1/Math.sqrt(s)):r.set(0,0,0)}static getBarycoord(e,n,i,r,s){vn.subVectors(r,n),Kn.subVectors(i,n),Sl.subVectors(e,n);const o=vn.dot(vn),a=vn.dot(Kn),l=vn.dot(Sl),c=Kn.dot(Kn),u=Kn.dot(Sl),f=o*c-a*a;if(f===0)return s.set(0,0,0),null;const h=1/f,m=(c*l-a*u)*h,v=(o*u-a*l)*h;return s.set(1-m-v,v,m)}static containsPoint(e,n,i,r){return this.getBarycoord(e,n,i,r,Zn)===null?!1:Zn.x>=0&&Zn.y>=0&&Zn.x+Zn.y<=1}static getInterpolation(e,n,i,r,s,o,a,l){return this.getBarycoord(e,n,i,r,Zn)===null?(l.x=0,l.y=0,"z"in l&&(l.z=0),"w"in l&&(l.w=0),null):(l.setScalar(0),l.addScaledVector(s,Zn.x),l.addScaledVector(o,Zn.y),l.addScaledVector(a,Zn.z),l)}static getInterpolatedAttribute(e,n,i,r,s,o){return bl.setScalar(0),Tl.setScalar(0),Al.setScalar(0),bl.fromBufferAttribute(e,n),Tl.fromBufferAttribute(e,i),Al.fromBufferAttribute(e,r),o.setScalar(0),o.addScaledVector(bl,s.x),o.addScaledVector(Tl,s.y),o.addScaledVector(Al,s.z),o}static isFrontFacing(e,n,i,r){return vn.subVectors(i,n),Kn.subVectors(e,n),vn.cross(Kn).dot(r)<0}set(e,n,i){return this.a.copy(e),this.b.copy(n),this.c.copy(i),this}setFromPointsAndIndices(e,n,i,r){return this.a.copy(e[n]),this.b.copy(e[i]),this.c.copy(e[r]),this}setFromAttributeAndIndices(e,n,i,r){return this.a.fromBufferAttribute(e,n),this.b.fromBufferAttribute(e,i),this.c.fromBufferAttribute(e,r),this}clone(){return new this.constructor().copy(this)}copy(e){return this.a.copy(e.a),this.b.copy(e.b),this.c.copy(e.c),this}getArea(){return vn.subVectors(this.c,this.b),Kn.subVectors(this.a,this.b),vn.cross(Kn).length()*.5}getMidpoint(e){return e.addVectors(this.a,this.b).add(this.c).multiplyScalar(1/3)}getNormal(e){return Sn.getNormal(this.a,this.b,this.c,e)}getPlane(e){return e.setFromCoplanarPoints(this.a,this.b,this.c)}getBarycoord(e,n){return Sn.getBarycoord(e,this.a,this.b,this.c,n)}getInterpolation(e,n,i,r,s){return Sn.getInterpolation(e,this.a,this.b,this.c,n,i,r,s)}containsPoint(e){return Sn.containsPoint(e,this.a,this.b,this.c)}isFrontFacing(e){return Sn.isFrontFacing(this.a,this.b,this.c,e)}intersectsBox(e){return e.intersectsTriangle(this)}closestPointToPoint(e,n){const i=this.a,r=this.b,s=this.c;let o,a;Ir.subVectors(r,i),Or.subVectors(s,i),yl.subVectors(e,i);const l=Ir.dot(yl),c=Or.dot(yl);if(l<=0&&c<=0)return n.copy(i);Ml.subVectors(e,r);const u=Ir.dot(Ml),f=Or.dot(Ml);if(u>=0&&f<=u)return n.copy(r);const h=l*f-u*c;if(h<=0&&l>=0&&u<=0)return o=l/(l-u),n.copy(i).addScaledVector(Ir,o);El.subVectors(e,s);const m=Ir.dot(El),v=Or.dot(El);if(v>=0&&m<=v)return n.copy(s);const x=m*c-l*v;if(x<=0&&c>=0&&v<=0)return a=c/(c-v),n.copy(i).addScaledVector(Or,a);const p=u*v-m*f;if(p<=0&&f-u>=0&&m-v>=0)return Ed.subVectors(s,r),a=(f-u)/(f-u+(m-v)),n.copy(r).addScaledVector(Ed,a);const d=1/(p+x+h);return o=x*d,a=h*d,n.copy(i).addScaledVector(Ir,o).addScaledVector(Or,a)}equals(e){return e.a.equals(this.a)&&e.b.equals(this.b)&&e.c.equals(this.c)}}const Pm={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},wi={h:0,s:0,l:0},wo={h:0,s:0,l:0};function wl(t,e,n){return n<0&&(n+=1),n>1&&(n-=1),n<1/6?t+(e-t)*6*n:n<1/2?e:n<2/3?t+(e-t)*6*(2/3-n):t}class lt{constructor(e,n,i){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(e,n,i)}set(e,n,i){if(n===void 0&&i===void 0){const r=e;r&&r.isColor?this.copy(r):typeof r=="number"?this.setHex(r):typeof r=="string"&&this.setStyle(r)}else this.setRGB(e,n,i);return this}setScalar(e){return this.r=e,this.g=e,this.b=e,this}setHex(e,n=cn){return e=Math.floor(e),this.r=(e>>16&255)/255,this.g=(e>>8&255)/255,this.b=(e&255)/255,et.toWorkingColorSpace(this,n),this}setRGB(e,n,i,r=et.workingColorSpace){return this.r=e,this.g=n,this.b=i,et.toWorkingColorSpace(this,r),this}setHSL(e,n,i,r=et.workingColorSpace){if(e=ay(e,1),n=Yt(n,0,1),i=Yt(i,0,1),n===0)this.r=this.g=this.b=i;else{const s=i<=.5?i*(1+n):i+n-i*n,o=2*i-s;this.r=wl(o,s,e+1/3),this.g=wl(o,s,e),this.b=wl(o,s,e-1/3)}return et.toWorkingColorSpace(this,r),this}setStyle(e,n=cn){function i(s){s!==void 0&&parseFloat(s)<1&&console.warn("THREE.Color: Alpha component of "+e+" will be ignored.")}let r;if(r=/^(\w+)\(([^\)]*)\)/.exec(e)){let s;const o=r[1],a=r[2];switch(o){case"rgb":case"rgba":if(s=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setRGB(Math.min(255,parseInt(s[1],10))/255,Math.min(255,parseInt(s[2],10))/255,Math.min(255,parseInt(s[3],10))/255,n);if(s=/^\s*(\d+)\%\s*,\s*(\d+)\%\s*,\s*(\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setRGB(Math.min(100,parseInt(s[1],10))/100,Math.min(100,parseInt(s[2],10))/100,Math.min(100,parseInt(s[3],10))/100,n);break;case"hsl":case"hsla":if(s=/^\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\%\s*,\s*(\d*\.?\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setHSL(parseFloat(s[1])/360,parseFloat(s[2])/100,parseFloat(s[3])/100,n);break;default:console.warn("THREE.Color: Unknown color model "+e)}}else if(r=/^\#([A-Fa-f\d]+)$/.exec(e)){const s=r[1],o=s.length;if(o===3)return this.setRGB(parseInt(s.charAt(0),16)/15,parseInt(s.charAt(1),16)/15,parseInt(s.charAt(2),16)/15,n);if(o===6)return this.setHex(parseInt(s,16),n);console.warn("THREE.Color: Invalid hex color "+e)}else if(e&&e.length>0)return this.setColorName(e,n);return this}setColorName(e,n=cn){const i=Pm[e.toLowerCase()];return i!==void 0?this.setHex(i,n):console.warn("THREE.Color: Unknown color "+e),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(e){return this.r=e.r,this.g=e.g,this.b=e.b,this}copySRGBToLinear(e){return this.r=ui(e.r),this.g=ui(e.g),this.b=ui(e.b),this}copyLinearToSRGB(e){return this.r=qr(e.r),this.g=qr(e.g),this.b=qr(e.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(e=cn){return et.fromWorkingColorSpace(zt.copy(this),e),Math.round(Yt(zt.r*255,0,255))*65536+Math.round(Yt(zt.g*255,0,255))*256+Math.round(Yt(zt.b*255,0,255))}getHexString(e=cn){return("000000"+this.getHex(e).toString(16)).slice(-6)}getHSL(e,n=et.workingColorSpace){et.fromWorkingColorSpace(zt.copy(this),n);const i=zt.r,r=zt.g,s=zt.b,o=Math.max(i,r,s),a=Math.min(i,r,s);let l,c;const u=(a+o)/2;if(a===o)l=0,c=0;else{const f=o-a;switch(c=u<=.5?f/(o+a):f/(2-o-a),o){case i:l=(r-s)/f+(r<s?6:0);break;case r:l=(s-i)/f+2;break;case s:l=(i-r)/f+4;break}l/=6}return e.h=l,e.s=c,e.l=u,e}getRGB(e,n=et.workingColorSpace){return et.fromWorkingColorSpace(zt.copy(this),n),e.r=zt.r,e.g=zt.g,e.b=zt.b,e}getStyle(e=cn){et.fromWorkingColorSpace(zt.copy(this),e);const n=zt.r,i=zt.g,r=zt.b;return e!==cn?`color(${e} ${n.toFixed(3)} ${i.toFixed(3)} ${r.toFixed(3)})`:`rgb(${Math.round(n*255)},${Math.round(i*255)},${Math.round(r*255)})`}offsetHSL(e,n,i){return this.getHSL(wi),this.setHSL(wi.h+e,wi.s+n,wi.l+i)}add(e){return this.r+=e.r,this.g+=e.g,this.b+=e.b,this}addColors(e,n){return this.r=e.r+n.r,this.g=e.g+n.g,this.b=e.b+n.b,this}addScalar(e){return this.r+=e,this.g+=e,this.b+=e,this}sub(e){return this.r=Math.max(0,this.r-e.r),this.g=Math.max(0,this.g-e.g),this.b=Math.max(0,this.b-e.b),this}multiply(e){return this.r*=e.r,this.g*=e.g,this.b*=e.b,this}multiplyScalar(e){return this.r*=e,this.g*=e,this.b*=e,this}lerp(e,n){return this.r+=(e.r-this.r)*n,this.g+=(e.g-this.g)*n,this.b+=(e.b-this.b)*n,this}lerpColors(e,n,i){return this.r=e.r+(n.r-e.r)*i,this.g=e.g+(n.g-e.g)*i,this.b=e.b+(n.b-e.b)*i,this}lerpHSL(e,n){this.getHSL(wi),e.getHSL(wo);const i=ul(wi.h,wo.h,n),r=ul(wi.s,wo.s,n),s=ul(wi.l,wo.l,n);return this.setHSL(i,r,s),this}setFromVector3(e){return this.r=e.x,this.g=e.y,this.b=e.z,this}applyMatrix3(e){const n=this.r,i=this.g,r=this.b,s=e.elements;return this.r=s[0]*n+s[3]*i+s[6]*r,this.g=s[1]*n+s[4]*i+s[7]*r,this.b=s[2]*n+s[5]*i+s[8]*r,this}equals(e){return e.r===this.r&&e.g===this.g&&e.b===this.b}fromArray(e,n=0){return this.r=e[n],this.g=e[n+1],this.b=e[n+2],this}toArray(e=[],n=0){return e[n]=this.r,e[n+1]=this.g,e[n+2]=this.b,e}fromBufferAttribute(e,n){return this.r=e.getX(n),this.g=e.getY(n),this.b=e.getZ(n),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}}const zt=new lt;lt.NAMES=Pm;let Ty=0;class Ua extends us{static get type(){return"Material"}get type(){return this.constructor.type}set type(e){}constructor(){super(),this.isMaterial=!0,Object.defineProperty(this,"id",{value:Ty++}),this.uuid=oo(),this.name="",this.blending=Xr,this.side=Hi,this.vertexColors=!1,this.opacity=1,this.transparent=!1,this.alphaHash=!1,this.blendSrc=rc,this.blendDst=sc,this.blendEquation=ir,this.blendSrcAlpha=null,this.blendDstAlpha=null,this.blendEquationAlpha=null,this.blendColor=new lt(0,0,0),this.blendAlpha=0,this.depthFunc=Zr,this.depthTest=!0,this.depthWrite=!0,this.stencilWriteMask=255,this.stencilFunc=od,this.stencilRef=0,this.stencilFuncMask=255,this.stencilFail=Ar,this.stencilZFail=Ar,this.stencilZPass=Ar,this.stencilWrite=!1,this.clippingPlanes=null,this.clipIntersection=!1,this.clipShadows=!1,this.shadowSide=null,this.colorWrite=!0,this.precision=null,this.polygonOffset=!1,this.polygonOffsetFactor=0,this.polygonOffsetUnits=0,this.dithering=!1,this.alphaToCoverage=!1,this.premultipliedAlpha=!1,this.forceSinglePass=!1,this.visible=!0,this.toneMapped=!0,this.userData={},this.version=0,this._alphaTest=0}get alphaTest(){return this._alphaTest}set alphaTest(e){this._alphaTest>0!=e>0&&this.version++,this._alphaTest=e}onBeforeRender(){}onBeforeCompile(){}customProgramCacheKey(){return this.onBeforeCompile.toString()}setValues(e){if(e!==void 0)for(const n in e){const i=e[n];if(i===void 0){console.warn(`THREE.Material: parameter '${n}' has value of undefined.`);continue}const r=this[n];if(r===void 0){console.warn(`THREE.Material: '${n}' is not a property of THREE.${this.type}.`);continue}r&&r.isColor?r.set(i):r&&r.isVector3&&i&&i.isVector3?r.copy(i):this[n]=i}}toJSON(e){const n=e===void 0||typeof e=="string";n&&(e={textures:{},images:{}});const i={metadata:{version:4.6,type:"Material",generator:"Material.toJSON"}};i.uuid=this.uuid,i.type=this.type,this.name!==""&&(i.name=this.name),this.color&&this.color.isColor&&(i.color=this.color.getHex()),this.roughness!==void 0&&(i.roughness=this.roughness),this.metalness!==void 0&&(i.metalness=this.metalness),this.sheen!==void 0&&(i.sheen=this.sheen),this.sheenColor&&this.sheenColor.isColor&&(i.sheenColor=this.sheenColor.getHex()),this.sheenRoughness!==void 0&&(i.sheenRoughness=this.sheenRoughness),this.emissive&&this.emissive.isColor&&(i.emissive=this.emissive.getHex()),this.emissiveIntensity!==void 0&&this.emissiveIntensity!==1&&(i.emissiveIntensity=this.emissiveIntensity),this.specular&&this.specular.isColor&&(i.specular=this.specular.getHex()),this.specularIntensity!==void 0&&(i.specularIntensity=this.specularIntensity),this.specularColor&&this.specularColor.isColor&&(i.specularColor=this.specularColor.getHex()),this.shininess!==void 0&&(i.shininess=this.shininess),this.clearcoat!==void 0&&(i.clearcoat=this.clearcoat),this.clearcoatRoughness!==void 0&&(i.clearcoatRoughness=this.clearcoatRoughness),this.clearcoatMap&&this.clearcoatMap.isTexture&&(i.clearcoatMap=this.clearcoatMap.toJSON(e).uuid),this.clearcoatRoughnessMap&&this.clearcoatRoughnessMap.isTexture&&(i.clearcoatRoughnessMap=this.clearcoatRoughnessMap.toJSON(e).uuid),this.clearcoatNormalMap&&this.clearcoatNormalMap.isTexture&&(i.clearcoatNormalMap=this.clearcoatNormalMap.toJSON(e).uuid,i.clearcoatNormalScale=this.clearcoatNormalScale.toArray()),this.dispersion!==void 0&&(i.dispersion=this.dispersion),this.iridescence!==void 0&&(i.iridescence=this.iridescence),this.iridescenceIOR!==void 0&&(i.iridescenceIOR=this.iridescenceIOR),this.iridescenceThicknessRange!==void 0&&(i.iridescenceThicknessRange=this.iridescenceThicknessRange),this.iridescenceMap&&this.iridescenceMap.isTexture&&(i.iridescenceMap=this.iridescenceMap.toJSON(e).uuid),this.iridescenceThicknessMap&&this.iridescenceThicknessMap.isTexture&&(i.iridescenceThicknessMap=this.iridescenceThicknessMap.toJSON(e).uuid),this.anisotropy!==void 0&&(i.anisotropy=this.anisotropy),this.anisotropyRotation!==void 0&&(i.anisotropyRotation=this.anisotropyRotation),this.anisotropyMap&&this.anisotropyMap.isTexture&&(i.anisotropyMap=this.anisotropyMap.toJSON(e).uuid),this.map&&this.map.isTexture&&(i.map=this.map.toJSON(e).uuid),this.matcap&&this.matcap.isTexture&&(i.matcap=this.matcap.toJSON(e).uuid),this.alphaMap&&this.alphaMap.isTexture&&(i.alphaMap=this.alphaMap.toJSON(e).uuid),this.lightMap&&this.lightMap.isTexture&&(i.lightMap=this.lightMap.toJSON(e).uuid,i.lightMapIntensity=this.lightMapIntensity),this.aoMap&&this.aoMap.isTexture&&(i.aoMap=this.aoMap.toJSON(e).uuid,i.aoMapIntensity=this.aoMapIntensity),this.bumpMap&&this.bumpMap.isTexture&&(i.bumpMap=this.bumpMap.toJSON(e).uuid,i.bumpScale=this.bumpScale),this.normalMap&&this.normalMap.isTexture&&(i.normalMap=this.normalMap.toJSON(e).uuid,i.normalMapType=this.normalMapType,i.normalScale=this.normalScale.toArray()),this.displacementMap&&this.displacementMap.isTexture&&(i.displacementMap=this.displacementMap.toJSON(e).uuid,i.displacementScale=this.displacementScale,i.displacementBias=this.displacementBias),this.roughnessMap&&this.roughnessMap.isTexture&&(i.roughnessMap=this.roughnessMap.toJSON(e).uuid),this.metalnessMap&&this.metalnessMap.isTexture&&(i.metalnessMap=this.metalnessMap.toJSON(e).uuid),this.emissiveMap&&this.emissiveMap.isTexture&&(i.emissiveMap=this.emissiveMap.toJSON(e).uuid),this.specularMap&&this.specularMap.isTexture&&(i.specularMap=this.specularMap.toJSON(e).uuid),this.specularIntensityMap&&this.specularIntensityMap.isTexture&&(i.specularIntensityMap=this.specularIntensityMap.toJSON(e).uuid),this.specularColorMap&&this.specularColorMap.isTexture&&(i.specularColorMap=this.specularColorMap.toJSON(e).uuid),this.envMap&&this.envMap.isTexture&&(i.envMap=this.envMap.toJSON(e).uuid,this.combine!==void 0&&(i.combine=this.combine)),this.envMapRotation!==void 0&&(i.envMapRotation=this.envMapRotation.toArray()),this.envMapIntensity!==void 0&&(i.envMapIntensity=this.envMapIntensity),this.reflectivity!==void 0&&(i.reflectivity=this.reflectivity),this.refractionRatio!==void 0&&(i.refractionRatio=this.refractionRatio),this.gradientMap&&this.gradientMap.isTexture&&(i.gradientMap=this.gradientMap.toJSON(e).uuid),this.transmission!==void 0&&(i.transmission=this.transmission),this.transmissionMap&&this.transmissionMap.isTexture&&(i.transmissionMap=this.transmissionMap.toJSON(e).uuid),this.thickness!==void 0&&(i.thickness=this.thickness),this.thicknessMap&&this.thicknessMap.isTexture&&(i.thicknessMap=this.thicknessMap.toJSON(e).uuid),this.attenuationDistance!==void 0&&this.attenuationDistance!==1/0&&(i.attenuationDistance=this.attenuationDistance),this.attenuationColor!==void 0&&(i.attenuationColor=this.attenuationColor.getHex()),this.size!==void 0&&(i.size=this.size),this.shadowSide!==null&&(i.shadowSide=this.shadowSide),this.sizeAttenuation!==void 0&&(i.sizeAttenuation=this.sizeAttenuation),this.blending!==Xr&&(i.blending=this.blending),this.side!==Hi&&(i.side=this.side),this.vertexColors===!0&&(i.vertexColors=!0),this.opacity<1&&(i.opacity=this.opacity),this.transparent===!0&&(i.transparent=!0),this.blendSrc!==rc&&(i.blendSrc=this.blendSrc),this.blendDst!==sc&&(i.blendDst=this.blendDst),this.blendEquation!==ir&&(i.blendEquation=this.blendEquation),this.blendSrcAlpha!==null&&(i.blendSrcAlpha=this.blendSrcAlpha),this.blendDstAlpha!==null&&(i.blendDstAlpha=this.blendDstAlpha),this.blendEquationAlpha!==null&&(i.blendEquationAlpha=this.blendEquationAlpha),this.blendColor&&this.blendColor.isColor&&(i.blendColor=this.blendColor.getHex()),this.blendAlpha!==0&&(i.blendAlpha=this.blendAlpha),this.depthFunc!==Zr&&(i.depthFunc=this.depthFunc),this.depthTest===!1&&(i.depthTest=this.depthTest),this.depthWrite===!1&&(i.depthWrite=this.depthWrite),this.colorWrite===!1&&(i.colorWrite=this.colorWrite),this.stencilWriteMask!==255&&(i.stencilWriteMask=this.stencilWriteMask),this.stencilFunc!==od&&(i.stencilFunc=this.stencilFunc),this.stencilRef!==0&&(i.stencilRef=this.stencilRef),this.stencilFuncMask!==255&&(i.stencilFuncMask=this.stencilFuncMask),this.stencilFail!==Ar&&(i.stencilFail=this.stencilFail),this.stencilZFail!==Ar&&(i.stencilZFail=this.stencilZFail),this.stencilZPass!==Ar&&(i.stencilZPass=this.stencilZPass),this.stencilWrite===!0&&(i.stencilWrite=this.stencilWrite),this.rotation!==void 0&&this.rotation!==0&&(i.rotation=this.rotation),this.polygonOffset===!0&&(i.polygonOffset=!0),this.polygonOffsetFactor!==0&&(i.polygonOffsetFactor=this.polygonOffsetFactor),this.polygonOffsetUnits!==0&&(i.polygonOffsetUnits=this.polygonOffsetUnits),this.linewidth!==void 0&&this.linewidth!==1&&(i.linewidth=this.linewidth),this.dashSize!==void 0&&(i.dashSize=this.dashSize),this.gapSize!==void 0&&(i.gapSize=this.gapSize),this.scale!==void 0&&(i.scale=this.scale),this.dithering===!0&&(i.dithering=!0),this.alphaTest>0&&(i.alphaTest=this.alphaTest),this.alphaHash===!0&&(i.alphaHash=!0),this.alphaToCoverage===!0&&(i.alphaToCoverage=!0),this.premultipliedAlpha===!0&&(i.premultipliedAlpha=!0),this.forceSinglePass===!0&&(i.forceSinglePass=!0),this.wireframe===!0&&(i.wireframe=!0),this.wireframeLinewidth>1&&(i.wireframeLinewidth=this.wireframeLinewidth),this.wireframeLinecap!=="round"&&(i.wireframeLinecap=this.wireframeLinecap),this.wireframeLinejoin!=="round"&&(i.wireframeLinejoin=this.wireframeLinejoin),this.flatShading===!0&&(i.flatShading=!0),this.visible===!1&&(i.visible=!1),this.toneMapped===!1&&(i.toneMapped=!1),this.fog===!1&&(i.fog=!1),Object.keys(this.userData).length>0&&(i.userData=this.userData);function r(s){const o=[];for(const a in s){const l=s[a];delete l.metadata,o.push(l)}return o}if(n){const s=r(e.textures),o=r(e.images);s.length>0&&(i.textures=s),o.length>0&&(i.images=o)}return i}clone(){return new this.constructor().copy(this)}copy(e){this.name=e.name,this.blending=e.blending,this.side=e.side,this.vertexColors=e.vertexColors,this.opacity=e.opacity,this.transparent=e.transparent,this.blendSrc=e.blendSrc,this.blendDst=e.blendDst,this.blendEquation=e.blendEquation,this.blendSrcAlpha=e.blendSrcAlpha,this.blendDstAlpha=e.blendDstAlpha,this.blendEquationAlpha=e.blendEquationAlpha,this.blendColor.copy(e.blendColor),this.blendAlpha=e.blendAlpha,this.depthFunc=e.depthFunc,this.depthTest=e.depthTest,this.depthWrite=e.depthWrite,this.stencilWriteMask=e.stencilWriteMask,this.stencilFunc=e.stencilFunc,this.stencilRef=e.stencilRef,this.stencilFuncMask=e.stencilFuncMask,this.stencilFail=e.stencilFail,this.stencilZFail=e.stencilZFail,this.stencilZPass=e.stencilZPass,this.stencilWrite=e.stencilWrite;const n=e.clippingPlanes;let i=null;if(n!==null){const r=n.length;i=new Array(r);for(let s=0;s!==r;++s)i[s]=n[s].clone()}return this.clippingPlanes=i,this.clipIntersection=e.clipIntersection,this.clipShadows=e.clipShadows,this.shadowSide=e.shadowSide,this.colorWrite=e.colorWrite,this.precision=e.precision,this.polygonOffset=e.polygonOffset,this.polygonOffsetFactor=e.polygonOffsetFactor,this.polygonOffsetUnits=e.polygonOffsetUnits,this.dithering=e.dithering,this.alphaTest=e.alphaTest,this.alphaHash=e.alphaHash,this.alphaToCoverage=e.alphaToCoverage,this.premultipliedAlpha=e.premultipliedAlpha,this.forceSinglePass=e.forceSinglePass,this.visible=e.visible,this.toneMapped=e.toneMapped,this.userData=JSON.parse(JSON.stringify(e.userData)),this}dispose(){this.dispatchEvent({type:"dispose"})}set needsUpdate(e){e===!0&&this.version++}onBuild(){console.warn("Material: onBuild() has been removed.")}}class wu extends Ua{static get type(){return"MeshBasicMaterial"}constructor(e){super(),this.isMeshBasicMaterial=!0,this.color=new lt(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new mi,this.combine=hm,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(e)}copy(e){return super.copy(e),this.color.copy(e.color),this.map=e.map,this.lightMap=e.lightMap,this.lightMapIntensity=e.lightMapIntensity,this.aoMap=e.aoMap,this.aoMapIntensity=e.aoMapIntensity,this.specularMap=e.specularMap,this.alphaMap=e.alphaMap,this.envMap=e.envMap,this.envMapRotation.copy(e.envMapRotation),this.combine=e.combine,this.reflectivity=e.reflectivity,this.refractionRatio=e.refractionRatio,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.wireframeLinecap=e.wireframeLinecap,this.wireframeLinejoin=e.wireframeLinejoin,this.fog=e.fog,this}}const bt=new $,Ro=new ft;class Bn{constructor(e,n,i=!1){if(Array.isArray(e))throw new TypeError("THREE.BufferAttribute: array should be a Typed Array.");this.isBufferAttribute=!0,this.name="",this.array=e,this.itemSize=n,this.count=e!==void 0?e.length/n:0,this.normalized=i,this.usage=ad,this.updateRanges=[],this.gpuType=si,this.version=0}onUploadCallback(){}set needsUpdate(e){e===!0&&this.version++}setUsage(e){return this.usage=e,this}addUpdateRange(e,n){this.updateRanges.push({start:e,count:n})}clearUpdateRanges(){this.updateRanges.length=0}copy(e){return this.name=e.name,this.array=new e.array.constructor(e.array),this.itemSize=e.itemSize,this.count=e.count,this.normalized=e.normalized,this.usage=e.usage,this.gpuType=e.gpuType,this}copyAt(e,n,i){e*=this.itemSize,i*=n.itemSize;for(let r=0,s=this.itemSize;r<s;r++)this.array[e+r]=n.array[i+r];return this}copyArray(e){return this.array.set(e),this}applyMatrix3(e){if(this.itemSize===2)for(let n=0,i=this.count;n<i;n++)Ro.fromBufferAttribute(this,n),Ro.applyMatrix3(e),this.setXY(n,Ro.x,Ro.y);else if(this.itemSize===3)for(let n=0,i=this.count;n<i;n++)bt.fromBufferAttribute(this,n),bt.applyMatrix3(e),this.setXYZ(n,bt.x,bt.y,bt.z);return this}applyMatrix4(e){for(let n=0,i=this.count;n<i;n++)bt.fromBufferAttribute(this,n),bt.applyMatrix4(e),this.setXYZ(n,bt.x,bt.y,bt.z);return this}applyNormalMatrix(e){for(let n=0,i=this.count;n<i;n++)bt.fromBufferAttribute(this,n),bt.applyNormalMatrix(e),this.setXYZ(n,bt.x,bt.y,bt.z);return this}transformDirection(e){for(let n=0,i=this.count;n<i;n++)bt.fromBufferAttribute(this,n),bt.transformDirection(e),this.setXYZ(n,bt.x,bt.y,bt.z);return this}set(e,n=0){return this.array.set(e,n),this}getComponent(e,n){let i=this.array[e*this.itemSize+n];return this.normalized&&(i=Ms(i,this.array)),i}setComponent(e,n,i){return this.normalized&&(i=jt(i,this.array)),this.array[e*this.itemSize+n]=i,this}getX(e){let n=this.array[e*this.itemSize];return this.normalized&&(n=Ms(n,this.array)),n}setX(e,n){return this.normalized&&(n=jt(n,this.array)),this.array[e*this.itemSize]=n,this}getY(e){let n=this.array[e*this.itemSize+1];return this.normalized&&(n=Ms(n,this.array)),n}setY(e,n){return this.normalized&&(n=jt(n,this.array)),this.array[e*this.itemSize+1]=n,this}getZ(e){let n=this.array[e*this.itemSize+2];return this.normalized&&(n=Ms(n,this.array)),n}setZ(e,n){return this.normalized&&(n=jt(n,this.array)),this.array[e*this.itemSize+2]=n,this}getW(e){let n=this.array[e*this.itemSize+3];return this.normalized&&(n=Ms(n,this.array)),n}setW(e,n){return this.normalized&&(n=jt(n,this.array)),this.array[e*this.itemSize+3]=n,this}setXY(e,n,i){return e*=this.itemSize,this.normalized&&(n=jt(n,this.array),i=jt(i,this.array)),this.array[e+0]=n,this.array[e+1]=i,this}setXYZ(e,n,i,r){return e*=this.itemSize,this.normalized&&(n=jt(n,this.array),i=jt(i,this.array),r=jt(r,this.array)),this.array[e+0]=n,this.array[e+1]=i,this.array[e+2]=r,this}setXYZW(e,n,i,r,s){return e*=this.itemSize,this.normalized&&(n=jt(n,this.array),i=jt(i,this.array),r=jt(r,this.array),s=jt(s,this.array)),this.array[e+0]=n,this.array[e+1]=i,this.array[e+2]=r,this.array[e+3]=s,this}onUpload(e){return this.onUploadCallback=e,this}clone(){return new this.constructor(this.array,this.itemSize).copy(this)}toJSON(){const e={itemSize:this.itemSize,type:this.array.constructor.name,array:Array.from(this.array),normalized:this.normalized};return this.name!==""&&(e.name=this.name),this.usage!==ad&&(e.usage=this.usage),e}}class Dm extends Bn{constructor(e,n,i){super(new Uint16Array(e),n,i)}}class Lm extends Bn{constructor(e,n,i){super(new Uint32Array(e),n,i)}}class zn extends Bn{constructor(e,n,i){super(new Float32Array(e),n,i)}}let Ay=0;const ln=new wt,Rl=new sn,Nr=new $,tn=new lo,As=new lo,It=new $;class Gi extends us{constructor(){super(),this.isBufferGeometry=!0,Object.defineProperty(this,"id",{value:Ay++}),this.uuid=oo(),this.name="",this.type="BufferGeometry",this.index=null,this.indirect=null,this.attributes={},this.morphAttributes={},this.morphTargetsRelative=!1,this.groups=[],this.boundingBox=null,this.boundingSphere=null,this.drawRange={start:0,count:1/0},this.userData={}}getIndex(){return this.index}setIndex(e){return Array.isArray(e)?this.index=new(Am(e)?Lm:Dm)(e,1):this.index=e,this}setIndirect(e){return this.indirect=e,this}getIndirect(){return this.indirect}getAttribute(e){return this.attributes[e]}setAttribute(e,n){return this.attributes[e]=n,this}deleteAttribute(e){return delete this.attributes[e],this}hasAttribute(e){return this.attributes[e]!==void 0}addGroup(e,n,i=0){this.groups.push({start:e,count:n,materialIndex:i})}clearGroups(){this.groups=[]}setDrawRange(e,n){this.drawRange.start=e,this.drawRange.count=n}applyMatrix4(e){const n=this.attributes.position;n!==void 0&&(n.applyMatrix4(e),n.needsUpdate=!0);const i=this.attributes.normal;if(i!==void 0){const s=new je().getNormalMatrix(e);i.applyNormalMatrix(s),i.needsUpdate=!0}const r=this.attributes.tangent;return r!==void 0&&(r.transformDirection(e),r.needsUpdate=!0),this.boundingBox!==null&&this.computeBoundingBox(),this.boundingSphere!==null&&this.computeBoundingSphere(),this}applyQuaternion(e){return ln.makeRotationFromQuaternion(e),this.applyMatrix4(ln),this}rotateX(e){return ln.makeRotationX(e),this.applyMatrix4(ln),this}rotateY(e){return ln.makeRotationY(e),this.applyMatrix4(ln),this}rotateZ(e){return ln.makeRotationZ(e),this.applyMatrix4(ln),this}translate(e,n,i){return ln.makeTranslation(e,n,i),this.applyMatrix4(ln),this}scale(e,n,i){return ln.makeScale(e,n,i),this.applyMatrix4(ln),this}lookAt(e){return Rl.lookAt(e),Rl.updateMatrix(),this.applyMatrix4(Rl.matrix),this}center(){return this.computeBoundingBox(),this.boundingBox.getCenter(Nr).negate(),this.translate(Nr.x,Nr.y,Nr.z),this}setFromPoints(e){const n=this.getAttribute("position");if(n===void 0){const i=[];for(let r=0,s=e.length;r<s;r++){const o=e[r];i.push(o.x,o.y,o.z||0)}this.setAttribute("position",new zn(i,3))}else{for(let i=0,r=n.count;i<r;i++){const s=e[i];n.setXYZ(i,s.x,s.y,s.z||0)}e.length>n.count&&console.warn("THREE.BufferGeometry: Buffer size too small for points data. Use .dispose() and create a new geometry."),n.needsUpdate=!0}return this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new lo);const e=this.attributes.position,n=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingBox(): GLBufferAttribute requires a manual bounding box.",this),this.boundingBox.set(new $(-1/0,-1/0,-1/0),new $(1/0,1/0,1/0));return}if(e!==void 0){if(this.boundingBox.setFromBufferAttribute(e),n)for(let i=0,r=n.length;i<r;i++){const s=n[i];tn.setFromBufferAttribute(s),this.morphTargetsRelative?(It.addVectors(this.boundingBox.min,tn.min),this.boundingBox.expandByPoint(It),It.addVectors(this.boundingBox.max,tn.max),this.boundingBox.expandByPoint(It)):(this.boundingBox.expandByPoint(tn.min),this.boundingBox.expandByPoint(tn.max))}}else this.boundingBox.makeEmpty();(isNaN(this.boundingBox.min.x)||isNaN(this.boundingBox.min.y)||isNaN(this.boundingBox.min.z))&&console.error('THREE.BufferGeometry.computeBoundingBox(): Computed min/max have NaN values. The "position" attribute is likely to have NaN values.',this)}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new Au);const e=this.attributes.position,n=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingSphere(): GLBufferAttribute requires a manual bounding sphere.",this),this.boundingSphere.set(new $,1/0);return}if(e){const i=this.boundingSphere.center;if(tn.setFromBufferAttribute(e),n)for(let s=0,o=n.length;s<o;s++){const a=n[s];As.setFromBufferAttribute(a),this.morphTargetsRelative?(It.addVectors(tn.min,As.min),tn.expandByPoint(It),It.addVectors(tn.max,As.max),tn.expandByPoint(It)):(tn.expandByPoint(As.min),tn.expandByPoint(As.max))}tn.getCenter(i);let r=0;for(let s=0,o=e.count;s<o;s++)It.fromBufferAttribute(e,s),r=Math.max(r,i.distanceToSquared(It));if(n)for(let s=0,o=n.length;s<o;s++){const a=n[s],l=this.morphTargetsRelative;for(let c=0,u=a.count;c<u;c++)It.fromBufferAttribute(a,c),l&&(Nr.fromBufferAttribute(e,c),It.add(Nr)),r=Math.max(r,i.distanceToSquared(It))}this.boundingSphere.radius=Math.sqrt(r),isNaN(this.boundingSphere.radius)&&console.error('THREE.BufferGeometry.computeBoundingSphere(): Computed radius is NaN. The "position" attribute is likely to have NaN values.',this)}}computeTangents(){const e=this.index,n=this.attributes;if(e===null||n.position===void 0||n.normal===void 0||n.uv===void 0){console.error("THREE.BufferGeometry: .computeTangents() failed. Missing required attributes (index, position, normal or uv)");return}const i=n.position,r=n.normal,s=n.uv;this.hasAttribute("tangent")===!1&&this.setAttribute("tangent",new Bn(new Float32Array(4*i.count),4));const o=this.getAttribute("tangent"),a=[],l=[];for(let I=0;I<i.count;I++)a[I]=new $,l[I]=new $;const c=new $,u=new $,f=new $,h=new ft,m=new ft,v=new ft,x=new $,p=new $;function d(I,T,E){c.fromBufferAttribute(i,I),u.fromBufferAttribute(i,T),f.fromBufferAttribute(i,E),h.fromBufferAttribute(s,I),m.fromBufferAttribute(s,T),v.fromBufferAttribute(s,E),u.sub(c),f.sub(c),m.sub(h),v.sub(h);const L=1/(m.x*v.y-v.x*m.y);isFinite(L)&&(x.copy(u).multiplyScalar(v.y).addScaledVector(f,-m.y).multiplyScalar(L),p.copy(f).multiplyScalar(m.x).addScaledVector(u,-v.x).multiplyScalar(L),a[I].add(x),a[T].add(x),a[E].add(x),l[I].add(p),l[T].add(p),l[E].add(p))}let b=this.groups;b.length===0&&(b=[{start:0,count:e.count}]);for(let I=0,T=b.length;I<T;++I){const E=b[I],L=E.start,J=E.count;for(let W=L,se=L+J;W<se;W+=3)d(e.getX(W+0),e.getX(W+1),e.getX(W+2))}const S=new $,g=new $,O=new $,R=new $;function D(I){O.fromBufferAttribute(r,I),R.copy(O);const T=a[I];S.copy(T),S.sub(O.multiplyScalar(O.dot(T))).normalize(),g.crossVectors(R,T);const L=g.dot(l[I])<0?-1:1;o.setXYZW(I,S.x,S.y,S.z,L)}for(let I=0,T=b.length;I<T;++I){const E=b[I],L=E.start,J=E.count;for(let W=L,se=L+J;W<se;W+=3)D(e.getX(W+0)),D(e.getX(W+1)),D(e.getX(W+2))}}computeVertexNormals(){const e=this.index,n=this.getAttribute("position");if(n!==void 0){let i=this.getAttribute("normal");if(i===void 0)i=new Bn(new Float32Array(n.count*3),3),this.setAttribute("normal",i);else for(let h=0,m=i.count;h<m;h++)i.setXYZ(h,0,0,0);const r=new $,s=new $,o=new $,a=new $,l=new $,c=new $,u=new $,f=new $;if(e)for(let h=0,m=e.count;h<m;h+=3){const v=e.getX(h+0),x=e.getX(h+1),p=e.getX(h+2);r.fromBufferAttribute(n,v),s.fromBufferAttribute(n,x),o.fromBufferAttribute(n,p),u.subVectors(o,s),f.subVectors(r,s),u.cross(f),a.fromBufferAttribute(i,v),l.fromBufferAttribute(i,x),c.fromBufferAttribute(i,p),a.add(u),l.add(u),c.add(u),i.setXYZ(v,a.x,a.y,a.z),i.setXYZ(x,l.x,l.y,l.z),i.setXYZ(p,c.x,c.y,c.z)}else for(let h=0,m=n.count;h<m;h+=3)r.fromBufferAttribute(n,h+0),s.fromBufferAttribute(n,h+1),o.fromBufferAttribute(n,h+2),u.subVectors(o,s),f.subVectors(r,s),u.cross(f),i.setXYZ(h+0,u.x,u.y,u.z),i.setXYZ(h+1,u.x,u.y,u.z),i.setXYZ(h+2,u.x,u.y,u.z);this.normalizeNormals(),i.needsUpdate=!0}}normalizeNormals(){const e=this.attributes.normal;for(let n=0,i=e.count;n<i;n++)It.fromBufferAttribute(e,n),It.normalize(),e.setXYZ(n,It.x,It.y,It.z)}toNonIndexed(){function e(a,l){const c=a.array,u=a.itemSize,f=a.normalized,h=new c.constructor(l.length*u);let m=0,v=0;for(let x=0,p=l.length;x<p;x++){a.isInterleavedBufferAttribute?m=l[x]*a.data.stride+a.offset:m=l[x]*u;for(let d=0;d<u;d++)h[v++]=c[m++]}return new Bn(h,u,f)}if(this.index===null)return console.warn("THREE.BufferGeometry.toNonIndexed(): BufferGeometry is already non-indexed."),this;const n=new Gi,i=this.index.array,r=this.attributes;for(const a in r){const l=r[a],c=e(l,i);n.setAttribute(a,c)}const s=this.morphAttributes;for(const a in s){const l=[],c=s[a];for(let u=0,f=c.length;u<f;u++){const h=c[u],m=e(h,i);l.push(m)}n.morphAttributes[a]=l}n.morphTargetsRelative=this.morphTargetsRelative;const o=this.groups;for(let a=0,l=o.length;a<l;a++){const c=o[a];n.addGroup(c.start,c.count,c.materialIndex)}return n}toJSON(){const e={metadata:{version:4.6,type:"BufferGeometry",generator:"BufferGeometry.toJSON"}};if(e.uuid=this.uuid,e.type=this.type,this.name!==""&&(e.name=this.name),Object.keys(this.userData).length>0&&(e.userData=this.userData),this.parameters!==void 0){const l=this.parameters;for(const c in l)l[c]!==void 0&&(e[c]=l[c]);return e}e.data={attributes:{}};const n=this.index;n!==null&&(e.data.index={type:n.array.constructor.name,array:Array.prototype.slice.call(n.array)});const i=this.attributes;for(const l in i){const c=i[l];e.data.attributes[l]=c.toJSON(e.data)}const r={};let s=!1;for(const l in this.morphAttributes){const c=this.morphAttributes[l],u=[];for(let f=0,h=c.length;f<h;f++){const m=c[f];u.push(m.toJSON(e.data))}u.length>0&&(r[l]=u,s=!0)}s&&(e.data.morphAttributes=r,e.data.morphTargetsRelative=this.morphTargetsRelative);const o=this.groups;o.length>0&&(e.data.groups=JSON.parse(JSON.stringify(o)));const a=this.boundingSphere;return a!==null&&(e.data.boundingSphere={center:a.center.toArray(),radius:a.radius}),e}clone(){return new this.constructor().copy(this)}copy(e){this.index=null,this.attributes={},this.morphAttributes={},this.groups=[],this.boundingBox=null,this.boundingSphere=null;const n={};this.name=e.name;const i=e.index;i!==null&&this.setIndex(i.clone(n));const r=e.attributes;for(const c in r){const u=r[c];this.setAttribute(c,u.clone(n))}const s=e.morphAttributes;for(const c in s){const u=[],f=s[c];for(let h=0,m=f.length;h<m;h++)u.push(f[h].clone(n));this.morphAttributes[c]=u}this.morphTargetsRelative=e.morphTargetsRelative;const o=e.groups;for(let c=0,u=o.length;c<u;c++){const f=o[c];this.addGroup(f.start,f.count,f.materialIndex)}const a=e.boundingBox;a!==null&&(this.boundingBox=a.clone());const l=e.boundingSphere;return l!==null&&(this.boundingSphere=l.clone()),this.drawRange.start=e.drawRange.start,this.drawRange.count=e.drawRange.count,this.userData=e.userData,this}dispose(){this.dispatchEvent({type:"dispose"})}}const bd=new wt,Yi=new vy,Co=new Au,Td=new $,Po=new $,Do=new $,Lo=new $,Cl=new $,Uo=new $,Ad=new $,Io=new $;class Nn extends sn{constructor(e=new Gi,n=new wu){super(),this.isMesh=!0,this.type="Mesh",this.geometry=e,this.material=n,this.updateMorphTargets()}copy(e,n){return super.copy(e,n),e.morphTargetInfluences!==void 0&&(this.morphTargetInfluences=e.morphTargetInfluences.slice()),e.morphTargetDictionary!==void 0&&(this.morphTargetDictionary=Object.assign({},e.morphTargetDictionary)),this.material=Array.isArray(e.material)?e.material.slice():e.material,this.geometry=e.geometry,this}updateMorphTargets(){const n=this.geometry.morphAttributes,i=Object.keys(n);if(i.length>0){const r=n[i[0]];if(r!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let s=0,o=r.length;s<o;s++){const a=r[s].name||String(s);this.morphTargetInfluences.push(0),this.morphTargetDictionary[a]=s}}}}getVertexPosition(e,n){const i=this.geometry,r=i.attributes.position,s=i.morphAttributes.position,o=i.morphTargetsRelative;n.fromBufferAttribute(r,e);const a=this.morphTargetInfluences;if(s&&a){Uo.set(0,0,0);for(let l=0,c=s.length;l<c;l++){const u=a[l],f=s[l];u!==0&&(Cl.fromBufferAttribute(f,e),o?Uo.addScaledVector(Cl,u):Uo.addScaledVector(Cl.sub(n),u))}n.add(Uo)}return n}raycast(e,n){const i=this.geometry,r=this.material,s=this.matrixWorld;r!==void 0&&(i.boundingSphere===null&&i.computeBoundingSphere(),Co.copy(i.boundingSphere),Co.applyMatrix4(s),Yi.copy(e.ray).recast(e.near),!(Co.containsPoint(Yi.origin)===!1&&(Yi.intersectSphere(Co,Td)===null||Yi.origin.distanceToSquared(Td)>(e.far-e.near)**2))&&(bd.copy(s).invert(),Yi.copy(e.ray).applyMatrix4(bd),!(i.boundingBox!==null&&Yi.intersectsBox(i.boundingBox)===!1)&&this._computeIntersections(e,n,Yi)))}_computeIntersections(e,n,i){let r;const s=this.geometry,o=this.material,a=s.index,l=s.attributes.position,c=s.attributes.uv,u=s.attributes.uv1,f=s.attributes.normal,h=s.groups,m=s.drawRange;if(a!==null)if(Array.isArray(o))for(let v=0,x=h.length;v<x;v++){const p=h[v],d=o[p.materialIndex],b=Math.max(p.start,m.start),S=Math.min(a.count,Math.min(p.start+p.count,m.start+m.count));for(let g=b,O=S;g<O;g+=3){const R=a.getX(g),D=a.getX(g+1),I=a.getX(g+2);r=Oo(this,d,e,i,c,u,f,R,D,I),r&&(r.faceIndex=Math.floor(g/3),r.face.materialIndex=p.materialIndex,n.push(r))}}else{const v=Math.max(0,m.start),x=Math.min(a.count,m.start+m.count);for(let p=v,d=x;p<d;p+=3){const b=a.getX(p),S=a.getX(p+1),g=a.getX(p+2);r=Oo(this,o,e,i,c,u,f,b,S,g),r&&(r.faceIndex=Math.floor(p/3),n.push(r))}}else if(l!==void 0)if(Array.isArray(o))for(let v=0,x=h.length;v<x;v++){const p=h[v],d=o[p.materialIndex],b=Math.max(p.start,m.start),S=Math.min(l.count,Math.min(p.start+p.count,m.start+m.count));for(let g=b,O=S;g<O;g+=3){const R=g,D=g+1,I=g+2;r=Oo(this,d,e,i,c,u,f,R,D,I),r&&(r.faceIndex=Math.floor(g/3),r.face.materialIndex=p.materialIndex,n.push(r))}}else{const v=Math.max(0,m.start),x=Math.min(l.count,m.start+m.count);for(let p=v,d=x;p<d;p+=3){const b=p,S=p+1,g=p+2;r=Oo(this,o,e,i,c,u,f,b,S,g),r&&(r.faceIndex=Math.floor(p/3),n.push(r))}}}}function wy(t,e,n,i,r,s,o,a){let l;if(e.side===Zt?l=i.intersectTriangle(o,s,r,!0,a):l=i.intersectTriangle(r,s,o,e.side===Hi,a),l===null)return null;Io.copy(a),Io.applyMatrix4(t.matrixWorld);const c=n.ray.origin.distanceTo(Io);return c<n.near||c>n.far?null:{distance:c,point:Io.clone(),object:t}}function Oo(t,e,n,i,r,s,o,a,l,c){t.getVertexPosition(a,Po),t.getVertexPosition(l,Do),t.getVertexPosition(c,Lo);const u=wy(t,e,n,i,Po,Do,Lo,Ad);if(u){const f=new $;Sn.getBarycoord(Ad,Po,Do,Lo,f),r&&(u.uv=Sn.getInterpolatedAttribute(r,a,l,c,f,new ft)),s&&(u.uv1=Sn.getInterpolatedAttribute(s,a,l,c,f,new ft)),o&&(u.normal=Sn.getInterpolatedAttribute(o,a,l,c,f,new $),u.normal.dot(i.direction)>0&&u.normal.multiplyScalar(-1));const h={a,b:l,c,normal:new $,materialIndex:0};Sn.getNormal(Po,Do,Lo,h.normal),u.face=h,u.barycoord=f}return u}class co extends Gi{constructor(e=1,n=1,i=1,r=1,s=1,o=1){super(),this.type="BoxGeometry",this.parameters={width:e,height:n,depth:i,widthSegments:r,heightSegments:s,depthSegments:o};const a=this;r=Math.floor(r),s=Math.floor(s),o=Math.floor(o);const l=[],c=[],u=[],f=[];let h=0,m=0;v("z","y","x",-1,-1,i,n,e,o,s,0),v("z","y","x",1,-1,i,n,-e,o,s,1),v("x","z","y",1,1,e,i,n,r,o,2),v("x","z","y",1,-1,e,i,-n,r,o,3),v("x","y","z",1,-1,e,n,i,r,s,4),v("x","y","z",-1,-1,e,n,-i,r,s,5),this.setIndex(l),this.setAttribute("position",new zn(c,3)),this.setAttribute("normal",new zn(u,3)),this.setAttribute("uv",new zn(f,2));function v(x,p,d,b,S,g,O,R,D,I,T){const E=g/D,L=O/I,J=g/2,W=O/2,se=R/2,ae=D+1,Z=I+1;let ee=0,V=0;const pe=new $;for(let ve=0;ve<Z;ve++){const Re=ve*L-W;for(let Be=0;Be<ae;Be++){const Ke=Be*E-J;pe[x]=Ke*b,pe[p]=Re*S,pe[d]=se,c.push(pe.x,pe.y,pe.z),pe[x]=0,pe[p]=0,pe[d]=R>0?1:-1,u.push(pe.x,pe.y,pe.z),f.push(Be/D),f.push(1-ve/I),ee+=1}}for(let ve=0;ve<I;ve++)for(let Re=0;Re<D;Re++){const Be=h+Re+ae*ve,Ke=h+Re+ae*(ve+1),Q=h+(Re+1)+ae*(ve+1),fe=h+(Re+1)+ae*ve;l.push(Be,Ke,fe),l.push(Ke,Q,fe),V+=6}a.addGroup(m,V,T),m+=V,h+=ee}}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new co(e.width,e.height,e.depth,e.widthSegments,e.heightSegments,e.depthSegments)}}function ns(t){const e={};for(const n in t){e[n]={};for(const i in t[n]){const r=t[n][i];r&&(r.isColor||r.isMatrix3||r.isMatrix4||r.isVector2||r.isVector3||r.isVector4||r.isTexture||r.isQuaternion)?r.isRenderTargetTexture?(console.warn("UniformsUtils: Textures of render targets cannot be cloned via cloneUniforms() or mergeUniforms()."),e[n][i]=null):e[n][i]=r.clone():Array.isArray(r)?e[n][i]=r.slice():e[n][i]=r}}return e}function Gt(t){const e={};for(let n=0;n<t.length;n++){const i=ns(t[n]);for(const r in i)e[r]=i[r]}return e}function Ry(t){const e=[];for(let n=0;n<t.length;n++)e.push(t[n].clone());return e}function Um(t){const e=t.getRenderTarget();return e===null?t.outputColorSpace:e.isXRRenderTarget===!0?e.texture.colorSpace:et.workingColorSpace}const Cy={clone:ns,merge:Gt};var Py=`void main() {
	gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,Dy=`void main() {
	gl_FragColor = vec4( 1.0, 0.0, 0.0, 1.0 );
}`;class ki extends Ua{static get type(){return"ShaderMaterial"}constructor(e){super(),this.isShaderMaterial=!0,this.defines={},this.uniforms={},this.uniformsGroups=[],this.vertexShader=Py,this.fragmentShader=Dy,this.linewidth=1,this.wireframe=!1,this.wireframeLinewidth=1,this.fog=!1,this.lights=!1,this.clipping=!1,this.forceSinglePass=!0,this.extensions={clipCullDistance:!1,multiDraw:!1},this.defaultAttributeValues={color:[1,1,1],uv:[0,0],uv1:[0,0]},this.index0AttributeName=void 0,this.uniformsNeedUpdate=!1,this.glslVersion=null,e!==void 0&&this.setValues(e)}copy(e){return super.copy(e),this.fragmentShader=e.fragmentShader,this.vertexShader=e.vertexShader,this.uniforms=ns(e.uniforms),this.uniformsGroups=Ry(e.uniformsGroups),this.defines=Object.assign({},e.defines),this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.fog=e.fog,this.lights=e.lights,this.clipping=e.clipping,this.extensions=Object.assign({},e.extensions),this.glslVersion=e.glslVersion,this}toJSON(e){const n=super.toJSON(e);n.glslVersion=this.glslVersion,n.uniforms={};for(const r in this.uniforms){const o=this.uniforms[r].value;o&&o.isTexture?n.uniforms[r]={type:"t",value:o.toJSON(e).uuid}:o&&o.isColor?n.uniforms[r]={type:"c",value:o.getHex()}:o&&o.isVector2?n.uniforms[r]={type:"v2",value:o.toArray()}:o&&o.isVector3?n.uniforms[r]={type:"v3",value:o.toArray()}:o&&o.isVector4?n.uniforms[r]={type:"v4",value:o.toArray()}:o&&o.isMatrix3?n.uniforms[r]={type:"m3",value:o.toArray()}:o&&o.isMatrix4?n.uniforms[r]={type:"m4",value:o.toArray()}:n.uniforms[r]={value:o}}Object.keys(this.defines).length>0&&(n.defines=this.defines),n.vertexShader=this.vertexShader,n.fragmentShader=this.fragmentShader,n.lights=this.lights,n.clipping=this.clipping;const i={};for(const r in this.extensions)this.extensions[r]===!0&&(i[r]=!0);return Object.keys(i).length>0&&(n.extensions=i),n}}class Im extends sn{constructor(){super(),this.isCamera=!0,this.type="Camera",this.matrixWorldInverse=new wt,this.projectionMatrix=new wt,this.projectionMatrixInverse=new wt,this.coordinateSystem=oi}copy(e,n){return super.copy(e,n),this.matrixWorldInverse.copy(e.matrixWorldInverse),this.projectionMatrix.copy(e.projectionMatrix),this.projectionMatrixInverse.copy(e.projectionMatrixInverse),this.coordinateSystem=e.coordinateSystem,this}getWorldDirection(e){return super.getWorldDirection(e).negate()}updateMatrixWorld(e){super.updateMatrixWorld(e),this.matrixWorldInverse.copy(this.matrixWorld).invert()}updateWorldMatrix(e,n){super.updateWorldMatrix(e,n),this.matrixWorldInverse.copy(this.matrixWorld).invert()}clone(){return new this.constructor().copy(this)}}const Ri=new $,wd=new ft,Rd=new ft;class un extends Im{constructor(e=50,n=1,i=.1,r=2e3){super(),this.isPerspectiveCamera=!0,this.type="PerspectiveCamera",this.fov=e,this.zoom=1,this.near=i,this.far=r,this.focus=10,this.aspect=n,this.view=null,this.filmGauge=35,this.filmOffset=0,this.updateProjectionMatrix()}copy(e,n){return super.copy(e,n),this.fov=e.fov,this.zoom=e.zoom,this.near=e.near,this.far=e.far,this.focus=e.focus,this.aspect=e.aspect,this.view=e.view===null?null:Object.assign({},e.view),this.filmGauge=e.filmGauge,this.filmOffset=e.filmOffset,this}setFocalLength(e){const n=.5*this.getFilmHeight()/e;this.fov=Gc*2*Math.atan(n),this.updateProjectionMatrix()}getFocalLength(){const e=Math.tan(cl*.5*this.fov);return .5*this.getFilmHeight()/e}getEffectiveFOV(){return Gc*2*Math.atan(Math.tan(cl*.5*this.fov)/this.zoom)}getFilmWidth(){return this.filmGauge*Math.min(this.aspect,1)}getFilmHeight(){return this.filmGauge/Math.max(this.aspect,1)}getViewBounds(e,n,i){Ri.set(-1,-1,.5).applyMatrix4(this.projectionMatrixInverse),n.set(Ri.x,Ri.y).multiplyScalar(-e/Ri.z),Ri.set(1,1,.5).applyMatrix4(this.projectionMatrixInverse),i.set(Ri.x,Ri.y).multiplyScalar(-e/Ri.z)}getViewSize(e,n){return this.getViewBounds(e,wd,Rd),n.subVectors(Rd,wd)}setViewOffset(e,n,i,r,s,o){this.aspect=e/n,this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=n,this.view.offsetX=i,this.view.offsetY=r,this.view.width=s,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=this.near;let n=e*Math.tan(cl*.5*this.fov)/this.zoom,i=2*n,r=this.aspect*i,s=-.5*r;const o=this.view;if(this.view!==null&&this.view.enabled){const l=o.fullWidth,c=o.fullHeight;s+=o.offsetX*r/l,n-=o.offsetY*i/c,r*=o.width/l,i*=o.height/c}const a=this.filmOffset;a!==0&&(s+=e*a/this.getFilmWidth()),this.projectionMatrix.makePerspective(s,s+r,n,n-i,e,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const n=super.toJSON(e);return n.object.fov=this.fov,n.object.zoom=this.zoom,n.object.near=this.near,n.object.far=this.far,n.object.focus=this.focus,n.object.aspect=this.aspect,this.view!==null&&(n.object.view=Object.assign({},this.view)),n.object.filmGauge=this.filmGauge,n.object.filmOffset=this.filmOffset,n}}const Fr=-90,Br=1;class Ly extends sn{constructor(e,n,i){super(),this.type="CubeCamera",this.renderTarget=i,this.coordinateSystem=null,this.activeMipmapLevel=0;const r=new un(Fr,Br,e,n);r.layers=this.layers,this.add(r);const s=new un(Fr,Br,e,n);s.layers=this.layers,this.add(s);const o=new un(Fr,Br,e,n);o.layers=this.layers,this.add(o);const a=new un(Fr,Br,e,n);a.layers=this.layers,this.add(a);const l=new un(Fr,Br,e,n);l.layers=this.layers,this.add(l);const c=new un(Fr,Br,e,n);c.layers=this.layers,this.add(c)}updateCoordinateSystem(){const e=this.coordinateSystem,n=this.children.concat(),[i,r,s,o,a,l]=n;for(const c of n)this.remove(c);if(e===oi)i.up.set(0,1,0),i.lookAt(1,0,0),r.up.set(0,1,0),r.lookAt(-1,0,0),s.up.set(0,0,-1),s.lookAt(0,1,0),o.up.set(0,0,1),o.lookAt(0,-1,0),a.up.set(0,1,0),a.lookAt(0,0,1),l.up.set(0,1,0),l.lookAt(0,0,-1);else if(e===pa)i.up.set(0,-1,0),i.lookAt(-1,0,0),r.up.set(0,-1,0),r.lookAt(1,0,0),s.up.set(0,0,1),s.lookAt(0,1,0),o.up.set(0,0,-1),o.lookAt(0,-1,0),a.up.set(0,-1,0),a.lookAt(0,0,1),l.up.set(0,-1,0),l.lookAt(0,0,-1);else throw new Error("THREE.CubeCamera.updateCoordinateSystem(): Invalid coordinate system: "+e);for(const c of n)this.add(c),c.updateMatrixWorld()}update(e,n){this.parent===null&&this.updateMatrixWorld();const{renderTarget:i,activeMipmapLevel:r}=this;this.coordinateSystem!==e.coordinateSystem&&(this.coordinateSystem=e.coordinateSystem,this.updateCoordinateSystem());const[s,o,a,l,c,u]=this.children,f=e.getRenderTarget(),h=e.getActiveCubeFace(),m=e.getActiveMipmapLevel(),v=e.xr.enabled;e.xr.enabled=!1;const x=i.texture.generateMipmaps;i.texture.generateMipmaps=!1,e.setRenderTarget(i,0,r),e.render(n,s),e.setRenderTarget(i,1,r),e.render(n,o),e.setRenderTarget(i,2,r),e.render(n,a),e.setRenderTarget(i,3,r),e.render(n,l),e.setRenderTarget(i,4,r),e.render(n,c),i.texture.generateMipmaps=x,e.setRenderTarget(i,5,r),e.render(n,u),e.setRenderTarget(f,h,m),e.xr.enabled=v,i.texture.needsPMREMUpdate=!0}}class Om extends Jt{constructor(e,n,i,r,s,o,a,l,c,u){e=e!==void 0?e:[],n=n!==void 0?n:Jr,super(e,n,i,r,s,o,a,l,c,u),this.isCubeTexture=!0,this.flipY=!1}get images(){return this.image}set images(e){this.image=e}}class Uy extends xr{constructor(e=1,n={}){super(e,e,n),this.isWebGLCubeRenderTarget=!0;const i={width:e,height:e,depth:1},r=[i,i,i,i,i,i];this.texture=new Om(r,n.mapping,n.wrapS,n.wrapT,n.magFilter,n.minFilter,n.format,n.type,n.anisotropy,n.colorSpace),this.texture.isRenderTargetTexture=!0,this.texture.generateMipmaps=n.generateMipmaps!==void 0?n.generateMipmaps:!1,this.texture.minFilter=n.minFilter!==void 0?n.minFilter:On}fromEquirectangularTexture(e,n){this.texture.type=n.type,this.texture.colorSpace=n.colorSpace,this.texture.generateMipmaps=n.generateMipmaps,this.texture.minFilter=n.minFilter,this.texture.magFilter=n.magFilter;const i={uniforms:{tEquirect:{value:null}},vertexShader:`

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
			`},r=new co(5,5,5),s=new ki({name:"CubemapFromEquirect",uniforms:ns(i.uniforms),vertexShader:i.vertexShader,fragmentShader:i.fragmentShader,side:Zt,blending:Oi});s.uniforms.tEquirect.value=n;const o=new Nn(r,s),a=n.minFilter;return n.minFilter===cr&&(n.minFilter=On),new Ly(1,10,this).update(e,o),n.minFilter=a,o.geometry.dispose(),o.material.dispose(),this}clear(e,n,i,r){const s=e.getRenderTarget();for(let o=0;o<6;o++)e.setRenderTarget(this,o),e.clear(n,i,r);e.setRenderTarget(s)}}const Pl=new $,Iy=new $,Oy=new je;class er{constructor(e=new $(1,0,0),n=0){this.isPlane=!0,this.normal=e,this.constant=n}set(e,n){return this.normal.copy(e),this.constant=n,this}setComponents(e,n,i,r){return this.normal.set(e,n,i),this.constant=r,this}setFromNormalAndCoplanarPoint(e,n){return this.normal.copy(e),this.constant=-n.dot(this.normal),this}setFromCoplanarPoints(e,n,i){const r=Pl.subVectors(i,n).cross(Iy.subVectors(e,n)).normalize();return this.setFromNormalAndCoplanarPoint(r,e),this}copy(e){return this.normal.copy(e.normal),this.constant=e.constant,this}normalize(){const e=1/this.normal.length();return this.normal.multiplyScalar(e),this.constant*=e,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(e){return this.normal.dot(e)+this.constant}distanceToSphere(e){return this.distanceToPoint(e.center)-e.radius}projectPoint(e,n){return n.copy(e).addScaledVector(this.normal,-this.distanceToPoint(e))}intersectLine(e,n){const i=e.delta(Pl),r=this.normal.dot(i);if(r===0)return this.distanceToPoint(e.start)===0?n.copy(e.start):null;const s=-(e.start.dot(this.normal)+this.constant)/r;return s<0||s>1?null:n.copy(e.start).addScaledVector(i,s)}intersectsLine(e){const n=this.distanceToPoint(e.start),i=this.distanceToPoint(e.end);return n<0&&i>0||i<0&&n>0}intersectsBox(e){return e.intersectsPlane(this)}intersectsSphere(e){return e.intersectsPlane(this)}coplanarPoint(e){return e.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(e,n){const i=n||Oy.getNormalMatrix(e),r=this.coplanarPoint(Pl).applyMatrix4(e),s=this.normal.applyMatrix3(i).normalize();return this.constant=-r.dot(s),this}translate(e){return this.constant-=e.dot(this.normal),this}equals(e){return e.normal.equals(this.normal)&&e.constant===this.constant}clone(){return new this.constructor().copy(this)}}const Ki=new Au,No=new $;class Nm{constructor(e=new er,n=new er,i=new er,r=new er,s=new er,o=new er){this.planes=[e,n,i,r,s,o]}set(e,n,i,r,s,o){const a=this.planes;return a[0].copy(e),a[1].copy(n),a[2].copy(i),a[3].copy(r),a[4].copy(s),a[5].copy(o),this}copy(e){const n=this.planes;for(let i=0;i<6;i++)n[i].copy(e.planes[i]);return this}setFromProjectionMatrix(e,n=oi){const i=this.planes,r=e.elements,s=r[0],o=r[1],a=r[2],l=r[3],c=r[4],u=r[5],f=r[6],h=r[7],m=r[8],v=r[9],x=r[10],p=r[11],d=r[12],b=r[13],S=r[14],g=r[15];if(i[0].setComponents(l-s,h-c,p-m,g-d).normalize(),i[1].setComponents(l+s,h+c,p+m,g+d).normalize(),i[2].setComponents(l+o,h+u,p+v,g+b).normalize(),i[3].setComponents(l-o,h-u,p-v,g-b).normalize(),i[4].setComponents(l-a,h-f,p-x,g-S).normalize(),n===oi)i[5].setComponents(l+a,h+f,p+x,g+S).normalize();else if(n===pa)i[5].setComponents(a,f,x,S).normalize();else throw new Error("THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: "+n);return this}intersectsObject(e){if(e.boundingSphere!==void 0)e.boundingSphere===null&&e.computeBoundingSphere(),Ki.copy(e.boundingSphere).applyMatrix4(e.matrixWorld);else{const n=e.geometry;n.boundingSphere===null&&n.computeBoundingSphere(),Ki.copy(n.boundingSphere).applyMatrix4(e.matrixWorld)}return this.intersectsSphere(Ki)}intersectsSprite(e){return Ki.center.set(0,0,0),Ki.radius=.7071067811865476,Ki.applyMatrix4(e.matrixWorld),this.intersectsSphere(Ki)}intersectsSphere(e){const n=this.planes,i=e.center,r=-e.radius;for(let s=0;s<6;s++)if(n[s].distanceToPoint(i)<r)return!1;return!0}intersectsBox(e){const n=this.planes;for(let i=0;i<6;i++){const r=n[i];if(No.x=r.normal.x>0?e.max.x:e.min.x,No.y=r.normal.y>0?e.max.y:e.min.y,No.z=r.normal.z>0?e.max.z:e.min.z,r.distanceToPoint(No)<0)return!1}return!0}containsPoint(e){const n=this.planes;for(let i=0;i<6;i++)if(n[i].distanceToPoint(e)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}}function Fm(){let t=null,e=!1,n=null,i=null;function r(s,o){n(s,o),i=t.requestAnimationFrame(r)}return{start:function(){e!==!0&&n!==null&&(i=t.requestAnimationFrame(r),e=!0)},stop:function(){t.cancelAnimationFrame(i),e=!1},setAnimationLoop:function(s){n=s},setContext:function(s){t=s}}}function Ny(t){const e=new WeakMap;function n(a,l){const c=a.array,u=a.usage,f=c.byteLength,h=t.createBuffer();t.bindBuffer(l,h),t.bufferData(l,c,u),a.onUploadCallback();let m;if(c instanceof Float32Array)m=t.FLOAT;else if(c instanceof Uint16Array)a.isFloat16BufferAttribute?m=t.HALF_FLOAT:m=t.UNSIGNED_SHORT;else if(c instanceof Int16Array)m=t.SHORT;else if(c instanceof Uint32Array)m=t.UNSIGNED_INT;else if(c instanceof Int32Array)m=t.INT;else if(c instanceof Int8Array)m=t.BYTE;else if(c instanceof Uint8Array)m=t.UNSIGNED_BYTE;else if(c instanceof Uint8ClampedArray)m=t.UNSIGNED_BYTE;else throw new Error("THREE.WebGLAttributes: Unsupported buffer data format: "+c);return{buffer:h,type:m,bytesPerElement:c.BYTES_PER_ELEMENT,version:a.version,size:f}}function i(a,l,c){const u=l.array,f=l.updateRanges;if(t.bindBuffer(c,a),f.length===0)t.bufferSubData(c,0,u);else{f.sort((m,v)=>m.start-v.start);let h=0;for(let m=1;m<f.length;m++){const v=f[h],x=f[m];x.start<=v.start+v.count+1?v.count=Math.max(v.count,x.start+x.count-v.start):(++h,f[h]=x)}f.length=h+1;for(let m=0,v=f.length;m<v;m++){const x=f[m];t.bufferSubData(c,x.start*u.BYTES_PER_ELEMENT,u,x.start,x.count)}l.clearUpdateRanges()}l.onUploadCallback()}function r(a){return a.isInterleavedBufferAttribute&&(a=a.data),e.get(a)}function s(a){a.isInterleavedBufferAttribute&&(a=a.data);const l=e.get(a);l&&(t.deleteBuffer(l.buffer),e.delete(a))}function o(a,l){if(a.isInterleavedBufferAttribute&&(a=a.data),a.isGLBufferAttribute){const u=e.get(a);(!u||u.version<a.version)&&e.set(a,{buffer:a.buffer,type:a.type,bytesPerElement:a.elementSize,version:a.version});return}const c=e.get(a);if(c===void 0)e.set(a,n(a,l));else if(c.version<a.version){if(c.size!==a.array.byteLength)throw new Error("THREE.WebGLAttributes: The size of the buffer attribute's array buffer does not match the original size. Resizing buffer attributes is not supported.");i(c.buffer,a,l),c.version=a.version}}return{get:r,remove:s,update:o}}class Ia extends Gi{constructor(e=1,n=1,i=1,r=1){super(),this.type="PlaneGeometry",this.parameters={width:e,height:n,widthSegments:i,heightSegments:r};const s=e/2,o=n/2,a=Math.floor(i),l=Math.floor(r),c=a+1,u=l+1,f=e/a,h=n/l,m=[],v=[],x=[],p=[];for(let d=0;d<u;d++){const b=d*h-o;for(let S=0;S<c;S++){const g=S*f-s;v.push(g,-b,0),x.push(0,0,1),p.push(S/a),p.push(1-d/l)}}for(let d=0;d<l;d++)for(let b=0;b<a;b++){const S=b+c*d,g=b+c*(d+1),O=b+1+c*(d+1),R=b+1+c*d;m.push(S,g,R),m.push(g,O,R)}this.setIndex(m),this.setAttribute("position",new zn(v,3)),this.setAttribute("normal",new zn(x,3)),this.setAttribute("uv",new zn(p,2))}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new Ia(e.width,e.height,e.widthSegments,e.heightSegments)}}var Fy=`#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif`,By=`#ifdef USE_ALPHAHASH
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
#endif`,zy=`#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif`,Hy=`#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,ky=`#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif`,Vy=`#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif`,Gy=`#ifdef USE_AOMAP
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
#endif`,Wy=`#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif`,Xy=`#ifdef USE_BATCHING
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
#endif`,$y=`#ifdef USE_BATCHING
	mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
#endif`,qy=`vec3 transformed = vec3( position );
#ifdef USE_ALPHAHASH
	vPosition = vec3( position );
#endif`,jy=`vec3 objectNormal = vec3( normal );
#ifdef USE_TANGENT
	vec3 objectTangent = vec3( tangent.xyz );
#endif`,Yy=`float G_BlinnPhong_Implicit( ) {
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
} // validated`,Ky=`#ifdef USE_IRIDESCENCE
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
#endif`,Zy=`#ifdef USE_BUMPMAP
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
#endif`,Jy=`#if NUM_CLIPPING_PLANES > 0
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
#endif`,Qy=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ NUM_CLIPPING_PLANES ];
#endif`,eM=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
#endif`,tM=`#if NUM_CLIPPING_PLANES > 0
	vClipPosition = - mvPosition.xyz;
#endif`,nM=`#if defined( USE_COLOR_ALPHA )
	diffuseColor *= vColor;
#elif defined( USE_COLOR )
	diffuseColor.rgb *= vColor;
#endif`,iM=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR )
	varying vec3 vColor;
#endif`,rM=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	varying vec3 vColor;
#endif`,sM=`#if defined( USE_COLOR_ALPHA )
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
#endif`,oM=`#define PI 3.141592653589793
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
} // validated`,aM=`#ifdef ENVMAP_TYPE_CUBE_UV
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
#endif`,lM=`vec3 transformedNormal = objectNormal;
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
#endif`,cM=`#ifdef USE_DISPLACEMENTMAP
	uniform sampler2D displacementMap;
	uniform float displacementScale;
	uniform float displacementBias;
#endif`,uM=`#ifdef USE_DISPLACEMENTMAP
	transformed += normalize( objectNormal ) * ( texture2D( displacementMap, vDisplacementMapUv ).x * displacementScale + displacementBias );
#endif`,fM=`#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif`,dM=`#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif`,hM="gl_FragColor = linearToOutputTexel( gl_FragColor );",pM=`vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}`,mM=`#ifdef USE_ENVMAP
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
#endif`,gM=`#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform float flipEnvMap;
	uniform mat3 envMapRotation;
	#ifdef ENVMAP_TYPE_CUBE
		uniform samplerCube envMap;
	#else
		uniform sampler2D envMap;
	#endif
	
#endif`,_M=`#ifdef USE_ENVMAP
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
#endif`,vM=`#ifdef USE_ENVMAP
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		
		varying vec3 vWorldPosition;
	#else
		varying vec3 vReflect;
		uniform float refractionRatio;
	#endif
#endif`,xM=`#ifdef USE_ENVMAP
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
#endif`,SM=`#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
#endif`,yM=`#ifdef USE_FOG
	varying float vFogDepth;
#endif`,MM=`#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`,EM=`#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`,bM=`#ifdef USE_GRADIENTMAP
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
}`,TM=`#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif`,AM=`LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;`,wM=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert`,RM=`uniform bool receiveShadow;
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
#endif`,CM=`#ifdef USE_ENVMAP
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
#endif`,PM=`ToonMaterial material;
material.diffuseColor = diffuseColor.rgb;`,DM=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Toon`,LM=`BlinnPhongMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularColor = specular;
material.specularShininess = shininess;
material.specularStrength = specularStrength;`,UM=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_BlinnPhong`,IM=`PhysicalMaterial material;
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
#endif`,OM=`struct PhysicalMaterial {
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
}`,NM=`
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
#endif`,FM=`#if defined( RE_IndirectDiffuse )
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
#endif`,BM=`#if defined( RE_IndirectDiffuse )
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif`,zM=`#if defined( USE_LOGDEPTHBUF )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif`,HM=`#if defined( USE_LOGDEPTHBUF )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,kM=`#ifdef USE_LOGDEPTHBUF
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,VM=`#ifdef USE_LOGDEPTHBUF
	vFragDepth = 1.0 + gl_Position.w;
	vIsPerspective = float( isPerspectiveMatrix( projectionMatrix ) );
#endif`,GM=`#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif`,WM=`#ifdef USE_MAP
	uniform sampler2D map;
#endif`,XM=`#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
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
#endif`,$M=`#if defined( USE_POINTS_UV )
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
#endif`,qM=`float metalnessFactor = metalness;
#ifdef USE_METALNESSMAP
	vec4 texelMetalness = texture2D( metalnessMap, vMetalnessMapUv );
	metalnessFactor *= texelMetalness.b;
#endif`,jM=`#ifdef USE_METALNESSMAP
	uniform sampler2D metalnessMap;
#endif`,YM=`#ifdef USE_INSTANCING_MORPH
	float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	float morphTargetBaseInfluence = texelFetch( morphTexture, ivec2( 0, gl_InstanceID ), 0 ).r;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		morphTargetInfluences[i] =  texelFetch( morphTexture, ivec2( i + 1, gl_InstanceID ), 0 ).r;
	}
#endif`,KM=`#if defined( USE_MORPHCOLORS )
	vColor *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		#if defined( USE_COLOR_ALPHA )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ) * morphTargetInfluences[ i ];
		#elif defined( USE_COLOR )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ).rgb * morphTargetInfluences[ i ];
		#endif
	}
#endif`,ZM=`#ifdef USE_MORPHNORMALS
	objectNormal *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) objectNormal += getMorph( gl_VertexID, i, 1 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,JM=`#ifdef USE_MORPHTARGETS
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
#endif`,QM=`#ifdef USE_MORPHTARGETS
	transformed *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) transformed += getMorph( gl_VertexID, i, 0 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,eE=`float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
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
vec3 nonPerturbedNormal = normal;`,tE=`#ifdef USE_NORMALMAP_OBJECTSPACE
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
#endif`,nE=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,iE=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,rE=`#ifndef FLAT_SHADED
	vNormal = normalize( transformedNormal );
	#ifdef USE_TANGENT
		vTangent = normalize( transformedTangent );
		vBitangent = normalize( cross( vNormal, vTangent ) * tangent.w );
	#endif
#endif`,sE=`#ifdef USE_NORMALMAP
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
#endif`,oE=`#ifdef USE_CLEARCOAT
	vec3 clearcoatNormal = nonPerturbedNormal;
#endif`,aE=`#ifdef USE_CLEARCOAT_NORMALMAP
	vec3 clearcoatMapN = texture2D( clearcoatNormalMap, vClearcoatNormalMapUv ).xyz * 2.0 - 1.0;
	clearcoatMapN.xy *= clearcoatNormalScale;
	clearcoatNormal = normalize( tbn2 * clearcoatMapN );
#endif`,lE=`#ifdef USE_CLEARCOATMAP
	uniform sampler2D clearcoatMap;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform sampler2D clearcoatNormalMap;
	uniform vec2 clearcoatNormalScale;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform sampler2D clearcoatRoughnessMap;
#endif`,cE=`#ifdef USE_IRIDESCENCEMAP
	uniform sampler2D iridescenceMap;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform sampler2D iridescenceThicknessMap;
#endif`,uE=`#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`,fE=`vec3 packNormalToRGB( const in vec3 normal ) {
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
}`,dE=`#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif`,hE=`vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
	mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
	mvPosition = instanceMatrix * mvPosition;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`,pE=`#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif`,mE=`#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif`,gE=`float roughnessFactor = roughness;
#ifdef USE_ROUGHNESSMAP
	vec4 texelRoughness = texture2D( roughnessMap, vRoughnessMapUv );
	roughnessFactor *= texelRoughness.g;
#endif`,_E=`#ifdef USE_ROUGHNESSMAP
	uniform sampler2D roughnessMap;
#endif`,vE=`#if NUM_SPOT_LIGHT_COORDS > 0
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
#endif`,xE=`#if NUM_SPOT_LIGHT_COORDS > 0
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
#endif`,SE=`#if ( defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 || NUM_POINT_LIGHT_SHADOWS > 0 ) ) || ( NUM_SPOT_LIGHT_COORDS > 0 )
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
#endif`,yE=`float getShadowMask() {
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
}`,ME=`#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x );
	mat4 boneMatY = getBoneMatrix( skinIndex.y );
	mat4 boneMatZ = getBoneMatrix( skinIndex.z );
	mat4 boneMatW = getBoneMatrix( skinIndex.w );
#endif`,EE=`#ifdef USE_SKINNING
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
#endif`,bE=`#ifdef USE_SKINNING
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 );
	vec4 skinned = vec4( 0.0 );
	skinned += boneMatX * skinVertex * skinWeight.x;
	skinned += boneMatY * skinVertex * skinWeight.y;
	skinned += boneMatZ * skinVertex * skinWeight.z;
	skinned += boneMatW * skinVertex * skinWeight.w;
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`,TE=`#ifdef USE_SKINNING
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
#endif`,AE=`float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif`,wE=`#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif`,RE=`#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif`,CE=`#ifndef saturate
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
vec3 CustomToneMapping( vec3 color ) { return color; }`,PE=`#ifdef USE_TRANSMISSION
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
#endif`,DE=`#ifdef USE_TRANSMISSION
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
#endif`,LE=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,UE=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,IE=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,OE=`#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
	vec4 worldPosition = vec4( transformed, 1.0 );
	#ifdef USE_BATCHING
		worldPosition = batchingMatrix * worldPosition;
	#endif
	#ifdef USE_INSTANCING
		worldPosition = instanceMatrix * worldPosition;
	#endif
	worldPosition = modelMatrix * worldPosition;
#endif`;const NE=`varying vec2 vUv;
uniform mat3 uvTransform;
void main() {
	vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`,FE=`uniform sampler2D t2D;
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
}`,BE=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,zE=`#ifdef ENVMAP_TYPE_CUBE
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
}`,HE=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,kE=`uniform samplerCube tCube;
uniform float tFlip;
uniform float opacity;
varying vec3 vWorldDirection;
void main() {
	vec4 texColor = textureCube( tCube, vec3( tFlip * vWorldDirection.x, vWorldDirection.yz ) );
	gl_FragColor = texColor;
	gl_FragColor.a *= opacity;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,VE=`#include <common>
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
}`,GE=`#if DEPTH_PACKING == 3200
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
}`,WE=`#define DISTANCE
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
}`,XE=`#define DISTANCE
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
}`,$E=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
}`,qE=`uniform sampler2D tEquirect;
varying vec3 vWorldDirection;
#include <common>
void main() {
	vec3 direction = normalize( vWorldDirection );
	vec2 sampleUV = equirectUv( direction );
	gl_FragColor = texture2D( tEquirect, sampleUV );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,jE=`uniform float scale;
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
}`,YE=`uniform vec3 diffuse;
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
}`,KE=`#include <common>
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
}`,ZE=`uniform vec3 diffuse;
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
}`,JE=`#define LAMBERT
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
}`,QE=`#define LAMBERT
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
}`,eb=`#define MATCAP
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
}`,tb=`#define MATCAP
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
}`,nb=`#define NORMAL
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
}`,ib=`#define NORMAL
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
}`,rb=`#define PHONG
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
}`,sb=`#define PHONG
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
}`,ob=`#define STANDARD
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
}`,ab=`#define STANDARD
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
}`,lb=`#define TOON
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
}`,cb=`#define TOON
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
}`,ub=`uniform float size;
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
}`,fb=`uniform vec3 diffuse;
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
}`,db=`#include <common>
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
}`,hb=`uniform vec3 color;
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
}`,pb=`uniform float rotation;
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
}`,mb=`uniform vec3 diffuse;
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
}`,Ye={alphahash_fragment:Fy,alphahash_pars_fragment:By,alphamap_fragment:zy,alphamap_pars_fragment:Hy,alphatest_fragment:ky,alphatest_pars_fragment:Vy,aomap_fragment:Gy,aomap_pars_fragment:Wy,batching_pars_vertex:Xy,batching_vertex:$y,begin_vertex:qy,beginnormal_vertex:jy,bsdfs:Yy,iridescence_fragment:Ky,bumpmap_pars_fragment:Zy,clipping_planes_fragment:Jy,clipping_planes_pars_fragment:Qy,clipping_planes_pars_vertex:eM,clipping_planes_vertex:tM,color_fragment:nM,color_pars_fragment:iM,color_pars_vertex:rM,color_vertex:sM,common:oM,cube_uv_reflection_fragment:aM,defaultnormal_vertex:lM,displacementmap_pars_vertex:cM,displacementmap_vertex:uM,emissivemap_fragment:fM,emissivemap_pars_fragment:dM,colorspace_fragment:hM,colorspace_pars_fragment:pM,envmap_fragment:mM,envmap_common_pars_fragment:gM,envmap_pars_fragment:_M,envmap_pars_vertex:vM,envmap_physical_pars_fragment:CM,envmap_vertex:xM,fog_vertex:SM,fog_pars_vertex:yM,fog_fragment:MM,fog_pars_fragment:EM,gradientmap_pars_fragment:bM,lightmap_pars_fragment:TM,lights_lambert_fragment:AM,lights_lambert_pars_fragment:wM,lights_pars_begin:RM,lights_toon_fragment:PM,lights_toon_pars_fragment:DM,lights_phong_fragment:LM,lights_phong_pars_fragment:UM,lights_physical_fragment:IM,lights_physical_pars_fragment:OM,lights_fragment_begin:NM,lights_fragment_maps:FM,lights_fragment_end:BM,logdepthbuf_fragment:zM,logdepthbuf_pars_fragment:HM,logdepthbuf_pars_vertex:kM,logdepthbuf_vertex:VM,map_fragment:GM,map_pars_fragment:WM,map_particle_fragment:XM,map_particle_pars_fragment:$M,metalnessmap_fragment:qM,metalnessmap_pars_fragment:jM,morphinstance_vertex:YM,morphcolor_vertex:KM,morphnormal_vertex:ZM,morphtarget_pars_vertex:JM,morphtarget_vertex:QM,normal_fragment_begin:eE,normal_fragment_maps:tE,normal_pars_fragment:nE,normal_pars_vertex:iE,normal_vertex:rE,normalmap_pars_fragment:sE,clearcoat_normal_fragment_begin:oE,clearcoat_normal_fragment_maps:aE,clearcoat_pars_fragment:lE,iridescence_pars_fragment:cE,opaque_fragment:uE,packing:fE,premultiplied_alpha_fragment:dE,project_vertex:hE,dithering_fragment:pE,dithering_pars_fragment:mE,roughnessmap_fragment:gE,roughnessmap_pars_fragment:_E,shadowmap_pars_fragment:vE,shadowmap_pars_vertex:xE,shadowmap_vertex:SE,shadowmask_pars_fragment:yE,skinbase_vertex:ME,skinning_pars_vertex:EE,skinning_vertex:bE,skinnormal_vertex:TE,specularmap_fragment:AE,specularmap_pars_fragment:wE,tonemapping_fragment:RE,tonemapping_pars_fragment:CE,transmission_fragment:PE,transmission_pars_fragment:DE,uv_pars_fragment:LE,uv_pars_vertex:UE,uv_vertex:IE,worldpos_vertex:OE,background_vert:NE,background_frag:FE,backgroundCube_vert:BE,backgroundCube_frag:zE,cube_vert:HE,cube_frag:kE,depth_vert:VE,depth_frag:GE,distanceRGBA_vert:WE,distanceRGBA_frag:XE,equirect_vert:$E,equirect_frag:qE,linedashed_vert:jE,linedashed_frag:YE,meshbasic_vert:KE,meshbasic_frag:ZE,meshlambert_vert:JE,meshlambert_frag:QE,meshmatcap_vert:eb,meshmatcap_frag:tb,meshnormal_vert:nb,meshnormal_frag:ib,meshphong_vert:rb,meshphong_frag:sb,meshphysical_vert:ob,meshphysical_frag:ab,meshtoon_vert:lb,meshtoon_frag:cb,points_vert:ub,points_frag:fb,shadow_vert:db,shadow_frag:hb,sprite_vert:pb,sprite_frag:mb},xe={common:{diffuse:{value:new lt(16777215)},opacity:{value:1},map:{value:null},mapTransform:{value:new je},alphaMap:{value:null},alphaMapTransform:{value:new je},alphaTest:{value:0}},specularmap:{specularMap:{value:null},specularMapTransform:{value:new je}},envmap:{envMap:{value:null},envMapRotation:{value:new je},flipEnvMap:{value:-1},reflectivity:{value:1},ior:{value:1.5},refractionRatio:{value:.98}},aomap:{aoMap:{value:null},aoMapIntensity:{value:1},aoMapTransform:{value:new je}},lightmap:{lightMap:{value:null},lightMapIntensity:{value:1},lightMapTransform:{value:new je}},bumpmap:{bumpMap:{value:null},bumpMapTransform:{value:new je},bumpScale:{value:1}},normalmap:{normalMap:{value:null},normalMapTransform:{value:new je},normalScale:{value:new ft(1,1)}},displacementmap:{displacementMap:{value:null},displacementMapTransform:{value:new je},displacementScale:{value:1},displacementBias:{value:0}},emissivemap:{emissiveMap:{value:null},emissiveMapTransform:{value:new je}},metalnessmap:{metalnessMap:{value:null},metalnessMapTransform:{value:new je}},roughnessmap:{roughnessMap:{value:null},roughnessMapTransform:{value:new je}},gradientmap:{gradientMap:{value:null}},fog:{fogDensity:{value:25e-5},fogNear:{value:1},fogFar:{value:2e3},fogColor:{value:new lt(16777215)}},lights:{ambientLightColor:{value:[]},lightProbe:{value:[]},directionalLights:{value:[],properties:{direction:{},color:{}}},directionalLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},directionalShadowMap:{value:[]},directionalShadowMatrix:{value:[]},spotLights:{value:[],properties:{color:{},position:{},direction:{},distance:{},coneCos:{},penumbraCos:{},decay:{}}},spotLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},spotLightMap:{value:[]},spotShadowMap:{value:[]},spotLightMatrix:{value:[]},pointLights:{value:[],properties:{color:{},position:{},decay:{},distance:{}}},pointLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{},shadowCameraNear:{},shadowCameraFar:{}}},pointShadowMap:{value:[]},pointShadowMatrix:{value:[]},hemisphereLights:{value:[],properties:{direction:{},skyColor:{},groundColor:{}}},rectAreaLights:{value:[],properties:{color:{},position:{},width:{},height:{}}},ltc_1:{value:null},ltc_2:{value:null}},points:{diffuse:{value:new lt(16777215)},opacity:{value:1},size:{value:1},scale:{value:1},map:{value:null},alphaMap:{value:null},alphaMapTransform:{value:new je},alphaTest:{value:0},uvTransform:{value:new je}},sprite:{diffuse:{value:new lt(16777215)},opacity:{value:1},center:{value:new ft(.5,.5)},rotation:{value:0},map:{value:null},mapTransform:{value:new je},alphaMap:{value:null},alphaMapTransform:{value:new je},alphaTest:{value:0}}},Un={basic:{uniforms:Gt([xe.common,xe.specularmap,xe.envmap,xe.aomap,xe.lightmap,xe.fog]),vertexShader:Ye.meshbasic_vert,fragmentShader:Ye.meshbasic_frag},lambert:{uniforms:Gt([xe.common,xe.specularmap,xe.envmap,xe.aomap,xe.lightmap,xe.emissivemap,xe.bumpmap,xe.normalmap,xe.displacementmap,xe.fog,xe.lights,{emissive:{value:new lt(0)}}]),vertexShader:Ye.meshlambert_vert,fragmentShader:Ye.meshlambert_frag},phong:{uniforms:Gt([xe.common,xe.specularmap,xe.envmap,xe.aomap,xe.lightmap,xe.emissivemap,xe.bumpmap,xe.normalmap,xe.displacementmap,xe.fog,xe.lights,{emissive:{value:new lt(0)},specular:{value:new lt(1118481)},shininess:{value:30}}]),vertexShader:Ye.meshphong_vert,fragmentShader:Ye.meshphong_frag},standard:{uniforms:Gt([xe.common,xe.envmap,xe.aomap,xe.lightmap,xe.emissivemap,xe.bumpmap,xe.normalmap,xe.displacementmap,xe.roughnessmap,xe.metalnessmap,xe.fog,xe.lights,{emissive:{value:new lt(0)},roughness:{value:1},metalness:{value:0},envMapIntensity:{value:1}}]),vertexShader:Ye.meshphysical_vert,fragmentShader:Ye.meshphysical_frag},toon:{uniforms:Gt([xe.common,xe.aomap,xe.lightmap,xe.emissivemap,xe.bumpmap,xe.normalmap,xe.displacementmap,xe.gradientmap,xe.fog,xe.lights,{emissive:{value:new lt(0)}}]),vertexShader:Ye.meshtoon_vert,fragmentShader:Ye.meshtoon_frag},matcap:{uniforms:Gt([xe.common,xe.bumpmap,xe.normalmap,xe.displacementmap,xe.fog,{matcap:{value:null}}]),vertexShader:Ye.meshmatcap_vert,fragmentShader:Ye.meshmatcap_frag},points:{uniforms:Gt([xe.points,xe.fog]),vertexShader:Ye.points_vert,fragmentShader:Ye.points_frag},dashed:{uniforms:Gt([xe.common,xe.fog,{scale:{value:1},dashSize:{value:1},totalSize:{value:2}}]),vertexShader:Ye.linedashed_vert,fragmentShader:Ye.linedashed_frag},depth:{uniforms:Gt([xe.common,xe.displacementmap]),vertexShader:Ye.depth_vert,fragmentShader:Ye.depth_frag},normal:{uniforms:Gt([xe.common,xe.bumpmap,xe.normalmap,xe.displacementmap,{opacity:{value:1}}]),vertexShader:Ye.meshnormal_vert,fragmentShader:Ye.meshnormal_frag},sprite:{uniforms:Gt([xe.sprite,xe.fog]),vertexShader:Ye.sprite_vert,fragmentShader:Ye.sprite_frag},background:{uniforms:{uvTransform:{value:new je},t2D:{value:null},backgroundIntensity:{value:1}},vertexShader:Ye.background_vert,fragmentShader:Ye.background_frag},backgroundCube:{uniforms:{envMap:{value:null},flipEnvMap:{value:-1},backgroundBlurriness:{value:0},backgroundIntensity:{value:1},backgroundRotation:{value:new je}},vertexShader:Ye.backgroundCube_vert,fragmentShader:Ye.backgroundCube_frag},cube:{uniforms:{tCube:{value:null},tFlip:{value:-1},opacity:{value:1}},vertexShader:Ye.cube_vert,fragmentShader:Ye.cube_frag},equirect:{uniforms:{tEquirect:{value:null}},vertexShader:Ye.equirect_vert,fragmentShader:Ye.equirect_frag},distanceRGBA:{uniforms:Gt([xe.common,xe.displacementmap,{referencePosition:{value:new $},nearDistance:{value:1},farDistance:{value:1e3}}]),vertexShader:Ye.distanceRGBA_vert,fragmentShader:Ye.distanceRGBA_frag},shadow:{uniforms:Gt([xe.lights,xe.fog,{color:{value:new lt(0)},opacity:{value:1}}]),vertexShader:Ye.shadow_vert,fragmentShader:Ye.shadow_frag}};Un.physical={uniforms:Gt([Un.standard.uniforms,{clearcoat:{value:0},clearcoatMap:{value:null},clearcoatMapTransform:{value:new je},clearcoatNormalMap:{value:null},clearcoatNormalMapTransform:{value:new je},clearcoatNormalScale:{value:new ft(1,1)},clearcoatRoughness:{value:0},clearcoatRoughnessMap:{value:null},clearcoatRoughnessMapTransform:{value:new je},dispersion:{value:0},iridescence:{value:0},iridescenceMap:{value:null},iridescenceMapTransform:{value:new je},iridescenceIOR:{value:1.3},iridescenceThicknessMinimum:{value:100},iridescenceThicknessMaximum:{value:400},iridescenceThicknessMap:{value:null},iridescenceThicknessMapTransform:{value:new je},sheen:{value:0},sheenColor:{value:new lt(0)},sheenColorMap:{value:null},sheenColorMapTransform:{value:new je},sheenRoughness:{value:1},sheenRoughnessMap:{value:null},sheenRoughnessMapTransform:{value:new je},transmission:{value:0},transmissionMap:{value:null},transmissionMapTransform:{value:new je},transmissionSamplerSize:{value:new ft},transmissionSamplerMap:{value:null},thickness:{value:0},thicknessMap:{value:null},thicknessMapTransform:{value:new je},attenuationDistance:{value:0},attenuationColor:{value:new lt(0)},specularColor:{value:new lt(1,1,1)},specularColorMap:{value:null},specularColorMapTransform:{value:new je},specularIntensity:{value:1},specularIntensityMap:{value:null},specularIntensityMapTransform:{value:new je},anisotropyVector:{value:new ft},anisotropyMap:{value:null},anisotropyMapTransform:{value:new je}}]),vertexShader:Ye.meshphysical_vert,fragmentShader:Ye.meshphysical_frag};const Fo={r:0,b:0,g:0},Zi=new mi,gb=new wt;function _b(t,e,n,i,r,s,o){const a=new lt(0);let l=s===!0?0:1,c,u,f=null,h=0,m=null;function v(b){let S=b.isScene===!0?b.background:null;return S&&S.isTexture&&(S=(b.backgroundBlurriness>0?n:e).get(S)),S}function x(b){let S=!1;const g=v(b);g===null?d(a,l):g&&g.isColor&&(d(g,1),S=!0);const O=t.xr.getEnvironmentBlendMode();O==="additive"?i.buffers.color.setClear(0,0,0,1,o):O==="alpha-blend"&&i.buffers.color.setClear(0,0,0,0,o),(t.autoClear||S)&&(i.buffers.depth.setTest(!0),i.buffers.depth.setMask(!0),i.buffers.color.setMask(!0),t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil))}function p(b,S){const g=v(S);g&&(g.isCubeTexture||g.mapping===Da)?(u===void 0&&(u=new Nn(new co(1,1,1),new ki({name:"BackgroundCubeMaterial",uniforms:ns(Un.backgroundCube.uniforms),vertexShader:Un.backgroundCube.vertexShader,fragmentShader:Un.backgroundCube.fragmentShader,side:Zt,depthTest:!1,depthWrite:!1,fog:!1})),u.geometry.deleteAttribute("normal"),u.geometry.deleteAttribute("uv"),u.onBeforeRender=function(O,R,D){this.matrixWorld.copyPosition(D.matrixWorld)},Object.defineProperty(u.material,"envMap",{get:function(){return this.uniforms.envMap.value}}),r.update(u)),Zi.copy(S.backgroundRotation),Zi.x*=-1,Zi.y*=-1,Zi.z*=-1,g.isCubeTexture&&g.isRenderTargetTexture===!1&&(Zi.y*=-1,Zi.z*=-1),u.material.uniforms.envMap.value=g,u.material.uniforms.flipEnvMap.value=g.isCubeTexture&&g.isRenderTargetTexture===!1?-1:1,u.material.uniforms.backgroundBlurriness.value=S.backgroundBlurriness,u.material.uniforms.backgroundIntensity.value=S.backgroundIntensity,u.material.uniforms.backgroundRotation.value.setFromMatrix4(gb.makeRotationFromEuler(Zi)),u.material.toneMapped=et.getTransfer(g.colorSpace)!==at,(f!==g||h!==g.version||m!==t.toneMapping)&&(u.material.needsUpdate=!0,f=g,h=g.version,m=t.toneMapping),u.layers.enableAll(),b.unshift(u,u.geometry,u.material,0,0,null)):g&&g.isTexture&&(c===void 0&&(c=new Nn(new Ia(2,2),new ki({name:"BackgroundMaterial",uniforms:ns(Un.background.uniforms),vertexShader:Un.background.vertexShader,fragmentShader:Un.background.fragmentShader,side:Hi,depthTest:!1,depthWrite:!1,fog:!1})),c.geometry.deleteAttribute("normal"),Object.defineProperty(c.material,"map",{get:function(){return this.uniforms.t2D.value}}),r.update(c)),c.material.uniforms.t2D.value=g,c.material.uniforms.backgroundIntensity.value=S.backgroundIntensity,c.material.toneMapped=et.getTransfer(g.colorSpace)!==at,g.matrixAutoUpdate===!0&&g.updateMatrix(),c.material.uniforms.uvTransform.value.copy(g.matrix),(f!==g||h!==g.version||m!==t.toneMapping)&&(c.material.needsUpdate=!0,f=g,h=g.version,m=t.toneMapping),c.layers.enableAll(),b.unshift(c,c.geometry,c.material,0,0,null))}function d(b,S){b.getRGB(Fo,Um(t)),i.buffers.color.setClear(Fo.r,Fo.g,Fo.b,S,o)}return{getClearColor:function(){return a},setClearColor:function(b,S=1){a.set(b),l=S,d(a,l)},getClearAlpha:function(){return l},setClearAlpha:function(b){l=b,d(a,l)},render:x,addToRenderList:p}}function vb(t,e){const n=t.getParameter(t.MAX_VERTEX_ATTRIBS),i={},r=h(null);let s=r,o=!1;function a(E,L,J,W,se){let ae=!1;const Z=f(W,J,L);s!==Z&&(s=Z,c(s.object)),ae=m(E,W,J,se),ae&&v(E,W,J,se),se!==null&&e.update(se,t.ELEMENT_ARRAY_BUFFER),(ae||o)&&(o=!1,g(E,L,J,W),se!==null&&t.bindBuffer(t.ELEMENT_ARRAY_BUFFER,e.get(se).buffer))}function l(){return t.createVertexArray()}function c(E){return t.bindVertexArray(E)}function u(E){return t.deleteVertexArray(E)}function f(E,L,J){const W=J.wireframe===!0;let se=i[E.id];se===void 0&&(se={},i[E.id]=se);let ae=se[L.id];ae===void 0&&(ae={},se[L.id]=ae);let Z=ae[W];return Z===void 0&&(Z=h(l()),ae[W]=Z),Z}function h(E){const L=[],J=[],W=[];for(let se=0;se<n;se++)L[se]=0,J[se]=0,W[se]=0;return{geometry:null,program:null,wireframe:!1,newAttributes:L,enabledAttributes:J,attributeDivisors:W,object:E,attributes:{},index:null}}function m(E,L,J,W){const se=s.attributes,ae=L.attributes;let Z=0;const ee=J.getAttributes();for(const V in ee)if(ee[V].location>=0){const ve=se[V];let Re=ae[V];if(Re===void 0&&(V==="instanceMatrix"&&E.instanceMatrix&&(Re=E.instanceMatrix),V==="instanceColor"&&E.instanceColor&&(Re=E.instanceColor)),ve===void 0||ve.attribute!==Re||Re&&ve.data!==Re.data)return!0;Z++}return s.attributesNum!==Z||s.index!==W}function v(E,L,J,W){const se={},ae=L.attributes;let Z=0;const ee=J.getAttributes();for(const V in ee)if(ee[V].location>=0){let ve=ae[V];ve===void 0&&(V==="instanceMatrix"&&E.instanceMatrix&&(ve=E.instanceMatrix),V==="instanceColor"&&E.instanceColor&&(ve=E.instanceColor));const Re={};Re.attribute=ve,ve&&ve.data&&(Re.data=ve.data),se[V]=Re,Z++}s.attributes=se,s.attributesNum=Z,s.index=W}function x(){const E=s.newAttributes;for(let L=0,J=E.length;L<J;L++)E[L]=0}function p(E){d(E,0)}function d(E,L){const J=s.newAttributes,W=s.enabledAttributes,se=s.attributeDivisors;J[E]=1,W[E]===0&&(t.enableVertexAttribArray(E),W[E]=1),se[E]!==L&&(t.vertexAttribDivisor(E,L),se[E]=L)}function b(){const E=s.newAttributes,L=s.enabledAttributes;for(let J=0,W=L.length;J<W;J++)L[J]!==E[J]&&(t.disableVertexAttribArray(J),L[J]=0)}function S(E,L,J,W,se,ae,Z){Z===!0?t.vertexAttribIPointer(E,L,J,se,ae):t.vertexAttribPointer(E,L,J,W,se,ae)}function g(E,L,J,W){x();const se=W.attributes,ae=J.getAttributes(),Z=L.defaultAttributeValues;for(const ee in ae){const V=ae[ee];if(V.location>=0){let pe=se[ee];if(pe===void 0&&(ee==="instanceMatrix"&&E.instanceMatrix&&(pe=E.instanceMatrix),ee==="instanceColor"&&E.instanceColor&&(pe=E.instanceColor)),pe!==void 0){const ve=pe.normalized,Re=pe.itemSize,Be=e.get(pe);if(Be===void 0)continue;const Ke=Be.buffer,Q=Be.type,fe=Be.bytesPerElement,Ee=Q===t.INT||Q===t.UNSIGNED_INT||pe.gpuType===Su;if(pe.isInterleavedBufferAttribute){const _e=pe.data,Fe=_e.stride,ze=pe.offset;if(_e.isInstancedInterleavedBuffer){for(let we=0;we<V.locationSize;we++)d(V.location+we,_e.meshPerAttribute);E.isInstancedMesh!==!0&&W._maxInstanceCount===void 0&&(W._maxInstanceCount=_e.meshPerAttribute*_e.count)}else for(let we=0;we<V.locationSize;we++)p(V.location+we);t.bindBuffer(t.ARRAY_BUFFER,Ke);for(let we=0;we<V.locationSize;we++)S(V.location+we,Re/V.locationSize,Q,ve,Fe*fe,(ze+Re/V.locationSize*we)*fe,Ee)}else{if(pe.isInstancedBufferAttribute){for(let _e=0;_e<V.locationSize;_e++)d(V.location+_e,pe.meshPerAttribute);E.isInstancedMesh!==!0&&W._maxInstanceCount===void 0&&(W._maxInstanceCount=pe.meshPerAttribute*pe.count)}else for(let _e=0;_e<V.locationSize;_e++)p(V.location+_e);t.bindBuffer(t.ARRAY_BUFFER,Ke);for(let _e=0;_e<V.locationSize;_e++)S(V.location+_e,Re/V.locationSize,Q,ve,Re*fe,Re/V.locationSize*_e*fe,Ee)}}else if(Z!==void 0){const ve=Z[ee];if(ve!==void 0)switch(ve.length){case 2:t.vertexAttrib2fv(V.location,ve);break;case 3:t.vertexAttrib3fv(V.location,ve);break;case 4:t.vertexAttrib4fv(V.location,ve);break;default:t.vertexAttrib1fv(V.location,ve)}}}}b()}function O(){I();for(const E in i){const L=i[E];for(const J in L){const W=L[J];for(const se in W)u(W[se].object),delete W[se];delete L[J]}delete i[E]}}function R(E){if(i[E.id]===void 0)return;const L=i[E.id];for(const J in L){const W=L[J];for(const se in W)u(W[se].object),delete W[se];delete L[J]}delete i[E.id]}function D(E){for(const L in i){const J=i[L];if(J[E.id]===void 0)continue;const W=J[E.id];for(const se in W)u(W[se].object),delete W[se];delete J[E.id]}}function I(){T(),o=!0,s!==r&&(s=r,c(s.object))}function T(){r.geometry=null,r.program=null,r.wireframe=!1}return{setup:a,reset:I,resetDefaultState:T,dispose:O,releaseStatesOfGeometry:R,releaseStatesOfProgram:D,initAttributes:x,enableAttribute:p,disableUnusedAttributes:b}}function xb(t,e,n){let i;function r(c){i=c}function s(c,u){t.drawArrays(i,c,u),n.update(u,i,1)}function o(c,u,f){f!==0&&(t.drawArraysInstanced(i,c,u,f),n.update(u,i,f))}function a(c,u,f){if(f===0)return;e.get("WEBGL_multi_draw").multiDrawArraysWEBGL(i,c,0,u,0,f);let m=0;for(let v=0;v<f;v++)m+=u[v];n.update(m,i,1)}function l(c,u,f,h){if(f===0)return;const m=e.get("WEBGL_multi_draw");if(m===null)for(let v=0;v<c.length;v++)o(c[v],u[v],h[v]);else{m.multiDrawArraysInstancedWEBGL(i,c,0,u,0,h,0,f);let v=0;for(let x=0;x<f;x++)v+=u[x]*h[x];n.update(v,i,1)}}this.setMode=r,this.render=s,this.renderInstances=o,this.renderMultiDraw=a,this.renderMultiDrawInstances=l}function Sb(t,e,n,i){let r;function s(){if(r!==void 0)return r;if(e.has("EXT_texture_filter_anisotropic")===!0){const D=e.get("EXT_texture_filter_anisotropic");r=t.getParameter(D.MAX_TEXTURE_MAX_ANISOTROPY_EXT)}else r=0;return r}function o(D){return!(D!==yn&&i.convert(D)!==t.getParameter(t.IMPLEMENTATION_COLOR_READ_FORMAT))}function a(D){const I=D===so&&(e.has("EXT_color_buffer_half_float")||e.has("EXT_color_buffer_float"));return!(D!==pi&&i.convert(D)!==t.getParameter(t.IMPLEMENTATION_COLOR_READ_TYPE)&&D!==si&&!I)}function l(D){if(D==="highp"){if(t.getShaderPrecisionFormat(t.VERTEX_SHADER,t.HIGH_FLOAT).precision>0&&t.getShaderPrecisionFormat(t.FRAGMENT_SHADER,t.HIGH_FLOAT).precision>0)return"highp";D="mediump"}return D==="mediump"&&t.getShaderPrecisionFormat(t.VERTEX_SHADER,t.MEDIUM_FLOAT).precision>0&&t.getShaderPrecisionFormat(t.FRAGMENT_SHADER,t.MEDIUM_FLOAT).precision>0?"mediump":"lowp"}let c=n.precision!==void 0?n.precision:"highp";const u=l(c);u!==c&&(console.warn("THREE.WebGLRenderer:",c,"not supported, using",u,"instead."),c=u);const f=n.logarithmicDepthBuffer===!0,h=n.reverseDepthBuffer===!0&&e.has("EXT_clip_control"),m=t.getParameter(t.MAX_TEXTURE_IMAGE_UNITS),v=t.getParameter(t.MAX_VERTEX_TEXTURE_IMAGE_UNITS),x=t.getParameter(t.MAX_TEXTURE_SIZE),p=t.getParameter(t.MAX_CUBE_MAP_TEXTURE_SIZE),d=t.getParameter(t.MAX_VERTEX_ATTRIBS),b=t.getParameter(t.MAX_VERTEX_UNIFORM_VECTORS),S=t.getParameter(t.MAX_VARYING_VECTORS),g=t.getParameter(t.MAX_FRAGMENT_UNIFORM_VECTORS),O=v>0,R=t.getParameter(t.MAX_SAMPLES);return{isWebGL2:!0,getMaxAnisotropy:s,getMaxPrecision:l,textureFormatReadable:o,textureTypeReadable:a,precision:c,logarithmicDepthBuffer:f,reverseDepthBuffer:h,maxTextures:m,maxVertexTextures:v,maxTextureSize:x,maxCubemapSize:p,maxAttributes:d,maxVertexUniforms:b,maxVaryings:S,maxFragmentUniforms:g,vertexTextures:O,maxSamples:R}}function yb(t){const e=this;let n=null,i=0,r=!1,s=!1;const o=new er,a=new je,l={value:null,needsUpdate:!1};this.uniform=l,this.numPlanes=0,this.numIntersection=0,this.init=function(f,h){const m=f.length!==0||h||i!==0||r;return r=h,i=f.length,m},this.beginShadows=function(){s=!0,u(null)},this.endShadows=function(){s=!1},this.setGlobalState=function(f,h){n=u(f,h,0)},this.setState=function(f,h,m){const v=f.clippingPlanes,x=f.clipIntersection,p=f.clipShadows,d=t.get(f);if(!r||v===null||v.length===0||s&&!p)s?u(null):c();else{const b=s?0:i,S=b*4;let g=d.clippingState||null;l.value=g,g=u(v,h,S,m);for(let O=0;O!==S;++O)g[O]=n[O];d.clippingState=g,this.numIntersection=x?this.numPlanes:0,this.numPlanes+=b}};function c(){l.value!==n&&(l.value=n,l.needsUpdate=i>0),e.numPlanes=i,e.numIntersection=0}function u(f,h,m,v){const x=f!==null?f.length:0;let p=null;if(x!==0){if(p=l.value,v!==!0||p===null){const d=m+x*4,b=h.matrixWorldInverse;a.getNormalMatrix(b),(p===null||p.length<d)&&(p=new Float32Array(d));for(let S=0,g=m;S!==x;++S,g+=4)o.copy(f[S]).applyMatrix4(b,a),o.normal.toArray(p,g),p[g+3]=o.constant}l.value=p,l.needsUpdate=!0}return e.numPlanes=x,e.numIntersection=0,p}}function Mb(t){let e=new WeakMap;function n(o,a){return a===hc?o.mapping=Jr:a===pc&&(o.mapping=Qr),o}function i(o){if(o&&o.isTexture){const a=o.mapping;if(a===hc||a===pc)if(e.has(o)){const l=e.get(o).texture;return n(l,o.mapping)}else{const l=o.image;if(l&&l.height>0){const c=new Uy(l.height);return c.fromEquirectangularTexture(t,o),e.set(o,c),o.addEventListener("dispose",r),n(c.texture,o.mapping)}else return null}}return o}function r(o){const a=o.target;a.removeEventListener("dispose",r);const l=e.get(a);l!==void 0&&(e.delete(a),l.dispose())}function s(){e=new WeakMap}return{get:i,dispose:s}}class Eb extends Im{constructor(e=-1,n=1,i=1,r=-1,s=.1,o=2e3){super(),this.isOrthographicCamera=!0,this.type="OrthographicCamera",this.zoom=1,this.view=null,this.left=e,this.right=n,this.top=i,this.bottom=r,this.near=s,this.far=o,this.updateProjectionMatrix()}copy(e,n){return super.copy(e,n),this.left=e.left,this.right=e.right,this.top=e.top,this.bottom=e.bottom,this.near=e.near,this.far=e.far,this.zoom=e.zoom,this.view=e.view===null?null:Object.assign({},e.view),this}setViewOffset(e,n,i,r,s,o){this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=n,this.view.offsetX=i,this.view.offsetY=r,this.view.width=s,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=(this.right-this.left)/(2*this.zoom),n=(this.top-this.bottom)/(2*this.zoom),i=(this.right+this.left)/2,r=(this.top+this.bottom)/2;let s=i-e,o=i+e,a=r+n,l=r-n;if(this.view!==null&&this.view.enabled){const c=(this.right-this.left)/this.view.fullWidth/this.zoom,u=(this.top-this.bottom)/this.view.fullHeight/this.zoom;s+=c*this.view.offsetX,o=s+c*this.view.width,a-=u*this.view.offsetY,l=a-u*this.view.height}this.projectionMatrix.makeOrthographic(s,o,a,l,this.near,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const n=super.toJSON(e);return n.object.zoom=this.zoom,n.object.left=this.left,n.object.right=this.right,n.object.top=this.top,n.object.bottom=this.bottom,n.object.near=this.near,n.object.far=this.far,this.view!==null&&(n.object.view=Object.assign({},this.view)),n}}const Gr=4,Cd=[.125,.215,.35,.446,.526,.582],rr=20,Dl=new Eb,Pd=new lt;let Ll=null,Ul=0,Il=0,Ol=!1;const tr=(1+Math.sqrt(5))/2,zr=1/tr,Dd=[new $(-tr,zr,0),new $(tr,zr,0),new $(-zr,0,tr),new $(zr,0,tr),new $(0,tr,-zr),new $(0,tr,zr),new $(-1,1,-1),new $(1,1,-1),new $(-1,1,1),new $(1,1,1)];class Ld{constructor(e){this._renderer=e,this._pingPongRenderTarget=null,this._lodMax=0,this._cubeSize=0,this._lodPlanes=[],this._sizeLods=[],this._sigmas=[],this._blurMaterial=null,this._cubemapMaterial=null,this._equirectMaterial=null,this._compileMaterial(this._blurMaterial)}fromScene(e,n=0,i=.1,r=100){Ll=this._renderer.getRenderTarget(),Ul=this._renderer.getActiveCubeFace(),Il=this._renderer.getActiveMipmapLevel(),Ol=this._renderer.xr.enabled,this._renderer.xr.enabled=!1,this._setSize(256);const s=this._allocateTargets();return s.depthBuffer=!0,this._sceneToCubeUV(e,i,r,s),n>0&&this._blur(s,0,0,n),this._applyPMREM(s),this._cleanup(s),s}fromEquirectangular(e,n=null){return this._fromTexture(e,n)}fromCubemap(e,n=null){return this._fromTexture(e,n)}compileCubemapShader(){this._cubemapMaterial===null&&(this._cubemapMaterial=Od(),this._compileMaterial(this._cubemapMaterial))}compileEquirectangularShader(){this._equirectMaterial===null&&(this._equirectMaterial=Id(),this._compileMaterial(this._equirectMaterial))}dispose(){this._dispose(),this._cubemapMaterial!==null&&this._cubemapMaterial.dispose(),this._equirectMaterial!==null&&this._equirectMaterial.dispose()}_setSize(e){this._lodMax=Math.floor(Math.log2(e)),this._cubeSize=Math.pow(2,this._lodMax)}_dispose(){this._blurMaterial!==null&&this._blurMaterial.dispose(),this._pingPongRenderTarget!==null&&this._pingPongRenderTarget.dispose();for(let e=0;e<this._lodPlanes.length;e++)this._lodPlanes[e].dispose()}_cleanup(e){this._renderer.setRenderTarget(Ll,Ul,Il),this._renderer.xr.enabled=Ol,e.scissorTest=!1,Bo(e,0,0,e.width,e.height)}_fromTexture(e,n){e.mapping===Jr||e.mapping===Qr?this._setSize(e.image.length===0?16:e.image[0].width||e.image[0].image.width):this._setSize(e.image.width/4),Ll=this._renderer.getRenderTarget(),Ul=this._renderer.getActiveCubeFace(),Il=this._renderer.getActiveMipmapLevel(),Ol=this._renderer.xr.enabled,this._renderer.xr.enabled=!1;const i=n||this._allocateTargets();return this._textureToCubeUV(e,i),this._applyPMREM(i),this._cleanup(i),i}_allocateTargets(){const e=3*Math.max(this._cubeSize,112),n=4*this._cubeSize,i={magFilter:On,minFilter:On,generateMipmaps:!1,type:so,format:yn,colorSpace:cs,depthBuffer:!1},r=Ud(e,n,i);if(this._pingPongRenderTarget===null||this._pingPongRenderTarget.width!==e||this._pingPongRenderTarget.height!==n){this._pingPongRenderTarget!==null&&this._dispose(),this._pingPongRenderTarget=Ud(e,n,i);const{_lodMax:s}=this;({sizeLods:this._sizeLods,lodPlanes:this._lodPlanes,sigmas:this._sigmas}=bb(s)),this._blurMaterial=Tb(s,e,n)}return r}_compileMaterial(e){const n=new Nn(this._lodPlanes[0],e);this._renderer.compile(n,Dl)}_sceneToCubeUV(e,n,i,r){const a=new un(90,1,n,i),l=[1,-1,1,1,1,1],c=[1,1,1,-1,-1,-1],u=this._renderer,f=u.autoClear,h=u.toneMapping;u.getClearColor(Pd),u.toneMapping=Ni,u.autoClear=!1;const m=new wu({name:"PMREM.Background",side:Zt,depthWrite:!1,depthTest:!1}),v=new Nn(new co,m);let x=!1;const p=e.background;p?p.isColor&&(m.color.copy(p),e.background=null,x=!0):(m.color.copy(Pd),x=!0);for(let d=0;d<6;d++){const b=d%3;b===0?(a.up.set(0,l[d],0),a.lookAt(c[d],0,0)):b===1?(a.up.set(0,0,l[d]),a.lookAt(0,c[d],0)):(a.up.set(0,l[d],0),a.lookAt(0,0,c[d]));const S=this._cubeSize;Bo(r,b*S,d>2?S:0,S,S),u.setRenderTarget(r),x&&u.render(v,a),u.render(e,a)}v.geometry.dispose(),v.material.dispose(),u.toneMapping=h,u.autoClear=f,e.background=p}_textureToCubeUV(e,n){const i=this._renderer,r=e.mapping===Jr||e.mapping===Qr;r?(this._cubemapMaterial===null&&(this._cubemapMaterial=Od()),this._cubemapMaterial.uniforms.flipEnvMap.value=e.isRenderTargetTexture===!1?-1:1):this._equirectMaterial===null&&(this._equirectMaterial=Id());const s=r?this._cubemapMaterial:this._equirectMaterial,o=new Nn(this._lodPlanes[0],s),a=s.uniforms;a.envMap.value=e;const l=this._cubeSize;Bo(n,0,0,3*l,2*l),i.setRenderTarget(n),i.render(o,Dl)}_applyPMREM(e){const n=this._renderer,i=n.autoClear;n.autoClear=!1;const r=this._lodPlanes.length;for(let s=1;s<r;s++){const o=Math.sqrt(this._sigmas[s]*this._sigmas[s]-this._sigmas[s-1]*this._sigmas[s-1]),a=Dd[(r-s-1)%Dd.length];this._blur(e,s-1,s,o,a)}n.autoClear=i}_blur(e,n,i,r,s){const o=this._pingPongRenderTarget;this._halfBlur(e,o,n,i,r,"latitudinal",s),this._halfBlur(o,e,i,i,r,"longitudinal",s)}_halfBlur(e,n,i,r,s,o,a){const l=this._renderer,c=this._blurMaterial;o!=="latitudinal"&&o!=="longitudinal"&&console.error("blur direction must be either latitudinal or longitudinal!");const u=3,f=new Nn(this._lodPlanes[r],c),h=c.uniforms,m=this._sizeLods[i]-1,v=isFinite(s)?Math.PI/(2*m):2*Math.PI/(2*rr-1),x=s/v,p=isFinite(s)?1+Math.floor(u*x):rr;p>rr&&console.warn(`sigmaRadians, ${s}, is too large and will clip, as it requested ${p} samples when the maximum is set to ${rr}`);const d=[];let b=0;for(let D=0;D<rr;++D){const I=D/x,T=Math.exp(-I*I/2);d.push(T),D===0?b+=T:D<p&&(b+=2*T)}for(let D=0;D<d.length;D++)d[D]=d[D]/b;h.envMap.value=e.texture,h.samples.value=p,h.weights.value=d,h.latitudinal.value=o==="latitudinal",a&&(h.poleAxis.value=a);const{_lodMax:S}=this;h.dTheta.value=v,h.mipInt.value=S-i;const g=this._sizeLods[r],O=3*g*(r>S-Gr?r-S+Gr:0),R=4*(this._cubeSize-g);Bo(n,O,R,3*g,2*g),l.setRenderTarget(n),l.render(f,Dl)}}function bb(t){const e=[],n=[],i=[];let r=t;const s=t-Gr+1+Cd.length;for(let o=0;o<s;o++){const a=Math.pow(2,r);n.push(a);let l=1/a;o>t-Gr?l=Cd[o-t+Gr-1]:o===0&&(l=0),i.push(l);const c=1/(a-2),u=-c,f=1+c,h=[u,u,f,u,f,f,u,u,f,f,u,f],m=6,v=6,x=3,p=2,d=1,b=new Float32Array(x*v*m),S=new Float32Array(p*v*m),g=new Float32Array(d*v*m);for(let R=0;R<m;R++){const D=R%3*2/3-1,I=R>2?0:-1,T=[D,I,0,D+2/3,I,0,D+2/3,I+1,0,D,I,0,D+2/3,I+1,0,D,I+1,0];b.set(T,x*v*R),S.set(h,p*v*R);const E=[R,R,R,R,R,R];g.set(E,d*v*R)}const O=new Gi;O.setAttribute("position",new Bn(b,x)),O.setAttribute("uv",new Bn(S,p)),O.setAttribute("faceIndex",new Bn(g,d)),e.push(O),r>Gr&&r--}return{lodPlanes:e,sizeLods:n,sigmas:i}}function Ud(t,e,n){const i=new xr(t,e,n);return i.texture.mapping=Da,i.texture.name="PMREM.cubeUv",i.scissorTest=!0,i}function Bo(t,e,n,i,r){t.viewport.set(e,n,i,r),t.scissor.set(e,n,i,r)}function Tb(t,e,n){const i=new Float32Array(rr),r=new $(0,1,0);return new ki({name:"SphericalGaussianBlur",defines:{n:rr,CUBEUV_TEXEL_WIDTH:1/e,CUBEUV_TEXEL_HEIGHT:1/n,CUBEUV_MAX_MIP:`${t}.0`},uniforms:{envMap:{value:null},samples:{value:1},weights:{value:i},latitudinal:{value:!1},dTheta:{value:0},mipInt:{value:0},poleAxis:{value:r}},vertexShader:Ru(),fragmentShader:`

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
		`,blending:Oi,depthTest:!1,depthWrite:!1})}function Id(){return new ki({name:"EquirectangularToCubeUV",uniforms:{envMap:{value:null}},vertexShader:Ru(),fragmentShader:`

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
		`,blending:Oi,depthTest:!1,depthWrite:!1})}function Od(){return new ki({name:"CubemapToCubeUV",uniforms:{envMap:{value:null},flipEnvMap:{value:-1}},vertexShader:Ru(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			uniform float flipEnvMap;

			varying vec3 vOutputDirection;

			uniform samplerCube envMap;

			void main() {

				gl_FragColor = textureCube( envMap, vec3( flipEnvMap * vOutputDirection.x, vOutputDirection.yz ) );

			}
		`,blending:Oi,depthTest:!1,depthWrite:!1})}function Ru(){return`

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
	`}function Ab(t){let e=new WeakMap,n=null;function i(a){if(a&&a.isTexture){const l=a.mapping,c=l===hc||l===pc,u=l===Jr||l===Qr;if(c||u){let f=e.get(a);const h=f!==void 0?f.texture.pmremVersion:0;if(a.isRenderTargetTexture&&a.pmremVersion!==h)return n===null&&(n=new Ld(t)),f=c?n.fromEquirectangular(a,f):n.fromCubemap(a,f),f.texture.pmremVersion=a.pmremVersion,e.set(a,f),f.texture;if(f!==void 0)return f.texture;{const m=a.image;return c&&m&&m.height>0||u&&m&&r(m)?(n===null&&(n=new Ld(t)),f=c?n.fromEquirectangular(a):n.fromCubemap(a),f.texture.pmremVersion=a.pmremVersion,e.set(a,f),a.addEventListener("dispose",s),f.texture):null}}}return a}function r(a){let l=0;const c=6;for(let u=0;u<c;u++)a[u]!==void 0&&l++;return l===c}function s(a){const l=a.target;l.removeEventListener("dispose",s);const c=e.get(l);c!==void 0&&(e.delete(l),c.dispose())}function o(){e=new WeakMap,n!==null&&(n.dispose(),n=null)}return{get:i,dispose:o}}function wb(t){const e={};function n(i){if(e[i]!==void 0)return e[i];let r;switch(i){case"WEBGL_depth_texture":r=t.getExtension("WEBGL_depth_texture")||t.getExtension("MOZ_WEBGL_depth_texture")||t.getExtension("WEBKIT_WEBGL_depth_texture");break;case"EXT_texture_filter_anisotropic":r=t.getExtension("EXT_texture_filter_anisotropic")||t.getExtension("MOZ_EXT_texture_filter_anisotropic")||t.getExtension("WEBKIT_EXT_texture_filter_anisotropic");break;case"WEBGL_compressed_texture_s3tc":r=t.getExtension("WEBGL_compressed_texture_s3tc")||t.getExtension("MOZ_WEBGL_compressed_texture_s3tc")||t.getExtension("WEBKIT_WEBGL_compressed_texture_s3tc");break;case"WEBGL_compressed_texture_pvrtc":r=t.getExtension("WEBGL_compressed_texture_pvrtc")||t.getExtension("WEBKIT_WEBGL_compressed_texture_pvrtc");break;default:r=t.getExtension(i)}return e[i]=r,r}return{has:function(i){return n(i)!==null},init:function(){n("EXT_color_buffer_float"),n("WEBGL_clip_cull_distance"),n("OES_texture_float_linear"),n("EXT_color_buffer_half_float"),n("WEBGL_multisampled_render_to_texture"),n("WEBGL_render_shared_exponent")},get:function(i){const r=n(i);return r===null&&Ps("THREE.WebGLRenderer: "+i+" extension not supported."),r}}}function Rb(t,e,n,i){const r={},s=new WeakMap;function o(f){const h=f.target;h.index!==null&&e.remove(h.index);for(const v in h.attributes)e.remove(h.attributes[v]);for(const v in h.morphAttributes){const x=h.morphAttributes[v];for(let p=0,d=x.length;p<d;p++)e.remove(x[p])}h.removeEventListener("dispose",o),delete r[h.id];const m=s.get(h);m&&(e.remove(m),s.delete(h)),i.releaseStatesOfGeometry(h),h.isInstancedBufferGeometry===!0&&delete h._maxInstanceCount,n.memory.geometries--}function a(f,h){return r[h.id]===!0||(h.addEventListener("dispose",o),r[h.id]=!0,n.memory.geometries++),h}function l(f){const h=f.attributes;for(const v in h)e.update(h[v],t.ARRAY_BUFFER);const m=f.morphAttributes;for(const v in m){const x=m[v];for(let p=0,d=x.length;p<d;p++)e.update(x[p],t.ARRAY_BUFFER)}}function c(f){const h=[],m=f.index,v=f.attributes.position;let x=0;if(m!==null){const b=m.array;x=m.version;for(let S=0,g=b.length;S<g;S+=3){const O=b[S+0],R=b[S+1],D=b[S+2];h.push(O,R,R,D,D,O)}}else if(v!==void 0){const b=v.array;x=v.version;for(let S=0,g=b.length/3-1;S<g;S+=3){const O=S+0,R=S+1,D=S+2;h.push(O,R,R,D,D,O)}}else return;const p=new(Am(h)?Lm:Dm)(h,1);p.version=x;const d=s.get(f);d&&e.remove(d),s.set(f,p)}function u(f){const h=s.get(f);if(h){const m=f.index;m!==null&&h.version<m.version&&c(f)}else c(f);return s.get(f)}return{get:a,update:l,getWireframeAttribute:u}}function Cb(t,e,n){let i;function r(h){i=h}let s,o;function a(h){s=h.type,o=h.bytesPerElement}function l(h,m){t.drawElements(i,m,s,h*o),n.update(m,i,1)}function c(h,m,v){v!==0&&(t.drawElementsInstanced(i,m,s,h*o,v),n.update(m,i,v))}function u(h,m,v){if(v===0)return;e.get("WEBGL_multi_draw").multiDrawElementsWEBGL(i,m,0,s,h,0,v);let p=0;for(let d=0;d<v;d++)p+=m[d];n.update(p,i,1)}function f(h,m,v,x){if(v===0)return;const p=e.get("WEBGL_multi_draw");if(p===null)for(let d=0;d<h.length;d++)c(h[d]/o,m[d],x[d]);else{p.multiDrawElementsInstancedWEBGL(i,m,0,s,h,0,x,0,v);let d=0;for(let b=0;b<v;b++)d+=m[b]*x[b];n.update(d,i,1)}}this.setMode=r,this.setIndex=a,this.render=l,this.renderInstances=c,this.renderMultiDraw=u,this.renderMultiDrawInstances=f}function Pb(t){const e={geometries:0,textures:0},n={frame:0,calls:0,triangles:0,points:0,lines:0};function i(s,o,a){switch(n.calls++,o){case t.TRIANGLES:n.triangles+=a*(s/3);break;case t.LINES:n.lines+=a*(s/2);break;case t.LINE_STRIP:n.lines+=a*(s-1);break;case t.LINE_LOOP:n.lines+=a*s;break;case t.POINTS:n.points+=a*s;break;default:console.error("THREE.WebGLInfo: Unknown draw mode:",o);break}}function r(){n.calls=0,n.triangles=0,n.points=0,n.lines=0}return{memory:e,render:n,programs:null,autoReset:!0,reset:r,update:i}}function Db(t,e,n){const i=new WeakMap,r=new Mt;function s(o,a,l){const c=o.morphTargetInfluences,u=a.morphAttributes.position||a.morphAttributes.normal||a.morphAttributes.color,f=u!==void 0?u.length:0;let h=i.get(a);if(h===void 0||h.count!==f){let E=function(){I.dispose(),i.delete(a),a.removeEventListener("dispose",E)};var m=E;h!==void 0&&h.texture.dispose();const v=a.morphAttributes.position!==void 0,x=a.morphAttributes.normal!==void 0,p=a.morphAttributes.color!==void 0,d=a.morphAttributes.position||[],b=a.morphAttributes.normal||[],S=a.morphAttributes.color||[];let g=0;v===!0&&(g=1),x===!0&&(g=2),p===!0&&(g=3);let O=a.attributes.position.count*g,R=1;O>e.maxTextureSize&&(R=Math.ceil(O/e.maxTextureSize),O=e.maxTextureSize);const D=new Float32Array(O*R*4*f),I=new Rm(D,O,R,f);I.type=si,I.needsUpdate=!0;const T=g*4;for(let L=0;L<f;L++){const J=d[L],W=b[L],se=S[L],ae=O*R*4*L;for(let Z=0;Z<J.count;Z++){const ee=Z*T;v===!0&&(r.fromBufferAttribute(J,Z),D[ae+ee+0]=r.x,D[ae+ee+1]=r.y,D[ae+ee+2]=r.z,D[ae+ee+3]=0),x===!0&&(r.fromBufferAttribute(W,Z),D[ae+ee+4]=r.x,D[ae+ee+5]=r.y,D[ae+ee+6]=r.z,D[ae+ee+7]=0),p===!0&&(r.fromBufferAttribute(se,Z),D[ae+ee+8]=r.x,D[ae+ee+9]=r.y,D[ae+ee+10]=r.z,D[ae+ee+11]=se.itemSize===4?r.w:1)}}h={count:f,texture:I,size:new ft(O,R)},i.set(a,h),a.addEventListener("dispose",E)}if(o.isInstancedMesh===!0&&o.morphTexture!==null)l.getUniforms().setValue(t,"morphTexture",o.morphTexture,n);else{let v=0;for(let p=0;p<c.length;p++)v+=c[p];const x=a.morphTargetsRelative?1:1-v;l.getUniforms().setValue(t,"morphTargetBaseInfluence",x),l.getUniforms().setValue(t,"morphTargetInfluences",c)}l.getUniforms().setValue(t,"morphTargetsTexture",h.texture,n),l.getUniforms().setValue(t,"morphTargetsTextureSize",h.size)}return{update:s}}function Lb(t,e,n,i){let r=new WeakMap;function s(l){const c=i.render.frame,u=l.geometry,f=e.get(l,u);if(r.get(f)!==c&&(e.update(f),r.set(f,c)),l.isInstancedMesh&&(l.hasEventListener("dispose",a)===!1&&l.addEventListener("dispose",a),r.get(l)!==c&&(n.update(l.instanceMatrix,t.ARRAY_BUFFER),l.instanceColor!==null&&n.update(l.instanceColor,t.ARRAY_BUFFER),r.set(l,c))),l.isSkinnedMesh){const h=l.skeleton;r.get(h)!==c&&(h.update(),r.set(h,c))}return f}function o(){r=new WeakMap}function a(l){const c=l.target;c.removeEventListener("dispose",a),n.remove(c.instanceMatrix),c.instanceColor!==null&&n.remove(c.instanceColor)}return{update:s,dispose:o}}class Bm extends Jt{constructor(e,n,i,r,s,o,a,l,c,u=$r){if(u!==$r&&u!==ts)throw new Error("DepthTexture format must be either THREE.DepthFormat or THREE.DepthStencilFormat");i===void 0&&u===$r&&(i=vr),i===void 0&&u===ts&&(i=es),super(null,r,s,o,a,l,u,i,c),this.isDepthTexture=!0,this.image={width:e,height:n},this.magFilter=a!==void 0?a:bn,this.minFilter=l!==void 0?l:bn,this.flipY=!1,this.generateMipmaps=!1,this.compareFunction=null}copy(e){return super.copy(e),this.compareFunction=e.compareFunction,this}toJSON(e){const n=super.toJSON(e);return this.compareFunction!==null&&(n.compareFunction=this.compareFunction),n}}const zm=new Jt,Nd=new Bm(1,1),Hm=new Rm,km=new gy,Vm=new Om,Fd=[],Bd=[],zd=new Float32Array(16),Hd=new Float32Array(9),kd=new Float32Array(4);function fs(t,e,n){const i=t[0];if(i<=0||i>0)return t;const r=e*n;let s=Fd[r];if(s===void 0&&(s=new Float32Array(r),Fd[r]=s),e!==0){i.toArray(s,0);for(let o=1,a=0;o!==e;++o)a+=n,t[o].toArray(s,a)}return s}function Dt(t,e){if(t.length!==e.length)return!1;for(let n=0,i=t.length;n<i;n++)if(t[n]!==e[n])return!1;return!0}function Lt(t,e){for(let n=0,i=e.length;n<i;n++)t[n]=e[n]}function Oa(t,e){let n=Bd[e];n===void 0&&(n=new Int32Array(e),Bd[e]=n);for(let i=0;i!==e;++i)n[i]=t.allocateTextureUnit();return n}function Ub(t,e){const n=this.cache;n[0]!==e&&(t.uniform1f(this.addr,e),n[0]=e)}function Ib(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2f(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Dt(n,e))return;t.uniform2fv(this.addr,e),Lt(n,e)}}function Ob(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3f(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else if(e.r!==void 0)(n[0]!==e.r||n[1]!==e.g||n[2]!==e.b)&&(t.uniform3f(this.addr,e.r,e.g,e.b),n[0]=e.r,n[1]=e.g,n[2]=e.b);else{if(Dt(n,e))return;t.uniform3fv(this.addr,e),Lt(n,e)}}function Nb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4f(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Dt(n,e))return;t.uniform4fv(this.addr,e),Lt(n,e)}}function Fb(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Dt(n,e))return;t.uniformMatrix2fv(this.addr,!1,e),Lt(n,e)}else{if(Dt(n,i))return;kd.set(i),t.uniformMatrix2fv(this.addr,!1,kd),Lt(n,i)}}function Bb(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Dt(n,e))return;t.uniformMatrix3fv(this.addr,!1,e),Lt(n,e)}else{if(Dt(n,i))return;Hd.set(i),t.uniformMatrix3fv(this.addr,!1,Hd),Lt(n,i)}}function zb(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Dt(n,e))return;t.uniformMatrix4fv(this.addr,!1,e),Lt(n,e)}else{if(Dt(n,i))return;zd.set(i),t.uniformMatrix4fv(this.addr,!1,zd),Lt(n,i)}}function Hb(t,e){const n=this.cache;n[0]!==e&&(t.uniform1i(this.addr,e),n[0]=e)}function kb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2i(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Dt(n,e))return;t.uniform2iv(this.addr,e),Lt(n,e)}}function Vb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3i(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else{if(Dt(n,e))return;t.uniform3iv(this.addr,e),Lt(n,e)}}function Gb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4i(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Dt(n,e))return;t.uniform4iv(this.addr,e),Lt(n,e)}}function Wb(t,e){const n=this.cache;n[0]!==e&&(t.uniform1ui(this.addr,e),n[0]=e)}function Xb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2ui(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Dt(n,e))return;t.uniform2uiv(this.addr,e),Lt(n,e)}}function $b(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3ui(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else{if(Dt(n,e))return;t.uniform3uiv(this.addr,e),Lt(n,e)}}function qb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4ui(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Dt(n,e))return;t.uniform4uiv(this.addr,e),Lt(n,e)}}function jb(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r);let s;this.type===t.SAMPLER_2D_SHADOW?(Nd.compareFunction=Tm,s=Nd):s=zm,n.setTexture2D(e||s,r)}function Yb(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTexture3D(e||km,r)}function Kb(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTextureCube(e||Vm,r)}function Zb(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTexture2DArray(e||Hm,r)}function Jb(t){switch(t){case 5126:return Ub;case 35664:return Ib;case 35665:return Ob;case 35666:return Nb;case 35674:return Fb;case 35675:return Bb;case 35676:return zb;case 5124:case 35670:return Hb;case 35667:case 35671:return kb;case 35668:case 35672:return Vb;case 35669:case 35673:return Gb;case 5125:return Wb;case 36294:return Xb;case 36295:return $b;case 36296:return qb;case 35678:case 36198:case 36298:case 36306:case 35682:return jb;case 35679:case 36299:case 36307:return Yb;case 35680:case 36300:case 36308:case 36293:return Kb;case 36289:case 36303:case 36311:case 36292:return Zb}}function Qb(t,e){t.uniform1fv(this.addr,e)}function eT(t,e){const n=fs(e,this.size,2);t.uniform2fv(this.addr,n)}function tT(t,e){const n=fs(e,this.size,3);t.uniform3fv(this.addr,n)}function nT(t,e){const n=fs(e,this.size,4);t.uniform4fv(this.addr,n)}function iT(t,e){const n=fs(e,this.size,4);t.uniformMatrix2fv(this.addr,!1,n)}function rT(t,e){const n=fs(e,this.size,9);t.uniformMatrix3fv(this.addr,!1,n)}function sT(t,e){const n=fs(e,this.size,16);t.uniformMatrix4fv(this.addr,!1,n)}function oT(t,e){t.uniform1iv(this.addr,e)}function aT(t,e){t.uniform2iv(this.addr,e)}function lT(t,e){t.uniform3iv(this.addr,e)}function cT(t,e){t.uniform4iv(this.addr,e)}function uT(t,e){t.uniform1uiv(this.addr,e)}function fT(t,e){t.uniform2uiv(this.addr,e)}function dT(t,e){t.uniform3uiv(this.addr,e)}function hT(t,e){t.uniform4uiv(this.addr,e)}function pT(t,e,n){const i=this.cache,r=e.length,s=Oa(n,r);Dt(i,s)||(t.uniform1iv(this.addr,s),Lt(i,s));for(let o=0;o!==r;++o)n.setTexture2D(e[o]||zm,s[o])}function mT(t,e,n){const i=this.cache,r=e.length,s=Oa(n,r);Dt(i,s)||(t.uniform1iv(this.addr,s),Lt(i,s));for(let o=0;o!==r;++o)n.setTexture3D(e[o]||km,s[o])}function gT(t,e,n){const i=this.cache,r=e.length,s=Oa(n,r);Dt(i,s)||(t.uniform1iv(this.addr,s),Lt(i,s));for(let o=0;o!==r;++o)n.setTextureCube(e[o]||Vm,s[o])}function _T(t,e,n){const i=this.cache,r=e.length,s=Oa(n,r);Dt(i,s)||(t.uniform1iv(this.addr,s),Lt(i,s));for(let o=0;o!==r;++o)n.setTexture2DArray(e[o]||Hm,s[o])}function vT(t){switch(t){case 5126:return Qb;case 35664:return eT;case 35665:return tT;case 35666:return nT;case 35674:return iT;case 35675:return rT;case 35676:return sT;case 5124:case 35670:return oT;case 35667:case 35671:return aT;case 35668:case 35672:return lT;case 35669:case 35673:return cT;case 5125:return uT;case 36294:return fT;case 36295:return dT;case 36296:return hT;case 35678:case 36198:case 36298:case 36306:case 35682:return pT;case 35679:case 36299:case 36307:return mT;case 35680:case 36300:case 36308:case 36293:return gT;case 36289:case 36303:case 36311:case 36292:return _T}}class xT{constructor(e,n,i){this.id=e,this.addr=i,this.cache=[],this.type=n.type,this.setValue=Jb(n.type)}}class ST{constructor(e,n,i){this.id=e,this.addr=i,this.cache=[],this.type=n.type,this.size=n.size,this.setValue=vT(n.type)}}class yT{constructor(e){this.id=e,this.seq=[],this.map={}}setValue(e,n,i){const r=this.seq;for(let s=0,o=r.length;s!==o;++s){const a=r[s];a.setValue(e,n[a.id],i)}}}const Nl=/(\w+)(\])?(\[|\.)?/g;function Vd(t,e){t.seq.push(e),t.map[e.id]=e}function MT(t,e,n){const i=t.name,r=i.length;for(Nl.lastIndex=0;;){const s=Nl.exec(i),o=Nl.lastIndex;let a=s[1];const l=s[2]==="]",c=s[3];if(l&&(a=a|0),c===void 0||c==="["&&o+2===r){Vd(n,c===void 0?new xT(a,t,e):new ST(a,t,e));break}else{let f=n.map[a];f===void 0&&(f=new yT(a),Vd(n,f)),n=f}}}class na{constructor(e,n){this.seq=[],this.map={};const i=e.getProgramParameter(n,e.ACTIVE_UNIFORMS);for(let r=0;r<i;++r){const s=e.getActiveUniform(n,r),o=e.getUniformLocation(n,s.name);MT(s,o,this)}}setValue(e,n,i,r){const s=this.map[n];s!==void 0&&s.setValue(e,i,r)}setOptional(e,n,i){const r=n[i];r!==void 0&&this.setValue(e,i,r)}static upload(e,n,i,r){for(let s=0,o=n.length;s!==o;++s){const a=n[s],l=i[a.id];l.needsUpdate!==!1&&a.setValue(e,l.value,r)}}static seqWithValue(e,n){const i=[];for(let r=0,s=e.length;r!==s;++r){const o=e[r];o.id in n&&i.push(o)}return i}}function Gd(t,e,n){const i=t.createShader(e);return t.shaderSource(i,n),t.compileShader(i),i}const ET=37297;let bT=0;function TT(t,e){const n=t.split(`
`),i=[],r=Math.max(e-6,0),s=Math.min(e+6,n.length);for(let o=r;o<s;o++){const a=o+1;i.push(`${a===e?">":" "} ${a}: ${n[o]}`)}return i.join(`
`)}const Wd=new je;function AT(t){et._getMatrix(Wd,et.workingColorSpace,t);const e=`mat3( ${Wd.elements.map(n=>n.toFixed(4))} )`;switch(et.getTransfer(t)){case La:return[e,"LinearTransferOETF"];case at:return[e,"sRGBTransferOETF"];default:return console.warn("THREE.WebGLProgram: Unsupported color space: ",t),[e,"LinearTransferOETF"]}}function Xd(t,e,n){const i=t.getShaderParameter(e,t.COMPILE_STATUS),r=t.getShaderInfoLog(e).trim();if(i&&r==="")return"";const s=/ERROR: 0:(\d+)/.exec(r);if(s){const o=parseInt(s[1]);return n.toUpperCase()+`

`+r+`

`+TT(t.getShaderSource(e),o)}else return r}function wT(t,e){const n=AT(e);return[`vec4 ${t}( vec4 value ) {`,`	return ${n[1]}( vec4( value.rgb * ${n[0]}, value.a ) );`,"}"].join(`
`)}function RT(t,e){let n;switch(e){case VS:n="Linear";break;case GS:n="Reinhard";break;case WS:n="Cineon";break;case XS:n="ACESFilmic";break;case qS:n="AgX";break;case jS:n="Neutral";break;case $S:n="Custom";break;default:console.warn("THREE.WebGLProgram: Unsupported toneMapping:",e),n="Linear"}return"vec3 "+t+"( vec3 color ) { return "+n+"ToneMapping( color ); }"}const zo=new $;function CT(){et.getLuminanceCoefficients(zo);const t=zo.x.toFixed(4),e=zo.y.toFixed(4),n=zo.z.toFixed(4);return["float luminance( const in vec3 rgb ) {",`	const vec3 weights = vec3( ${t}, ${e}, ${n} );`,"	return dot( weights, rgb );","}"].join(`
`)}function PT(t){return[t.extensionClipCullDistance?"#extension GL_ANGLE_clip_cull_distance : require":"",t.extensionMultiDraw?"#extension GL_ANGLE_multi_draw : require":""].filter(Ds).join(`
`)}function DT(t){const e=[];for(const n in t){const i=t[n];i!==!1&&e.push("#define "+n+" "+i)}return e.join(`
`)}function LT(t,e){const n={},i=t.getProgramParameter(e,t.ACTIVE_ATTRIBUTES);for(let r=0;r<i;r++){const s=t.getActiveAttrib(e,r),o=s.name;let a=1;s.type===t.FLOAT_MAT2&&(a=2),s.type===t.FLOAT_MAT3&&(a=3),s.type===t.FLOAT_MAT4&&(a=4),n[o]={type:s.type,location:t.getAttribLocation(e,o),locationSize:a}}return n}function Ds(t){return t!==""}function $d(t,e){const n=e.numSpotLightShadows+e.numSpotLightMaps-e.numSpotLightShadowsWithMaps;return t.replace(/NUM_DIR_LIGHTS/g,e.numDirLights).replace(/NUM_SPOT_LIGHTS/g,e.numSpotLights).replace(/NUM_SPOT_LIGHT_MAPS/g,e.numSpotLightMaps).replace(/NUM_SPOT_LIGHT_COORDS/g,n).replace(/NUM_RECT_AREA_LIGHTS/g,e.numRectAreaLights).replace(/NUM_POINT_LIGHTS/g,e.numPointLights).replace(/NUM_HEMI_LIGHTS/g,e.numHemiLights).replace(/NUM_DIR_LIGHT_SHADOWS/g,e.numDirLightShadows).replace(/NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS/g,e.numSpotLightShadowsWithMaps).replace(/NUM_SPOT_LIGHT_SHADOWS/g,e.numSpotLightShadows).replace(/NUM_POINT_LIGHT_SHADOWS/g,e.numPointLightShadows)}function qd(t,e){return t.replace(/NUM_CLIPPING_PLANES/g,e.numClippingPlanes).replace(/UNION_CLIPPING_PLANES/g,e.numClippingPlanes-e.numClipIntersection)}const UT=/^[ \t]*#include +<([\w\d./]+)>/gm;function Wc(t){return t.replace(UT,OT)}const IT=new Map;function OT(t,e){let n=Ye[e];if(n===void 0){const i=IT.get(e);if(i!==void 0)n=Ye[i],console.warn('THREE.WebGLRenderer: Shader chunk "%s" has been deprecated. Use "%s" instead.',e,i);else throw new Error("Can not resolve #include <"+e+">")}return Wc(n)}const NT=/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g;function jd(t){return t.replace(NT,FT)}function FT(t,e,n,i){let r="";for(let s=parseInt(e);s<parseInt(n);s++)r+=i.replace(/\[\s*i\s*\]/g,"[ "+s+" ]").replace(/UNROLLED_LOOP_INDEX/g,s);return r}function Yd(t){let e=`precision ${t.precision} float;
	precision ${t.precision} int;
	precision ${t.precision} sampler2D;
	precision ${t.precision} samplerCube;
	precision ${t.precision} sampler3D;
	precision ${t.precision} sampler2DArray;
	precision ${t.precision} sampler2DShadow;
	precision ${t.precision} samplerCubeShadow;
	precision ${t.precision} sampler2DArrayShadow;
	precision ${t.precision} isampler2D;
	precision ${t.precision} isampler3D;
	precision ${t.precision} isamplerCube;
	precision ${t.precision} isampler2DArray;
	precision ${t.precision} usampler2D;
	precision ${t.precision} usampler3D;
	precision ${t.precision} usamplerCube;
	precision ${t.precision} usampler2DArray;
	`;return t.precision==="highp"?e+=`
#define HIGH_PRECISION`:t.precision==="mediump"?e+=`
#define MEDIUM_PRECISION`:t.precision==="lowp"&&(e+=`
#define LOW_PRECISION`),e}function BT(t){let e="SHADOWMAP_TYPE_BASIC";return t.shadowMapType===dm?e="SHADOWMAP_TYPE_PCF":t.shadowMapType===yS?e="SHADOWMAP_TYPE_PCF_SOFT":t.shadowMapType===Jn&&(e="SHADOWMAP_TYPE_VSM"),e}function zT(t){let e="ENVMAP_TYPE_CUBE";if(t.envMap)switch(t.envMapMode){case Jr:case Qr:e="ENVMAP_TYPE_CUBE";break;case Da:e="ENVMAP_TYPE_CUBE_UV";break}return e}function HT(t){let e="ENVMAP_MODE_REFLECTION";if(t.envMap)switch(t.envMapMode){case Qr:e="ENVMAP_MODE_REFRACTION";break}return e}function kT(t){let e="ENVMAP_BLENDING_NONE";if(t.envMap)switch(t.combine){case hm:e="ENVMAP_BLENDING_MULTIPLY";break;case HS:e="ENVMAP_BLENDING_MIX";break;case kS:e="ENVMAP_BLENDING_ADD";break}return e}function VT(t){const e=t.envMapCubeUVHeight;if(e===null)return null;const n=Math.log2(e)-2,i=1/e;return{texelWidth:1/(3*Math.max(Math.pow(2,n),112)),texelHeight:i,maxMip:n}}function GT(t,e,n,i){const r=t.getContext(),s=n.defines;let o=n.vertexShader,a=n.fragmentShader;const l=BT(n),c=zT(n),u=HT(n),f=kT(n),h=VT(n),m=PT(n),v=DT(s),x=r.createProgram();let p,d,b=n.glslVersion?"#version "+n.glslVersion+`
`:"";n.isRawShaderMaterial?(p=["#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,v].filter(Ds).join(`
`),p.length>0&&(p+=`
`),d=["#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,v].filter(Ds).join(`
`),d.length>0&&(d+=`
`)):(p=[Yd(n),"#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,v,n.extensionClipCullDistance?"#define USE_CLIP_DISTANCE":"",n.batching?"#define USE_BATCHING":"",n.batchingColor?"#define USE_BATCHING_COLOR":"",n.instancing?"#define USE_INSTANCING":"",n.instancingColor?"#define USE_INSTANCING_COLOR":"",n.instancingMorph?"#define USE_INSTANCING_MORPH":"",n.useFog&&n.fog?"#define USE_FOG":"",n.useFog&&n.fogExp2?"#define FOG_EXP2":"",n.map?"#define USE_MAP":"",n.envMap?"#define USE_ENVMAP":"",n.envMap?"#define "+u:"",n.lightMap?"#define USE_LIGHTMAP":"",n.aoMap?"#define USE_AOMAP":"",n.bumpMap?"#define USE_BUMPMAP":"",n.normalMap?"#define USE_NORMALMAP":"",n.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",n.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",n.displacementMap?"#define USE_DISPLACEMENTMAP":"",n.emissiveMap?"#define USE_EMISSIVEMAP":"",n.anisotropy?"#define USE_ANISOTROPY":"",n.anisotropyMap?"#define USE_ANISOTROPYMAP":"",n.clearcoatMap?"#define USE_CLEARCOATMAP":"",n.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",n.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",n.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",n.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",n.specularMap?"#define USE_SPECULARMAP":"",n.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",n.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",n.roughnessMap?"#define USE_ROUGHNESSMAP":"",n.metalnessMap?"#define USE_METALNESSMAP":"",n.alphaMap?"#define USE_ALPHAMAP":"",n.alphaHash?"#define USE_ALPHAHASH":"",n.transmission?"#define USE_TRANSMISSION":"",n.transmissionMap?"#define USE_TRANSMISSIONMAP":"",n.thicknessMap?"#define USE_THICKNESSMAP":"",n.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",n.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",n.mapUv?"#define MAP_UV "+n.mapUv:"",n.alphaMapUv?"#define ALPHAMAP_UV "+n.alphaMapUv:"",n.lightMapUv?"#define LIGHTMAP_UV "+n.lightMapUv:"",n.aoMapUv?"#define AOMAP_UV "+n.aoMapUv:"",n.emissiveMapUv?"#define EMISSIVEMAP_UV "+n.emissiveMapUv:"",n.bumpMapUv?"#define BUMPMAP_UV "+n.bumpMapUv:"",n.normalMapUv?"#define NORMALMAP_UV "+n.normalMapUv:"",n.displacementMapUv?"#define DISPLACEMENTMAP_UV "+n.displacementMapUv:"",n.metalnessMapUv?"#define METALNESSMAP_UV "+n.metalnessMapUv:"",n.roughnessMapUv?"#define ROUGHNESSMAP_UV "+n.roughnessMapUv:"",n.anisotropyMapUv?"#define ANISOTROPYMAP_UV "+n.anisotropyMapUv:"",n.clearcoatMapUv?"#define CLEARCOATMAP_UV "+n.clearcoatMapUv:"",n.clearcoatNormalMapUv?"#define CLEARCOAT_NORMALMAP_UV "+n.clearcoatNormalMapUv:"",n.clearcoatRoughnessMapUv?"#define CLEARCOAT_ROUGHNESSMAP_UV "+n.clearcoatRoughnessMapUv:"",n.iridescenceMapUv?"#define IRIDESCENCEMAP_UV "+n.iridescenceMapUv:"",n.iridescenceThicknessMapUv?"#define IRIDESCENCE_THICKNESSMAP_UV "+n.iridescenceThicknessMapUv:"",n.sheenColorMapUv?"#define SHEEN_COLORMAP_UV "+n.sheenColorMapUv:"",n.sheenRoughnessMapUv?"#define SHEEN_ROUGHNESSMAP_UV "+n.sheenRoughnessMapUv:"",n.specularMapUv?"#define SPECULARMAP_UV "+n.specularMapUv:"",n.specularColorMapUv?"#define SPECULAR_COLORMAP_UV "+n.specularColorMapUv:"",n.specularIntensityMapUv?"#define SPECULAR_INTENSITYMAP_UV "+n.specularIntensityMapUv:"",n.transmissionMapUv?"#define TRANSMISSIONMAP_UV "+n.transmissionMapUv:"",n.thicknessMapUv?"#define THICKNESSMAP_UV "+n.thicknessMapUv:"",n.vertexTangents&&n.flatShading===!1?"#define USE_TANGENT":"",n.vertexColors?"#define USE_COLOR":"",n.vertexAlphas?"#define USE_COLOR_ALPHA":"",n.vertexUv1s?"#define USE_UV1":"",n.vertexUv2s?"#define USE_UV2":"",n.vertexUv3s?"#define USE_UV3":"",n.pointsUvs?"#define USE_POINTS_UV":"",n.flatShading?"#define FLAT_SHADED":"",n.skinning?"#define USE_SKINNING":"",n.morphTargets?"#define USE_MORPHTARGETS":"",n.morphNormals&&n.flatShading===!1?"#define USE_MORPHNORMALS":"",n.morphColors?"#define USE_MORPHCOLORS":"",n.morphTargetsCount>0?"#define MORPHTARGETS_TEXTURE_STRIDE "+n.morphTextureStride:"",n.morphTargetsCount>0?"#define MORPHTARGETS_COUNT "+n.morphTargetsCount:"",n.doubleSided?"#define DOUBLE_SIDED":"",n.flipSided?"#define FLIP_SIDED":"",n.shadowMapEnabled?"#define USE_SHADOWMAP":"",n.shadowMapEnabled?"#define "+l:"",n.sizeAttenuation?"#define USE_SIZEATTENUATION":"",n.numLightProbes>0?"#define USE_LIGHT_PROBES":"",n.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",n.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 modelMatrix;","uniform mat4 modelViewMatrix;","uniform mat4 projectionMatrix;","uniform mat4 viewMatrix;","uniform mat3 normalMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;","#ifdef USE_INSTANCING","	attribute mat4 instanceMatrix;","#endif","#ifdef USE_INSTANCING_COLOR","	attribute vec3 instanceColor;","#endif","#ifdef USE_INSTANCING_MORPH","	uniform sampler2D morphTexture;","#endif","attribute vec3 position;","attribute vec3 normal;","attribute vec2 uv;","#ifdef USE_UV1","	attribute vec2 uv1;","#endif","#ifdef USE_UV2","	attribute vec2 uv2;","#endif","#ifdef USE_UV3","	attribute vec2 uv3;","#endif","#ifdef USE_TANGENT","	attribute vec4 tangent;","#endif","#if defined( USE_COLOR_ALPHA )","	attribute vec4 color;","#elif defined( USE_COLOR )","	attribute vec3 color;","#endif","#ifdef USE_SKINNING","	attribute vec4 skinIndex;","	attribute vec4 skinWeight;","#endif",`
`].filter(Ds).join(`
`),d=[Yd(n),"#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,v,n.useFog&&n.fog?"#define USE_FOG":"",n.useFog&&n.fogExp2?"#define FOG_EXP2":"",n.alphaToCoverage?"#define ALPHA_TO_COVERAGE":"",n.map?"#define USE_MAP":"",n.matcap?"#define USE_MATCAP":"",n.envMap?"#define USE_ENVMAP":"",n.envMap?"#define "+c:"",n.envMap?"#define "+u:"",n.envMap?"#define "+f:"",h?"#define CUBEUV_TEXEL_WIDTH "+h.texelWidth:"",h?"#define CUBEUV_TEXEL_HEIGHT "+h.texelHeight:"",h?"#define CUBEUV_MAX_MIP "+h.maxMip+".0":"",n.lightMap?"#define USE_LIGHTMAP":"",n.aoMap?"#define USE_AOMAP":"",n.bumpMap?"#define USE_BUMPMAP":"",n.normalMap?"#define USE_NORMALMAP":"",n.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",n.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",n.emissiveMap?"#define USE_EMISSIVEMAP":"",n.anisotropy?"#define USE_ANISOTROPY":"",n.anisotropyMap?"#define USE_ANISOTROPYMAP":"",n.clearcoat?"#define USE_CLEARCOAT":"",n.clearcoatMap?"#define USE_CLEARCOATMAP":"",n.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",n.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",n.dispersion?"#define USE_DISPERSION":"",n.iridescence?"#define USE_IRIDESCENCE":"",n.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",n.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",n.specularMap?"#define USE_SPECULARMAP":"",n.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",n.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",n.roughnessMap?"#define USE_ROUGHNESSMAP":"",n.metalnessMap?"#define USE_METALNESSMAP":"",n.alphaMap?"#define USE_ALPHAMAP":"",n.alphaTest?"#define USE_ALPHATEST":"",n.alphaHash?"#define USE_ALPHAHASH":"",n.sheen?"#define USE_SHEEN":"",n.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",n.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",n.transmission?"#define USE_TRANSMISSION":"",n.transmissionMap?"#define USE_TRANSMISSIONMAP":"",n.thicknessMap?"#define USE_THICKNESSMAP":"",n.vertexTangents&&n.flatShading===!1?"#define USE_TANGENT":"",n.vertexColors||n.instancingColor||n.batchingColor?"#define USE_COLOR":"",n.vertexAlphas?"#define USE_COLOR_ALPHA":"",n.vertexUv1s?"#define USE_UV1":"",n.vertexUv2s?"#define USE_UV2":"",n.vertexUv3s?"#define USE_UV3":"",n.pointsUvs?"#define USE_POINTS_UV":"",n.gradientMap?"#define USE_GRADIENTMAP":"",n.flatShading?"#define FLAT_SHADED":"",n.doubleSided?"#define DOUBLE_SIDED":"",n.flipSided?"#define FLIP_SIDED":"",n.shadowMapEnabled?"#define USE_SHADOWMAP":"",n.shadowMapEnabled?"#define "+l:"",n.premultipliedAlpha?"#define PREMULTIPLIED_ALPHA":"",n.numLightProbes>0?"#define USE_LIGHT_PROBES":"",n.decodeVideoTexture?"#define DECODE_VIDEO_TEXTURE":"",n.decodeVideoTextureEmissive?"#define DECODE_VIDEO_TEXTURE_EMISSIVE":"",n.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",n.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 viewMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;",n.toneMapping!==Ni?"#define TONE_MAPPING":"",n.toneMapping!==Ni?Ye.tonemapping_pars_fragment:"",n.toneMapping!==Ni?RT("toneMapping",n.toneMapping):"",n.dithering?"#define DITHERING":"",n.opaque?"#define OPAQUE":"",Ye.colorspace_pars_fragment,wT("linearToOutputTexel",n.outputColorSpace),CT(),n.useDepthPacking?"#define DEPTH_PACKING "+n.depthPacking:"",`
`].filter(Ds).join(`
`)),o=Wc(o),o=$d(o,n),o=qd(o,n),a=Wc(a),a=$d(a,n),a=qd(a,n),o=jd(o),a=jd(a),n.isRawShaderMaterial!==!0&&(b=`#version 300 es
`,p=[m,"#define attribute in","#define varying out","#define texture2D texture"].join(`
`)+`
`+p,d=["#define varying in",n.glslVersion===ld?"":"layout(location = 0) out highp vec4 pc_fragColor;",n.glslVersion===ld?"":"#define gl_FragColor pc_fragColor","#define gl_FragDepthEXT gl_FragDepth","#define texture2D texture","#define textureCube texture","#define texture2DProj textureProj","#define texture2DLodEXT textureLod","#define texture2DProjLodEXT textureProjLod","#define textureCubeLodEXT textureLod","#define texture2DGradEXT textureGrad","#define texture2DProjGradEXT textureProjGrad","#define textureCubeGradEXT textureGrad"].join(`
`)+`
`+d);const S=b+p+o,g=b+d+a,O=Gd(r,r.VERTEX_SHADER,S),R=Gd(r,r.FRAGMENT_SHADER,g);r.attachShader(x,O),r.attachShader(x,R),n.index0AttributeName!==void 0?r.bindAttribLocation(x,0,n.index0AttributeName):n.morphTargets===!0&&r.bindAttribLocation(x,0,"position"),r.linkProgram(x);function D(L){if(t.debug.checkShaderErrors){const J=r.getProgramInfoLog(x).trim(),W=r.getShaderInfoLog(O).trim(),se=r.getShaderInfoLog(R).trim();let ae=!0,Z=!0;if(r.getProgramParameter(x,r.LINK_STATUS)===!1)if(ae=!1,typeof t.debug.onShaderError=="function")t.debug.onShaderError(r,x,O,R);else{const ee=Xd(r,O,"vertex"),V=Xd(r,R,"fragment");console.error("THREE.WebGLProgram: Shader Error "+r.getError()+" - VALIDATE_STATUS "+r.getProgramParameter(x,r.VALIDATE_STATUS)+`

Material Name: `+L.name+`
Material Type: `+L.type+`

Program Info Log: `+J+`
`+ee+`
`+V)}else J!==""?console.warn("THREE.WebGLProgram: Program Info Log:",J):(W===""||se==="")&&(Z=!1);Z&&(L.diagnostics={runnable:ae,programLog:J,vertexShader:{log:W,prefix:p},fragmentShader:{log:se,prefix:d}})}r.deleteShader(O),r.deleteShader(R),I=new na(r,x),T=LT(r,x)}let I;this.getUniforms=function(){return I===void 0&&D(this),I};let T;this.getAttributes=function(){return T===void 0&&D(this),T};let E=n.rendererExtensionParallelShaderCompile===!1;return this.isReady=function(){return E===!1&&(E=r.getProgramParameter(x,ET)),E},this.destroy=function(){i.releaseStatesOfProgram(this),r.deleteProgram(x),this.program=void 0},this.type=n.shaderType,this.name=n.shaderName,this.id=bT++,this.cacheKey=e,this.usedTimes=1,this.program=x,this.vertexShader=O,this.fragmentShader=R,this}let WT=0;class XT{constructor(){this.shaderCache=new Map,this.materialCache=new Map}update(e){const n=e.vertexShader,i=e.fragmentShader,r=this._getShaderStage(n),s=this._getShaderStage(i),o=this._getShaderCacheForMaterial(e);return o.has(r)===!1&&(o.add(r),r.usedTimes++),o.has(s)===!1&&(o.add(s),s.usedTimes++),this}remove(e){const n=this.materialCache.get(e);for(const i of n)i.usedTimes--,i.usedTimes===0&&this.shaderCache.delete(i.code);return this.materialCache.delete(e),this}getVertexShaderID(e){return this._getShaderStage(e.vertexShader).id}getFragmentShaderID(e){return this._getShaderStage(e.fragmentShader).id}dispose(){this.shaderCache.clear(),this.materialCache.clear()}_getShaderCacheForMaterial(e){const n=this.materialCache;let i=n.get(e);return i===void 0&&(i=new Set,n.set(e,i)),i}_getShaderStage(e){const n=this.shaderCache;let i=n.get(e);return i===void 0&&(i=new $T(e),n.set(e,i)),i}}class $T{constructor(e){this.id=WT++,this.code=e,this.usedTimes=0}}function qT(t,e,n,i,r,s,o){const a=new Cm,l=new XT,c=new Set,u=[],f=r.logarithmicDepthBuffer,h=r.vertexTextures;let m=r.precision;const v={MeshDepthMaterial:"depth",MeshDistanceMaterial:"distanceRGBA",MeshNormalMaterial:"normal",MeshBasicMaterial:"basic",MeshLambertMaterial:"lambert",MeshPhongMaterial:"phong",MeshToonMaterial:"toon",MeshStandardMaterial:"physical",MeshPhysicalMaterial:"physical",MeshMatcapMaterial:"matcap",LineBasicMaterial:"basic",LineDashedMaterial:"dashed",PointsMaterial:"points",ShadowMaterial:"shadow",SpriteMaterial:"sprite"};function x(T){return c.add(T),T===0?"uv":`uv${T}`}function p(T,E,L,J,W){const se=J.fog,ae=W.geometry,Z=T.isMeshStandardMaterial?J.environment:null,ee=(T.isMeshStandardMaterial?n:e).get(T.envMap||Z),V=ee&&ee.mapping===Da?ee.image.height:null,pe=v[T.type];T.precision!==null&&(m=r.getMaxPrecision(T.precision),m!==T.precision&&console.warn("THREE.WebGLProgram.getParameters:",T.precision,"not supported, using",m,"instead."));const ve=ae.morphAttributes.position||ae.morphAttributes.normal||ae.morphAttributes.color,Re=ve!==void 0?ve.length:0;let Be=0;ae.morphAttributes.position!==void 0&&(Be=1),ae.morphAttributes.normal!==void 0&&(Be=2),ae.morphAttributes.color!==void 0&&(Be=3);let Ke,Q,fe,Ee;if(pe){const ot=Un[pe];Ke=ot.vertexShader,Q=ot.fragmentShader}else Ke=T.vertexShader,Q=T.fragmentShader,l.update(T),fe=l.getVertexShaderID(T),Ee=l.getFragmentShaderID(T);const _e=t.getRenderTarget(),Fe=t.state.buffers.depth.getReversed(),ze=W.isInstancedMesh===!0,we=W.isBatchedMesh===!0,A=!!T.map,P=!!T.matcap,k=!!ee,w=!!T.aoMap,te=!!T.lightMap,Y=!!T.bumpMap,re=!!T.normalMap,q=!!T.displacementMap,ie=!!T.emissiveMap,H=!!T.metalnessMap,y=!!T.roughnessMap,_=T.anisotropy>0,U=T.clearcoat>0,N=T.dispersion>0,G=T.iridescence>0,X=T.sheen>0,de=T.transmission>0,ue=_&&!!T.anisotropyMap,ge=U&&!!T.clearcoatMap,He=U&&!!T.clearcoatNormalMap,ce=U&&!!T.clearcoatRoughnessMap,ye=G&&!!T.iridescenceMap,ke=G&&!!T.iridescenceThicknessMap,Pe=X&&!!T.sheenColorMap,Se=X&&!!T.sheenRoughnessMap,Je=!!T.specularMap,We=!!T.specularColorMap,dt=!!T.specularIntensityMap,F=de&&!!T.transmissionMap,Me=de&&!!T.thicknessMap,ne=!!T.gradientMap,le=!!T.alphaMap,Ae=T.alphaTest>0,be=!!T.alphaHash,$e=!!T.extensions;let St=Ni;T.toneMapped&&(_e===null||_e.isXRRenderTarget===!0)&&(St=t.toneMapping);const Ft={shaderID:pe,shaderType:T.type,shaderName:T.name,vertexShader:Ke,fragmentShader:Q,defines:T.defines,customVertexShaderID:fe,customFragmentShaderID:Ee,isRawShaderMaterial:T.isRawShaderMaterial===!0,glslVersion:T.glslVersion,precision:m,batching:we,batchingColor:we&&W._colorsTexture!==null,instancing:ze,instancingColor:ze&&W.instanceColor!==null,instancingMorph:ze&&W.morphTexture!==null,supportsVertexTextures:h,outputColorSpace:_e===null?t.outputColorSpace:_e.isXRRenderTarget===!0?_e.texture.colorSpace:cs,alphaToCoverage:!!T.alphaToCoverage,map:A,matcap:P,envMap:k,envMapMode:k&&ee.mapping,envMapCubeUVHeight:V,aoMap:w,lightMap:te,bumpMap:Y,normalMap:re,displacementMap:h&&q,emissiveMap:ie,normalMapObjectSpace:re&&T.normalMapType===QS,normalMapTangentSpace:re&&T.normalMapType===JS,metalnessMap:H,roughnessMap:y,anisotropy:_,anisotropyMap:ue,clearcoat:U,clearcoatMap:ge,clearcoatNormalMap:He,clearcoatRoughnessMap:ce,dispersion:N,iridescence:G,iridescenceMap:ye,iridescenceThicknessMap:ke,sheen:X,sheenColorMap:Pe,sheenRoughnessMap:Se,specularMap:Je,specularColorMap:We,specularIntensityMap:dt,transmission:de,transmissionMap:F,thicknessMap:Me,gradientMap:ne,opaque:T.transparent===!1&&T.blending===Xr&&T.alphaToCoverage===!1,alphaMap:le,alphaTest:Ae,alphaHash:be,combine:T.combine,mapUv:A&&x(T.map.channel),aoMapUv:w&&x(T.aoMap.channel),lightMapUv:te&&x(T.lightMap.channel),bumpMapUv:Y&&x(T.bumpMap.channel),normalMapUv:re&&x(T.normalMap.channel),displacementMapUv:q&&x(T.displacementMap.channel),emissiveMapUv:ie&&x(T.emissiveMap.channel),metalnessMapUv:H&&x(T.metalnessMap.channel),roughnessMapUv:y&&x(T.roughnessMap.channel),anisotropyMapUv:ue&&x(T.anisotropyMap.channel),clearcoatMapUv:ge&&x(T.clearcoatMap.channel),clearcoatNormalMapUv:He&&x(T.clearcoatNormalMap.channel),clearcoatRoughnessMapUv:ce&&x(T.clearcoatRoughnessMap.channel),iridescenceMapUv:ye&&x(T.iridescenceMap.channel),iridescenceThicknessMapUv:ke&&x(T.iridescenceThicknessMap.channel),sheenColorMapUv:Pe&&x(T.sheenColorMap.channel),sheenRoughnessMapUv:Se&&x(T.sheenRoughnessMap.channel),specularMapUv:Je&&x(T.specularMap.channel),specularColorMapUv:We&&x(T.specularColorMap.channel),specularIntensityMapUv:dt&&x(T.specularIntensityMap.channel),transmissionMapUv:F&&x(T.transmissionMap.channel),thicknessMapUv:Me&&x(T.thicknessMap.channel),alphaMapUv:le&&x(T.alphaMap.channel),vertexTangents:!!ae.attributes.tangent&&(re||_),vertexColors:T.vertexColors,vertexAlphas:T.vertexColors===!0&&!!ae.attributes.color&&ae.attributes.color.itemSize===4,pointsUvs:W.isPoints===!0&&!!ae.attributes.uv&&(A||le),fog:!!se,useFog:T.fog===!0,fogExp2:!!se&&se.isFogExp2,flatShading:T.flatShading===!0,sizeAttenuation:T.sizeAttenuation===!0,logarithmicDepthBuffer:f,reverseDepthBuffer:Fe,skinning:W.isSkinnedMesh===!0,morphTargets:ae.morphAttributes.position!==void 0,morphNormals:ae.morphAttributes.normal!==void 0,morphColors:ae.morphAttributes.color!==void 0,morphTargetsCount:Re,morphTextureStride:Be,numDirLights:E.directional.length,numPointLights:E.point.length,numSpotLights:E.spot.length,numSpotLightMaps:E.spotLightMap.length,numRectAreaLights:E.rectArea.length,numHemiLights:E.hemi.length,numDirLightShadows:E.directionalShadowMap.length,numPointLightShadows:E.pointShadowMap.length,numSpotLightShadows:E.spotShadowMap.length,numSpotLightShadowsWithMaps:E.numSpotLightShadowsWithMaps,numLightProbes:E.numLightProbes,numClippingPlanes:o.numPlanes,numClipIntersection:o.numIntersection,dithering:T.dithering,shadowMapEnabled:t.shadowMap.enabled&&L.length>0,shadowMapType:t.shadowMap.type,toneMapping:St,decodeVideoTexture:A&&T.map.isVideoTexture===!0&&et.getTransfer(T.map.colorSpace)===at,decodeVideoTextureEmissive:ie&&T.emissiveMap.isVideoTexture===!0&&et.getTransfer(T.emissiveMap.colorSpace)===at,premultipliedAlpha:T.premultipliedAlpha,doubleSided:T.side===ii,flipSided:T.side===Zt,useDepthPacking:T.depthPacking>=0,depthPacking:T.depthPacking||0,index0AttributeName:T.index0AttributeName,extensionClipCullDistance:$e&&T.extensions.clipCullDistance===!0&&i.has("WEBGL_clip_cull_distance"),extensionMultiDraw:($e&&T.extensions.multiDraw===!0||we)&&i.has("WEBGL_multi_draw"),rendererExtensionParallelShaderCompile:i.has("KHR_parallel_shader_compile"),customProgramCacheKey:T.customProgramCacheKey()};return Ft.vertexUv1s=c.has(1),Ft.vertexUv2s=c.has(2),Ft.vertexUv3s=c.has(3),c.clear(),Ft}function d(T){const E=[];if(T.shaderID?E.push(T.shaderID):(E.push(T.customVertexShaderID),E.push(T.customFragmentShaderID)),T.defines!==void 0)for(const L in T.defines)E.push(L),E.push(T.defines[L]);return T.isRawShaderMaterial===!1&&(b(E,T),S(E,T),E.push(t.outputColorSpace)),E.push(T.customProgramCacheKey),E.join()}function b(T,E){T.push(E.precision),T.push(E.outputColorSpace),T.push(E.envMapMode),T.push(E.envMapCubeUVHeight),T.push(E.mapUv),T.push(E.alphaMapUv),T.push(E.lightMapUv),T.push(E.aoMapUv),T.push(E.bumpMapUv),T.push(E.normalMapUv),T.push(E.displacementMapUv),T.push(E.emissiveMapUv),T.push(E.metalnessMapUv),T.push(E.roughnessMapUv),T.push(E.anisotropyMapUv),T.push(E.clearcoatMapUv),T.push(E.clearcoatNormalMapUv),T.push(E.clearcoatRoughnessMapUv),T.push(E.iridescenceMapUv),T.push(E.iridescenceThicknessMapUv),T.push(E.sheenColorMapUv),T.push(E.sheenRoughnessMapUv),T.push(E.specularMapUv),T.push(E.specularColorMapUv),T.push(E.specularIntensityMapUv),T.push(E.transmissionMapUv),T.push(E.thicknessMapUv),T.push(E.combine),T.push(E.fogExp2),T.push(E.sizeAttenuation),T.push(E.morphTargetsCount),T.push(E.morphAttributeCount),T.push(E.numDirLights),T.push(E.numPointLights),T.push(E.numSpotLights),T.push(E.numSpotLightMaps),T.push(E.numHemiLights),T.push(E.numRectAreaLights),T.push(E.numDirLightShadows),T.push(E.numPointLightShadows),T.push(E.numSpotLightShadows),T.push(E.numSpotLightShadowsWithMaps),T.push(E.numLightProbes),T.push(E.shadowMapType),T.push(E.toneMapping),T.push(E.numClippingPlanes),T.push(E.numClipIntersection),T.push(E.depthPacking)}function S(T,E){a.disableAll(),E.supportsVertexTextures&&a.enable(0),E.instancing&&a.enable(1),E.instancingColor&&a.enable(2),E.instancingMorph&&a.enable(3),E.matcap&&a.enable(4),E.envMap&&a.enable(5),E.normalMapObjectSpace&&a.enable(6),E.normalMapTangentSpace&&a.enable(7),E.clearcoat&&a.enable(8),E.iridescence&&a.enable(9),E.alphaTest&&a.enable(10),E.vertexColors&&a.enable(11),E.vertexAlphas&&a.enable(12),E.vertexUv1s&&a.enable(13),E.vertexUv2s&&a.enable(14),E.vertexUv3s&&a.enable(15),E.vertexTangents&&a.enable(16),E.anisotropy&&a.enable(17),E.alphaHash&&a.enable(18),E.batching&&a.enable(19),E.dispersion&&a.enable(20),E.batchingColor&&a.enable(21),T.push(a.mask),a.disableAll(),E.fog&&a.enable(0),E.useFog&&a.enable(1),E.flatShading&&a.enable(2),E.logarithmicDepthBuffer&&a.enable(3),E.reverseDepthBuffer&&a.enable(4),E.skinning&&a.enable(5),E.morphTargets&&a.enable(6),E.morphNormals&&a.enable(7),E.morphColors&&a.enable(8),E.premultipliedAlpha&&a.enable(9),E.shadowMapEnabled&&a.enable(10),E.doubleSided&&a.enable(11),E.flipSided&&a.enable(12),E.useDepthPacking&&a.enable(13),E.dithering&&a.enable(14),E.transmission&&a.enable(15),E.sheen&&a.enable(16),E.opaque&&a.enable(17),E.pointsUvs&&a.enable(18),E.decodeVideoTexture&&a.enable(19),E.decodeVideoTextureEmissive&&a.enable(20),E.alphaToCoverage&&a.enable(21),T.push(a.mask)}function g(T){const E=v[T.type];let L;if(E){const J=Un[E];L=Cy.clone(J.uniforms)}else L=T.uniforms;return L}function O(T,E){let L;for(let J=0,W=u.length;J<W;J++){const se=u[J];if(se.cacheKey===E){L=se,++L.usedTimes;break}}return L===void 0&&(L=new GT(t,E,T,s),u.push(L)),L}function R(T){if(--T.usedTimes===0){const E=u.indexOf(T);u[E]=u[u.length-1],u.pop(),T.destroy()}}function D(T){l.remove(T)}function I(){l.dispose()}return{getParameters:p,getProgramCacheKey:d,getUniforms:g,acquireProgram:O,releaseProgram:R,releaseShaderCache:D,programs:u,dispose:I}}function jT(){let t=new WeakMap;function e(o){return t.has(o)}function n(o){let a=t.get(o);return a===void 0&&(a={},t.set(o,a)),a}function i(o){t.delete(o)}function r(o,a,l){t.get(o)[a]=l}function s(){t=new WeakMap}return{has:e,get:n,remove:i,update:r,dispose:s}}function YT(t,e){return t.groupOrder!==e.groupOrder?t.groupOrder-e.groupOrder:t.renderOrder!==e.renderOrder?t.renderOrder-e.renderOrder:t.material.id!==e.material.id?t.material.id-e.material.id:t.z!==e.z?t.z-e.z:t.id-e.id}function Kd(t,e){return t.groupOrder!==e.groupOrder?t.groupOrder-e.groupOrder:t.renderOrder!==e.renderOrder?t.renderOrder-e.renderOrder:t.z!==e.z?e.z-t.z:t.id-e.id}function Zd(){const t=[];let e=0;const n=[],i=[],r=[];function s(){e=0,n.length=0,i.length=0,r.length=0}function o(f,h,m,v,x,p){let d=t[e];return d===void 0?(d={id:f.id,object:f,geometry:h,material:m,groupOrder:v,renderOrder:f.renderOrder,z:x,group:p},t[e]=d):(d.id=f.id,d.object=f,d.geometry=h,d.material=m,d.groupOrder=v,d.renderOrder=f.renderOrder,d.z=x,d.group=p),e++,d}function a(f,h,m,v,x,p){const d=o(f,h,m,v,x,p);m.transmission>0?i.push(d):m.transparent===!0?r.push(d):n.push(d)}function l(f,h,m,v,x,p){const d=o(f,h,m,v,x,p);m.transmission>0?i.unshift(d):m.transparent===!0?r.unshift(d):n.unshift(d)}function c(f,h){n.length>1&&n.sort(f||YT),i.length>1&&i.sort(h||Kd),r.length>1&&r.sort(h||Kd)}function u(){for(let f=e,h=t.length;f<h;f++){const m=t[f];if(m.id===null)break;m.id=null,m.object=null,m.geometry=null,m.material=null,m.group=null}}return{opaque:n,transmissive:i,transparent:r,init:s,push:a,unshift:l,finish:u,sort:c}}function KT(){let t=new WeakMap;function e(i,r){const s=t.get(i);let o;return s===void 0?(o=new Zd,t.set(i,[o])):r>=s.length?(o=new Zd,s.push(o)):o=s[r],o}function n(){t=new WeakMap}return{get:e,dispose:n}}function ZT(){const t={};return{get:function(e){if(t[e.id]!==void 0)return t[e.id];let n;switch(e.type){case"DirectionalLight":n={direction:new $,color:new lt};break;case"SpotLight":n={position:new $,direction:new $,color:new lt,distance:0,coneCos:0,penumbraCos:0,decay:0};break;case"PointLight":n={position:new $,color:new lt,distance:0,decay:0};break;case"HemisphereLight":n={direction:new $,skyColor:new lt,groundColor:new lt};break;case"RectAreaLight":n={color:new lt,position:new $,halfWidth:new $,halfHeight:new $};break}return t[e.id]=n,n}}}function JT(){const t={};return{get:function(e){if(t[e.id]!==void 0)return t[e.id];let n;switch(e.type){case"DirectionalLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new ft};break;case"SpotLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new ft};break;case"PointLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new ft,shadowCameraNear:1,shadowCameraFar:1e3};break}return t[e.id]=n,n}}}let QT=0;function eA(t,e){return(e.castShadow?2:0)-(t.castShadow?2:0)+(e.map?1:0)-(t.map?1:0)}function tA(t){const e=new ZT,n=JT(),i={version:0,hash:{directionalLength:-1,pointLength:-1,spotLength:-1,rectAreaLength:-1,hemiLength:-1,numDirectionalShadows:-1,numPointShadows:-1,numSpotShadows:-1,numSpotMaps:-1,numLightProbes:-1},ambient:[0,0,0],probe:[],directional:[],directionalShadow:[],directionalShadowMap:[],directionalShadowMatrix:[],spot:[],spotLightMap:[],spotShadow:[],spotShadowMap:[],spotLightMatrix:[],rectArea:[],rectAreaLTC1:null,rectAreaLTC2:null,point:[],pointShadow:[],pointShadowMap:[],pointShadowMatrix:[],hemi:[],numSpotLightShadowsWithMaps:0,numLightProbes:0};for(let c=0;c<9;c++)i.probe.push(new $);const r=new $,s=new wt,o=new wt;function a(c){let u=0,f=0,h=0;for(let T=0;T<9;T++)i.probe[T].set(0,0,0);let m=0,v=0,x=0,p=0,d=0,b=0,S=0,g=0,O=0,R=0,D=0;c.sort(eA);for(let T=0,E=c.length;T<E;T++){const L=c[T],J=L.color,W=L.intensity,se=L.distance,ae=L.shadow&&L.shadow.map?L.shadow.map.texture:null;if(L.isAmbientLight)u+=J.r*W,f+=J.g*W,h+=J.b*W;else if(L.isLightProbe){for(let Z=0;Z<9;Z++)i.probe[Z].addScaledVector(L.sh.coefficients[Z],W);D++}else if(L.isDirectionalLight){const Z=e.get(L);if(Z.color.copy(L.color).multiplyScalar(L.intensity),L.castShadow){const ee=L.shadow,V=n.get(L);V.shadowIntensity=ee.intensity,V.shadowBias=ee.bias,V.shadowNormalBias=ee.normalBias,V.shadowRadius=ee.radius,V.shadowMapSize=ee.mapSize,i.directionalShadow[m]=V,i.directionalShadowMap[m]=ae,i.directionalShadowMatrix[m]=L.shadow.matrix,b++}i.directional[m]=Z,m++}else if(L.isSpotLight){const Z=e.get(L);Z.position.setFromMatrixPosition(L.matrixWorld),Z.color.copy(J).multiplyScalar(W),Z.distance=se,Z.coneCos=Math.cos(L.angle),Z.penumbraCos=Math.cos(L.angle*(1-L.penumbra)),Z.decay=L.decay,i.spot[x]=Z;const ee=L.shadow;if(L.map&&(i.spotLightMap[O]=L.map,O++,ee.updateMatrices(L),L.castShadow&&R++),i.spotLightMatrix[x]=ee.matrix,L.castShadow){const V=n.get(L);V.shadowIntensity=ee.intensity,V.shadowBias=ee.bias,V.shadowNormalBias=ee.normalBias,V.shadowRadius=ee.radius,V.shadowMapSize=ee.mapSize,i.spotShadow[x]=V,i.spotShadowMap[x]=ae,g++}x++}else if(L.isRectAreaLight){const Z=e.get(L);Z.color.copy(J).multiplyScalar(W),Z.halfWidth.set(L.width*.5,0,0),Z.halfHeight.set(0,L.height*.5,0),i.rectArea[p]=Z,p++}else if(L.isPointLight){const Z=e.get(L);if(Z.color.copy(L.color).multiplyScalar(L.intensity),Z.distance=L.distance,Z.decay=L.decay,L.castShadow){const ee=L.shadow,V=n.get(L);V.shadowIntensity=ee.intensity,V.shadowBias=ee.bias,V.shadowNormalBias=ee.normalBias,V.shadowRadius=ee.radius,V.shadowMapSize=ee.mapSize,V.shadowCameraNear=ee.camera.near,V.shadowCameraFar=ee.camera.far,i.pointShadow[v]=V,i.pointShadowMap[v]=ae,i.pointShadowMatrix[v]=L.shadow.matrix,S++}i.point[v]=Z,v++}else if(L.isHemisphereLight){const Z=e.get(L);Z.skyColor.copy(L.color).multiplyScalar(W),Z.groundColor.copy(L.groundColor).multiplyScalar(W),i.hemi[d]=Z,d++}}p>0&&(t.has("OES_texture_float_linear")===!0?(i.rectAreaLTC1=xe.LTC_FLOAT_1,i.rectAreaLTC2=xe.LTC_FLOAT_2):(i.rectAreaLTC1=xe.LTC_HALF_1,i.rectAreaLTC2=xe.LTC_HALF_2)),i.ambient[0]=u,i.ambient[1]=f,i.ambient[2]=h;const I=i.hash;(I.directionalLength!==m||I.pointLength!==v||I.spotLength!==x||I.rectAreaLength!==p||I.hemiLength!==d||I.numDirectionalShadows!==b||I.numPointShadows!==S||I.numSpotShadows!==g||I.numSpotMaps!==O||I.numLightProbes!==D)&&(i.directional.length=m,i.spot.length=x,i.rectArea.length=p,i.point.length=v,i.hemi.length=d,i.directionalShadow.length=b,i.directionalShadowMap.length=b,i.pointShadow.length=S,i.pointShadowMap.length=S,i.spotShadow.length=g,i.spotShadowMap.length=g,i.directionalShadowMatrix.length=b,i.pointShadowMatrix.length=S,i.spotLightMatrix.length=g+O-R,i.spotLightMap.length=O,i.numSpotLightShadowsWithMaps=R,i.numLightProbes=D,I.directionalLength=m,I.pointLength=v,I.spotLength=x,I.rectAreaLength=p,I.hemiLength=d,I.numDirectionalShadows=b,I.numPointShadows=S,I.numSpotShadows=g,I.numSpotMaps=O,I.numLightProbes=D,i.version=QT++)}function l(c,u){let f=0,h=0,m=0,v=0,x=0;const p=u.matrixWorldInverse;for(let d=0,b=c.length;d<b;d++){const S=c[d];if(S.isDirectionalLight){const g=i.directional[f];g.direction.setFromMatrixPosition(S.matrixWorld),r.setFromMatrixPosition(S.target.matrixWorld),g.direction.sub(r),g.direction.transformDirection(p),f++}else if(S.isSpotLight){const g=i.spot[m];g.position.setFromMatrixPosition(S.matrixWorld),g.position.applyMatrix4(p),g.direction.setFromMatrixPosition(S.matrixWorld),r.setFromMatrixPosition(S.target.matrixWorld),g.direction.sub(r),g.direction.transformDirection(p),m++}else if(S.isRectAreaLight){const g=i.rectArea[v];g.position.setFromMatrixPosition(S.matrixWorld),g.position.applyMatrix4(p),o.identity(),s.copy(S.matrixWorld),s.premultiply(p),o.extractRotation(s),g.halfWidth.set(S.width*.5,0,0),g.halfHeight.set(0,S.height*.5,0),g.halfWidth.applyMatrix4(o),g.halfHeight.applyMatrix4(o),v++}else if(S.isPointLight){const g=i.point[h];g.position.setFromMatrixPosition(S.matrixWorld),g.position.applyMatrix4(p),h++}else if(S.isHemisphereLight){const g=i.hemi[x];g.direction.setFromMatrixPosition(S.matrixWorld),g.direction.transformDirection(p),x++}}}return{setup:a,setupView:l,state:i}}function Jd(t){const e=new tA(t),n=[],i=[];function r(u){c.camera=u,n.length=0,i.length=0}function s(u){n.push(u)}function o(u){i.push(u)}function a(){e.setup(n)}function l(u){e.setupView(n,u)}const c={lightsArray:n,shadowsArray:i,camera:null,lights:e,transmissionRenderTarget:{}};return{init:r,state:c,setupLights:a,setupLightsView:l,pushLight:s,pushShadow:o}}function nA(t){let e=new WeakMap;function n(r,s=0){const o=e.get(r);let a;return o===void 0?(a=new Jd(t),e.set(r,[a])):s>=o.length?(a=new Jd(t),o.push(a)):a=o[s],a}function i(){e=new WeakMap}return{get:n,dispose:i}}class iA extends Ua{static get type(){return"MeshDepthMaterial"}constructor(e){super(),this.isMeshDepthMaterial=!0,this.depthPacking=KS,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.setValues(e)}copy(e){return super.copy(e),this.depthPacking=e.depthPacking,this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this}}class rA extends Ua{static get type(){return"MeshDistanceMaterial"}constructor(e){super(),this.isMeshDistanceMaterial=!0,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.setValues(e)}copy(e){return super.copy(e),this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this}}const sA=`void main() {
	gl_Position = vec4( position, 1.0 );
}`,oA=`uniform sampler2D shadow_pass;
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
}`;function aA(t,e,n){let i=new Nm;const r=new ft,s=new ft,o=new Mt,a=new iA({depthPacking:ZS}),l=new rA,c={},u=n.maxTextureSize,f={[Hi]:Zt,[Zt]:Hi,[ii]:ii},h=new ki({defines:{VSM_SAMPLES:8},uniforms:{shadow_pass:{value:null},resolution:{value:new ft},radius:{value:4}},vertexShader:sA,fragmentShader:oA}),m=h.clone();m.defines.HORIZONTAL_PASS=1;const v=new Gi;v.setAttribute("position",new Bn(new Float32Array([-1,-1,.5,3,-1,.5,-1,3,.5]),3));const x=new Nn(v,h),p=this;this.enabled=!1,this.autoUpdate=!0,this.needsUpdate=!1,this.type=dm;let d=this.type;this.render=function(R,D,I){if(p.enabled===!1||p.autoUpdate===!1&&p.needsUpdate===!1||R.length===0)return;const T=t.getRenderTarget(),E=t.getActiveCubeFace(),L=t.getActiveMipmapLevel(),J=t.state;J.setBlending(Oi),J.buffers.color.setClear(1,1,1,1),J.buffers.depth.setTest(!0),J.setScissorTest(!1);const W=d!==Jn&&this.type===Jn,se=d===Jn&&this.type!==Jn;for(let ae=0,Z=R.length;ae<Z;ae++){const ee=R[ae],V=ee.shadow;if(V===void 0){console.warn("THREE.WebGLShadowMap:",ee,"has no shadow.");continue}if(V.autoUpdate===!1&&V.needsUpdate===!1)continue;r.copy(V.mapSize);const pe=V.getFrameExtents();if(r.multiply(pe),s.copy(V.mapSize),(r.x>u||r.y>u)&&(r.x>u&&(s.x=Math.floor(u/pe.x),r.x=s.x*pe.x,V.mapSize.x=s.x),r.y>u&&(s.y=Math.floor(u/pe.y),r.y=s.y*pe.y,V.mapSize.y=s.y)),V.map===null||W===!0||se===!0){const Re=this.type!==Jn?{minFilter:bn,magFilter:bn}:{};V.map!==null&&V.map.dispose(),V.map=new xr(r.x,r.y,Re),V.map.texture.name=ee.name+".shadowMap",V.camera.updateProjectionMatrix()}t.setRenderTarget(V.map),t.clear();const ve=V.getViewportCount();for(let Re=0;Re<ve;Re++){const Be=V.getViewport(Re);o.set(s.x*Be.x,s.y*Be.y,s.x*Be.z,s.y*Be.w),J.viewport(o),V.updateMatrices(ee,Re),i=V.getFrustum(),g(D,I,V.camera,ee,this.type)}V.isPointLightShadow!==!0&&this.type===Jn&&b(V,I),V.needsUpdate=!1}d=this.type,p.needsUpdate=!1,t.setRenderTarget(T,E,L)};function b(R,D){const I=e.update(x);h.defines.VSM_SAMPLES!==R.blurSamples&&(h.defines.VSM_SAMPLES=R.blurSamples,m.defines.VSM_SAMPLES=R.blurSamples,h.needsUpdate=!0,m.needsUpdate=!0),R.mapPass===null&&(R.mapPass=new xr(r.x,r.y)),h.uniforms.shadow_pass.value=R.map.texture,h.uniforms.resolution.value=R.mapSize,h.uniforms.radius.value=R.radius,t.setRenderTarget(R.mapPass),t.clear(),t.renderBufferDirect(D,null,I,h,x,null),m.uniforms.shadow_pass.value=R.mapPass.texture,m.uniforms.resolution.value=R.mapSize,m.uniforms.radius.value=R.radius,t.setRenderTarget(R.map),t.clear(),t.renderBufferDirect(D,null,I,m,x,null)}function S(R,D,I,T){let E=null;const L=I.isPointLight===!0?R.customDistanceMaterial:R.customDepthMaterial;if(L!==void 0)E=L;else if(E=I.isPointLight===!0?l:a,t.localClippingEnabled&&D.clipShadows===!0&&Array.isArray(D.clippingPlanes)&&D.clippingPlanes.length!==0||D.displacementMap&&D.displacementScale!==0||D.alphaMap&&D.alphaTest>0||D.map&&D.alphaTest>0){const J=E.uuid,W=D.uuid;let se=c[J];se===void 0&&(se={},c[J]=se);let ae=se[W];ae===void 0&&(ae=E.clone(),se[W]=ae,D.addEventListener("dispose",O)),E=ae}if(E.visible=D.visible,E.wireframe=D.wireframe,T===Jn?E.side=D.shadowSide!==null?D.shadowSide:D.side:E.side=D.shadowSide!==null?D.shadowSide:f[D.side],E.alphaMap=D.alphaMap,E.alphaTest=D.alphaTest,E.map=D.map,E.clipShadows=D.clipShadows,E.clippingPlanes=D.clippingPlanes,E.clipIntersection=D.clipIntersection,E.displacementMap=D.displacementMap,E.displacementScale=D.displacementScale,E.displacementBias=D.displacementBias,E.wireframeLinewidth=D.wireframeLinewidth,E.linewidth=D.linewidth,I.isPointLight===!0&&E.isMeshDistanceMaterial===!0){const J=t.properties.get(E);J.light=I}return E}function g(R,D,I,T,E){if(R.visible===!1)return;if(R.layers.test(D.layers)&&(R.isMesh||R.isLine||R.isPoints)&&(R.castShadow||R.receiveShadow&&E===Jn)&&(!R.frustumCulled||i.intersectsObject(R))){R.modelViewMatrix.multiplyMatrices(I.matrixWorldInverse,R.matrixWorld);const W=e.update(R),se=R.material;if(Array.isArray(se)){const ae=W.groups;for(let Z=0,ee=ae.length;Z<ee;Z++){const V=ae[Z],pe=se[V.materialIndex];if(pe&&pe.visible){const ve=S(R,pe,T,E);R.onBeforeShadow(t,R,D,I,W,ve,V),t.renderBufferDirect(I,null,W,ve,R,V),R.onAfterShadow(t,R,D,I,W,ve,V)}}}else if(se.visible){const ae=S(R,se,T,E);R.onBeforeShadow(t,R,D,I,W,ae,null),t.renderBufferDirect(I,null,W,ae,R,null),R.onAfterShadow(t,R,D,I,W,ae,null)}}const J=R.children;for(let W=0,se=J.length;W<se;W++)g(J[W],D,I,T,E)}function O(R){R.target.removeEventListener("dispose",O);for(const I in c){const T=c[I],E=R.target.uuid;E in T&&(T[E].dispose(),delete T[E])}}}const lA={[oc]:ac,[lc]:fc,[cc]:dc,[Zr]:uc,[ac]:oc,[fc]:lc,[dc]:cc,[uc]:Zr};function cA(t,e){function n(){let F=!1;const Me=new Mt;let ne=null;const le=new Mt(0,0,0,0);return{setMask:function(Ae){ne!==Ae&&!F&&(t.colorMask(Ae,Ae,Ae,Ae),ne=Ae)},setLocked:function(Ae){F=Ae},setClear:function(Ae,be,$e,St,Ft){Ft===!0&&(Ae*=St,be*=St,$e*=St),Me.set(Ae,be,$e,St),le.equals(Me)===!1&&(t.clearColor(Ae,be,$e,St),le.copy(Me))},reset:function(){F=!1,ne=null,le.set(-1,0,0,0)}}}function i(){let F=!1,Me=!1,ne=null,le=null,Ae=null;return{setReversed:function(be){if(Me!==be){const $e=e.get("EXT_clip_control");Me?$e.clipControlEXT($e.LOWER_LEFT_EXT,$e.ZERO_TO_ONE_EXT):$e.clipControlEXT($e.LOWER_LEFT_EXT,$e.NEGATIVE_ONE_TO_ONE_EXT);const St=Ae;Ae=null,this.setClear(St)}Me=be},getReversed:function(){return Me},setTest:function(be){be?_e(t.DEPTH_TEST):Fe(t.DEPTH_TEST)},setMask:function(be){ne!==be&&!F&&(t.depthMask(be),ne=be)},setFunc:function(be){if(Me&&(be=lA[be]),le!==be){switch(be){case oc:t.depthFunc(t.NEVER);break;case ac:t.depthFunc(t.ALWAYS);break;case lc:t.depthFunc(t.LESS);break;case Zr:t.depthFunc(t.LEQUAL);break;case cc:t.depthFunc(t.EQUAL);break;case uc:t.depthFunc(t.GEQUAL);break;case fc:t.depthFunc(t.GREATER);break;case dc:t.depthFunc(t.NOTEQUAL);break;default:t.depthFunc(t.LEQUAL)}le=be}},setLocked:function(be){F=be},setClear:function(be){Ae!==be&&(Me&&(be=1-be),t.clearDepth(be),Ae=be)},reset:function(){F=!1,ne=null,le=null,Ae=null,Me=!1}}}function r(){let F=!1,Me=null,ne=null,le=null,Ae=null,be=null,$e=null,St=null,Ft=null;return{setTest:function(ot){F||(ot?_e(t.STENCIL_TEST):Fe(t.STENCIL_TEST))},setMask:function(ot){Me!==ot&&!F&&(t.stencilMask(ot),Me=ot)},setFunc:function(ot,pn,Wn){(ne!==ot||le!==pn||Ae!==Wn)&&(t.stencilFunc(ot,pn,Wn),ne=ot,le=pn,Ae=Wn)},setOp:function(ot,pn,Wn){(be!==ot||$e!==pn||St!==Wn)&&(t.stencilOp(ot,pn,Wn),be=ot,$e=pn,St=Wn)},setLocked:function(ot){F=ot},setClear:function(ot){Ft!==ot&&(t.clearStencil(ot),Ft=ot)},reset:function(){F=!1,Me=null,ne=null,le=null,Ae=null,be=null,$e=null,St=null,Ft=null}}}const s=new n,o=new i,a=new r,l=new WeakMap,c=new WeakMap;let u={},f={},h=new WeakMap,m=[],v=null,x=!1,p=null,d=null,b=null,S=null,g=null,O=null,R=null,D=new lt(0,0,0),I=0,T=!1,E=null,L=null,J=null,W=null,se=null;const ae=t.getParameter(t.MAX_COMBINED_TEXTURE_IMAGE_UNITS);let Z=!1,ee=0;const V=t.getParameter(t.VERSION);V.indexOf("WebGL")!==-1?(ee=parseFloat(/^WebGL (\d)/.exec(V)[1]),Z=ee>=1):V.indexOf("OpenGL ES")!==-1&&(ee=parseFloat(/^OpenGL ES (\d)/.exec(V)[1]),Z=ee>=2);let pe=null,ve={};const Re=t.getParameter(t.SCISSOR_BOX),Be=t.getParameter(t.VIEWPORT),Ke=new Mt().fromArray(Re),Q=new Mt().fromArray(Be);function fe(F,Me,ne,le){const Ae=new Uint8Array(4),be=t.createTexture();t.bindTexture(F,be),t.texParameteri(F,t.TEXTURE_MIN_FILTER,t.NEAREST),t.texParameteri(F,t.TEXTURE_MAG_FILTER,t.NEAREST);for(let $e=0;$e<ne;$e++)F===t.TEXTURE_3D||F===t.TEXTURE_2D_ARRAY?t.texImage3D(Me,0,t.RGBA,1,1,le,0,t.RGBA,t.UNSIGNED_BYTE,Ae):t.texImage2D(Me+$e,0,t.RGBA,1,1,0,t.RGBA,t.UNSIGNED_BYTE,Ae);return be}const Ee={};Ee[t.TEXTURE_2D]=fe(t.TEXTURE_2D,t.TEXTURE_2D,1),Ee[t.TEXTURE_CUBE_MAP]=fe(t.TEXTURE_CUBE_MAP,t.TEXTURE_CUBE_MAP_POSITIVE_X,6),Ee[t.TEXTURE_2D_ARRAY]=fe(t.TEXTURE_2D_ARRAY,t.TEXTURE_2D_ARRAY,1,1),Ee[t.TEXTURE_3D]=fe(t.TEXTURE_3D,t.TEXTURE_3D,1,1),s.setClear(0,0,0,1),o.setClear(1),a.setClear(0),_e(t.DEPTH_TEST),o.setFunc(Zr),Y(!1),re(nd),_e(t.CULL_FACE),w(Oi);function _e(F){u[F]!==!0&&(t.enable(F),u[F]=!0)}function Fe(F){u[F]!==!1&&(t.disable(F),u[F]=!1)}function ze(F,Me){return f[F]!==Me?(t.bindFramebuffer(F,Me),f[F]=Me,F===t.DRAW_FRAMEBUFFER&&(f[t.FRAMEBUFFER]=Me),F===t.FRAMEBUFFER&&(f[t.DRAW_FRAMEBUFFER]=Me),!0):!1}function we(F,Me){let ne=m,le=!1;if(F){ne=h.get(Me),ne===void 0&&(ne=[],h.set(Me,ne));const Ae=F.textures;if(ne.length!==Ae.length||ne[0]!==t.COLOR_ATTACHMENT0){for(let be=0,$e=Ae.length;be<$e;be++)ne[be]=t.COLOR_ATTACHMENT0+be;ne.length=Ae.length,le=!0}}else ne[0]!==t.BACK&&(ne[0]=t.BACK,le=!0);le&&t.drawBuffers(ne)}function A(F){return v!==F?(t.useProgram(F),v=F,!0):!1}const P={[ir]:t.FUNC_ADD,[ES]:t.FUNC_SUBTRACT,[bS]:t.FUNC_REVERSE_SUBTRACT};P[TS]=t.MIN,P[AS]=t.MAX;const k={[wS]:t.ZERO,[RS]:t.ONE,[CS]:t.SRC_COLOR,[rc]:t.SRC_ALPHA,[OS]:t.SRC_ALPHA_SATURATE,[US]:t.DST_COLOR,[DS]:t.DST_ALPHA,[PS]:t.ONE_MINUS_SRC_COLOR,[sc]:t.ONE_MINUS_SRC_ALPHA,[IS]:t.ONE_MINUS_DST_COLOR,[LS]:t.ONE_MINUS_DST_ALPHA,[NS]:t.CONSTANT_COLOR,[FS]:t.ONE_MINUS_CONSTANT_COLOR,[BS]:t.CONSTANT_ALPHA,[zS]:t.ONE_MINUS_CONSTANT_ALPHA};function w(F,Me,ne,le,Ae,be,$e,St,Ft,ot){if(F===Oi){x===!0&&(Fe(t.BLEND),x=!1);return}if(x===!1&&(_e(t.BLEND),x=!0),F!==MS){if(F!==p||ot!==T){if((d!==ir||g!==ir)&&(t.blendEquation(t.FUNC_ADD),d=ir,g=ir),ot)switch(F){case Xr:t.blendFuncSeparate(t.ONE,t.ONE_MINUS_SRC_ALPHA,t.ONE,t.ONE_MINUS_SRC_ALPHA);break;case id:t.blendFunc(t.ONE,t.ONE);break;case rd:t.blendFuncSeparate(t.ZERO,t.ONE_MINUS_SRC_COLOR,t.ZERO,t.ONE);break;case sd:t.blendFuncSeparate(t.ZERO,t.SRC_COLOR,t.ZERO,t.SRC_ALPHA);break;default:console.error("THREE.WebGLState: Invalid blending: ",F);break}else switch(F){case Xr:t.blendFuncSeparate(t.SRC_ALPHA,t.ONE_MINUS_SRC_ALPHA,t.ONE,t.ONE_MINUS_SRC_ALPHA);break;case id:t.blendFunc(t.SRC_ALPHA,t.ONE);break;case rd:t.blendFuncSeparate(t.ZERO,t.ONE_MINUS_SRC_COLOR,t.ZERO,t.ONE);break;case sd:t.blendFunc(t.ZERO,t.SRC_COLOR);break;default:console.error("THREE.WebGLState: Invalid blending: ",F);break}b=null,S=null,O=null,R=null,D.set(0,0,0),I=0,p=F,T=ot}return}Ae=Ae||Me,be=be||ne,$e=$e||le,(Me!==d||Ae!==g)&&(t.blendEquationSeparate(P[Me],P[Ae]),d=Me,g=Ae),(ne!==b||le!==S||be!==O||$e!==R)&&(t.blendFuncSeparate(k[ne],k[le],k[be],k[$e]),b=ne,S=le,O=be,R=$e),(St.equals(D)===!1||Ft!==I)&&(t.blendColor(St.r,St.g,St.b,Ft),D.copy(St),I=Ft),p=F,T=!1}function te(F,Me){F.side===ii?Fe(t.CULL_FACE):_e(t.CULL_FACE);let ne=F.side===Zt;Me&&(ne=!ne),Y(ne),F.blending===Xr&&F.transparent===!1?w(Oi):w(F.blending,F.blendEquation,F.blendSrc,F.blendDst,F.blendEquationAlpha,F.blendSrcAlpha,F.blendDstAlpha,F.blendColor,F.blendAlpha,F.premultipliedAlpha),o.setFunc(F.depthFunc),o.setTest(F.depthTest),o.setMask(F.depthWrite),s.setMask(F.colorWrite);const le=F.stencilWrite;a.setTest(le),le&&(a.setMask(F.stencilWriteMask),a.setFunc(F.stencilFunc,F.stencilRef,F.stencilFuncMask),a.setOp(F.stencilFail,F.stencilZFail,F.stencilZPass)),ie(F.polygonOffset,F.polygonOffsetFactor,F.polygonOffsetUnits),F.alphaToCoverage===!0?_e(t.SAMPLE_ALPHA_TO_COVERAGE):Fe(t.SAMPLE_ALPHA_TO_COVERAGE)}function Y(F){E!==F&&(F?t.frontFace(t.CW):t.frontFace(t.CCW),E=F)}function re(F){F!==xS?(_e(t.CULL_FACE),F!==L&&(F===nd?t.cullFace(t.BACK):F===SS?t.cullFace(t.FRONT):t.cullFace(t.FRONT_AND_BACK))):Fe(t.CULL_FACE),L=F}function q(F){F!==J&&(Z&&t.lineWidth(F),J=F)}function ie(F,Me,ne){F?(_e(t.POLYGON_OFFSET_FILL),(W!==Me||se!==ne)&&(t.polygonOffset(Me,ne),W=Me,se=ne)):Fe(t.POLYGON_OFFSET_FILL)}function H(F){F?_e(t.SCISSOR_TEST):Fe(t.SCISSOR_TEST)}function y(F){F===void 0&&(F=t.TEXTURE0+ae-1),pe!==F&&(t.activeTexture(F),pe=F)}function _(F,Me,ne){ne===void 0&&(pe===null?ne=t.TEXTURE0+ae-1:ne=pe);let le=ve[ne];le===void 0&&(le={type:void 0,texture:void 0},ve[ne]=le),(le.type!==F||le.texture!==Me)&&(pe!==ne&&(t.activeTexture(ne),pe=ne),t.bindTexture(F,Me||Ee[F]),le.type=F,le.texture=Me)}function U(){const F=ve[pe];F!==void 0&&F.type!==void 0&&(t.bindTexture(F.type,null),F.type=void 0,F.texture=void 0)}function N(){try{t.compressedTexImage2D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function G(){try{t.compressedTexImage3D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function X(){try{t.texSubImage2D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function de(){try{t.texSubImage3D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function ue(){try{t.compressedTexSubImage2D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function ge(){try{t.compressedTexSubImage3D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function He(){try{t.texStorage2D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function ce(){try{t.texStorage3D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function ye(){try{t.texImage2D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function ke(){try{t.texImage3D.apply(t,arguments)}catch(F){console.error("THREE.WebGLState:",F)}}function Pe(F){Ke.equals(F)===!1&&(t.scissor(F.x,F.y,F.z,F.w),Ke.copy(F))}function Se(F){Q.equals(F)===!1&&(t.viewport(F.x,F.y,F.z,F.w),Q.copy(F))}function Je(F,Me){let ne=c.get(Me);ne===void 0&&(ne=new WeakMap,c.set(Me,ne));let le=ne.get(F);le===void 0&&(le=t.getUniformBlockIndex(Me,F.name),ne.set(F,le))}function We(F,Me){const le=c.get(Me).get(F);l.get(Me)!==le&&(t.uniformBlockBinding(Me,le,F.__bindingPointIndex),l.set(Me,le))}function dt(){t.disable(t.BLEND),t.disable(t.CULL_FACE),t.disable(t.DEPTH_TEST),t.disable(t.POLYGON_OFFSET_FILL),t.disable(t.SCISSOR_TEST),t.disable(t.STENCIL_TEST),t.disable(t.SAMPLE_ALPHA_TO_COVERAGE),t.blendEquation(t.FUNC_ADD),t.blendFunc(t.ONE,t.ZERO),t.blendFuncSeparate(t.ONE,t.ZERO,t.ONE,t.ZERO),t.blendColor(0,0,0,0),t.colorMask(!0,!0,!0,!0),t.clearColor(0,0,0,0),t.depthMask(!0),t.depthFunc(t.LESS),o.setReversed(!1),t.clearDepth(1),t.stencilMask(4294967295),t.stencilFunc(t.ALWAYS,0,4294967295),t.stencilOp(t.KEEP,t.KEEP,t.KEEP),t.clearStencil(0),t.cullFace(t.BACK),t.frontFace(t.CCW),t.polygonOffset(0,0),t.activeTexture(t.TEXTURE0),t.bindFramebuffer(t.FRAMEBUFFER,null),t.bindFramebuffer(t.DRAW_FRAMEBUFFER,null),t.bindFramebuffer(t.READ_FRAMEBUFFER,null),t.useProgram(null),t.lineWidth(1),t.scissor(0,0,t.canvas.width,t.canvas.height),t.viewport(0,0,t.canvas.width,t.canvas.height),u={},pe=null,ve={},f={},h=new WeakMap,m=[],v=null,x=!1,p=null,d=null,b=null,S=null,g=null,O=null,R=null,D=new lt(0,0,0),I=0,T=!1,E=null,L=null,J=null,W=null,se=null,Ke.set(0,0,t.canvas.width,t.canvas.height),Q.set(0,0,t.canvas.width,t.canvas.height),s.reset(),o.reset(),a.reset()}return{buffers:{color:s,depth:o,stencil:a},enable:_e,disable:Fe,bindFramebuffer:ze,drawBuffers:we,useProgram:A,setBlending:w,setMaterial:te,setFlipSided:Y,setCullFace:re,setLineWidth:q,setPolygonOffset:ie,setScissorTest:H,activeTexture:y,bindTexture:_,unbindTexture:U,compressedTexImage2D:N,compressedTexImage3D:G,texImage2D:ye,texImage3D:ke,updateUBOMapping:Je,uniformBlockBinding:We,texStorage2D:He,texStorage3D:ce,texSubImage2D:X,texSubImage3D:de,compressedTexSubImage2D:ue,compressedTexSubImage3D:ge,scissor:Pe,viewport:Se,reset:dt}}function Qd(t,e,n,i){const r=uA(i);switch(n){case vm:return t*e;case Sm:return t*e;case ym:return t*e*2;case Mm:return t*e/r.components*r.byteLength;case Eu:return t*e/r.components*r.byteLength;case Em:return t*e*2/r.components*r.byteLength;case bu:return t*e*2/r.components*r.byteLength;case xm:return t*e*3/r.components*r.byteLength;case yn:return t*e*4/r.components*r.byteLength;case Tu:return t*e*4/r.components*r.byteLength;case Zo:case Jo:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*8;case Qo:case ea:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case vc:case Sc:return Math.max(t,16)*Math.max(e,8)/4;case _c:case xc:return Math.max(t,8)*Math.max(e,8)/2;case yc:case Mc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*8;case Ec:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case bc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case Tc:return Math.floor((t+4)/5)*Math.floor((e+3)/4)*16;case Ac:return Math.floor((t+4)/5)*Math.floor((e+4)/5)*16;case wc:return Math.floor((t+5)/6)*Math.floor((e+4)/5)*16;case Rc:return Math.floor((t+5)/6)*Math.floor((e+5)/6)*16;case Cc:return Math.floor((t+7)/8)*Math.floor((e+4)/5)*16;case Pc:return Math.floor((t+7)/8)*Math.floor((e+5)/6)*16;case Dc:return Math.floor((t+7)/8)*Math.floor((e+7)/8)*16;case Lc:return Math.floor((t+9)/10)*Math.floor((e+4)/5)*16;case Uc:return Math.floor((t+9)/10)*Math.floor((e+5)/6)*16;case Ic:return Math.floor((t+9)/10)*Math.floor((e+7)/8)*16;case Oc:return Math.floor((t+9)/10)*Math.floor((e+9)/10)*16;case Nc:return Math.floor((t+11)/12)*Math.floor((e+9)/10)*16;case Fc:return Math.floor((t+11)/12)*Math.floor((e+11)/12)*16;case ta:case Bc:case zc:return Math.ceil(t/4)*Math.ceil(e/4)*16;case bm:case Hc:return Math.ceil(t/4)*Math.ceil(e/4)*8;case kc:case Vc:return Math.ceil(t/4)*Math.ceil(e/4)*16}throw new Error(`Unable to determine texture byte length for ${n} format.`)}function uA(t){switch(t){case pi:case mm:return{byteLength:1,components:1};case Ys:case gm:case so:return{byteLength:2,components:1};case yu:case Mu:return{byteLength:2,components:4};case vr:case Su:case si:return{byteLength:4,components:1};case _m:return{byteLength:4,components:3}}throw new Error(`Unknown texture type ${t}.`)}function fA(t,e,n,i,r,s,o){const a=e.has("WEBGL_multisampled_render_to_texture")?e.get("WEBGL_multisampled_render_to_texture"):null,l=typeof navigator>"u"?!1:/OculusBrowser/g.test(navigator.userAgent),c=new ft,u=new WeakMap;let f;const h=new WeakMap;let m=!1;try{m=typeof OffscreenCanvas<"u"&&new OffscreenCanvas(1,1).getContext("2d")!==null}catch{}function v(y,_){return m?new OffscreenCanvas(y,_):ma("canvas")}function x(y,_,U){let N=1;const G=H(y);if((G.width>U||G.height>U)&&(N=U/Math.max(G.width,G.height)),N<1)if(typeof HTMLImageElement<"u"&&y instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&y instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&y instanceof ImageBitmap||typeof VideoFrame<"u"&&y instanceof VideoFrame){const X=Math.floor(N*G.width),de=Math.floor(N*G.height);f===void 0&&(f=v(X,de));const ue=_?v(X,de):f;return ue.width=X,ue.height=de,ue.getContext("2d").drawImage(y,0,0,X,de),console.warn("THREE.WebGLRenderer: Texture has been resized from ("+G.width+"x"+G.height+") to ("+X+"x"+de+")."),ue}else return"data"in y&&console.warn("THREE.WebGLRenderer: Image in DataTexture is too big ("+G.width+"x"+G.height+")."),y;return y}function p(y){return y.generateMipmaps}function d(y){t.generateMipmap(y)}function b(y){return y.isWebGLCubeRenderTarget?t.TEXTURE_CUBE_MAP:y.isWebGL3DRenderTarget?t.TEXTURE_3D:y.isWebGLArrayRenderTarget||y.isCompressedArrayTexture?t.TEXTURE_2D_ARRAY:t.TEXTURE_2D}function S(y,_,U,N,G=!1){if(y!==null){if(t[y]!==void 0)return t[y];console.warn("THREE.WebGLRenderer: Attempt to use non-existing WebGL internal format '"+y+"'")}let X=_;if(_===t.RED&&(U===t.FLOAT&&(X=t.R32F),U===t.HALF_FLOAT&&(X=t.R16F),U===t.UNSIGNED_BYTE&&(X=t.R8)),_===t.RED_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.R8UI),U===t.UNSIGNED_SHORT&&(X=t.R16UI),U===t.UNSIGNED_INT&&(X=t.R32UI),U===t.BYTE&&(X=t.R8I),U===t.SHORT&&(X=t.R16I),U===t.INT&&(X=t.R32I)),_===t.RG&&(U===t.FLOAT&&(X=t.RG32F),U===t.HALF_FLOAT&&(X=t.RG16F),U===t.UNSIGNED_BYTE&&(X=t.RG8)),_===t.RG_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RG8UI),U===t.UNSIGNED_SHORT&&(X=t.RG16UI),U===t.UNSIGNED_INT&&(X=t.RG32UI),U===t.BYTE&&(X=t.RG8I),U===t.SHORT&&(X=t.RG16I),U===t.INT&&(X=t.RG32I)),_===t.RGB_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RGB8UI),U===t.UNSIGNED_SHORT&&(X=t.RGB16UI),U===t.UNSIGNED_INT&&(X=t.RGB32UI),U===t.BYTE&&(X=t.RGB8I),U===t.SHORT&&(X=t.RGB16I),U===t.INT&&(X=t.RGB32I)),_===t.RGBA_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RGBA8UI),U===t.UNSIGNED_SHORT&&(X=t.RGBA16UI),U===t.UNSIGNED_INT&&(X=t.RGBA32UI),U===t.BYTE&&(X=t.RGBA8I),U===t.SHORT&&(X=t.RGBA16I),U===t.INT&&(X=t.RGBA32I)),_===t.RGB&&U===t.UNSIGNED_INT_5_9_9_9_REV&&(X=t.RGB9_E5),_===t.RGBA){const de=G?La:et.getTransfer(N);U===t.FLOAT&&(X=t.RGBA32F),U===t.HALF_FLOAT&&(X=t.RGBA16F),U===t.UNSIGNED_BYTE&&(X=de===at?t.SRGB8_ALPHA8:t.RGBA8),U===t.UNSIGNED_SHORT_4_4_4_4&&(X=t.RGBA4),U===t.UNSIGNED_SHORT_5_5_5_1&&(X=t.RGB5_A1)}return(X===t.R16F||X===t.R32F||X===t.RG16F||X===t.RG32F||X===t.RGBA16F||X===t.RGBA32F)&&e.get("EXT_color_buffer_float"),X}function g(y,_){let U;return y?_===null||_===vr||_===es?U=t.DEPTH24_STENCIL8:_===si?U=t.DEPTH32F_STENCIL8:_===Ys&&(U=t.DEPTH24_STENCIL8,console.warn("DepthTexture: 16 bit depth attachment is not supported with stencil. Using 24-bit attachment.")):_===null||_===vr||_===es?U=t.DEPTH_COMPONENT24:_===si?U=t.DEPTH_COMPONENT32F:_===Ys&&(U=t.DEPTH_COMPONENT16),U}function O(y,_){return p(y)===!0||y.isFramebufferTexture&&y.minFilter!==bn&&y.minFilter!==On?Math.log2(Math.max(_.width,_.height))+1:y.mipmaps!==void 0&&y.mipmaps.length>0?y.mipmaps.length:y.isCompressedTexture&&Array.isArray(y.image)?_.mipmaps.length:1}function R(y){const _=y.target;_.removeEventListener("dispose",R),I(_),_.isVideoTexture&&u.delete(_)}function D(y){const _=y.target;_.removeEventListener("dispose",D),E(_)}function I(y){const _=i.get(y);if(_.__webglInit===void 0)return;const U=y.source,N=h.get(U);if(N){const G=N[_.__cacheKey];G.usedTimes--,G.usedTimes===0&&T(y),Object.keys(N).length===0&&h.delete(U)}i.remove(y)}function T(y){const _=i.get(y);t.deleteTexture(_.__webglTexture);const U=y.source,N=h.get(U);delete N[_.__cacheKey],o.memory.textures--}function E(y){const _=i.get(y);if(y.depthTexture&&(y.depthTexture.dispose(),i.remove(y.depthTexture)),y.isWebGLCubeRenderTarget)for(let N=0;N<6;N++){if(Array.isArray(_.__webglFramebuffer[N]))for(let G=0;G<_.__webglFramebuffer[N].length;G++)t.deleteFramebuffer(_.__webglFramebuffer[N][G]);else t.deleteFramebuffer(_.__webglFramebuffer[N]);_.__webglDepthbuffer&&t.deleteRenderbuffer(_.__webglDepthbuffer[N])}else{if(Array.isArray(_.__webglFramebuffer))for(let N=0;N<_.__webglFramebuffer.length;N++)t.deleteFramebuffer(_.__webglFramebuffer[N]);else t.deleteFramebuffer(_.__webglFramebuffer);if(_.__webglDepthbuffer&&t.deleteRenderbuffer(_.__webglDepthbuffer),_.__webglMultisampledFramebuffer&&t.deleteFramebuffer(_.__webglMultisampledFramebuffer),_.__webglColorRenderbuffer)for(let N=0;N<_.__webglColorRenderbuffer.length;N++)_.__webglColorRenderbuffer[N]&&t.deleteRenderbuffer(_.__webglColorRenderbuffer[N]);_.__webglDepthRenderbuffer&&t.deleteRenderbuffer(_.__webglDepthRenderbuffer)}const U=y.textures;for(let N=0,G=U.length;N<G;N++){const X=i.get(U[N]);X.__webglTexture&&(t.deleteTexture(X.__webglTexture),o.memory.textures--),i.remove(U[N])}i.remove(y)}let L=0;function J(){L=0}function W(){const y=L;return y>=r.maxTextures&&console.warn("THREE.WebGLTextures: Trying to use "+y+" texture units while this GPU supports only "+r.maxTextures),L+=1,y}function se(y){const _=[];return _.push(y.wrapS),_.push(y.wrapT),_.push(y.wrapR||0),_.push(y.magFilter),_.push(y.minFilter),_.push(y.anisotropy),_.push(y.internalFormat),_.push(y.format),_.push(y.type),_.push(y.generateMipmaps),_.push(y.premultiplyAlpha),_.push(y.flipY),_.push(y.unpackAlignment),_.push(y.colorSpace),_.join()}function ae(y,_){const U=i.get(y);if(y.isVideoTexture&&q(y),y.isRenderTargetTexture===!1&&y.version>0&&U.__version!==y.version){const N=y.image;if(N===null)console.warn("THREE.WebGLRenderer: Texture marked for update but no image data found.");else if(N.complete===!1)console.warn("THREE.WebGLRenderer: Texture marked for update but image is incomplete");else{Q(U,y,_);return}}n.bindTexture(t.TEXTURE_2D,U.__webglTexture,t.TEXTURE0+_)}function Z(y,_){const U=i.get(y);if(y.version>0&&U.__version!==y.version){Q(U,y,_);return}n.bindTexture(t.TEXTURE_2D_ARRAY,U.__webglTexture,t.TEXTURE0+_)}function ee(y,_){const U=i.get(y);if(y.version>0&&U.__version!==y.version){Q(U,y,_);return}n.bindTexture(t.TEXTURE_3D,U.__webglTexture,t.TEXTURE0+_)}function V(y,_){const U=i.get(y);if(y.version>0&&U.__version!==y.version){fe(U,y,_);return}n.bindTexture(t.TEXTURE_CUBE_MAP,U.__webglTexture,t.TEXTURE0+_)}const pe={[mc]:t.REPEAT,[lr]:t.CLAMP_TO_EDGE,[gc]:t.MIRRORED_REPEAT},ve={[bn]:t.NEAREST,[YS]:t.NEAREST_MIPMAP_NEAREST,[xo]:t.NEAREST_MIPMAP_LINEAR,[On]:t.LINEAR,[ll]:t.LINEAR_MIPMAP_NEAREST,[cr]:t.LINEAR_MIPMAP_LINEAR},Re={[ey]:t.NEVER,[oy]:t.ALWAYS,[ty]:t.LESS,[Tm]:t.LEQUAL,[ny]:t.EQUAL,[sy]:t.GEQUAL,[iy]:t.GREATER,[ry]:t.NOTEQUAL};function Be(y,_){if(_.type===si&&e.has("OES_texture_float_linear")===!1&&(_.magFilter===On||_.magFilter===ll||_.magFilter===xo||_.magFilter===cr||_.minFilter===On||_.minFilter===ll||_.minFilter===xo||_.minFilter===cr)&&console.warn("THREE.WebGLRenderer: Unable to use linear filtering with floating point textures. OES_texture_float_linear not supported on this device."),t.texParameteri(y,t.TEXTURE_WRAP_S,pe[_.wrapS]),t.texParameteri(y,t.TEXTURE_WRAP_T,pe[_.wrapT]),(y===t.TEXTURE_3D||y===t.TEXTURE_2D_ARRAY)&&t.texParameteri(y,t.TEXTURE_WRAP_R,pe[_.wrapR]),t.texParameteri(y,t.TEXTURE_MAG_FILTER,ve[_.magFilter]),t.texParameteri(y,t.TEXTURE_MIN_FILTER,ve[_.minFilter]),_.compareFunction&&(t.texParameteri(y,t.TEXTURE_COMPARE_MODE,t.COMPARE_REF_TO_TEXTURE),t.texParameteri(y,t.TEXTURE_COMPARE_FUNC,Re[_.compareFunction])),e.has("EXT_texture_filter_anisotropic")===!0){if(_.magFilter===bn||_.minFilter!==xo&&_.minFilter!==cr||_.type===si&&e.has("OES_texture_float_linear")===!1)return;if(_.anisotropy>1||i.get(_).__currentAnisotropy){const U=e.get("EXT_texture_filter_anisotropic");t.texParameterf(y,U.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(_.anisotropy,r.getMaxAnisotropy())),i.get(_).__currentAnisotropy=_.anisotropy}}}function Ke(y,_){let U=!1;y.__webglInit===void 0&&(y.__webglInit=!0,_.addEventListener("dispose",R));const N=_.source;let G=h.get(N);G===void 0&&(G={},h.set(N,G));const X=se(_);if(X!==y.__cacheKey){G[X]===void 0&&(G[X]={texture:t.createTexture(),usedTimes:0},o.memory.textures++,U=!0),G[X].usedTimes++;const de=G[y.__cacheKey];de!==void 0&&(G[y.__cacheKey].usedTimes--,de.usedTimes===0&&T(_)),y.__cacheKey=X,y.__webglTexture=G[X].texture}return U}function Q(y,_,U){let N=t.TEXTURE_2D;(_.isDataArrayTexture||_.isCompressedArrayTexture)&&(N=t.TEXTURE_2D_ARRAY),_.isData3DTexture&&(N=t.TEXTURE_3D);const G=Ke(y,_),X=_.source;n.bindTexture(N,y.__webglTexture,t.TEXTURE0+U);const de=i.get(X);if(X.version!==de.__version||G===!0){n.activeTexture(t.TEXTURE0+U);const ue=et.getPrimaries(et.workingColorSpace),ge=_.colorSpace===Ui?null:et.getPrimaries(_.colorSpace),He=_.colorSpace===Ui||ue===ge?t.NONE:t.BROWSER_DEFAULT_WEBGL;t.pixelStorei(t.UNPACK_FLIP_Y_WEBGL,_.flipY),t.pixelStorei(t.UNPACK_PREMULTIPLY_ALPHA_WEBGL,_.premultiplyAlpha),t.pixelStorei(t.UNPACK_ALIGNMENT,_.unpackAlignment),t.pixelStorei(t.UNPACK_COLORSPACE_CONVERSION_WEBGL,He);let ce=x(_.image,!1,r.maxTextureSize);ce=ie(_,ce);const ye=s.convert(_.format,_.colorSpace),ke=s.convert(_.type);let Pe=S(_.internalFormat,ye,ke,_.colorSpace,_.isVideoTexture);Be(N,_);let Se;const Je=_.mipmaps,We=_.isVideoTexture!==!0,dt=de.__version===void 0||G===!0,F=X.dataReady,Me=O(_,ce);if(_.isDepthTexture)Pe=g(_.format===ts,_.type),dt&&(We?n.texStorage2D(t.TEXTURE_2D,1,Pe,ce.width,ce.height):n.texImage2D(t.TEXTURE_2D,0,Pe,ce.width,ce.height,0,ye,ke,null));else if(_.isDataTexture)if(Je.length>0){We&&dt&&n.texStorage2D(t.TEXTURE_2D,Me,Pe,Je[0].width,Je[0].height);for(let ne=0,le=Je.length;ne<le;ne++)Se=Je[ne],We?F&&n.texSubImage2D(t.TEXTURE_2D,ne,0,0,Se.width,Se.height,ye,ke,Se.data):n.texImage2D(t.TEXTURE_2D,ne,Pe,Se.width,Se.height,0,ye,ke,Se.data);_.generateMipmaps=!1}else We?(dt&&n.texStorage2D(t.TEXTURE_2D,Me,Pe,ce.width,ce.height),F&&n.texSubImage2D(t.TEXTURE_2D,0,0,0,ce.width,ce.height,ye,ke,ce.data)):n.texImage2D(t.TEXTURE_2D,0,Pe,ce.width,ce.height,0,ye,ke,ce.data);else if(_.isCompressedTexture)if(_.isCompressedArrayTexture){We&&dt&&n.texStorage3D(t.TEXTURE_2D_ARRAY,Me,Pe,Je[0].width,Je[0].height,ce.depth);for(let ne=0,le=Je.length;ne<le;ne++)if(Se=Je[ne],_.format!==yn)if(ye!==null)if(We){if(F)if(_.layerUpdates.size>0){const Ae=Qd(Se.width,Se.height,_.format,_.type);for(const be of _.layerUpdates){const $e=Se.data.subarray(be*Ae/Se.data.BYTES_PER_ELEMENT,(be+1)*Ae/Se.data.BYTES_PER_ELEMENT);n.compressedTexSubImage3D(t.TEXTURE_2D_ARRAY,ne,0,0,be,Se.width,Se.height,1,ye,$e)}_.clearLayerUpdates()}else n.compressedTexSubImage3D(t.TEXTURE_2D_ARRAY,ne,0,0,0,Se.width,Se.height,ce.depth,ye,Se.data)}else n.compressedTexImage3D(t.TEXTURE_2D_ARRAY,ne,Pe,Se.width,Se.height,ce.depth,0,Se.data,0,0);else console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()");else We?F&&n.texSubImage3D(t.TEXTURE_2D_ARRAY,ne,0,0,0,Se.width,Se.height,ce.depth,ye,ke,Se.data):n.texImage3D(t.TEXTURE_2D_ARRAY,ne,Pe,Se.width,Se.height,ce.depth,0,ye,ke,Se.data)}else{We&&dt&&n.texStorage2D(t.TEXTURE_2D,Me,Pe,Je[0].width,Je[0].height);for(let ne=0,le=Je.length;ne<le;ne++)Se=Je[ne],_.format!==yn?ye!==null?We?F&&n.compressedTexSubImage2D(t.TEXTURE_2D,ne,0,0,Se.width,Se.height,ye,Se.data):n.compressedTexImage2D(t.TEXTURE_2D,ne,Pe,Se.width,Se.height,0,Se.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()"):We?F&&n.texSubImage2D(t.TEXTURE_2D,ne,0,0,Se.width,Se.height,ye,ke,Se.data):n.texImage2D(t.TEXTURE_2D,ne,Pe,Se.width,Se.height,0,ye,ke,Se.data)}else if(_.isDataArrayTexture)if(We){if(dt&&n.texStorage3D(t.TEXTURE_2D_ARRAY,Me,Pe,ce.width,ce.height,ce.depth),F)if(_.layerUpdates.size>0){const ne=Qd(ce.width,ce.height,_.format,_.type);for(const le of _.layerUpdates){const Ae=ce.data.subarray(le*ne/ce.data.BYTES_PER_ELEMENT,(le+1)*ne/ce.data.BYTES_PER_ELEMENT);n.texSubImage3D(t.TEXTURE_2D_ARRAY,0,0,0,le,ce.width,ce.height,1,ye,ke,Ae)}_.clearLayerUpdates()}else n.texSubImage3D(t.TEXTURE_2D_ARRAY,0,0,0,0,ce.width,ce.height,ce.depth,ye,ke,ce.data)}else n.texImage3D(t.TEXTURE_2D_ARRAY,0,Pe,ce.width,ce.height,ce.depth,0,ye,ke,ce.data);else if(_.isData3DTexture)We?(dt&&n.texStorage3D(t.TEXTURE_3D,Me,Pe,ce.width,ce.height,ce.depth),F&&n.texSubImage3D(t.TEXTURE_3D,0,0,0,0,ce.width,ce.height,ce.depth,ye,ke,ce.data)):n.texImage3D(t.TEXTURE_3D,0,Pe,ce.width,ce.height,ce.depth,0,ye,ke,ce.data);else if(_.isFramebufferTexture){if(dt)if(We)n.texStorage2D(t.TEXTURE_2D,Me,Pe,ce.width,ce.height);else{let ne=ce.width,le=ce.height;for(let Ae=0;Ae<Me;Ae++)n.texImage2D(t.TEXTURE_2D,Ae,Pe,ne,le,0,ye,ke,null),ne>>=1,le>>=1}}else if(Je.length>0){if(We&&dt){const ne=H(Je[0]);n.texStorage2D(t.TEXTURE_2D,Me,Pe,ne.width,ne.height)}for(let ne=0,le=Je.length;ne<le;ne++)Se=Je[ne],We?F&&n.texSubImage2D(t.TEXTURE_2D,ne,0,0,ye,ke,Se):n.texImage2D(t.TEXTURE_2D,ne,Pe,ye,ke,Se);_.generateMipmaps=!1}else if(We){if(dt){const ne=H(ce);n.texStorage2D(t.TEXTURE_2D,Me,Pe,ne.width,ne.height)}F&&n.texSubImage2D(t.TEXTURE_2D,0,0,0,ye,ke,ce)}else n.texImage2D(t.TEXTURE_2D,0,Pe,ye,ke,ce);p(_)&&d(N),de.__version=X.version,_.onUpdate&&_.onUpdate(_)}y.__version=_.version}function fe(y,_,U){if(_.image.length!==6)return;const N=Ke(y,_),G=_.source;n.bindTexture(t.TEXTURE_CUBE_MAP,y.__webglTexture,t.TEXTURE0+U);const X=i.get(G);if(G.version!==X.__version||N===!0){n.activeTexture(t.TEXTURE0+U);const de=et.getPrimaries(et.workingColorSpace),ue=_.colorSpace===Ui?null:et.getPrimaries(_.colorSpace),ge=_.colorSpace===Ui||de===ue?t.NONE:t.BROWSER_DEFAULT_WEBGL;t.pixelStorei(t.UNPACK_FLIP_Y_WEBGL,_.flipY),t.pixelStorei(t.UNPACK_PREMULTIPLY_ALPHA_WEBGL,_.premultiplyAlpha),t.pixelStorei(t.UNPACK_ALIGNMENT,_.unpackAlignment),t.pixelStorei(t.UNPACK_COLORSPACE_CONVERSION_WEBGL,ge);const He=_.isCompressedTexture||_.image[0].isCompressedTexture,ce=_.image[0]&&_.image[0].isDataTexture,ye=[];for(let le=0;le<6;le++)!He&&!ce?ye[le]=x(_.image[le],!0,r.maxCubemapSize):ye[le]=ce?_.image[le].image:_.image[le],ye[le]=ie(_,ye[le]);const ke=ye[0],Pe=s.convert(_.format,_.colorSpace),Se=s.convert(_.type),Je=S(_.internalFormat,Pe,Se,_.colorSpace),We=_.isVideoTexture!==!0,dt=X.__version===void 0||N===!0,F=G.dataReady;let Me=O(_,ke);Be(t.TEXTURE_CUBE_MAP,_);let ne;if(He){We&&dt&&n.texStorage2D(t.TEXTURE_CUBE_MAP,Me,Je,ke.width,ke.height);for(let le=0;le<6;le++){ne=ye[le].mipmaps;for(let Ae=0;Ae<ne.length;Ae++){const be=ne[Ae];_.format!==yn?Pe!==null?We?F&&n.compressedTexSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae,0,0,be.width,be.height,Pe,be.data):n.compressedTexImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae,Je,be.width,be.height,0,be.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .setTextureCube()"):We?F&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae,0,0,be.width,be.height,Pe,Se,be.data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae,Je,be.width,be.height,0,Pe,Se,be.data)}}}else{if(ne=_.mipmaps,We&&dt){ne.length>0&&Me++;const le=H(ye[0]);n.texStorage2D(t.TEXTURE_CUBE_MAP,Me,Je,le.width,le.height)}for(let le=0;le<6;le++)if(ce){We?F&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,0,0,0,ye[le].width,ye[le].height,Pe,Se,ye[le].data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,0,Je,ye[le].width,ye[le].height,0,Pe,Se,ye[le].data);for(let Ae=0;Ae<ne.length;Ae++){const $e=ne[Ae].image[le].image;We?F&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae+1,0,0,$e.width,$e.height,Pe,Se,$e.data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae+1,Je,$e.width,$e.height,0,Pe,Se,$e.data)}}else{We?F&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,0,0,0,Pe,Se,ye[le]):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,0,Je,Pe,Se,ye[le]);for(let Ae=0;Ae<ne.length;Ae++){const be=ne[Ae];We?F&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae+1,0,0,Pe,Se,be.image[le]):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+le,Ae+1,Je,Pe,Se,be.image[le])}}}p(_)&&d(t.TEXTURE_CUBE_MAP),X.__version=G.version,_.onUpdate&&_.onUpdate(_)}y.__version=_.version}function Ee(y,_,U,N,G,X){const de=s.convert(U.format,U.colorSpace),ue=s.convert(U.type),ge=S(U.internalFormat,de,ue,U.colorSpace),He=i.get(_),ce=i.get(U);if(ce.__renderTarget=_,!He.__hasExternalTextures){const ye=Math.max(1,_.width>>X),ke=Math.max(1,_.height>>X);G===t.TEXTURE_3D||G===t.TEXTURE_2D_ARRAY?n.texImage3D(G,X,ge,ye,ke,_.depth,0,de,ue,null):n.texImage2D(G,X,ge,ye,ke,0,de,ue,null)}n.bindFramebuffer(t.FRAMEBUFFER,y),re(_)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,N,G,ce.__webglTexture,0,Y(_)):(G===t.TEXTURE_2D||G>=t.TEXTURE_CUBE_MAP_POSITIVE_X&&G<=t.TEXTURE_CUBE_MAP_NEGATIVE_Z)&&t.framebufferTexture2D(t.FRAMEBUFFER,N,G,ce.__webglTexture,X),n.bindFramebuffer(t.FRAMEBUFFER,null)}function _e(y,_,U){if(t.bindRenderbuffer(t.RENDERBUFFER,y),_.depthBuffer){const N=_.depthTexture,G=N&&N.isDepthTexture?N.type:null,X=g(_.stencilBuffer,G),de=_.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,ue=Y(_);re(_)?a.renderbufferStorageMultisampleEXT(t.RENDERBUFFER,ue,X,_.width,_.height):U?t.renderbufferStorageMultisample(t.RENDERBUFFER,ue,X,_.width,_.height):t.renderbufferStorage(t.RENDERBUFFER,X,_.width,_.height),t.framebufferRenderbuffer(t.FRAMEBUFFER,de,t.RENDERBUFFER,y)}else{const N=_.textures;for(let G=0;G<N.length;G++){const X=N[G],de=s.convert(X.format,X.colorSpace),ue=s.convert(X.type),ge=S(X.internalFormat,de,ue,X.colorSpace),He=Y(_);U&&re(_)===!1?t.renderbufferStorageMultisample(t.RENDERBUFFER,He,ge,_.width,_.height):re(_)?a.renderbufferStorageMultisampleEXT(t.RENDERBUFFER,He,ge,_.width,_.height):t.renderbufferStorage(t.RENDERBUFFER,ge,_.width,_.height)}}t.bindRenderbuffer(t.RENDERBUFFER,null)}function Fe(y,_){if(_&&_.isWebGLCubeRenderTarget)throw new Error("Depth Texture with cube render targets is not supported");if(n.bindFramebuffer(t.FRAMEBUFFER,y),!(_.depthTexture&&_.depthTexture.isDepthTexture))throw new Error("renderTarget.depthTexture must be an instance of THREE.DepthTexture");const N=i.get(_.depthTexture);N.__renderTarget=_,(!N.__webglTexture||_.depthTexture.image.width!==_.width||_.depthTexture.image.height!==_.height)&&(_.depthTexture.image.width=_.width,_.depthTexture.image.height=_.height,_.depthTexture.needsUpdate=!0),ae(_.depthTexture,0);const G=N.__webglTexture,X=Y(_);if(_.depthTexture.format===$r)re(_)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,t.DEPTH_ATTACHMENT,t.TEXTURE_2D,G,0,X):t.framebufferTexture2D(t.FRAMEBUFFER,t.DEPTH_ATTACHMENT,t.TEXTURE_2D,G,0);else if(_.depthTexture.format===ts)re(_)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,t.DEPTH_STENCIL_ATTACHMENT,t.TEXTURE_2D,G,0,X):t.framebufferTexture2D(t.FRAMEBUFFER,t.DEPTH_STENCIL_ATTACHMENT,t.TEXTURE_2D,G,0);else throw new Error("Unknown depthTexture format")}function ze(y){const _=i.get(y),U=y.isWebGLCubeRenderTarget===!0;if(_.__boundDepthTexture!==y.depthTexture){const N=y.depthTexture;if(_.__depthDisposeCallback&&_.__depthDisposeCallback(),N){const G=()=>{delete _.__boundDepthTexture,delete _.__depthDisposeCallback,N.removeEventListener("dispose",G)};N.addEventListener("dispose",G),_.__depthDisposeCallback=G}_.__boundDepthTexture=N}if(y.depthTexture&&!_.__autoAllocateDepthBuffer){if(U)throw new Error("target.depthTexture not supported in Cube render targets");Fe(_.__webglFramebuffer,y)}else if(U){_.__webglDepthbuffer=[];for(let N=0;N<6;N++)if(n.bindFramebuffer(t.FRAMEBUFFER,_.__webglFramebuffer[N]),_.__webglDepthbuffer[N]===void 0)_.__webglDepthbuffer[N]=t.createRenderbuffer(),_e(_.__webglDepthbuffer[N],y,!1);else{const G=y.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,X=_.__webglDepthbuffer[N];t.bindRenderbuffer(t.RENDERBUFFER,X),t.framebufferRenderbuffer(t.FRAMEBUFFER,G,t.RENDERBUFFER,X)}}else if(n.bindFramebuffer(t.FRAMEBUFFER,_.__webglFramebuffer),_.__webglDepthbuffer===void 0)_.__webglDepthbuffer=t.createRenderbuffer(),_e(_.__webglDepthbuffer,y,!1);else{const N=y.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,G=_.__webglDepthbuffer;t.bindRenderbuffer(t.RENDERBUFFER,G),t.framebufferRenderbuffer(t.FRAMEBUFFER,N,t.RENDERBUFFER,G)}n.bindFramebuffer(t.FRAMEBUFFER,null)}function we(y,_,U){const N=i.get(y);_!==void 0&&Ee(N.__webglFramebuffer,y,y.texture,t.COLOR_ATTACHMENT0,t.TEXTURE_2D,0),U!==void 0&&ze(y)}function A(y){const _=y.texture,U=i.get(y),N=i.get(_);y.addEventListener("dispose",D);const G=y.textures,X=y.isWebGLCubeRenderTarget===!0,de=G.length>1;if(de||(N.__webglTexture===void 0&&(N.__webglTexture=t.createTexture()),N.__version=_.version,o.memory.textures++),X){U.__webglFramebuffer=[];for(let ue=0;ue<6;ue++)if(_.mipmaps&&_.mipmaps.length>0){U.__webglFramebuffer[ue]=[];for(let ge=0;ge<_.mipmaps.length;ge++)U.__webglFramebuffer[ue][ge]=t.createFramebuffer()}else U.__webglFramebuffer[ue]=t.createFramebuffer()}else{if(_.mipmaps&&_.mipmaps.length>0){U.__webglFramebuffer=[];for(let ue=0;ue<_.mipmaps.length;ue++)U.__webglFramebuffer[ue]=t.createFramebuffer()}else U.__webglFramebuffer=t.createFramebuffer();if(de)for(let ue=0,ge=G.length;ue<ge;ue++){const He=i.get(G[ue]);He.__webglTexture===void 0&&(He.__webglTexture=t.createTexture(),o.memory.textures++)}if(y.samples>0&&re(y)===!1){U.__webglMultisampledFramebuffer=t.createFramebuffer(),U.__webglColorRenderbuffer=[],n.bindFramebuffer(t.FRAMEBUFFER,U.__webglMultisampledFramebuffer);for(let ue=0;ue<G.length;ue++){const ge=G[ue];U.__webglColorRenderbuffer[ue]=t.createRenderbuffer(),t.bindRenderbuffer(t.RENDERBUFFER,U.__webglColorRenderbuffer[ue]);const He=s.convert(ge.format,ge.colorSpace),ce=s.convert(ge.type),ye=S(ge.internalFormat,He,ce,ge.colorSpace,y.isXRRenderTarget===!0),ke=Y(y);t.renderbufferStorageMultisample(t.RENDERBUFFER,ke,ye,y.width,y.height),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+ue,t.RENDERBUFFER,U.__webglColorRenderbuffer[ue])}t.bindRenderbuffer(t.RENDERBUFFER,null),y.depthBuffer&&(U.__webglDepthRenderbuffer=t.createRenderbuffer(),_e(U.__webglDepthRenderbuffer,y,!0)),n.bindFramebuffer(t.FRAMEBUFFER,null)}}if(X){n.bindTexture(t.TEXTURE_CUBE_MAP,N.__webglTexture),Be(t.TEXTURE_CUBE_MAP,_);for(let ue=0;ue<6;ue++)if(_.mipmaps&&_.mipmaps.length>0)for(let ge=0;ge<_.mipmaps.length;ge++)Ee(U.__webglFramebuffer[ue][ge],y,_,t.COLOR_ATTACHMENT0,t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,ge);else Ee(U.__webglFramebuffer[ue],y,_,t.COLOR_ATTACHMENT0,t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,0);p(_)&&d(t.TEXTURE_CUBE_MAP),n.unbindTexture()}else if(de){for(let ue=0,ge=G.length;ue<ge;ue++){const He=G[ue],ce=i.get(He);n.bindTexture(t.TEXTURE_2D,ce.__webglTexture),Be(t.TEXTURE_2D,He),Ee(U.__webglFramebuffer,y,He,t.COLOR_ATTACHMENT0+ue,t.TEXTURE_2D,0),p(He)&&d(t.TEXTURE_2D)}n.unbindTexture()}else{let ue=t.TEXTURE_2D;if((y.isWebGL3DRenderTarget||y.isWebGLArrayRenderTarget)&&(ue=y.isWebGL3DRenderTarget?t.TEXTURE_3D:t.TEXTURE_2D_ARRAY),n.bindTexture(ue,N.__webglTexture),Be(ue,_),_.mipmaps&&_.mipmaps.length>0)for(let ge=0;ge<_.mipmaps.length;ge++)Ee(U.__webglFramebuffer[ge],y,_,t.COLOR_ATTACHMENT0,ue,ge);else Ee(U.__webglFramebuffer,y,_,t.COLOR_ATTACHMENT0,ue,0);p(_)&&d(ue),n.unbindTexture()}y.depthBuffer&&ze(y)}function P(y){const _=y.textures;for(let U=0,N=_.length;U<N;U++){const G=_[U];if(p(G)){const X=b(y),de=i.get(G).__webglTexture;n.bindTexture(X,de),d(X),n.unbindTexture()}}}const k=[],w=[];function te(y){if(y.samples>0){if(re(y)===!1){const _=y.textures,U=y.width,N=y.height;let G=t.COLOR_BUFFER_BIT;const X=y.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,de=i.get(y),ue=_.length>1;if(ue)for(let ge=0;ge<_.length;ge++)n.bindFramebuffer(t.FRAMEBUFFER,de.__webglMultisampledFramebuffer),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+ge,t.RENDERBUFFER,null),n.bindFramebuffer(t.FRAMEBUFFER,de.__webglFramebuffer),t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0+ge,t.TEXTURE_2D,null,0);n.bindFramebuffer(t.READ_FRAMEBUFFER,de.__webglMultisampledFramebuffer),n.bindFramebuffer(t.DRAW_FRAMEBUFFER,de.__webglFramebuffer);for(let ge=0;ge<_.length;ge++){if(y.resolveDepthBuffer&&(y.depthBuffer&&(G|=t.DEPTH_BUFFER_BIT),y.stencilBuffer&&y.resolveStencilBuffer&&(G|=t.STENCIL_BUFFER_BIT)),ue){t.framebufferRenderbuffer(t.READ_FRAMEBUFFER,t.COLOR_ATTACHMENT0,t.RENDERBUFFER,de.__webglColorRenderbuffer[ge]);const He=i.get(_[ge]).__webglTexture;t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0,t.TEXTURE_2D,He,0)}t.blitFramebuffer(0,0,U,N,0,0,U,N,G,t.NEAREST),l===!0&&(k.length=0,w.length=0,k.push(t.COLOR_ATTACHMENT0+ge),y.depthBuffer&&y.resolveDepthBuffer===!1&&(k.push(X),w.push(X),t.invalidateFramebuffer(t.DRAW_FRAMEBUFFER,w)),t.invalidateFramebuffer(t.READ_FRAMEBUFFER,k))}if(n.bindFramebuffer(t.READ_FRAMEBUFFER,null),n.bindFramebuffer(t.DRAW_FRAMEBUFFER,null),ue)for(let ge=0;ge<_.length;ge++){n.bindFramebuffer(t.FRAMEBUFFER,de.__webglMultisampledFramebuffer),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+ge,t.RENDERBUFFER,de.__webglColorRenderbuffer[ge]);const He=i.get(_[ge]).__webglTexture;n.bindFramebuffer(t.FRAMEBUFFER,de.__webglFramebuffer),t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0+ge,t.TEXTURE_2D,He,0)}n.bindFramebuffer(t.DRAW_FRAMEBUFFER,de.__webglMultisampledFramebuffer)}else if(y.depthBuffer&&y.resolveDepthBuffer===!1&&l){const _=y.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT;t.invalidateFramebuffer(t.DRAW_FRAMEBUFFER,[_])}}}function Y(y){return Math.min(r.maxSamples,y.samples)}function re(y){const _=i.get(y);return y.samples>0&&e.has("WEBGL_multisampled_render_to_texture")===!0&&_.__useRenderToTexture!==!1}function q(y){const _=o.render.frame;u.get(y)!==_&&(u.set(y,_),y.update())}function ie(y,_){const U=y.colorSpace,N=y.format,G=y.type;return y.isCompressedTexture===!0||y.isVideoTexture===!0||U!==cs&&U!==Ui&&(et.getTransfer(U)===at?(N!==yn||G!==pi)&&console.warn("THREE.WebGLTextures: sRGB encoded textures have to use RGBAFormat and UnsignedByteType."):console.error("THREE.WebGLTextures: Unsupported texture color space:",U)),_}function H(y){return typeof HTMLImageElement<"u"&&y instanceof HTMLImageElement?(c.width=y.naturalWidth||y.width,c.height=y.naturalHeight||y.height):typeof VideoFrame<"u"&&y instanceof VideoFrame?(c.width=y.displayWidth,c.height=y.displayHeight):(c.width=y.width,c.height=y.height),c}this.allocateTextureUnit=W,this.resetTextureUnits=J,this.setTexture2D=ae,this.setTexture2DArray=Z,this.setTexture3D=ee,this.setTextureCube=V,this.rebindTextures=we,this.setupRenderTarget=A,this.updateRenderTargetMipmap=P,this.updateMultisampleRenderTarget=te,this.setupDepthRenderbuffer=ze,this.setupFrameBufferTexture=Ee,this.useMultisampledRTT=re}function dA(t,e){function n(i,r=Ui){let s;const o=et.getTransfer(r);if(i===pi)return t.UNSIGNED_BYTE;if(i===yu)return t.UNSIGNED_SHORT_4_4_4_4;if(i===Mu)return t.UNSIGNED_SHORT_5_5_5_1;if(i===_m)return t.UNSIGNED_INT_5_9_9_9_REV;if(i===mm)return t.BYTE;if(i===gm)return t.SHORT;if(i===Ys)return t.UNSIGNED_SHORT;if(i===Su)return t.INT;if(i===vr)return t.UNSIGNED_INT;if(i===si)return t.FLOAT;if(i===so)return t.HALF_FLOAT;if(i===vm)return t.ALPHA;if(i===xm)return t.RGB;if(i===yn)return t.RGBA;if(i===Sm)return t.LUMINANCE;if(i===ym)return t.LUMINANCE_ALPHA;if(i===$r)return t.DEPTH_COMPONENT;if(i===ts)return t.DEPTH_STENCIL;if(i===Mm)return t.RED;if(i===Eu)return t.RED_INTEGER;if(i===Em)return t.RG;if(i===bu)return t.RG_INTEGER;if(i===Tu)return t.RGBA_INTEGER;if(i===Zo||i===Jo||i===Qo||i===ea)if(o===at)if(s=e.get("WEBGL_compressed_texture_s3tc_srgb"),s!==null){if(i===Zo)return s.COMPRESSED_SRGB_S3TC_DXT1_EXT;if(i===Jo)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT;if(i===Qo)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT3_EXT;if(i===ea)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT}else return null;else if(s=e.get("WEBGL_compressed_texture_s3tc"),s!==null){if(i===Zo)return s.COMPRESSED_RGB_S3TC_DXT1_EXT;if(i===Jo)return s.COMPRESSED_RGBA_S3TC_DXT1_EXT;if(i===Qo)return s.COMPRESSED_RGBA_S3TC_DXT3_EXT;if(i===ea)return s.COMPRESSED_RGBA_S3TC_DXT5_EXT}else return null;if(i===_c||i===vc||i===xc||i===Sc)if(s=e.get("WEBGL_compressed_texture_pvrtc"),s!==null){if(i===_c)return s.COMPRESSED_RGB_PVRTC_4BPPV1_IMG;if(i===vc)return s.COMPRESSED_RGB_PVRTC_2BPPV1_IMG;if(i===xc)return s.COMPRESSED_RGBA_PVRTC_4BPPV1_IMG;if(i===Sc)return s.COMPRESSED_RGBA_PVRTC_2BPPV1_IMG}else return null;if(i===yc||i===Mc||i===Ec)if(s=e.get("WEBGL_compressed_texture_etc"),s!==null){if(i===yc||i===Mc)return o===at?s.COMPRESSED_SRGB8_ETC2:s.COMPRESSED_RGB8_ETC2;if(i===Ec)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:s.COMPRESSED_RGBA8_ETC2_EAC}else return null;if(i===bc||i===Tc||i===Ac||i===wc||i===Rc||i===Cc||i===Pc||i===Dc||i===Lc||i===Uc||i===Ic||i===Oc||i===Nc||i===Fc)if(s=e.get("WEBGL_compressed_texture_astc"),s!==null){if(i===bc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_4x4_KHR:s.COMPRESSED_RGBA_ASTC_4x4_KHR;if(i===Tc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_5x4_KHR:s.COMPRESSED_RGBA_ASTC_5x4_KHR;if(i===Ac)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_5x5_KHR:s.COMPRESSED_RGBA_ASTC_5x5_KHR;if(i===wc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_6x5_KHR:s.COMPRESSED_RGBA_ASTC_6x5_KHR;if(i===Rc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_6x6_KHR:s.COMPRESSED_RGBA_ASTC_6x6_KHR;if(i===Cc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x5_KHR:s.COMPRESSED_RGBA_ASTC_8x5_KHR;if(i===Pc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x6_KHR:s.COMPRESSED_RGBA_ASTC_8x6_KHR;if(i===Dc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x8_KHR:s.COMPRESSED_RGBA_ASTC_8x8_KHR;if(i===Lc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x5_KHR:s.COMPRESSED_RGBA_ASTC_10x5_KHR;if(i===Uc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x6_KHR:s.COMPRESSED_RGBA_ASTC_10x6_KHR;if(i===Ic)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x8_KHR:s.COMPRESSED_RGBA_ASTC_10x8_KHR;if(i===Oc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x10_KHR:s.COMPRESSED_RGBA_ASTC_10x10_KHR;if(i===Nc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_12x10_KHR:s.COMPRESSED_RGBA_ASTC_12x10_KHR;if(i===Fc)return o===at?s.COMPRESSED_SRGB8_ALPHA8_ASTC_12x12_KHR:s.COMPRESSED_RGBA_ASTC_12x12_KHR}else return null;if(i===ta||i===Bc||i===zc)if(s=e.get("EXT_texture_compression_bptc"),s!==null){if(i===ta)return o===at?s.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT:s.COMPRESSED_RGBA_BPTC_UNORM_EXT;if(i===Bc)return s.COMPRESSED_RGB_BPTC_SIGNED_FLOAT_EXT;if(i===zc)return s.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT}else return null;if(i===bm||i===Hc||i===kc||i===Vc)if(s=e.get("EXT_texture_compression_rgtc"),s!==null){if(i===ta)return s.COMPRESSED_RED_RGTC1_EXT;if(i===Hc)return s.COMPRESSED_SIGNED_RED_RGTC1_EXT;if(i===kc)return s.COMPRESSED_RED_GREEN_RGTC2_EXT;if(i===Vc)return s.COMPRESSED_SIGNED_RED_GREEN_RGTC2_EXT}else return null;return i===es?t.UNSIGNED_INT_24_8:t[i]!==void 0?t[i]:null}return{convert:n}}class hA extends un{constructor(e=[]){super(),this.isArrayCamera=!0,this.cameras=e}}class Ho extends sn{constructor(){super(),this.isGroup=!0,this.type="Group"}}const pA={type:"move"};class Fl{constructor(){this._targetRay=null,this._grip=null,this._hand=null}getHandSpace(){return this._hand===null&&(this._hand=new Ho,this._hand.matrixAutoUpdate=!1,this._hand.visible=!1,this._hand.joints={},this._hand.inputState={pinching:!1}),this._hand}getTargetRaySpace(){return this._targetRay===null&&(this._targetRay=new Ho,this._targetRay.matrixAutoUpdate=!1,this._targetRay.visible=!1,this._targetRay.hasLinearVelocity=!1,this._targetRay.linearVelocity=new $,this._targetRay.hasAngularVelocity=!1,this._targetRay.angularVelocity=new $),this._targetRay}getGripSpace(){return this._grip===null&&(this._grip=new Ho,this._grip.matrixAutoUpdate=!1,this._grip.visible=!1,this._grip.hasLinearVelocity=!1,this._grip.linearVelocity=new $,this._grip.hasAngularVelocity=!1,this._grip.angularVelocity=new $),this._grip}dispatchEvent(e){return this._targetRay!==null&&this._targetRay.dispatchEvent(e),this._grip!==null&&this._grip.dispatchEvent(e),this._hand!==null&&this._hand.dispatchEvent(e),this}connect(e){if(e&&e.hand){const n=this._hand;if(n)for(const i of e.hand.values())this._getHandJoint(n,i)}return this.dispatchEvent({type:"connected",data:e}),this}disconnect(e){return this.dispatchEvent({type:"disconnected",data:e}),this._targetRay!==null&&(this._targetRay.visible=!1),this._grip!==null&&(this._grip.visible=!1),this._hand!==null&&(this._hand.visible=!1),this}update(e,n,i){let r=null,s=null,o=null;const a=this._targetRay,l=this._grip,c=this._hand;if(e&&n.session.visibilityState!=="visible-blurred"){if(c&&e.hand){o=!0;for(const x of e.hand.values()){const p=n.getJointPose(x,i),d=this._getHandJoint(c,x);p!==null&&(d.matrix.fromArray(p.transform.matrix),d.matrix.decompose(d.position,d.rotation,d.scale),d.matrixWorldNeedsUpdate=!0,d.jointRadius=p.radius),d.visible=p!==null}const u=c.joints["index-finger-tip"],f=c.joints["thumb-tip"],h=u.position.distanceTo(f.position),m=.02,v=.005;c.inputState.pinching&&h>m+v?(c.inputState.pinching=!1,this.dispatchEvent({type:"pinchend",handedness:e.handedness,target:this})):!c.inputState.pinching&&h<=m-v&&(c.inputState.pinching=!0,this.dispatchEvent({type:"pinchstart",handedness:e.handedness,target:this}))}else l!==null&&e.gripSpace&&(s=n.getPose(e.gripSpace,i),s!==null&&(l.matrix.fromArray(s.transform.matrix),l.matrix.decompose(l.position,l.rotation,l.scale),l.matrixWorldNeedsUpdate=!0,s.linearVelocity?(l.hasLinearVelocity=!0,l.linearVelocity.copy(s.linearVelocity)):l.hasLinearVelocity=!1,s.angularVelocity?(l.hasAngularVelocity=!0,l.angularVelocity.copy(s.angularVelocity)):l.hasAngularVelocity=!1));a!==null&&(r=n.getPose(e.targetRaySpace,i),r===null&&s!==null&&(r=s),r!==null&&(a.matrix.fromArray(r.transform.matrix),a.matrix.decompose(a.position,a.rotation,a.scale),a.matrixWorldNeedsUpdate=!0,r.linearVelocity?(a.hasLinearVelocity=!0,a.linearVelocity.copy(r.linearVelocity)):a.hasLinearVelocity=!1,r.angularVelocity?(a.hasAngularVelocity=!0,a.angularVelocity.copy(r.angularVelocity)):a.hasAngularVelocity=!1,this.dispatchEvent(pA)))}return a!==null&&(a.visible=r!==null),l!==null&&(l.visible=s!==null),c!==null&&(c.visible=o!==null),this}_getHandJoint(e,n){if(e.joints[n.jointName]===void 0){const i=new Ho;i.matrixAutoUpdate=!1,i.visible=!1,e.joints[n.jointName]=i,e.add(i)}return e.joints[n.jointName]}}const mA=`
void main() {

	gl_Position = vec4( position, 1.0 );

}`,gA=`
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

}`;class _A{constructor(){this.texture=null,this.mesh=null,this.depthNear=0,this.depthFar=0}init(e,n,i){if(this.texture===null){const r=new Jt,s=e.properties.get(r);s.__webglTexture=n.texture,(n.depthNear!=i.depthNear||n.depthFar!=i.depthFar)&&(this.depthNear=n.depthNear,this.depthFar=n.depthFar),this.texture=r}}getMesh(e){if(this.texture!==null&&this.mesh===null){const n=e.cameras[0].viewport,i=new ki({vertexShader:mA,fragmentShader:gA,uniforms:{depthColor:{value:this.texture},depthWidth:{value:n.z},depthHeight:{value:n.w}}});this.mesh=new Nn(new Ia(20,20),i)}return this.mesh}reset(){this.texture=null,this.mesh=null}getDepthTexture(){return this.texture}}class vA extends us{constructor(e,n){super();const i=this;let r=null,s=1,o=null,a="local-floor",l=1,c=null,u=null,f=null,h=null,m=null,v=null;const x=new _A,p=n.getContextAttributes();let d=null,b=null;const S=[],g=[],O=new ft;let R=null;const D=new un;D.viewport=new Mt;const I=new un;I.viewport=new Mt;const T=[D,I],E=new hA;let L=null,J=null;this.cameraAutoUpdate=!0,this.enabled=!1,this.isPresenting=!1,this.getController=function(Q){let fe=S[Q];return fe===void 0&&(fe=new Fl,S[Q]=fe),fe.getTargetRaySpace()},this.getControllerGrip=function(Q){let fe=S[Q];return fe===void 0&&(fe=new Fl,S[Q]=fe),fe.getGripSpace()},this.getHand=function(Q){let fe=S[Q];return fe===void 0&&(fe=new Fl,S[Q]=fe),fe.getHandSpace()};function W(Q){const fe=g.indexOf(Q.inputSource);if(fe===-1)return;const Ee=S[fe];Ee!==void 0&&(Ee.update(Q.inputSource,Q.frame,c||o),Ee.dispatchEvent({type:Q.type,data:Q.inputSource}))}function se(){r.removeEventListener("select",W),r.removeEventListener("selectstart",W),r.removeEventListener("selectend",W),r.removeEventListener("squeeze",W),r.removeEventListener("squeezestart",W),r.removeEventListener("squeezeend",W),r.removeEventListener("end",se),r.removeEventListener("inputsourceschange",ae);for(let Q=0;Q<S.length;Q++){const fe=g[Q];fe!==null&&(g[Q]=null,S[Q].disconnect(fe))}L=null,J=null,x.reset(),e.setRenderTarget(d),m=null,h=null,f=null,r=null,b=null,Ke.stop(),i.isPresenting=!1,e.setPixelRatio(R),e.setSize(O.width,O.height,!1),i.dispatchEvent({type:"sessionend"})}this.setFramebufferScaleFactor=function(Q){s=Q,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change framebuffer scale while presenting.")},this.setReferenceSpaceType=function(Q){a=Q,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change reference space type while presenting.")},this.getReferenceSpace=function(){return c||o},this.setReferenceSpace=function(Q){c=Q},this.getBaseLayer=function(){return h!==null?h:m},this.getBinding=function(){return f},this.getFrame=function(){return v},this.getSession=function(){return r},this.setSession=async function(Q){if(r=Q,r!==null){if(d=e.getRenderTarget(),r.addEventListener("select",W),r.addEventListener("selectstart",W),r.addEventListener("selectend",W),r.addEventListener("squeeze",W),r.addEventListener("squeezestart",W),r.addEventListener("squeezeend",W),r.addEventListener("end",se),r.addEventListener("inputsourceschange",ae),p.xrCompatible!==!0&&await n.makeXRCompatible(),R=e.getPixelRatio(),e.getSize(O),r.renderState.layers===void 0){const fe={antialias:p.antialias,alpha:!0,depth:p.depth,stencil:p.stencil,framebufferScaleFactor:s};m=new XRWebGLLayer(r,n,fe),r.updateRenderState({baseLayer:m}),e.setPixelRatio(1),e.setSize(m.framebufferWidth,m.framebufferHeight,!1),b=new xr(m.framebufferWidth,m.framebufferHeight,{format:yn,type:pi,colorSpace:e.outputColorSpace,stencilBuffer:p.stencil})}else{let fe=null,Ee=null,_e=null;p.depth&&(_e=p.stencil?n.DEPTH24_STENCIL8:n.DEPTH_COMPONENT24,fe=p.stencil?ts:$r,Ee=p.stencil?es:vr);const Fe={colorFormat:n.RGBA8,depthFormat:_e,scaleFactor:s};f=new XRWebGLBinding(r,n),h=f.createProjectionLayer(Fe),r.updateRenderState({layers:[h]}),e.setPixelRatio(1),e.setSize(h.textureWidth,h.textureHeight,!1),b=new xr(h.textureWidth,h.textureHeight,{format:yn,type:pi,depthTexture:new Bm(h.textureWidth,h.textureHeight,Ee,void 0,void 0,void 0,void 0,void 0,void 0,fe),stencilBuffer:p.stencil,colorSpace:e.outputColorSpace,samples:p.antialias?4:0,resolveDepthBuffer:h.ignoreDepthValues===!1})}b.isXRRenderTarget=!0,this.setFoveation(l),c=null,o=await r.requestReferenceSpace(a),Ke.setContext(r),Ke.start(),i.isPresenting=!0,i.dispatchEvent({type:"sessionstart"})}},this.getEnvironmentBlendMode=function(){if(r!==null)return r.environmentBlendMode},this.getDepthTexture=function(){return x.getDepthTexture()};function ae(Q){for(let fe=0;fe<Q.removed.length;fe++){const Ee=Q.removed[fe],_e=g.indexOf(Ee);_e>=0&&(g[_e]=null,S[_e].disconnect(Ee))}for(let fe=0;fe<Q.added.length;fe++){const Ee=Q.added[fe];let _e=g.indexOf(Ee);if(_e===-1){for(let ze=0;ze<S.length;ze++)if(ze>=g.length){g.push(Ee),_e=ze;break}else if(g[ze]===null){g[ze]=Ee,_e=ze;break}if(_e===-1)break}const Fe=S[_e];Fe&&Fe.connect(Ee)}}const Z=new $,ee=new $;function V(Q,fe,Ee){Z.setFromMatrixPosition(fe.matrixWorld),ee.setFromMatrixPosition(Ee.matrixWorld);const _e=Z.distanceTo(ee),Fe=fe.projectionMatrix.elements,ze=Ee.projectionMatrix.elements,we=Fe[14]/(Fe[10]-1),A=Fe[14]/(Fe[10]+1),P=(Fe[9]+1)/Fe[5],k=(Fe[9]-1)/Fe[5],w=(Fe[8]-1)/Fe[0],te=(ze[8]+1)/ze[0],Y=we*w,re=we*te,q=_e/(-w+te),ie=q*-w;if(fe.matrixWorld.decompose(Q.position,Q.quaternion,Q.scale),Q.translateX(ie),Q.translateZ(q),Q.matrixWorld.compose(Q.position,Q.quaternion,Q.scale),Q.matrixWorldInverse.copy(Q.matrixWorld).invert(),Fe[10]===-1)Q.projectionMatrix.copy(fe.projectionMatrix),Q.projectionMatrixInverse.copy(fe.projectionMatrixInverse);else{const H=we+q,y=A+q,_=Y-ie,U=re+(_e-ie),N=P*A/y*H,G=k*A/y*H;Q.projectionMatrix.makePerspective(_,U,N,G,H,y),Q.projectionMatrixInverse.copy(Q.projectionMatrix).invert()}}function pe(Q,fe){fe===null?Q.matrixWorld.copy(Q.matrix):Q.matrixWorld.multiplyMatrices(fe.matrixWorld,Q.matrix),Q.matrixWorldInverse.copy(Q.matrixWorld).invert()}this.updateCamera=function(Q){if(r===null)return;let fe=Q.near,Ee=Q.far;x.texture!==null&&(x.depthNear>0&&(fe=x.depthNear),x.depthFar>0&&(Ee=x.depthFar)),E.near=I.near=D.near=fe,E.far=I.far=D.far=Ee,(L!==E.near||J!==E.far)&&(r.updateRenderState({depthNear:E.near,depthFar:E.far}),L=E.near,J=E.far),D.layers.mask=Q.layers.mask|2,I.layers.mask=Q.layers.mask|4,E.layers.mask=D.layers.mask|I.layers.mask;const _e=Q.parent,Fe=E.cameras;pe(E,_e);for(let ze=0;ze<Fe.length;ze++)pe(Fe[ze],_e);Fe.length===2?V(E,D,I):E.projectionMatrix.copy(D.projectionMatrix),ve(Q,E,_e)};function ve(Q,fe,Ee){Ee===null?Q.matrix.copy(fe.matrixWorld):(Q.matrix.copy(Ee.matrixWorld),Q.matrix.invert(),Q.matrix.multiply(fe.matrixWorld)),Q.matrix.decompose(Q.position,Q.quaternion,Q.scale),Q.updateMatrixWorld(!0),Q.projectionMatrix.copy(fe.projectionMatrix),Q.projectionMatrixInverse.copy(fe.projectionMatrixInverse),Q.isPerspectiveCamera&&(Q.fov=Gc*2*Math.atan(1/Q.projectionMatrix.elements[5]),Q.zoom=1)}this.getCamera=function(){return E},this.getFoveation=function(){if(!(h===null&&m===null))return l},this.setFoveation=function(Q){l=Q,h!==null&&(h.fixedFoveation=Q),m!==null&&m.fixedFoveation!==void 0&&(m.fixedFoveation=Q)},this.hasDepthSensing=function(){return x.texture!==null},this.getDepthSensingMesh=function(){return x.getMesh(E)};let Re=null;function Be(Q,fe){if(u=fe.getViewerPose(c||o),v=fe,u!==null){const Ee=u.views;m!==null&&(e.setRenderTargetFramebuffer(b,m.framebuffer),e.setRenderTarget(b));let _e=!1;Ee.length!==E.cameras.length&&(E.cameras.length=0,_e=!0);for(let ze=0;ze<Ee.length;ze++){const we=Ee[ze];let A=null;if(m!==null)A=m.getViewport(we);else{const k=f.getViewSubImage(h,we);A=k.viewport,ze===0&&(e.setRenderTargetTextures(b,k.colorTexture,h.ignoreDepthValues?void 0:k.depthStencilTexture),e.setRenderTarget(b))}let P=T[ze];P===void 0&&(P=new un,P.layers.enable(ze),P.viewport=new Mt,T[ze]=P),P.matrix.fromArray(we.transform.matrix),P.matrix.decompose(P.position,P.quaternion,P.scale),P.projectionMatrix.fromArray(we.projectionMatrix),P.projectionMatrixInverse.copy(P.projectionMatrix).invert(),P.viewport.set(A.x,A.y,A.width,A.height),ze===0&&(E.matrix.copy(P.matrix),E.matrix.decompose(E.position,E.quaternion,E.scale)),_e===!0&&E.cameras.push(P)}const Fe=r.enabledFeatures;if(Fe&&Fe.includes("depth-sensing")){const ze=f.getDepthInformation(Ee[0]);ze&&ze.isValid&&ze.texture&&x.init(e,ze,r.renderState)}}for(let Ee=0;Ee<S.length;Ee++){const _e=g[Ee],Fe=S[Ee];_e!==null&&Fe!==void 0&&Fe.update(_e,fe,c||o)}Re&&Re(Q,fe),fe.detectedPlanes&&i.dispatchEvent({type:"planesdetected",data:fe}),v=null}const Ke=new Fm;Ke.setAnimationLoop(Be),this.setAnimationLoop=function(Q){Re=Q},this.dispose=function(){}}}const Ji=new mi,xA=new wt;function SA(t,e){function n(p,d){p.matrixAutoUpdate===!0&&p.updateMatrix(),d.value.copy(p.matrix)}function i(p,d){d.color.getRGB(p.fogColor.value,Um(t)),d.isFog?(p.fogNear.value=d.near,p.fogFar.value=d.far):d.isFogExp2&&(p.fogDensity.value=d.density)}function r(p,d,b,S,g){d.isMeshBasicMaterial||d.isMeshLambertMaterial?s(p,d):d.isMeshToonMaterial?(s(p,d),f(p,d)):d.isMeshPhongMaterial?(s(p,d),u(p,d)):d.isMeshStandardMaterial?(s(p,d),h(p,d),d.isMeshPhysicalMaterial&&m(p,d,g)):d.isMeshMatcapMaterial?(s(p,d),v(p,d)):d.isMeshDepthMaterial?s(p,d):d.isMeshDistanceMaterial?(s(p,d),x(p,d)):d.isMeshNormalMaterial?s(p,d):d.isLineBasicMaterial?(o(p,d),d.isLineDashedMaterial&&a(p,d)):d.isPointsMaterial?l(p,d,b,S):d.isSpriteMaterial?c(p,d):d.isShadowMaterial?(p.color.value.copy(d.color),p.opacity.value=d.opacity):d.isShaderMaterial&&(d.uniformsNeedUpdate=!1)}function s(p,d){p.opacity.value=d.opacity,d.color&&p.diffuse.value.copy(d.color),d.emissive&&p.emissive.value.copy(d.emissive).multiplyScalar(d.emissiveIntensity),d.map&&(p.map.value=d.map,n(d.map,p.mapTransform)),d.alphaMap&&(p.alphaMap.value=d.alphaMap,n(d.alphaMap,p.alphaMapTransform)),d.bumpMap&&(p.bumpMap.value=d.bumpMap,n(d.bumpMap,p.bumpMapTransform),p.bumpScale.value=d.bumpScale,d.side===Zt&&(p.bumpScale.value*=-1)),d.normalMap&&(p.normalMap.value=d.normalMap,n(d.normalMap,p.normalMapTransform),p.normalScale.value.copy(d.normalScale),d.side===Zt&&p.normalScale.value.negate()),d.displacementMap&&(p.displacementMap.value=d.displacementMap,n(d.displacementMap,p.displacementMapTransform),p.displacementScale.value=d.displacementScale,p.displacementBias.value=d.displacementBias),d.emissiveMap&&(p.emissiveMap.value=d.emissiveMap,n(d.emissiveMap,p.emissiveMapTransform)),d.specularMap&&(p.specularMap.value=d.specularMap,n(d.specularMap,p.specularMapTransform)),d.alphaTest>0&&(p.alphaTest.value=d.alphaTest);const b=e.get(d),S=b.envMap,g=b.envMapRotation;S&&(p.envMap.value=S,Ji.copy(g),Ji.x*=-1,Ji.y*=-1,Ji.z*=-1,S.isCubeTexture&&S.isRenderTargetTexture===!1&&(Ji.y*=-1,Ji.z*=-1),p.envMapRotation.value.setFromMatrix4(xA.makeRotationFromEuler(Ji)),p.flipEnvMap.value=S.isCubeTexture&&S.isRenderTargetTexture===!1?-1:1,p.reflectivity.value=d.reflectivity,p.ior.value=d.ior,p.refractionRatio.value=d.refractionRatio),d.lightMap&&(p.lightMap.value=d.lightMap,p.lightMapIntensity.value=d.lightMapIntensity,n(d.lightMap,p.lightMapTransform)),d.aoMap&&(p.aoMap.value=d.aoMap,p.aoMapIntensity.value=d.aoMapIntensity,n(d.aoMap,p.aoMapTransform))}function o(p,d){p.diffuse.value.copy(d.color),p.opacity.value=d.opacity,d.map&&(p.map.value=d.map,n(d.map,p.mapTransform))}function a(p,d){p.dashSize.value=d.dashSize,p.totalSize.value=d.dashSize+d.gapSize,p.scale.value=d.scale}function l(p,d,b,S){p.diffuse.value.copy(d.color),p.opacity.value=d.opacity,p.size.value=d.size*b,p.scale.value=S*.5,d.map&&(p.map.value=d.map,n(d.map,p.uvTransform)),d.alphaMap&&(p.alphaMap.value=d.alphaMap,n(d.alphaMap,p.alphaMapTransform)),d.alphaTest>0&&(p.alphaTest.value=d.alphaTest)}function c(p,d){p.diffuse.value.copy(d.color),p.opacity.value=d.opacity,p.rotation.value=d.rotation,d.map&&(p.map.value=d.map,n(d.map,p.mapTransform)),d.alphaMap&&(p.alphaMap.value=d.alphaMap,n(d.alphaMap,p.alphaMapTransform)),d.alphaTest>0&&(p.alphaTest.value=d.alphaTest)}function u(p,d){p.specular.value.copy(d.specular),p.shininess.value=Math.max(d.shininess,1e-4)}function f(p,d){d.gradientMap&&(p.gradientMap.value=d.gradientMap)}function h(p,d){p.metalness.value=d.metalness,d.metalnessMap&&(p.metalnessMap.value=d.metalnessMap,n(d.metalnessMap,p.metalnessMapTransform)),p.roughness.value=d.roughness,d.roughnessMap&&(p.roughnessMap.value=d.roughnessMap,n(d.roughnessMap,p.roughnessMapTransform)),d.envMap&&(p.envMapIntensity.value=d.envMapIntensity)}function m(p,d,b){p.ior.value=d.ior,d.sheen>0&&(p.sheenColor.value.copy(d.sheenColor).multiplyScalar(d.sheen),p.sheenRoughness.value=d.sheenRoughness,d.sheenColorMap&&(p.sheenColorMap.value=d.sheenColorMap,n(d.sheenColorMap,p.sheenColorMapTransform)),d.sheenRoughnessMap&&(p.sheenRoughnessMap.value=d.sheenRoughnessMap,n(d.sheenRoughnessMap,p.sheenRoughnessMapTransform))),d.clearcoat>0&&(p.clearcoat.value=d.clearcoat,p.clearcoatRoughness.value=d.clearcoatRoughness,d.clearcoatMap&&(p.clearcoatMap.value=d.clearcoatMap,n(d.clearcoatMap,p.clearcoatMapTransform)),d.clearcoatRoughnessMap&&(p.clearcoatRoughnessMap.value=d.clearcoatRoughnessMap,n(d.clearcoatRoughnessMap,p.clearcoatRoughnessMapTransform)),d.clearcoatNormalMap&&(p.clearcoatNormalMap.value=d.clearcoatNormalMap,n(d.clearcoatNormalMap,p.clearcoatNormalMapTransform),p.clearcoatNormalScale.value.copy(d.clearcoatNormalScale),d.side===Zt&&p.clearcoatNormalScale.value.negate())),d.dispersion>0&&(p.dispersion.value=d.dispersion),d.iridescence>0&&(p.iridescence.value=d.iridescence,p.iridescenceIOR.value=d.iridescenceIOR,p.iridescenceThicknessMinimum.value=d.iridescenceThicknessRange[0],p.iridescenceThicknessMaximum.value=d.iridescenceThicknessRange[1],d.iridescenceMap&&(p.iridescenceMap.value=d.iridescenceMap,n(d.iridescenceMap,p.iridescenceMapTransform)),d.iridescenceThicknessMap&&(p.iridescenceThicknessMap.value=d.iridescenceThicknessMap,n(d.iridescenceThicknessMap,p.iridescenceThicknessMapTransform))),d.transmission>0&&(p.transmission.value=d.transmission,p.transmissionSamplerMap.value=b.texture,p.transmissionSamplerSize.value.set(b.width,b.height),d.transmissionMap&&(p.transmissionMap.value=d.transmissionMap,n(d.transmissionMap,p.transmissionMapTransform)),p.thickness.value=d.thickness,d.thicknessMap&&(p.thicknessMap.value=d.thicknessMap,n(d.thicknessMap,p.thicknessMapTransform)),p.attenuationDistance.value=d.attenuationDistance,p.attenuationColor.value.copy(d.attenuationColor)),d.anisotropy>0&&(p.anisotropyVector.value.set(d.anisotropy*Math.cos(d.anisotropyRotation),d.anisotropy*Math.sin(d.anisotropyRotation)),d.anisotropyMap&&(p.anisotropyMap.value=d.anisotropyMap,n(d.anisotropyMap,p.anisotropyMapTransform))),p.specularIntensity.value=d.specularIntensity,p.specularColor.value.copy(d.specularColor),d.specularColorMap&&(p.specularColorMap.value=d.specularColorMap,n(d.specularColorMap,p.specularColorMapTransform)),d.specularIntensityMap&&(p.specularIntensityMap.value=d.specularIntensityMap,n(d.specularIntensityMap,p.specularIntensityMapTransform))}function v(p,d){d.matcap&&(p.matcap.value=d.matcap)}function x(p,d){const b=e.get(d).light;p.referencePosition.value.setFromMatrixPosition(b.matrixWorld),p.nearDistance.value=b.shadow.camera.near,p.farDistance.value=b.shadow.camera.far}return{refreshFogUniforms:i,refreshMaterialUniforms:r}}function yA(t,e,n,i){let r={},s={},o=[];const a=t.getParameter(t.MAX_UNIFORM_BUFFER_BINDINGS);function l(b,S){const g=S.program;i.uniformBlockBinding(b,g)}function c(b,S){let g=r[b.id];g===void 0&&(v(b),g=u(b),r[b.id]=g,b.addEventListener("dispose",p));const O=S.program;i.updateUBOMapping(b,O);const R=e.render.frame;s[b.id]!==R&&(h(b),s[b.id]=R)}function u(b){const S=f();b.__bindingPointIndex=S;const g=t.createBuffer(),O=b.__size,R=b.usage;return t.bindBuffer(t.UNIFORM_BUFFER,g),t.bufferData(t.UNIFORM_BUFFER,O,R),t.bindBuffer(t.UNIFORM_BUFFER,null),t.bindBufferBase(t.UNIFORM_BUFFER,S,g),g}function f(){for(let b=0;b<a;b++)if(o.indexOf(b)===-1)return o.push(b),b;return console.error("THREE.WebGLRenderer: Maximum number of simultaneously usable uniforms groups reached."),0}function h(b){const S=r[b.id],g=b.uniforms,O=b.__cache;t.bindBuffer(t.UNIFORM_BUFFER,S);for(let R=0,D=g.length;R<D;R++){const I=Array.isArray(g[R])?g[R]:[g[R]];for(let T=0,E=I.length;T<E;T++){const L=I[T];if(m(L,R,T,O)===!0){const J=L.__offset,W=Array.isArray(L.value)?L.value:[L.value];let se=0;for(let ae=0;ae<W.length;ae++){const Z=W[ae],ee=x(Z);typeof Z=="number"||typeof Z=="boolean"?(L.__data[0]=Z,t.bufferSubData(t.UNIFORM_BUFFER,J+se,L.__data)):Z.isMatrix3?(L.__data[0]=Z.elements[0],L.__data[1]=Z.elements[1],L.__data[2]=Z.elements[2],L.__data[3]=0,L.__data[4]=Z.elements[3],L.__data[5]=Z.elements[4],L.__data[6]=Z.elements[5],L.__data[7]=0,L.__data[8]=Z.elements[6],L.__data[9]=Z.elements[7],L.__data[10]=Z.elements[8],L.__data[11]=0):(Z.toArray(L.__data,se),se+=ee.storage/Float32Array.BYTES_PER_ELEMENT)}t.bufferSubData(t.UNIFORM_BUFFER,J,L.__data)}}}t.bindBuffer(t.UNIFORM_BUFFER,null)}function m(b,S,g,O){const R=b.value,D=S+"_"+g;if(O[D]===void 0)return typeof R=="number"||typeof R=="boolean"?O[D]=R:O[D]=R.clone(),!0;{const I=O[D];if(typeof R=="number"||typeof R=="boolean"){if(I!==R)return O[D]=R,!0}else if(I.equals(R)===!1)return I.copy(R),!0}return!1}function v(b){const S=b.uniforms;let g=0;const O=16;for(let D=0,I=S.length;D<I;D++){const T=Array.isArray(S[D])?S[D]:[S[D]];for(let E=0,L=T.length;E<L;E++){const J=T[E],W=Array.isArray(J.value)?J.value:[J.value];for(let se=0,ae=W.length;se<ae;se++){const Z=W[se],ee=x(Z),V=g%O,pe=V%ee.boundary,ve=V+pe;g+=pe,ve!==0&&O-ve<ee.storage&&(g+=O-ve),J.__data=new Float32Array(ee.storage/Float32Array.BYTES_PER_ELEMENT),J.__offset=g,g+=ee.storage}}}const R=g%O;return R>0&&(g+=O-R),b.__size=g,b.__cache={},this}function x(b){const S={boundary:0,storage:0};return typeof b=="number"||typeof b=="boolean"?(S.boundary=4,S.storage=4):b.isVector2?(S.boundary=8,S.storage=8):b.isVector3||b.isColor?(S.boundary=16,S.storage=12):b.isVector4?(S.boundary=16,S.storage=16):b.isMatrix3?(S.boundary=48,S.storage=48):b.isMatrix4?(S.boundary=64,S.storage=64):b.isTexture?console.warn("THREE.WebGLRenderer: Texture samplers can not be part of an uniforms group."):console.warn("THREE.WebGLRenderer: Unsupported uniform value type.",b),S}function p(b){const S=b.target;S.removeEventListener("dispose",p);const g=o.indexOf(S.__bindingPointIndex);o.splice(g,1),t.deleteBuffer(r[S.id]),delete r[S.id],delete s[S.id]}function d(){for(const b in r)t.deleteBuffer(r[b]);o=[],r={},s={}}return{bind:l,update:c,dispose:d}}class MA{constructor(e={}){const{canvas:n=ly(),context:i=null,depth:r=!0,stencil:s=!1,alpha:o=!1,antialias:a=!1,premultipliedAlpha:l=!0,preserveDrawingBuffer:c=!1,powerPreference:u="default",failIfMajorPerformanceCaveat:f=!1,reverseDepthBuffer:h=!1}=e;this.isWebGLRenderer=!0;let m;if(i!==null){if(typeof WebGLRenderingContext<"u"&&i instanceof WebGLRenderingContext)throw new Error("THREE.WebGLRenderer: WebGL 1 is not supported since r163.");m=i.getContextAttributes().alpha}else m=o;const v=new Uint32Array(4),x=new Int32Array(4);let p=null,d=null;const b=[],S=[];this.domElement=n,this.debug={checkShaderErrors:!0,onShaderError:null},this.autoClear=!0,this.autoClearColor=!0,this.autoClearDepth=!0,this.autoClearStencil=!0,this.sortObjects=!0,this.clippingPlanes=[],this.localClippingEnabled=!1,this._outputColorSpace=cn,this.toneMapping=Ni,this.toneMappingExposure=1;const g=this;let O=!1,R=0,D=0,I=null,T=-1,E=null;const L=new Mt,J=new Mt;let W=null;const se=new lt(0);let ae=0,Z=n.width,ee=n.height,V=1,pe=null,ve=null;const Re=new Mt(0,0,Z,ee),Be=new Mt(0,0,Z,ee);let Ke=!1;const Q=new Nm;let fe=!1,Ee=!1;const _e=new wt,Fe=new wt,ze=new $,we=new Mt,A={background:null,fog:null,environment:null,overrideMaterial:null,isScene:!0};let P=!1;function k(){return I===null?V:1}let w=i;function te(M,B){return n.getContext(M,B)}try{const M={alpha:!0,depth:r,stencil:s,antialias:a,premultipliedAlpha:l,preserveDrawingBuffer:c,powerPreference:u,failIfMajorPerformanceCaveat:f};if("setAttribute"in n&&n.setAttribute("data-engine",`three.js r${xu}`),n.addEventListener("webglcontextlost",le,!1),n.addEventListener("webglcontextrestored",Ae,!1),n.addEventListener("webglcontextcreationerror",be,!1),w===null){const B="webgl2";if(w=te(B,M),w===null)throw te(B)?new Error("Error creating WebGL context with your selected attributes."):new Error("Error creating WebGL context.")}}catch(M){throw console.error("THREE.WebGLRenderer: "+M.message),M}let Y,re,q,ie,H,y,_,U,N,G,X,de,ue,ge,He,ce,ye,ke,Pe,Se,Je,We,dt,F;function Me(){Y=new wb(w),Y.init(),We=new dA(w,Y),re=new Sb(w,Y,e,We),q=new cA(w,Y),re.reverseDepthBuffer&&h&&q.buffers.depth.setReversed(!0),ie=new Pb(w),H=new jT,y=new fA(w,Y,q,H,re,We,ie),_=new Mb(g),U=new Ab(g),N=new Ny(w),dt=new vb(w,N),G=new Rb(w,N,ie,dt),X=new Lb(w,G,N,ie),Pe=new Db(w,re,y),ce=new yb(H),de=new qT(g,_,U,Y,re,dt,ce),ue=new SA(g,H),ge=new KT,He=new nA(Y),ke=new _b(g,_,U,q,X,m,l),ye=new aA(g,X,re),F=new yA(w,ie,re,q),Se=new xb(w,Y,ie),Je=new Cb(w,Y,ie),ie.programs=de.programs,g.capabilities=re,g.extensions=Y,g.properties=H,g.renderLists=ge,g.shadowMap=ye,g.state=q,g.info=ie}Me();const ne=new vA(g,w);this.xr=ne,this.getContext=function(){return w},this.getContextAttributes=function(){return w.getContextAttributes()},this.forceContextLoss=function(){const M=Y.get("WEBGL_lose_context");M&&M.loseContext()},this.forceContextRestore=function(){const M=Y.get("WEBGL_lose_context");M&&M.restoreContext()},this.getPixelRatio=function(){return V},this.setPixelRatio=function(M){M!==void 0&&(V=M,this.setSize(Z,ee,!1))},this.getSize=function(M){return M.set(Z,ee)},this.setSize=function(M,B,j=!0){if(ne.isPresenting){console.warn("THREE.WebGLRenderer: Can't change size while VR device is presenting.");return}Z=M,ee=B,n.width=Math.floor(M*V),n.height=Math.floor(B*V),j===!0&&(n.style.width=M+"px",n.style.height=B+"px"),this.setViewport(0,0,M,B)},this.getDrawingBufferSize=function(M){return M.set(Z*V,ee*V).floor()},this.setDrawingBufferSize=function(M,B,j){Z=M,ee=B,V=j,n.width=Math.floor(M*j),n.height=Math.floor(B*j),this.setViewport(0,0,M,B)},this.getCurrentViewport=function(M){return M.copy(L)},this.getViewport=function(M){return M.copy(Re)},this.setViewport=function(M,B,j,K){M.isVector4?Re.set(M.x,M.y,M.z,M.w):Re.set(M,B,j,K),q.viewport(L.copy(Re).multiplyScalar(V).round())},this.getScissor=function(M){return M.copy(Be)},this.setScissor=function(M,B,j,K){M.isVector4?Be.set(M.x,M.y,M.z,M.w):Be.set(M,B,j,K),q.scissor(J.copy(Be).multiplyScalar(V).round())},this.getScissorTest=function(){return Ke},this.setScissorTest=function(M){q.setScissorTest(Ke=M)},this.setOpaqueSort=function(M){pe=M},this.setTransparentSort=function(M){ve=M},this.getClearColor=function(M){return M.copy(ke.getClearColor())},this.setClearColor=function(){ke.setClearColor.apply(ke,arguments)},this.getClearAlpha=function(){return ke.getClearAlpha()},this.setClearAlpha=function(){ke.setClearAlpha.apply(ke,arguments)},this.clear=function(M=!0,B=!0,j=!0){let K=0;if(M){let z=!1;if(I!==null){const me=I.texture.format;z=me===Tu||me===bu||me===Eu}if(z){const me=I.texture.type,Te=me===pi||me===vr||me===Ys||me===es||me===yu||me===Mu,De=ke.getClearColor(),Le=ke.getClearAlpha(),Ge=De.r,qe=De.g,Ue=De.b;Te?(v[0]=Ge,v[1]=qe,v[2]=Ue,v[3]=Le,w.clearBufferuiv(w.COLOR,0,v)):(x[0]=Ge,x[1]=qe,x[2]=Ue,x[3]=Le,w.clearBufferiv(w.COLOR,0,x))}else K|=w.COLOR_BUFFER_BIT}B&&(K|=w.DEPTH_BUFFER_BIT),j&&(K|=w.STENCIL_BUFFER_BIT,this.state.buffers.stencil.setMask(4294967295)),w.clear(K)},this.clearColor=function(){this.clear(!0,!1,!1)},this.clearDepth=function(){this.clear(!1,!0,!1)},this.clearStencil=function(){this.clear(!1,!1,!0)},this.dispose=function(){n.removeEventListener("webglcontextlost",le,!1),n.removeEventListener("webglcontextrestored",Ae,!1),n.removeEventListener("webglcontextcreationerror",be,!1),ge.dispose(),He.dispose(),H.dispose(),_.dispose(),U.dispose(),X.dispose(),dt.dispose(),F.dispose(),de.dispose(),ne.dispose(),ne.removeEventListener("sessionstart",Bu),ne.removeEventListener("sessionend",zu),Wi.stop()};function le(M){M.preventDefault(),console.log("THREE.WebGLRenderer: Context Lost."),O=!0}function Ae(){console.log("THREE.WebGLRenderer: Context Restored."),O=!1;const M=ie.autoReset,B=ye.enabled,j=ye.autoUpdate,K=ye.needsUpdate,z=ye.type;Me(),ie.autoReset=M,ye.enabled=B,ye.autoUpdate=j,ye.needsUpdate=K,ye.type=z}function be(M){console.error("THREE.WebGLRenderer: A WebGL context could not be created. Reason: ",M.statusMessage)}function $e(M){const B=M.target;B.removeEventListener("dispose",$e),St(B)}function St(M){Ft(M),H.remove(M)}function Ft(M){const B=H.get(M).programs;B!==void 0&&(B.forEach(function(j){de.releaseProgram(j)}),M.isShaderMaterial&&de.releaseShaderCache(M))}this.renderBufferDirect=function(M,B,j,K,z,me){B===null&&(B=A);const Te=z.isMesh&&z.matrixWorld.determinant()<0,De=lg(M,B,j,K,z);q.setMaterial(K,Te);let Le=j.index,Ge=1;if(K.wireframe===!0){if(Le=G.getWireframeAttribute(j),Le===void 0)return;Ge=2}const qe=j.drawRange,Ue=j.attributes.position;let tt=qe.start*Ge,ht=(qe.start+qe.count)*Ge;me!==null&&(tt=Math.max(tt,me.start*Ge),ht=Math.min(ht,(me.start+me.count)*Ge)),Le!==null?(tt=Math.max(tt,0),ht=Math.min(ht,Le.count)):Ue!=null&&(tt=Math.max(tt,0),ht=Math.min(ht,Ue.count));const mt=ht-tt;if(mt<0||mt===1/0)return;dt.setup(z,K,De,j,Le);let qt,rt=Se;if(Le!==null&&(qt=N.get(Le),rt=Je,rt.setIndex(qt)),z.isMesh)K.wireframe===!0?(q.setLineWidth(K.wireframeLinewidth*k()),rt.setMode(w.LINES)):rt.setMode(w.TRIANGLES);else if(z.isLine){let Oe=K.linewidth;Oe===void 0&&(Oe=1),q.setLineWidth(Oe*k()),z.isLineSegments?rt.setMode(w.LINES):z.isLineLoop?rt.setMode(w.LINE_LOOP):rt.setMode(w.LINE_STRIP)}else z.isPoints?rt.setMode(w.POINTS):z.isSprite&&rt.setMode(w.TRIANGLES);if(z.isBatchedMesh)if(z._multiDrawInstances!==null)rt.renderMultiDrawInstances(z._multiDrawStarts,z._multiDrawCounts,z._multiDrawCount,z._multiDrawInstances);else if(Y.get("WEBGL_multi_draw"))rt.renderMultiDraw(z._multiDrawStarts,z._multiDrawCounts,z._multiDrawCount);else{const Oe=z._multiDrawStarts,Xn=z._multiDrawCounts,st=z._multiDrawCount,mn=Le?N.get(Le).bytesPerElement:1,Er=H.get(K).currentProgram.getUniforms();for(let Qt=0;Qt<st;Qt++)Er.setValue(w,"_gl_DrawID",Qt),rt.render(Oe[Qt]/mn,Xn[Qt])}else if(z.isInstancedMesh)rt.renderInstances(tt,mt,z.count);else if(j.isInstancedBufferGeometry){const Oe=j._maxInstanceCount!==void 0?j._maxInstanceCount:1/0,Xn=Math.min(j.instanceCount,Oe);rt.renderInstances(tt,mt,Xn)}else rt.render(tt,mt)};function ot(M,B,j){M.transparent===!0&&M.side===ii&&M.forceSinglePass===!1?(M.side=Zt,M.needsUpdate=!0,fo(M,B,j),M.side=Hi,M.needsUpdate=!0,fo(M,B,j),M.side=ii):fo(M,B,j)}this.compile=function(M,B,j=null){j===null&&(j=M),d=He.get(j),d.init(B),S.push(d),j.traverseVisible(function(z){z.isLight&&z.layers.test(B.layers)&&(d.pushLight(z),z.castShadow&&d.pushShadow(z))}),M!==j&&M.traverseVisible(function(z){z.isLight&&z.layers.test(B.layers)&&(d.pushLight(z),z.castShadow&&d.pushShadow(z))}),d.setupLights();const K=new Set;return M.traverse(function(z){if(!(z.isMesh||z.isPoints||z.isLine||z.isSprite))return;const me=z.material;if(me)if(Array.isArray(me))for(let Te=0;Te<me.length;Te++){const De=me[Te];ot(De,j,z),K.add(De)}else ot(me,j,z),K.add(me)}),S.pop(),d=null,K},this.compileAsync=function(M,B,j=null){const K=this.compile(M,B,j);return new Promise(z=>{function me(){if(K.forEach(function(Te){H.get(Te).currentProgram.isReady()&&K.delete(Te)}),K.size===0){z(M);return}setTimeout(me,10)}Y.get("KHR_parallel_shader_compile")!==null?me():setTimeout(me,10)})};let pn=null;function Wn(M){pn&&pn(M)}function Bu(){Wi.stop()}function zu(){Wi.start()}const Wi=new Fm;Wi.setAnimationLoop(Wn),typeof self<"u"&&Wi.setContext(self),this.setAnimationLoop=function(M){pn=M,ne.setAnimationLoop(M),M===null?Wi.stop():Wi.start()},ne.addEventListener("sessionstart",Bu),ne.addEventListener("sessionend",zu),this.render=function(M,B){if(B!==void 0&&B.isCamera!==!0){console.error("THREE.WebGLRenderer.render: camera is not an instance of THREE.Camera.");return}if(O===!0)return;if(M.matrixWorldAutoUpdate===!0&&M.updateMatrixWorld(),B.parent===null&&B.matrixWorldAutoUpdate===!0&&B.updateMatrixWorld(),ne.enabled===!0&&ne.isPresenting===!0&&(ne.cameraAutoUpdate===!0&&ne.updateCamera(B),B=ne.getCamera()),M.isScene===!0&&M.onBeforeRender(g,M,B,I),d=He.get(M,S.length),d.init(B),S.push(d),Fe.multiplyMatrices(B.projectionMatrix,B.matrixWorldInverse),Q.setFromProjectionMatrix(Fe),Ee=this.localClippingEnabled,fe=ce.init(this.clippingPlanes,Ee),p=ge.get(M,b.length),p.init(),b.push(p),ne.enabled===!0&&ne.isPresenting===!0){const me=g.xr.getDepthSensingMesh();me!==null&&za(me,B,-1/0,g.sortObjects)}za(M,B,0,g.sortObjects),p.finish(),g.sortObjects===!0&&p.sort(pe,ve),P=ne.enabled===!1||ne.isPresenting===!1||ne.hasDepthSensing()===!1,P&&ke.addToRenderList(p,M),this.info.render.frame++,fe===!0&&ce.beginShadows();const j=d.state.shadowsArray;ye.render(j,M,B),fe===!0&&ce.endShadows(),this.info.autoReset===!0&&this.info.reset();const K=p.opaque,z=p.transmissive;if(d.setupLights(),B.isArrayCamera){const me=B.cameras;if(z.length>0)for(let Te=0,De=me.length;Te<De;Te++){const Le=me[Te];ku(K,z,M,Le)}P&&ke.render(M);for(let Te=0,De=me.length;Te<De;Te++){const Le=me[Te];Hu(p,M,Le,Le.viewport)}}else z.length>0&&ku(K,z,M,B),P&&ke.render(M),Hu(p,M,B);I!==null&&(y.updateMultisampleRenderTarget(I),y.updateRenderTargetMipmap(I)),M.isScene===!0&&M.onAfterRender(g,M,B),dt.resetDefaultState(),T=-1,E=null,S.pop(),S.length>0?(d=S[S.length-1],fe===!0&&ce.setGlobalState(g.clippingPlanes,d.state.camera)):d=null,b.pop(),b.length>0?p=b[b.length-1]:p=null};function za(M,B,j,K){if(M.visible===!1)return;if(M.layers.test(B.layers)){if(M.isGroup)j=M.renderOrder;else if(M.isLOD)M.autoUpdate===!0&&M.update(B);else if(M.isLight)d.pushLight(M),M.castShadow&&d.pushShadow(M);else if(M.isSprite){if(!M.frustumCulled||Q.intersectsSprite(M)){K&&we.setFromMatrixPosition(M.matrixWorld).applyMatrix4(Fe);const Te=X.update(M),De=M.material;De.visible&&p.push(M,Te,De,j,we.z,null)}}else if((M.isMesh||M.isLine||M.isPoints)&&(!M.frustumCulled||Q.intersectsObject(M))){const Te=X.update(M),De=M.material;if(K&&(M.boundingSphere!==void 0?(M.boundingSphere===null&&M.computeBoundingSphere(),we.copy(M.boundingSphere.center)):(Te.boundingSphere===null&&Te.computeBoundingSphere(),we.copy(Te.boundingSphere.center)),we.applyMatrix4(M.matrixWorld).applyMatrix4(Fe)),Array.isArray(De)){const Le=Te.groups;for(let Ge=0,qe=Le.length;Ge<qe;Ge++){const Ue=Le[Ge],tt=De[Ue.materialIndex];tt&&tt.visible&&p.push(M,Te,tt,j,we.z,Ue)}}else De.visible&&p.push(M,Te,De,j,we.z,null)}}const me=M.children;for(let Te=0,De=me.length;Te<De;Te++)za(me[Te],B,j,K)}function Hu(M,B,j,K){const z=M.opaque,me=M.transmissive,Te=M.transparent;d.setupLightsView(j),fe===!0&&ce.setGlobalState(g.clippingPlanes,j),K&&q.viewport(L.copy(K)),z.length>0&&uo(z,B,j),me.length>0&&uo(me,B,j),Te.length>0&&uo(Te,B,j),q.buffers.depth.setTest(!0),q.buffers.depth.setMask(!0),q.buffers.color.setMask(!0),q.setPolygonOffset(!1)}function ku(M,B,j,K){if((j.isScene===!0?j.overrideMaterial:null)!==null)return;d.state.transmissionRenderTarget[K.id]===void 0&&(d.state.transmissionRenderTarget[K.id]=new xr(1,1,{generateMipmaps:!0,type:Y.has("EXT_color_buffer_half_float")||Y.has("EXT_color_buffer_float")?so:pi,minFilter:cr,samples:4,stencilBuffer:s,resolveDepthBuffer:!1,resolveStencilBuffer:!1,colorSpace:et.workingColorSpace}));const me=d.state.transmissionRenderTarget[K.id],Te=K.viewport||L;me.setSize(Te.z,Te.w);const De=g.getRenderTarget();g.setRenderTarget(me),g.getClearColor(se),ae=g.getClearAlpha(),ae<1&&g.setClearColor(16777215,.5),g.clear(),P&&ke.render(j);const Le=g.toneMapping;g.toneMapping=Ni;const Ge=K.viewport;if(K.viewport!==void 0&&(K.viewport=void 0),d.setupLightsView(K),fe===!0&&ce.setGlobalState(g.clippingPlanes,K),uo(M,j,K),y.updateMultisampleRenderTarget(me),y.updateRenderTargetMipmap(me),Y.has("WEBGL_multisampled_render_to_texture")===!1){let qe=!1;for(let Ue=0,tt=B.length;Ue<tt;Ue++){const ht=B[Ue],mt=ht.object,qt=ht.geometry,rt=ht.material,Oe=ht.group;if(rt.side===ii&&mt.layers.test(K.layers)){const Xn=rt.side;rt.side=Zt,rt.needsUpdate=!0,Vu(mt,j,K,qt,rt,Oe),rt.side=Xn,rt.needsUpdate=!0,qe=!0}}qe===!0&&(y.updateMultisampleRenderTarget(me),y.updateRenderTargetMipmap(me))}g.setRenderTarget(De),g.setClearColor(se,ae),Ge!==void 0&&(K.viewport=Ge),g.toneMapping=Le}function uo(M,B,j){const K=B.isScene===!0?B.overrideMaterial:null;for(let z=0,me=M.length;z<me;z++){const Te=M[z],De=Te.object,Le=Te.geometry,Ge=K===null?Te.material:K,qe=Te.group;De.layers.test(j.layers)&&Vu(De,B,j,Le,Ge,qe)}}function Vu(M,B,j,K,z,me){M.onBeforeRender(g,B,j,K,z,me),M.modelViewMatrix.multiplyMatrices(j.matrixWorldInverse,M.matrixWorld),M.normalMatrix.getNormalMatrix(M.modelViewMatrix),z.onBeforeRender(g,B,j,K,M,me),z.transparent===!0&&z.side===ii&&z.forceSinglePass===!1?(z.side=Zt,z.needsUpdate=!0,g.renderBufferDirect(j,B,K,z,M,me),z.side=Hi,z.needsUpdate=!0,g.renderBufferDirect(j,B,K,z,M,me),z.side=ii):g.renderBufferDirect(j,B,K,z,M,me),M.onAfterRender(g,B,j,K,z,me)}function fo(M,B,j){B.isScene!==!0&&(B=A);const K=H.get(M),z=d.state.lights,me=d.state.shadowsArray,Te=z.state.version,De=de.getParameters(M,z.state,me,B,j),Le=de.getProgramCacheKey(De);let Ge=K.programs;K.environment=M.isMeshStandardMaterial?B.environment:null,K.fog=B.fog,K.envMap=(M.isMeshStandardMaterial?U:_).get(M.envMap||K.environment),K.envMapRotation=K.environment!==null&&M.envMap===null?B.environmentRotation:M.envMapRotation,Ge===void 0&&(M.addEventListener("dispose",$e),Ge=new Map,K.programs=Ge);let qe=Ge.get(Le);if(qe!==void 0){if(K.currentProgram===qe&&K.lightsStateVersion===Te)return Wu(M,De),qe}else De.uniforms=de.getUniforms(M),M.onBeforeCompile(De,g),qe=de.acquireProgram(De,Le),Ge.set(Le,qe),K.uniforms=De.uniforms;const Ue=K.uniforms;return(!M.isShaderMaterial&&!M.isRawShaderMaterial||M.clipping===!0)&&(Ue.clippingPlanes=ce.uniform),Wu(M,De),K.needsLights=ug(M),K.lightsStateVersion=Te,K.needsLights&&(Ue.ambientLightColor.value=z.state.ambient,Ue.lightProbe.value=z.state.probe,Ue.directionalLights.value=z.state.directional,Ue.directionalLightShadows.value=z.state.directionalShadow,Ue.spotLights.value=z.state.spot,Ue.spotLightShadows.value=z.state.spotShadow,Ue.rectAreaLights.value=z.state.rectArea,Ue.ltc_1.value=z.state.rectAreaLTC1,Ue.ltc_2.value=z.state.rectAreaLTC2,Ue.pointLights.value=z.state.point,Ue.pointLightShadows.value=z.state.pointShadow,Ue.hemisphereLights.value=z.state.hemi,Ue.directionalShadowMap.value=z.state.directionalShadowMap,Ue.directionalShadowMatrix.value=z.state.directionalShadowMatrix,Ue.spotShadowMap.value=z.state.spotShadowMap,Ue.spotLightMatrix.value=z.state.spotLightMatrix,Ue.spotLightMap.value=z.state.spotLightMap,Ue.pointShadowMap.value=z.state.pointShadowMap,Ue.pointShadowMatrix.value=z.state.pointShadowMatrix),K.currentProgram=qe,K.uniformsList=null,qe}function Gu(M){if(M.uniformsList===null){const B=M.currentProgram.getUniforms();M.uniformsList=na.seqWithValue(B.seq,M.uniforms)}return M.uniformsList}function Wu(M,B){const j=H.get(M);j.outputColorSpace=B.outputColorSpace,j.batching=B.batching,j.batchingColor=B.batchingColor,j.instancing=B.instancing,j.instancingColor=B.instancingColor,j.instancingMorph=B.instancingMorph,j.skinning=B.skinning,j.morphTargets=B.morphTargets,j.morphNormals=B.morphNormals,j.morphColors=B.morphColors,j.morphTargetsCount=B.morphTargetsCount,j.numClippingPlanes=B.numClippingPlanes,j.numIntersection=B.numClipIntersection,j.vertexAlphas=B.vertexAlphas,j.vertexTangents=B.vertexTangents,j.toneMapping=B.toneMapping}function lg(M,B,j,K,z){B.isScene!==!0&&(B=A),y.resetTextureUnits();const me=B.fog,Te=K.isMeshStandardMaterial?B.environment:null,De=I===null?g.outputColorSpace:I.isXRRenderTarget===!0?I.texture.colorSpace:cs,Le=(K.isMeshStandardMaterial?U:_).get(K.envMap||Te),Ge=K.vertexColors===!0&&!!j.attributes.color&&j.attributes.color.itemSize===4,qe=!!j.attributes.tangent&&(!!K.normalMap||K.anisotropy>0),Ue=!!j.morphAttributes.position,tt=!!j.morphAttributes.normal,ht=!!j.morphAttributes.color;let mt=Ni;K.toneMapped&&(I===null||I.isXRRenderTarget===!0)&&(mt=g.toneMapping);const qt=j.morphAttributes.position||j.morphAttributes.normal||j.morphAttributes.color,rt=qt!==void 0?qt.length:0,Oe=H.get(K),Xn=d.state.lights;if(fe===!0&&(Ee===!0||M!==E)){const an=M===E&&K.id===T;ce.setState(K,M,an)}let st=!1;K.version===Oe.__version?(Oe.needsLights&&Oe.lightsStateVersion!==Xn.state.version||Oe.outputColorSpace!==De||z.isBatchedMesh&&Oe.batching===!1||!z.isBatchedMesh&&Oe.batching===!0||z.isBatchedMesh&&Oe.batchingColor===!0&&z.colorTexture===null||z.isBatchedMesh&&Oe.batchingColor===!1&&z.colorTexture!==null||z.isInstancedMesh&&Oe.instancing===!1||!z.isInstancedMesh&&Oe.instancing===!0||z.isSkinnedMesh&&Oe.skinning===!1||!z.isSkinnedMesh&&Oe.skinning===!0||z.isInstancedMesh&&Oe.instancingColor===!0&&z.instanceColor===null||z.isInstancedMesh&&Oe.instancingColor===!1&&z.instanceColor!==null||z.isInstancedMesh&&Oe.instancingMorph===!0&&z.morphTexture===null||z.isInstancedMesh&&Oe.instancingMorph===!1&&z.morphTexture!==null||Oe.envMap!==Le||K.fog===!0&&Oe.fog!==me||Oe.numClippingPlanes!==void 0&&(Oe.numClippingPlanes!==ce.numPlanes||Oe.numIntersection!==ce.numIntersection)||Oe.vertexAlphas!==Ge||Oe.vertexTangents!==qe||Oe.morphTargets!==Ue||Oe.morphNormals!==tt||Oe.morphColors!==ht||Oe.toneMapping!==mt||Oe.morphTargetsCount!==rt)&&(st=!0):(st=!0,Oe.__version=K.version);let mn=Oe.currentProgram;st===!0&&(mn=fo(K,B,z));let Er=!1,Qt=!1,ps=!1;const gt=mn.getUniforms(),Rn=Oe.uniforms;if(q.useProgram(mn.program)&&(Er=!0,Qt=!0,ps=!0),K.id!==T&&(T=K.id,Qt=!0),Er||E!==M){q.buffers.depth.getReversed()?(_e.copy(M.projectionMatrix),uy(_e),fy(_e),gt.setValue(w,"projectionMatrix",_e)):gt.setValue(w,"projectionMatrix",M.projectionMatrix),gt.setValue(w,"viewMatrix",M.matrixWorldInverse);const yi=gt.map.cameraPosition;yi!==void 0&&yi.setValue(w,ze.setFromMatrixPosition(M.matrixWorld)),re.logarithmicDepthBuffer&&gt.setValue(w,"logDepthBufFC",2/(Math.log(M.far+1)/Math.LN2)),(K.isMeshPhongMaterial||K.isMeshToonMaterial||K.isMeshLambertMaterial||K.isMeshBasicMaterial||K.isMeshStandardMaterial||K.isShaderMaterial)&&gt.setValue(w,"isOrthographic",M.isOrthographicCamera===!0),E!==M&&(E=M,Qt=!0,ps=!0)}if(z.isSkinnedMesh){gt.setOptional(w,z,"bindMatrix"),gt.setOptional(w,z,"bindMatrixInverse");const an=z.skeleton;an&&(an.boneTexture===null&&an.computeBoneTexture(),gt.setValue(w,"boneTexture",an.boneTexture,y))}z.isBatchedMesh&&(gt.setOptional(w,z,"batchingTexture"),gt.setValue(w,"batchingTexture",z._matricesTexture,y),gt.setOptional(w,z,"batchingIdTexture"),gt.setValue(w,"batchingIdTexture",z._indirectTexture,y),gt.setOptional(w,z,"batchingColorTexture"),z._colorsTexture!==null&&gt.setValue(w,"batchingColorTexture",z._colorsTexture,y));const ms=j.morphAttributes;if((ms.position!==void 0||ms.normal!==void 0||ms.color!==void 0)&&Pe.update(z,j,mn),(Qt||Oe.receiveShadow!==z.receiveShadow)&&(Oe.receiveShadow=z.receiveShadow,gt.setValue(w,"receiveShadow",z.receiveShadow)),K.isMeshGouraudMaterial&&K.envMap!==null&&(Rn.envMap.value=Le,Rn.flipEnvMap.value=Le.isCubeTexture&&Le.isRenderTargetTexture===!1?-1:1),K.isMeshStandardMaterial&&K.envMap===null&&B.environment!==null&&(Rn.envMapIntensity.value=B.environmentIntensity),Qt&&(gt.setValue(w,"toneMappingExposure",g.toneMappingExposure),Oe.needsLights&&cg(Rn,ps),me&&K.fog===!0&&ue.refreshFogUniforms(Rn,me),ue.refreshMaterialUniforms(Rn,K,V,ee,d.state.transmissionRenderTarget[M.id]),na.upload(w,Gu(Oe),Rn,y)),K.isShaderMaterial&&K.uniformsNeedUpdate===!0&&(na.upload(w,Gu(Oe),Rn,y),K.uniformsNeedUpdate=!1),K.isSpriteMaterial&&gt.setValue(w,"center",z.center),gt.setValue(w,"modelViewMatrix",z.modelViewMatrix),gt.setValue(w,"normalMatrix",z.normalMatrix),gt.setValue(w,"modelMatrix",z.matrixWorld),K.isShaderMaterial||K.isRawShaderMaterial){const an=K.uniformsGroups;for(let yi=0,Mi=an.length;yi<Mi;yi++){const Xu=an[yi];F.update(Xu,mn),F.bind(Xu,mn)}}return mn}function cg(M,B){M.ambientLightColor.needsUpdate=B,M.lightProbe.needsUpdate=B,M.directionalLights.needsUpdate=B,M.directionalLightShadows.needsUpdate=B,M.pointLights.needsUpdate=B,M.pointLightShadows.needsUpdate=B,M.spotLights.needsUpdate=B,M.spotLightShadows.needsUpdate=B,M.rectAreaLights.needsUpdate=B,M.hemisphereLights.needsUpdate=B}function ug(M){return M.isMeshLambertMaterial||M.isMeshToonMaterial||M.isMeshPhongMaterial||M.isMeshStandardMaterial||M.isShadowMaterial||M.isShaderMaterial&&M.lights===!0}this.getActiveCubeFace=function(){return R},this.getActiveMipmapLevel=function(){return D},this.getRenderTarget=function(){return I},this.setRenderTargetTextures=function(M,B,j){H.get(M.texture).__webglTexture=B,H.get(M.depthTexture).__webglTexture=j;const K=H.get(M);K.__hasExternalTextures=!0,K.__autoAllocateDepthBuffer=j===void 0,K.__autoAllocateDepthBuffer||Y.has("WEBGL_multisampled_render_to_texture")===!0&&(console.warn("THREE.WebGLRenderer: Render-to-texture extension was disabled because an external texture was provided"),K.__useRenderToTexture=!1)},this.setRenderTargetFramebuffer=function(M,B){const j=H.get(M);j.__webglFramebuffer=B,j.__useDefaultFramebuffer=B===void 0},this.setRenderTarget=function(M,B=0,j=0){I=M,R=B,D=j;let K=!0,z=null,me=!1,Te=!1;if(M){const Le=H.get(M);if(Le.__useDefaultFramebuffer!==void 0)q.bindFramebuffer(w.FRAMEBUFFER,null),K=!1;else if(Le.__webglFramebuffer===void 0)y.setupRenderTarget(M);else if(Le.__hasExternalTextures)y.rebindTextures(M,H.get(M.texture).__webglTexture,H.get(M.depthTexture).__webglTexture);else if(M.depthBuffer){const Ue=M.depthTexture;if(Le.__boundDepthTexture!==Ue){if(Ue!==null&&H.has(Ue)&&(M.width!==Ue.image.width||M.height!==Ue.image.height))throw new Error("WebGLRenderTarget: Attached DepthTexture is initialized to the incorrect size.");y.setupDepthRenderbuffer(M)}}const Ge=M.texture;(Ge.isData3DTexture||Ge.isDataArrayTexture||Ge.isCompressedArrayTexture)&&(Te=!0);const qe=H.get(M).__webglFramebuffer;M.isWebGLCubeRenderTarget?(Array.isArray(qe[B])?z=qe[B][j]:z=qe[B],me=!0):M.samples>0&&y.useMultisampledRTT(M)===!1?z=H.get(M).__webglMultisampledFramebuffer:Array.isArray(qe)?z=qe[j]:z=qe,L.copy(M.viewport),J.copy(M.scissor),W=M.scissorTest}else L.copy(Re).multiplyScalar(V).floor(),J.copy(Be).multiplyScalar(V).floor(),W=Ke;if(q.bindFramebuffer(w.FRAMEBUFFER,z)&&K&&q.drawBuffers(M,z),q.viewport(L),q.scissor(J),q.setScissorTest(W),me){const Le=H.get(M.texture);w.framebufferTexture2D(w.FRAMEBUFFER,w.COLOR_ATTACHMENT0,w.TEXTURE_CUBE_MAP_POSITIVE_X+B,Le.__webglTexture,j)}else if(Te){const Le=H.get(M.texture),Ge=B||0;w.framebufferTextureLayer(w.FRAMEBUFFER,w.COLOR_ATTACHMENT0,Le.__webglTexture,j||0,Ge)}T=-1},this.readRenderTargetPixels=function(M,B,j,K,z,me,Te){if(!(M&&M.isWebGLRenderTarget)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");return}let De=H.get(M).__webglFramebuffer;if(M.isWebGLCubeRenderTarget&&Te!==void 0&&(De=De[Te]),De){q.bindFramebuffer(w.FRAMEBUFFER,De);try{const Le=M.texture,Ge=Le.format,qe=Le.type;if(!re.textureFormatReadable(Ge)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in RGBA or implementation defined format.");return}if(!re.textureTypeReadable(qe)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in UnsignedByteType or implementation defined type.");return}B>=0&&B<=M.width-K&&j>=0&&j<=M.height-z&&w.readPixels(B,j,K,z,We.convert(Ge),We.convert(qe),me)}finally{const Le=I!==null?H.get(I).__webglFramebuffer:null;q.bindFramebuffer(w.FRAMEBUFFER,Le)}}},this.readRenderTargetPixelsAsync=async function(M,B,j,K,z,me,Te){if(!(M&&M.isWebGLRenderTarget))throw new Error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");let De=H.get(M).__webglFramebuffer;if(M.isWebGLCubeRenderTarget&&Te!==void 0&&(De=De[Te]),De){const Le=M.texture,Ge=Le.format,qe=Le.type;if(!re.textureFormatReadable(Ge))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in RGBA or implementation defined format.");if(!re.textureTypeReadable(qe))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in UnsignedByteType or implementation defined type.");if(B>=0&&B<=M.width-K&&j>=0&&j<=M.height-z){q.bindFramebuffer(w.FRAMEBUFFER,De);const Ue=w.createBuffer();w.bindBuffer(w.PIXEL_PACK_BUFFER,Ue),w.bufferData(w.PIXEL_PACK_BUFFER,me.byteLength,w.STREAM_READ),w.readPixels(B,j,K,z,We.convert(Ge),We.convert(qe),0);const tt=I!==null?H.get(I).__webglFramebuffer:null;q.bindFramebuffer(w.FRAMEBUFFER,tt);const ht=w.fenceSync(w.SYNC_GPU_COMMANDS_COMPLETE,0);return w.flush(),await cy(w,ht,4),w.bindBuffer(w.PIXEL_PACK_BUFFER,Ue),w.getBufferSubData(w.PIXEL_PACK_BUFFER,0,me),w.deleteBuffer(Ue),w.deleteSync(ht),me}else throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: requested read bounds are out of range.")}},this.copyFramebufferToTexture=function(M,B=null,j=0){M.isTexture!==!0&&(Ps("WebGLRenderer: copyFramebufferToTexture function signature has changed."),B=arguments[0]||null,M=arguments[1]);const K=Math.pow(2,-j),z=Math.floor(M.image.width*K),me=Math.floor(M.image.height*K),Te=B!==null?B.x:0,De=B!==null?B.y:0;y.setTexture2D(M,0),w.copyTexSubImage2D(w.TEXTURE_2D,j,0,0,Te,De,z,me),q.unbindTexture()},this.copyTextureToTexture=function(M,B,j=null,K=null,z=0){M.isTexture!==!0&&(Ps("WebGLRenderer: copyTextureToTexture function signature has changed."),K=arguments[0]||null,M=arguments[1],B=arguments[2],z=arguments[3]||0,j=null);let me,Te,De,Le,Ge,qe,Ue,tt,ht;const mt=M.isCompressedTexture?M.mipmaps[z]:M.image;j!==null?(me=j.max.x-j.min.x,Te=j.max.y-j.min.y,De=j.isBox3?j.max.z-j.min.z:1,Le=j.min.x,Ge=j.min.y,qe=j.isBox3?j.min.z:0):(me=mt.width,Te=mt.height,De=mt.depth||1,Le=0,Ge=0,qe=0),K!==null?(Ue=K.x,tt=K.y,ht=K.z):(Ue=0,tt=0,ht=0);const qt=We.convert(B.format),rt=We.convert(B.type);let Oe;B.isData3DTexture?(y.setTexture3D(B,0),Oe=w.TEXTURE_3D):B.isDataArrayTexture||B.isCompressedArrayTexture?(y.setTexture2DArray(B,0),Oe=w.TEXTURE_2D_ARRAY):(y.setTexture2D(B,0),Oe=w.TEXTURE_2D),w.pixelStorei(w.UNPACK_FLIP_Y_WEBGL,B.flipY),w.pixelStorei(w.UNPACK_PREMULTIPLY_ALPHA_WEBGL,B.premultiplyAlpha),w.pixelStorei(w.UNPACK_ALIGNMENT,B.unpackAlignment);const Xn=w.getParameter(w.UNPACK_ROW_LENGTH),st=w.getParameter(w.UNPACK_IMAGE_HEIGHT),mn=w.getParameter(w.UNPACK_SKIP_PIXELS),Er=w.getParameter(w.UNPACK_SKIP_ROWS),Qt=w.getParameter(w.UNPACK_SKIP_IMAGES);w.pixelStorei(w.UNPACK_ROW_LENGTH,mt.width),w.pixelStorei(w.UNPACK_IMAGE_HEIGHT,mt.height),w.pixelStorei(w.UNPACK_SKIP_PIXELS,Le),w.pixelStorei(w.UNPACK_SKIP_ROWS,Ge),w.pixelStorei(w.UNPACK_SKIP_IMAGES,qe);const ps=M.isDataArrayTexture||M.isData3DTexture,gt=B.isDataArrayTexture||B.isData3DTexture;if(M.isRenderTargetTexture||M.isDepthTexture){const Rn=H.get(M),ms=H.get(B),an=H.get(Rn.__renderTarget),yi=H.get(ms.__renderTarget);q.bindFramebuffer(w.READ_FRAMEBUFFER,an.__webglFramebuffer),q.bindFramebuffer(w.DRAW_FRAMEBUFFER,yi.__webglFramebuffer);for(let Mi=0;Mi<De;Mi++)ps&&w.framebufferTextureLayer(w.READ_FRAMEBUFFER,w.COLOR_ATTACHMENT0,H.get(M).__webglTexture,z,qe+Mi),M.isDepthTexture?(gt&&w.framebufferTextureLayer(w.DRAW_FRAMEBUFFER,w.COLOR_ATTACHMENT0,H.get(B).__webglTexture,z,ht+Mi),w.blitFramebuffer(Le,Ge,me,Te,Ue,tt,me,Te,w.DEPTH_BUFFER_BIT,w.NEAREST)):gt?w.copyTexSubImage3D(Oe,z,Ue,tt,ht+Mi,Le,Ge,me,Te):w.copyTexSubImage2D(Oe,z,Ue,tt,ht+Mi,Le,Ge,me,Te);q.bindFramebuffer(w.READ_FRAMEBUFFER,null),q.bindFramebuffer(w.DRAW_FRAMEBUFFER,null)}else gt?M.isDataTexture||M.isData3DTexture?w.texSubImage3D(Oe,z,Ue,tt,ht,me,Te,De,qt,rt,mt.data):B.isCompressedArrayTexture?w.compressedTexSubImage3D(Oe,z,Ue,tt,ht,me,Te,De,qt,mt.data):w.texSubImage3D(Oe,z,Ue,tt,ht,me,Te,De,qt,rt,mt):M.isDataTexture?w.texSubImage2D(w.TEXTURE_2D,z,Ue,tt,me,Te,qt,rt,mt.data):M.isCompressedTexture?w.compressedTexSubImage2D(w.TEXTURE_2D,z,Ue,tt,mt.width,mt.height,qt,mt.data):w.texSubImage2D(w.TEXTURE_2D,z,Ue,tt,me,Te,qt,rt,mt);w.pixelStorei(w.UNPACK_ROW_LENGTH,Xn),w.pixelStorei(w.UNPACK_IMAGE_HEIGHT,st),w.pixelStorei(w.UNPACK_SKIP_PIXELS,mn),w.pixelStorei(w.UNPACK_SKIP_ROWS,Er),w.pixelStorei(w.UNPACK_SKIP_IMAGES,Qt),z===0&&B.generateMipmaps&&w.generateMipmap(Oe),q.unbindTexture()},this.copyTextureToTexture3D=function(M,B,j=null,K=null,z=0){return M.isTexture!==!0&&(Ps("WebGLRenderer: copyTextureToTexture3D function signature has changed."),j=arguments[0]||null,K=arguments[1]||null,M=arguments[2],B=arguments[3],z=arguments[4]||0),Ps('WebGLRenderer: copyTextureToTexture3D function has been deprecated. Use "copyTextureToTexture" instead.'),this.copyTextureToTexture(M,B,j,K,z)},this.initRenderTarget=function(M){H.get(M).__webglFramebuffer===void 0&&y.setupRenderTarget(M)},this.initTexture=function(M){M.isCubeTexture?y.setTextureCube(M,0):M.isData3DTexture?y.setTexture3D(M,0):M.isDataArrayTexture||M.isCompressedArrayTexture?y.setTexture2DArray(M,0):y.setTexture2D(M,0),q.unbindTexture()},this.resetState=function(){R=0,D=0,I=null,q.reset(),dt.reset()},typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}get coordinateSystem(){return oi}get outputColorSpace(){return this._outputColorSpace}set outputColorSpace(e){this._outputColorSpace=e;const n=this.getContext();n.drawingBufferColorspace=et._getDrawingBufferColorSpace(e),n.unpackColorSpace=et._getUnpackColorSpace()}}class EA extends sn{constructor(){super(),this.isScene=!0,this.type="Scene",this.background=null,this.environment=null,this.fog=null,this.backgroundBlurriness=0,this.backgroundIntensity=1,this.backgroundRotation=new mi,this.environmentIntensity=1,this.environmentRotation=new mi,this.overrideMaterial=null,typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}copy(e,n){return super.copy(e,n),e.background!==null&&(this.background=e.background.clone()),e.environment!==null&&(this.environment=e.environment.clone()),e.fog!==null&&(this.fog=e.fog.clone()),this.backgroundBlurriness=e.backgroundBlurriness,this.backgroundIntensity=e.backgroundIntensity,this.backgroundRotation.copy(e.backgroundRotation),this.environmentIntensity=e.environmentIntensity,this.environmentRotation.copy(e.environmentRotation),e.overrideMaterial!==null&&(this.overrideMaterial=e.overrideMaterial.clone()),this.matrixAutoUpdate=e.matrixAutoUpdate,this}toJSON(e){const n=super.toJSON(e);return this.fog!==null&&(n.object.fog=this.fog.toJSON()),this.backgroundBlurriness>0&&(n.object.backgroundBlurriness=this.backgroundBlurriness),this.backgroundIntensity!==1&&(n.object.backgroundIntensity=this.backgroundIntensity),n.object.backgroundRotation=this.backgroundRotation.toArray(),this.environmentIntensity!==1&&(n.object.environmentIntensity=this.environmentIntensity),n.object.environmentRotation=this.environmentRotation.toArray(),n}}class Cu extends Gi{constructor(e=1,n=.4,i=64,r=8,s=2,o=3){super(),this.type="TorusKnotGeometry",this.parameters={radius:e,tube:n,tubularSegments:i,radialSegments:r,p:s,q:o},i=Math.floor(i),r=Math.floor(r);const a=[],l=[],c=[],u=[],f=new $,h=new $,m=new $,v=new $,x=new $,p=new $,d=new $;for(let S=0;S<=i;++S){const g=S/i*s*Math.PI*2;b(g,s,o,e,m),b(g+.01,s,o,e,v),p.subVectors(v,m),d.addVectors(v,m),x.crossVectors(p,d),d.crossVectors(x,p),x.normalize(),d.normalize();for(let O=0;O<=r;++O){const R=O/r*Math.PI*2,D=-n*Math.cos(R),I=n*Math.sin(R);f.x=m.x+(D*d.x+I*x.x),f.y=m.y+(D*d.y+I*x.y),f.z=m.z+(D*d.z+I*x.z),l.push(f.x,f.y,f.z),h.subVectors(f,m).normalize(),c.push(h.x,h.y,h.z),u.push(S/i),u.push(O/r)}}for(let S=1;S<=i;S++)for(let g=1;g<=r;g++){const O=(r+1)*(S-1)+(g-1),R=(r+1)*S+(g-1),D=(r+1)*S+g,I=(r+1)*(S-1)+g;a.push(O,R,I),a.push(R,D,I)}this.setIndex(a),this.setAttribute("position",new zn(l,3)),this.setAttribute("normal",new zn(c,3)),this.setAttribute("uv",new zn(u,2));function b(S,g,O,R,D){const I=Math.cos(S),T=Math.sin(S),E=O/g*S,L=Math.cos(E);D.x=R*(2+L)*.5*I,D.y=R*(2+L)*T*.5,D.z=R*Math.sin(E)*.5}}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new Cu(e.radius,e.tube,e.tubularSegments,e.radialSegments,e.p,e.q)}}typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("register",{detail:{revision:xu}}));typeof window<"u"&&(window.__THREE__?console.warn("WARNING: Multiple instances of Three.js being imported."):window.__THREE__=xu);const bA=["id","title"],TA=["id"],AA=["id"],Xt=gi({__name:"RaPillBadge",props:{label:{},tone:{default:"neutral"},title:{default:""},pillId:{default:void 0},dotId:{default:void 0},labelId:{default:void 0}},setup(t){return(e,n)=>(Ce(),Ne("span",{id:t.pillId,class:fn(["ra-pill",`is-${t.tone}`]),title:t.title},[oe("span",{id:t.dotId,class:"ra-pill__dot"},null,8,TA),oe("span",{id:t.labelId},Ie(t.label),9,AA)],10,bA))}}),wA={class:"ra-ctrl-stack"},RA={class:"ra-deck-hero"},CA={class:"ra-flex-row",style:{"margin-top":"10px"}},PA={class:"ra-deck-grid"},DA=["onClick"],LA={class:"ra-flex-row",style:{"justify-content":"space-between"}},UA={class:"ra-text-dim"},IA={class:"ra-deck-progress"},OA=gi({__name:"PageMain",props:{phases:{},metadata:{}},emits:["navigate"],setup(t,{emit:e}){const n=e,i=ri(null);let r=null,s=0;return Ea(()=>{try{const o=i.value;if(!o)return;const a=new EA,l=new un(45,220/90,.1,100);l.position.z=5,r=new MA({alpha:!0,antialias:!0}),r.setSize(220,90),o.appendChild(r.domElement);const c=new Nn(new Cu(1.1,.28,64,12),new wu({color:6189796,wireframe:!0}));a.add(c);const u=()=>{r&&(c.rotation.y+=.01,c.rotation.x+=.006,r.render(a,l),s=requestAnimationFrame(u))};s=requestAnimationFrame(u)}catch{}}),lu(()=>{s&&cancelAnimationFrame(s),r==null||r.dispose()}),(o,a)=>(Ce(),Ne("div",wA,[oe("section",RA,[oe("div",null,[a[0]||(a[0]=oe("h2",null,"ResonantAudio — 5-Phase Architecture & Planning Hub",-1)),a[1]||(a[1]=oe("p",{class:"ra-text-dim"}," Live AST-synchronized documentation deck tracking Phases, 21 Milestones, Class UML, Function Flowcharts, and Module Data Flows. ",-1)),oe("div",CA,[xt(Ze(Xt),{label:`${t.metadata.phase_count} Phases`,tone:"accent"},null,8,["label"]),xt(Ze(Xt),{label:`${t.metadata.milestone_count} Milestones`,tone:"ok"},null,8,["label"]),xt(Ze(Xt),{label:`${t.metadata.class_count} AST Classes`,tone:"neutral"},null,8,["label"]),xt(Ze(Xt),{label:`${t.metadata.module_count} Modules`,tone:"neutral"},null,8,["label"]),xt(Ze(Xt),{label:`${t.metadata.edge_count} UML Edges`,tone:"neutral"},null,8,["label"])])]),oe("div",{ref_key:"threeMount",ref:i},null,512)]),oe("section",PA,[(Ce(!0),Ne(it,null,Rt(t.phases,l=>(Ce(),Ne("article",{key:l.id,class:"ra-deck-card is-clickable",onClick:c=>n("navigate",{page:"phase",p:l.id})},[oe("div",LA,[oe("strong",null,"Phase "+Ie(l.number),1),xt(Ze(Xt),{label:`${l.done_count} / ${l.total_count} Done`,tone:l.done_count===l.total_count&&l.total_count>0?"ok":l.done_count>0?"warn":"neutral"},null,8,["label","tone"])]),oe("h3",null,Ie(l.title),1),oe("p",UA,Ie(l.goal),1),oe("div",IA,[oe("div",{class:"ra-deck-progress__bar",style:ss({width:`${l.total_count?l.done_count/l.total_count*100:0}%`})},null,4)])],8,DA))),128))])]))}}),NA={key:0,class:"ra-ctrl-stack"},FA={class:"ra-flex-row",style:{"justify-content":"space-between"}},BA=["value"],zA=["value"],HA={class:"ra-deck-hero"},kA={class:"ra-text-dim",style:{"margin-top":"6px"}},VA={class:"ra-deck-grid"},GA={class:"ra-flex-row",style:{"justify-content":"space-between"}},WA={style:{"padding-left":"16px",display:"flex","flex-direction":"column",gap:"4px","font-size":"12px"}},XA=gi({__name:"PageMilestoneDetail",props:{milestones:{},selectedId:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=Ht(()=>n.milestones.find(s=>s.id===n.selectedId)??n.milestones[0]);return(s,o)=>r.value?(Ce(),Ne("div",NA,[oe("div",FA,[oe("select",{class:"ra-field-input",style:{"max-width":"420px"},value:r.value.id,onChange:o[0]||(o[0]=a=>i("navigate",{page:"milestone",m:a.target.value}))},[(Ce(!0),Ne(it,null,Rt(t.milestones,a=>(Ce(),Ne("option",{key:a.id,value:a.id},"M"+Ie(String(a.number).padStart(2,"0"))+": "+Ie(a.title),9,zA))),128))],40,BA),oe("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:o[1]||(o[1]=a=>i("navigate",{page:"milestones"}))},"All Milestones")]),oe("section",HA,[oe("div",null,[oe("h2",null,"Milestone "+Ie(String(r.value.number).padStart(2,"0"))+" — "+Ie(r.value.title),1),oe("p",kA,Ie(r.value.focus),1)]),xt(Ze(Xt),{label:`${r.value.done_tasks}/${r.value.total_tasks} Tasks Done`,tone:r.value.status==="done"?"ok":r.value.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),oe("div",VA,[(Ce(!0),Ne(it,null,Rt(r.value.tasks,a=>(Ce(),Ne("article",{key:a.id,class:"ra-deck-card"},[oe("div",GA,[oe("strong",null,Ie(a.id)+": "+Ie(a.title),1),xt(Ze(Xt),{label:`${a.done}/${a.total}`,tone:a.total>0&&a.done===a.total?"ok":"neutral"},null,8,["label","tone"])]),oe("ul",WA,[(Ce(!0),Ne(it,null,Rt(a.deliverables,(l,c)=>(Ce(),Ne("li",{key:c,style:ss({color:l.done?"var(--ra-success)":"var(--ra-text-muted)"})},Ie(l.done?"[x]":"[ ]")+" "+Ie(l.text),5))),128))])]))),128))])])):pr("",!0)}});var Gm=typeof global=="object"&&global&&global.Object===Object&&global,$A=typeof self=="object"&&self&&self.Object===Object&&self,vi=Gm||$A||Function("return this")(),Vi=vi.Symbol,Wm=Object.prototype,qA=Wm.hasOwnProperty,jA=Wm.toString,ws=Vi?Vi.toStringTag:void 0;function YA(t){var e=qA.call(t,ws),n=t[ws];try{t[ws]=void 0;var i=!0}catch{}var r=jA.call(t);return i&&(e?t[ws]=n:delete t[ws]),r}var KA=Object.prototype,ZA=KA.toString;function JA(t){return ZA.call(t)}var QA="[object Null]",ew="[object Undefined]",eh=Vi?Vi.toStringTag:void 0;function ds(t){return t==null?t===void 0?ew:QA:eh&&eh in Object(t)?YA(t):JA(t)}function is(t){return t!=null&&typeof t=="object"}var tw="[object Symbol]";function Pu(t){return typeof t=="symbol"||is(t)&&ds(t)==tw}function nw(t,e){for(var n=-1,i=t==null?0:t.length,r=Array(i);++n<i;)r[n]=e(t[n],n,t);return r}var Gn=Array.isArray,th=Vi?Vi.prototype:void 0,nh=th?th.toString:void 0;function Xm(t){if(typeof t=="string")return t;if(Gn(t))return nw(t,Xm)+"";if(Pu(t))return nh?nh.call(t):"";var e=t+"";return e=="0"&&1/t==-1/0?"-0":e}function Du(t){var e=typeof t;return t!=null&&(e=="object"||e=="function")}function iw(t){return t}var rw="[object AsyncFunction]",sw="[object Function]",ow="[object GeneratorFunction]",aw="[object Proxy]";function $m(t){if(!Du(t))return!1;var e=ds(t);return e==sw||e==ow||e==rw||e==aw}var Bl=vi["__core-js_shared__"],ih=(function(){var t=/[^.]+$/.exec(Bl&&Bl.keys&&Bl.keys.IE_PROTO||"");return t?"Symbol(src)_1."+t:""})();function lw(t){return!!ih&&ih in t}var cw=Function.prototype,uw=cw.toString;function Mr(t){if(t!=null){try{return uw.call(t)}catch{}try{return t+""}catch{}}return""}var fw=/[\\^$.*+?()[\]{}|]/g,dw=/^\[object .+?Constructor\]$/,hw=Function.prototype,pw=Object.prototype,mw=hw.toString,gw=pw.hasOwnProperty,_w=RegExp("^"+mw.call(gw).replace(fw,"\\$&").replace(/hasOwnProperty|(function).*?(?=\\\()| for .+?(?=\\\])/g,"$1.*?")+"$");function vw(t){if(!Du(t)||lw(t))return!1;var e=$m(t)?_w:dw;return e.test(Mr(t))}function xw(t,e){return t==null?void 0:t[e]}function hs(t,e){var n=xw(t,e);return vw(n)?n:void 0}var Xc=hs(vi,"WeakMap");function Sw(){}function yw(t,e,n,i){for(var r=t.length,s=n+-1;++s<r;)if(e(t[s],s,t))return s;return-1}function Mw(t){return t!==t}function Ew(t,e,n){for(var i=n-1,r=t.length;++i<r;)if(t[i]===e)return i;return-1}function bw(t,e,n){return e===e?Ew(t,e,n):yw(t,Mw,n)}function Tw(t,e){var n=t==null?0:t.length;return!!n&&bw(t,e,0)>-1}var Aw=9007199254740991,ww=/^(?:0|[1-9]\d*)$/;function qm(t,e){var n=typeof t;return e=e??Aw,!!e&&(n=="number"||n!="symbol"&&ww.test(t))&&t>-1&&t%1==0&&t<e}function jm(t,e){return t===e||t!==t&&e!==e}var Rw=9007199254740991;function Lu(t){return typeof t=="number"&&t>-1&&t%1==0&&t<=Rw}function Ym(t){return t!=null&&Lu(t.length)&&!$m(t)}var Cw=Object.prototype;function Pw(t){var e=t&&t.constructor,n=typeof e=="function"&&e.prototype||Cw;return t===n}function Dw(t,e){for(var n=-1,i=Array(t);++n<t;)i[n]=e(n);return i}var Lw="[object Arguments]";function rh(t){return is(t)&&ds(t)==Lw}var Km=Object.prototype,Uw=Km.hasOwnProperty,Iw=Km.propertyIsEnumerable,Zm=rh((function(){return arguments})())?rh:function(t){return is(t)&&Uw.call(t,"callee")&&!Iw.call(t,"callee")};function Ow(){return!1}var Jm=typeof ai=="object"&&ai&&!ai.nodeType&&ai,sh=Jm&&typeof li=="object"&&li&&!li.nodeType&&li,Nw=sh&&sh.exports===Jm,oh=Nw?vi.Buffer:void 0,Fw=oh?oh.isBuffer:void 0,$c=Fw||Ow,Bw="[object Arguments]",zw="[object Array]",Hw="[object Boolean]",kw="[object Date]",Vw="[object Error]",Gw="[object Function]",Ww="[object Map]",Xw="[object Number]",$w="[object Object]",qw="[object RegExp]",jw="[object Set]",Yw="[object String]",Kw="[object WeakMap]",Zw="[object ArrayBuffer]",Jw="[object DataView]",Qw="[object Float32Array]",eR="[object Float64Array]",tR="[object Int8Array]",nR="[object Int16Array]",iR="[object Int32Array]",rR="[object Uint8Array]",sR="[object Uint8ClampedArray]",oR="[object Uint16Array]",aR="[object Uint32Array]",vt={};vt[Qw]=vt[eR]=vt[tR]=vt[nR]=vt[iR]=vt[rR]=vt[sR]=vt[oR]=vt[aR]=!0;vt[Bw]=vt[zw]=vt[Zw]=vt[Hw]=vt[Jw]=vt[kw]=vt[Vw]=vt[Gw]=vt[Ww]=vt[Xw]=vt[$w]=vt[qw]=vt[jw]=vt[Yw]=vt[Kw]=!1;function lR(t){return is(t)&&Lu(t.length)&&!!vt[ds(t)]}function cR(t){return function(e){return t(e)}}var Qm=typeof ai=="object"&&ai&&!ai.nodeType&&ai,Hs=Qm&&typeof li=="object"&&li&&!li.nodeType&&li,uR=Hs&&Hs.exports===Qm,zl=uR&&Gm.process,ah=(function(){try{var t=Hs&&Hs.require&&Hs.require("util").types;return t||zl&&zl.binding&&zl.binding("util")}catch{}})(),lh=ah&&ah.isTypedArray,eg=lh?cR(lh):lR,fR=Object.prototype,dR=fR.hasOwnProperty;function hR(t,e){var n=Gn(t),i=!n&&Zm(t),r=!n&&!i&&$c(t),s=!n&&!i&&!r&&eg(t),o=n||i||r||s,a=o?Dw(t.length,String):[],l=a.length;for(var c in t)dR.call(t,c)&&!(o&&(c=="length"||r&&(c=="offset"||c=="parent")||s&&(c=="buffer"||c=="byteLength"||c=="byteOffset")||qm(c,l)))&&a.push(c);return a}function pR(t,e){return function(n){return t(e(n))}}var mR=pR(Object.keys,Object),gR=Object.prototype,_R=gR.hasOwnProperty;function vR(t){if(!Pw(t))return mR(t);var e=[];for(var n in Object(t))_R.call(t,n)&&n!="constructor"&&e.push(n);return e}function Uu(t){return Ym(t)?hR(t):vR(t)}var xR=/\.|\[(?:[^[\]]*|(["'])(?:(?!\1)[^\\]|\\.)*?\1)\]/,SR=/^\w*$/;function Iu(t,e){if(Gn(t))return!1;var n=typeof t;return n=="number"||n=="symbol"||n=="boolean"||t==null||Pu(t)?!0:SR.test(t)||!xR.test(t)||e!=null&&t in Object(e)}var Ks=hs(Object,"create");function yR(){this.__data__=Ks?Ks(null):{},this.size=0}function MR(t){var e=this.has(t)&&delete this.__data__[t];return this.size-=e?1:0,e}var ER="__lodash_hash_undefined__",bR=Object.prototype,TR=bR.hasOwnProperty;function AR(t){var e=this.__data__;if(Ks){var n=e[t];return n===ER?void 0:n}return TR.call(e,t)?e[t]:void 0}var wR=Object.prototype,RR=wR.hasOwnProperty;function CR(t){var e=this.__data__;return Ks?e[t]!==void 0:RR.call(e,t)}var PR="__lodash_hash_undefined__";function DR(t,e){var n=this.__data__;return this.size+=this.has(t)?0:1,n[t]=Ks&&e===void 0?PR:e,this}function Sr(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Sr.prototype.clear=yR;Sr.prototype.delete=MR;Sr.prototype.get=AR;Sr.prototype.has=CR;Sr.prototype.set=DR;function LR(){this.__data__=[],this.size=0}function Na(t,e){for(var n=t.length;n--;)if(jm(t[n][0],e))return n;return-1}var UR=Array.prototype,IR=UR.splice;function OR(t){var e=this.__data__,n=Na(e,t);if(n<0)return!1;var i=e.length-1;return n==i?e.pop():IR.call(e,n,1),--this.size,!0}function NR(t){var e=this.__data__,n=Na(e,t);return n<0?void 0:e[n][1]}function FR(t){return Na(this.__data__,t)>-1}function BR(t,e){var n=this.__data__,i=Na(n,t);return i<0?(++this.size,n.push([t,e])):n[i][1]=e,this}function xi(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}xi.prototype.clear=LR;xi.prototype.delete=OR;xi.prototype.get=NR;xi.prototype.has=FR;xi.prototype.set=BR;var Zs=hs(vi,"Map");function zR(){this.size=0,this.__data__={hash:new Sr,map:new(Zs||xi),string:new Sr}}function HR(t){var e=typeof t;return e=="string"||e=="number"||e=="symbol"||e=="boolean"?t!=="__proto__":t===null}function Fa(t,e){var n=t.__data__;return HR(e)?n[typeof e=="string"?"string":"hash"]:n.map}function kR(t){var e=Fa(this,t).delete(t);return this.size-=e?1:0,e}function VR(t){return Fa(this,t).get(t)}function GR(t){return Fa(this,t).has(t)}function WR(t,e){var n=Fa(this,t),i=n.size;return n.set(t,e),this.size+=n.size==i?0:1,this}function Si(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Si.prototype.clear=zR;Si.prototype.delete=kR;Si.prototype.get=VR;Si.prototype.has=GR;Si.prototype.set=WR;var XR="Expected a function";function Ou(t,e){if(typeof t!="function"||e!=null&&typeof e!="function")throw new TypeError(XR);var n=function(){var i=arguments,r=e?e.apply(this,i):i[0],s=n.cache;if(s.has(r))return s.get(r);var o=t.apply(this,i);return n.cache=s.set(r,o)||s,o};return n.cache=new(Ou.Cache||Si),n}Ou.Cache=Si;var $R=500;function qR(t){var e=Ou(t,function(i){return n.size===$R&&n.clear(),i}),n=e.cache;return e}var jR=/[^.[\]]+|\[(?:(-?\d+(?:\.\d+)?)|(["'])((?:(?!\2)[^\\]|\\.)*?)\2)\]|(?=(?:\.|\[\])(?:\.|\[\]|$))/g,YR=/\\(\\)?/g,KR=qR(function(t){var e=[];return t.charCodeAt(0)===46&&e.push(""),t.replace(jR,function(n,i,r,s){e.push(r?s.replace(YR,"$1"):i||n)}),e});function ZR(t){return t==null?"":Xm(t)}function tg(t,e){return Gn(t)?t:Iu(t,e)?[t]:KR(ZR(t))}function Ba(t){if(typeof t=="string"||Pu(t))return t;var e=t+"";return e=="0"&&1/t==-1/0?"-0":e}function ng(t,e){e=tg(e,t);for(var n=0,i=e.length;t!=null&&n<i;)t=t[Ba(e[n++])];return n&&n==i?t:void 0}function JR(t,e,n){var i=t==null?void 0:ng(t,e);return i===void 0?n:i}function QR(t,e){for(var n=-1,i=e.length,r=t.length;++n<i;)t[r+n]=e[n];return t}function eC(){this.__data__=new xi,this.size=0}function tC(t){var e=this.__data__,n=e.delete(t);return this.size=e.size,n}function nC(t){return this.__data__.get(t)}function iC(t){return this.__data__.has(t)}var rC=200;function sC(t,e){var n=this.__data__;if(n instanceof xi){var i=n.__data__;if(!Zs||i.length<rC-1)return i.push([t,e]),this.size=++n.size,this;n=this.__data__=new Si(i)}return n.set(t,e),this.size=n.size,this}function fi(t){var e=this.__data__=new xi(t);this.size=e.size}fi.prototype.clear=eC;fi.prototype.delete=tC;fi.prototype.get=nC;fi.prototype.has=iC;fi.prototype.set=sC;function ig(t,e){for(var n=-1,i=t==null?0:t.length,r=0,s=[];++n<i;){var o=t[n];e(o,n,t)&&(s[r++]=o)}return s}function oC(){return[]}var aC=Object.prototype,lC=aC.propertyIsEnumerable,ch=Object.getOwnPropertySymbols,cC=ch?function(t){return t==null?[]:(t=Object(t),ig(ch(t),function(e){return lC.call(t,e)}))}:oC;function uC(t,e,n){var i=e(t);return Gn(t)?i:QR(i,n(t))}function uh(t){return uC(t,Uu,cC)}var qc=hs(vi,"DataView"),jc=hs(vi,"Promise"),jr=hs(vi,"Set"),fh="[object Map]",fC="[object Object]",dh="[object Promise]",hh="[object Set]",ph="[object WeakMap]",mh="[object DataView]",dC=Mr(qc),hC=Mr(Zs),pC=Mr(jc),mC=Mr(jr),gC=Mr(Xc),Li=ds;(qc&&Li(new qc(new ArrayBuffer(1)))!=mh||Zs&&Li(new Zs)!=fh||jc&&Li(jc.resolve())!=dh||jr&&Li(new jr)!=hh||Xc&&Li(new Xc)!=ph)&&(Li=function(t){var e=ds(t),n=e==fC?t.constructor:void 0,i=n?Mr(n):"";if(i)switch(i){case dC:return mh;case hC:return fh;case pC:return dh;case mC:return hh;case gC:return ph}return e});var gh=vi.Uint8Array,_C="__lodash_hash_undefined__";function vC(t){return this.__data__.set(t,_C),this}function xC(t){return this.__data__.has(t)}function Js(t){var e=-1,n=t==null?0:t.length;for(this.__data__=new Si;++e<n;)this.add(t[e])}Js.prototype.add=Js.prototype.push=vC;Js.prototype.has=xC;function SC(t,e){for(var n=-1,i=t==null?0:t.length;++n<i;)if(e(t[n],n,t))return!0;return!1}function rg(t,e){return t.has(e)}var yC=1,MC=2;function sg(t,e,n,i,r,s){var o=n&yC,a=t.length,l=e.length;if(a!=l&&!(o&&l>a))return!1;var c=s.get(t),u=s.get(e);if(c&&u)return c==e&&u==t;var f=-1,h=!0,m=n&MC?new Js:void 0;for(s.set(t,e),s.set(e,t);++f<a;){var v=t[f],x=e[f];if(i)var p=o?i(x,v,f,e,t,s):i(v,x,f,t,e,s);if(p!==void 0){if(p)continue;h=!1;break}if(m){if(!SC(e,function(d,b){if(!rg(m,b)&&(v===d||r(v,d,n,i,s)))return m.push(b)})){h=!1;break}}else if(!(v===x||r(v,x,n,i,s))){h=!1;break}}return s.delete(t),s.delete(e),h}function EC(t){var e=-1,n=Array(t.size);return t.forEach(function(i,r){n[++e]=[r,i]}),n}function Nu(t){var e=-1,n=Array(t.size);return t.forEach(function(i){n[++e]=i}),n}var bC=1,TC=2,AC="[object Boolean]",wC="[object Date]",RC="[object Error]",CC="[object Map]",PC="[object Number]",DC="[object RegExp]",LC="[object Set]",UC="[object String]",IC="[object Symbol]",OC="[object ArrayBuffer]",NC="[object DataView]",_h=Vi?Vi.prototype:void 0,Hl=_h?_h.valueOf:void 0;function FC(t,e,n,i,r,s,o){switch(n){case NC:if(t.byteLength!=e.byteLength||t.byteOffset!=e.byteOffset)return!1;t=t.buffer,e=e.buffer;case OC:return!(t.byteLength!=e.byteLength||!s(new gh(t),new gh(e)));case AC:case wC:case PC:return jm(+t,+e);case RC:return t.name==e.name&&t.message==e.message;case DC:case UC:return t==e+"";case CC:var a=EC;case LC:var l=i&bC;if(a||(a=Nu),t.size!=e.size&&!l)return!1;var c=o.get(t);if(c)return c==e;i|=TC,o.set(t,e);var u=sg(a(t),a(e),i,r,s,o);return o.delete(t),u;case IC:if(Hl)return Hl.call(t)==Hl.call(e)}return!1}var BC=1,zC=Object.prototype,HC=zC.hasOwnProperty;function kC(t,e,n,i,r,s){var o=n&BC,a=uh(t),l=a.length,c=uh(e),u=c.length;if(l!=u&&!o)return!1;for(var f=l;f--;){var h=a[f];if(!(o?h in e:HC.call(e,h)))return!1}var m=s.get(t),v=s.get(e);if(m&&v)return m==e&&v==t;var x=!0;s.set(t,e),s.set(e,t);for(var p=o;++f<l;){h=a[f];var d=t[h],b=e[h];if(i)var S=o?i(b,d,h,e,t,s):i(d,b,h,t,e,s);if(!(S===void 0?d===b||r(d,b,n,i,s):S)){x=!1;break}p||(p=h=="constructor")}if(x&&!p){var g=t.constructor,O=e.constructor;g!=O&&"constructor"in t&&"constructor"in e&&!(typeof g=="function"&&g instanceof g&&typeof O=="function"&&O instanceof O)&&(x=!1)}return s.delete(t),s.delete(e),x}var VC=1,vh="[object Arguments]",xh="[object Array]",ko="[object Object]",GC=Object.prototype,Sh=GC.hasOwnProperty;function WC(t,e,n,i,r,s){var o=Gn(t),a=Gn(e),l=o?xh:Li(t),c=a?xh:Li(e);l=l==vh?ko:l,c=c==vh?ko:c;var u=l==ko,f=c==ko,h=l==c;if(h&&$c(t)){if(!$c(e))return!1;o=!0,u=!1}if(h&&!u)return s||(s=new fi),o||eg(t)?sg(t,e,n,i,r,s):FC(t,e,l,n,i,r,s);if(!(n&VC)){var m=u&&Sh.call(t,"__wrapped__"),v=f&&Sh.call(e,"__wrapped__");if(m||v){var x=m?t.value():t,p=v?e.value():e;return s||(s=new fi),r(x,p,n,i,s)}}return h?(s||(s=new fi),kC(t,e,n,i,r,s)):!1}function Fu(t,e,n,i,r){return t===e?!0:t==null||e==null||!is(t)&&!is(e)?t!==t&&e!==e:WC(t,e,n,i,Fu,r)}var XC=1,$C=2;function qC(t,e,n,i){var r=n.length,s=r;if(t==null)return!s;for(t=Object(t);r--;){var o=n[r];if(o[2]?o[1]!==t[o[0]]:!(o[0]in t))return!1}for(;++r<s;){o=n[r];var a=o[0],l=t[a],c=o[1];if(o[2]){if(l===void 0&&!(a in t))return!1}else{var u=new fi,f;if(!(f===void 0?Fu(c,l,XC|$C,i,u):f))return!1}}return!0}function og(t){return t===t&&!Du(t)}function jC(t){for(var e=Uu(t),n=e.length;n--;){var i=e[n],r=t[i];e[n]=[i,r,og(r)]}return e}function ag(t,e){return function(n){return n==null?!1:n[t]===e&&(e!==void 0||t in Object(n))}}function YC(t){var e=jC(t);return e.length==1&&e[0][2]?ag(e[0][0],e[0][1]):function(n){return n===t||qC(n,t,e)}}function KC(t,e){return t!=null&&e in Object(t)}function ZC(t,e,n){e=tg(e,t);for(var i=-1,r=e.length,s=!1;++i<r;){var o=Ba(e[i]);if(!(s=t!=null&&n(t,o)))break;t=t[o]}return s||++i!=r?s:(r=t==null?0:t.length,!!r&&Lu(r)&&qm(o,r)&&(Gn(t)||Zm(t)))}function JC(t,e){return t!=null&&ZC(t,e,KC)}var QC=1,e1=2;function t1(t,e){return Iu(t)&&og(e)?ag(Ba(t),e):function(n){var i=JR(n,t);return i===void 0&&i===e?JC(n,t):Fu(e,i,QC|e1)}}function n1(t){return function(e){return e==null?void 0:e[t]}}function i1(t){return function(e){return ng(e,t)}}function r1(t){return Iu(t)?n1(Ba(t)):i1(t)}function s1(t){return typeof t=="function"?t:t==null?iw:typeof t=="object"?Gn(t)?t1(t[0],t[1]):YC(t):r1(t)}function o1(t){return function(e,n,i){for(var r=-1,s=Object(e),o=i(e),a=o.length;a--;){var l=o[++r];if(n(s[l],l,s)===!1)break}return e}}var a1=o1();function l1(t,e){return t&&a1(t,e,Uu)}function c1(t,e){return function(n,i){if(n==null)return n;if(!Ym(n))return t(n,i);for(var r=n.length,s=-1,o=Object(n);++s<r&&i(o[s],s,o)!==!1;);return n}}var u1=c1(l1);function f1(t,e){var n=[];return u1(t,function(i,r,s){e(i,r,s)&&n.push(i)}),n}function d1(t,e){var n=Gn(t)?ig:f1;return n(t,s1(e))}var h1=1/0,p1=jr&&1/Nu(new jr([,-0]))[1]==h1?function(t){return new jr(t)}:Sw,m1=200;function g1(t,e,n){var i=-1,r=Tw,s=t.length,o=!0,a=[],l=a;if(s>=m1){var c=p1(t);if(c)return Nu(c);o=!1,r=rg,l=new Js}else l=a;e:for(;++i<s;){var u=t[i],f=u;if(u=u!==0?u:0,o&&f===f){for(var h=l.length;h--;)if(l[h]===f)continue e;a.push(u)}else r(l,f,n)||(l!==a&&l.push(f),a.push(u))}return a}function yh(t){return t&&t.length?g1(t):[]}const _1={class:"ra-ctrl-stack"},v1={class:"ra-deck-hero"},x1={class:"ra-flex-row"},S1={class:"ra-deck-grid"},y1=["onClick"],M1={class:"ra-flex-row",style:{"justify-content":"space-between"}},E1={class:"ra-mono"},b1={class:"ra-text-dim"},T1={class:"ra-deck-progress"},A1=gi({__name:"PageMilestones",props:{milestones:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=ri("all"),s=Ht(()=>r.value==="all"?n.milestones:d1(n.milestones,{status:r.value}));return(o,a)=>(Ce(),Ne("div",_1,[oe("div",v1,[oe("div",null,[oe("h2",null,"Milestone Overview (All "+Ie(t.milestones.length)+")",1),a[4]||(a[4]=oe("p",{class:"ra-text-dim"},"Vertical-slice progression across Phases 1–5.",-1))]),oe("div",x1,[oe("button",{type:"button",class:fn(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="all"}]),onClick:a[0]||(a[0]=l=>r.value="all")},"All",2),oe("button",{type:"button",class:fn(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="done"}]),onClick:a[1]||(a[1]=l=>r.value="done")},"Done",2),oe("button",{type:"button",class:fn(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="in_progress"}]),onClick:a[2]||(a[2]=l=>r.value="in_progress")},"Partial / Review",2),oe("button",{type:"button",class:fn(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="pending"}]),onClick:a[3]||(a[3]=l=>r.value="pending")},"Pending",2)])]),oe("div",S1,[(Ce(!0),Ne(it,null,Rt(s.value,l=>(Ce(),Ne("article",{key:l.id,class:"ra-deck-card is-clickable",onClick:c=>i("navigate",{page:"milestone",m:l.id})},[oe("div",M1,[oe("span",E1,"M"+Ie(String(l.number).padStart(2,"0"))+" · "+Ie(l.phase_id),1),xt(Ze(Xt),{label:l.status,tone:l.status==="done"?"ok":l.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),oe("h4",null,Ie(l.title),1),oe("p",b1,Ie(l.focus),1),oe("div",T1,[oe("div",{class:"ra-deck-progress__bar",style:ss({width:`${l.total_tasks?l.done_tasks/l.total_tasks*100:0}%`})},null,4)])],8,y1))),128))])]))}}),w1={class:"ra-uml-split"},R1={class:"ra-uml-sidebar"},C1=["onClick"],P1={class:"ra-mono"},D1={class:"ra-text-dim"},L1={key:0,class:"ra-uml-canvas-wrap"},U1={class:"ra-flex-row",style:{"justify-content":"space-between"}},I1={class:"ra-mono"},O1={class:"ra-text-dim"},N1={class:"ra-flex-row"},F1={class:"ra-uml-svg",viewBox:"0 0 840 340"},B1=["onClick"],z1=["y1"],H1=["y"],k1=["y"],V1=["onClick"],G1=["y"],W1=["y"],X1=["onClick"],$1=["y2"],q1=["y"],j1=["y"],Y1=gi({__name:"PageModuleFlow",props:{modules:{},classes:{},selectedMod:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=Ht(()=>n.modules.find(o=>o.module===n.selectedMod)??n.modules[0]??null),s=Ht(()=>r.value?n.classes.filter(o=>r.value.class_ids.includes(o.id)):[]);return(o,a)=>(Ce(),Ne("div",w1,[oe("aside",R1,[oe("strong",null,"Modules ("+Ie(t.modules.length)+")",1),(Ce(!0),Ne(it,null,Rt(t.modules,l=>{var c;return Ce(),Ne("div",{key:l.module,class:fn(["ra-uml-list-item",{"is-selected":((c=r.value)==null?void 0:c.module)===l.module}]),onClick:u=>i("navigate",{page:"module",mod:l.module})},[oe("strong",P1,Ie(l.module),1),oe("span",D1,Ie(l.layer)+" · "+Ie(l.class_ids.length)+" classes",1)],10,C1)}),128))]),r.value?(Ce(),Ne("section",L1,[oe("div",U1,[oe("div",null,[oe("h3",I1,Ie(r.value.module),1),oe("span",O1,Ie(r.value.layer),1)]),oe("div",N1,[xt(Ze(Xt),{label:`${r.value.inputs.length} Inputs`,tone:"accent"},null,8,["label"]),xt(Ze(Xt),{label:`${r.value.class_ids.length} Classes`,tone:"ok"},null,8,["label"]),xt(Ze(Xt),{label:`${r.value.outputs.length} Outputs`,tone:"neutral"},null,8,["label"])])]),(Ce(),Ne("svg",F1,[a[0]||(a[0]=oe("text",{x:"24",y:"24",fill:"#38bdf8","font-size":"11","font-weight":"700"},"INPUTS / DEPENDENCIES",-1)),a[1]||(a[1]=oe("text",{x:"340",y:"24",fill:"#2dce89","font-size":"11","font-weight":"700"},"INTERNAL CLASSES",-1)),a[2]||(a[2]=oe("text",{x:"650",y:"24",fill:"#fb6340","font-size":"11","font-weight":"700"},"CONSUMERS / OUTPUTS",-1)),(Ce(!0),Ne(it,null,Rt(r.value.inputs.slice(0,8),(l,c)=>(Ce(),Ne("g",{key:l,style:{cursor:"pointer"},onClick:u=>i("navigate",{page:"module",mod:l})},[oe("line",{x1:210,y1:56+c*34,x2:"310",y2:"165",stroke:"#38bdf8","stroke-width":"1.4",opacity:"0.65"},null,8,z1),oe("rect",{x:"20",y:40+c*34,width:"190",height:"28",rx:"6",fill:"#12151d",stroke:"#262c3b"},null,8,H1),oe("text",{x:"30",y:58+c*34,fill:"#e2e8f0","font-size":"10","font-family":"monospace"},Ie(l),9,k1)],8,B1))),128)),(Ce(!0),Ne(it,null,Rt(s.value.slice(0,8),(l,c)=>(Ce(),Ne("g",{key:l.id,style:{cursor:"pointer"},onClick:u=>i("navigate",{page:"uml",cls:l.id})},[oe("rect",{x:"310",y:40+c*34,width:"210",height:"28",rx:"6",fill:"#1f2533",stroke:"#2dce89"},null,8,G1),oe("text",{x:"320",y:58+c*34,fill:"#ffffff","font-size":"11","font-weight":"700"},Ie(l.name),9,W1)],8,V1))),128)),(Ce(!0),Ne(it,null,Rt(r.value.outputs.slice(0,8),(l,c)=>(Ce(),Ne("g",{key:l,style:{cursor:"pointer"},onClick:u=>i("navigate",{page:"module",mod:l})},[oe("line",{x1:"520",y1:"165",x2:630,y2:56+c*34,stroke:"#fb6340","stroke-width":"1.4",opacity:"0.65"},null,8,$1),oe("rect",{x:"630",y:40+c*34,width:"190",height:"28",rx:"6",fill:"#12151d",stroke:"#262c3b"},null,8,q1),oe("text",{x:"640",y:58+c*34,fill:"#e2e8f0","font-size":"10","font-family":"monospace"},Ie(l),9,j1)],8,X1))),128))]))])):pr("",!0)]))}}),K1={key:0,class:"ra-ctrl-stack"},Z1={class:"ra-flex-row",style:{"justify-content":"space-between"}},J1=["value"],Q1=["value"],eP={class:"ra-deck-hero"},tP={style:{"margin-top":"8px","line-height":"1.55"}},nP={class:"ra-deck-grid"},iP=["onClick"],rP={class:"ra-flex-row",style:{"justify-content":"space-between"}},sP={class:"ra-text-dim"},oP={class:"ra-mono ra-text-dim"},aP=gi({__name:"PagePhaseDetail",props:{phases:{},milestones:{},selectedPhaseId:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=Ht(()=>n.phases.find(a=>a.id===n.selectedPhaseId)??n.phases[0]),s=Ht(()=>r.value?n.milestones.filter(a=>a.phase_id===r.value.id):[]),o={1:"Establishes reliable local workstation startup, automated persistence of user audio preferences, and instant feedback controls between the desktop UI and the audio engine.",2:"Delivers real hardware microphone/headphone selection, ultra-low-latency browser monitoring, signal safety wiring, and side-by-side Raw vs. Processed A/B auditioning.",3:"Brings studio vocal clarity: automatic speaker echo cancellation (AEC), responsive noise gating against room hum, whisper boosting compression, and brickwall clip prevention.",4:"Adds surgical tone sculpting with live 80-bar voice spectrum metering and neural/dual-mic noise separation for loud mechanical keyboards or construction ambiance.",5:"Unlocks custom graph reordering, safe sandbox scripting, AI agent control over MCP, virtual cable auto-setup, and standalone desktop packaging."};return(a,l)=>r.value?(Ce(),Ne("div",K1,[oe("div",Z1,[oe("select",{class:"ra-field-input",style:{"max-width":"340px"},value:r.value.id,onChange:l[0]||(l[0]=c=>i("navigate",{page:"phase",p:c.target.value}))},[(Ce(!0),Ne(it,null,Rt(t.phases,c=>(Ce(),Ne("option",{key:c.id,value:c.id},"Phase "+Ie(c.number)+": "+Ie(c.title),9,Q1))),128))],40,J1),oe("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:l[1]||(l[1]=c=>i("navigate",{page:"main"}))},"Back to Main Hub")]),oe("section",eP,[oe("div",null,[oe("h2",null,"Phase "+Ie(r.value.number)+": "+Ie(r.value.title),1),oe("p",tP,Ie(o[r.value.number]??r.value.goal),1)]),xt(Ze(Xt),{label:`${r.value.done_count}/${r.value.total_count} Milestones Complete`,tone:"accent"},null,8,["label"])]),oe("section",nP,[(Ce(!0),Ne(it,null,Rt(s.value,c=>(Ce(),Ne("article",{key:c.id,class:"ra-deck-card is-clickable",onClick:u=>i("navigate",{page:"milestone",m:c.id})},[oe("div",rP,[oe("strong",null,"Milestone "+Ie(String(c.number).padStart(2,"0")),1),xt(Ze(Xt),{label:c.status,tone:c.status==="done"?"ok":c.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),oe("h4",null,Ie(c.title),1),oe("p",sP,Ie(c.focus),1),oe("span",oP,"Tasks: "+Ie(c.done_tasks)+" / "+Ie(c.total_tasks),1)],8,iP))),128))])])):pr("",!0)}}),lP=["viewBox"],cP=["x1","y1","x2","y2"],uP=["x","y"],fP=["x","y","stroke"],dP=["x","y","fill"],hP=["x","y"],pP=gi({__name:"CfgFlowchartSvg",props:{cfg:{}},setup(t){const e=t,n={entry:"#5e72e4",try:"#38bdf8",branch:"#fbbf24",loop:"#11cdef",except:"#fb6340",finally:"#a78bfa",return:"#2dce89",raise:"#f5365c",exit:"#546074",stmt:"#404b64"},i=Ht(()=>{const o=new Map,a=new Map;for(const[f,h]of e.cfg.edges)a.set(f,[...a.get(f)??[],h]);o.set(0,0);const l=[0];for(;l.length>0;){const f=l.shift(),h=o.get(f)??0;for(const m of a.get(f)??[])!o.has(m)&&(o.get(m)??0)<h+1&&(o.set(m,h+1),l.push(m))}const c=new Map;for(const f of e.cfg.nodes){const h=o.get(f[0])??0;c.set(h,[...c.get(h)??[],f])}const u=new Map;for(const[f,h]of c.entries())h.forEach(([m,v,x],p)=>{u.set(m,{x:40+p*240,y:24+f*68,kind:v,label:x})});return u}),r=Ht(()=>{let o=260;for(const a of i.value.values())o=Math.max(o,a.y+80);return o}),s=Ht(()=>{let o=680;for(const a of i.value.values())o=Math.max(o,a.x+240);return o});return(o,a)=>(Ce(),Ne("svg",{class:"ra-cfg-svg",viewBox:`0 0 ${s.value} ${r.value}`},[a[0]||(a[0]=oe("defs",null,[oe("marker",{id:"ra-cfg-arrow",markerWidth:"8",markerHeight:"6",refX:"7",refY:"3",orient:"auto"},[oe("polygon",{points:"0 0, 8 3, 0 6",fill:"#7789f2"})])],-1)),(Ce(!0),Ne(it,null,Rt(t.cfg.edges,(l,c)=>(Ce(),Ne("g",{key:c},[i.value.get(l[0])&&i.value.get(l[1])?(Ce(),Ne("line",{key:0,x1:i.value.get(l[0]).x+100,y1:i.value.get(l[0]).y+34,x2:i.value.get(l[1]).x+100,y2:i.value.get(l[1]).y,stroke:"#7789f2","stroke-width":"1.6","marker-end":"url(#ra-cfg-arrow)"},null,8,cP)):pr("",!0),i.value.get(l[0])&&i.value.get(l[1])?(Ce(),Ne("text",{key:1,x:(i.value.get(l[0]).x+i.value.get(l[1]).x)/2+106,y:(i.value.get(l[0]).y+34+i.value.get(l[1]).y)/2,fill:"#8a96a8","font-size":"10"},Ie(l[2]),9,uP)):pr("",!0)]))),128)),(Ce(!0),Ne(it,null,Rt(Array.from(i.value.entries()),([l,c])=>(Ce(),Ne("g",{key:l},[oe("rect",{x:c.x,y:c.y,width:"200",height:"34",rx:"6",fill:"#161a23",stroke:n[c.kind]??"#404b64","stroke-width":"1.6"},null,8,fP),oe("text",{x:c.x+8,y:c.y+13,fill:n[c.kind]??"#e2e8f0","font-size":"9","font-weight":"700"},Ie(c.kind.toUpperCase()),9,dP),oe("text",{x:c.x+8,y:c.y+26,fill:"#e2e8f0","font-size":"10","font-family":"monospace"},Ie(c.label.slice(0,27)),9,hP)]))),128))],8,lP))}}),mP={class:"ra-uml-split"},gP={class:"ra-uml-sidebar"},_P={value:"all"},vP=["value"],xP=["onClick"],SP={class:"ra-text-dim ra-mono"},yP={key:0,class:"ra-uml-canvas-wrap"},MP={class:"ra-flex-row",style:{"justify-content":"space-between","flex-wrap":"wrap"}},EP={class:"ra-text-dim ra-mono"},bP={class:"ra-flex-row"},TP={class:"ra-uml-svg",viewBox:"0 0 800 420"},AP=["x1","y1","x2","y2","stroke","stroke-dasharray"],wP=["onClick"],RP=["x","y","fill","stroke"],CP=["x","y"],PP=["x","y"],DP={class:"ra-flex-row",style:{"flex-wrap":"wrap","margin-top":"8px"}},LP=["onClick"],UP={key:0,class:"ra-text-dim"},IP=gi({__name:"PageUmlGraph",props:{classes:{},edges:{},selectedClassId:{},selectedFnName:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=ri(""),s=ri("all"),o=ri(null),a=ri(!1),l=Ht(()=>yh(n.classes.map(x=>x.module)).sort()),c=Ht(()=>{const x=r.value.trim().toLowerCase();return n.classes.filter(p=>s.value!=="all"&&p.module!==s.value?!1:x?p.name.toLowerCase().includes(x)||p.module.toLowerCase().includes(x):!0)}),u=Ht(()=>n.classes.find(x=>x.id===n.selectedClassId)??c.value[0]??null),f=Ht(()=>{var p,d,b;return n.selectedFnName&&((p=o.value)!=null&&p.methods[n.selectedFnName])?n.selectedFnName:((b=(d=u.value)==null?void 0:d.methods[0])==null?void 0:b.name)??""}),h=Ht(()=>{if(!u.value)return[];const x=u.value.id;return n.edges.filter(p=>p.srcId===x||p.dstId===x).slice(0,14)}),m=Ht(()=>{if(!u.value)return{nodes:[],links:[]};const x=u.value,p=yh(h.value.map(g=>g.srcId===x.id?g.dstId:g.srcId)).map(g=>n.classes.find(O=>O.id===g)).filter(g=>!!g),d=[{cls:x,x:310,y:185,center:!0}];p.forEach((g,O)=>{const R=O/Math.max(1,p.length)*Math.PI*2;d.push({cls:g,x:310+Math.cos(R)*240,y:185+Math.sin(R)*145,center:!1})});const b=new Map(d.map(g=>[g.cls.id,g])),S=h.value.map(g=>{const O=b.get(g.srcId),R=b.get(g.dstId);return!O||!R?null:{x1:O.x+85,y1:O.y+22,x2:R.x+85,y2:R.y+22,kind:g.kind}}).filter(g=>!!g);return{nodes:d,links:S}});async function v(x){a.value=!0;try{o.value=await mS(x)}finally{a.value=!1}}return Wo(()=>{var x;return(x=u.value)==null?void 0:x.id},x=>{x!==void 0&&v(x)},{immediate:!0}),(x,p)=>(Ce(),Ne("div",mP,[oe("aside",gP,[oe("strong",null,"Classes ("+Ie(c.value.length)+" / "+Ie(t.classes.length)+")",1),ef(oe("input",{"onUpdate:modelValue":p[0]||(p[0]=d=>r.value=d),class:"ra-field-input",placeholder:"Filter class or module..."},null,512),[[Lv,r.value]]),ef(oe("select",{"onUpdate:modelValue":p[1]||(p[1]=d=>s.value=d),class:"ra-field-input"},[oe("option",_P,"All Modules ("+Ie(l.value.length)+")",1),(Ce(!0),Ne(it,null,Rt(l.value,d=>(Ce(),Ne("option",{key:d,value:d},Ie(d),9,vP))),128))],512),[[Uv,s.value]]),(Ce(!0),Ne(it,null,Rt(c.value,d=>{var b;return Ce(),Ne("div",{key:d.id,class:fn(["ra-uml-list-item",{"is-selected":((b=u.value)==null?void 0:b.id)===d.id}]),onClick:S=>{var g;return i("navigate",{page:"uml",cls:d.id,fn:(g=d.methods[0])==null?void 0:g.name})}},[oe("strong",null,Ie(d.name),1),oe("span",SP,Ie(d.module),1)],10,xP)}),128))]),u.value?(Ce(),Ne("section",yP,[oe("div",MP,[oe("div",null,[oe("h3",null,Ie(u.value.name),1),oe("span",EP,Ie(u.value.file)+":"+Ie(u.value.line)+" · "+Ie(u.value.doc),1)]),oe("div",bP,[xt(Ze(Xt),{label:u.value.module,tone:"accent"},null,8,["label"]),oe("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:p[2]||(p[2]=d=>i("navigate",{page:"module",mod:u.value.module}))}," View Module Flow ")])]),(Ce(),Ne("svg",TP,[(Ce(!0),Ne(it,null,Rt(m.value.links,(d,b)=>(Ce(),Ne("line",{key:b,x1:d.x1,y1:d.y1,x2:d.x2,y2:d.y2,stroke:d.kind==="inherits"?"#2dce89":"#5e72e4","stroke-width":"1.6","stroke-dasharray":d.kind==="uses"?"5 4":void 0},null,8,AP))),128)),(Ce(!0),Ne(it,null,Rt(m.value.nodes,d=>(Ce(),Ne("g",{key:d.cls.id,style:{cursor:"pointer"},onClick:b=>{var S;return i("navigate",{page:"uml",cls:d.cls.id,fn:(S=d.cls.methods[0])==null?void 0:S.name})}},[oe("rect",{x:d.x,y:d.y,width:"170",height:"44",rx:"7",fill:d.center?"#1f2533":"#12151d",stroke:d.center?"#38bdf8":"#262c3b","stroke-width":"2"},null,8,RP),oe("text",{x:d.x+10,y:d.y+18,fill:"#e2e8f0","font-size":"11","font-weight":"700"},Ie(d.cls.name.slice(0,22)),9,CP),oe("text",{x:d.x+10,y:d.y+34,fill:"#8a96a8","font-size":"9","font-family":"monospace"},Ie(d.cls.methods.length)+" methods",9,PP)],8,wP))),128))])),oe("div",null,[p[3]||(p[3]=oe("strong",null,"Methods — Click Any Function to Render Live AST Control-Flow Graph",-1)),oe("div",DP,[(Ce(!0),Ne(it,null,Rt(u.value.methods,d=>(Ce(),Ne("button",{key:d.name,type:"button",class:fn(["ra-method-chip",{"is-active":f.value===d.name}]),onClick:b=>i("navigate",{page:"uml",cls:u.value.id,fn:d.name})},Ie(d.name)+Ie(d.signature),11,LP))),128))])]),a.value?(Ce(),Ne("div",UP,"Loading CFG chunk...")):o.value&&f.value&&o.value.methods[f.value]?(Ce(),Di(pP,{key:1,cfg:o.value.methods[f.value]},null,8,["cfg"])):pr("",!0)])):pr("",!0)]))}}),OP={class:"ra-app-root ra-deck-shell"},NP={class:"ra-deck-nav"},FP={class:"ra-deck-tabs"},BP=["onClick"],zP={class:"ra-deck-content"},HP={key:0,class:"ra-deck-card"},kP={key:1,class:"ra-deck-card"},VP=gi({__name:"AppDeck",setup(t){const{nav:e,navigate:n}=vS(),i=ri(null),r=ri(""),s=[{id:"main",label:"1. Main Phases"},{id:"phase",label:"2. Phase Detail"},{id:"milestones",label:"3. Milestones"},{id:"milestone",label:"4. Milestone Detail"},{id:"uml",label:"5. UML & Function CFG"},{id:"module",label:"6. Module Flow"}];return Ea(async()=>{try{i.value=await pS()}catch(o){r.value=`Serve docs/plans/ via HTTP to load JSON bundles (${String(o)}).`}}),(o,a)=>(Ce(),Ne("div",OP,[oe("nav",NP,[a[0]||(a[0]=oe("div",{class:"ra-flex-row"},[oe("strong",null,"ResonantAudio Architecture Deck")],-1)),oe("div",FP,[(Ce(),Ne(it,null,Rt(s,l=>oe("button",{key:l.id,type:"button",class:fn(["ra-btn ra-btn--sm",{"ra-btn--primary":Ze(e).page===l.id}]),onClick:c=>Ze(n)({page:l.id,p:Ze(e).p,m:Ze(e).m,mod:Ze(e).mod,cls:Ze(e).cls,fn:Ze(e).fn})},Ie(l.label),11,BP)),64))])]),oe("main",zP,[r.value?(Ce(),Ne("div",HP,Ie(r.value),1)):i.value?(Ce(),Ne(it,{key:2},[Ze(e).page==="main"?(Ce(),Di(OA,{key:0,phases:i.value.phases,metadata:i.value.metadata,onNavigate:Ze(n)},null,8,["phases","metadata","onNavigate"])):Ze(e).page==="phase"?(Ce(),Di(aP,{key:1,phases:i.value.phases,milestones:i.value.milestones,"selected-phase-id":Ze(e).p,onNavigate:Ze(n)},null,8,["phases","milestones","selected-phase-id","onNavigate"])):Ze(e).page==="milestones"?(Ce(),Di(A1,{key:2,milestones:i.value.milestones,onNavigate:Ze(n)},null,8,["milestones","onNavigate"])):Ze(e).page==="milestone"?(Ce(),Di(XA,{key:3,milestones:i.value.milestones,"selected-id":Ze(e).m,onNavigate:Ze(n)},null,8,["milestones","selected-id","onNavigate"])):Ze(e).page==="uml"?(Ce(),Di(IP,{key:4,classes:i.value.classes,edges:i.value.edges,"selected-class-id":Ze(e).cls,"selected-fn-name":Ze(e).fn,onNavigate:Ze(n)},null,8,["classes","edges","selected-class-id","selected-fn-name","onNavigate"])):(Ce(),Di(Y1,{key:5,modules:i.value.modules,classes:i.value.classes,"selected-mod":Ze(e).mod,onNavigate:Ze(n)},null,8,["modules","classes","selected-mod","onNavigate"]))],64)):(Ce(),Ne("div",kP,"Loading AST/CFG & Plan bundles..."))])]))}});Fv(VP).mount("#ra-deck-root")});export default GP();
