var bg=(t,e)=>()=>(e||t((e={exports:{}}).exports,e),e.exports);var ML=bg((ui,fi)=>{(function(){const e=document.createElement("link").relList;if(e&&e.supports&&e.supports("modulepreload"))return;for(const r of document.querySelectorAll('link[rel="modulepreload"]'))i(r);new MutationObserver(r=>{for(const s of r)if(s.type==="childList")for(const o of s.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&i(o)}).observe(document,{childList:!0,subtree:!0});function n(r){const s={};return r.integrity&&(s.integrity=r.integrity),r.referrerPolicy&&(s.referrerPolicy=r.referrerPolicy),r.crossOrigin==="use-credentials"?s.credentials="include":r.crossOrigin==="anonymous"?s.credentials="omit":s.credentials="same-origin",s}function i(r){if(r.ep)return;r.ep=!0;const s=n(r);fetch(r.href,s)}})();/**
* @vue/shared v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/function tu(t){const e=Object.create(null);for(const n of t.split(","))e[n]=1;return n=>n in e}const ht={},ar=[],Hn=()=>{},Ih=()=>!1,ya=t=>t.charCodeAt(0)===111&&t.charCodeAt(1)===110&&(t.charCodeAt(2)>122||t.charCodeAt(2)<97),Sa=t=>t.startsWith("onUpdate:"),Lt=Object.assign,nu=(t,e)=>{const n=t.indexOf(e);n>-1&&t.splice(n,1)},Tg=Object.prototype.hasOwnProperty,nt=(t,e)=>Tg.call(t,e),Ve=Array.isArray,Ni=t=>rs(t)==="[object Map]",mr=t=>rs(t)==="[object Set]",Ju=t=>rs(t)==="[object Date]",qe=t=>typeof t=="function",bt=t=>typeof t=="string",Wn=t=>typeof t=="symbol",dt=t=>t!==null&&typeof t=="object",Oh=t=>(dt(t)||qe(t))&&qe(t.then)&&qe(t.catch),Nh=Object.prototype.toString,rs=t=>Nh.call(t),Ag=t=>rs(t).slice(8,-1),Fh=t=>rs(t)==="[object Object]",iu=t=>bt(t)&&t!=="NaN"&&t[0]!=="-"&&""+parseInt(t,10)===t,Us=tu(",key,ref,ref_for,ref_key,onVnodeBeforeMount,onVnodeMounted,onVnodeBeforeUpdate,onVnodeUpdated,onVnodeBeforeUnmount,onVnodeUnmounted"),wg=1e4,Ma=t=>{let e=Object.create(null),n=0;return(i=>{const r=e[i];return r!==void 0?r:(++n>wg&&(e=Object.create(null),n=1),e[i]=t(i))})},Rg=/-\w/g,Tn=Ma(t=>t.replace(Rg,e=>e.slice(1).toUpperCase())),Cg=/\B([A-Z])/g,Mr=Ma(t=>t.replace(Cg,"-$1").toLowerCase()),Bh=Ma(t=>t.charAt(0).toUpperCase()+t.slice(1)),Wa=Ma(t=>t?`on${Bh(t)}`:""),Bn=(t,e)=>!Object.is(t,e),Xo=(t,...e)=>{for(let n=0;n<t.length;n++)t[n](...e)},zh=(t,e,n,i=!1)=>{Object.defineProperty(t,e,{configurable:!0,enumerable:!1,writable:i,value:n})},to=t=>{const e=parseFloat(t);return isNaN(e)?t:e};let Qu;const Ea=()=>Qu||(Qu=typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:typeof global<"u"?global:{});function ss(t){if(Ve(t)){const e={};for(let n=0;n<t.length;n++){const i=t[n],r=bt(i)?Ug(i):ss(i);if(r)for(const s in r)e[s]=r[s]}return e}else if(bt(t)||dt(t))return t}const Pg=/;(?![^(]*\))/g,Dg=/:([^]+)/,Lg=/"(?:[^"\\]|\\[^])*"|'(?:[^'\\]|\\[^])*'|\\[^]|\/\*[^]*?\*\//g;function Ug(t){const e={};return t.replace(Lg,n=>n.startsWith("/*")?"":n).split(Pg).forEach(n=>{if(n){const i=n.split(Dg);i.length>1&&(e[i[0].trim()]=i[1].trim())}}),e}function Bt(t){let e="";if(bt(t))e=t;else if(Ve(t))for(let n=0;n<t.length;n++){const i=Bt(t[n]);i&&(e+=i+" ")}else if(dt(t))for(const n in t)t[n]&&(e+=n+" ");return e.trim()}const Ig="itemscope,allowfullscreen,disablepictureinpicture,disableremoteplayback,formnovalidate,ismap,nomodule,novalidate,playsinline,readonly",Og=tu(Ig);function kh(t){return!!t||t===""}function Ng(t,e,n){if(t.length!==e.length)return!1;let i=!0;for(let r=0;i&&r<t.length;r++)i=zi(t[r],e[r],n);return i}function ef(t,e,n){if(t.size!==e.size)return!1;const i=Array.from(e),r=new Uint8Array(i.length);for(const s of t){let o=-1;for(let a=0;a<i.length;a++)if(!r[a]&&zi(s,i[a],n)){o=a;break}if(o<0)return!1;r[o]=1}return!0}function Fg(t,e,n){let i=Ni(t),r=Ni(e);if(i||r||(i=mr(t),r=mr(e),i||r))return i&&r?ef(t,e,n):!1;const s=Object.keys(t).length,o=Object.keys(e).length;if(s!==o)return!1;for(const a in t){const l=nt(t,a),c=nt(e,a);if(l&&!c||!l&&c||!zi(t[a],e[a],n))return!1}return nf(t)===nf(e)}function tf(t,e,n,i){n||(n=[new Map,new Map]);const[r,s]=n;if(r.has(t)||s.has(e))return r.get(t)===e&&s.get(e)===t;r.set(t,e),s.set(e,t);const o=i(t,e,n);return r.delete(t),s.delete(e),o}function zi(t,e,n){if(t===e)return!0;let i=Ju(t),r=Ju(e);return i||r?i&&r?t.getTime()===e.getTime():!1:(i=Wn(t),r=Wn(e),i||r?t===e:(i=Ve(t),r=Ve(e),i||r?i&&r?tf(t,e,n,Ng):!1:(i=dt(t),r=dt(e),i||r?!i||!r?!1:tf(t,e,n,Fg):String(t)===String(e))))}function Bg(t,e){return t.findIndex(n=>zi(n,e))}function nf(t){return Object.getPrototypeOf(t)===null&&t[Symbol.toPrimitive]==null&&typeof t.toString!="function"&&typeof t.valueOf!="function"?rs(t):String(t)}const Hh=t=>!!(t&&t.__v_isRef===!0),fe=t=>bt(t)?t:t==null?"":Ve(t)||dt(t)&&(t.toString===Nh||!qe(t.toString))?Hh(t)?fe(t.value):JSON.stringify(t,Vh,2):String(t),Vh=(t,e)=>Hh(e)?Vh(t,e.value):Ni(e)?{[`Map(${e.size})`]:[...e.entries()].reduce((n,[i,r],s)=>(n[$a(i,s)+" =>"]=r,n),{})}:mr(e)?{[`Set(${e.size})`]:[...e.values()].map(n=>$a(n))}:Wn(e)?$a(e):dt(e)&&!Ve(e)&&!Fh(e)?String(e):e,$a=(t,e="")=>{var n;return Wn(t)?`Symbol(${(n=t.description)!=null?n:e})`:t};/**
* @vue/reactivity v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/let Rt;class Gh{constructor(e=!1){this.detached=e,this._active=!0,this._on=0,this.effects=[],this.cleanups=[],this._isPaused=!1,this._warnOnRun=!0,this.__v_skip=!0,!e&&Rt&&(Rt.active?(this.parent=Rt,this.index=(Rt.scopes||(Rt.scopes=[])).push(this)-1):(this._active=!1,this._warnOnRun=!1))}get active(){return this._active}pause(){if(this._active){this._isPaused=!0;let e,n;if(this.scopes){const i=this.scopes.slice();for(e=0,n=i.length;e<n;e++)i[e].pause()}for(e=0,n=this.effects.length;e<n;e++)this.effects[e].pause()}}resume(){if(this._active&&this._isPaused){this._isPaused=!1;let e,n;if(this.scopes){const r=this.scopes.slice();for(e=0,n=r.length;e<n;e++)r[e].resume()}const i=this.effects.slice();for(e=0,n=i.length;e<n;e++)i[e].resume()}}run(e){if(this._active){const n=Rt;try{return Rt=this,e()}finally{Rt=n}}}on(){++this._on===1&&(this.prevScope=Rt,Rt=this)}off(){if(this._on>0&&--this._on===0){if(Rt===this)Rt=this.prevScope;else{let e=Rt;for(;e;){if(e.prevScope===this){e.prevScope=this.prevScope;break}e=e.prevScope}}this.prevScope=void 0}}stop(e){if(this._active){this._active=!1;let n,i;for(n=0,i=this.effects.length;n<i;n++)this.effects[n].stop();for(this.effects.length=0,n=0,i=this.cleanups.length;n<i;n++)this.cleanups[n]();if(this.cleanups.length=0,this.scopes){const r=this.scopes.slice();for(n=0,i=r.length;n<i;n++)r[n].stop(!0);this.scopes.length=0}if(!this.detached&&this.parent&&!e){const r=this.parent.scopes.pop();r&&r!==this&&(this.parent.scopes[this.index]=r,r.index=this.index)}this.parent=void 0}}}function Wh(){return Rt}function zg(t,e=!1){Rt&&(Rt.active?Rt.cleanups.push(t):t())}let _t;const Xa=new WeakSet;class $h{constructor(e){this.fn=e,this.deps=void 0,this.depsTail=void 0,this.flags=5,this.next=void 0,this.cleanup=void 0,this.scheduler=void 0,Rt&&(Rt.active?Rt.effects.push(this):this.flags&=-2)}pause(){this.flags|=64}resume(){this.flags&64&&(this.flags&=-65,Xa.has(this)&&(Xa.delete(this),this.trigger()))}notify(){this.flags&2&&!(this.flags&32)||this.flags&8||qh(this)}run(){if(!(this.flags&1))return this.fn();this.flags|=2,rf(this),jh(this);const e=_t,n=An;_t=this,An=!0;try{return this.fn()}finally{Yh(this),_t=e,An=n,this.flags&=-3}}stop(){if(this.flags&1){for(let e=this.deps;e;e=e.nextDep)ou(e);this.deps=this.depsTail=void 0,rf(this),this.onStop&&this.onStop(),this.flags&=-2}}trigger(){this.flags&64?Xa.add(this):this.scheduler?this.scheduler():this.runIfDirty()}runIfDirty(){ql(this)&&this.run()}get dirty(){return ql(this)}}let Xh=0,Is,Os;function qh(t,e=!1){if(t.flags|=8,e){t.next=Os,Os=t;return}t.next=Is,Is=t}function ru(){Xh++}function su(){if(--Xh>0)return;if(Os){let e=Os;for(Os=void 0;e;){const n=e.next;e.next=void 0,e.flags&=-9,e=n}}let t;for(;Is;){let e=Is;for(Is=void 0;e;){const n=e.next;if(e.next=void 0,e.flags&=-9,e.flags&1)try{e.trigger()}catch(i){t||(t=i)}e=n}}if(t)throw t}function jh(t){for(let e=t.deps;e;e=e.nextDep)e.version=-1,e.prevActiveLink=e.dep.activeLink,e.dep.activeLink=e}function Yh(t){let e,n=t.depsTail,i=n;for(;i;){const r=i.prevDep;i.version===-1?(i===n&&(n=r),ou(i),kg(i)):e=i,i.dep.activeLink=i.prevActiveLink,i.prevActiveLink=void 0,i=r}t.deps=e,t.depsTail=n}function ql(t){for(let e=t.deps;e;e=e.nextDep)if(e.dep.version!==e.version||e.dep.computed&&(Kh(e.dep.computed)||e.dep.version!==e.version))return!0;return!!t._dirty}function Kh(t){if(t.flags&4&&!(t.flags&16)||(t.flags&=-17,t.globalVersion===Gs)||(t.globalVersion=Gs,!t.isSSR&&t.flags&128&&(!t.deps&&!t._dirty||!ql(t))))return;t.flags|=2;const e=t.dep,n=_t,i=An;_t=t,An=!0;try{jh(t);const r=t.fn(t._value);(e.version===0||Bn(r,t._value))&&(t.flags|=128,t._value=r,e.version++)}catch(r){throw e.version++,r}finally{_t=n,An=i,Yh(t),t.flags&=-3}}function ou(t,e=!1){const{dep:n,prevSub:i,nextSub:r}=t;if(i&&(i.nextSub=r,t.prevSub=void 0),r&&(r.prevSub=i,t.nextSub=void 0),n.subs===t&&(n.subs=i,!i&&n.computed)){n.computed.flags&=-5;for(let s=n.computed.deps;s;s=s.nextDep)ou(s,!0)}!e&&!--n.sc&&n.map&&n.map.delete(n.key)}function kg(t){const{prevDep:e,nextDep:n}=t;e&&(e.nextDep=n,t.prevDep=void 0),n&&(n.prevDep=e,t.nextDep=void 0)}let An=!0;const Zh=[];function $n(){Zh.push(An),An=!1}function Xn(){const t=Zh.pop();An=t===void 0?!0:t}function rf(t){const{cleanup:e}=t;if(t.cleanup=void 0,e){const n=_t;_t=void 0;try{e()}finally{_t=n}}}let Gs=0;class Hg{constructor(e,n){this.sub=e,this.dep=n,this.version=n.version,this.nextDep=this.prevDep=this.nextSub=this.prevSub=this.prevActiveLink=void 0}}class au{constructor(e){this.computed=e,this.version=0,this.activeLink=void 0,this.subs=void 0,this.map=void 0,this.key=void 0,this.sc=0,this.__v_skip=!0}track(e){if(!_t||!An||_t===this.computed)return;let n=this.activeLink;if(n===void 0||n.sub!==_t)n=this.activeLink=new Hg(_t,this),_t.deps?(n.prevDep=_t.depsTail,_t.depsTail.nextDep=n,_t.depsTail=n):_t.deps=_t.depsTail=n,Jh(n);else if(n.version===-1&&(n.version=this.version,n.nextDep)){const i=n.nextDep;i.prevDep=n.prevDep,n.prevDep&&(n.prevDep.nextDep=i),n.prevDep=_t.depsTail,n.nextDep=void 0,_t.depsTail.nextDep=n,_t.depsTail=n,_t.deps===n&&(_t.deps=i)}return n}trigger(e){this.version++,Gs++,this.notify(e)}notify(e){ru();try{for(let n=this.subs;n;n=n.prevSub)n.sub.notify()&&n.sub.dep.notify()}finally{su()}}}function Jh(t){if(t.dep.sc++,t.sub.flags&4){const e=t.dep.computed;if(e&&!t.dep.subs){e.flags|=20;for(let i=e.deps;i;i=i.nextDep)Jh(i)}const n=t.dep.subs;n!==t&&(t.prevSub=n,n&&(n.nextSub=t)),t.dep.subs=t}}const jl=new WeakMap,dr=Symbol(""),Yl=Symbol(""),Yr=Symbol("");function Ft(t,e,n){if(An&&_t){let i=jl.get(t);i||jl.set(t,i=new Map);let r=i.get(n);r||(i.set(n,r=new au),r.map=i,r.key=n),r.track()}}function oi(t,e,n,i,r,s){const o=jl.get(t);if(!o){Gs++;return}const a=l=>{l&&l.trigger()};if(ru(),e==="clear")o.forEach(a);else{const l=Ve(t),c=l&&iu(n);if(l&&n==="length"){const u=Number(i);o.forEach((f,d)=>{(d==="length"||d===Yr||!Wn(d)&&d>=u)&&a(f)})}else switch((n!==void 0||o.has(void 0))&&a(o.get(n)),c&&a(o.get(Yr)),e){case"add":l?c&&a(o.get("length")):(a(o.get(dr)),Ni(t)&&a(o.get(Yl)));break;case"delete":l||(a(o.get(dr)),Ni(t)&&a(o.get(Yl)));break;case"set":Ni(t)&&a(o.get(dr));break}}su()}function Tr(t){const e=st(t);return e===t||(Ft(e,"iterate",Yr),ln(t))?e:Rn(t)?di(t)?e.map(n=>ki(un(n))):e.map(ki):e.map(un)}function ba(t){return Ft(t=st(t),"iterate",Yr),t}const Vg=t=>ki(un(t));function ri(t){return Rn(t)?di(t)?Vg:ki:un}const Gg={__proto__:null,[Symbol.iterator](){return qa(this,Symbol.iterator,ri(this))},concat(...t){return Tr(this).concat(...t.map(e=>Ve(e)?Tr(e):e))},entries(){const t=ri(this);return qa(this,"entries",e=>(e[1]=t(e[1]),e))},every(t,e){return Kn(this,"every",t,e,void 0,arguments)},filter(t,e){return Kn(this,"filter",t,e,n=>n.map(ri(this)),arguments)},find(t,e){return Kn(this,"find",t,e,n=>ri(this)(n),arguments)},findIndex(t,e){return Kn(this,"findIndex",t,e,void 0,arguments)},findLast(t,e){return Kn(this,"findLast",t,e,n=>ri(this)(n),arguments)},findLastIndex(t,e){return Kn(this,"findLastIndex",t,e,void 0,arguments)},forEach(t,e){return Kn(this,"forEach",t,e,void 0,arguments)},includes(...t){return ja(this,"includes",t)},indexOf(...t){return ja(this,"indexOf",t)},join(t){return Tr(this).join(t)},lastIndexOf(...t){return ja(this,"lastIndexOf",t)},map(t,e){return Kn(this,"map",t,e,void 0,arguments)},pop(){return gs(this,"pop")},push(...t){return gs(this,"push",t)},reduce(t,...e){return of(this,"reduce",t,e)},reduceRight(t,...e){return of(this,"reduceRight",t,e)},shift(){return gs(this,"shift")},some(t,e){return Kn(this,"some",t,e,void 0,arguments)},splice(...t){return gs(this,"splice",t)},toReversed(){return Tr(this).toReversed()},toSorted(t){return Tr(this).toSorted(t)},toSpliced(...t){return Tr(this).toSpliced(...t)},unshift(...t){return gs(this,"unshift",t)},values(){return qa(this,"values",ri(this))}};function qa(t,e,n){const i=ba(t),r=i[e],s=r.call(i);if(i!==t&&!ln(t)){if(s[Symbol.toStringTag]==="Array Iterator"){const o=Object.create(Object.getPrototypeOf(s));return o.next=()=>sf(s.next(),n),r!==Qh[e]&&Object.defineProperties(o,{return:{get(){const a=s.return;return typeof a=="function"?a.bind(s):a}},throw:{get(){const a=s.throw;return typeof a=="function"?a.bind(s):a}}}),o}s._next=s.next,s.next=()=>sf(s._next(),n)}return s}function sf(t,e){return t.done||(t.value=e(t.value)),t}const Qh=Array.prototype;function Kn(t,e,n,i,r,s){const o=ba(t),a=o!==t&&!ln(t),l=o[e];if(l!==Qh[e]){const f=l.apply(t,s);return a?un(f):f}let c=n;if(o!==t)if(a){const f=ri(t);c=function(d,p){return n.call(this,f(d),p,t)}}else n.length>2&&(c=function(f,d){return n.call(this,f,d,t)});const u=l.call(o,c,i);return a&&r?r(u):u}function of(t,e,n,i){const r=ba(t),s=r!==t&&!ln(t);let o=n,a=!1;if(r!==t)if(s){const c=ri(t);a=i.length===0,o=function(u,f,d){return a&&(a=!1,u=c(u)),n.call(this,u,c(f),d,t)}}else n.length>3&&(o=function(c,u,f){return n.call(this,c,u,f,t)});const l=r[e](o,...i);return a?ri(t)(l):l}function ja(t,e,n){const i=st(t);Ft(i,"iterate",Yr);const r=i[e](...n);return(r===-1||r===!1)&&fu(n[0])?(n[0]=st(n[0]),i[e](...n)):r}function gs(t,e,n=[]){$n(),ru();const i=st(t)[e].apply(t,n);return su(),Xn(),i}const Wg=tu("__proto__,__v_isRef,__isVue"),ep=new Set(Object.getOwnPropertyNames(Symbol).filter(t=>t!=="arguments"&&t!=="caller").map(t=>Symbol[t]).filter(Wn));function $g(t){Wn(t)||(t=String(t));const e=st(this);return Ft(e,"has",t),e.hasOwnProperty(t)}class tp{constructor(e=!1,n=!1){this._isReadonly=e,this._isShallow=n}get(e,n,i){if(n==="__v_skip")return e.__v_skip;const r=this._isReadonly,s=this._isShallow;if(n==="__v_isReactive")return!r;if(n==="__v_isReadonly")return r;if(n==="__v_isShallow")return s;if(n==="__v_raw")return i===(r?s?t_:sp:s?rp:ip).get(e)||Object.getPrototypeOf(e)===Object.getPrototypeOf(i)?e:void 0;const o=Ve(e);if(!r){let l;if(o&&(l=Gg[n]))return l;if(n==="hasOwnProperty")return $g}const a=Reflect.get(e,n,zt(e)?e:i);if((Wn(n)?ep.has(n):Wg(n))||(r||Ft(e,"get",n),s))return a;if(zt(a)){const l=o&&iu(n)?a:a.value;return r&&dt(l)?Zl(l):l}return dt(a)?r?Zl(a):cu(a):a}}class np extends tp{constructor(e=!1){super(!1,e)}set(e,n,i,r){let s=e[n];const o=Ve(e)&&iu(n);if(!this._isShallow){const c=Rn(s);if(!ln(i)&&!Rn(i)&&(s=st(s),i=st(i)),!o&&zt(s)&&!zt(i))return c||(s.value=i),!0}const a=o?Number(n)<e.length:nt(e,n),l=Reflect.set(e,n,i,zt(e)?e:r);return e===st(r)&&l&&(a?Bn(i,s)&&oi(e,"set",n,i):oi(e,"add",n,i)),l}deleteProperty(e,n){const i=nt(e,n);e[n];const r=Reflect.deleteProperty(e,n);return r&&i&&oi(e,"delete",n,void 0),r}has(e,n){const i=Reflect.has(e,n);return(!Wn(n)||!ep.has(n))&&Ft(e,"has",n),i}ownKeys(e){return Ft(e,"iterate",Ve(e)?"length":dr),Reflect.ownKeys(e)}}class Xg extends tp{constructor(e=!1){super(!0,e)}set(e,n){return!0}deleteProperty(e,n){return!0}}const qg=new np,jg=new Xg,Yg=new np(!0),Kl=t=>t,mo=t=>Reflect.getPrototypeOf(t);function Kg(t,e,n){return function(...i){const r=this.__v_raw,s=st(r),o=Ni(s),a=t==="entries"||t===Symbol.iterator&&o,l=t==="keys"&&o,c=r[t](...i),u=n?Kl:e?ki:un;return!e&&Ft(s,"iterate",l?Yl:dr),Lt(Object.create(c),{next(){const{value:f,done:d}=c.next();return d?{value:f,done:d}:{value:a?[u(f[0]),u(f[1])]:u(f),done:d}}})}}function go(t){return function(...e){return t==="delete"?!1:t==="clear"?void 0:this}}function Zg(t,e){const n={get(r){const s=this.__v_raw,o=st(s),a=st(r);t||(Bn(r,a)&&Ft(o,"get",r),Ft(o,"get",a));const{has:l}=mo(o),c=e?Kl:t?ki:un;if(l.call(o,r))return c(s.get(r));if(l.call(o,a))return c(s.get(a));s!==o&&s.get(r)},get size(){const r=this.__v_raw;return!t&&Ft(st(r),"iterate",dr),r.size},has(r){const s=this.__v_raw,o=st(s),a=st(r);return t||(Bn(r,a)&&Ft(o,"has",r),Ft(o,"has",a)),r===a?s.has(r):s.has(r)||s.has(a)},forEach(r,s){const o=this,a=o.__v_raw,l=st(a),c=e?Kl:t?ki:un;return!t&&Ft(l,"iterate",dr),a.forEach((u,f)=>r.call(s,c(u),c(f),o))}};return Lt(n,t?{add:go("add"),set:go("set"),delete:go("delete"),clear:go("clear")}:{add(r){const s=st(this),o=mo(s),a=st(r),l=!e&&!ln(r)&&!Rn(r)?a:r;return o.has.call(s,l)||Bn(r,l)&&o.has.call(s,r)||Bn(a,l)&&o.has.call(s,a)||(s.add(l),oi(s,"add",l,l)),this},set(r,s){!e&&!ln(s)&&!Rn(s)&&(s=st(s));const o=st(this),{has:a,get:l}=mo(o);let c=a.call(o,r);c||(r=st(r),c=a.call(o,r));const u=l.call(o,r);return o.set(r,s),c?Bn(s,u)&&oi(o,"set",r,s):oi(o,"add",r,s),this},delete(r){const s=st(this),{has:o,get:a}=mo(s);let l=o.call(s,r);l||(r=st(r),l=o.call(s,r)),a&&a.call(s,r);const c=s.delete(r);return l&&oi(s,"delete",r,void 0),c},clear(){const r=st(this),s=r.size!==0,o=r.clear();return s&&oi(r,"clear",void 0,void 0),o}}),["keys","values","entries",Symbol.iterator].forEach(r=>{n[r]=Kg(r,t,e)}),n}function lu(t,e){const n=Zg(t,e);return(i,r,s)=>r==="__v_isReactive"?!t:r==="__v_isReadonly"?t:r==="__v_isShallow"?e:r==="__v_raw"?i:Reflect.get(nt(n,r)&&r in i?n:i,r,s)}const Jg={get:lu(!1,!1)},Qg={get:lu(!1,!0)},e_={get:lu(!0,!1)},ip=new WeakMap,rp=new WeakMap,sp=new WeakMap,t_=new WeakMap;function n_(t){switch(t){case"Object":case"Array":return 1;case"Map":case"Set":case"WeakMap":case"WeakSet":return 2;default:return 0}}function cu(t){return Rn(t)?t:uu(t,!1,qg,Jg,ip)}function i_(t){return uu(t,!1,Yg,Qg,rp)}function Zl(t){return uu(t,!0,jg,e_,sp)}function uu(t,e,n,i,r){if(!dt(t)||t.__v_raw&&!(e&&t.__v_isReactive)||t.__v_skip||!Object.isExtensible(t))return t;const s=r.get(t);if(s)return s;const o=n_(Ag(t));if(o===0)return t;const a=new Proxy(t,o===2?i:n);return r.set(t,a),a}function di(t){return Rn(t)?di(t.__v_raw):!!(t&&t.__v_isReactive)}function Rn(t){return!!(t&&t.__v_isReadonly)}function ln(t){return!!(t&&t.__v_isShallow)}function fu(t){return t?!!t.__v_raw:!1}function st(t){const e=t&&t.__v_raw;return e?st(e):t}function r_(t){return!nt(t,"__v_skip")&&Object.isExtensible(t)&&zh(t,"__v_skip",!0),t}const un=t=>dt(t)?cu(t):t,ki=t=>dt(t)?Zl(t):t;function zt(t){return t?t.__v_isRef===!0:!1}function on(t){return s_(t,!1)}function s_(t,e){return zt(t)?t:new o_(t,e)}class o_{constructor(e,n){this.dep=new au,this.__v_isRef=!0,this.__v_isShallow=!1,this._rawValue=n?e:st(e),this._value=n?e:un(e),this.__v_isShallow=n}get value(){return this.dep.track(),this._value}set value(e){const n=this._rawValue,i=this.__v_isShallow||ln(e)||Rn(e);e=i?e:st(e),Bn(e,n)&&(this._rawValue=e,this._value=i?e:un(e),this.dep.trigger())}}function Ge(t){return zt(t)?t.value:t}const a_={get:(t,e,n)=>e==="__v_raw"?t:Ge(Reflect.get(t,e,n)),set:(t,e,n,i)=>{const r=t[e];return zt(r)&&!zt(n)?(r.value=n,!0):Reflect.set(t,e,n,i)}};function op(t){return di(t)?t:new Proxy(t,a_)}class l_{constructor(e,n,i){this.fn=e,this.setter=n,this._value=void 0,this.dep=new au(this),this.__v_isRef=!0,this.deps=void 0,this.depsTail=void 0,this.flags=16,this.globalVersion=Gs-1,this.next=void 0,this.effect=this,this.__v_isReadonly=!n,this.isSSR=i}notify(){if(this.flags|=16,!(this.flags&8)&&_t!==this)return qh(this,!0),!0}get value(){const e=this.dep.track();return Kh(this),e&&(e.version=this.dep.version),this._value}set value(e){this.setter&&this.setter(e)}}function c_(t,e,n=!1){let i,r;return qe(t)?i=t:(i=t.get,r=t.set),new l_(i,r,n)}const _o={},aa=new WeakMap;let tr;function u_(t,e=!1,n=tr){if(n){let i=aa.get(n);i||aa.set(n,i=[]),i.push(t)}}function f_(t,e,n=ht){const{immediate:i,deep:r,once:s,scheduler:o,augmentJob:a,call:l,onStop:c}=n,u=R=>r?R:ln(R)||r===!1||r===0?Un(R,1):Un(R);let f,d,p,g,x=!1,m=!1;if(zt(t)?(d=()=>t.value,x=ln(t)):di(t)?(d=()=>u(t),x=!0):Ve(t)?(m=!0,x=t.some(R=>di(R)||ln(R)),d=()=>t.map(R=>{if(zt(R))return R.value;if(di(R))return u(R);if(qe(R))return l?l(R,2):R()})):qe(t)?e?d=l?()=>l(t,2):t:d=()=>{if(p){$n();try{p()}finally{Xn()}}const R=tr;tr=f;try{return l?l(t,3,[g]):t(g)}finally{tr=R}}:d=Hn,e&&r){const R=d,D=r===!0?1/0:r;d=()=>Un(R(),m?D+1:D)}const h=Wh(),S=()=>{f.stop(),h&&h.active&&nu(h.effects,f)};let y=!1;if(s&&e){const R=e;e=(...D)=>{y=!0;try{return R(...D)}finally{S()}}}let _=m?new Array(t.length).fill(_o):_o;const O=R=>{if(!(y||!(f.flags&1)||!f.dirty&&!R))if(e){const D=f.run();if(R||r||x||(m?D.some((I,T)=>Bn(I,_[T])):Bn(D,_))){const I=tr;$n();try{p&&p(),tr=f;const T=[D,_===_o?void 0:m&&_[0]===_o?[]:_,g];_=D,l?l(e,3,T):e(...T)}finally{tr=I,Xn()}}}else f.run()};return a&&a(O),f=new $h(d),f.scheduler=o?()=>o(O,!1):O,g=R=>u_(R,!1,f),p=f.onStop=()=>{const R=aa.get(f);if(R){if(l)l(R,4);else for(const D of R)D();aa.delete(f)}},c&&(f.onStop=()=>{p(),c()}),e?i?O(!0):_=f.run():o?o(O.bind(null,!0),!0):f.run(),S.pause=f.pause.bind(f),S.resume=f.resume.bind(f),S.stop=S,S}function Un(t,e=1/0,n){if(e<=0||!dt(t)||t.__v_skip||(n=n||new Map,(n.get(t)||0)>=e))return t;if(n.set(t,e),e--,zt(t))Un(t.value,e,n);else if(Ve(t))if(di(t)&&!Rn(t)&&!ln(t)){const i=st(t);Ft(i,"iterate",Yr);for(let r=0;r<i.length;r++){const s=i[r];Un(zt(s)?s:un(s),e,n)}}else for(let i=0;i<t.length;i++)Un(t[i],e,n);else if(mr(t)||Ni(t))t.forEach(i=>{Un(i,e,n)});else if(Fh(t)){for(const r in t)Un(t[r],e,n);const i=st(t);for(const r of Object.getOwnPropertySymbols(i))Object.prototype.propertyIsEnumerable.call(i,r)&&Un(t[r],e,n)}return t}/**
* @vue/runtime-core v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/function no(t,e,n,i){try{return i?t(...i):t()}catch(r){Ta(r,e,n)}}function Cn(t,e,n,i){if(qe(t)){const r=no(t,e,n,i);return r&&Oh(r)&&r.catch(s=>{Ta(s,e,n,void 0,!0)}),r}if(Ve(t)){const r=[];for(let s=0;s<t.length;s++)r.push(Cn(t[s],e,n,i));return r}}function Ta(t,e,n,i=!0,r=!1){const s=e?e.vnode:null,{errorHandler:o,throwUnhandledErrorInProduction:a}=e&&e.appContext.config||ht;if(e){let l=e.parent;const c=e.proxy,u=`https://vuejs.org/error-reference/#runtime-${n}`;for(;l;){const f=l.ec;if(f&&!l.isUnmounted&&(!r||l.scope.active)){for(let d=0;d<f.length;d++)if(f[d](t,c,u)===!1)return}l=l.parent}if(o){$n(),no(o,null,10,[t,c,u]),Xn();return}}d_(t,n,s,i,a)}function d_(t,e,n,i=!0,r=!1){if(r)throw t;console.error(t)}const Xt=[];let Mn=-1;const In=[];let Li=null,Hr=0;const ap=Promise.resolve();let la=null;function lp(t){const e=la||ap;return t?e.then(this?t.bind(this):t):e}function h_(t){let e=Mn+1,n=Xt.length;for(;e<n;){const i=e+n>>>1,r=Xt[i],s=Ws(r);s<t||s===t&&r.flags&2?e=i+1:n=i}return e}function du(t){if(!(t.flags&1)){const e=Ws(t),n=Xt[Xt.length-1];!n||!(t.flags&2)&&e>=Ws(n)?Xt.push(t):Xt.splice(h_(e),0,t),t.flags|=1,cp()}}function cp(){la||(la=ap.then(dp))}function p_(t){if(!Ve(t))Li&&t.id===-1?Li.splice(Hr+1,0,t):t.flags&1||(In.push(t),t.flags|=1);else for(let e=0;e<t.length;e++)In.push(t[e]);cp()}function up(t,e,n,i=Mn+1){for(;i<Xt.length;i++){const r=Xt[i];if(r&&r.flags&2){if(t&&r.id!==t.uid||e!==void 0&&!(r.id>=e))continue;Xt.splice(i,1),i=t?i-1:Mn,r.flags&4&&(r.flags&=-2),r(),r.flags&4||(r.flags&=-2)}}}function fp(t,e,n=0){if(In.length){let i=In,r=0;if(e){i=[];for(let o=0;o<In.length;o++){const a=In[o];(a.i!==void 0?!a.i||a.i.uid<n:e.has(a))?In[r++]=a:i.push(a)}}const s=[...new Set(i)].sort((o,a)=>Ws(o)-Ws(a));if(In.length=r,Li){for(let o=0;o<s.length;o++)Li.push(s[o]);return}for(Li=s,Hr=0;Hr<Li.length;Hr++){const o=Li[Hr];o.flags&4&&(o.flags&=-2),o.flags&8||o(),o.flags&=-2}Li=null,Hr=0}}let Ya=!1;function m_(t,e){if(Ya){t();return}const n=e===void 0?void 0:new Set(In);t(),Ya=!0;try{up(void 0,e),fp(void 0,n,e)}finally{Ya=!1}}const Ws=t=>t.id==null?t.flags&2?-1:1/0:t.id;function dp(t){try{for(Mn=0;Mn<Xt.length;Mn++){const e=Xt[Mn];e&&!(e.flags&8)&&(e.flags&4&&(e.flags&=-2),no(e,e.i,e.i?15:14),e.flags&4||(e.flags&=-2))}}finally{for(;Mn<Xt.length;Mn++){const e=Xt[Mn];e&&(e.flags&=-2)}Mn=-1,Xt.length=0,fp(),la=null,(Xt.length||In.length)&&dp()}}let mn=null,hp=null;function ca(t){const e=mn;return mn=t,hp=t&&t.type.__scopeId||null,e}function g_(t,e=mn,n){if(!e||t._n)return t;const i=(...r)=>{i._d&&vf(-1);const s=ca(e),o=hr.length;let a;try{a=t(...r)}finally{for(let l=hr.length;l>o;l--)Np();ca(s),i._d&&vf(1)}return a};return i._n=!0,i._c=!0,i._d=!0,i}function af(t,e){if(mn===null)return t;const n=Pa(mn),i=t.dirs||(t.dirs=[]);for(let r=0;r<e.length;r++){let[s,o,a,l=ht]=e[r];s&&(qe(s)&&(s={mounted:s,updated:s}),s.deep&&Un(o),i.push({dir:s,instance:n,value:o,oldValue:void 0,arg:a,modifiers:l}))}return t}function qi(t,e,n,i){let r=t;if(i==="beforeMount")t._mount=t;else if(i==="beforeUpdate"){const a=e&&e._mount;a&&(a._latest=t,t._mount=a)}else if(i==="mounted"){const a=t._latest;t._mount=t._latest=void 0,a&&(r=a,a._mount=void 0)}const s=r.dirs,o=e&&e.dirs;for(let a=0;a<s.length;a++){let l=s[a];o?l.oldValue=o[a].value:i==="mounted"&&l.oldValue!==void 0&&(l=Lt({},l,{oldValue:void 0}));let c=l.dir[i];c&&($n(),Cn(c,n,8,[t.el,l,r,e]),Xn())}}function __(t,e){if(qt){let n=qt.provides;const i=qt.parent&&qt.parent.provides;i===n&&(n=qt.provides=Object.create(i)),n[t]=e}}function qo(t,e,n=!1){const i=mv();if(i||Wr){let r=Wr?Wr._context.provides:i?i.parent==null||i.ce?i.vnode.appContext&&i.vnode.appContext.provides:i.parent.provides:void 0;if(r&&t in r)return r[t];if(arguments.length>1)return n&&qe(e)?e.call(i&&i.proxy):e}}const v_=Symbol.for("v-scx"),x_=()=>qo(v_);function Ns(t,e,n){return pp(t,e,n)}function pp(t,e,n=ht){const{immediate:i,deep:r,flush:s,once:o}=n,a=Lt({},n),l=e&&i||!e&&s!=="post";let c;if(js){if(s==="sync"){const g=x_();c=g.__watcherHandles||(g.__watcherHandles=[])}else if(!l){const g=()=>{};return g.stop=Hn,g.resume=Hn,g.pause=Hn,g}}let u=qt,f;if(u&&Wh()!==u.scope)if(u.scope.active){const g=u.scope.run(()=>new Gh);g.run(()=>zg(()=>Promise.resolve().then(()=>{u=null,f&&(f.i=null)}))),a.onStop=()=>g.stop()}else u=null;a.call=(g,x,m)=>Cn(g,u,x,m);let d=!1;s==="post"?a.scheduler=g=>{g.i=u,Wt(g,u&&u.suspense)}:s!=="sync"&&(d=!0,a.scheduler=(g,x)=>{x?g():du(g)}),a.augmentJob=g=>{f=g,e&&(g.flags|=4),d&&(g.flags|=2,u&&(g.id=u.uid,g.i=u))};const p=f_(t,e,a);return js&&(c?c.push(p):l&&p()),p}function y_(t,e,n){const i=this.proxy,r=bt(t)?t.includes(".")?mp(i,t):()=>i[t]:t.bind(i,i);let s;qe(e)?s=e:(s=e.handler,n=e);const o=io(this),a=pp(r,s.bind(i),n);return o(),a}function mp(t,e){const n=e.split(".");return()=>{let i=t;for(let r=0;r<n.length&&i;r++)i=i[n[r]];return i}}const S_=Symbol("_vte"),Aa=t=>t.__isTeleport,Ka=Symbol("_leaveCb");function M_(t){let e=t[0];if(t.length>1){for(const n of t)if(n.type!==Pn){e=n;break}}return e}function gp(t){if(!hu(t))return Aa(t.type)&&t.children?M_(t.children):t;if(t.component)return t.component.subTree;const{shapeFlag:e,children:n}=t;if(n){if(e&16)return n[0];if(e&32&&qe(n.default))return n.default()}}function Fs(t,e){if(t.shapeFlag&6&&t.component){t.transition=e;const n=t.component.subTree;Fs(Aa(n.type)&&gp(n)||n,e)}else if(t.shapeFlag&128){const n=t.suspense;if(n){const i=n.isHydrating?n.pendingBranch:n.activeBranch;i&&Fs(i,e.clone(i))}else t.ssContent.transition=e.clone(t.ssContent),t.ssFallback.transition=e.clone(t.ssFallback)}else if(t.transition=e,t.type===We&&Ve(t.children)){const n=Ep(t.children,!1);n&&Fs(n,e)}}function Jl(t){if(t.component)return Jl(t.component.subTree);if(t.type===We){const e=Ve(t.children)&&Ep(t.children,!1);return e?Jl(e):void 0}if(t.type!==Pn)return t}function jt(t,e){return qe(t)?Lt({name:t.name},e,{setup:t}):t}function _p(t){t.ids=[t.ids[0]+t.ids[2]+++"-",0,0]}function lf(t,e){let n;return!!((n=Object.getOwnPropertyDescriptor(t,e))&&!n.configurable)}const ua=new WeakMap;function Bs(t,e,n,i,r=!1){if(Ve(t)){t.forEach((x,m)=>Bs(x,e&&(Ve(e)?e[m]:e),n,i,r));return}if(zs(i)&&!r){i.shapeFlag&512&&i.type.__asyncResolved&&i.component.subTree.component&&Bs(t,e,n,i.component.subTree);return}const s=i.shapeFlag&4?Pa(i.component):i.el,o=r?null:s,{i:a,r:l}=t,c=e&&e.r,u=a.refs===ht?a.refs={}:a.refs,f=a.setupState,d=st(f),p=f===ht?Ih:x=>lf(u,x)?!1:nt(d,x),g=(x,m)=>!(m&&lf(u,m));if(c!=null&&c!==l){if(cf(e),bt(c))u[c]=null,p(c)&&(f[c]=null);else if(zt(c)){const x=e;g(c,x.k)&&(c.value=null),x.k&&(u[x.k]=null)}}if(qe(l))no(l,a,12,[o,u]);else{const x=bt(l),m=zt(l);if(x||m){const h=()=>{if(t.f){const S=x?p(l)?f[l]:u[l]:g()||!t.k?l.value:u[t.k];if(r)Ve(S)&&nu(S,s);else if(Ve(S))S.includes(s)||S.push(s);else if(x)u[l]=[s],p(l)&&(f[l]=u[l]);else{const y=[s];g(l,t.k)&&(l.value=y),t.k&&(u[t.k]=y)}}else x?(u[l]=o,p(l)&&(f[l]=o)):m&&(g(l,t.k)&&(l.value=o),t.k&&(u[t.k]=o))};if(o){const S=()=>{h(),ua.delete(t)};S.id=-1,ua.set(t,S),Wt(S,n)}else cf(t),h()}}}function cf(t){const e=ua.get(t);e&&(e.flags|=8,ua.delete(t))}Ea().requestIdleCallback;Ea().cancelIdleCallback;const zs=t=>!!t.type.__asyncLoader,hu=t=>t.type.__isKeepAlive;function E_(t,e){vp(t,"a",e)}function b_(t,e){vp(t,"da",e)}function vp(t,e,n=qt){const i=t.__wdc||(t.__wdc=()=>{let r=n;for(;r;){if(r.isDeactivated)return;r=r.parent}return t()});if($s(e,i,n),n){let r=n.parent;for(;r&&r.parent;)hu(r.parent.vnode)&&T_(i,e,n,r),r=r.parent}}function T_(t,e,n,i){const r=$s(e,t,i,!0),s=$s("um",()=>nu(i[e],r),n);s.flags=16}function $s(t,e,n=qt,i=!1){if(n){const r=n[t]||(n[t]=[]),s=e.__weh||(e.__weh=(...o)=>{$n();const a=io(n),l=Cn(e,n,t,o);return a(),Xn(),l});return i?r.unshift(s):r.push(s),s}}const xi=t=>(e,n=qt)=>{(!js||t==="sp")&&$s(t,(...i)=>e(...i),n)},A_=xi("bm"),wa=xi("m"),w_=xi("bu"),R_=xi("u"),pu=xi("bum"),C_=xi("um"),P_=xi("sp"),D_=xi("rtg"),L_=xi("rtc");function U_(t,e=qt){$s("ec",t,e)}const I_=Symbol.for("v-ndc");function tt(t,e,n,i){let r;const s=n,o=Ve(t);if(o||bt(t)){const a=o&&di(t);let l=!1,c=!1;a&&(l=!ln(t),c=Rn(t),t=ba(t)),r=new Array(t.length);for(let u=0,f=t.length;u<f;u++)r[u]=e(l?c?ki(un(t[u])):un(t[u]):t[u],u,void 0,s)}else if(typeof t=="number")if(!Number.isInteger(t)||t<0)r=[];else{r=new Array(t);for(let a=0;a<t;a++)r[a]=e(a+1,a,void 0,s)}else if(dt(t))if(t[Symbol.iterator])r=Array.from(t,(a,l)=>e(a,l,void 0,s));else{const a=Object.keys(t);r=new Array(a.length);for(let l=0,c=a.length;l<c;l++){const u=a[l];r[l]=e(t[u],u,l,s)}}else r=[];return r}const Ql=t=>t?Hp(t)?Pa(t):Ql(t.parent):null,ks=Lt(Object.create(null),{$:t=>t,$el:t=>t.vnode.el,$data:t=>t.data,$props:t=>t.props,$attrs:t=>t.attrs,$slots:t=>t.slots,$refs:t=>t.refs,$parent:t=>Ql(t.parent),$root:t=>Ql(t.root),$host:t=>t.ce,$emit:t=>t.emit,$options:t=>yp(t),$forceUpdate:t=>t.f||(t.f=()=>{du(t.update)}),$nextTick:t=>t.n||(t.n=lp.bind(t.proxy)),$watch:t=>y_.bind(t)}),Za=(t,e)=>t!==ht&&!t.__isScriptSetup&&nt(t,e),O_={get({_:t},e){if(e==="__v_skip")return!0;const{ctx:n,setupState:i,data:r,props:s,accessCache:o,type:a,appContext:l}=t;if(e[0]!=="$"){const d=o[e];if(d!==void 0)switch(d){case 1:return i[e];case 2:return r[e];case 4:return n[e];case 3:return s[e]}else{if(Za(i,e))return o[e]=1,i[e];if(r!==ht&&nt(r,e))return o[e]=2,r[e];if(nt(s,e))return o[e]=3,s[e];if(n!==ht&&nt(n,e))return o[e]=4,n[e];ec&&(o[e]=0)}}const c=ks[e];let u,f;if(c)return e==="$attrs"&&Ft(t.attrs,"get",""),c(t);if((u=a.__cssModules)&&(u=u[e]))return u;if(n!==ht&&nt(n,e))return o[e]=4,n[e];if(f=l.config.globalProperties,nt(f,e))return f[e]},set({_:t},e,n){const{data:i,setupState:r,ctx:s}=t;return Za(r,e)?(r[e]=n,!0):i!==ht&&nt(i,e)?(i[e]=n,!0):nt(t.props,e)||e[0]==="$"&&e.slice(1)in t?!1:(s[e]=n,!0)},has({_:{data:t,setupState:e,accessCache:n,ctx:i,appContext:r,props:s,type:o}},a){let l;return!!(n[a]||t!==ht&&a[0]!=="$"&&nt(t,a)||Za(e,a)||nt(s,a)||nt(i,a)||nt(ks,a)||nt(r.config.globalProperties,a)||(l=o.__cssModules)&&l[a])},defineProperty(t,e,n){return n.get!=null?t._.accessCache[e]=0:nt(n,"value")&&this.set(t,e,n.value,null),Reflect.defineProperty(t,e,n)}};function uf(t){return Ve(t)?t.reduce((e,n)=>(e[n]=null,e),{}):t}let ec=!0;function N_(t){const e=yp(t),n=t.proxy,i=t.ctx;ec=!1,e.beforeCreate&&ff(e.beforeCreate,t,"bc");const{data:r,computed:s,methods:o,watch:a,provide:l,inject:c,created:u,beforeMount:f,mounted:d,beforeUpdate:p,updated:g,activated:x,deactivated:m,beforeDestroy:h,beforeUnmount:S,destroyed:y,unmounted:_,render:O,renderTracked:R,renderTriggered:D,errorCaptured:I,serverPrefetch:T,expose:b,inheritAttrs:L,components:Q,directives:$,filters:ae}=e;if(c&&F_(c,i,null),o)for(const te in o){const G=o[te];qe(G)&&(i[te]=G.bind(n))}if(r){const te=r.call(n,n);dt(te)&&(t.data=cu(te))}if(ec=!0,s)for(const te in s){const G=s[te],_e=qe(G)?G.bind(n,n):qe(G.get)?G.get.bind(n,n):Hn,Se=!qe(G)&&qe(G.set)?G.set.bind(n):Hn,De=ut({get:_e,set:Se});Object.defineProperty(i,te,{enumerable:!0,configurable:!0,get:()=>De.value,set:Be=>De.value=Be})}if(a)for(const te in a)xp(a[te],i,n,te);if(l){const te=qe(l)?l.call(n):l;Reflect.ownKeys(te).forEach(G=>{__(G,te[G])})}u&&ff(u,t,"c");function J(te,G){Ve(G)?G.forEach(_e=>te(_e.bind(n))):G&&te(G.bind(n))}if(J(A_,f),J(wa,d),J(w_,p),J(R_,g),J(E_,x),J(b_,m),J(U_,I),J(L_,R),J(D_,D),J(pu,S),J(C_,_),J(P_,T),Ve(b))if(b.length){const te=t.exposed||(t.exposed={});b.forEach(G=>{Object.defineProperty(te,G,{get:()=>n[G],set:_e=>n[G]=_e,enumerable:!0})})}else t.exposed||(t.exposed={});O&&t.render===Hn&&(t.render=O),L!=null&&(t.inheritAttrs=L),Q&&(t.components=Q),$&&(t.directives=$),T&&_p(t)}function F_(t,e,n=Hn){Ve(t)&&(t=tc(t));for(const i in t){const r=t[i];let s;dt(r)?"default"in r?s=qo(r.from||i,r.default,!0):s=qo(r.from||i):s=qo(r),zt(s)?Object.defineProperty(e,i,{enumerable:!0,configurable:!0,get:()=>s.value,set:o=>s.value=o}):e[i]=s}}function ff(t,e,n){Cn(Ve(t)?t.map(i=>i.bind(e.proxy)):t.bind(e.proxy),e,n)}function xp(t,e,n,i){let r=i.includes(".")?mp(n,i):()=>n[i];if(bt(t)){const s=e[t];qe(s)&&Ns(r,s)}else if(qe(t))Ns(r,t.bind(n));else if(dt(t))if(Ve(t))t.forEach(s=>xp(s,e,n,i));else{const s=qe(t.handler)?t.handler.bind(n):e[t.handler];qe(s)&&Ns(r,s,t)}}function yp(t){const e=t.type,{mixins:n,extends:i}=e,{mixins:r,optionsCache:s,config:{optionMergeStrategies:o}}=t.appContext,a=s.get(e);let l;return a?l=a:!r.length&&!n&&!i?l=e:(l={},r.length&&r.forEach(c=>fa(l,c,o,!0)),fa(l,e,o)),dt(e)&&s.set(e,l),l}function fa(t,e,n,i=!1){const{mixins:r,extends:s}=e;s&&fa(t,s,n,!0),r&&r.forEach(o=>fa(t,o,n,!0));for(const o in e)if(!(i&&o==="expose")){const a=B_[o]||n&&n[o];t[o]=a?a(t[o],e[o]):e[o]}return t}const B_={data:df,props:hf,emits:hf,methods:Cs,computed:Cs,beforeCreate:Gt,created:Gt,beforeMount:Gt,mounted:Gt,beforeUpdate:Gt,updated:Gt,beforeDestroy:Gt,beforeUnmount:Gt,destroyed:Gt,unmounted:Gt,activated:Gt,deactivated:Gt,errorCaptured:Gt,serverPrefetch:Gt,components:Cs,directives:Cs,watch:k_,provide:df,inject:z_};function df(t,e){return e?t?function(){return Lt(qe(t)?t.call(this,this):t,qe(e)?e.call(this,this):e)}:e:t}function z_(t,e){return Cs(tc(t),tc(e))}function tc(t){if(Ve(t)){const e={};for(let n=0;n<t.length;n++)e[t[n]]=t[n];return e}return t}function Gt(t,e){return t?[...new Set([].concat(t,e))]:e}function Cs(t,e){return t?Lt(Object.create(null),t,e):e}function hf(t,e){return t?Ve(t)&&Ve(e)?[...new Set([...t,...e])]:Lt(Object.create(null),uf(t),uf(e??{})):e}function k_(t,e){if(!t)return e;if(!e)return t;const n=Lt(Object.create(null),t);for(const i in e)n[i]=Gt(t[i],e[i]);return n}function Sp(){return{app:null,config:{isNativeTag:Ih,performance:!1,globalProperties:{},optionMergeStrategies:{},errorHandler:void 0,warnHandler:void 0,compilerOptions:{}},mixins:[],components:{},directives:{},provides:Object.create(null),optionsCache:new WeakMap,propsCache:new WeakMap,emitsCache:new WeakMap}}let H_=0;function V_(t,e){return function(i,r=null){qe(i)||(i=Lt({},i)),r!=null&&!dt(r)&&(r=null);const s=Sp(),o=new WeakSet,a=[];let l=!1;const c=s.app={_uid:H_++,_component:i,_props:r,_container:null,_context:s,_instance:null,version:Sv,get config(){return s.config},set config(u){},use(u,...f){return o.has(u)||(u&&qe(u.install)?(o.add(u),u.install(c,...f)):qe(u)&&(o.add(u),u(c,...f))),c},mixin(u){return s.mixins.includes(u)||s.mixins.push(u),c},component(u,f){return f?(s.components[u]=f,c):s.components[u]},directive(u,f){return f?(s.directives[u]=f,c):s.directives[u]},mount(u,f,d){if(!l){const p=c._ceVNode||et(i,r);return p.appContext=s,d===!0?d="svg":d===!1&&(d=void 0),t(p,u,d),l=!0,c._container=u,u.__vue_app__=c,Pa(p.component)}},onUnmount(u){a.push(u)},unmount(){l&&(Cn(a,c._instance,16),t(null,c._container),delete c._container.__vue_app__)},provide(u,f){return s.provides[u]=f,c},runWithContext(u){const f=Wr;Wr=c;try{return u()}finally{Wr=f}}};return c}}let Wr=null;const G_=(t,e)=>e==="modelValue"||e==="model-value"?t.modelModifiers:t[`${e}Modifiers`]||t[`${Tn(e)}Modifiers`]||t[`${Mr(e)}Modifiers`];function W_(t,e,...n){if(t.isUnmounted)return;const i=t.vnode.props||ht;let r=n;const s=e.startsWith("update:"),o=s&&G_(i,e.slice(7));o&&(o.trim&&(r=n.map(u=>bt(u)?u.trim():u)),o.number&&(r=r.map(to)));let a,l=i[a=Wa(e)]||i[a=Wa(Tn(e))];!l&&s&&(l=i[a=Wa(Mr(e))]),l&&Cn(l,t,6,r);const c=i[a+"Once"];if(c){if(!t.emitted)t.emitted={};else if(t.emitted[a])return;t.emitted[a]=!0,Cn(c,t,6,r)}}const $_=new WeakMap;function Mp(t,e,n=!1){const i=n?$_:e.emitsCache,r=i.get(t);if(r!==void 0)return r;const s=t.emits;let o={},a=!1;if(!qe(t)){const l=c=>{const u=Mp(c,e,!0);u&&(a=!0,Lt(o,u))};!n&&e.mixins.length&&e.mixins.forEach(l),t.extends&&l(t.extends),t.mixins&&t.mixins.forEach(l)}return!s&&!a?(dt(t)&&i.set(t,null),null):(Ve(s)?s.forEach(l=>o[l]=null):Lt(o,s),dt(t)&&i.set(t,o),o)}function Ra(t,e){return!t||!ya(e)?!1:(e=e.slice(2),e=e==="Once"?e:e.replace(/Once$/,""),nt(t,e[0].toLowerCase()+e.slice(1))||nt(t,Mr(e))||nt(t,e))}function pf(t){const{type:e,vnode:n,proxy:i,withProxy:r,propsOptions:[s],slots:o,attrs:a,emit:l,render:c,renderCache:u,props:f,data:d,setupState:p,ctx:g,inheritAttrs:x}=t,m=ca(t);let h,S;try{if(n.shapeFlag&4){const _=r||i,O=_;h=Nn(c.call(O,_,u,f,p,d,g)),S=a}else{const _=e;h=Nn(_.length>1?_(f,{attrs:a,slots:o,emit:l}):_(f,null)),S=e.props?a:X_(a)}}catch(_){hr.length=0,Ta(_,t,1),h=et(Pn)}let y=h;if(S&&x!==!1){const _=Object.keys(S),{shapeFlag:O}=y;_.length&&O&7&&(s&&_.some(Sa)&&(S=q_(S,s)),y=Kr(y,S,!1,!0))}if(n.dirs&&(y=Kr(y,null,!1,!0),y.dirs=y.dirs?y.dirs.concat(n.dirs):n.dirs),n.transition){const _=Aa(y.type)&&gp(y)||y;Fs(_,n.transition)}return h=y,ca(m),h}function Ep(t,e=!0){let n;for(let i=0;i<t.length;i++){const r=t[i];if(_u(r)){if(r.type!==Pn||r.children==="v-if"){if(n)return;n=r}}else return}return n}const X_=t=>{let e;for(const n in t)(n==="class"||n==="style"||ya(n))&&((e||(e={}))[n]=t[n]);return e},q_=(t,e)=>{const n={};for(const i in t)(!Sa(i)||!(i.slice(9)in e))&&(n[i]=t[i]);return n};function j_(t,e,n){const{props:i,children:r,component:s}=t,{props:o,children:a,patchFlag:l}=e,c=s.emitsOptions;if(e.dirs||e.transition)return!0;if(n&&l>=0){if(l&1024)return!0;if(l&16)return i?mf(i,o,c):!!o;if(l&8){const u=e.dynamicProps;for(let f=0;f<u.length;f++){const d=u[f];if(bp(o,i,d)&&!Ra(c,d))return!0}}}else return(r||a)&&(!a||!a.$stable)?!0:i===o?!1:i?o?mf(i,o,c):!0:!!o;return!1}function mf(t,e,n){const i=Object.keys(e);if(i.length!==Object.keys(t).length)return!0;for(let r=0;r<i.length;r++){const s=i[r];if(!nt(t,s)||bp(e,t,s)&&!Ra(n,s))return!0}return!1}function bp(t,e,n){const i=t[n],r=e[n];return n==="style"&&dt(i)&&dt(r)?!zi(i,r):i!==r}function Y_({vnode:t,parent:e,suspense:n},i){for(;e;){const r=e.subTree;if(r.suspense&&r.suspense.activeBranch===t&&(r.suspense.vnode.el=r.el=i,t=r),r===t)(t=e.vnode).el=i,e=e.parent;else break}n&&n.activeBranch===t&&(n.vnode.el=i)}const Tp={},Ap=()=>Object.create(Tp),wp=t=>Object.getPrototypeOf(t)===Tp;function K_(t,e,n,i=!1){const r={},s=Ap();t.propsDefaults=Object.create(null),Rp(t,e,r,s);for(const o in t.propsOptions[0])o in r||(r[o]=void 0);n?t.props=i?r:i_(r):t.type.props?t.props=r:t.props=s,t.attrs=s}function Z_(t,e,n,i){const{props:r,attrs:s,vnode:{patchFlag:o}}=t,a=st(r),[l]=t.propsOptions;let c=!1;if((i||o>0)&&!(o&16)){if(o&8){const u=t.vnode.dynamicProps;for(let f=0;f<u.length;f++){let d=u[f];if(Ra(t.emitsOptions,d))continue;const p=e[d];if(l)if(nt(s,d))p!==s[d]&&(s[d]=p,c=!0);else{const g=Tn(d);r[g]=nc(l,a,g,p,t,!1)}else p!==s[d]&&(s[d]=p,c=!0)}}}else{Rp(t,e,r,s)&&(c=!0);let u;for(const f in a)(!e||!nt(e,f)&&((u=Mr(f))===f||!nt(e,u)))&&(l?n&&(n[f]!==void 0||n[u]!==void 0)&&(r[f]=nc(l,a,f,void 0,t,!0)):delete r[f]);if(s!==a)for(const f in s)(!e||!nt(e,f))&&(delete s[f],c=!0)}c&&oi(t.attrs,"set","")}function Rp(t,e,n,i){const[r,s]=t.propsOptions;let o=!1,a;if(e)for(let l in e){if(Us(l))continue;const c=e[l];let u;r&&nt(r,u=Tn(l))?!s||!s.includes(u)?n[u]=c:(a||(a={}))[u]=c:Ra(t.emitsOptions,l)||(!(l in i)||c!==i[l])&&(i[l]=c,o=!0)}if(s){const l=st(n),c=a||ht;for(let u=0;u<s.length;u++){const f=s[u];n[f]=nc(r,l,f,c[f],t,!nt(c,f))}}return o}function nc(t,e,n,i,r,s){const o=t[n];if(o!=null){const a=nt(o,"default");if(a&&i===void 0){const l=o.default;if(o.type!==Function&&!o.skipFactory&&qe(l)){const{propsDefaults:c}=r;if(n in c)i=c[n];else{const u=io(r);i=c[n]=l.call(null,e),u()}}else i=l;r.ce&&r.ce._setProp(n,i)}o[0]&&(s&&!a?i=!1:o[1]&&(i===""||i===Mr(n))&&(i=!0))}return i}const J_=new WeakMap;function Cp(t,e,n=!1){const i=n?J_:e.propsCache,r=i.get(t);if(r)return r;const s=t.props,o={},a=[];let l=!1;if(!qe(t)){const u=f=>{l=!0;const[d,p]=Cp(f,e,!0);Lt(o,d),p&&a.push(...p)};!n&&e.mixins.length&&e.mixins.forEach(u),t.extends&&u(t.extends),t.mixins&&t.mixins.forEach(u)}if(!s&&!l)return dt(t)&&i.set(t,ar),ar;if(Ve(s))for(let u=0;u<s.length;u++){const f=Tn(s[u]);gf(f)&&(o[f]=ht)}else if(s)for(const u in s){const f=Tn(u);if(gf(f)){const d=s[u],p=o[f]=Ve(d)||qe(d)?{type:d}:Lt({},d),g=p.type;let x=!1,m=!0;if(Ve(g))for(let h=0;h<g.length;++h){const S=g[h],y=qe(S)&&S.name;if(y==="Boolean"){x=!0;break}else y==="String"&&(m=!1)}else x=qe(g)&&g.name==="Boolean";p[0]=x,p[1]=m,(x||nt(p,"default"))&&a.push(f)}}const c=[o,a];return dt(t)&&i.set(t,c),c}function gf(t){return t[0]!=="$"&&!Us(t)}const mu=t=>t==="_"||t==="_ctx"||t==="$stable",gu=t=>Ve(t)?t.map(Nn):[Nn(t)],Q_=(t,e,n)=>{if(e._n)return e;const i=g_((...r)=>gu(e(...r)),n);return i._c=!1,i},Pp=(t,e,n)=>{const i=t._ctx;for(const r in t){if(mu(r))continue;const s=t[r];if(qe(s))e[r]=Q_(r,s,i);else if(s!=null){const o=gu(s);e[r]=()=>o}}},Dp=(t,e)=>{const n=gu(e);t.slots.default=()=>n},Lp=(t,e,n)=>{for(const i in e)(n||!mu(i))&&(t[i]=e[i])},ev=(t,e,n)=>{const i=t.slots=Ap();if(t.vnode.shapeFlag&32){const r=e._;r?(Lp(i,e,n),n&&zh(i,"_",r,!0)):Pp(e,i)}else e&&Dp(t,e)},tv=(t,e,n)=>{const{vnode:i,slots:r}=t;let s=!0,o=ht;if(i.shapeFlag&32){const a=e._;a?n&&a===1?s=!1:Lp(r,e,n):(s=!e.$stable,Pp(e,r)),o=e}else e&&(Dp(t,e),o={default:1});if(s)for(const a in r)!mu(a)&&o[a]==null&&delete r[a]},Wt=av;function nv(t){return iv(t)}function iv(t,e){const n=Ea();n.__VUE__=!0;const{insert:i,remove:r,patchProp:s,createElement:o,createText:a,createComment:l,setText:c,setElementText:u,parentNode:f,nextSibling:d,setScopeId:p=Hn,insertStaticContent:g}=t,x=(A,P,V,w=null,ne=null,K=null,se=void 0,j=null,re=!!P.dynamicChildren)=>{if(A===P)return;A&&!_s(A,P)&&(w=ye(A),Be(A,ne,K,!0),A=null),P.patchFlag===-2&&(re=!1,P.dynamicChildren=null),P.dynamicChildren&&A&&A.dynamicChildren&&A.dynamicChildren.hasOnce&&(P.dynamicChildren===ar&&(P.dynamicChildren=[]),P.dynamicChildren.hasOnce=!0);const{type:H,ref:M,shapeFlag:v}=P;switch(H){case Ca:m(A,P,V,w);break;case Pn:h(A,P,V,w);break;case jo:A==null&&S(P,V,w,se);break;case We:Q(A,P,V,w,ne,K,se,j,re);break;default:v&1?O(A,P,V,w,ne,K,se,j,re):v&6?$(A,P,V,w,ne,K,se,j,re):(v&64||v&128)&&H.process(A,P,V,w,ne,K,se,j,re,ze)}M!=null&&ne?Bs(M,A&&A.ref,K,P||A,!P):M==null&&A&&A.ref!=null&&Bs(A.ref,null,K,A,!0)},m=(A,P,V,w)=>{if(A==null)i(P.el=a(P.children),V,w);else{const ne=P.el=A.el;P.children!==A.children&&c(ne,P.children)}},h=(A,P,V,w)=>{A==null?i(P.el=l(P.children||""),V,w):P.el=A.el},S=(A,P,V,w)=>{[A.el,A.anchor]=g(A.children,P,V,w,A.el,A.anchor)},y=({el:A,anchor:P},V,w)=>{let ne;for(;A&&A!==P;)ne=d(A),i(A,V,w),A=ne;i(P,V,w)},_=({el:A,anchor:P})=>{let V;for(;A&&A!==P;)V=d(A),r(A),A=V;r(P)},O=(A,P,V,w,ne,K,se,j,re)=>{if(P.type==="svg"?se="svg":P.type==="math"&&(se="mathml"),A==null)R(P,V,w,ne,K,se,j,re);else{const H=A.el&&A.el._isVueCE?A.el:null;try{H&&H._beginPatch(),T(A,P,ne,K,se,j,re)}finally{H&&H._endPatch()}}},R=(A,P,V,w,ne,K,se,j)=>{let re,H;const{props:M,shapeFlag:v,transition:U,dirs:N}=A;if(re=A.el=o(A.type,K,M&&M.is,M),v&8?u(re,A.children):v&16&&I(A.children,re,null,w,ne,Ja(A,K),se,j),N&&qi(A,null,w,"created"),D(re,A,A.scopeId,se,w),M){for(const X in M)X!=="value"&&!Us(X)&&s(re,X,null,M[X],K,w);"value"in M&&s(re,"value",null,M.value,K),(H=M.onVnodeBeforeMount)&&Ln(H,w,A)}N&&qi(A,null,w,"beforeMount");const W=rv(ne,U);W?U.beforeEnter(re):U&&!U.persisted&&(re[ov]=!0),i(re,P,V),((H=M&&M.onVnodeMounted)||W||N)&&Wt(()=>{try{H&&Ln(H,w,A),W&&U.enter(re),N&&qi(A,null,w,"mounted")}finally{}},ne)},D=(A,P,V,w,ne)=>{if(V&&p(A,V),w)for(let K=0;K<w.length;K++)p(A,w[K]);if(ne){let K=ne.subTree;if(P===K||Op(K.type)&&(K.ssContent===P||K.ssFallback===P)){const se=ne.vnode;D(A,se,se.scopeId,se.slotScopeIds,ne.parent)}}},I=(A,P,V,w,ne,K,se,j,re=0)=>{for(let H=re;H<A.length;H++){const M=A[H]=j?si(A[H]):Nn(A[H]);x(null,M,P,V,w,ne,K,se,j)}},T=(A,P,V,w,ne,K,se)=>{const j=P.el=A.el;let{patchFlag:re,dynamicChildren:H,dirs:M}=P;re|=A.patchFlag&16;const v=A.props||ht,U=P.props||ht;let N;if(V&&ji(V,!1),(N=U.onVnodeBeforeUpdate)&&Ln(N,V,P,A),M&&qi(P,A,V,"beforeUpdate"),V&&ji(V,!0),H&&(!A.dynamicChildren||A.dynamicChildren.length!==H.length)&&(re=0,se=!1,H=null),(v.innerHTML&&U.innerHTML==null||v.textContent&&U.textContent==null)&&u(j,""),H?b(A.dynamicChildren,H,j,V,w,Ja(P,ne),K):se||G(A,P,j,null,V,w,Ja(P,ne),K,!1),re>0){if(re&16)L(j,v,U,V,ne);else if(re&2&&v.class!==U.class&&s(j,"class",null,U.class,ne),re&4&&s(j,"style",v.style,U.style,ne),re&8){const W=P.dynamicProps;for(let X=0;X<W.length;X++){const me=W[X],he=v[me],xe=U[me];(xe!==he||me==="value")&&s(j,me,he,xe,ne,V)}}re&1&&A.children!==P.children&&u(j,P.children)}else!se&&H==null&&L(j,v,U,V,ne);((N=U.onVnodeUpdated)||M)&&Wt(()=>{N&&Ln(N,V,P,A),M&&qi(P,A,V,"updated")},w)},b=(A,P,V,w,ne,K,se)=>{for(let j=0;j<P.length;j++){const re=A[j],H=P[j],M=re.el||Hs(re),v=M&&(re.type===We||!_s(re,H)||re.shapeFlag&198)?f(M):V;x(re,H,v,null,w,ne,K,se,!0)}},L=(A,P,V,w,ne)=>{if(P!==V){if(P!==ht)for(const K in P)!Us(K)&&!(K in V)&&s(A,K,P[K],null,ne,w);for(const K in V){if(Us(K))continue;const se=V[K],j=P[K];se!==j&&K!=="value"&&s(A,K,j,se,ne,w)}"value"in V&&s(A,"value",P.value,V.value,ne)}},Q=(A,P,V,w,ne,K,se,j,re)=>{const H=P.el=A?A.el:a(""),M=P.anchor=A?A.anchor:a("");let{patchFlag:v,dynamicChildren:U,slotScopeIds:N}=P;N&&(j=j?j.concat(N):N),A==null?(i(H,V,w),i(M,V,w),I(P.children||[],V,M,ne,K,se,j,re)):v>0&&v&64&&U&&A.dynamicChildren&&A.dynamicChildren.length===U.length?(b(A.dynamicChildren,U,V,ne,K,se,j),(P.key!=null||ne&&P===ne.subTree)&&Up(A,P,!0)):G(A,P,V,M,ne,K,se,j,re)},$=(A,P,V,w,ne,K,se,j,re)=>{P.slotScopeIds=j,A==null?P.shapeFlag&512?ne.ctx.activate(P,V,w,se,re):ae(P,V,w,ne,K,se,re):le(A,P,re)},ae=(A,P,V,w,ne,K,se)=>{const j=A.component=pv(A,w,ne);if(hu(A)&&(j.ctx.renderer=ze),gv(j,!1,se),j.asyncDep){if(ne&&ne.registerDep(j,J,se,K),!A.el){const re=j.subTree=et(Pn);h(null,re,P,V),A.placeholder=re.el}}else J(j,A,P,V,ne,K,se)},le=(A,P,V)=>{const w=P.component=A.component;if(j_(A,P,V))if(w.asyncDep&&!w.asyncResolved){P.el=A.el,P.placeholder=A.placeholder,te(w,P,V);return}else w.next=P,w.update();else P.el=A.el,P.placeholder=A.placeholder,w.vnode=P},J=(A,P,V,w,ne,K,se)=>{const j=()=>{if(A.isMounted){let{next:v,bu:U,u:N,parent:W,vnode:X}=A;{const de=Ip(A);if(de){v&&(v.el=X.el,te(A,v,se)),de.asyncDep.then(()=>{const be=()=>{A.job.flags&8||(ne&&ne.pendingBranch?Wt(be,ne):H())};be.flags=48,Wt(be,ne)});return}}let me=v,he;ji(A,!1),v?(v.el=X.el,te(A,v,se)):v=X,U&&Xo(U),(he=v.props&&v.props.onVnodeBeforeUpdate)&&Ln(he,W,v,X),ji(A,!0);const xe=pf(A),ke=A.subTree;A.subTree=xe,x(ke,xe,f(ke.el||Hs(ke)),ye(ke),A,ne,K),v.el=xe.el,me===null&&Y_(A,xe.el),N&&Wt(N,ne),(he=v.props&&v.props.onVnodeUpdated)&&Wt(()=>Ln(he,W,v,X),ne)}else{let v;const{el:U,props:N}=P,{bm:W,m:X,parent:me,root:he,type:xe}=A,ke=zs(P);ji(A,!1),W&&Xo(W),!ke&&(v=N&&N.onVnodeBeforeMount)&&Ln(v,me,P),ji(A,!0);{he.ce&&he.ce._hasShadowRoot()&&he.ce._injectChildStyle(xe,A.parent?A.parent.type:void 0);const de=A.subTree=pf(A);x(null,de,V,w,A,ne,K),P.el=de.el}if(X&&Wt(X,ne),!ke&&(v=N&&N.onVnodeMounted)){const de=P;Wt(()=>Ln(v,me,de),ne)}(P.shapeFlag&256||me&&zs(me.vnode)&&me.vnode.shapeFlag&256)&&A.a&&Wt(A.a,ne),A.isMounted=!0,P=V=w=null}};A.scope.on();const re=A.effect=new $h(j);A.scope.off();const H=A.update=re.run.bind(re),M=A.job=re.runIfDirty.bind(re);M.i=A,M.id=A.uid,re.scheduler=()=>du(M),ji(A,!0),H()},te=(A,P,V)=>{P.component=A;const w=A.vnode.props;A.vnode=P,A.next=null,Z_(A,P.props,w,V),tv(A,P.children,V),$n(),up(A),Xn()},G=(A,P,V,w,ne,K,se,j,re=!1)=>{const H=A&&A.children,M=A?A.shapeFlag:0,v=P.children,{patchFlag:U,shapeFlag:N}=P;if(U>0){if(U&128){Se(H,v,V,w,ne,K,se,j,re);return}else if(U&256){_e(H,v,V,w,ne,K,se,j,re);return}}N&8?(M&16&&Ae(H,ne,K),v!==H&&u(V,v)):M&16?N&16?Se(H,v,V,w,ne,K,se,j,re):Ae(H,ne,K,!0):(M&8&&u(V,""),N&16&&I(v,V,w,ne,K,se,j,re))},_e=(A,P,V,w,ne,K,se,j,re)=>{A=A||ar,P=P||ar;const H=A.length,M=P.length,v=Math.min(H,M);let U;for(U=0;U<v;U++){const N=P[U]=re?si(P[U]):Nn(P[U]);x(A[U],N,V,null,ne,K,se,j,re)}H>M?Ae(A,ne,K,!0,!1,v):I(P,V,w,ne,K,se,j,re,v)},Se=(A,P,V,w,ne,K,se,j,re)=>{let H=0;const M=P.length;let v=A.length-1,U=M-1;for(;H<=v&&H<=U;){const N=A[H],W=P[H]=re?si(P[H]):Nn(P[H]);if(_s(N,W))x(N,W,V,null,ne,K,se,j,re);else break;H++}for(;H<=v&&H<=U;){const N=A[v],W=P[U]=re?si(P[U]):Nn(P[U]);if(_s(N,W))x(N,W,V,null,ne,K,se,j,re);else break;v--,U--}if(H>v){if(H<=U){const N=U+1,W=N<M?P[N].el:w;for(;H<=U;)x(null,P[H]=re?si(P[H]):Nn(P[H]),V,W,ne,K,se,j,re),H++}}else if(H>U)for(;H<=v;)Be(A[H],ne,K,!0),H++;else{const N=H,W=H,X=new Map;for(H=W;H<=U;H++){const Le=P[H]=re?si(P[H]):Nn(P[H]);Le.key!=null&&X.set(Le.key,H)}let me,he=0;const xe=U-W+1;let ke=!1,de=0;const be=new Array(xe);for(H=0;H<xe;H++)be[H]=0;for(H=N;H<=v;H++){const Le=A[H];if(he>=xe){Be(Le,ne,K,!0);continue}let Ee;if(Le.key!=null)Ee=X.get(Le.key);else for(me=W;me<=U;me++)if(be[me-W]===0&&_s(Le,P[me])){Ee=me;break}Ee===void 0?Be(Le,ne,K,!0):(be[Ee-W]=H+1,Ee>=de?de=Ee:ke=!0,x(Le,P[Ee],V,null,ne,K,se,j,re),he++)}const He=ke?sv(be):ar;for(me=He.length-1,H=xe-1;H>=0;H--){const Le=W+H,Ee=P[Le],Qe=P[Le+1],Xe=Le+1<M?Qe.el||Hs(Qe):w;be[H]===0?x(null,Ee,V,Xe,ne,K,se,j,re):ke&&(me<0||H!==He[me]?De(Ee,V,Xe,2):me--)}}},De=(A,P,V,w,ne=null)=>{const{el:K,type:se,transition:j,children:re,shapeFlag:H}=A;if(H&6){De(A.component.subTree,P,V,w);return}if(H&128){A.suspense.move(P,V,w);return}if(H&64){se.move(A,P,V,ze);return}if(se===We){i(K,P,V);for(let v=0;v<re.length;v++)De(re[v],P,V,w);i(A.anchor,P,V);return}if(se===jo){y(A,P,V);return}if(w!==2&&H&1&&j)if(w===0)j.persisted&&!K[Ka]?i(K,P,V):(j.beforeEnter(K),i(K,P,V),Wt(()=>j.enter(K),ne));else{const{leave:v,delayLeave:U,afterLeave:N}=j,W=()=>{A.ctx.isUnmounted?r(K):i(K,P,V)},X=()=>{const me=K._isLeaving||!!K[Ka];K._isLeaving&&K[Ka](!0),j.persisted&&!me?W():v(K,()=>{W(),N&&N()})};U?U(K,W,X):X()}else i(K,P,V)},Be=(A,P,V,w=!1,ne=!1)=>{const{type:K,props:se,ref:j,children:re,dynamicChildren:H,shapeFlag:M,patchFlag:v,dirs:U,cacheIndex:N,memo:W}=A;if((v===-2||H&&H.hasOnce)&&(ne=!1),j!=null&&($n(),Bs(j,null,V,A,!0),Xn()),N!=null&&(!A.ctx||A.ctx===P)&&(P.renderCache[N]=void 0),M&256&&P.ctx.deactivate(A))return;const X=M&1&&U,me=!zs(A);let he;if(me&&(he=se&&se.onVnodeBeforeUnmount)&&Ln(he,P,A),M&6)pe(A.component,V,w);else{if(M&128){A.suspense.unmount(V,w);return}X&&qi(A,null,P,"beforeUnmount"),M&64?A.type.remove(A,P,V,ze,w):H&&!H.hasOnce&&(K!==We||v>0&&v&64)?Ae(H,P,V,!1,!0):(K===We&&v&384||!ne&&M&16)&&Ae(re,P,V),w&&Je(A)}const xe=W!=null&&N==null;(me&&(he=se&&se.onVnodeUnmounted)||X||xe)&&Wt(()=>{he&&Ln(he,P,A),X&&qi(A,null,P,"unmounted"),xe&&(A.el=null)},V)},Je=A=>{const{type:P,el:V,anchor:w,transition:ne}=A,K=P===We;if(K&&!ne){ee(V,w);return}if(P===jo){_(A),ne&&!ne.persisted&&ne.afterLeave&&ne.afterLeave();return}const se=K?Jl(A):A,j=()=>{K?f(V)&&ee(V,w):r(V),ne&&!ne.persisted&&ne.afterLeave&&ne.afterLeave()};if(se&&se.shapeFlag&1&&ne&&!ne.persisted){const{leave:re,delayLeave:H}=ne,M=se.el,v=()=>re(M,j);H?H(M,j,v):v()}else j()},ee=(A,P)=>{let V;for(;A!==P;)V=d(A),r(A),A=V;r(P)},pe=(A,P,V)=>{const{bum:w,scope:ne,job:K,subTree:se,um:j,m:re,a:H}=A;_f(re),_f(H),w&&Xo(w),ne.stop(),K?(K.flags|=8,Be(se,A,P,V)):se&&(se.transition=A.vnode.transition,Be(se,A,P,V)),j&&Wt(j,P);const M=()=>{A.isUnmounted=!0};M.flags=16,Wt(M,P)},Ae=(A,P,V,w=!1,ne=!1,K=0)=>{for(let se=K;se<A.length;se++)Be(A[se],P,V,w,ne)},ye=A=>{if(A.shapeFlag&6)return ye(A.component.subTree);if(A.shapeFlag&128)return A.suspense.next();const P=d(A.anchor||A.el),V=P&&P[S_];return V?d(V):P},Fe=(A,P,V)=>{const w=A&&P._vnode?void 0:A&&A.component?A.component.uid:hv();m_(()=>{A==null?P._vnode&&Be(P._vnode,null,null,!0):x(P._vnode||null,A,P,null,null,null,V),P._vnode=A},w)},ze={p:x,um:Be,m:De,r:Je,mt:ae,mc:I,pc:G,pbc:b,n:ye,o:t};return{render:Fe,hydrate:void 0,createApp:V_(Fe)}}function Ja({type:t,props:e},n){return n==="svg"&&t==="foreignObject"||n==="mathml"&&t==="annotation-xml"&&e&&e.encoding&&e.encoding.includes("html")?void 0:n}function ji({effect:t,job:e},n){n?(t.flags|=32,e.flags|=4):(t.flags&=-33,e.flags&=-5)}function rv(t,e){return(!t||t&&!t.pendingBranch)&&e&&!e.persisted}function Up(t,e,n=!1){const i=t.children,r=e.children;if(Ve(i)&&Ve(r))for(let s=0;s<i.length;s++){const o=i[s];let a=r[s];a.shapeFlag&1&&!a.dynamicChildren&&((a.patchFlag<=0||a.patchFlag===32)&&(a=r[s]=si(r[s]),a.el=o.el),!n&&a.patchFlag!==-2&&Up(o,a)),a.type===Ca&&(a.patchFlag===-1&&(a=r[s]=si(a)),a.el=o.el),a.type===Pn&&!a.el&&(a.el=o.el)}}function sv(t){const e=t.slice(),n=[0];let i,r,s,o,a;const l=t.length;for(i=0;i<l;i++){const c=t[i];if(c!==0){if(r=n[n.length-1],t[r]<c){e[i]=r,n.push(i);continue}for(s=0,o=n.length-1;s<o;)a=s+o>>1,t[n[a]]<c?s=a+1:o=a;c<t[n[s]]&&(s>0&&(e[i]=n[s-1]),n[s]=i)}}for(s=n.length,o=n[s-1];s-- >0;)n[s]=o,o=e[o];return n}function Ip(t){const e=t.subTree.component;if(e)return e.asyncDep&&!e.asyncResolved?e:Ip(e)}function _f(t){if(t)for(let e=0;e<t.length;e++)t[e].flags|=8}function Hs(t){if(t.placeholder)return t.placeholder;const e=t.component;if(e)return Hs(e.subTree);const n=t.suspense;return n&&n.activeBranch?Hs(n.activeBranch):null}const Op=t=>t.__isSuspense,ov=Symbol("_deferredEnter");function av(t,e){e&&e.pendingBranch?Ve(t)?e.effects.push(...t):e.effects.push(t):p_(t)}const We=Symbol.for("v-fgt"),Ca=Symbol.for("v-txt"),Pn=Symbol.for("v-cmt"),jo=Symbol.for("v-stc"),hr=[];let an=null;function oe(t=!1){hr.push(an=t?null:[])}function Np(){hr.pop(),an=hr[hr.length-1]||null}let Xs=1;function vf(t,e=!1){Xs+=t,t<0&&an&&e&&(an.hasOnce=!0)}function Fp(t){return t.dynamicChildren=Xs>0?an||ar:null,Np(),Xs>0&&an&&an.push(t),t}function ue(t,e,n,i,r,s){return Fp(F(t,e,n,i,r,s,!0))}function On(t,e,n,i,r){return Fp(et(t,e,n,i,r,!0))}function _u(t){return t?t.__v_isVNode===!0:!1}function _s(t,e){return t.type===e.type&&t.key===e.key}const Bp=({key:t})=>t??null,Yo=({ref:t,ref_key:e,ref_for:n})=>(typeof t=="number"&&(t=""+t),t!=null?bt(t)||zt(t)||qe(t)?{i:mn,r:t,k:e,f:!!n}:t:null);function F(t,e=null,n=null,i=0,r=null,s=t===We?0:1,o=!1,a=!1){const l={__v_isVNode:!0,__v_skip:!0,type:t,props:e,key:e&&Bp(e),ref:e&&Yo(e),scopeId:hp,slotScopeIds:null,children:n,component:null,suspense:null,ssContent:null,ssFallback:null,dirs:null,transition:null,el:null,anchor:null,target:null,targetStart:null,targetAnchor:null,staticCount:0,shapeFlag:s,patchFlag:i,dynamicProps:r,dynamicChildren:null,appContext:null,ctx:mn};return a?(da(l,n),s&128&&t.normalize(l)):n&&(l.shapeFlag|=bt(n)?8:16),Xs>0&&!o&&an&&(l.patchFlag>0||s&6)&&l.patchFlag!==32&&an.push(l),l}const et=lv;function lv(t,e=null,n=null,i=0,r=null,s=!1){if((!t||t===I_)&&(t=Pn),_u(t)){const a=Kr(t,e,!0);return n&&da(a,n),Xs>0&&!s&&an&&(a.shapeFlag&6?an[an.indexOf(t)]=a:an.push(a)),a.patchFlag=-2,a}if(yv(t)&&(t=t.__vccOpts),e){e=cv(e);let{class:a,style:l}=e;a&&!bt(a)&&(e.class=Bt(a)),dt(l)&&(fu(l)&&!Ve(l)&&(l=Lt({},l)),e.style=ss(l))}const o=bt(t)?1:Op(t)?128:Aa(t)?64:dt(t)?4:qe(t)?2:0;return F(t,e,n,i,r,o,s,!0)}function cv(t){return t?fu(t)?Lt({},t):wp(t)?Lt({},t[Gp]||t):t:null}function Kr(t,e,n=!1,i=!1){const{props:r,ref:s,patchFlag:o,children:a,transition:l}=t,c=e?fv(r||{},e):r,u={__v_isVNode:!0,__v_skip:!0,type:t.type,props:c,key:c&&Bp(c),ref:e&&e.ref?n&&s?Ve(s)?s.concat(Yo(e)):[s,Yo(e)]:Yo(e):s,scopeId:t.scopeId,slotScopeIds:t.slotScopeIds,children:a,target:t.target,targetStart:t.targetStart,targetAnchor:t.targetAnchor,staticCount:t.staticCount,shapeFlag:t.shapeFlag,patchFlag:e&&t.type!==We?o===-1?16:o|16:o,dynamicProps:t.dynamicProps,dynamicChildren:t.dynamicChildren,appContext:t.appContext,dirs:t.dirs,transition:l,component:t.component,suspense:t.suspense,ssContent:t.ssContent&&Kr(t.ssContent),ssFallback:t.ssFallback&&Kr(t.ssFallback),placeholder:t.placeholder,el:t.el,anchor:t.anchor,ctx:t.ctx,ce:t.ce,cacheIndex:t.cacheIndex};return l&&i&&Fs(u,l.clone(u)),u}function zp(t=" ",e=0){return et(Ca,null,t,e)}function uv(t,e){const n=et(jo,null,t);return n.staticCount=e,n}function Jt(t="",e=!1){return e?(oe(),On(Pn,null,t)):et(Pn,null,t)}function Nn(t){return t==null||typeof t=="boolean"?et(Pn):Ve(t)?et(We,null,t.slice()):_u(t)?si(t):et(Ca,null,String(t))}function si(t){return t.el===null&&t.patchFlag!==-1||t.memo?t:Kr(t)}function da(t,e){let n=0;const{shapeFlag:i}=t;if(e==null)e=null;else if(Ve(e))n=16;else if(typeof e=="object")if(i&65){const r=e.default;r&&(r._c&&(r._d=!1),da(t,r()),r._c&&(r._d=!0));return}else{n=32;const r=e._;!r&&!wp(e)?e._ctx=mn:r===3&&mn&&(mn.slots._===1?e._=1:(e._=2,t.patchFlag|=1024))}else if(qe(e)){if(i&65){da(t,{default:e});return}e={default:e,_ctx:mn},n=32}else e=String(e),i&64?(n=16,e=[zp(e)]):n=8;t.children=e,t.shapeFlag|=n}function fv(...t){const e={};for(let n=0;n<t.length;n++){const i=t[n];for(const r in i)if(r==="class")e.class!==i.class&&(e.class=Bt([e.class,i.class]));else if(r==="style")e.style=ss([e.style,i.style]);else if(ya(r)){const s=e[r],o=i[r];o&&s!==o&&!(Ve(s)&&s.includes(o))?e[r]=s?[].concat(s,o):o:o==null&&s==null&&!Sa(r)&&(e[r]=o)}else r!==""&&(e[r]=i[r])}return e}function Ln(t,e,n,i=null){Cn(t,e,7,[n,i])}const dv=Sp();let kp=0;function hv(){return kp}function pv(t,e,n){const i=t.type,r=(e?e.appContext:t.appContext)||dv,s={uid:kp++,vnode:t,type:i,parent:e,appContext:r,root:null,next:null,subTree:null,effect:null,update:null,job:null,scope:new Gh(!0),render:null,proxy:null,exposed:null,exposeProxy:null,withProxy:null,provides:e?e.provides:Object.create(r.provides),ids:e?e.ids:["",0,0],accessCache:null,renderCache:[],components:null,directives:null,propsOptions:Cp(i,r),emitsOptions:Mp(i,r),emit:null,emitted:null,propsDefaults:ht,inheritAttrs:i.inheritAttrs,ctx:ht,data:ht,props:ht,attrs:ht,slots:ht,refs:ht,setupState:ht,setupContext:null,suspense:n,suspenseId:n?n.pendingId:0,asyncDep:null,asyncResolved:!1,isMounted:!1,isUnmounted:!1,isDeactivated:!1,bc:null,c:null,bm:null,m:null,bu:null,u:null,um:null,bum:null,da:null,a:null,rtg:null,rtc:null,ec:null,sp:null};return s.ctx={_:s},s.root=e?e.root:s,s.emit=W_.bind(null,s),t.ce&&t.ce(s),s}let qt=null;const mv=()=>qt||mn;let ha,qs;{const t=Ea(),e=(n,i)=>{let r;return(r=t[n])||(r=t[n]=[]),r.push(i),s=>{r.length>1?r.forEach(o=>o(s)):r[0](s)}};ha=e("__VUE_INSTANCE_SETTERS__",n=>qt=n),qs=e("__VUE_SSR_SETTERS__",n=>js=n)}const io=t=>{const e=qt;return ha(t),t.scope.on(),()=>{t.scope.off(),ha(e)}},xf=()=>{qt&&qt.scope.off(),ha(null)};function Hp(t){return t.vnode.shapeFlag&4}let js=!1;function gv(t,e=!1,n=!1){e&&qs(e);const{props:i,children:r}=t.vnode,s=Hp(t);K_(t,i,s,e),ev(t,r,n||e);const o=s?_v(t,e):void 0;return e&&qs(!1),o}function _v(t,e){const n=t.type;t.accessCache=Object.create(null),t.proxy=new Proxy(t.ctx,O_);const{setup:i}=n;if(i){$n();const r=t.setupContext=i.length>1?xv(t):null,s=io(t),o=no(i,t,0,[t.props,r]),a=Oh(o);if(Xn(),s(),(a||t.sp)&&!zs(t)&&_p(t),a){if(o.then(xf,xf),e)return o.then(l=>{qs(!0);try{yf(t,l,e)}finally{qs(!1)}}).catch(l=>{Ta(l,t,0,void 0,!0),t.ssrRender=(c,u)=>u("<!---->")});t.asyncDep=o}else yf(t,o)}else Vp(t)}function yf(t,e,n){qe(e)?t.type.__ssrInlineRender?t.ssrRender=e:t.render=e:dt(e)&&(t.setupState=op(e)),Vp(t)}function Vp(t,e,n){const i=t.type;t.render||(t.render=i.render||Hn);{const r=io(t);$n();try{N_(t)}finally{Xn(),r()}}}const Gp=Symbol(),vv={get(t,e){return Ft(t,"get",""),e===Gp?t:t[e]}};function xv(t){const e=n=>{t.exposed=n||{}};return{attrs:new Proxy(t.attrs,vv),slots:t.slots,emit:t.emit,expose:e}}function Pa(t){return t.exposed?t.exposeProxy||(t.exposeProxy=new Proxy(op(r_(t.exposed)),{get(e,n){if(n in e)return e[n];if(n in ks)return ks[n](t)},has(e,n){return n in e||n in ks}})):t.proxy}function yv(t){return qe(t)&&"__vccOpts"in t}const ut=(t,e)=>c_(t,e,js),Sv="3.5.47";/**
* @vue/runtime-dom v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/let ic;const Sf=typeof window<"u"&&window.trustedTypes;if(Sf)try{ic=Sf.createPolicy("vue",{createHTML:t=>t})}catch{}const Wp=ic?t=>ic.createHTML(t):t=>t,Mv="http://www.w3.org/2000/svg",Ev="http://www.w3.org/1998/Math/MathML",ii=typeof document<"u"?document:null,Mf=ii&&ii.createElement("template"),bv={insert:(t,e,n)=>{e.insertBefore(t,n||null)},remove:t=>{const e=t.parentNode;e&&e.removeChild(t)},createElement:(t,e,n,i)=>{const r=e==="svg"?ii.createElementNS(Mv,t):e==="mathml"?ii.createElementNS(Ev,t):n?ii.createElement(t,{is:n}):ii.createElement(t);return t==="select"&&i&&i.multiple!=null&&r.setAttribute("multiple",i.multiple),r},createText:t=>ii.createTextNode(t),createComment:t=>ii.createComment(t),setText:(t,e)=>{t.nodeValue=e},setElementText:(t,e)=>{t.textContent=e},parentNode:t=>t.parentNode,nextSibling:t=>t.nextSibling,querySelector:t=>ii.querySelector(t),setScopeId(t,e){t.setAttribute(e,"")},insertStaticContent(t,e,n,i,r,s){const o=n?n.previousSibling:e.lastChild;if(r&&(r===s||r.nextSibling))for(;e.insertBefore(r.cloneNode(!0),n),!(r===s||!(r=r.nextSibling)););else{Mf.innerHTML=Wp(i==="svg"?`<svg>${t}</svg>`:i==="mathml"?`<math>${t}</math>`:t);const a=Mf.content;if(i==="svg"||i==="mathml"){const l=a.firstChild;for(;l.firstChild;)a.appendChild(l.firstChild);a.removeChild(l)}e.insertBefore(a,n)}return[o?o.nextSibling:e.firstChild,n?n.previousSibling:e.lastChild]}},Tv=Symbol("_vtc");function Av(t,e,n){const i=t[Tv];i&&(e=(e?[e,...i]:[...i]).join(" ")),e==null?t.removeAttribute("class"):n?t.setAttribute("class",e):t.className=e}const Ef=Symbol("_vod"),wv=Symbol("_vsh"),Rv=Symbol(""),Cv=/(?:^|;)\s*display\s*:/;function Pv(t,e,n){const i=t.style,r=bt(n);let s=!1;if(n&&!r){if(e)if(bt(e))for(const o of e.split(";")){const a=o.slice(0,o.indexOf(":")).trim();n[a]==null&&Ps(i,a,"")}else for(const o in e)n[o]==null&&Ps(i,o,"");for(const o in n){o==="display"&&(s=!0);const a=n[o];a!=null?Lv(t,o,!bt(e)&&e?e[o]:void 0,a)||Ps(i,o,a):Ps(i,o,"")}}else if(r){if(e!==n){const o=i[Rv];o&&(n+=";"+o),i.cssText=n,s=Cv.test(n)}}else e&&t.removeAttribute("style");Ef in t&&((!r||e!==n)&&(t[Ef]=s?i.display:""),t[wv]&&(i.display="none"))}const vo=/\s*!important$/;function Ps(t,e,n){if(Ve(n))n.forEach(i=>Ps(t,e,i));else if(n==null&&(n=""),e.startsWith("--"))vo.test(n)?t.setProperty(e,n.replace(vo,""),"important"):t.setProperty(e,n);else{const i=Dv(t,e);vo.test(n)?t.setProperty(Mr(i),n.replace(vo,""),"important"):t[i]=n}}const bf=["Webkit","Moz","ms"],Qa={};function Dv(t,e){const n=Qa[e];if(n)return n;let i=Tn(e);if(i!=="filter"&&i in t)return Qa[e]=i;i=Bh(i);for(let r=0;r<bf.length;r++){const s=bf[r]+i;if(s in t)return Qa[e]=s}return e}function Lv(t,e,n,i){return t.tagName==="TEXTAREA"&&(e==="width"||e==="height")&&bt(i)&&n===i}const Tf="http://www.w3.org/1999/xlink";function Af(t,e,n,i,r,s=Og(e)){i&&e.startsWith("xlink:")?n==null?t.removeAttributeNS(Tf,e.slice(6,e.length)):t.setAttributeNS(Tf,e,n):n==null||s&&!kh(n)?t.removeAttribute(e):t.setAttribute(e,s?"":Wn(n)?String(n):n)}function wf(t,e,n,i,r){if(e==="innerHTML"||e==="textContent"){n!=null&&(t[e]=e==="innerHTML"?Wp(n):n);return}const s=t.tagName;if(e==="value"&&s!=="PROGRESS"&&!s.includes("-")){const a=s==="OPTION"?t.getAttribute("value")||"":t.value,l=n==null?t.type==="checkbox"?"on":"":String(n);(a!==l||!("_value"in t))&&(t.value=l),n==null&&t.removeAttribute(e),t._value=n;return}let o=!1;if(n===""||n==null){const a=typeof t[e];a==="boolean"?n=kh(n):n==null&&a==="string"?(n="",o=!0):a==="number"&&(n=0,o=!0)}try{t[e]=n}catch{}o&&t.removeAttribute(r||e)}function rr(t,e,n,i){t.addEventListener(e,n,i)}function Uv(t,e,n,i){t.removeEventListener(e,n,i)}const Rf=Symbol("_vei");function Iv(t,e,n,i,r=null){const s=t[Rf]||(t[Rf]={}),o=s[e];if(i&&o)o.value=i;else{const[a,l]=Fv(e);if(i){const c=s[e]=kv(i,r);rr(t,a,c,l)}else o&&(Uv(t,a,o,l),s[e]=void 0)}}const Ov=/(Once|Passive|Capture)$/,Nv=/^on:?(?:Once|Passive|Capture)$/;function Fv(t){let e,n;for(;(n=t.match(Ov))&&!Nv.test(t);)e||(e={}),t=t.slice(0,t.length-n[1].length),e[n[1].toLowerCase()]=!0;return[t[2]===":"?t.slice(3):Mr(t.slice(2)),e]}let el=0;const Bv=Promise.resolve(),zv=()=>el||(Bv.then(()=>el=0),el=Date.now());function kv(t,e){const n=i=>{if(!i._vts)i._vts=Date.now();else if(i._vts<=n.attached)return;const r=n.value;if(Ve(r)){const s=i.stopImmediatePropagation;i.stopImmediatePropagation=()=>{s.call(i),i._stopped=!0};const o=r.slice(),a=[i];for(let l=0;l<o.length&&!i._stopped;l++){const c=o[l];c&&Cn(c,e,5,a)}}else Cn(r,e,5,[i])};return n.value=t,n.attached=zv(),n}const Cf=t=>t.charCodeAt(0)===111&&t.charCodeAt(1)===110&&t.charCodeAt(2)>96&&t.charCodeAt(2)<123,Hv=(t,e,n,i,r,s)=>{const o=r==="svg";e==="class"?Av(t,i,o):e==="style"?Pv(t,n,i):ya(e)?Sa(e)||Iv(t,e,n,i,s):(e[0]==="."?(e=e.slice(1),!0):e[0]==="^"?(e=e.slice(1),!1):Vv(t,e,i,o))?(wf(t,e,i),!t.tagName.includes("-")&&(e==="value"||e==="checked"||e==="selected")&&Af(t,e,i,o,s,e!=="value")):t._isVueCE&&(Gv(t,e)||t._def.__asyncLoader&&(/[A-Z]/.test(e)||!bt(i)))?wf(t,Tn(e),i,s,e):(e==="true-value"?t._trueValue=i:e==="false-value"&&(t._falseValue=i),Af(t,e,i,o))};function Vv(t,e,n,i){if(i)return!!(e==="innerHTML"||e==="textContent"||e in t&&Cf(e)&&qe(n));if(e==="spellcheck"||e==="draggable"||e==="translate"||e==="autocorrect"||e==="sandbox"&&t.tagName==="IFRAME"||e==="form"||e==="list"&&t.tagName==="INPUT"||e==="type"&&t.tagName==="TEXTAREA")return!1;if(e==="width"||e==="height"){const r=t.tagName;if(r==="IMG"||r==="VIDEO"||r==="CANVAS"||r==="SOURCE")return!1}return Cf(e)&&bt(n)?!1:e in t}function Gv(t,e){const n=t._def.props;if(!n)return!1;const i=Tn(e);return Array.isArray(n)?n.some(r=>Tn(r)===i):Object.keys(n).some(r=>Tn(r)===i)}const pa=t=>{const e=t.props["onUpdate:modelValue"]||!1;return Ve(e)?n=>Xo(e,n):e};function Wv(t){t.target.composing=!0}function Pf(t){const e=t.target;e.composing&&(e.composing=!1,e.dispatchEvent(new Event("input")))}const lr=Symbol("_assign"),xo=Symbol("_initialValue");function tl(t,e,n){return e&&(t=t.trim()),n&&(t=to(t)),t}const $v={created(t,{modifiers:{lazy:e,trim:n,number:i}},r){t.parentNode&&(t.type==="text"?t[xo]=t.defaultValue.replace(/[\r\n]/g,""):t.type==="textarea"&&(t[xo]=t.defaultValue.replace(/\r\n?/g,`
`))),t[lr]=pa(r);const s=i||r.props&&r.props.type==="number";rr(t,e?"change":"input",o=>{o.target.composing||t[lr](tl(t.value,n,s))}),(n||s)&&rr(t,"change",()=>{t.value=tl(t.value,n,s)}),e||(rr(t,"compositionstart",Wv),rr(t,"compositionend",Pf),rr(t,"change",Pf))},mounted(t,{value:e,modifiers:{trim:n,number:i}}){const r=e??"",s=t[xo];delete t[xo],s!==void 0&&(t.type==="text"||t.type==="textarea")&&t.value!==s?t[lr](tl(t.value,n,i)):t.value=r},beforeUpdate(t,{value:e,oldValue:n,modifiers:{lazy:i,trim:r,number:s}},o){if(t[lr]=pa(o),t.composing)return;const a=(s||t.type==="number")&&!/^0\d/.test(t.value)?to(t.value):t.value,l=e??"";if(a===l)return;const c=t.getRootNode();(c instanceof Document||c instanceof ShadowRoot)&&c.activeElement===t&&t.type!=="range"&&(i&&e===n||r&&t.value.trim()===l)||(t.value=l)}},Xv={deep:!0,created(t,{value:e,modifiers:{number:n}},i){t._modelValue=e,rr(t,"change",()=>{const r=Array.prototype.filter.call(t.options,l=>l.selected).map(l=>n?to(ma(l)):ma(l)),s=t.multiple,o=s?mr(t._modelValue)?new Set(r):r:r[0],a=t._pendingValue=[s,s?Ve(o)?r.slice():r:o];try{t[lr](o)}finally{lp(()=>{t._pendingValue===a&&(t._pendingValue=void 0)})}}),t[lr]=pa(i)},mounted(t,{value:e,modifiers:{number:n}}){Df(t,e,n)},beforeUpdate(t,{value:e},n){t._modelValue=e,t[lr]=pa(n)},updated(t,{value:e,modifiers:{number:n}}){const i=t._pendingValue;t._pendingValue=void 0,(!i||i[0]!==t.multiple||!qv(e,i[1],i[0]))&&Df(t,e,n)}};function qv(t,e,n){if(!n||Ve(t))return zi(t,e);if(mr(t)){if(t.size!==e.length)return!1;for(const i of e)if(!t.has(i))return!1;return!0}return!1}function Df(t,e,n=!1){const i=t.multiple,r=Ve(e);if(!(i&&!r&&!mr(e))){for(let s=0,o=t.options.length;s<o;s++){const a=t.options[s],l=ma(a);if(i)if(r){const c=typeof l;c==="string"||c==="number"?a.selected=e.some(u=>String(u)===String(l)):a.selected=Bg(e,l)>-1}else a.selected=e.has(l)||n&&typeof l=="string"&&e.has(to(l));else if(zi(ma(a),e)){t.selectedIndex!==s&&(t.selectedIndex=s);return}}!i&&t.selectedIndex!==-1&&(t.selectedIndex=-1)}}function ma(t){return"_value"in t?t._value:t.value}const jv=Lt({patchProp:Hv},bv);let Lf;function Yv(){return Lf||(Lf=nv(jv))}const Kv=((...t)=>{const e=Yv().createApp(...t),{mount:n}=e;return e.mount=i=>{const r=Jv(i);if(!r)return;const s=e._component;!qe(s)&&!s.render&&!s.template&&(s.template=r.innerHTML),r.nodeType===1&&(r.textContent="");const o=n(r,!1,Zv(r));return r instanceof Element&&(r.removeAttribute("v-cloak"),r.setAttribute("data-v-app","")),o},e});function Zv(t){if(t instanceof SVGElement)return"svg";if(typeof MathMLElement=="function"&&t instanceof MathMLElement)return"mathml"}function Jv(t){return bt(t)?document.querySelector(t):t}function $p(t,e){return function(){return t.apply(e,arguments)}}const{toString:Qv}=Object.prototype,{getPrototypeOf:mi}=Object,{iterator:ro,toStringTag:Xp}=Symbol,gi=(({hasOwnProperty:t})=>(e,n)=>t.call(e,n))(Object.prototype),qp=t=>typeof t=="string"&&(t==="__proto__"||t==="constructor"||t==="prototype"),Da=(t,e,n)=>t===Object.prototype||!n&&e===null,e0=t=>{if(!Object.isExtensible(t))return!1;const e=Object.getOwnPropertyNames(t);return Object.getOwnPropertySymbols&&e.push(...Object.getOwnPropertySymbols(t)),e.every(n=>{if(qp(n))return!1;const i=Object.getOwnPropertyDescriptor(t,n);return!!i&&i.configurable&&i.writable===!0})},vu=(t,e)=>{let n=t;const i=[];for(;n!=null;){if(i.indexOf(n)!==-1)return!1;i.push(n);const r=mi(n);if(Da(n,r,n===t))return!1;if(gi(n,e))return!0;n=r}return!1},t0=(t,e)=>t!=null&&vu(t,e)?t[e]:void 0,n0=t=>{if(t==null||typeof t!="object"&&typeof t!="function")return t;const e=mi(t);if(e===null&&e0(t))return t;const n=Object.create(null),i=Object.create(null),r=[];let s=t;for(;s!=null&&r.indexOf(s)===-1;){r.push(s);const o=s===t?e:mi(s);if(Da(s,o,s===t))break;const a=Object.getOwnPropertyNames(s);Object.getOwnPropertySymbols&&a.push(...Object.getOwnPropertySymbols(s));for(const l of a)qp(l)||gi(i,l)||(n[l]=t[l],i[l]=!0);s=o}return n},xu=(t=>e=>{const n=Qv.call(e);return t[n]||(t[n]=n.slice(8,-1).toLowerCase())})(Object.create(null)),gn=t=>(t=t.toLowerCase(),e=>xu(e)===t),La=t=>e=>typeof e===t,{isArray:gr}=Array,_r=La("undefined");function os(t){return t!==null&&!_r(t)&&t.constructor!==null&&!_r(t.constructor)&&Qt(t.constructor.isBuffer)&&t.constructor.isBuffer(t)}const jp=gn("ArrayBuffer");function i0(t){let e;return typeof ArrayBuffer<"u"&&ArrayBuffer.isView?e=ArrayBuffer.isView(t):e=t&&t.buffer&&jp(t.buffer),e}const r0=La("string"),Qt=La("function"),s0=La("number"),as=t=>t!==null&&typeof t=="object",o0=t=>t===!0||t===!1,Ko=t=>{if(!as(t))return!1;const e=mi(t);return(e===null||e===Object.prototype||mi(e)===null)&&(Da(t,e,!0)||!gi(t,Xp)&&!gi(t,ro))},a0=t=>{if(!as(t)||os(t))return!1;try{return Object.keys(t).length===0&&Object.getPrototypeOf(t)===Object.prototype}catch{return!1}},l0=gn("Date"),c0=gn("File"),u0=t=>!!(t&&typeof t.uri<"u"),f0=t=>t&&typeof t.getParts<"u",d0=gn("Blob"),h0=gn("FileList"),p0=gn("Set"),m0=t=>as(t)&&Qt(t.pipe);function g0(){return typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:typeof global<"u"?global:{}}const Uf=g0(),If=typeof Uf.FormData<"u"?Uf.FormData:void 0,_0=t=>{if(!t)return!1;if(If&&t instanceof If)return!0;const e=mi(t);if(!e||e===Object.prototype||!Qt(t.append))return!1;const n=xu(t);return n==="formdata"||n==="object"&&Qt(t.toString)&&t.toString()==="[object FormData]"},v0=gn("URLSearchParams"),[x0,y0,S0,M0]=["ReadableStream","Request","Response","Headers"].map(gn),E0=t=>t.trim?t.trim():t.replace(/^[\s\uFEFF\xA0]+|[\s\uFEFF\xA0]+$/g,"");function so(t,e,{allOwnKeys:n=!1}={}){if(t===null||typeof t>"u")return;let i,r;if(typeof t!="object"&&(t=[t]),gr(t))for(i=0,r=t.length;i<r;i++)e.call(null,t[i],i,t);else{if(os(t))return;const s=n?Object.getOwnPropertyNames(t):Object.keys(t),o=s.length;let a;for(i=0;i<o;i++)a=s[i],e.call(null,t[a],a,t)}}function b0(t,e){if(os(t))return null;e=e.toLowerCase();const n=Object.keys(t);let i=n.length,r;for(;i-- >0;)if(r=n[i],e===r.toLowerCase())return r;return null}const cr=typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:global,Yp=t=>!_r(t)&&t!==cr;function rc(...t){const{caseless:e,skipUndefined:n}=Yp(this)&&this||{},i={},r=e?Object.create(null):null,s=(o,a)=>{if(a==="__proto__"||a==="constructor"||a==="prototype")return;let l=a;if(r&&typeof a=="string"){const u=a.toLowerCase(),f=r[u];f!==void 0&&gi(i,f)?l=f:r[u]=a}const c=gi(i,l)?i[l]:void 0;Ko(c)&&Ko(o)?i[l]=rc(c,o):Ko(o)?i[l]=rc({},o):gr(o)?i[l]=o.slice():(!n||!_r(o))&&(i[l]=o)};for(let o=0,a=t.length;o<a;o++){const l=t[o];if(!l||os(l)||(so(l,s),typeof l!="object"||gr(l)||!Object.getOwnPropertySymbols))continue;const c=Object.getOwnPropertySymbols(l);for(let u=0;u<c.length;u++){const f=c[u];N0.call(l,f)&&s(l[f],f)}}return i}const T0=(t,e,n,{allOwnKeys:i}={})=>(so(e,(r,s)=>{n&&Qt(r)?Object.defineProperty(t,s,{__proto__:null,value:$p(r,n),writable:!0,enumerable:!0,configurable:!0}):Object.defineProperty(t,s,{__proto__:null,value:r,writable:!0,enumerable:!0,configurable:!0})},{allOwnKeys:i}),t),A0=t=>(t.charCodeAt(0)===65279&&(t=t.slice(1)),t),w0=(t,e,n,i)=>{t.prototype=Object.create(e.prototype,i),Object.defineProperty(t.prototype,"constructor",{__proto__:null,value:t,writable:!0,enumerable:!1,configurable:!0}),Object.defineProperty(t,"super",{__proto__:null,value:e.prototype}),n&&Object.assign(t.prototype,n)},R0=(t,e,n,i)=>{let r,s,o;const a={};if(e=e||{},t==null)return e;do{for(r=Object.getOwnPropertyNames(t),s=r.length;s-- >0;)o=r[s],(!i||i(o,t,e))&&!a[o]&&(e[o]=t[o],a[o]=!0);t=n!==!1&&mi(t)}while(t&&(!n||n(t,e))&&t!==Object.prototype);return e},C0=(t,e,n)=>{t=String(t),(n===void 0||n>t.length)&&(n=t.length),n-=e.length;const i=t.indexOf(e,n);return i!==-1&&i===n},P0=t=>{if(!t)return null;if(gr(t))return t;let e=t.length;if(!Number.isSafeInteger(e)||e<0||e>4294967295)return null;const n=new Set,i=new Set;let r=t;for(;r!=null&&n.size<e;){if(i.has(r))return null;i.add(r);const o=mi(r);if(Da(r,o,r===t))break;Object.getOwnPropertyNames(r).forEach(a=>{const l=+a;Number.isInteger(l)&&l>=0&&l<e&&String(l)===a&&gi(r,a)&&n.add(l)}),r=o}if(n.size!==e)return null;const s=new Array(e);for(;e-- >0;)s[e]=t[e];return s},D0=(t=>e=>t&&e instanceof t)(typeof Uint8Array<"u"&&mi(Uint8Array)),L0=(t,e)=>{const i=(t&&t[ro]).call(t);let r;for(;(r=i.next())&&!r.done;){const s=r.value;e.call(t,s[0],s[1])}},U0=(t,e)=>{let n;const i=[];for(;(n=t.exec(e))!==null;)i.push(n);return i},I0=gn("HTMLFormElement"),O0=t=>t.toLowerCase().replace(/[-_\s]([a-z\d])(\w*)/g,function(n,i,r){return i.toUpperCase()+r}),{propertyIsEnumerable:N0}=Object.prototype,F0=gn("RegExp"),Kp=(t,e)=>{const n=Object.getOwnPropertyDescriptors(t),i={};so(n,(r,s)=>{let o;(o=e(r,s,t))!==!1&&(i[s]=o||r)}),Object.defineProperties(t,i)},B0=t=>{Kp(t,(e,n)=>{if(Qt(t)&&["arguments","caller","callee"].includes(n))return!1;const i=t[n];if(Qt(i)){if(e.enumerable=!1,"writable"in e){e.writable=!1;return}e.set||(e.set=()=>{throw Error("Can not rewrite read-only method '"+n+"'")})}})},z0=(t,e)=>{const n={},i=r=>{r.forEach(s=>{n[s]=!0})};return gr(t)?i(t):i(String(t).split(e)),n},k0=()=>{},H0=(t,e)=>t!=null&&Number.isFinite(t=+t)?t:e;function V0(t){return!!(t&&Qt(t.append)&&t[Xp]==="FormData"&&t[ro])}const G0=t=>{const e=new WeakSet,n=i=>{if(as(i)){if(e.has(i))return;if(os(i))return i;if(!("toJSON"in i)){e.add(i);let r;if(p0(i)){r=[];for(const s of i){const o=n(s);!_r(o)&&r.push(o)}}else r=gr(i)?[]:{},so(i,(s,o)=>{const a=n(s);!_r(a)&&(r[o]=a)});return e.delete(i),r}}return i};return n(t)},W0=gn("AsyncFunction"),$0=t=>t&&(as(t)||Qt(t))&&Qt(t.then)&&Qt(t.catch),Zp=((t,e)=>t?setImmediate:e?((n,i)=>(cr.addEventListener("message",({source:r,data:s})=>{r===cr&&s===n&&i.length&&i.shift()()},!1),r=>{i.push(r),cr.postMessage(n,"*")}))(`axios@${Math.random()}`,[]):n=>setTimeout(n))(typeof setImmediate=="function",Qt(cr.postMessage)),X0=typeof queueMicrotask<"u"?queueMicrotask.bind(cr):typeof process<"u"&&process.nextTick||Zp,Jp=t=>t!=null&&Qt(t[ro]),q0=t=>t!=null&&vu(t,ro)&&Jp(t),C={isArray:gr,isArrayBuffer:jp,isBuffer:os,isFormData:_0,isArrayBufferView:i0,isString:r0,isNumber:s0,isBoolean:o0,isObject:as,isPlainObject:Ko,isEmptyObject:a0,isReadableStream:x0,isRequest:y0,isResponse:S0,isHeaders:M0,isUndefined:_r,isDate:l0,isFile:c0,isReactNativeBlob:u0,isReactNative:f0,isBlob:d0,isRegExp:F0,isFunction:Qt,isStream:m0,isURLSearchParams:v0,isTypedArray:D0,isFileList:h0,forEach:so,merge:rc,extend:T0,trim:E0,stripBOM:A0,inherits:w0,toFlatObject:R0,kindOf:xu,kindOfTest:gn,endsWith:C0,toArray:P0,forEachEntry:L0,matchAll:U0,isHTMLForm:I0,hasOwnProperty:gi,hasOwnProp:gi,hasOwnInPrototypeChain:vu,getSafeProp:t0,toSafeFlatObject:n0,reduceDescriptors:Kp,freezeMethods:B0,toObjectSet:z0,toCamelCase:O0,noop:k0,toFiniteNumber:H0,findKey:b0,global:cr,isContextDefined:Yp,isSpecCompliantForm:V0,toJSONObject:G0,isAsyncFn:W0,isThenable:$0,setImmediate:Zp,asap:X0,isIterable:Jp,isSafeIterable:q0},j0=C.toObjectSet(["age","authorization","content-length","content-type","etag","expires","from","host","if-modified-since","if-unmodified-since","last-modified","location","max-forwards","proxy-authorization","referer","retry-after","user-agent"]),Y0=t=>{const e=Object.create(null);let n,i,r;return t&&t.split(`
`).forEach(function(o){r=o.indexOf(":"),n=o.substring(0,r).trim().toLowerCase(),i=o.substring(r+1).trim();const a=C.hasOwnProp(e,n);!n||a&&C.hasOwnProp(j0,n)||(n==="set-cookie"?a?e[n].push(i):e[n]=[i]:e[n]=a?e[n]+", "+i:i)}),e};function K0(t){let e=0,n=t.length;for(;e<n;){const i=t.charCodeAt(e);if(i!==9&&i!==32)break;e+=1}for(;n>e;){const i=t.charCodeAt(n-1);if(i!==9&&i!==32)break;n-=1}return e===0&&n===t.length?t:t.slice(e,n)}const Z0=new RegExp("[\\u0000-\\u0008\\u000a-\\u001f\\u007f]+","g"),J0=new RegExp("[^\\u0009\\u0020-\\u007e\\u0080-\\u00ff]+","g");function yu(t,e){return C.isArray(t)?t.map(n=>yu(n,e)):K0(String(t).replace(e,""))}const Q0=t=>yu(t,Z0),ex=t=>yu(t,J0);function Qp(t){const e=Object.create(null);return C.forEach(t.toJSON(),(n,i)=>{e[i]=ex(n)}),e}const Of=Symbol("internals");function vs(t){return t&&String(t).trim().toLowerCase()}function Zo(t){return t===!1||t==null?t:C.isArray(t)?t.map(Zo):Q0(String(t))}function tx(t){const e=Object.create(null),n=/([^\s,;=]+)\s*(?:=\s*([^,;]+))?/g;let i;for(;i=n.exec(t);)e[i[1]]=i[2];return e}const nx=/^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$/;function nl(t){let e=0,n=t.length;for(;e<n;){const i=t.charCodeAt(e);if(i!==9&&i!==32)break;e+=1}for(;n>e;){const i=t.charCodeAt(n-1);if(i!==9&&i!==32)break;n-=1}return e===0&&n===t.length?t:t.slice(e,n)}function ix(t){const e=t.length-1;if(e<1||t.charCodeAt(0)!==34||t.charCodeAt(e)!==34)return t;let n="";for(let i=1;i<e;i++){const r=t.charCodeAt(i);if(r===34||r===92&&(i+=1,i>=e))return t;n+=t[i]}return n}function rx(t){const e=Object.create(null),n=String(t);let i=0,r=!1,s=!1;function o(a){const l=nl(n.slice(i,a)),c=l.indexOf("=");if(c<1)return;const u=nl(l.slice(0,c));if(!nx.test(u))return;const f=u.toLowerCase();if(f==="__proto__"||f==="constructor"||f==="prototype")return;const d=nl(l.slice(c+1));e[f]=ix(d)}for(let a=0;a<n.length;a++){const l=n.charCodeAt(a);r?s?s=!1:l===92?s=!0:l===34&&(r=!1):l===34?r=!0:(l===44||l===59)&&(o(a),i=a+1)}return o(n.length),e}const sx=t=>/^[-_a-zA-Z0-9^`|~,!#$%&'*+.]+$/.test(t.trim()),ox="__Proto__",Nf=t=>t==="__proto__"?ox:t;function il(t,e,n,i,r){if(C.isFunction(i))return i.call(t,e,n);if(r&&(e=n),!!C.isString(e)){if(C.isString(i))return e.indexOf(i)!==-1;if(C.isRegExp(i))return i.test(e)}}function ax(t){return t.trim().toLowerCase().replace(/([a-z\d])(\w*)/g,(e,n,i)=>n.toUpperCase()+i)}function lx(t,e){const n=C.toCamelCase(" "+e);["get","set","has"].forEach(i=>{Object.defineProperty(t,i+n,{__proto__:null,value:function(r,s,o){return this[i].call(this,e,r,s,o)},configurable:!0})})}let Dt=class{constructor(e){e&&this.set(e)}set(e,n,i){const r=this;function s(a,l,c){const u=vs(l);if(!u)return;const f=C.findKey(r,u);(!f||r[f]===void 0||c===!0||c===void 0&&r[f]!==!1)&&(r[Nf(f||l)]=Zo(a))}const o=(a,l)=>C.forEach(a,(c,u)=>s(c,u,l));if(C.isPlainObject(e)||e instanceof this.constructor)o(e,n);else if(C.isString(e)&&(e=e.trim())&&!sx(e))o(Y0(e),n);else if(C.isObject(e)&&C.isSafeIterable(e)){let a=Object.create(null),l,c;for(const u of e){if(!C.isArray(u))throw new TypeError("Object iterator must return a key-value pair");c=u[0],C.hasOwnProp(a,c)?(l=a[c],a[c]=C.isArray(l)?[...l,u[1]]:[l,u[1]]):a[c]=u[1]}o(a,n)}else e!=null&&s(n,e,i);return this}get(e,n){if(e=vs(e),e){const i=C.findKey(this,e);if(i){const r=this[i];if(!n)return r;if(n===!0)return tx(r);if(C.isFunction(n))return n.call(this,r,i);if(C.isRegExp(n))return n.exec(r);throw new TypeError("parser must be boolean|regexp|function")}}}has(e,n){if(e=vs(e),e){const i=C.findKey(this,e);return!!(i&&this[i]!==void 0&&(!n||il(this,this[i],i,n)))}return!1}delete(e,n){const i=this;let r=!1;function s(o){if(o=vs(o),o){const a=C.findKey(i,o);a&&(!n||il(i,i[a],a,n))&&(delete i[a],r=!0)}}return C.isArray(e)?e.forEach(s):s(e),r}clear(e){const n=Object.keys(this);let i=n.length,r=!1;for(;i--;){const s=n[i];(!e||il(this,this[s],s,e,!0))&&(delete this[s],r=!0)}return r}normalize(e){const n=this,i=Object.create(null);return C.forEach(this,(r,s)=>{const o=C.findKey(i,s);if(o){n[o]=Zo(r),delete n[s];return}const a=Nf(e?ax(s):String(s).trim());a!==s&&delete n[s],n[a]=Zo(r),i[a]=!0}),this}concat(...e){return this.constructor.concat(this,...e)}toJSON(e){const n=Object.create(null);return C.forEach(this,(i,r)=>{i!=null&&i!==!1&&(n[r]=e&&C.isArray(i)?i.join(", "):i)}),n}[Symbol.iterator](){return Object.entries(this.toJSON())[Symbol.iterator]()}toString(){return Object.entries(this.toJSON()).map(([e,n])=>e+": "+n).join(`
`)}getSetCookie(){const e=this.get("set-cookie");return C.isArray(e)?e:e==null||e===!1?[]:[e]}get[Symbol.toStringTag](){return"AxiosHeaders"}static from(e){return e instanceof this?e:new this(e)}static parseParameters(e){return rx(e)}static concat(e,...n){const i=new this(e);return n.forEach(r=>i.set(r)),i}static accessor(e){const i=(this[Of]=this[Of]={accessors:{}}).accessors,r=this.prototype;function s(o){const a=vs(o);i[a]||(lx(r,o),i[a]=!0)}return C.isArray(e)?e.forEach(s):s(e),this}};Dt.accessor(["Content-Type","Content-Length","Content-Encoding","Accept","Accept-Encoding","User-Agent","Authorization"]);C.reduceDescriptors(Dt.prototype,({value:t},e)=>{let n=e[0].toUpperCase()+e.slice(1);return{get:()=>t,set(i){this[n]=i}}});C.freezeMethods(Dt);const ga="[REDACTED ****]";function cx(t){if(C.hasOwnProp(t,"toJSON"))return!0;let e=Object.getPrototypeOf(t);for(;e&&e!==Object.prototype;){if(C.hasOwnProp(e,"toJSON"))return!0;e=Object.getPrototypeOf(e)}return!1}function ux(t,e){const n=new Set(e.map(s=>String(s).toLowerCase())),i=[],r=s=>{if(s===null||typeof s!="object"||C.isBuffer(s))return s;if(i.indexOf(s)!==-1)return;s instanceof Dt&&(s=s.toJSON()),i.push(s);let o;if(C.isArray(s))o=[],s.forEach((a,l)=>{const c=r(a);C.isUndefined(c)||(o[l]=c)});else{if(!C.isPlainObject(s)&&cx(s))return i.pop(),s;o=Object.create(null);for(const[a,l]of Object.entries(s)){const c=n.has(a.toLowerCase())?ga:r(l);C.isUndefined(c)||(o[a]=c)}}return i.pop(),o};return r(t)}function Ff(t){try{return String(t)}catch{return""}}function fx(t){return t.errors.map(n=>{try{return n&&n.message?Ff(n.message):Ff(n)}catch{return""}}).filter(Boolean).join("; ")||t.name||"AggregateError"}const dx=`
Caused by: `,sc=Symbol("causeStack");function hx(t,e){const n=C.hasOwnProp(t,sc)&&t[sc];return n&&e.endsWith(n)?e.length-n.length:-1}function px(t,e){try{const n=e&&e.stack;if(typeof n!="string"||!n)return;const i=t.stack;if(typeof i!="string"||!i)return;const r=dx+n;t.stack=i+r,Object.defineProperty(t,sc,{__proto__:null,value:r})}catch{}}let ge=class em extends Error{static from(e,n,i,r,s,o){let a=e.message;!a&&C.isArray(e.errors)&&e.errors.length&&(a=fx(e));const l=new em(a,n||e.code,i,r,s);return Object.defineProperty(l,"cause",{__proto__:null,value:e,writable:!0,enumerable:!1,configurable:!0}),l.name=e.name,px(l,e),e.status!=null&&l.status==null&&(l.status=e.status),o&&Object.assign(l,o),l}constructor(e,n,i,r,s){super(e),Object.defineProperty(this,"message",{__proto__:null,value:e,enumerable:!0,writable:!0,configurable:!0}),this.name="AxiosError",this.isAxiosError=!0,n&&(this.code=n),i&&(this.config=i),r&&(this.request=r),s&&(this.response=s,this.status=s.status)}toJSON(){const e=this.config,n=e&&C.hasOwnProp(e,"redact")?e.redact:void 0,i=C.isArray(n)&&n.length>0?ux(e,n):C.toJSONObject(e);return{message:this.message,name:this.name,description:this.description,number:this.number,fileName:this.fileName,lineNumber:this.lineNumber,columnNumber:this.columnNumber,stack:this.stack,config:i,code:this.code,status:this.status}}};ge.ERR_BAD_OPTION_VALUE="ERR_BAD_OPTION_VALUE";ge.ERR_BAD_OPTION="ERR_BAD_OPTION";ge.ECONNABORTED="ECONNABORTED";ge.ETIMEDOUT="ETIMEDOUT";ge.ECONNREFUSED="ECONNREFUSED";ge.ERR_NETWORK="ERR_NETWORK";ge.ERR_FR_TOO_MANY_REDIRECTS="ERR_FR_TOO_MANY_REDIRECTS";ge.ERR_DEPRECATED="ERR_DEPRECATED";ge.ERR_BAD_RESPONSE="ERR_BAD_RESPONSE";ge.ERR_BAD_REQUEST="ERR_BAD_REQUEST";ge.ERR_CANCELED="ERR_CANCELED";ge.ERR_NOT_SUPPORT="ERR_NOT_SUPPORT";ge.ERR_INVALID_URL="ERR_INVALID_URL";ge.ERR_FORM_DATA_DEPTH_EXCEEDED="ERR_FORM_DATA_DEPTH_EXCEEDED";const mx=null,tm=100;function oc(t){return C.isPlainObject(t)||C.isArray(t)}function nm(t){return C.endsWith(t,"[]")?t.slice(0,-2):t}function rl(t,e,n){return t?t.concat(e).map(function(r,s){return r=nm(r),!n&&s?"["+r+"]":r}).join(n?".":""):e}function gx(t){return C.isArray(t)&&!t.some(oc)}const _x=C.toFlatObject(C,{},null,function(e){return/^is[A-Z]/.test(e)});function Ua(t,e,n){if(!C.isObject(t))throw new TypeError("target must be an object");e=e||new FormData;const i=(S,y)=>{const _=C.getSafeProp(n,S);return C.isUndefined(_)?y:_},r=i("metaTokens",!0),s=i("visitor")||x,o=i("dots",!1),a=i("indexes",!1),l=i("Blob")||typeof Blob<"u"&&Blob,c=i("maxDepth",tm),u=l&&C.isSpecCompliantForm(e),f=[];if(!C.isFunction(s))throw new TypeError("visitor must be a function");function d(S){if(S===null)return"";if(C.isDate(S))return S.toISOString();if(C.isBoolean(S))return S.toString();if(!u&&C.isBlob(S))throw new ge("Blob is not supported. Use a Buffer instead.");if(C.isArrayBuffer(S)||C.isTypedArray(S)){if(u&&typeof l=="function")return new l([S]);throw new ge("Blob is not supported. Use a Buffer instead.",ge.ERR_NOT_SUPPORT)}return S}function p(S){if(S>c)throw new ge("Object is too deeply nested ("+S+" levels). Max depth: "+c,ge.ERR_FORM_DATA_DEPTH_EXCEEDED)}function g(S,y){if(c===1/0)return JSON.stringify(S);const _=[];return JSON.stringify(S,function(R,D){if(!C.isObject(D))return D;for(;_.length&&_[_.length-1]!==this;)_.pop();return _.push(D),p(y+_.length-1),D})}function x(S,y,_){let O=S;if(C.isReactNative(e)&&C.isReactNativeBlob(S))return e.append(rl(_,y,o),d(S)),!1;if(S&&!_&&typeof S=="object"){if(C.endsWith(y,"{}"))y=r?y:y.slice(0,-2),S=g(S,1);else if(C.isArray(S)&&gx(S)||(C.isFileList(S)||C.endsWith(y,"[]"))&&(O=C.toArray(S)))return y=nm(y),O.forEach(function(D,I){!(C.isUndefined(D)||D===null)&&e.append(a===!0?rl([y],I,o):a===null?y:y+"[]",d(D))}),!1}return oc(S)?!0:(e.append(rl(_,y,o),d(S)),!1)}const m=Object.assign(_x,{defaultVisitor:x,convertValue:d,isVisitable:oc});function h(S,y,_=0){if(!C.isUndefined(S)){if(p(_),f.indexOf(S)!==-1)throw new Error("Circular reference detected in "+y.join("."));f.push(S),C.forEach(S,function(R,D){(!(C.isUndefined(R)||R===null)&&s.call(e,R,C.isString(D)?D.trim():D,y,m))===!0&&h(R,y?y.concat(D):[D],_+1)}),f.pop()}}if(!C.isObject(t))throw new TypeError("data must be an object");return h(t),e}function Bf(t){const e={"!":"%21","'":"%27","(":"%28",")":"%29","~":"%7E","%20":"+"};return encodeURIComponent(t).replace(/[!'()~]|%20/g,function(i){return e[i]})}function Su(t,e){this._pairs=[],t&&Ua(t,this,e)}const im=Su.prototype;im.append=function(e,n){this._pairs.push([e,n])};im.toString=function(e){const n=e?i=>e.call(this,i,Bf):Bf;return this._pairs.map(function(r){return n(r[0])+"="+n(r[1])},"").join("&")};function vx(t){return encodeURIComponent(t).replace(/%3A/gi,":").replace(/%24/g,"$").replace(/%2C/gi,",").replace(/%20/g,"+")}function rm(t,e,n){if(!e)return t;t=t||"";const i=C.isFunction(n)?{serialize:n}:n,r=C.getSafeProp(i,"encode")||vx,s=C.getSafeProp(i,"serialize");let o;if(s?o=s(e,i):o=C.isURLSearchParams(e)?e.toString():new Su(e,i).toString(r),o){const a=t.indexOf("#");a!==-1&&(t=t.slice(0,a)),t+=(t.indexOf("?")===-1?"?":"&")+o}return t}const xs=Symbol("internals");function sm(t){return t?t.length:0}function zf(t){if(t)for(;t.length&&t[t.length-1]===null;)t.pop()}function xx(t){return typeof t=="string"&&t!==""&&String(Number(t))===t?Number(t):t}function ys(t,e){const n=t.handlers,i=sm(n);n!==e.handlersRef?(e.handlersRef=n,e.handlerEntries.clear()):i!==e.handlersLength&&(i?e.handlerEntries.forEach(function(s,o){n[s.index]!==s.handler&&e.handlerEntries.delete(o)}):e.handlerEntries.clear()),e.handlersLength=i}class kf{constructor(){this.handlers=[],this[xs]={handlersRef:this.handlers,handlersLength:this.handlers.length,handlerEntries:new Map,iterationDepth:0,nextId:0}}use(e,n,i){const r={fulfilled:e,rejected:n,synchronous:i&&C.hasOwnInPrototypeChain(i,"synchronous")?i.synchronous:!1,runWhen:i&&C.hasOwnInPrototypeChain(i,"runWhen")?i.runWhen:null},s=this[xs];this.handlers==null&&(this.handlers=[]),ys(this,s);const o=s.nextId++;return this.handlers.push(r),s.handlerEntries.set(o,{handler:r,index:this.handlers.length-1}),s.handlersLength=this.handlers.length,o}eject(e){const n=this[xs];ys(this,n);const i=xx(e),r=n.handlerEntries.get(i);if(r){if(n.handlerEntries.delete(i),this.handlers[r.index]!==r.handler)return;this.handlers[r.index]=null,n.iterationDepth||(zf(this.handlers),n.handlersLength=this.handlers.length)}}clear(){this.handlers&&(this.handlers=[],ys(this,this[xs]))}forEach(e){const n=this[xs];ys(this,n),n.iterationDepth++;try{C.forEach(this.handlers,function(r){r!==null&&e(r)})}finally{--n.iterationDepth||(ys(this,n),zf(this.handlers),n.handlersLength=sm(this.handlers))}}}const Mu={silentJSONParsing:!0,forcedJSONParsing:!0,clarifyTimeoutError:!1,legacyInterceptorReqResOrdering:!0,advertiseZstdAcceptEncoding:!1,validateStatusUndefinedResolves:!0,encodeBasicAuthUsername:!1},yx=typeof URLSearchParams<"u"?URLSearchParams:Su,Sx=typeof FormData<"u"?FormData:null,Mx=typeof Blob<"u"?Blob:null,Ex={isBrowser:!0,classes:{URLSearchParams:yx,FormData:Sx,Blob:Mx},protocols:["http","https","file","blob","url","data"]},Eu=typeof window<"u"&&typeof document<"u",ac=typeof navigator=="object"&&navigator||void 0,bx=Eu&&(!ac||["ReactNative","NativeScript","NS"].indexOf(ac.product)<0),Tx=typeof WorkerGlobalScope<"u"&&self instanceof WorkerGlobalScope&&typeof self.importScripts=="function",Ax=Eu&&window.location.href||"http://localhost",wx=Object.freeze(Object.defineProperty({__proto__:null,hasBrowserEnv:Eu,hasStandardBrowserEnv:bx,hasStandardBrowserWebWorkerEnv:Tx,navigator:ac,origin:Ax},Symbol.toStringTag,{value:"Module"})),Ct={...wx,...Ex};function Rx(t,e){return Ua(t,new Ct.classes.URLSearchParams,{visitor:function(n,i,r,s){return Ct.isNode&&C.isBuffer(n)?(this.append(i,n.toString("base64")),!1):s.defaultVisitor.apply(this,arguments)},...e})}const Hf=tm;function om(t){if(t>Hf)throw new ge("FormData field is too deeply nested ("+t+" levels). Max depth: "+Hf,ge.ERR_FORM_DATA_DEPTH_EXCEEDED)}function Cx(t){const e=[],n=/[^.[\]]+|\[([^.[\]]*)]/g;let i;for(;(i=n.exec(t))!==null;)om(e.length),e.push(i[0]==="[]"?"":i[1]||i[0]);return e}function am(t){const e={},n=Object.keys(t);let i;const r=n.length;let s;for(i=0;i<r;i++)s=n[i],e[s]=t[s];return e}function lm(t){if(!C.isArray(t))return t;const e=Object.keys(t);return e.length!==t.length||e.some((n,i)=>n!==String(i))?am(t):t}function Px(t){const e=[t];for(;e.length;){const n=e.pop();Object.keys(n).forEach(i=>{const r=n[i]=lm(n[i]);(C.isArray(r)||C.isPlainObject(r))&&e.push(r)})}return t}function cm(t){function e(n,i,r,s){om(s);let o=n[s++];if(o==="__proto__")return!0;const a=Number.isFinite(+o),l=s>=n.length;return o=!o&&C.isArray(r)?r.length:o,l?(C.hasOwnProp(r,o)?(r[o]=lm(r[o]),r[o]=C.isArray(r[o])?r[o].concat(i):[r[o],i]):r[o]=i,!a):((!C.hasOwnProp(r,o)||!C.isObject(r[o]))&&(r[o]=[]),e(n,i,r[o],s)&&C.isArray(r[o])&&(r[o]=am(r[o])),!a)}if(C.isFormData(t)&&C.isFunction(t.entries)){const n={};return C.forEachEntry(t,(i,r)=>{e(Cx(i),r,n,0)}),Px(n)}return null}const um=Object.freeze(["get","delete","head","options","post","put","patch","purge","link","unlink","query"]),Ar=(t,e)=>t!=null&&C.hasOwnProp(t,e)?t[e]:void 0;function Dx(t,e,n){if(C.isString(t))try{return(e||JSON.parse)(t),C.trim(t)}catch(i){if(i.name!=="SyntaxError")throw i}return(n||JSON.stringify)(t)}const ls={transitional:Mu,adapter:["xhr","http","fetch"],transformRequest:[function(e,n){const i=n.getContentType()||"",r=i.indexOf("application/json")>-1,s=C.isObject(e);if(s&&C.isHTMLForm(e)&&(e=new FormData(e)),C.isFormData(e))return r?JSON.stringify(cm(e)):e;if(C.isArrayBuffer(e)||C.isBuffer(e)||C.isStream(e)||C.isFile(e)||C.isBlob(e)||C.isReadableStream(e))return e;if(C.isArrayBufferView(e))return e.buffer;if(C.isURLSearchParams(e))return n.setContentType("application/x-www-form-urlencoded;charset=utf-8",!1),e.toString();let a;if(s){const l=Ar(this,"formSerializer");if(i.indexOf("application/x-www-form-urlencoded")>-1)return Rx(e,l).toString();if((a=C.isFileList(e))||i.indexOf("multipart/form-data")>-1){const c=Ar(this,"env"),u=c&&c.FormData;return Ua(a?{"files[]":e}:e,u&&new u,l)}}return s||r?(n.setContentType("application/json",!1),Dx(e)):e}],transformResponse:[function(e){const n=Ar(this,"transitional")||ls.transitional,i=n&&n.forcedJSONParsing,r=Ar(this,"responseType"),s=r==="json";if(C.isResponse(e)||C.isReadableStream(e))return e;if(e&&C.isString(e)&&(i&&!r||s)){const a=!(n&&n.silentJSONParsing)&&s;try{return JSON.parse(e,Ar(this,"parseReviver"))}catch(l){if(a)throw l.name==="SyntaxError"?ge.from(l,ge.ERR_BAD_RESPONSE,this,null,Ar(this,"response")):l}}return e}],timeout:0,xsrfCookieName:"XSRF-TOKEN",xsrfHeaderName:"X-XSRF-TOKEN",maxContentLength:-1,maxBodyLength:-1,env:{FormData:Ct.classes.FormData,Blob:Ct.classes.Blob},validateStatus:function(e){return e>=200&&e<300},headers:{common:{Accept:"application/json, text/plain, */*","Content-Type":void 0}}};C.forEach(um,t=>{ls.headers[t]={}});function sl(t,e){const n=this||ls,i=e||n,r=Dt.from(i.headers);let s=i.data;return C.forEach(t,function(a){s=a.call(n,s,r.normalize(),e?e.status:void 0)}),r.normalize(),s}function fm(t){return!!(t&&t.__CANCEL__)}let oo=class extends ge{constructor(e,n,i){super(e??"canceled",ge.ERR_CANCELED,n,i),this.name="CanceledError",this.__CANCEL__=!0}};function dm(t,e,n){const i=n.config.validateStatus;!n.status||!i||i(n.status)?t(n):e(new ge("Request failed with status code "+n.status,n.status>=400&&n.status<500?ge.ERR_BAD_REQUEST:ge.ERR_BAD_RESPONSE,n.config,n.request,n))}const Lx=/[\t\n\r]/g;function hm(t){if(typeof t!="string")return t;let e=0;for(;e<t.length&&t.charCodeAt(e)<=32;)e++;return t.slice(e).replace(Lx,"")}function ol(t){const e=/^([-+\w]{1,25}):(?:\/\/)?/.exec(t);return e&&e[1].toLowerCase()||""}const Vf=t=>{try{return decodeURIComponent(t)}catch{return t}},pm=Ct.hasStandardBrowserEnv?{write(t,e,n,i,r,s,o){if(typeof document>"u")return;const a=[`${t}=${encodeURIComponent(e)}`];C.isNumber(n)&&a.push(`expires=${new Date(n).toUTCString()}`),C.isString(i)&&a.push(`path=${i}`),C.isString(r)&&a.push(`domain=${r}`),s===!0&&a.push("secure"),C.isString(o)&&a.push(`SameSite=${o}`),document.cookie=a.join("; ")},read(t){if(typeof document>"u")return null;const e=document.cookie;if(!e)return null;const n=e.split(";");for(let i=0;i<n.length;i++){const r=n[i].replace(/^\s+/,""),s=r.indexOf("=");if(s!==-1&&r.slice(0,s)===t)return Vf(r.slice(s+1))}return null},async readAsync(t){try{const e=typeof window<"u"&&window.cookieStore;if(e&&C.isFunction(e.get)){const n=await e.get(t);return n?Vf(n.value):null}}catch{}return this.read(t)},remove(t){this.write(t,"",Date.now()-864e5,"/")}}:{write(){},read(){return null},async readAsync(){return null},remove(){}};function Ux(t,e){t=t||10;const n=new Array(t),i=new Array(t);let r=0,s=0,o;return e=e!==void 0?e:1e3,function(l){const c=Date.now(),u=i[s];o||(o=c),n[r]=l,i[r]=c;let f=s,d=0;for(;f!==r;)d+=n[f++],f=f%t;if(r=(r+1)%t,r===s&&(s=(s+1)%t),c-o<e)return;const p=u&&c-u;return p?Math.round(d*1e3/p):void 0}}function Ix(t,e){let n=0,i=1e3/e,r,s;const o=(u,f=Date.now())=>{n=f,r=null,s&&(clearTimeout(s),s=null),t(...u)};return[(...u)=>{const f=Date.now(),d=f-n;d>=i?o(u,f):(r=u,s||(s=setTimeout(()=>{s=null,o(r)},i-d)))},()=>r&&o(r),(...u)=>o(u)]}const _a=(t,e,n=3)=>{let i=0;const r=Ux(50,250);return Ix(s=>{if(!s||!C.isNumber(s.loaded))return;const o=s.loaded,a=s.lengthComputable?s.total:void 0,l=Math.max(0,a!=null?Math.min(o,a):o),c=Math.max(0,l-i),u=r(c);i=Math.max(i,l);const f={loaded:l,total:a,progress:a?l/a:void 0,bytes:c,rate:u||void 0,estimated:u&&a?(a-l)/u:void 0,event:s,lengthComputable:a!=null,[e?"download":"upload"]:!0};t(f)},n)},Gf=(t,e)=>{const n=t!=null;return[i=>e[0]({lengthComputable:n,total:t,loaded:i}),e[1]]},Wf=(t,e=C.asap)=>(...n)=>e(()=>t(...n)),Ox=Ct.hasStandardBrowserEnv?(t=>e=>(e=new URL(e,document.baseURI||Ct.origin),t.protocol===e.protocol&&t.host===e.host&&t.port===e.port))(new URL(Ct.origin)):()=>!0;function Nx(t){return typeof t!="string"?!1:/^([a-z][a-z\d+\-.]*:)?\/\//i.test(t)}function Fx(t,e){if(!e)return t;let n=t.length;for(;n>0&&t.charCodeAt(n-1)===47;)n--;return n===0?"/"+e.replace(/^[/\\\t\n\r]+/,""):t.slice(0,n)+"/"+e.replace(/^\/+/,"")}const Bx=/^https?:(?!\/\/)/i;function zx(t){return t&&t.replace(/(^|&)([^=&]*=)?[^&]+/g,(e,n,i="")=>`${n}${i}${ga}`)}function kx(t){const e=t.replace(/^(https?:\/{0,2})[^/?#]*@/i,`$1${ga}@`),n=e.indexOf("#"),r=(n===-1?e:e.slice(0,n)).replace(/([?&][^=&#]*=)[^&#]*/g,`$1${ga}`);return n===-1?r:`${r}#${zx(e.slice(n+1))}`}function $f(t,e){if(typeof t=="string"){const n=hm(t);if(Bx.test(n))throw new ge(`Invalid URL ${JSON.stringify(kx(n))}: missing "//" after protocol`,ge.ERR_INVALID_URL,e)}}function mm(t,e,n,i){$f(e,i);let r=!Nx(e);return t&&(r||n===!1)?($f(t,i),Fx(t,e)):e}function Hx(t){const e=[{value:t}],n=new WeakSet,i=new WeakSet;for(;e.length;){const{value:r,done:s}=e.pop();if(!C.isPlainObject(r)&&!C.isArray(r))continue;if(s){n.delete(r);continue}if(n.has(r))throw new ge("Circular reference detected in params",ge.ERR_BAD_OPTION_VALUE);if(i.has(r))continue;i.add(r),n.add(r),e.push({value:r,done:!0});const o=Object.keys(r);Object.getOwnPropertySymbols&&Object.getOwnPropertyDescriptor&&Object.getOwnPropertySymbols(r).forEach(a=>{const l=Object.getOwnPropertyDescriptor(r,a);l&&l.enumerable&&o.push(a)}),o.forEach(a=>{if(a==="__proto__"||a==="constructor"||a==="prototype"){const l=Object.getOwnPropertyDescriptor(r,a);l&&C.hasOwnProp(l,"value")&&e.push({value:l.value})}else e.push({value:r[a]})})}}const Xf=t=>t instanceof Dt?{...t}:t,lc=t=>Object.getOwnPropertySymbols&&Object.getOwnPropertyDescriptor?Object.keys(t).concat(Object.getOwnPropertySymbols(t).filter(e=>{const n=Object.getOwnPropertyDescriptor(t,e);return n&&n.enumerable})):Object.keys(t);function Vx(t,e){const n=[],i=new WeakMap,r={};function s(a,l){if(!C.isPlainObject(l))return C.isArray(l)?l.slice():l;const c=C.isPlainObject(a)?a:r;let u=i.get(l);if(u||(u=new WeakMap,i.set(l,u)),u.has(c))return u.get(c);const f={};return u.set(c,f),n.push({base:c,source:l,result:f}),f}const o=C.isUndefined(e)?s(void 0,t):s(t,e);for(;n.length;){const{base:a,source:l,result:c}=n.pop(),u=new Set(lc(a)),f=new Set(lc(l));new Set([...u,...f]).forEach(p=>{if(p==="__proto__"||p==="constructor"||p==="prototype")return;const g=f.has(p),x=g?l[p]:void 0,m=(!g||C.isPlainObject(x))&&u.has(p)?a[p]:void 0;c[p]=g?s(m,x):s(void 0,m)})}return Hx(o),o}function Hi(t,e,n,i){return C.isPlainObject(t)&&C.isPlainObject(e)?C.merge.call({caseless:i},t,e):C.isPlainObject(e)?C.merge({},e):C.isArray(e)?e.slice():e}function gm(t,e,n,i){if(C.isUndefined(e)){if(!C.isUndefined(t))return Hi(void 0,t,n,i)}else return Hi(t,e,n,i)}function al(t,e){if(!C.isUndefined(e))return Hi(void 0,e)}function yt(t,e){if(C.isUndefined(e)){if(!C.isUndefined(t))return Hi(void 0,t)}else return Hi(void 0,e)}function Gx(t,e,n){const i=C.hasOwnProp(e,"transitional")?e.transitional:void 0;if(!C.isUndefined(i))if(C.isPlainObject(i)){if(C.hasOwnProp(i,n))return i[n]}else return;const r=C.hasOwnProp(t,"transitional")?t.transitional:void 0;if(C.isPlainObject(r)&&C.hasOwnProp(r,n))return r[n]}function cc(t,e,n,i,r){if(C.hasOwnProp(r,n))return Hi(t,e);if(C.hasOwnProp(i,n))return Hi(void 0,t)}function Wx(t,e,n){return gm(Xf(t),Xf(e),n,!0)}const $x=Object.freeze({__proto__:null,value:Object.prototype.hasOwnProperty,enumerable:!1,writable:!0,configurable:!0}),qf={url:al,method:al,data:al,baseURL:yt,transformRequest:yt,transformResponse:yt,params:Vx,paramsSerializer:yt,timeout:yt,timeoutErrorMessage:yt,withCredentials:yt,withXSRFToken:yt,adapter:yt,responseType:yt,xsrfCookieName:yt,xsrfHeaderName:yt,onUploadProgress:yt,onDownloadProgress:yt,decompress:yt,maxContentLength:yt,maxBodyLength:yt,beforeRedirect:yt,transport:yt,httpAgent:yt,httpsAgent:yt,cancelToken:yt,socketPath:yt,allowedSocketPaths:yt,responseEncoding:yt,validateStatus:cc,headers:Wx};function vr(t,e){t=t||{},e=e||{};const n=Object.create(null);Object.defineProperty(n,"hasOwnProperty",$x);const i=lc({...t,...e});for(let r=0,s=i.length;r<s;r++){const o=i[r];if(o==="__proto__"||o==="constructor"||o==="prototype")continue;const a=C.hasOwnProp(qf,o)?qf[o]:gm,l=C.hasOwnProp(t,o)?t[o]:void 0,c=C.hasOwnProp(e,o)?e[o]:void 0,u=a===cc?a(l,c,o,t,e):a(l,c,o);C.isUndefined(u)&&a!==cc||(n[o]=u)}return C.hasOwnProp(e,"validateStatus")&&C.isUndefined(e.validateStatus)&&Gx(t,e,"validateStatusUndefinedResolves")===!1&&(C.hasOwnProp(t,"validateStatus")?n.validateStatus=Hi(void 0,t.validateStatus):delete n.validateStatus),n}const Xx=["content-type","content-length"];function qx(t,e,n){if(n!=="content-only"){t.set(e);return}Object.entries(e||{}).forEach(([i,r])=>{Xx.includes(i.toLowerCase())&&t.set(i,r)})}const jf=t=>encodeURIComponent(t).replace(/%([0-9A-F]{2})/gi,(e,n)=>String.fromCharCode(parseInt(n,16))),jx=t=>pm.read(t);function _m(t,e=jx){const n=vr({},t),i=p=>C.hasOwnProp(n,p)?n[p]:void 0,r=i("data");let s=i("withXSRFToken");const o=i("xsrfHeaderName"),a=i("xsrfCookieName");let l=i("headers");const c=i("auth"),u=i("baseURL"),f=i("allowAbsoluteUrls"),d=i("url");if(n.headers=l=Dt.from(l),n.url=rm(mm(u,d,f,n),i("params"),i("paramsSerializer")),c){const p=C.getSafeProp(c,"username")||"",g=C.getSafeProp(c,"password")||"",x=i("transitional"),m=x&&C.hasOwnProp(x,"encodeBasicAuthUsername")&&x.encodeBasicAuthUsername===!0;try{l.set("Authorization","Basic "+btoa((m?jf(p):p)+":"+(g?jf(g):"")))}catch(h){throw ge.from(h,ge.ERR_BAD_OPTION_VALUE,t)}}if(C.isFormData(r)){const p=C.getSafeProp(r,"getHeaders");Ct.hasStandardBrowserEnv||Ct.hasStandardBrowserWebWorkerEnv||C.isReactNative(r)?l.setContentType(void 0):C.isFunction(p)&&qx(l,p.call(r),i("formDataHeaderPolicy"))}if(Ct.hasStandardBrowserEnv&&(C.isFunction(s)&&(s=s(n)),s===!0||s==null&&Ox(n.url))){const g=o&&a&&e(a);g&&l.set(o,g)}return n}const Yx=typeof XMLHttpRequest<"u",Kx=Yx&&function(t){return new Promise(function(n,i){let r;try{const I=Ct.hasStandardBrowserEnv&&typeof window<"u"&&window.cookieStore;r=I&&C.isFunction(I.get)}catch{}let s;const o=_m(t,r?I=>(s=I,null):void 0);let a=o.data;const l=Dt.from(o.headers).normalize();let{responseType:c,onUploadProgress:u,onDownloadProgress:f}=o,d,p,g,x,m,h,S;function y(){clearTimeout(p);try{m&&m()}catch(I){setTimeout(()=>{throw I})}try{h&&h()}catch(I){setTimeout(()=>{throw I})}_&&(x&&_.removeEventListener("progress",x),_.upload&&(g&&_.upload.removeEventListener("progress",g),m&&_.upload.removeEventListener("loadend",m))),o.cancelToken&&o.cancelToken.unsubscribe(d),o.signal&&o.signal.removeEventListener("abort",d)}let _=new XMLHttpRequest;_.open(o.method.toUpperCase(),o.url,!0),_.timeout=o.timeout;function O(I){if(!_)return;if(_.status===0&&(ol(hm(o.url))||ol(Ct.origin))!=="file"&&!(_.responseURL&&_.responseURL.startsWith("file:"))){i(new ge("Request aborted",ge.ECONNABORTED,t,_)),y(),_=null;return}try{I?S&&S(I):h&&h()}catch(Q){setTimeout(()=>{throw Q})}if(!_)return;const T=Dt.from("getAllResponseHeaders"in _&&_.getAllResponseHeaders()),L={data:!c||c==="text"||c==="json"?_.responseText:_.response,status:_.status,statusText:_.statusText,headers:T,config:t,request:_};dm(function($){n($),y()},function($){i($),y()},L),_=null}if("onloadend"in _?_.onloadend=O:_.onreadystatechange=function(){!_||_.readyState!==4||_.status===0&&!(_.responseURL&&_.responseURL.startsWith("file:"))||setTimeout(O)},_.onabort=function(){_&&(i(new ge("Request aborted",ge.ECONNABORTED,t,_)),y(),_=null)},_.onerror=function(T){const b=T&&T.message?T.message:"Network Error",L=new ge(b,ge.ERR_NETWORK,t,_);L.event=T||null,i(L),y(),_=null},_.ontimeout=function(){if(!_)return;let T=o.timeout?"timeout of "+o.timeout+"ms exceeded":"timeout exceeded";const b=o.transitional||Mu;o.timeoutErrorMessage&&(T=o.timeoutErrorMessage),i(new ge(T,b.clarifyTimeoutError?ge.ETIMEDOUT:ge.ECONNABORTED,t,_)),y(),_=null},a===void 0&&l.setContentType(null),C.isUndefined(o.withCredentials)||(_.withCredentials=!!o.withCredentials),c&&c!=="json"&&(_.responseType=o.responseType),f&&([x,h,S]=_a(f,!0),_.addEventListener("progress",x)),u&&_.upload&&([g,m]=_a(u),_.upload.addEventListener("progress",g),_.upload.addEventListener("loadend",m)),o.cancelToken||o.signal){if(d=I=>{if(!_)return;i(!I||I.type?new oo(null,t,_):I);const T=_;y(),_=null,T.abort()},o.cancelToken&&o.cancelToken.subscribe(d),!_)return;o.signal&&(o.signal.aborted?d():o.signal.addEventListener("abort",d))}if(!_)return;const R=ol(o.url);if(R&&!Ct.protocols.includes(R)){i(new ge("Unsupported protocol "+R+":",ge.ERR_BAD_REQUEST,t)),y();return}const D=()=>{_&&("setRequestHeader"in _&&C.forEach(Qp(l),function(T,b){_.setRequestHeader(b,T)}),_.send(a||null))};if(s){const I=typeof performance<"u"&&C.isFunction(performance.now)?()=>performance.now():Date.now,T=_.timeout>0?I()+Number(_.timeout):void 0,b=()=>{if(!_)return;const L=_;L.ontimeout(),L.abort()};if(T!==void 0){const L=()=>{const Q=T-I();Q>0?p=setTimeout(L,Math.min(Q,2147483647)):b()};L()}pm.readAsync(s).then(L=>{if(_){if(T!==void 0&&I()>=T){b();return}if(L){const Q=C.hasOwnProp(o,"xsrfHeaderName")&&o.xsrfHeaderName;l.set(Q,L)}D()}}).catch(L=>{_&&(i(ge.from(L,null,t,_)),y(),_=null)})}else D()})},Zx=(t,e)=>{if(t=t?t.filter(Boolean):[],!e&&!t.length)return;const n=new AbortController;let i=!1;const r=function(l){if(!i){i=!0,o();const c=l instanceof Error?l:this.reason;n.abort(c instanceof ge?c:new oo(c instanceof Error?c.message:c))}};let s=e&&setTimeout(()=>{s=null,r(new ge(`timeout of ${e}ms exceeded`,ge.ETIMEDOUT))},e);const o=()=>{t&&(s&&clearTimeout(s),s=null,t.forEach(l=>{const c=C.getSafeProp(l,"unsubscribe");C.isFunction(c)?c.call(l,r):l.removeEventListener("abort",r)}),t=null)};t.forEach(l=>{if(!i){if(l.aborted){r.call(l);return}l.addEventListener("abort",r,{once:!0})}});const{signal:a}=n;return a.unsubscribe=()=>C.asap(o),a},Jx=function*(t,e){let n=t.byteLength;if(n<e){yield t;return}let i=0,r;for(;i<n;)r=i+e,yield t.slice(i,r),i=r},Qx=async function*(t,e){for await(const n of ey(t))yield*Jx(n,e)},ey=async function*(t){if(t[Symbol.asyncIterator]){yield*t;return}const e=t.getReader();try{for(;;){const{done:n,value:i}=await e.read();if(n)break;yield i}}finally{await e.cancel()}},Yf=(t,e,n,i)=>{const r=Qx(t,e);let s=0,o,a=l=>{o||(o=!0,i&&i(l))};return new ReadableStream({async pull(l){try{const{done:c,value:u}=await r.next();if(c){a(),l.close();return}let f=u.byteLength;if(n){let d=s+=f;n(d)}l.enqueue(new Uint8Array(u))}catch(c){throw r.return().catch(()=>{}),a(c),c}},cancel(l){return a(l),r.return()}},{highWaterMark:2})},Di=`\r
`,Kf=t=>String(t).replace(/\r\n|\r|\n/g,Di),Zf=t=>String(t).replace(/[\r\n"]/g,e=>e==="\r"?"%0D":e===`
`?"%0A":"%22"),Ss=(t,e)=>{let n=0;for(let i=0;i<t.length;i++){const r=t.charCodeAt(i);e&&(r===13||r===10)?(r===13&&t.charCodeAt(i+1)===10&&i++,n+=2):r<128?n++:r<2048?n+=2:r>=55296&&r<=56319&&t.charCodeAt(i+1)>=56320&&t.charCodeAt(i+1)<=57343?(n+=4,i++):n+=3}return n};class Jo extends TypeError{constructor(e,n){super(e),this.name="FormDataError",this.reason=n}}function ty(t,e,n,i,r){if(!C.isFunction(e))throw new Jo("Blob is not supported","blob");if(!C.isString(r)||!/^[A-Za-z0-9'()+_,./:=? -]{1,70}$/.test(r)||/ $/.test(r))throw new Jo("Invalid multipart boundary","boundary");const s="--"+r+"--"+Di;let o=s.length;const a=[],l=u=>{if(o+u>n)throw i()};l(0);for(const[u,f]of t){const d=C.isString(f),p=d?Ss(f,!0):f.size;if(!Number.isFinite(p)||p<0)throw new Jo("Unsupported FormData part size","part");l(p+Ss(u,!0)+(!d&&f.name?Ss(f.name,!1):0)+(!d&&f.type?Ss(f.type,!1):0));let g="--"+r+Di+'Content-Disposition: form-data; name="'+Zf(Kf(u))+'"';d||(g+='; filename="'+Zf(C.isString(f.name)?f.name:"blob")+'"'+Di+"Content-Type: "+String(f.type||"application/octet-stream").replace(/[\r\n]/g,"")),g+=Di+Di;const x=Ss(g,!1)+p+Di.length;l(x),o+=x,a.push({header:g,value:f,isString:d})}const c=[];for(const u of a)c.push(u.header,u.isString?Kf(u.value):u.value,Di);return c.push(s),new e(c,{type:"multipart/form-data; boundary="+r})}function ny(t,e,n,i,r){if(!C.isFunction(e))throw new ge("Blob is not supported",ge.ERR_NOT_SUPPORT);if(r===void 0)if(C.isFunction(Ct.generateString))r="axios-"+Ct.generateString(36,"0123456789abcdef");else{const s=C.global.crypto;if(!s||!C.isFunction(s.getRandomValues))throw new ge("Random byte generation is not supported",ge.ERR_NOT_SUPPORT);const o=new Uint8Array(18);s.getRandomValues(o),r="axios-"+Array.from(o,a=>("0"+a.toString(16)).slice(-2)).join("")}try{return ty(t,e,n,i,r)}catch(s){if(s instanceof Jo){const o=s.reason==="boundary"?ge.ERR_BAD_OPTION_VALUE:ge.ERR_BAD_REQUEST;throw new ge(s.message,o)}throw s}}const Jf=t=>t>=48&&t<=57||t>=65&&t<=70||t>=97&&t<=102,vm=(t,e,n)=>e+2<n&&Jf(t.charCodeAt(e+1))&&Jf(t.charCodeAt(e+2)),Qf=t=>t<=57?t-48:(t&223)-55,iy=t=>t>=65&&t<=90||t>=97&&t<=122||t>=48&&t<=57||t===43||t===47||t===45||t===95,ry=t=>t===9||t===10||t===12||t===13||t===32,sy=t=>{const e=Math.floor(t/4),n=t%4;return e*3+(n===2?1:n===3?2:0)},oy=t=>{const e=t.length;let n=0;return e>0&&t.charCodeAt(e-1)===61&&(n++,e>1&&t.charCodeAt(e-2)===61&&n++),Math.floor((e-n)*3/4)},ay=t=>{const e=t.length;let n=0,i=0,r=!1;for(let s=0;s<e;s++){let o=t.charCodeAt(s);if(o===37&&vm(t,s,e)&&(o=Qf(t.charCodeAt(s+1))*16+Qf(t.charCodeAt(s+2)),s+=2),!ry(o)){if(o===61){i++;continue}if(!iy(o)||i>0){r=!0;continue}n++}}return r||i>2||i>0&&(n+i)%4!==0||n%4===1?oy(t):sy(n)},ly=(t,e,n)=>{if(!t||typeof t!="string"||!/^data:/i.test(t))return 0;const i=t.indexOf(",");if(i<0)return 0;const r=t.slice(5,i),s=t.slice(i+1);if(n.test(r))return e(s);let a=0;for(let l=0,c=s.length;l<c;l++){const u=s.charCodeAt(l);if(u===37&&vm(s,l,c))a+=1,l+=2;else if(u<128)a+=1;else if(u<2048)a+=2;else if(u>=55296&&u<=56319&&l+1<c){const f=s.charCodeAt(l+1);f>=56320&&f<=57343?(a+=4,l++):a+=3}else a+=3}return a};function cy(t){const e=typeof t=="string"?t.indexOf("#"):-1;return ly(e===-1?t:t.slice(0,e),ay,/; *base64[\t\n\f\r ]*$/i)}const bu="1.22.0",ed=64*1024,td={cache:"default",redirect:"follow",referrer:"about:client",referrerPolicy:"",mode:"cors",integrity:"",keepalive:!1,priority:"auto",window:null},{isFunction:Vr}=C,uy=t=>encodeURIComponent(t).replace(/%([0-9A-F]{2})/gi,(e,n)=>String.fromCharCode(parseInt(n,16))),nd=t=>{if(!C.isString(t))return t;try{return decodeURIComponent(t)}catch{return t}},yo=(t,...e)=>{try{return!!t(...e)}catch{return!1}},xm=t=>{try{if(t!==null&&(typeof t=="object"||typeof t=="function")){const e=t.then;Vr(e)&&e.call(t,void 0,C.noop)}}catch{}},fy=t=>{if(t!=null)try{const e=t.cancel;Vr(e)&&xm(e.call(t))}catch{}},dy=t=>{const e=t.indexOf("://");let n=t;return e!==-1&&(n=n.slice(e+3)),n.includes("@")||n.includes(":")},hy=t=>{const e=C.global!==void 0&&C.global!==null?C.global:globalThis,{ReadableStream:n,TextEncoder:i}=e;t=C.merge.call({skipUndefined:!0},{Request:e.Request,Response:e.Response,Blob:e.Blob},t);const r=C.hasOwnProp(t,"fetch")?t.fetch:void 0,{Request:s,Response:o,Blob:a}=t,l=r?Vr(r):typeof fetch=="function",c=Vr(s),u=Vr(o);if(!l)return!1;const f=l&&Vr(n),d=l&&(typeof i=="function"?(y=>_=>y.encode(_))(new i):async y=>new Uint8Array(await new s(y).arrayBuffer())),p=c&&f&&yo(()=>{let y=!1;const _=new s(Ct.origin,{body:new n,method:"POST",get duplex(){return y=!0,"half"}}),O=_.headers.has("Content-Type");return _.body!=null&&xm(_.body.cancel()),y&&!O}),g=u&&f&&yo(()=>{const y=new o("").body;try{return C.isReadableStream(y)}finally{fy(y)}}),x=Object.assign(Object.create(null),td);c&&!yo(()=>new s(Ct.origin,x))&&(delete x.cache,yo(()=>new s(Ct.origin,x))||(x.cache=td.cache));const m={stream:g&&(y=>y.body)};l&&["text","arrayBuffer","blob","formData","stream"].forEach(y=>{!m[y]&&(m[y]=(_,O)=>{let R=_&&_[y];if(R)return R.call(_);throw new ge(`Response type '${y}' is not supported`,ge.ERR_NOT_SUPPORT,O)})});const h=async y=>{if(y==null)return 0;if(C.isBlob(y))return y.size;if(C.isArrayBufferView(y)||C.isArrayBuffer(y))return y.byteLength;if(C.isURLSearchParams(y)&&(y=y+""),C.isString(y))return(await d(y)).byteLength},S=async(y,_)=>{const O=C.toFiniteNumber(y.getContentLength());return O??h(_)};return async y=>{let{url:_,method:O,data:R,signal:D,cancelToken:I,timeout:T,onDownloadProgress:b,onUploadProgress:L,responseType:Q,headers:$,withCredentials:ae="same-origin",fetchOptions:le,maxContentLength:J,maxBodyLength:te,maxRedirects:G}=_m(y);const _e=C.isNumber(J)&&J>-1,Se=C.isNumber(te)&&te>-1,De=Pe=>C.hasOwnProp(y,Pe)?y[Pe]:void 0;let Be=r||fetch;Q=Q?(Q+"").toLowerCase():"text";let Je=Zx([D,I&&I.toAbortSignal()],T),ee=null;const pe=Je&&Je.unsubscribe&&(()=>{Je.unsubscribe()});let Ae,ye=null,Fe=null;const ze=()=>new ge("Request body larger than maxBodyLength limit",ge.ERR_BAD_REQUEST,y,ee);try{let Pe;const A=De("auth");if(A){const N=C.getSafeProp(A,"username")||"",W=C.getSafeProp(A,"password")||"";Pe={username:N,password:W}}let P;if(dy(_)){if(P=new URL(_,Ct.origin),!Pe&&(P.username||P.password)){const N=nd(P.username),W=nd(P.password);Pe={username:N,password:W}}(P.username||P.password)&&(P.username="",P.password="",_=P.href)}if(Pe&&($.delete("authorization"),$.set("Authorization","Basic "+btoa(uy((Pe.username||"")+":"+(Pe.password||""))))),_e&&P&&P.protocol==="data:"&&cy(P.href)>J)throw new ge("maxContentLength size of "+J+" exceeded",ge.ERR_BAD_RESPONSE,y,ee);const V=C.isSpecCompliantForm(R)&&Dt.from(De("headers")).getContentType();let w;if(C.isString(V)&&/^multipart\/form-data(?:\s*;|$)/i.test(V.trim())){const N=Dt.parseParameters(V);C.hasOwnProp(N,"boundary")&&(w=N.boundary)}if(C.isSpecCompliantForm(R)&&O!=="get"&&O!=="head"&&(Se||L&&p||w!==void 0)&&(R=ny(R,a,Se?te:1/0,ze,w),$.setContentType(w===void 0?R.type:V),Ae=R.size),Se&&O!=="get"&&O!=="head"){const N=await h(R);if(typeof N=="number"&&isFinite(N)&&(Ae=N,N>te))throw ze()}const ne=Se&&(C.isReadableStream(R)||C.isStream(R)),K=(N,W,X)=>Yf(N,ed,me=>{if(Se&&me>te)throw ye=ze();W&&W(me)},X);if(p&&O!=="get"&&O!=="head"&&(L||ne)){if(Ae=Ae??await S($,R),Ae!==0||ne){let N=new s(_,{method:"POST",body:R,duplex:"half"}),W;if(C.isFormData(R)&&(W=N.headers.get("content-type"))&&$.setContentType(W),N.body){const[X,me]=L&&Gf(Ae,_a(Wf(L)))||[];R=K(N.body,X,me)}}}else if(ne&&!c&&f&&O!=="get"&&O!=="head")R=K(R);else if(ne&&c&&!p&&O!=="get"&&O!=="head")throw new ge("Stream request bodies are not supported by the current fetch implementation",ge.ERR_NOT_SUPPORT,y,ee);C.isString(ae)||(ae=ae?"include":"omit");const se=c&&"credentials"in s.prototype;if(C.isFormData(R)){const N=$.getContentType();N&&/^multipart\/form-data/i.test(N)&&!/boundary=/i.test(N)&&$.delete("content-type")}$.set("User-Agent","axios/"+bu,!1);const j=le==null?le:Object.assign(Object.create(null),le);j&&(delete j.body,delete j.headers,delete j.method,delete j.signal,delete j.duplex,delete j.credentials);const re=Object.assign(Object.create(null),j,{signal:Je,method:O.toUpperCase(),headers:Qp($.normalize()),body:R,duplex:"half",credentials:se?ae:void 0});c&&(C.forEach(x,(N,W)=>{re[W]===void 0&&(re[W]=N)}),re.signal===void 0&&(re.signal=null),re.body===void 0&&(re.body=null)),G===0&&(re.redirect="manual",j&&(j.redirect="manual")),ee=c&&new s(_,re);let H=await(c?Be(ee,j):Be(_,re));const M=Dt.from(H.headers);if(_e){const N=C.toFiniteNumber(M.getContentLength());if(N!=null&&N>J)throw new ge("maxContentLength size of "+J+" exceeded",ge.ERR_BAD_RESPONSE,y,ee)}const v=g&&(Q==="stream"||Q==="response");if(g&&H.body&&(b||_e||v&&pe)){const N={};["status","statusText","headers"].forEach(ke=>{N[ke]=H[ke]});const W=C.toFiniteNumber(M.getContentLength()),[X,me]=b&&Gf(W,_a(Wf(b),!0))||[];let he=0;const xe=ke=>{if(_e&&(he=ke,he>J))throw Fe=new ge("maxContentLength size of "+J+" exceeded",ge.ERR_BAD_RESPONSE,y,ee);X&&X(ke)};H=new o(Yf(H.body,ed,xe,()=>{me&&me(),pe&&pe()}),N)}Q=Q||"text";let U=await m[C.findKey(m,Q)||"text"](H,y);if(_e&&!g&&!v){let N;if(U!=null&&(typeof U.byteLength=="number"?N=U.byteLength:typeof U.size=="number"?N=U.size:typeof U=="string"&&(N=typeof i=="function"?new i().encode(U).byteLength:U.length)),typeof N=="number"&&N>J)throw new ge("maxContentLength size of "+J+" exceeded",ge.ERR_BAD_RESPONSE,y,ee)}return!v&&pe&&pe(),await new Promise((N,W)=>{dm(N,W,{data:U,headers:Dt.from(H.headers),status:H.status,statusText:H.statusText,config:y,request:ee})})}catch(Pe){if(pe&&pe(),Je&&Je.aborted&&Je.reason instanceof ge){const A=Je.reason;throw A.config=y,ee&&(A.request=ee),Pe!==A&&Object.defineProperty(A,"cause",{__proto__:null,value:Pe,writable:!0,enumerable:!1,configurable:!0}),A}if(ye)throw ee&&!ye.request&&(ye.request=ee),ye;if(Fe)throw Fe;if(Pe instanceof ge)throw ee&&!Pe.request&&(Pe.request=ee),Pe;if(Pe&&Pe.name==="TypeError"&&/Load failed|fetch/i.test(Pe.message)){const A=new ge("Network Error",ge.ERR_NETWORK,y,ee,Pe&&Pe.response);throw Object.defineProperty(A,"cause",{__proto__:null,value:Pe.cause||Pe,writable:!0,enumerable:!1,configurable:!0}),A}throw ge.from(Pe,Pe&&Pe.code,y,ee,Pe&&Pe.response)}}},py=new Map,ym=new WeakSet,my=t=>{const e=hy(t);return e&&ym.add(e),e},gy=t=>ym.has(t),Sm=t=>{const e=Object.create(null),n=t&&C.hasOwnProp(t,"env")&&t.env;["fetch","Request","Response","Blob"].forEach(p=>{n&&C.hasOwnProp(n,p)&&(e[p]=n[p])});const{fetch:i,Request:r,Response:s,Blob:o}=e,a=[r,s,i,o];let l=a.length,c=l,u,f,d=py;for(;c--;)u=a[c],f=d.get(u),f===void 0&&d.set(u,f=c?new Map:my(e)),d=f;return f};Sm();const Ys={http:mx,xhr:Kx,fetch:{get:Sm}};C.forEach(Ys,(t,e)=>{if(t){try{Object.defineProperty(t,"name",{__proto__:null,value:e})}catch{}Object.defineProperty(t,"adapterName",{__proto__:null,value:e})}});const id=t=>`- ${t}`,_y=t=>C.isFunction(t)||t===null||t===!1;function vy(t,e){t=C.isArray(t)?t:[t];const{length:n}=t;let i,r;const s={};for(let o=0;o<n;o++){i=t[o];let a;if(r=i,!_y(i)&&(r=Ys[(a=String(i)).toLowerCase()],r===void 0))throw new ge(`Unknown adapter '${a}'`);if(r&&(C.isFunction(r)||(r=r.get(e))))break;s[a||"#"+o]=r}if(!r){const o=Object.entries(s).map(([l,c])=>`adapter ${l} `+(c===!1?"is not supported by the environment":"is not available in the build"));let a=n?o.length>1?`since :
`+o.map(id).join(`
`):" "+id(o[0]):"as no adapter specified";throw new ge("There is no suitable adapter to dispatch the request "+a,ge.ERR_NOT_SUPPORT)}return r}function xy(t){return!!t&&(t===Ys.xhr||t===Ys.http||gy(t))}const Ks={getAdapter:vy,isBuiltinAdapter:xy,adapters:Ys};function Mm(t,e){const n=C.getSafeProp(t,"url");if(n!=null||C.getSafeProp(t,"baseURL"))return;const i=e(),r=Ks.adapters.http;if(!(r&&i===r&&C.getSafeProp(t,"socketPath"))&&Ks.isBuiltinAdapter(i))throw new ge(`Invalid URL: url cannot be ${n===null?"null":"undefined"} when baseURL is not set`,ge.ERR_INVALID_URL,t)}function ll(t){if(t.cancelToken&&t.cancelToken.throwIfRequested(),t.signal&&t.signal.aborted)throw new oo(null,t)}function yy(){return typeof performance<"u"&&C.isFunction(performance.now)?()=>performance.now():Date.now}function rd(t,e){return Math.max(0,Math.round(t()-e))}function cl(t){const e=C.toSafeFlatObject(t);ll(e),e.headers=Dt.from(C.getSafeProp(e,"headers")),e.data=sl.call(e,e.transformRequest),["post","put","patch"].indexOf(e.method)!==-1&&e.headers.setContentType("application/x-www-form-urlencoded",!1);const n=Ks.getAdapter(e.adapter||ls.adapter,e);Mm(e,()=>n);const i=yy(),r=i();return n(e).then(function(o){ll(e),o.duration=rd(i,r),e.response=o;try{o.data=sl.call(e,e.transformResponse,o)}finally{delete e.response}return o.headers=Dt.from(o.headers),o},function(o){if(!fm(o)&&(ll(e),o&&o.response)){o.response.duration=rd(i,r),e.response=o.response;try{o.response.data=sl.call(e,e.transformResponse,o.response)}finally{delete e.response}o.response.headers=Dt.from(o.response.headers)}return Promise.reject(o)})}const Ia={};["object","boolean","number","function","string","symbol"].forEach((t,e)=>{Ia[t]=function(i){return typeof i===t||"a"+(e<1?"n ":" ")+t}});const sd={};Ia.transitional=function(e,n,i){function r(s,o){return"[Axios v"+bu+"] Transitional option '"+s+"'"+o+(i?". "+i:"")}return(s,o,a)=>{if(e===!1)throw new ge(r(o," has been removed"+(n?" in "+n:"")),ge.ERR_DEPRECATED);return n&&!sd[o]&&(sd[o]=!0,console.warn(r(o," has been deprecated since v"+n+" and will be removed in the near future"))),e?e(s,o,a):!0}};Ia.spelling=function(e){return(n,i)=>(console.warn(`${i} is likely a misspelling of ${e}`),!0)};function Sy(t,e,n){if(typeof t!="object"||t===null)throw new ge("options must be an object",ge.ERR_BAD_OPTION_VALUE);const i=Object.keys(t);let r=i.length;for(;r-- >0;){const s=i[r],o=Object.prototype.hasOwnProperty.call(e,s)?e[s]:void 0;if(o){const a=t[s],l=a===void 0||o(a,s,t);if(l!==!0)throw new ge("option "+s+" must be "+l,ge.ERR_BAD_OPTION_VALUE);continue}if(n!==!0)throw new ge("Unknown option "+s,ge.ERR_BAD_OPTION)}}const Qo={assertOptions:Sy,validators:Ia},Ot=Qo.validators,ul=t=>{if(t==null||C.isPlainObject(t)||t instanceof Dt)return!0;try{return C.isObject(t)&&C.getSafeProp(t,Symbol.toStringTag)==="AxiosHeaders"&&["toJSON","set","get","has","delete","clear","normalize","concat","toString",Symbol.iterator].every(e=>C.isFunction(C.getSafeProp(t,e)))}catch{return!1}};let pr=class{constructor(e){this.defaults=e||{},this.interceptors={request:new kf,response:new kf}}async request(e,n){try{return await this._request(e,n)}catch(i){if(i instanceof Error)try{let r={};Error.captureStackTrace?Error.captureStackTrace(r):r=new Error;const s=r.stack;let o="";if(typeof s=="string"){const a=s.indexOf(`
`);o=a===-1?"":s.slice(a+1)}if(!i.stack)i.stack=o;else if(o){const a=o.indexOf(`
`),l=a===-1?-1:o.indexOf(`
`,a+1),c=l===-1?o:o.slice(l+1),u=String(i.stack),f=hx(i,u),d=f===-1?u:u.slice(0,f),p=f===-1?"":u.slice(f);d.endsWith(c)||(i.stack=d+`
`+o+p)}}catch{}throw i}}_request(e,n){typeof e=="string"?(n=n||{},n.url=e):n=e||{},n=vr(this.defaults,n);const{transitional:i,paramsSerializer:r,headers:s}=n;i!==void 0&&Qo.assertOptions(i,{silentJSONParsing:Ot.transitional(Ot.boolean),forcedJSONParsing:Ot.transitional(Ot.boolean),clarifyTimeoutError:Ot.transitional(Ot.boolean),legacyInterceptorReqResOrdering:Ot.transitional(Ot.boolean),advertiseZstdAcceptEncoding:Ot.transitional(Ot.boolean),validateStatusUndefinedResolves:Ot.transitional(Ot.boolean),encodeBasicAuthUsername:Ot.transitional(Ot.boolean)},!1),r!=null&&(C.isFunction(r)?n.paramsSerializer={serialize:r}:Qo.assertOptions(r,{encode:Ot.function,serialize:Ot.function},!0)),n.allowAbsoluteUrls!==void 0||(C.hasOwnProp(this.defaults,"allowAbsoluteUrls")&&this.defaults.allowAbsoluteUrls!==void 0?n.allowAbsoluteUrls=this.defaults.allowAbsoluteUrls:n.allowAbsoluteUrls=!0),Qo.assertOptions(n,{baseUrl:Ot.spelling("baseURL"),withXsrfToken:Ot.spelling("withXSRFToken")},!0),n.method=(C.getSafeProp(n,"method")||C.getSafeProp(this.defaults,"method")||"get").toLowerCase();const o=C.getSafeProp(s,"common"),a=C.getSafeProp(s,n.method),l=s&&C.merge(ul(o)?o:void 0,ul(a)?a:void 0);s&&C.forEach(um.concat("common"),m=>{ul(C.getSafeProp(s,m))&&delete s[m]}),n.headers=Dt.concat(l,s);const c=[];let u=!0;this.interceptors.request.forEach(function(h){if(typeof h.runWhen=="function"&&h.runWhen(n)===!1)return;u=u&&h.synchronous;const S=n.transitional||Mu;S&&S.legacyInterceptorReqResOrdering?c.unshift(h.fulfilled,h.rejected):c.push(h.fulfilled,h.rejected)});const f=[];this.interceptors.response.forEach(function(h){f.push(h.fulfilled,h.rejected)});let d,p=0,g;if(!u){const m=[cl.bind(this),void 0];for(m.unshift(...c),m.push(...f),g=m.length,d=Promise.resolve(n);p<g;)d=d.then(m[p++],m[p++]);return d}g=c.length;let x=n;for(;p<g;){const m=c[p++],h=c[p++];try{x=m?m(x):x}catch(S){if(!h){d=Promise.reject(S);break}try{const y=h.call(this,S);C.isThenable(y)&&(d=Promise.resolve(y).then(()=>cl.call(this,x)))}catch(y){d=Promise.reject(y)}break}}if(!d)try{d=cl.call(this,x)}catch(m){d=Promise.reject(m)}for(p=0,g=f.length;p<g;)d=d.then(f[p++],f[p++]);return d}getUri(e){e=vr(this.defaults,e),Mm(e,()=>Ks.getAdapter(e.adapter||ls.adapter,e));const n=mm(e.baseURL,e.url,e.allowAbsoluteUrls,e);return rm(n,e.params,e.paramsSerializer)}};C.forEach(["delete","get","head","options"],function(e){pr.prototype[e]=async function(n,i){return this.request(vr(i||{},{method:e,url:n,data:i&&C.hasOwnProp(i,"data")?i.data:void 0}))}});C.forEach(["post","put","patch","query"],function(e){function n(i){return async function(s,o,a){return this.request(vr(a||{},{method:e,headers:i?{"Content-Type":"multipart/form-data"}:{},url:s,data:o}))}}pr.prototype[e]=n(),e!=="query"&&(pr.prototype[e+"Form"]=n(!0))});let My=class Em{constructor(e){if(typeof e!="function")throw new TypeError("executor must be a function.");let n;this.promise=new Promise(function(s){n=s});const i=this;this.promise.then(r=>{if(!i._listeners)return;let s=i._listeners.length;for(;s-- >0;)i._listeners[s](r);i._listeners=null}),this.promise.then=r=>{let s;const o=new Promise(a=>{i.subscribe(a),s=a}).then(r);return o.cancel=function(){i.unsubscribe(s)},o},e(function(s,o,a){i.reason||(i.reason=new oo(s,o,a),n(i.reason))})}throwIfRequested(){if(this.reason)throw this.reason}subscribe(e){if(this.reason){e(this.reason);return}this._listeners?this._listeners.push(e):this._listeners=[e]}unsubscribe(e){if(!this._listeners)return;const n=this._listeners.indexOf(e);n!==-1&&this._listeners.splice(n,1)}toAbortSignal(){const e=new AbortController,n=i=>{e.abort(i)};return this.subscribe(n),e.signal.unsubscribe=()=>this.unsubscribe(n),e.signal}static source(){let e;return{token:new Em(function(r){e=r}),cancel:e}}};function Ey(t){return function(n){return t.apply(null,n)}}function by(t){return C.isObject(t)&&t.isAxiosError===!0}const ea={Continue:100,SwitchingProtocols:101,Processing:102,EarlyHints:103,Ok:200,Created:201,Accepted:202,NonAuthoritativeInformation:203,NoContent:204,ResetContent:205,PartialContent:206,MultiStatus:207,AlreadyReported:208,ImUsed:226,MultipleChoices:300,MovedPermanently:301,Found:302,SeeOther:303,NotModified:304,UseProxy:305,Unused:306,TemporaryRedirect:307,PermanentRedirect:308,BadRequest:400,Unauthorized:401,PaymentRequired:402,Forbidden:403,NotFound:404,MethodNotAllowed:405,NotAcceptable:406,ProxyAuthenticationRequired:407,RequestTimeout:408,Conflict:409,Gone:410,LengthRequired:411,PreconditionFailed:412,PayloadTooLarge:413,ContentTooLarge:413,UriTooLong:414,UnsupportedMediaType:415,RangeNotSatisfiable:416,ExpectationFailed:417,ImATeapot:418,MisdirectedRequest:421,UnprocessableEntity:422,UnprocessableContent:422,Locked:423,FailedDependency:424,TooEarly:425,UpgradeRequired:426,PreconditionRequired:428,TooManyRequests:429,RequestHeaderFieldsTooLarge:431,UnavailableForLegalReasons:451,InternalServerError:500,NotImplemented:501,BadGateway:502,ServiceUnavailable:503,GatewayTimeout:504,HttpVersionNotSupported:505,VariantAlsoNegotiates:506,InsufficientStorage:507,LoopDetected:508,NotExtended:510,NetworkAuthenticationRequired:511,WebServerReturnsAnUnknownError:520,WebServerIsDown:521,ConnectionTimedOut:522,OriginIsUnreachable:523,TimeoutOccurred:524,SslHandshakeFailed:525,InvalidSslCertificate:526};Object.entries(ea).forEach(([t,e])=>{ea[e]===void 0&&(ea[e]=t)});function bm(t){const e=new pr(t),n=$p(pr.prototype.request,e);return C.extend(n,pr.prototype,e,{allOwnKeys:!0}),C.extend(n,e,null,{allOwnKeys:!0}),n.create=function(r){return bm(vr(t,r))},n}const At=bm(ls);At.Axios=pr;At.CanceledError=oo;At.CancelToken=My;At.isCancel=fm;At.VERSION=bu;At.toFormData=Ua;At.AxiosError=ge;At.Cancel=At.CanceledError;At.all=function(e){return Promise.all(e)};At.spread=Ey;At.isAxiosError=by;At.mergeConfig=vr;At.AxiosHeaders=Dt;At.formToJSON=t=>cm(C.isHTMLForm(t)?new FormData(t):t);At.getAdapter=Ks.getAdapter;At.HttpStatusCode=ea;At.default=At;const{Axios:wL,AxiosError:RL,CanceledError:CL,isCancel:PL,CancelToken:DL,VERSION:LL,all:UL,Cancel:IL,isAxiosError:OL,spread:NL,toFormData:FL,AxiosHeaders:BL,HttpStatusCode:zL,formToJSON:kL,getAdapter:HL,mergeConfig:VL,create:GL}=At;class Ty{constructor(e=""){this.client=At.create({baseURL:e,timeout:1e4,headers:{"Content-Type":"application/json"}})}async get(e){return(await this.client.get(e)).data}async post(e,n){return(await this.client.post(e,n??{})).data}async put(e,n){return(await this.client.put(e,n??{})).data}async del(e){return(await this.client.delete(e)).data}async getBlob(e){return(await this.client.get(e,{responseType:"blob"})).data}}const Ii=new Ty(""),od=new Map;function Ay(t){const e=t.strings,n=t.classes.map(([r,s,o,a,l,c,u,f])=>({id:r,name:e[s]??"",module:e[o]??"",file:e[a]??"",line:l,doc:e[c]??"",bases:u.map(d=>e[d]??""),methods:f.map(([d,p,g])=>({name:e[d]??"",signature:e[p]??"()",kind:e[g]??"member"}))})),i=t.edges.map(([r,s,o])=>({srcId:r,dstId:s,kind:e[o]??"uses"}));return{classes:n,edges:i}}async function wy(){const[t,e,n,i,r]=await Promise.all([Ii.get("./deck_data/metadata.json"),Ii.get("./deck_data/phases.json"),Ii.get("./deck_data/milestones.json"),Ii.get("./deck_data/uml.bundle.json"),Ii.get("./deck_data/modules.bundle.json")]),s=Ay(i);return{metadata:t,phases:e,milestones:n,classes:s.classes,edges:s.edges,modules:r.modules}}async function Ry(t){const e=od.get(t);if(e)return e;const n=await Ii.get(`./deck_data/cfg/${t}.json`);return od.set(t,n),n}const Cy=new Set(["main","phase","milestones","milestone","uml","module"]);function ad(t){const e=t.replace(/^#\/?/,""),[n,i]=e.split("?"),r=Cy.has(n)?n:"main",s=new URLSearchParams(i??""),o=s.get("cls"),a=s.get("tab");return{page:r,tab:a==="plan"||a==="progress"?a:void 0,p:s.get("p")??void 0,m:s.get("m")??void 0,mod:s.get("mod")??void 0,cls:o!==null&&Number.isFinite(Number(o))?Number(o):void 0,fn:s.get("fn")??void 0}}function Py(t){const e=new URLSearchParams;t.p&&e.set("p",t.p),t.m&&e.set("m",t.m),t.mod&&e.set("mod",t.mod),t.cls!==void 0&&e.set("cls",String(t.cls)),t.fn&&e.set("fn",t.fn),t.tab&&e.set("tab",t.tab);const n=e.toString();return`#/${t.page}${n?`?${n}`:""}`}function Dy(){const t=on(ad(window.location.hash));function e(){t.value=ad(window.location.hash)}function n(i){const r=Py(i);window.location.hash!==r?window.location.hash=r:t.value=i}return wa(()=>{window.addEventListener("hashchange",e),window.location.hash||(window.location.hash="#/main")}),pu(()=>{window.removeEventListener("hashchange",e)}),{nav:t,navigate:n}}/**
 * @license
 * Copyright 2010-2024 Three.js Authors
 * SPDX-License-Identifier: MIT
 */const Tu="170",Ly=0,ld=1,Uy=2,Tm=1,Iy=2,ni=3,Vi=0,en=1,ai=2,Fi=0,$r=1,cd=2,ud=3,fd=4,Oy=5,sr=100,Ny=101,Fy=102,By=103,zy=104,ky=200,Hy=201,Vy=202,Gy=203,uc=204,fc=205,Wy=206,$y=207,Xy=208,qy=209,jy=210,Yy=211,Ky=212,Zy=213,Jy=214,dc=0,hc=1,pc=2,Zr=3,mc=4,gc=5,_c=6,vc=7,Am=0,Qy=1,eS=2,Bi=0,tS=1,nS=2,iS=3,rS=4,sS=5,oS=6,aS=7,wm=300,Jr=301,Qr=302,xc=303,yc=304,Oa=306,Sc=1e3,ur=1001,Mc=1002,wn=1003,lS=1004,So=1005,zn=1006,fl=1007,fr=1008,_i=1009,Rm=1010,Cm=1011,Zs=1012,Au=1013,xr=1014,li=1015,ao=1016,wu=1017,Ru=1018,es=1020,Pm=35902,Dm=1021,Lm=1022,bn=1023,Um=1024,Im=1025,Xr=1026,ts=1027,Om=1028,Cu=1029,Nm=1030,Pu=1031,Du=1033,ta=33776,na=33777,ia=33778,ra=33779,Ec=35840,bc=35841,Tc=35842,Ac=35843,wc=36196,Rc=37492,Cc=37496,Pc=37808,Dc=37809,Lc=37810,Uc=37811,Ic=37812,Oc=37813,Nc=37814,Fc=37815,Bc=37816,zc=37817,kc=37818,Hc=37819,Vc=37820,Gc=37821,sa=36492,Wc=36494,$c=36495,Fm=36283,Xc=36284,qc=36285,jc=36286,cS=3200,uS=3201,fS=0,dS=1,Oi="",hn="srgb",cs="srgb-linear",Na="linear",ct="srgb",wr=7680,dd=519,hS=512,pS=513,mS=514,Bm=515,gS=516,_S=517,vS=518,xS=519,hd=35044,pd="300 es",ci=2e3,va=2001;class us{addEventListener(e,n){this._listeners===void 0&&(this._listeners={});const i=this._listeners;i[e]===void 0&&(i[e]=[]),i[e].indexOf(n)===-1&&i[e].push(n)}hasEventListener(e,n){if(this._listeners===void 0)return!1;const i=this._listeners;return i[e]!==void 0&&i[e].indexOf(n)!==-1}removeEventListener(e,n){if(this._listeners===void 0)return;const r=this._listeners[e];if(r!==void 0){const s=r.indexOf(n);s!==-1&&r.splice(s,1)}}dispatchEvent(e){if(this._listeners===void 0)return;const i=this._listeners[e.type];if(i!==void 0){e.target=this;const r=i.slice(0);for(let s=0,o=r.length;s<o;s++)r[s].call(this,e);e.target=null}}}const Ht=["00","01","02","03","04","05","06","07","08","09","0a","0b","0c","0d","0e","0f","10","11","12","13","14","15","16","17","18","19","1a","1b","1c","1d","1e","1f","20","21","22","23","24","25","26","27","28","29","2a","2b","2c","2d","2e","2f","30","31","32","33","34","35","36","37","38","39","3a","3b","3c","3d","3e","3f","40","41","42","43","44","45","46","47","48","49","4a","4b","4c","4d","4e","4f","50","51","52","53","54","55","56","57","58","59","5a","5b","5c","5d","5e","5f","60","61","62","63","64","65","66","67","68","69","6a","6b","6c","6d","6e","6f","70","71","72","73","74","75","76","77","78","79","7a","7b","7c","7d","7e","7f","80","81","82","83","84","85","86","87","88","89","8a","8b","8c","8d","8e","8f","90","91","92","93","94","95","96","97","98","99","9a","9b","9c","9d","9e","9f","a0","a1","a2","a3","a4","a5","a6","a7","a8","a9","aa","ab","ac","ad","ae","af","b0","b1","b2","b3","b4","b5","b6","b7","b8","b9","ba","bb","bc","bd","be","bf","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","ca","cb","cc","cd","ce","cf","d0","d1","d2","d3","d4","d5","d6","d7","d8","d9","da","db","dc","dd","de","df","e0","e1","e2","e3","e4","e5","e6","e7","e8","e9","ea","eb","ec","ed","ee","ef","f0","f1","f2","f3","f4","f5","f6","f7","f8","f9","fa","fb","fc","fd","fe","ff"],dl=Math.PI/180,Yc=180/Math.PI;function lo(){const t=Math.random()*4294967295|0,e=Math.random()*4294967295|0,n=Math.random()*4294967295|0,i=Math.random()*4294967295|0;return(Ht[t&255]+Ht[t>>8&255]+Ht[t>>16&255]+Ht[t>>24&255]+"-"+Ht[e&255]+Ht[e>>8&255]+"-"+Ht[e>>16&15|64]+Ht[e>>24&255]+"-"+Ht[n&63|128]+Ht[n>>8&255]+"-"+Ht[n>>16&255]+Ht[n>>24&255]+Ht[i&255]+Ht[i>>8&255]+Ht[i>>16&255]+Ht[i>>24&255]).toLowerCase()}function Zt(t,e,n){return Math.max(e,Math.min(n,t))}function yS(t,e){return(t%e+e)%e}function hl(t,e,n){return(1-n)*t+n*e}function Ms(t,e){switch(e.constructor){case Float32Array:return t;case Uint32Array:return t/4294967295;case Uint16Array:return t/65535;case Uint8Array:return t/255;case Int32Array:return Math.max(t/2147483647,-1);case Int16Array:return Math.max(t/32767,-1);case Int8Array:return Math.max(t/127,-1);default:throw new Error("Invalid component type.")}}function Kt(t,e){switch(e.constructor){case Float32Array:return t;case Uint32Array:return Math.round(t*4294967295);case Uint16Array:return Math.round(t*65535);case Uint8Array:return Math.round(t*255);case Int32Array:return Math.round(t*2147483647);case Int16Array:return Math.round(t*32767);case Int8Array:return Math.round(t*127);default:throw new Error("Invalid component type.")}}class pt{constructor(e=0,n=0){pt.prototype.isVector2=!0,this.x=e,this.y=n}get width(){return this.x}set width(e){this.x=e}get height(){return this.y}set height(e){this.y=e}set(e,n){return this.x=e,this.y=n,this}setScalar(e){return this.x=e,this.y=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y)}copy(e){return this.x=e.x,this.y=e.y,this}add(e){return this.x+=e.x,this.y+=e.y,this}addScalar(e){return this.x+=e,this.y+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this}subScalar(e){return this.x-=e,this.y-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this}multiply(e){return this.x*=e.x,this.y*=e.y,this}multiplyScalar(e){return this.x*=e,this.y*=e,this}divide(e){return this.x/=e.x,this.y/=e.y,this}divideScalar(e){return this.multiplyScalar(1/e)}applyMatrix3(e){const n=this.x,i=this.y,r=e.elements;return this.x=r[0]*n+r[3]*i+r[6],this.y=r[1]*n+r[4]*i+r[7],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(e){return this.x*e.x+this.y*e.y}cross(e){return this.x*e.y-this.y*e.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(e){const n=Math.sqrt(this.lengthSq()*e.lengthSq());if(n===0)return Math.PI/2;const i=this.dot(e)/n;return Math.acos(Zt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const n=this.x-e.x,i=this.y-e.y;return n*n+i*i}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this}equals(e){return e.x===this.x&&e.y===this.y}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this}rotateAround(e,n){const i=Math.cos(n),r=Math.sin(n),s=this.x-e.x,o=this.y-e.y;return this.x=s*i-o*r+e.x,this.y=s*r+o*i+e.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}}class Ke{constructor(e,n,i,r,s,o,a,l,c){Ke.prototype.isMatrix3=!0,this.elements=[1,0,0,0,1,0,0,0,1],e!==void 0&&this.set(e,n,i,r,s,o,a,l,c)}set(e,n,i,r,s,o,a,l,c){const u=this.elements;return u[0]=e,u[1]=r,u[2]=a,u[3]=n,u[4]=s,u[5]=l,u[6]=i,u[7]=o,u[8]=c,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(e){const n=this.elements,i=e.elements;return n[0]=i[0],n[1]=i[1],n[2]=i[2],n[3]=i[3],n[4]=i[4],n[5]=i[5],n[6]=i[6],n[7]=i[7],n[8]=i[8],this}extractBasis(e,n,i){return e.setFromMatrix3Column(this,0),n.setFromMatrix3Column(this,1),i.setFromMatrix3Column(this,2),this}setFromMatrix4(e){const n=e.elements;return this.set(n[0],n[4],n[8],n[1],n[5],n[9],n[2],n[6],n[10]),this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,n){const i=e.elements,r=n.elements,s=this.elements,o=i[0],a=i[3],l=i[6],c=i[1],u=i[4],f=i[7],d=i[2],p=i[5],g=i[8],x=r[0],m=r[3],h=r[6],S=r[1],y=r[4],_=r[7],O=r[2],R=r[5],D=r[8];return s[0]=o*x+a*S+l*O,s[3]=o*m+a*y+l*R,s[6]=o*h+a*_+l*D,s[1]=c*x+u*S+f*O,s[4]=c*m+u*y+f*R,s[7]=c*h+u*_+f*D,s[2]=d*x+p*S+g*O,s[5]=d*m+p*y+g*R,s[8]=d*h+p*_+g*D,this}multiplyScalar(e){const n=this.elements;return n[0]*=e,n[3]*=e,n[6]*=e,n[1]*=e,n[4]*=e,n[7]*=e,n[2]*=e,n[5]*=e,n[8]*=e,this}determinant(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8];return n*o*u-n*a*c-i*s*u+i*a*l+r*s*c-r*o*l}invert(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8],f=u*o-a*c,d=a*l-u*s,p=c*s-o*l,g=n*f+i*d+r*p;if(g===0)return this.set(0,0,0,0,0,0,0,0,0);const x=1/g;return e[0]=f*x,e[1]=(r*c-u*i)*x,e[2]=(a*i-r*o)*x,e[3]=d*x,e[4]=(u*n-r*l)*x,e[5]=(r*s-a*n)*x,e[6]=p*x,e[7]=(i*l-c*n)*x,e[8]=(o*n-i*s)*x,this}transpose(){let e;const n=this.elements;return e=n[1],n[1]=n[3],n[3]=e,e=n[2],n[2]=n[6],n[6]=e,e=n[5],n[5]=n[7],n[7]=e,this}getNormalMatrix(e){return this.setFromMatrix4(e).invert().transpose()}transposeIntoArray(e){const n=this.elements;return e[0]=n[0],e[1]=n[3],e[2]=n[6],e[3]=n[1],e[4]=n[4],e[5]=n[7],e[6]=n[2],e[7]=n[5],e[8]=n[8],this}setUvTransform(e,n,i,r,s,o,a){const l=Math.cos(s),c=Math.sin(s);return this.set(i*l,i*c,-i*(l*o+c*a)+o+e,-r*c,r*l,-r*(-c*o+l*a)+a+n,0,0,1),this}scale(e,n){return this.premultiply(pl.makeScale(e,n)),this}rotate(e){return this.premultiply(pl.makeRotation(-e)),this}translate(e,n){return this.premultiply(pl.makeTranslation(e,n)),this}makeTranslation(e,n){return e.isVector2?this.set(1,0,e.x,0,1,e.y,0,0,1):this.set(1,0,e,0,1,n,0,0,1),this}makeRotation(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,-i,0,i,n,0,0,0,1),this}makeScale(e,n){return this.set(e,0,0,0,n,0,0,0,1),this}equals(e){const n=this.elements,i=e.elements;for(let r=0;r<9;r++)if(n[r]!==i[r])return!1;return!0}fromArray(e,n=0){for(let i=0;i<9;i++)this.elements[i]=e[i+n];return this}toArray(e=[],n=0){const i=this.elements;return e[n]=i[0],e[n+1]=i[1],e[n+2]=i[2],e[n+3]=i[3],e[n+4]=i[4],e[n+5]=i[5],e[n+6]=i[6],e[n+7]=i[7],e[n+8]=i[8],e}clone(){return new this.constructor().fromArray(this.elements)}}const pl=new Ke;function zm(t){for(let e=t.length-1;e>=0;--e)if(t[e]>=65535)return!0;return!1}function xa(t){return document.createElementNS("http://www.w3.org/1999/xhtml",t)}function SS(){const t=xa("canvas");return t.style.display="block",t}const md={};function Ds(t){t in md||(md[t]=!0,console.warn(t))}function MS(t,e,n){return new Promise(function(i,r){function s(){switch(t.clientWaitSync(e,t.SYNC_FLUSH_COMMANDS_BIT,0)){case t.WAIT_FAILED:r();break;case t.TIMEOUT_EXPIRED:setTimeout(s,n);break;default:i()}}setTimeout(s,n)})}function ES(t){const e=t.elements;e[2]=.5*e[2]+.5*e[3],e[6]=.5*e[6]+.5*e[7],e[10]=.5*e[10]+.5*e[11],e[14]=.5*e[14]+.5*e[15]}function bS(t){const e=t.elements;e[11]===-1?(e[10]=-e[10]-1,e[14]=-e[14]):(e[10]=-e[10],e[14]=-e[14]+1)}const it={enabled:!0,workingColorSpace:cs,spaces:{},convert:function(t,e,n){return this.enabled===!1||e===n||!e||!n||(this.spaces[e].transfer===ct&&(t.r=hi(t.r),t.g=hi(t.g),t.b=hi(t.b)),this.spaces[e].primaries!==this.spaces[n].primaries&&(t.applyMatrix3(this.spaces[e].toXYZ),t.applyMatrix3(this.spaces[n].fromXYZ)),this.spaces[n].transfer===ct&&(t.r=qr(t.r),t.g=qr(t.g),t.b=qr(t.b))),t},fromWorkingColorSpace:function(t,e){return this.convert(t,this.workingColorSpace,e)},toWorkingColorSpace:function(t,e){return this.convert(t,e,this.workingColorSpace)},getPrimaries:function(t){return this.spaces[t].primaries},getTransfer:function(t){return t===Oi?Na:this.spaces[t].transfer},getLuminanceCoefficients:function(t,e=this.workingColorSpace){return t.fromArray(this.spaces[e].luminanceCoefficients)},define:function(t){Object.assign(this.spaces,t)},_getMatrix:function(t,e,n){return t.copy(this.spaces[e].toXYZ).multiply(this.spaces[n].fromXYZ)},_getDrawingBufferColorSpace:function(t){return this.spaces[t].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(t=this.workingColorSpace){return this.spaces[t].workingColorSpaceConfig.unpackColorSpace}};function hi(t){return t<.04045?t*.0773993808:Math.pow(t*.9478672986+.0521327014,2.4)}function qr(t){return t<.0031308?t*12.92:1.055*Math.pow(t,.41666)-.055}const gd=[.64,.33,.3,.6,.15,.06],_d=[.2126,.7152,.0722],vd=[.3127,.329],xd=new Ke().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),yd=new Ke().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);it.define({[cs]:{primaries:gd,whitePoint:vd,transfer:Na,toXYZ:xd,fromXYZ:yd,luminanceCoefficients:_d,workingColorSpaceConfig:{unpackColorSpace:hn},outputColorSpaceConfig:{drawingBufferColorSpace:hn}},[hn]:{primaries:gd,whitePoint:vd,transfer:ct,toXYZ:xd,fromXYZ:yd,luminanceCoefficients:_d,outputColorSpaceConfig:{drawingBufferColorSpace:hn}}});let Rr;class TS{static getDataURL(e){if(/^data:/i.test(e.src)||typeof HTMLCanvasElement>"u")return e.src;let n;if(e instanceof HTMLCanvasElement)n=e;else{Rr===void 0&&(Rr=xa("canvas")),Rr.width=e.width,Rr.height=e.height;const i=Rr.getContext("2d");e instanceof ImageData?i.putImageData(e,0,0):i.drawImage(e,0,0,e.width,e.height),n=Rr}return n.width>2048||n.height>2048?(console.warn("THREE.ImageUtils.getDataURL: Image converted to jpg for performance reasons",e),n.toDataURL("image/jpeg",.6)):n.toDataURL("image/png")}static sRGBToLinear(e){if(typeof HTMLImageElement<"u"&&e instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&e instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&e instanceof ImageBitmap){const n=xa("canvas");n.width=e.width,n.height=e.height;const i=n.getContext("2d");i.drawImage(e,0,0,e.width,e.height);const r=i.getImageData(0,0,e.width,e.height),s=r.data;for(let o=0;o<s.length;o++)s[o]=hi(s[o]/255)*255;return i.putImageData(r,0,0),n}else if(e.data){const n=e.data.slice(0);for(let i=0;i<n.length;i++)n instanceof Uint8Array||n instanceof Uint8ClampedArray?n[i]=Math.floor(hi(n[i]/255)*255):n[i]=hi(n[i]);return{data:n,width:e.width,height:e.height}}else return console.warn("THREE.ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied."),e}}let AS=0;class km{constructor(e=null){this.isSource=!0,Object.defineProperty(this,"id",{value:AS++}),this.uuid=lo(),this.data=e,this.dataReady=!0,this.version=0}set needsUpdate(e){e===!0&&this.version++}toJSON(e){const n=e===void 0||typeof e=="string";if(!n&&e.images[this.uuid]!==void 0)return e.images[this.uuid];const i={uuid:this.uuid,url:""},r=this.data;if(r!==null){let s;if(Array.isArray(r)){s=[];for(let o=0,a=r.length;o<a;o++)r[o].isDataTexture?s.push(ml(r[o].image)):s.push(ml(r[o]))}else s=ml(r);i.url=s}return n||(e.images[this.uuid]=i),i}}function ml(t){return typeof HTMLImageElement<"u"&&t instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&t instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&t instanceof ImageBitmap?TS.getDataURL(t):t.data?{data:Array.from(t.data),width:t.width,height:t.height,type:t.data.constructor.name}:(console.warn("THREE.Texture: Unable to serialize Texture."),{})}let wS=0;class tn extends us{constructor(e=tn.DEFAULT_IMAGE,n=tn.DEFAULT_MAPPING,i=ur,r=ur,s=zn,o=fr,a=bn,l=_i,c=tn.DEFAULT_ANISOTROPY,u=Oi){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:wS++}),this.uuid=lo(),this.name="",this.source=new km(e),this.mipmaps=[],this.mapping=n,this.channel=0,this.wrapS=i,this.wrapT=r,this.magFilter=s,this.minFilter=o,this.anisotropy=c,this.format=a,this.internalFormat=null,this.type=l,this.offset=new pt(0,0),this.repeat=new pt(1,1),this.center=new pt(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new Ke,this.generateMipmaps=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=u,this.userData={},this.version=0,this.onUpdate=null,this.isRenderTargetTexture=!1,this.pmremVersion=0}get image(){return this.source.data}set image(e=null){this.source.data=e}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}clone(){return new this.constructor().copy(this)}copy(e){return this.name=e.name,this.source=e.source,this.mipmaps=e.mipmaps.slice(0),this.mapping=e.mapping,this.channel=e.channel,this.wrapS=e.wrapS,this.wrapT=e.wrapT,this.magFilter=e.magFilter,this.minFilter=e.minFilter,this.anisotropy=e.anisotropy,this.format=e.format,this.internalFormat=e.internalFormat,this.type=e.type,this.offset.copy(e.offset),this.repeat.copy(e.repeat),this.center.copy(e.center),this.rotation=e.rotation,this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrix.copy(e.matrix),this.generateMipmaps=e.generateMipmaps,this.premultiplyAlpha=e.premultiplyAlpha,this.flipY=e.flipY,this.unpackAlignment=e.unpackAlignment,this.colorSpace=e.colorSpace,this.userData=JSON.parse(JSON.stringify(e.userData)),this.needsUpdate=!0,this}toJSON(e){const n=e===void 0||typeof e=="string";if(!n&&e.textures[this.uuid]!==void 0)return e.textures[this.uuid];const i={metadata:{version:4.6,type:"Texture",generator:"Texture.toJSON"},uuid:this.uuid,name:this.name,image:this.source.toJSON(e).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(i.userData=this.userData),n||(e.textures[this.uuid]=i),i}dispose(){this.dispatchEvent({type:"dispose"})}transformUv(e){if(this.mapping!==wm)return e;if(e.applyMatrix3(this.matrix),e.x<0||e.x>1)switch(this.wrapS){case Sc:e.x=e.x-Math.floor(e.x);break;case ur:e.x=e.x<0?0:1;break;case Mc:Math.abs(Math.floor(e.x)%2)===1?e.x=Math.ceil(e.x)-e.x:e.x=e.x-Math.floor(e.x);break}if(e.y<0||e.y>1)switch(this.wrapT){case Sc:e.y=e.y-Math.floor(e.y);break;case ur:e.y=e.y<0?0:1;break;case Mc:Math.abs(Math.floor(e.y)%2)===1?e.y=Math.ceil(e.y)-e.y:e.y=e.y-Math.floor(e.y);break}return this.flipY&&(e.y=1-e.y),e}set needsUpdate(e){e===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(e){e===!0&&this.pmremVersion++}}tn.DEFAULT_IMAGE=null;tn.DEFAULT_MAPPING=wm;tn.DEFAULT_ANISOTROPY=1;class Tt{constructor(e=0,n=0,i=0,r=1){Tt.prototype.isVector4=!0,this.x=e,this.y=n,this.z=i,this.w=r}get width(){return this.z}set width(e){this.z=e}get height(){return this.w}set height(e){this.w=e}set(e,n,i,r){return this.x=e,this.y=n,this.z=i,this.w=r,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this.w=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setW(e){return this.w=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;case 2:this.z=n;break;case 3:this.w=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this.w=e.w!==void 0?e.w:1,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this.w+=e.w,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this.w+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this.z=e.z+n.z,this.w=e.w+n.w,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this.z+=e.z*n,this.w+=e.w*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this.w-=e.w,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this.w-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this.z=e.z-n.z,this.w=e.w-n.w,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this.w*=e.w,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this.w*=e,this}applyMatrix4(e){const n=this.x,i=this.y,r=this.z,s=this.w,o=e.elements;return this.x=o[0]*n+o[4]*i+o[8]*r+o[12]*s,this.y=o[1]*n+o[5]*i+o[9]*r+o[13]*s,this.z=o[2]*n+o[6]*i+o[10]*r+o[14]*s,this.w=o[3]*n+o[7]*i+o[11]*r+o[15]*s,this}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this.w/=e.w,this}divideScalar(e){return this.multiplyScalar(1/e)}setAxisAngleFromQuaternion(e){this.w=2*Math.acos(e.w);const n=Math.sqrt(1-e.w*e.w);return n<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=e.x/n,this.y=e.y/n,this.z=e.z/n),this}setAxisAngleFromRotationMatrix(e){let n,i,r,s;const l=e.elements,c=l[0],u=l[4],f=l[8],d=l[1],p=l[5],g=l[9],x=l[2],m=l[6],h=l[10];if(Math.abs(u-d)<.01&&Math.abs(f-x)<.01&&Math.abs(g-m)<.01){if(Math.abs(u+d)<.1&&Math.abs(f+x)<.1&&Math.abs(g+m)<.1&&Math.abs(c+p+h-3)<.1)return this.set(1,0,0,0),this;n=Math.PI;const y=(c+1)/2,_=(p+1)/2,O=(h+1)/2,R=(u+d)/4,D=(f+x)/4,I=(g+m)/4;return y>_&&y>O?y<.01?(i=0,r=.707106781,s=.707106781):(i=Math.sqrt(y),r=R/i,s=D/i):_>O?_<.01?(i=.707106781,r=0,s=.707106781):(r=Math.sqrt(_),i=R/r,s=I/r):O<.01?(i=.707106781,r=.707106781,s=0):(s=Math.sqrt(O),i=D/s,r=I/s),this.set(i,r,s,n),this}let S=Math.sqrt((m-g)*(m-g)+(f-x)*(f-x)+(d-u)*(d-u));return Math.abs(S)<.001&&(S=1),this.x=(m-g)/S,this.y=(f-x)/S,this.z=(d-u)/S,this.w=Math.acos((c+p+h-1)/2),this}setFromMatrixPosition(e){const n=e.elements;return this.x=n[12],this.y=n[13],this.z=n[14],this.w=n[15],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this.w=Math.min(this.w,e.w),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this.w=Math.max(this.w,e.w),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this.z=Math.max(e.z,Math.min(n.z,this.z)),this.w=Math.max(e.w,Math.min(n.w,this.w)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this.z=Math.max(e,Math.min(n,this.z)),this.w=Math.max(e,Math.min(n,this.w)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z+this.w*e.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this.z+=(e.z-this.z)*n,this.w+=(e.w-this.w)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this.z=e.z+(n.z-e.z)*i,this.w=e.w+(n.w-e.w)*i,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z&&e.w===this.w}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this.z=e[n+2],this.w=e[n+3],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e[n+2]=this.z,e[n+3]=this.w,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this.z=e.getZ(n),this.w=e.getW(n),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}}class RS extends us{constructor(e=1,n=1,i={}){super(),this.isRenderTarget=!0,this.width=e,this.height=n,this.depth=1,this.scissor=new Tt(0,0,e,n),this.scissorTest=!1,this.viewport=new Tt(0,0,e,n);const r={width:e,height:n,depth:1};i=Object.assign({generateMipmaps:!1,internalFormat:null,minFilter:zn,depthBuffer:!0,stencilBuffer:!1,resolveDepthBuffer:!0,resolveStencilBuffer:!0,depthTexture:null,samples:0,count:1},i);const s=new tn(r,i.mapping,i.wrapS,i.wrapT,i.magFilter,i.minFilter,i.format,i.type,i.anisotropy,i.colorSpace);s.flipY=!1,s.generateMipmaps=i.generateMipmaps,s.internalFormat=i.internalFormat,this.textures=[];const o=i.count;for(let a=0;a<o;a++)this.textures[a]=s.clone(),this.textures[a].isRenderTargetTexture=!0;this.depthBuffer=i.depthBuffer,this.stencilBuffer=i.stencilBuffer,this.resolveDepthBuffer=i.resolveDepthBuffer,this.resolveStencilBuffer=i.resolveStencilBuffer,this.depthTexture=i.depthTexture,this.samples=i.samples}get texture(){return this.textures[0]}set texture(e){this.textures[0]=e}setSize(e,n,i=1){if(this.width!==e||this.height!==n||this.depth!==i){this.width=e,this.height=n,this.depth=i;for(let r=0,s=this.textures.length;r<s;r++)this.textures[r].image.width=e,this.textures[r].image.height=n,this.textures[r].image.depth=i;this.dispose()}this.viewport.set(0,0,e,n),this.scissor.set(0,0,e,n)}clone(){return new this.constructor().copy(this)}copy(e){this.width=e.width,this.height=e.height,this.depth=e.depth,this.scissor.copy(e.scissor),this.scissorTest=e.scissorTest,this.viewport.copy(e.viewport),this.textures.length=0;for(let i=0,r=e.textures.length;i<r;i++)this.textures[i]=e.textures[i].clone(),this.textures[i].isRenderTargetTexture=!0;const n=Object.assign({},e.texture.image);return this.texture.source=new km(n),this.depthBuffer=e.depthBuffer,this.stencilBuffer=e.stencilBuffer,this.resolveDepthBuffer=e.resolveDepthBuffer,this.resolveStencilBuffer=e.resolveStencilBuffer,e.depthTexture!==null&&(this.depthTexture=e.depthTexture.clone()),this.samples=e.samples,this}dispose(){this.dispatchEvent({type:"dispose"})}}class yr extends RS{constructor(e=1,n=1,i={}){super(e,n,i),this.isWebGLRenderTarget=!0}}class Hm extends tn{constructor(e=null,n=1,i=1,r=1){super(null),this.isDataArrayTexture=!0,this.image={data:e,width:n,height:i,depth:r},this.magFilter=wn,this.minFilter=wn,this.wrapR=ur,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1,this.layerUpdates=new Set}addLayerUpdate(e){this.layerUpdates.add(e)}clearLayerUpdates(){this.layerUpdates.clear()}}class CS extends tn{constructor(e=null,n=1,i=1,r=1){super(null),this.isData3DTexture=!0,this.image={data:e,width:n,height:i,depth:r},this.magFilter=wn,this.minFilter=wn,this.wrapR=ur,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}}class co{constructor(e=0,n=0,i=0,r=1){this.isQuaternion=!0,this._x=e,this._y=n,this._z=i,this._w=r}static slerpFlat(e,n,i,r,s,o,a){let l=i[r+0],c=i[r+1],u=i[r+2],f=i[r+3];const d=s[o+0],p=s[o+1],g=s[o+2],x=s[o+3];if(a===0){e[n+0]=l,e[n+1]=c,e[n+2]=u,e[n+3]=f;return}if(a===1){e[n+0]=d,e[n+1]=p,e[n+2]=g,e[n+3]=x;return}if(f!==x||l!==d||c!==p||u!==g){let m=1-a;const h=l*d+c*p+u*g+f*x,S=h>=0?1:-1,y=1-h*h;if(y>Number.EPSILON){const O=Math.sqrt(y),R=Math.atan2(O,h*S);m=Math.sin(m*R)/O,a=Math.sin(a*R)/O}const _=a*S;if(l=l*m+d*_,c=c*m+p*_,u=u*m+g*_,f=f*m+x*_,m===1-a){const O=1/Math.sqrt(l*l+c*c+u*u+f*f);l*=O,c*=O,u*=O,f*=O}}e[n]=l,e[n+1]=c,e[n+2]=u,e[n+3]=f}static multiplyQuaternionsFlat(e,n,i,r,s,o){const a=i[r],l=i[r+1],c=i[r+2],u=i[r+3],f=s[o],d=s[o+1],p=s[o+2],g=s[o+3];return e[n]=a*g+u*f+l*p-c*d,e[n+1]=l*g+u*d+c*f-a*p,e[n+2]=c*g+u*p+a*d-l*f,e[n+3]=u*g-a*f-l*d-c*p,e}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get w(){return this._w}set w(e){this._w=e,this._onChangeCallback()}set(e,n,i,r){return this._x=e,this._y=n,this._z=i,this._w=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(e){return this._x=e.x,this._y=e.y,this._z=e.z,this._w=e.w,this._onChangeCallback(),this}setFromEuler(e,n=!0){const i=e._x,r=e._y,s=e._z,o=e._order,a=Math.cos,l=Math.sin,c=a(i/2),u=a(r/2),f=a(s/2),d=l(i/2),p=l(r/2),g=l(s/2);switch(o){case"XYZ":this._x=d*u*f+c*p*g,this._y=c*p*f-d*u*g,this._z=c*u*g+d*p*f,this._w=c*u*f-d*p*g;break;case"YXZ":this._x=d*u*f+c*p*g,this._y=c*p*f-d*u*g,this._z=c*u*g-d*p*f,this._w=c*u*f+d*p*g;break;case"ZXY":this._x=d*u*f-c*p*g,this._y=c*p*f+d*u*g,this._z=c*u*g+d*p*f,this._w=c*u*f-d*p*g;break;case"ZYX":this._x=d*u*f-c*p*g,this._y=c*p*f+d*u*g,this._z=c*u*g-d*p*f,this._w=c*u*f+d*p*g;break;case"YZX":this._x=d*u*f+c*p*g,this._y=c*p*f+d*u*g,this._z=c*u*g-d*p*f,this._w=c*u*f-d*p*g;break;case"XZY":this._x=d*u*f-c*p*g,this._y=c*p*f-d*u*g,this._z=c*u*g+d*p*f,this._w=c*u*f+d*p*g;break;default:console.warn("THREE.Quaternion: .setFromEuler() encountered an unknown order: "+o)}return n===!0&&this._onChangeCallback(),this}setFromAxisAngle(e,n){const i=n/2,r=Math.sin(i);return this._x=e.x*r,this._y=e.y*r,this._z=e.z*r,this._w=Math.cos(i),this._onChangeCallback(),this}setFromRotationMatrix(e){const n=e.elements,i=n[0],r=n[4],s=n[8],o=n[1],a=n[5],l=n[9],c=n[2],u=n[6],f=n[10],d=i+a+f;if(d>0){const p=.5/Math.sqrt(d+1);this._w=.25/p,this._x=(u-l)*p,this._y=(s-c)*p,this._z=(o-r)*p}else if(i>a&&i>f){const p=2*Math.sqrt(1+i-a-f);this._w=(u-l)/p,this._x=.25*p,this._y=(r+o)/p,this._z=(s+c)/p}else if(a>f){const p=2*Math.sqrt(1+a-i-f);this._w=(s-c)/p,this._x=(r+o)/p,this._y=.25*p,this._z=(l+u)/p}else{const p=2*Math.sqrt(1+f-i-a);this._w=(o-r)/p,this._x=(s+c)/p,this._y=(l+u)/p,this._z=.25*p}return this._onChangeCallback(),this}setFromUnitVectors(e,n){let i=e.dot(n)+1;return i<Number.EPSILON?(i=0,Math.abs(e.x)>Math.abs(e.z)?(this._x=-e.y,this._y=e.x,this._z=0,this._w=i):(this._x=0,this._y=-e.z,this._z=e.y,this._w=i)):(this._x=e.y*n.z-e.z*n.y,this._y=e.z*n.x-e.x*n.z,this._z=e.x*n.y-e.y*n.x,this._w=i),this.normalize()}angleTo(e){return 2*Math.acos(Math.abs(Zt(this.dot(e),-1,1)))}rotateTowards(e,n){const i=this.angleTo(e);if(i===0)return this;const r=Math.min(1,n/i);return this.slerp(e,r),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(e){return this._x*e._x+this._y*e._y+this._z*e._z+this._w*e._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let e=this.length();return e===0?(this._x=0,this._y=0,this._z=0,this._w=1):(e=1/e,this._x=this._x*e,this._y=this._y*e,this._z=this._z*e,this._w=this._w*e),this._onChangeCallback(),this}multiply(e){return this.multiplyQuaternions(this,e)}premultiply(e){return this.multiplyQuaternions(e,this)}multiplyQuaternions(e,n){const i=e._x,r=e._y,s=e._z,o=e._w,a=n._x,l=n._y,c=n._z,u=n._w;return this._x=i*u+o*a+r*c-s*l,this._y=r*u+o*l+s*a-i*c,this._z=s*u+o*c+i*l-r*a,this._w=o*u-i*a-r*l-s*c,this._onChangeCallback(),this}slerp(e,n){if(n===0)return this;if(n===1)return this.copy(e);const i=this._x,r=this._y,s=this._z,o=this._w;let a=o*e._w+i*e._x+r*e._y+s*e._z;if(a<0?(this._w=-e._w,this._x=-e._x,this._y=-e._y,this._z=-e._z,a=-a):this.copy(e),a>=1)return this._w=o,this._x=i,this._y=r,this._z=s,this;const l=1-a*a;if(l<=Number.EPSILON){const p=1-n;return this._w=p*o+n*this._w,this._x=p*i+n*this._x,this._y=p*r+n*this._y,this._z=p*s+n*this._z,this.normalize(),this}const c=Math.sqrt(l),u=Math.atan2(c,a),f=Math.sin((1-n)*u)/c,d=Math.sin(n*u)/c;return this._w=o*f+this._w*d,this._x=i*f+this._x*d,this._y=r*f+this._y*d,this._z=s*f+this._z*d,this._onChangeCallback(),this}slerpQuaternions(e,n,i){return this.copy(e).slerp(n,i)}random(){const e=2*Math.PI*Math.random(),n=2*Math.PI*Math.random(),i=Math.random(),r=Math.sqrt(1-i),s=Math.sqrt(i);return this.set(r*Math.sin(e),r*Math.cos(e),s*Math.sin(n),s*Math.cos(n))}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._w===this._w}fromArray(e,n=0){return this._x=e[n],this._y=e[n+1],this._z=e[n+2],this._w=e[n+3],this._onChangeCallback(),this}toArray(e=[],n=0){return e[n]=this._x,e[n+1]=this._y,e[n+2]=this._z,e[n+3]=this._w,e}fromBufferAttribute(e,n){return this._x=e.getX(n),this._y=e.getY(n),this._z=e.getZ(n),this._w=e.getW(n),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}}class q{constructor(e=0,n=0,i=0){q.prototype.isVector3=!0,this.x=e,this.y=n,this.z=i}set(e,n,i){return i===void 0&&(i=this.z),this.x=e,this.y=n,this.z=i,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;case 2:this.z=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this.z=e.z+n.z,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this.z+=e.z*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this.z=e.z-n.z,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this}multiplyVectors(e,n){return this.x=e.x*n.x,this.y=e.y*n.y,this.z=e.z*n.z,this}applyEuler(e){return this.applyQuaternion(Sd.setFromEuler(e))}applyAxisAngle(e,n){return this.applyQuaternion(Sd.setFromAxisAngle(e,n))}applyMatrix3(e){const n=this.x,i=this.y,r=this.z,s=e.elements;return this.x=s[0]*n+s[3]*i+s[6]*r,this.y=s[1]*n+s[4]*i+s[7]*r,this.z=s[2]*n+s[5]*i+s[8]*r,this}applyNormalMatrix(e){return this.applyMatrix3(e).normalize()}applyMatrix4(e){const n=this.x,i=this.y,r=this.z,s=e.elements,o=1/(s[3]*n+s[7]*i+s[11]*r+s[15]);return this.x=(s[0]*n+s[4]*i+s[8]*r+s[12])*o,this.y=(s[1]*n+s[5]*i+s[9]*r+s[13])*o,this.z=(s[2]*n+s[6]*i+s[10]*r+s[14])*o,this}applyQuaternion(e){const n=this.x,i=this.y,r=this.z,s=e.x,o=e.y,a=e.z,l=e.w,c=2*(o*r-a*i),u=2*(a*n-s*r),f=2*(s*i-o*n);return this.x=n+l*c+o*f-a*u,this.y=i+l*u+a*c-s*f,this.z=r+l*f+s*u-o*c,this}project(e){return this.applyMatrix4(e.matrixWorldInverse).applyMatrix4(e.projectionMatrix)}unproject(e){return this.applyMatrix4(e.projectionMatrixInverse).applyMatrix4(e.matrixWorld)}transformDirection(e){const n=this.x,i=this.y,r=this.z,s=e.elements;return this.x=s[0]*n+s[4]*i+s[8]*r,this.y=s[1]*n+s[5]*i+s[9]*r,this.z=s[2]*n+s[6]*i+s[10]*r,this.normalize()}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this}divideScalar(e){return this.multiplyScalar(1/e)}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this.z=Math.max(e.z,Math.min(n.z,this.z)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this.z=Math.max(e,Math.min(n,this.z)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this.z+=(e.z-this.z)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this.z=e.z+(n.z-e.z)*i,this}cross(e){return this.crossVectors(this,e)}crossVectors(e,n){const i=e.x,r=e.y,s=e.z,o=n.x,a=n.y,l=n.z;return this.x=r*l-s*a,this.y=s*o-i*l,this.z=i*a-r*o,this}projectOnVector(e){const n=e.lengthSq();if(n===0)return this.set(0,0,0);const i=e.dot(this)/n;return this.copy(e).multiplyScalar(i)}projectOnPlane(e){return gl.copy(this).projectOnVector(e),this.sub(gl)}reflect(e){return this.sub(gl.copy(e).multiplyScalar(2*this.dot(e)))}angleTo(e){const n=Math.sqrt(this.lengthSq()*e.lengthSq());if(n===0)return Math.PI/2;const i=this.dot(e)/n;return Math.acos(Zt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const n=this.x-e.x,i=this.y-e.y,r=this.z-e.z;return n*n+i*i+r*r}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)+Math.abs(this.z-e.z)}setFromSpherical(e){return this.setFromSphericalCoords(e.radius,e.phi,e.theta)}setFromSphericalCoords(e,n,i){const r=Math.sin(n)*e;return this.x=r*Math.sin(i),this.y=Math.cos(n)*e,this.z=r*Math.cos(i),this}setFromCylindrical(e){return this.setFromCylindricalCoords(e.radius,e.theta,e.y)}setFromCylindricalCoords(e,n,i){return this.x=e*Math.sin(n),this.y=i,this.z=e*Math.cos(n),this}setFromMatrixPosition(e){const n=e.elements;return this.x=n[12],this.y=n[13],this.z=n[14],this}setFromMatrixScale(e){const n=this.setFromMatrixColumn(e,0).length(),i=this.setFromMatrixColumn(e,1).length(),r=this.setFromMatrixColumn(e,2).length();return this.x=n,this.y=i,this.z=r,this}setFromMatrixColumn(e,n){return this.fromArray(e.elements,n*4)}setFromMatrix3Column(e,n){return this.fromArray(e.elements,n*3)}setFromEuler(e){return this.x=e._x,this.y=e._y,this.z=e._z,this}setFromColor(e){return this.x=e.r,this.y=e.g,this.z=e.b,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this.z=e[n+2],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e[n+2]=this.z,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this.z=e.getZ(n),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){const e=Math.random()*Math.PI*2,n=Math.random()*2-1,i=Math.sqrt(1-n*n);return this.x=i*Math.cos(e),this.y=n,this.z=i*Math.sin(e),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}}const gl=new q,Sd=new co;class uo{constructor(e=new q(1/0,1/0,1/0),n=new q(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=e,this.max=n}set(e,n){return this.min.copy(e),this.max.copy(n),this}setFromArray(e){this.makeEmpty();for(let n=0,i=e.length;n<i;n+=3)this.expandByPoint(xn.fromArray(e,n));return this}setFromBufferAttribute(e){this.makeEmpty();for(let n=0,i=e.count;n<i;n++)this.expandByPoint(xn.fromBufferAttribute(e,n));return this}setFromPoints(e){this.makeEmpty();for(let n=0,i=e.length;n<i;n++)this.expandByPoint(e[n]);return this}setFromCenterAndSize(e,n){const i=xn.copy(n).multiplyScalar(.5);return this.min.copy(e).sub(i),this.max.copy(e).add(i),this}setFromObject(e,n=!1){return this.makeEmpty(),this.expandByObject(e,n)}clone(){return new this.constructor().copy(this)}copy(e){return this.min.copy(e.min),this.max.copy(e.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(e){return this.isEmpty()?e.set(0,0,0):e.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(e){return this.isEmpty()?e.set(0,0,0):e.subVectors(this.max,this.min)}expandByPoint(e){return this.min.min(e),this.max.max(e),this}expandByVector(e){return this.min.sub(e),this.max.add(e),this}expandByScalar(e){return this.min.addScalar(-e),this.max.addScalar(e),this}expandByObject(e,n=!1){e.updateWorldMatrix(!1,!1);const i=e.geometry;if(i!==void 0){const s=i.getAttribute("position");if(n===!0&&s!==void 0&&e.isInstancedMesh!==!0)for(let o=0,a=s.count;o<a;o++)e.isMesh===!0?e.getVertexPosition(o,xn):xn.fromBufferAttribute(s,o),xn.applyMatrix4(e.matrixWorld),this.expandByPoint(xn);else e.boundingBox!==void 0?(e.boundingBox===null&&e.computeBoundingBox(),Mo.copy(e.boundingBox)):(i.boundingBox===null&&i.computeBoundingBox(),Mo.copy(i.boundingBox)),Mo.applyMatrix4(e.matrixWorld),this.union(Mo)}const r=e.children;for(let s=0,o=r.length;s<o;s++)this.expandByObject(r[s],n);return this}containsPoint(e){return e.x>=this.min.x&&e.x<=this.max.x&&e.y>=this.min.y&&e.y<=this.max.y&&e.z>=this.min.z&&e.z<=this.max.z}containsBox(e){return this.min.x<=e.min.x&&e.max.x<=this.max.x&&this.min.y<=e.min.y&&e.max.y<=this.max.y&&this.min.z<=e.min.z&&e.max.z<=this.max.z}getParameter(e,n){return n.set((e.x-this.min.x)/(this.max.x-this.min.x),(e.y-this.min.y)/(this.max.y-this.min.y),(e.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(e){return e.max.x>=this.min.x&&e.min.x<=this.max.x&&e.max.y>=this.min.y&&e.min.y<=this.max.y&&e.max.z>=this.min.z&&e.min.z<=this.max.z}intersectsSphere(e){return this.clampPoint(e.center,xn),xn.distanceToSquared(e.center)<=e.radius*e.radius}intersectsPlane(e){let n,i;return e.normal.x>0?(n=e.normal.x*this.min.x,i=e.normal.x*this.max.x):(n=e.normal.x*this.max.x,i=e.normal.x*this.min.x),e.normal.y>0?(n+=e.normal.y*this.min.y,i+=e.normal.y*this.max.y):(n+=e.normal.y*this.max.y,i+=e.normal.y*this.min.y),e.normal.z>0?(n+=e.normal.z*this.min.z,i+=e.normal.z*this.max.z):(n+=e.normal.z*this.max.z,i+=e.normal.z*this.min.z),n<=-e.constant&&i>=-e.constant}intersectsTriangle(e){if(this.isEmpty())return!1;this.getCenter(Es),Eo.subVectors(this.max,Es),Cr.subVectors(e.a,Es),Pr.subVectors(e.b,Es),Dr.subVectors(e.c,Es),Ti.subVectors(Pr,Cr),Ai.subVectors(Dr,Pr),Yi.subVectors(Cr,Dr);let n=[0,-Ti.z,Ti.y,0,-Ai.z,Ai.y,0,-Yi.z,Yi.y,Ti.z,0,-Ti.x,Ai.z,0,-Ai.x,Yi.z,0,-Yi.x,-Ti.y,Ti.x,0,-Ai.y,Ai.x,0,-Yi.y,Yi.x,0];return!_l(n,Cr,Pr,Dr,Eo)||(n=[1,0,0,0,1,0,0,0,1],!_l(n,Cr,Pr,Dr,Eo))?!1:(bo.crossVectors(Ti,Ai),n=[bo.x,bo.y,bo.z],_l(n,Cr,Pr,Dr,Eo))}clampPoint(e,n){return n.copy(e).clamp(this.min,this.max)}distanceToPoint(e){return this.clampPoint(e,xn).distanceTo(e)}getBoundingSphere(e){return this.isEmpty()?e.makeEmpty():(this.getCenter(e.center),e.radius=this.getSize(xn).length()*.5),e}intersect(e){return this.min.max(e.min),this.max.min(e.max),this.isEmpty()&&this.makeEmpty(),this}union(e){return this.min.min(e.min),this.max.max(e.max),this}applyMatrix4(e){return this.isEmpty()?this:(Zn[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(e),Zn[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(e),Zn[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(e),Zn[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(e),Zn[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(e),Zn[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(e),Zn[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(e),Zn[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(e),this.setFromPoints(Zn),this)}translate(e){return this.min.add(e),this.max.add(e),this}equals(e){return e.min.equals(this.min)&&e.max.equals(this.max)}}const Zn=[new q,new q,new q,new q,new q,new q,new q,new q],xn=new q,Mo=new uo,Cr=new q,Pr=new q,Dr=new q,Ti=new q,Ai=new q,Yi=new q,Es=new q,Eo=new q,bo=new q,Ki=new q;function _l(t,e,n,i,r){for(let s=0,o=t.length-3;s<=o;s+=3){Ki.fromArray(t,s);const a=r.x*Math.abs(Ki.x)+r.y*Math.abs(Ki.y)+r.z*Math.abs(Ki.z),l=e.dot(Ki),c=n.dot(Ki),u=i.dot(Ki);if(Math.max(-Math.max(l,c,u),Math.min(l,c,u))>a)return!1}return!0}const PS=new uo,bs=new q,vl=new q;class Lu{constructor(e=new q,n=-1){this.isSphere=!0,this.center=e,this.radius=n}set(e,n){return this.center.copy(e),this.radius=n,this}setFromPoints(e,n){const i=this.center;n!==void 0?i.copy(n):PS.setFromPoints(e).getCenter(i);let r=0;for(let s=0,o=e.length;s<o;s++)r=Math.max(r,i.distanceToSquared(e[s]));return this.radius=Math.sqrt(r),this}copy(e){return this.center.copy(e.center),this.radius=e.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(e){return e.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(e){return e.distanceTo(this.center)-this.radius}intersectsSphere(e){const n=this.radius+e.radius;return e.center.distanceToSquared(this.center)<=n*n}intersectsBox(e){return e.intersectsSphere(this)}intersectsPlane(e){return Math.abs(e.distanceToPoint(this.center))<=this.radius}clampPoint(e,n){const i=this.center.distanceToSquared(e);return n.copy(e),i>this.radius*this.radius&&(n.sub(this.center).normalize(),n.multiplyScalar(this.radius).add(this.center)),n}getBoundingBox(e){return this.isEmpty()?(e.makeEmpty(),e):(e.set(this.center,this.center),e.expandByScalar(this.radius),e)}applyMatrix4(e){return this.center.applyMatrix4(e),this.radius=this.radius*e.getMaxScaleOnAxis(),this}translate(e){return this.center.add(e),this}expandByPoint(e){if(this.isEmpty())return this.center.copy(e),this.radius=0,this;bs.subVectors(e,this.center);const n=bs.lengthSq();if(n>this.radius*this.radius){const i=Math.sqrt(n),r=(i-this.radius)*.5;this.center.addScaledVector(bs,r/i),this.radius+=r}return this}union(e){return e.isEmpty()?this:this.isEmpty()?(this.copy(e),this):(this.center.equals(e.center)===!0?this.radius=Math.max(this.radius,e.radius):(vl.subVectors(e.center,this.center).setLength(e.radius),this.expandByPoint(bs.copy(e.center).add(vl)),this.expandByPoint(bs.copy(e.center).sub(vl))),this)}equals(e){return e.center.equals(this.center)&&e.radius===this.radius}clone(){return new this.constructor().copy(this)}}const Jn=new q,xl=new q,To=new q,wi=new q,yl=new q,Ao=new q,Sl=new q;class DS{constructor(e=new q,n=new q(0,0,-1)){this.origin=e,this.direction=n}set(e,n){return this.origin.copy(e),this.direction.copy(n),this}copy(e){return this.origin.copy(e.origin),this.direction.copy(e.direction),this}at(e,n){return n.copy(this.origin).addScaledVector(this.direction,e)}lookAt(e){return this.direction.copy(e).sub(this.origin).normalize(),this}recast(e){return this.origin.copy(this.at(e,Jn)),this}closestPointToPoint(e,n){n.subVectors(e,this.origin);const i=n.dot(this.direction);return i<0?n.copy(this.origin):n.copy(this.origin).addScaledVector(this.direction,i)}distanceToPoint(e){return Math.sqrt(this.distanceSqToPoint(e))}distanceSqToPoint(e){const n=Jn.subVectors(e,this.origin).dot(this.direction);return n<0?this.origin.distanceToSquared(e):(Jn.copy(this.origin).addScaledVector(this.direction,n),Jn.distanceToSquared(e))}distanceSqToSegment(e,n,i,r){xl.copy(e).add(n).multiplyScalar(.5),To.copy(n).sub(e).normalize(),wi.copy(this.origin).sub(xl);const s=e.distanceTo(n)*.5,o=-this.direction.dot(To),a=wi.dot(this.direction),l=-wi.dot(To),c=wi.lengthSq(),u=Math.abs(1-o*o);let f,d,p,g;if(u>0)if(f=o*l-a,d=o*a-l,g=s*u,f>=0)if(d>=-g)if(d<=g){const x=1/u;f*=x,d*=x,p=f*(f+o*d+2*a)+d*(o*f+d+2*l)+c}else d=s,f=Math.max(0,-(o*d+a)),p=-f*f+d*(d+2*l)+c;else d=-s,f=Math.max(0,-(o*d+a)),p=-f*f+d*(d+2*l)+c;else d<=-g?(f=Math.max(0,-(-o*s+a)),d=f>0?-s:Math.min(Math.max(-s,-l),s),p=-f*f+d*(d+2*l)+c):d<=g?(f=0,d=Math.min(Math.max(-s,-l),s),p=d*(d+2*l)+c):(f=Math.max(0,-(o*s+a)),d=f>0?s:Math.min(Math.max(-s,-l),s),p=-f*f+d*(d+2*l)+c);else d=o>0?-s:s,f=Math.max(0,-(o*d+a)),p=-f*f+d*(d+2*l)+c;return i&&i.copy(this.origin).addScaledVector(this.direction,f),r&&r.copy(xl).addScaledVector(To,d),p}intersectSphere(e,n){Jn.subVectors(e.center,this.origin);const i=Jn.dot(this.direction),r=Jn.dot(Jn)-i*i,s=e.radius*e.radius;if(r>s)return null;const o=Math.sqrt(s-r),a=i-o,l=i+o;return l<0?null:a<0?this.at(l,n):this.at(a,n)}intersectsSphere(e){return this.distanceSqToPoint(e.center)<=e.radius*e.radius}distanceToPlane(e){const n=e.normal.dot(this.direction);if(n===0)return e.distanceToPoint(this.origin)===0?0:null;const i=-(this.origin.dot(e.normal)+e.constant)/n;return i>=0?i:null}intersectPlane(e,n){const i=this.distanceToPlane(e);return i===null?null:this.at(i,n)}intersectsPlane(e){const n=e.distanceToPoint(this.origin);return n===0||e.normal.dot(this.direction)*n<0}intersectBox(e,n){let i,r,s,o,a,l;const c=1/this.direction.x,u=1/this.direction.y,f=1/this.direction.z,d=this.origin;return c>=0?(i=(e.min.x-d.x)*c,r=(e.max.x-d.x)*c):(i=(e.max.x-d.x)*c,r=(e.min.x-d.x)*c),u>=0?(s=(e.min.y-d.y)*u,o=(e.max.y-d.y)*u):(s=(e.max.y-d.y)*u,o=(e.min.y-d.y)*u),i>o||s>r||((s>i||isNaN(i))&&(i=s),(o<r||isNaN(r))&&(r=o),f>=0?(a=(e.min.z-d.z)*f,l=(e.max.z-d.z)*f):(a=(e.max.z-d.z)*f,l=(e.min.z-d.z)*f),i>l||a>r)||((a>i||i!==i)&&(i=a),(l<r||r!==r)&&(r=l),r<0)?null:this.at(i>=0?i:r,n)}intersectsBox(e){return this.intersectBox(e,Jn)!==null}intersectTriangle(e,n,i,r,s){yl.subVectors(n,e),Ao.subVectors(i,e),Sl.crossVectors(yl,Ao);let o=this.direction.dot(Sl),a;if(o>0){if(r)return null;a=1}else if(o<0)a=-1,o=-o;else return null;wi.subVectors(this.origin,e);const l=a*this.direction.dot(Ao.crossVectors(wi,Ao));if(l<0)return null;const c=a*this.direction.dot(yl.cross(wi));if(c<0||l+c>o)return null;const u=-a*wi.dot(Sl);return u<0?null:this.at(u/o,s)}applyMatrix4(e){return this.origin.applyMatrix4(e),this.direction.transformDirection(e),this}equals(e){return e.origin.equals(this.origin)&&e.direction.equals(this.direction)}clone(){return new this.constructor().copy(this)}}class Pt{constructor(e,n,i,r,s,o,a,l,c,u,f,d,p,g,x,m){Pt.prototype.isMatrix4=!0,this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],e!==void 0&&this.set(e,n,i,r,s,o,a,l,c,u,f,d,p,g,x,m)}set(e,n,i,r,s,o,a,l,c,u,f,d,p,g,x,m){const h=this.elements;return h[0]=e,h[4]=n,h[8]=i,h[12]=r,h[1]=s,h[5]=o,h[9]=a,h[13]=l,h[2]=c,h[6]=u,h[10]=f,h[14]=d,h[3]=p,h[7]=g,h[11]=x,h[15]=m,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new Pt().fromArray(this.elements)}copy(e){const n=this.elements,i=e.elements;return n[0]=i[0],n[1]=i[1],n[2]=i[2],n[3]=i[3],n[4]=i[4],n[5]=i[5],n[6]=i[6],n[7]=i[7],n[8]=i[8],n[9]=i[9],n[10]=i[10],n[11]=i[11],n[12]=i[12],n[13]=i[13],n[14]=i[14],n[15]=i[15],this}copyPosition(e){const n=this.elements,i=e.elements;return n[12]=i[12],n[13]=i[13],n[14]=i[14],this}setFromMatrix3(e){const n=e.elements;return this.set(n[0],n[3],n[6],0,n[1],n[4],n[7],0,n[2],n[5],n[8],0,0,0,0,1),this}extractBasis(e,n,i){return e.setFromMatrixColumn(this,0),n.setFromMatrixColumn(this,1),i.setFromMatrixColumn(this,2),this}makeBasis(e,n,i){return this.set(e.x,n.x,i.x,0,e.y,n.y,i.y,0,e.z,n.z,i.z,0,0,0,0,1),this}extractRotation(e){const n=this.elements,i=e.elements,r=1/Lr.setFromMatrixColumn(e,0).length(),s=1/Lr.setFromMatrixColumn(e,1).length(),o=1/Lr.setFromMatrixColumn(e,2).length();return n[0]=i[0]*r,n[1]=i[1]*r,n[2]=i[2]*r,n[3]=0,n[4]=i[4]*s,n[5]=i[5]*s,n[6]=i[6]*s,n[7]=0,n[8]=i[8]*o,n[9]=i[9]*o,n[10]=i[10]*o,n[11]=0,n[12]=0,n[13]=0,n[14]=0,n[15]=1,this}makeRotationFromEuler(e){const n=this.elements,i=e.x,r=e.y,s=e.z,o=Math.cos(i),a=Math.sin(i),l=Math.cos(r),c=Math.sin(r),u=Math.cos(s),f=Math.sin(s);if(e.order==="XYZ"){const d=o*u,p=o*f,g=a*u,x=a*f;n[0]=l*u,n[4]=-l*f,n[8]=c,n[1]=p+g*c,n[5]=d-x*c,n[9]=-a*l,n[2]=x-d*c,n[6]=g+p*c,n[10]=o*l}else if(e.order==="YXZ"){const d=l*u,p=l*f,g=c*u,x=c*f;n[0]=d+x*a,n[4]=g*a-p,n[8]=o*c,n[1]=o*f,n[5]=o*u,n[9]=-a,n[2]=p*a-g,n[6]=x+d*a,n[10]=o*l}else if(e.order==="ZXY"){const d=l*u,p=l*f,g=c*u,x=c*f;n[0]=d-x*a,n[4]=-o*f,n[8]=g+p*a,n[1]=p+g*a,n[5]=o*u,n[9]=x-d*a,n[2]=-o*c,n[6]=a,n[10]=o*l}else if(e.order==="ZYX"){const d=o*u,p=o*f,g=a*u,x=a*f;n[0]=l*u,n[4]=g*c-p,n[8]=d*c+x,n[1]=l*f,n[5]=x*c+d,n[9]=p*c-g,n[2]=-c,n[6]=a*l,n[10]=o*l}else if(e.order==="YZX"){const d=o*l,p=o*c,g=a*l,x=a*c;n[0]=l*u,n[4]=x-d*f,n[8]=g*f+p,n[1]=f,n[5]=o*u,n[9]=-a*u,n[2]=-c*u,n[6]=p*f+g,n[10]=d-x*f}else if(e.order==="XZY"){const d=o*l,p=o*c,g=a*l,x=a*c;n[0]=l*u,n[4]=-f,n[8]=c*u,n[1]=d*f+x,n[5]=o*u,n[9]=p*f-g,n[2]=g*f-p,n[6]=a*u,n[10]=x*f+d}return n[3]=0,n[7]=0,n[11]=0,n[12]=0,n[13]=0,n[14]=0,n[15]=1,this}makeRotationFromQuaternion(e){return this.compose(LS,e,US)}lookAt(e,n,i){const r=this.elements;return rn.subVectors(e,n),rn.lengthSq()===0&&(rn.z=1),rn.normalize(),Ri.crossVectors(i,rn),Ri.lengthSq()===0&&(Math.abs(i.z)===1?rn.x+=1e-4:rn.z+=1e-4,rn.normalize(),Ri.crossVectors(i,rn)),Ri.normalize(),wo.crossVectors(rn,Ri),r[0]=Ri.x,r[4]=wo.x,r[8]=rn.x,r[1]=Ri.y,r[5]=wo.y,r[9]=rn.y,r[2]=Ri.z,r[6]=wo.z,r[10]=rn.z,this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,n){const i=e.elements,r=n.elements,s=this.elements,o=i[0],a=i[4],l=i[8],c=i[12],u=i[1],f=i[5],d=i[9],p=i[13],g=i[2],x=i[6],m=i[10],h=i[14],S=i[3],y=i[7],_=i[11],O=i[15],R=r[0],D=r[4],I=r[8],T=r[12],b=r[1],L=r[5],Q=r[9],$=r[13],ae=r[2],le=r[6],J=r[10],te=r[14],G=r[3],_e=r[7],Se=r[11],De=r[15];return s[0]=o*R+a*b+l*ae+c*G,s[4]=o*D+a*L+l*le+c*_e,s[8]=o*I+a*Q+l*J+c*Se,s[12]=o*T+a*$+l*te+c*De,s[1]=u*R+f*b+d*ae+p*G,s[5]=u*D+f*L+d*le+p*_e,s[9]=u*I+f*Q+d*J+p*Se,s[13]=u*T+f*$+d*te+p*De,s[2]=g*R+x*b+m*ae+h*G,s[6]=g*D+x*L+m*le+h*_e,s[10]=g*I+x*Q+m*J+h*Se,s[14]=g*T+x*$+m*te+h*De,s[3]=S*R+y*b+_*ae+O*G,s[7]=S*D+y*L+_*le+O*_e,s[11]=S*I+y*Q+_*J+O*Se,s[15]=S*T+y*$+_*te+O*De,this}multiplyScalar(e){const n=this.elements;return n[0]*=e,n[4]*=e,n[8]*=e,n[12]*=e,n[1]*=e,n[5]*=e,n[9]*=e,n[13]*=e,n[2]*=e,n[6]*=e,n[10]*=e,n[14]*=e,n[3]*=e,n[7]*=e,n[11]*=e,n[15]*=e,this}determinant(){const e=this.elements,n=e[0],i=e[4],r=e[8],s=e[12],o=e[1],a=e[5],l=e[9],c=e[13],u=e[2],f=e[6],d=e[10],p=e[14],g=e[3],x=e[7],m=e[11],h=e[15];return g*(+s*l*f-r*c*f-s*a*d+i*c*d+r*a*p-i*l*p)+x*(+n*l*p-n*c*d+s*o*d-r*o*p+r*c*u-s*l*u)+m*(+n*c*f-n*a*p-s*o*f+i*o*p+s*a*u-i*c*u)+h*(-r*a*u-n*l*f+n*a*d+r*o*f-i*o*d+i*l*u)}transpose(){const e=this.elements;let n;return n=e[1],e[1]=e[4],e[4]=n,n=e[2],e[2]=e[8],e[8]=n,n=e[6],e[6]=e[9],e[9]=n,n=e[3],e[3]=e[12],e[12]=n,n=e[7],e[7]=e[13],e[13]=n,n=e[11],e[11]=e[14],e[14]=n,this}setPosition(e,n,i){const r=this.elements;return e.isVector3?(r[12]=e.x,r[13]=e.y,r[14]=e.z):(r[12]=e,r[13]=n,r[14]=i),this}invert(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8],f=e[9],d=e[10],p=e[11],g=e[12],x=e[13],m=e[14],h=e[15],S=f*m*c-x*d*c+x*l*p-a*m*p-f*l*h+a*d*h,y=g*d*c-u*m*c-g*l*p+o*m*p+u*l*h-o*d*h,_=u*x*c-g*f*c+g*a*p-o*x*p-u*a*h+o*f*h,O=g*f*l-u*x*l-g*a*d+o*x*d+u*a*m-o*f*m,R=n*S+i*y+r*_+s*O;if(R===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);const D=1/R;return e[0]=S*D,e[1]=(x*d*s-f*m*s-x*r*p+i*m*p+f*r*h-i*d*h)*D,e[2]=(a*m*s-x*l*s+x*r*c-i*m*c-a*r*h+i*l*h)*D,e[3]=(f*l*s-a*d*s-f*r*c+i*d*c+a*r*p-i*l*p)*D,e[4]=y*D,e[5]=(u*m*s-g*d*s+g*r*p-n*m*p-u*r*h+n*d*h)*D,e[6]=(g*l*s-o*m*s-g*r*c+n*m*c+o*r*h-n*l*h)*D,e[7]=(o*d*s-u*l*s+u*r*c-n*d*c-o*r*p+n*l*p)*D,e[8]=_*D,e[9]=(g*f*s-u*x*s-g*i*p+n*x*p+u*i*h-n*f*h)*D,e[10]=(o*x*s-g*a*s+g*i*c-n*x*c-o*i*h+n*a*h)*D,e[11]=(u*a*s-o*f*s-u*i*c+n*f*c+o*i*p-n*a*p)*D,e[12]=O*D,e[13]=(u*x*r-g*f*r+g*i*d-n*x*d-u*i*m+n*f*m)*D,e[14]=(g*a*r-o*x*r-g*i*l+n*x*l+o*i*m-n*a*m)*D,e[15]=(o*f*r-u*a*r+u*i*l-n*f*l-o*i*d+n*a*d)*D,this}scale(e){const n=this.elements,i=e.x,r=e.y,s=e.z;return n[0]*=i,n[4]*=r,n[8]*=s,n[1]*=i,n[5]*=r,n[9]*=s,n[2]*=i,n[6]*=r,n[10]*=s,n[3]*=i,n[7]*=r,n[11]*=s,this}getMaxScaleOnAxis(){const e=this.elements,n=e[0]*e[0]+e[1]*e[1]+e[2]*e[2],i=e[4]*e[4]+e[5]*e[5]+e[6]*e[6],r=e[8]*e[8]+e[9]*e[9]+e[10]*e[10];return Math.sqrt(Math.max(n,i,r))}makeTranslation(e,n,i){return e.isVector3?this.set(1,0,0,e.x,0,1,0,e.y,0,0,1,e.z,0,0,0,1):this.set(1,0,0,e,0,1,0,n,0,0,1,i,0,0,0,1),this}makeRotationX(e){const n=Math.cos(e),i=Math.sin(e);return this.set(1,0,0,0,0,n,-i,0,0,i,n,0,0,0,0,1),this}makeRotationY(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,0,i,0,0,1,0,0,-i,0,n,0,0,0,0,1),this}makeRotationZ(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,-i,0,0,i,n,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(e,n){const i=Math.cos(n),r=Math.sin(n),s=1-i,o=e.x,a=e.y,l=e.z,c=s*o,u=s*a;return this.set(c*o+i,c*a-r*l,c*l+r*a,0,c*a+r*l,u*a+i,u*l-r*o,0,c*l-r*a,u*l+r*o,s*l*l+i,0,0,0,0,1),this}makeScale(e,n,i){return this.set(e,0,0,0,0,n,0,0,0,0,i,0,0,0,0,1),this}makeShear(e,n,i,r,s,o){return this.set(1,i,s,0,e,1,o,0,n,r,1,0,0,0,0,1),this}compose(e,n,i){const r=this.elements,s=n._x,o=n._y,a=n._z,l=n._w,c=s+s,u=o+o,f=a+a,d=s*c,p=s*u,g=s*f,x=o*u,m=o*f,h=a*f,S=l*c,y=l*u,_=l*f,O=i.x,R=i.y,D=i.z;return r[0]=(1-(x+h))*O,r[1]=(p+_)*O,r[2]=(g-y)*O,r[3]=0,r[4]=(p-_)*R,r[5]=(1-(d+h))*R,r[6]=(m+S)*R,r[7]=0,r[8]=(g+y)*D,r[9]=(m-S)*D,r[10]=(1-(d+x))*D,r[11]=0,r[12]=e.x,r[13]=e.y,r[14]=e.z,r[15]=1,this}decompose(e,n,i){const r=this.elements;let s=Lr.set(r[0],r[1],r[2]).length();const o=Lr.set(r[4],r[5],r[6]).length(),a=Lr.set(r[8],r[9],r[10]).length();this.determinant()<0&&(s=-s),e.x=r[12],e.y=r[13],e.z=r[14],yn.copy(this);const c=1/s,u=1/o,f=1/a;return yn.elements[0]*=c,yn.elements[1]*=c,yn.elements[2]*=c,yn.elements[4]*=u,yn.elements[5]*=u,yn.elements[6]*=u,yn.elements[8]*=f,yn.elements[9]*=f,yn.elements[10]*=f,n.setFromRotationMatrix(yn),i.x=s,i.y=o,i.z=a,this}makePerspective(e,n,i,r,s,o,a=ci){const l=this.elements,c=2*s/(n-e),u=2*s/(i-r),f=(n+e)/(n-e),d=(i+r)/(i-r);let p,g;if(a===ci)p=-(o+s)/(o-s),g=-2*o*s/(o-s);else if(a===va)p=-o/(o-s),g=-o*s/(o-s);else throw new Error("THREE.Matrix4.makePerspective(): Invalid coordinate system: "+a);return l[0]=c,l[4]=0,l[8]=f,l[12]=0,l[1]=0,l[5]=u,l[9]=d,l[13]=0,l[2]=0,l[6]=0,l[10]=p,l[14]=g,l[3]=0,l[7]=0,l[11]=-1,l[15]=0,this}makeOrthographic(e,n,i,r,s,o,a=ci){const l=this.elements,c=1/(n-e),u=1/(i-r),f=1/(o-s),d=(n+e)*c,p=(i+r)*u;let g,x;if(a===ci)g=(o+s)*f,x=-2*f;else if(a===va)g=s*f,x=-1*f;else throw new Error("THREE.Matrix4.makeOrthographic(): Invalid coordinate system: "+a);return l[0]=2*c,l[4]=0,l[8]=0,l[12]=-d,l[1]=0,l[5]=2*u,l[9]=0,l[13]=-p,l[2]=0,l[6]=0,l[10]=x,l[14]=-g,l[3]=0,l[7]=0,l[11]=0,l[15]=1,this}equals(e){const n=this.elements,i=e.elements;for(let r=0;r<16;r++)if(n[r]!==i[r])return!1;return!0}fromArray(e,n=0){for(let i=0;i<16;i++)this.elements[i]=e[i+n];return this}toArray(e=[],n=0){const i=this.elements;return e[n]=i[0],e[n+1]=i[1],e[n+2]=i[2],e[n+3]=i[3],e[n+4]=i[4],e[n+5]=i[5],e[n+6]=i[6],e[n+7]=i[7],e[n+8]=i[8],e[n+9]=i[9],e[n+10]=i[10],e[n+11]=i[11],e[n+12]=i[12],e[n+13]=i[13],e[n+14]=i[14],e[n+15]=i[15],e}}const Lr=new q,yn=new Pt,LS=new q(0,0,0),US=new q(1,1,1),Ri=new q,wo=new q,rn=new q,Md=new Pt,Ed=new co;class vi{constructor(e=0,n=0,i=0,r=vi.DEFAULT_ORDER){this.isEuler=!0,this._x=e,this._y=n,this._z=i,this._order=r}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get order(){return this._order}set order(e){this._order=e,this._onChangeCallback()}set(e,n,i,r=this._order){return this._x=e,this._y=n,this._z=i,this._order=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(e){return this._x=e._x,this._y=e._y,this._z=e._z,this._order=e._order,this._onChangeCallback(),this}setFromRotationMatrix(e,n=this._order,i=!0){const r=e.elements,s=r[0],o=r[4],a=r[8],l=r[1],c=r[5],u=r[9],f=r[2],d=r[6],p=r[10];switch(n){case"XYZ":this._y=Math.asin(Zt(a,-1,1)),Math.abs(a)<.9999999?(this._x=Math.atan2(-u,p),this._z=Math.atan2(-o,s)):(this._x=Math.atan2(d,c),this._z=0);break;case"YXZ":this._x=Math.asin(-Zt(u,-1,1)),Math.abs(u)<.9999999?(this._y=Math.atan2(a,p),this._z=Math.atan2(l,c)):(this._y=Math.atan2(-f,s),this._z=0);break;case"ZXY":this._x=Math.asin(Zt(d,-1,1)),Math.abs(d)<.9999999?(this._y=Math.atan2(-f,p),this._z=Math.atan2(-o,c)):(this._y=0,this._z=Math.atan2(l,s));break;case"ZYX":this._y=Math.asin(-Zt(f,-1,1)),Math.abs(f)<.9999999?(this._x=Math.atan2(d,p),this._z=Math.atan2(l,s)):(this._x=0,this._z=Math.atan2(-o,c));break;case"YZX":this._z=Math.asin(Zt(l,-1,1)),Math.abs(l)<.9999999?(this._x=Math.atan2(-u,c),this._y=Math.atan2(-f,s)):(this._x=0,this._y=Math.atan2(a,p));break;case"XZY":this._z=Math.asin(-Zt(o,-1,1)),Math.abs(o)<.9999999?(this._x=Math.atan2(d,c),this._y=Math.atan2(a,s)):(this._x=Math.atan2(-u,p),this._y=0);break;default:console.warn("THREE.Euler: .setFromRotationMatrix() encountered an unknown order: "+n)}return this._order=n,i===!0&&this._onChangeCallback(),this}setFromQuaternion(e,n,i){return Md.makeRotationFromQuaternion(e),this.setFromRotationMatrix(Md,n,i)}setFromVector3(e,n=this._order){return this.set(e.x,e.y,e.z,n)}reorder(e){return Ed.setFromEuler(this),this.setFromQuaternion(Ed,e)}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._order===this._order}fromArray(e){return this._x=e[0],this._y=e[1],this._z=e[2],e[3]!==void 0&&(this._order=e[3]),this._onChangeCallback(),this}toArray(e=[],n=0){return e[n]=this._x,e[n+1]=this._y,e[n+2]=this._z,e[n+3]=this._order,e}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}}vi.DEFAULT_ORDER="XYZ";class Vm{constructor(){this.mask=1}set(e){this.mask=(1<<e|0)>>>0}enable(e){this.mask|=1<<e|0}enableAll(){this.mask=-1}toggle(e){this.mask^=1<<e|0}disable(e){this.mask&=~(1<<e|0)}disableAll(){this.mask=0}test(e){return(this.mask&e.mask)!==0}isEnabled(e){return(this.mask&(1<<e|0))!==0}}let IS=0;const bd=new q,Ur=new co,Qn=new Pt,Ro=new q,Ts=new q,OS=new q,NS=new co,Td=new q(1,0,0),Ad=new q(0,1,0),wd=new q(0,0,1),Rd={type:"added"},FS={type:"removed"},Ir={type:"childadded",child:null},Ml={type:"childremoved",child:null};class cn extends us{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:IS++}),this.uuid=lo(),this.name="",this.type="Object3D",this.parent=null,this.children=[],this.up=cn.DEFAULT_UP.clone();const e=new q,n=new vi,i=new co,r=new q(1,1,1);function s(){i.setFromEuler(n,!1)}function o(){n.setFromQuaternion(i,void 0,!1)}n._onChange(s),i._onChange(o),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:e},rotation:{configurable:!0,enumerable:!0,value:n},quaternion:{configurable:!0,enumerable:!0,value:i},scale:{configurable:!0,enumerable:!0,value:r},modelViewMatrix:{value:new Pt},normalMatrix:{value:new Ke}}),this.matrix=new Pt,this.matrixWorld=new Pt,this.matrixAutoUpdate=cn.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=cn.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new Vm,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.userData={}}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(e){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(e),this.matrix.decompose(this.position,this.quaternion,this.scale)}applyQuaternion(e){return this.quaternion.premultiply(e),this}setRotationFromAxisAngle(e,n){this.quaternion.setFromAxisAngle(e,n)}setRotationFromEuler(e){this.quaternion.setFromEuler(e,!0)}setRotationFromMatrix(e){this.quaternion.setFromRotationMatrix(e)}setRotationFromQuaternion(e){this.quaternion.copy(e)}rotateOnAxis(e,n){return Ur.setFromAxisAngle(e,n),this.quaternion.multiply(Ur),this}rotateOnWorldAxis(e,n){return Ur.setFromAxisAngle(e,n),this.quaternion.premultiply(Ur),this}rotateX(e){return this.rotateOnAxis(Td,e)}rotateY(e){return this.rotateOnAxis(Ad,e)}rotateZ(e){return this.rotateOnAxis(wd,e)}translateOnAxis(e,n){return bd.copy(e).applyQuaternion(this.quaternion),this.position.add(bd.multiplyScalar(n)),this}translateX(e){return this.translateOnAxis(Td,e)}translateY(e){return this.translateOnAxis(Ad,e)}translateZ(e){return this.translateOnAxis(wd,e)}localToWorld(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(this.matrixWorld)}worldToLocal(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(Qn.copy(this.matrixWorld).invert())}lookAt(e,n,i){e.isVector3?Ro.copy(e):Ro.set(e,n,i);const r=this.parent;this.updateWorldMatrix(!0,!1),Ts.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?Qn.lookAt(Ts,Ro,this.up):Qn.lookAt(Ro,Ts,this.up),this.quaternion.setFromRotationMatrix(Qn),r&&(Qn.extractRotation(r.matrixWorld),Ur.setFromRotationMatrix(Qn),this.quaternion.premultiply(Ur.invert()))}add(e){if(arguments.length>1){for(let n=0;n<arguments.length;n++)this.add(arguments[n]);return this}return e===this?(console.error("THREE.Object3D.add: object can't be added as a child of itself.",e),this):(e&&e.isObject3D?(e.removeFromParent(),e.parent=this,this.children.push(e),e.dispatchEvent(Rd),Ir.child=e,this.dispatchEvent(Ir),Ir.child=null):console.error("THREE.Object3D.add: object not an instance of THREE.Object3D.",e),this)}remove(e){if(arguments.length>1){for(let i=0;i<arguments.length;i++)this.remove(arguments[i]);return this}const n=this.children.indexOf(e);return n!==-1&&(e.parent=null,this.children.splice(n,1),e.dispatchEvent(FS),Ml.child=e,this.dispatchEvent(Ml),Ml.child=null),this}removeFromParent(){const e=this.parent;return e!==null&&e.remove(this),this}clear(){return this.remove(...this.children)}attach(e){return this.updateWorldMatrix(!0,!1),Qn.copy(this.matrixWorld).invert(),e.parent!==null&&(e.parent.updateWorldMatrix(!0,!1),Qn.multiply(e.parent.matrixWorld)),e.applyMatrix4(Qn),e.removeFromParent(),e.parent=this,this.children.push(e),e.updateWorldMatrix(!1,!0),e.dispatchEvent(Rd),Ir.child=e,this.dispatchEvent(Ir),Ir.child=null,this}getObjectById(e){return this.getObjectByProperty("id",e)}getObjectByName(e){return this.getObjectByProperty("name",e)}getObjectByProperty(e,n){if(this[e]===n)return this;for(let i=0,r=this.children.length;i<r;i++){const o=this.children[i].getObjectByProperty(e,n);if(o!==void 0)return o}}getObjectsByProperty(e,n,i=[]){this[e]===n&&i.push(this);const r=this.children;for(let s=0,o=r.length;s<o;s++)r[s].getObjectsByProperty(e,n,i);return i}getWorldPosition(e){return this.updateWorldMatrix(!0,!1),e.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Ts,e,OS),e}getWorldScale(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Ts,NS,e),e}getWorldDirection(e){this.updateWorldMatrix(!0,!1);const n=this.matrixWorld.elements;return e.set(n[8],n[9],n[10]).normalize()}raycast(){}traverse(e){e(this);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].traverse(e)}traverseVisible(e){if(this.visible===!1)return;e(this);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].traverseVisible(e)}traverseAncestors(e){const n=this.parent;n!==null&&(e(n),n.traverseAncestors(e))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale),this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(e){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||e)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,e=!0);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].updateMatrixWorld(e)}updateWorldMatrix(e,n){const i=this.parent;if(e===!0&&i!==null&&i.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),n===!0){const r=this.children;for(let s=0,o=r.length;s<o;s++)r[s].updateWorldMatrix(!1,!0)}}toJSON(e){const n=e===void 0||typeof e=="string",i={};n&&(e={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},i.metadata={version:4.6,type:"Object",generator:"Object3D.toJSON"});const r={};r.uuid=this.uuid,r.type=this.type,this.name!==""&&(r.name=this.name),this.castShadow===!0&&(r.castShadow=!0),this.receiveShadow===!0&&(r.receiveShadow=!0),this.visible===!1&&(r.visible=!1),this.frustumCulled===!1&&(r.frustumCulled=!1),this.renderOrder!==0&&(r.renderOrder=this.renderOrder),Object.keys(this.userData).length>0&&(r.userData=this.userData),r.layers=this.layers.mask,r.matrix=this.matrix.toArray(),r.up=this.up.toArray(),this.matrixAutoUpdate===!1&&(r.matrixAutoUpdate=!1),this.isInstancedMesh&&(r.type="InstancedMesh",r.count=this.count,r.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(r.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(r.type="BatchedMesh",r.perObjectFrustumCulled=this.perObjectFrustumCulled,r.sortObjects=this.sortObjects,r.drawRanges=this._drawRanges,r.reservedRanges=this._reservedRanges,r.visibility=this._visibility,r.active=this._active,r.bounds=this._bounds.map(a=>({boxInitialized:a.boxInitialized,boxMin:a.box.min.toArray(),boxMax:a.box.max.toArray(),sphereInitialized:a.sphereInitialized,sphereRadius:a.sphere.radius,sphereCenter:a.sphere.center.toArray()})),r.maxInstanceCount=this._maxInstanceCount,r.maxVertexCount=this._maxVertexCount,r.maxIndexCount=this._maxIndexCount,r.geometryInitialized=this._geometryInitialized,r.geometryCount=this._geometryCount,r.matricesTexture=this._matricesTexture.toJSON(e),this._colorsTexture!==null&&(r.colorsTexture=this._colorsTexture.toJSON(e)),this.boundingSphere!==null&&(r.boundingSphere={center:r.boundingSphere.center.toArray(),radius:r.boundingSphere.radius}),this.boundingBox!==null&&(r.boundingBox={min:r.boundingBox.min.toArray(),max:r.boundingBox.max.toArray()}));function s(a,l){return a[l.uuid]===void 0&&(a[l.uuid]=l.toJSON(e)),l.uuid}if(this.isScene)this.background&&(this.background.isColor?r.background=this.background.toJSON():this.background.isTexture&&(r.background=this.background.toJSON(e).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(r.environment=this.environment.toJSON(e).uuid);else if(this.isMesh||this.isLine||this.isPoints){r.geometry=s(e.geometries,this.geometry);const a=this.geometry.parameters;if(a!==void 0&&a.shapes!==void 0){const l=a.shapes;if(Array.isArray(l))for(let c=0,u=l.length;c<u;c++){const f=l[c];s(e.shapes,f)}else s(e.shapes,l)}}if(this.isSkinnedMesh&&(r.bindMode=this.bindMode,r.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(s(e.skeletons,this.skeleton),r.skeleton=this.skeleton.uuid)),this.material!==void 0)if(Array.isArray(this.material)){const a=[];for(let l=0,c=this.material.length;l<c;l++)a.push(s(e.materials,this.material[l]));r.material=a}else r.material=s(e.materials,this.material);if(this.children.length>0){r.children=[];for(let a=0;a<this.children.length;a++)r.children.push(this.children[a].toJSON(e).object)}if(this.animations.length>0){r.animations=[];for(let a=0;a<this.animations.length;a++){const l=this.animations[a];r.animations.push(s(e.animations,l))}}if(n){const a=o(e.geometries),l=o(e.materials),c=o(e.textures),u=o(e.images),f=o(e.shapes),d=o(e.skeletons),p=o(e.animations),g=o(e.nodes);a.length>0&&(i.geometries=a),l.length>0&&(i.materials=l),c.length>0&&(i.textures=c),u.length>0&&(i.images=u),f.length>0&&(i.shapes=f),d.length>0&&(i.skeletons=d),p.length>0&&(i.animations=p),g.length>0&&(i.nodes=g)}return i.object=r,i;function o(a){const l=[];for(const c in a){const u=a[c];delete u.metadata,l.push(u)}return l}}clone(e){return new this.constructor().copy(this,e)}copy(e,n=!0){if(this.name=e.name,this.up.copy(e.up),this.position.copy(e.position),this.rotation.order=e.rotation.order,this.quaternion.copy(e.quaternion),this.scale.copy(e.scale),this.matrix.copy(e.matrix),this.matrixWorld.copy(e.matrixWorld),this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrixWorldAutoUpdate=e.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=e.matrixWorldNeedsUpdate,this.layers.mask=e.layers.mask,this.visible=e.visible,this.castShadow=e.castShadow,this.receiveShadow=e.receiveShadow,this.frustumCulled=e.frustumCulled,this.renderOrder=e.renderOrder,this.animations=e.animations.slice(),this.userData=JSON.parse(JSON.stringify(e.userData)),n===!0)for(let i=0;i<e.children.length;i++){const r=e.children[i];this.add(r.clone())}return this}}cn.DEFAULT_UP=new q(0,1,0);cn.DEFAULT_MATRIX_AUTO_UPDATE=!0;cn.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;const Sn=new q,ei=new q,El=new q,ti=new q,Or=new q,Nr=new q,Cd=new q,bl=new q,Tl=new q,Al=new q,wl=new Tt,Rl=new Tt,Cl=new Tt;class En{constructor(e=new q,n=new q,i=new q){this.a=e,this.b=n,this.c=i}static getNormal(e,n,i,r){r.subVectors(i,n),Sn.subVectors(e,n),r.cross(Sn);const s=r.lengthSq();return s>0?r.multiplyScalar(1/Math.sqrt(s)):r.set(0,0,0)}static getBarycoord(e,n,i,r,s){Sn.subVectors(r,n),ei.subVectors(i,n),El.subVectors(e,n);const o=Sn.dot(Sn),a=Sn.dot(ei),l=Sn.dot(El),c=ei.dot(ei),u=ei.dot(El),f=o*c-a*a;if(f===0)return s.set(0,0,0),null;const d=1/f,p=(c*l-a*u)*d,g=(o*u-a*l)*d;return s.set(1-p-g,g,p)}static containsPoint(e,n,i,r){return this.getBarycoord(e,n,i,r,ti)===null?!1:ti.x>=0&&ti.y>=0&&ti.x+ti.y<=1}static getInterpolation(e,n,i,r,s,o,a,l){return this.getBarycoord(e,n,i,r,ti)===null?(l.x=0,l.y=0,"z"in l&&(l.z=0),"w"in l&&(l.w=0),null):(l.setScalar(0),l.addScaledVector(s,ti.x),l.addScaledVector(o,ti.y),l.addScaledVector(a,ti.z),l)}static getInterpolatedAttribute(e,n,i,r,s,o){return wl.setScalar(0),Rl.setScalar(0),Cl.setScalar(0),wl.fromBufferAttribute(e,n),Rl.fromBufferAttribute(e,i),Cl.fromBufferAttribute(e,r),o.setScalar(0),o.addScaledVector(wl,s.x),o.addScaledVector(Rl,s.y),o.addScaledVector(Cl,s.z),o}static isFrontFacing(e,n,i,r){return Sn.subVectors(i,n),ei.subVectors(e,n),Sn.cross(ei).dot(r)<0}set(e,n,i){return this.a.copy(e),this.b.copy(n),this.c.copy(i),this}setFromPointsAndIndices(e,n,i,r){return this.a.copy(e[n]),this.b.copy(e[i]),this.c.copy(e[r]),this}setFromAttributeAndIndices(e,n,i,r){return this.a.fromBufferAttribute(e,n),this.b.fromBufferAttribute(e,i),this.c.fromBufferAttribute(e,r),this}clone(){return new this.constructor().copy(this)}copy(e){return this.a.copy(e.a),this.b.copy(e.b),this.c.copy(e.c),this}getArea(){return Sn.subVectors(this.c,this.b),ei.subVectors(this.a,this.b),Sn.cross(ei).length()*.5}getMidpoint(e){return e.addVectors(this.a,this.b).add(this.c).multiplyScalar(1/3)}getNormal(e){return En.getNormal(this.a,this.b,this.c,e)}getPlane(e){return e.setFromCoplanarPoints(this.a,this.b,this.c)}getBarycoord(e,n){return En.getBarycoord(e,this.a,this.b,this.c,n)}getInterpolation(e,n,i,r,s){return En.getInterpolation(e,this.a,this.b,this.c,n,i,r,s)}containsPoint(e){return En.containsPoint(e,this.a,this.b,this.c)}isFrontFacing(e){return En.isFrontFacing(this.a,this.b,this.c,e)}intersectsBox(e){return e.intersectsTriangle(this)}closestPointToPoint(e,n){const i=this.a,r=this.b,s=this.c;let o,a;Or.subVectors(r,i),Nr.subVectors(s,i),bl.subVectors(e,i);const l=Or.dot(bl),c=Nr.dot(bl);if(l<=0&&c<=0)return n.copy(i);Tl.subVectors(e,r);const u=Or.dot(Tl),f=Nr.dot(Tl);if(u>=0&&f<=u)return n.copy(r);const d=l*f-u*c;if(d<=0&&l>=0&&u<=0)return o=l/(l-u),n.copy(i).addScaledVector(Or,o);Al.subVectors(e,s);const p=Or.dot(Al),g=Nr.dot(Al);if(g>=0&&p<=g)return n.copy(s);const x=p*c-l*g;if(x<=0&&c>=0&&g<=0)return a=c/(c-g),n.copy(i).addScaledVector(Nr,a);const m=u*g-p*f;if(m<=0&&f-u>=0&&p-g>=0)return Cd.subVectors(s,r),a=(f-u)/(f-u+(p-g)),n.copy(r).addScaledVector(Cd,a);const h=1/(m+x+d);return o=x*h,a=d*h,n.copy(i).addScaledVector(Or,o).addScaledVector(Nr,a)}equals(e){return e.a.equals(this.a)&&e.b.equals(this.b)&&e.c.equals(this.c)}}const Gm={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},Ci={h:0,s:0,l:0},Co={h:0,s:0,l:0};function Pl(t,e,n){return n<0&&(n+=1),n>1&&(n-=1),n<1/6?t+(e-t)*6*n:n<1/2?e:n<2/3?t+(e-t)*6*(2/3-n):t}class ft{constructor(e,n,i){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(e,n,i)}set(e,n,i){if(n===void 0&&i===void 0){const r=e;r&&r.isColor?this.copy(r):typeof r=="number"?this.setHex(r):typeof r=="string"&&this.setStyle(r)}else this.setRGB(e,n,i);return this}setScalar(e){return this.r=e,this.g=e,this.b=e,this}setHex(e,n=hn){return e=Math.floor(e),this.r=(e>>16&255)/255,this.g=(e>>8&255)/255,this.b=(e&255)/255,it.toWorkingColorSpace(this,n),this}setRGB(e,n,i,r=it.workingColorSpace){return this.r=e,this.g=n,this.b=i,it.toWorkingColorSpace(this,r),this}setHSL(e,n,i,r=it.workingColorSpace){if(e=yS(e,1),n=Zt(n,0,1),i=Zt(i,0,1),n===0)this.r=this.g=this.b=i;else{const s=i<=.5?i*(1+n):i+n-i*n,o=2*i-s;this.r=Pl(o,s,e+1/3),this.g=Pl(o,s,e),this.b=Pl(o,s,e-1/3)}return it.toWorkingColorSpace(this,r),this}setStyle(e,n=hn){function i(s){s!==void 0&&parseFloat(s)<1&&console.warn("THREE.Color: Alpha component of "+e+" will be ignored.")}let r;if(r=/^(\w+)\(([^\)]*)\)/.exec(e)){let s;const o=r[1],a=r[2];switch(o){case"rgb":case"rgba":if(s=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setRGB(Math.min(255,parseInt(s[1],10))/255,Math.min(255,parseInt(s[2],10))/255,Math.min(255,parseInt(s[3],10))/255,n);if(s=/^\s*(\d+)\%\s*,\s*(\d+)\%\s*,\s*(\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setRGB(Math.min(100,parseInt(s[1],10))/100,Math.min(100,parseInt(s[2],10))/100,Math.min(100,parseInt(s[3],10))/100,n);break;case"hsl":case"hsla":if(s=/^\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\%\s*,\s*(\d*\.?\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setHSL(parseFloat(s[1])/360,parseFloat(s[2])/100,parseFloat(s[3])/100,n);break;default:console.warn("THREE.Color: Unknown color model "+e)}}else if(r=/^\#([A-Fa-f\d]+)$/.exec(e)){const s=r[1],o=s.length;if(o===3)return this.setRGB(parseInt(s.charAt(0),16)/15,parseInt(s.charAt(1),16)/15,parseInt(s.charAt(2),16)/15,n);if(o===6)return this.setHex(parseInt(s,16),n);console.warn("THREE.Color: Invalid hex color "+e)}else if(e&&e.length>0)return this.setColorName(e,n);return this}setColorName(e,n=hn){const i=Gm[e.toLowerCase()];return i!==void 0?this.setHex(i,n):console.warn("THREE.Color: Unknown color "+e),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(e){return this.r=e.r,this.g=e.g,this.b=e.b,this}copySRGBToLinear(e){return this.r=hi(e.r),this.g=hi(e.g),this.b=hi(e.b),this}copyLinearToSRGB(e){return this.r=qr(e.r),this.g=qr(e.g),this.b=qr(e.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(e=hn){return it.fromWorkingColorSpace(Vt.copy(this),e),Math.round(Zt(Vt.r*255,0,255))*65536+Math.round(Zt(Vt.g*255,0,255))*256+Math.round(Zt(Vt.b*255,0,255))}getHexString(e=hn){return("000000"+this.getHex(e).toString(16)).slice(-6)}getHSL(e,n=it.workingColorSpace){it.fromWorkingColorSpace(Vt.copy(this),n);const i=Vt.r,r=Vt.g,s=Vt.b,o=Math.max(i,r,s),a=Math.min(i,r,s);let l,c;const u=(a+o)/2;if(a===o)l=0,c=0;else{const f=o-a;switch(c=u<=.5?f/(o+a):f/(2-o-a),o){case i:l=(r-s)/f+(r<s?6:0);break;case r:l=(s-i)/f+2;break;case s:l=(i-r)/f+4;break}l/=6}return e.h=l,e.s=c,e.l=u,e}getRGB(e,n=it.workingColorSpace){return it.fromWorkingColorSpace(Vt.copy(this),n),e.r=Vt.r,e.g=Vt.g,e.b=Vt.b,e}getStyle(e=hn){it.fromWorkingColorSpace(Vt.copy(this),e);const n=Vt.r,i=Vt.g,r=Vt.b;return e!==hn?`color(${e} ${n.toFixed(3)} ${i.toFixed(3)} ${r.toFixed(3)})`:`rgb(${Math.round(n*255)},${Math.round(i*255)},${Math.round(r*255)})`}offsetHSL(e,n,i){return this.getHSL(Ci),this.setHSL(Ci.h+e,Ci.s+n,Ci.l+i)}add(e){return this.r+=e.r,this.g+=e.g,this.b+=e.b,this}addColors(e,n){return this.r=e.r+n.r,this.g=e.g+n.g,this.b=e.b+n.b,this}addScalar(e){return this.r+=e,this.g+=e,this.b+=e,this}sub(e){return this.r=Math.max(0,this.r-e.r),this.g=Math.max(0,this.g-e.g),this.b=Math.max(0,this.b-e.b),this}multiply(e){return this.r*=e.r,this.g*=e.g,this.b*=e.b,this}multiplyScalar(e){return this.r*=e,this.g*=e,this.b*=e,this}lerp(e,n){return this.r+=(e.r-this.r)*n,this.g+=(e.g-this.g)*n,this.b+=(e.b-this.b)*n,this}lerpColors(e,n,i){return this.r=e.r+(n.r-e.r)*i,this.g=e.g+(n.g-e.g)*i,this.b=e.b+(n.b-e.b)*i,this}lerpHSL(e,n){this.getHSL(Ci),e.getHSL(Co);const i=hl(Ci.h,Co.h,n),r=hl(Ci.s,Co.s,n),s=hl(Ci.l,Co.l,n);return this.setHSL(i,r,s),this}setFromVector3(e){return this.r=e.x,this.g=e.y,this.b=e.z,this}applyMatrix3(e){const n=this.r,i=this.g,r=this.b,s=e.elements;return this.r=s[0]*n+s[3]*i+s[6]*r,this.g=s[1]*n+s[4]*i+s[7]*r,this.b=s[2]*n+s[5]*i+s[8]*r,this}equals(e){return e.r===this.r&&e.g===this.g&&e.b===this.b}fromArray(e,n=0){return this.r=e[n],this.g=e[n+1],this.b=e[n+2],this}toArray(e=[],n=0){return e[n]=this.r,e[n+1]=this.g,e[n+2]=this.b,e}fromBufferAttribute(e,n){return this.r=e.getX(n),this.g=e.getY(n),this.b=e.getZ(n),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}}const Vt=new ft;ft.NAMES=Gm;let BS=0;class Fa extends us{static get type(){return"Material"}get type(){return this.constructor.type}set type(e){}constructor(){super(),this.isMaterial=!0,Object.defineProperty(this,"id",{value:BS++}),this.uuid=lo(),this.name="",this.blending=$r,this.side=Vi,this.vertexColors=!1,this.opacity=1,this.transparent=!1,this.alphaHash=!1,this.blendSrc=uc,this.blendDst=fc,this.blendEquation=sr,this.blendSrcAlpha=null,this.blendDstAlpha=null,this.blendEquationAlpha=null,this.blendColor=new ft(0,0,0),this.blendAlpha=0,this.depthFunc=Zr,this.depthTest=!0,this.depthWrite=!0,this.stencilWriteMask=255,this.stencilFunc=dd,this.stencilRef=0,this.stencilFuncMask=255,this.stencilFail=wr,this.stencilZFail=wr,this.stencilZPass=wr,this.stencilWrite=!1,this.clippingPlanes=null,this.clipIntersection=!1,this.clipShadows=!1,this.shadowSide=null,this.colorWrite=!0,this.precision=null,this.polygonOffset=!1,this.polygonOffsetFactor=0,this.polygonOffsetUnits=0,this.dithering=!1,this.alphaToCoverage=!1,this.premultipliedAlpha=!1,this.forceSinglePass=!1,this.visible=!0,this.toneMapped=!0,this.userData={},this.version=0,this._alphaTest=0}get alphaTest(){return this._alphaTest}set alphaTest(e){this._alphaTest>0!=e>0&&this.version++,this._alphaTest=e}onBeforeRender(){}onBeforeCompile(){}customProgramCacheKey(){return this.onBeforeCompile.toString()}setValues(e){if(e!==void 0)for(const n in e){const i=e[n];if(i===void 0){console.warn(`THREE.Material: parameter '${n}' has value of undefined.`);continue}const r=this[n];if(r===void 0){console.warn(`THREE.Material: '${n}' is not a property of THREE.${this.type}.`);continue}r&&r.isColor?r.set(i):r&&r.isVector3&&i&&i.isVector3?r.copy(i):this[n]=i}}toJSON(e){const n=e===void 0||typeof e=="string";n&&(e={textures:{},images:{}});const i={metadata:{version:4.6,type:"Material",generator:"Material.toJSON"}};i.uuid=this.uuid,i.type=this.type,this.name!==""&&(i.name=this.name),this.color&&this.color.isColor&&(i.color=this.color.getHex()),this.roughness!==void 0&&(i.roughness=this.roughness),this.metalness!==void 0&&(i.metalness=this.metalness),this.sheen!==void 0&&(i.sheen=this.sheen),this.sheenColor&&this.sheenColor.isColor&&(i.sheenColor=this.sheenColor.getHex()),this.sheenRoughness!==void 0&&(i.sheenRoughness=this.sheenRoughness),this.emissive&&this.emissive.isColor&&(i.emissive=this.emissive.getHex()),this.emissiveIntensity!==void 0&&this.emissiveIntensity!==1&&(i.emissiveIntensity=this.emissiveIntensity),this.specular&&this.specular.isColor&&(i.specular=this.specular.getHex()),this.specularIntensity!==void 0&&(i.specularIntensity=this.specularIntensity),this.specularColor&&this.specularColor.isColor&&(i.specularColor=this.specularColor.getHex()),this.shininess!==void 0&&(i.shininess=this.shininess),this.clearcoat!==void 0&&(i.clearcoat=this.clearcoat),this.clearcoatRoughness!==void 0&&(i.clearcoatRoughness=this.clearcoatRoughness),this.clearcoatMap&&this.clearcoatMap.isTexture&&(i.clearcoatMap=this.clearcoatMap.toJSON(e).uuid),this.clearcoatRoughnessMap&&this.clearcoatRoughnessMap.isTexture&&(i.clearcoatRoughnessMap=this.clearcoatRoughnessMap.toJSON(e).uuid),this.clearcoatNormalMap&&this.clearcoatNormalMap.isTexture&&(i.clearcoatNormalMap=this.clearcoatNormalMap.toJSON(e).uuid,i.clearcoatNormalScale=this.clearcoatNormalScale.toArray()),this.dispersion!==void 0&&(i.dispersion=this.dispersion),this.iridescence!==void 0&&(i.iridescence=this.iridescence),this.iridescenceIOR!==void 0&&(i.iridescenceIOR=this.iridescenceIOR),this.iridescenceThicknessRange!==void 0&&(i.iridescenceThicknessRange=this.iridescenceThicknessRange),this.iridescenceMap&&this.iridescenceMap.isTexture&&(i.iridescenceMap=this.iridescenceMap.toJSON(e).uuid),this.iridescenceThicknessMap&&this.iridescenceThicknessMap.isTexture&&(i.iridescenceThicknessMap=this.iridescenceThicknessMap.toJSON(e).uuid),this.anisotropy!==void 0&&(i.anisotropy=this.anisotropy),this.anisotropyRotation!==void 0&&(i.anisotropyRotation=this.anisotropyRotation),this.anisotropyMap&&this.anisotropyMap.isTexture&&(i.anisotropyMap=this.anisotropyMap.toJSON(e).uuid),this.map&&this.map.isTexture&&(i.map=this.map.toJSON(e).uuid),this.matcap&&this.matcap.isTexture&&(i.matcap=this.matcap.toJSON(e).uuid),this.alphaMap&&this.alphaMap.isTexture&&(i.alphaMap=this.alphaMap.toJSON(e).uuid),this.lightMap&&this.lightMap.isTexture&&(i.lightMap=this.lightMap.toJSON(e).uuid,i.lightMapIntensity=this.lightMapIntensity),this.aoMap&&this.aoMap.isTexture&&(i.aoMap=this.aoMap.toJSON(e).uuid,i.aoMapIntensity=this.aoMapIntensity),this.bumpMap&&this.bumpMap.isTexture&&(i.bumpMap=this.bumpMap.toJSON(e).uuid,i.bumpScale=this.bumpScale),this.normalMap&&this.normalMap.isTexture&&(i.normalMap=this.normalMap.toJSON(e).uuid,i.normalMapType=this.normalMapType,i.normalScale=this.normalScale.toArray()),this.displacementMap&&this.displacementMap.isTexture&&(i.displacementMap=this.displacementMap.toJSON(e).uuid,i.displacementScale=this.displacementScale,i.displacementBias=this.displacementBias),this.roughnessMap&&this.roughnessMap.isTexture&&(i.roughnessMap=this.roughnessMap.toJSON(e).uuid),this.metalnessMap&&this.metalnessMap.isTexture&&(i.metalnessMap=this.metalnessMap.toJSON(e).uuid),this.emissiveMap&&this.emissiveMap.isTexture&&(i.emissiveMap=this.emissiveMap.toJSON(e).uuid),this.specularMap&&this.specularMap.isTexture&&(i.specularMap=this.specularMap.toJSON(e).uuid),this.specularIntensityMap&&this.specularIntensityMap.isTexture&&(i.specularIntensityMap=this.specularIntensityMap.toJSON(e).uuid),this.specularColorMap&&this.specularColorMap.isTexture&&(i.specularColorMap=this.specularColorMap.toJSON(e).uuid),this.envMap&&this.envMap.isTexture&&(i.envMap=this.envMap.toJSON(e).uuid,this.combine!==void 0&&(i.combine=this.combine)),this.envMapRotation!==void 0&&(i.envMapRotation=this.envMapRotation.toArray()),this.envMapIntensity!==void 0&&(i.envMapIntensity=this.envMapIntensity),this.reflectivity!==void 0&&(i.reflectivity=this.reflectivity),this.refractionRatio!==void 0&&(i.refractionRatio=this.refractionRatio),this.gradientMap&&this.gradientMap.isTexture&&(i.gradientMap=this.gradientMap.toJSON(e).uuid),this.transmission!==void 0&&(i.transmission=this.transmission),this.transmissionMap&&this.transmissionMap.isTexture&&(i.transmissionMap=this.transmissionMap.toJSON(e).uuid),this.thickness!==void 0&&(i.thickness=this.thickness),this.thicknessMap&&this.thicknessMap.isTexture&&(i.thicknessMap=this.thicknessMap.toJSON(e).uuid),this.attenuationDistance!==void 0&&this.attenuationDistance!==1/0&&(i.attenuationDistance=this.attenuationDistance),this.attenuationColor!==void 0&&(i.attenuationColor=this.attenuationColor.getHex()),this.size!==void 0&&(i.size=this.size),this.shadowSide!==null&&(i.shadowSide=this.shadowSide),this.sizeAttenuation!==void 0&&(i.sizeAttenuation=this.sizeAttenuation),this.blending!==$r&&(i.blending=this.blending),this.side!==Vi&&(i.side=this.side),this.vertexColors===!0&&(i.vertexColors=!0),this.opacity<1&&(i.opacity=this.opacity),this.transparent===!0&&(i.transparent=!0),this.blendSrc!==uc&&(i.blendSrc=this.blendSrc),this.blendDst!==fc&&(i.blendDst=this.blendDst),this.blendEquation!==sr&&(i.blendEquation=this.blendEquation),this.blendSrcAlpha!==null&&(i.blendSrcAlpha=this.blendSrcAlpha),this.blendDstAlpha!==null&&(i.blendDstAlpha=this.blendDstAlpha),this.blendEquationAlpha!==null&&(i.blendEquationAlpha=this.blendEquationAlpha),this.blendColor&&this.blendColor.isColor&&(i.blendColor=this.blendColor.getHex()),this.blendAlpha!==0&&(i.blendAlpha=this.blendAlpha),this.depthFunc!==Zr&&(i.depthFunc=this.depthFunc),this.depthTest===!1&&(i.depthTest=this.depthTest),this.depthWrite===!1&&(i.depthWrite=this.depthWrite),this.colorWrite===!1&&(i.colorWrite=this.colorWrite),this.stencilWriteMask!==255&&(i.stencilWriteMask=this.stencilWriteMask),this.stencilFunc!==dd&&(i.stencilFunc=this.stencilFunc),this.stencilRef!==0&&(i.stencilRef=this.stencilRef),this.stencilFuncMask!==255&&(i.stencilFuncMask=this.stencilFuncMask),this.stencilFail!==wr&&(i.stencilFail=this.stencilFail),this.stencilZFail!==wr&&(i.stencilZFail=this.stencilZFail),this.stencilZPass!==wr&&(i.stencilZPass=this.stencilZPass),this.stencilWrite===!0&&(i.stencilWrite=this.stencilWrite),this.rotation!==void 0&&this.rotation!==0&&(i.rotation=this.rotation),this.polygonOffset===!0&&(i.polygonOffset=!0),this.polygonOffsetFactor!==0&&(i.polygonOffsetFactor=this.polygonOffsetFactor),this.polygonOffsetUnits!==0&&(i.polygonOffsetUnits=this.polygonOffsetUnits),this.linewidth!==void 0&&this.linewidth!==1&&(i.linewidth=this.linewidth),this.dashSize!==void 0&&(i.dashSize=this.dashSize),this.gapSize!==void 0&&(i.gapSize=this.gapSize),this.scale!==void 0&&(i.scale=this.scale),this.dithering===!0&&(i.dithering=!0),this.alphaTest>0&&(i.alphaTest=this.alphaTest),this.alphaHash===!0&&(i.alphaHash=!0),this.alphaToCoverage===!0&&(i.alphaToCoverage=!0),this.premultipliedAlpha===!0&&(i.premultipliedAlpha=!0),this.forceSinglePass===!0&&(i.forceSinglePass=!0),this.wireframe===!0&&(i.wireframe=!0),this.wireframeLinewidth>1&&(i.wireframeLinewidth=this.wireframeLinewidth),this.wireframeLinecap!=="round"&&(i.wireframeLinecap=this.wireframeLinecap),this.wireframeLinejoin!=="round"&&(i.wireframeLinejoin=this.wireframeLinejoin),this.flatShading===!0&&(i.flatShading=!0),this.visible===!1&&(i.visible=!1),this.toneMapped===!1&&(i.toneMapped=!1),this.fog===!1&&(i.fog=!1),Object.keys(this.userData).length>0&&(i.userData=this.userData);function r(s){const o=[];for(const a in s){const l=s[a];delete l.metadata,o.push(l)}return o}if(n){const s=r(e.textures),o=r(e.images);s.length>0&&(i.textures=s),o.length>0&&(i.images=o)}return i}clone(){return new this.constructor().copy(this)}copy(e){this.name=e.name,this.blending=e.blending,this.side=e.side,this.vertexColors=e.vertexColors,this.opacity=e.opacity,this.transparent=e.transparent,this.blendSrc=e.blendSrc,this.blendDst=e.blendDst,this.blendEquation=e.blendEquation,this.blendSrcAlpha=e.blendSrcAlpha,this.blendDstAlpha=e.blendDstAlpha,this.blendEquationAlpha=e.blendEquationAlpha,this.blendColor.copy(e.blendColor),this.blendAlpha=e.blendAlpha,this.depthFunc=e.depthFunc,this.depthTest=e.depthTest,this.depthWrite=e.depthWrite,this.stencilWriteMask=e.stencilWriteMask,this.stencilFunc=e.stencilFunc,this.stencilRef=e.stencilRef,this.stencilFuncMask=e.stencilFuncMask,this.stencilFail=e.stencilFail,this.stencilZFail=e.stencilZFail,this.stencilZPass=e.stencilZPass,this.stencilWrite=e.stencilWrite;const n=e.clippingPlanes;let i=null;if(n!==null){const r=n.length;i=new Array(r);for(let s=0;s!==r;++s)i[s]=n[s].clone()}return this.clippingPlanes=i,this.clipIntersection=e.clipIntersection,this.clipShadows=e.clipShadows,this.shadowSide=e.shadowSide,this.colorWrite=e.colorWrite,this.precision=e.precision,this.polygonOffset=e.polygonOffset,this.polygonOffsetFactor=e.polygonOffsetFactor,this.polygonOffsetUnits=e.polygonOffsetUnits,this.dithering=e.dithering,this.alphaTest=e.alphaTest,this.alphaHash=e.alphaHash,this.alphaToCoverage=e.alphaToCoverage,this.premultipliedAlpha=e.premultipliedAlpha,this.forceSinglePass=e.forceSinglePass,this.visible=e.visible,this.toneMapped=e.toneMapped,this.userData=JSON.parse(JSON.stringify(e.userData)),this}dispose(){this.dispatchEvent({type:"dispose"})}set needsUpdate(e){e===!0&&this.version++}onBuild(){console.warn("Material: onBuild() has been removed.")}}class Uu extends Fa{static get type(){return"MeshBasicMaterial"}constructor(e){super(),this.isMeshBasicMaterial=!0,this.color=new ft(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new vi,this.combine=Am,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(e)}copy(e){return super.copy(e),this.color.copy(e.color),this.map=e.map,this.lightMap=e.lightMap,this.lightMapIntensity=e.lightMapIntensity,this.aoMap=e.aoMap,this.aoMapIntensity=e.aoMapIntensity,this.specularMap=e.specularMap,this.alphaMap=e.alphaMap,this.envMap=e.envMap,this.envMapRotation.copy(e.envMapRotation),this.combine=e.combine,this.reflectivity=e.reflectivity,this.refractionRatio=e.refractionRatio,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.wireframeLinecap=e.wireframeLinecap,this.wireframeLinejoin=e.wireframeLinejoin,this.fog=e.fog,this}}const wt=new q,Po=new pt;class Vn{constructor(e,n,i=!1){if(Array.isArray(e))throw new TypeError("THREE.BufferAttribute: array should be a Typed Array.");this.isBufferAttribute=!0,this.name="",this.array=e,this.itemSize=n,this.count=e!==void 0?e.length/n:0,this.normalized=i,this.usage=hd,this.updateRanges=[],this.gpuType=li,this.version=0}onUploadCallback(){}set needsUpdate(e){e===!0&&this.version++}setUsage(e){return this.usage=e,this}addUpdateRange(e,n){this.updateRanges.push({start:e,count:n})}clearUpdateRanges(){this.updateRanges.length=0}copy(e){return this.name=e.name,this.array=new e.array.constructor(e.array),this.itemSize=e.itemSize,this.count=e.count,this.normalized=e.normalized,this.usage=e.usage,this.gpuType=e.gpuType,this}copyAt(e,n,i){e*=this.itemSize,i*=n.itemSize;for(let r=0,s=this.itemSize;r<s;r++)this.array[e+r]=n.array[i+r];return this}copyArray(e){return this.array.set(e),this}applyMatrix3(e){if(this.itemSize===2)for(let n=0,i=this.count;n<i;n++)Po.fromBufferAttribute(this,n),Po.applyMatrix3(e),this.setXY(n,Po.x,Po.y);else if(this.itemSize===3)for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.applyMatrix3(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}applyMatrix4(e){for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.applyMatrix4(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}applyNormalMatrix(e){for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.applyNormalMatrix(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}transformDirection(e){for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.transformDirection(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}set(e,n=0){return this.array.set(e,n),this}getComponent(e,n){let i=this.array[e*this.itemSize+n];return this.normalized&&(i=Ms(i,this.array)),i}setComponent(e,n,i){return this.normalized&&(i=Kt(i,this.array)),this.array[e*this.itemSize+n]=i,this}getX(e){let n=this.array[e*this.itemSize];return this.normalized&&(n=Ms(n,this.array)),n}setX(e,n){return this.normalized&&(n=Kt(n,this.array)),this.array[e*this.itemSize]=n,this}getY(e){let n=this.array[e*this.itemSize+1];return this.normalized&&(n=Ms(n,this.array)),n}setY(e,n){return this.normalized&&(n=Kt(n,this.array)),this.array[e*this.itemSize+1]=n,this}getZ(e){let n=this.array[e*this.itemSize+2];return this.normalized&&(n=Ms(n,this.array)),n}setZ(e,n){return this.normalized&&(n=Kt(n,this.array)),this.array[e*this.itemSize+2]=n,this}getW(e){let n=this.array[e*this.itemSize+3];return this.normalized&&(n=Ms(n,this.array)),n}setW(e,n){return this.normalized&&(n=Kt(n,this.array)),this.array[e*this.itemSize+3]=n,this}setXY(e,n,i){return e*=this.itemSize,this.normalized&&(n=Kt(n,this.array),i=Kt(i,this.array)),this.array[e+0]=n,this.array[e+1]=i,this}setXYZ(e,n,i,r){return e*=this.itemSize,this.normalized&&(n=Kt(n,this.array),i=Kt(i,this.array),r=Kt(r,this.array)),this.array[e+0]=n,this.array[e+1]=i,this.array[e+2]=r,this}setXYZW(e,n,i,r,s){return e*=this.itemSize,this.normalized&&(n=Kt(n,this.array),i=Kt(i,this.array),r=Kt(r,this.array),s=Kt(s,this.array)),this.array[e+0]=n,this.array[e+1]=i,this.array[e+2]=r,this.array[e+3]=s,this}onUpload(e){return this.onUploadCallback=e,this}clone(){return new this.constructor(this.array,this.itemSize).copy(this)}toJSON(){const e={itemSize:this.itemSize,type:this.array.constructor.name,array:Array.from(this.array),normalized:this.normalized};return this.name!==""&&(e.name=this.name),this.usage!==hd&&(e.usage=this.usage),e}}class Wm extends Vn{constructor(e,n,i){super(new Uint16Array(e),n,i)}}class $m extends Vn{constructor(e,n,i){super(new Uint32Array(e),n,i)}}class Gn extends Vn{constructor(e,n,i){super(new Float32Array(e),n,i)}}let zS=0;const dn=new Pt,Dl=new cn,Fr=new q,sn=new uo,As=new uo,Nt=new q;class $i extends us{constructor(){super(),this.isBufferGeometry=!0,Object.defineProperty(this,"id",{value:zS++}),this.uuid=lo(),this.name="",this.type="BufferGeometry",this.index=null,this.indirect=null,this.attributes={},this.morphAttributes={},this.morphTargetsRelative=!1,this.groups=[],this.boundingBox=null,this.boundingSphere=null,this.drawRange={start:0,count:1/0},this.userData={}}getIndex(){return this.index}setIndex(e){return Array.isArray(e)?this.index=new(zm(e)?$m:Wm)(e,1):this.index=e,this}setIndirect(e){return this.indirect=e,this}getIndirect(){return this.indirect}getAttribute(e){return this.attributes[e]}setAttribute(e,n){return this.attributes[e]=n,this}deleteAttribute(e){return delete this.attributes[e],this}hasAttribute(e){return this.attributes[e]!==void 0}addGroup(e,n,i=0){this.groups.push({start:e,count:n,materialIndex:i})}clearGroups(){this.groups=[]}setDrawRange(e,n){this.drawRange.start=e,this.drawRange.count=n}applyMatrix4(e){const n=this.attributes.position;n!==void 0&&(n.applyMatrix4(e),n.needsUpdate=!0);const i=this.attributes.normal;if(i!==void 0){const s=new Ke().getNormalMatrix(e);i.applyNormalMatrix(s),i.needsUpdate=!0}const r=this.attributes.tangent;return r!==void 0&&(r.transformDirection(e),r.needsUpdate=!0),this.boundingBox!==null&&this.computeBoundingBox(),this.boundingSphere!==null&&this.computeBoundingSphere(),this}applyQuaternion(e){return dn.makeRotationFromQuaternion(e),this.applyMatrix4(dn),this}rotateX(e){return dn.makeRotationX(e),this.applyMatrix4(dn),this}rotateY(e){return dn.makeRotationY(e),this.applyMatrix4(dn),this}rotateZ(e){return dn.makeRotationZ(e),this.applyMatrix4(dn),this}translate(e,n,i){return dn.makeTranslation(e,n,i),this.applyMatrix4(dn),this}scale(e,n,i){return dn.makeScale(e,n,i),this.applyMatrix4(dn),this}lookAt(e){return Dl.lookAt(e),Dl.updateMatrix(),this.applyMatrix4(Dl.matrix),this}center(){return this.computeBoundingBox(),this.boundingBox.getCenter(Fr).negate(),this.translate(Fr.x,Fr.y,Fr.z),this}setFromPoints(e){const n=this.getAttribute("position");if(n===void 0){const i=[];for(let r=0,s=e.length;r<s;r++){const o=e[r];i.push(o.x,o.y,o.z||0)}this.setAttribute("position",new Gn(i,3))}else{for(let i=0,r=n.count;i<r;i++){const s=e[i];n.setXYZ(i,s.x,s.y,s.z||0)}e.length>n.count&&console.warn("THREE.BufferGeometry: Buffer size too small for points data. Use .dispose() and create a new geometry."),n.needsUpdate=!0}return this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new uo);const e=this.attributes.position,n=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingBox(): GLBufferAttribute requires a manual bounding box.",this),this.boundingBox.set(new q(-1/0,-1/0,-1/0),new q(1/0,1/0,1/0));return}if(e!==void 0){if(this.boundingBox.setFromBufferAttribute(e),n)for(let i=0,r=n.length;i<r;i++){const s=n[i];sn.setFromBufferAttribute(s),this.morphTargetsRelative?(Nt.addVectors(this.boundingBox.min,sn.min),this.boundingBox.expandByPoint(Nt),Nt.addVectors(this.boundingBox.max,sn.max),this.boundingBox.expandByPoint(Nt)):(this.boundingBox.expandByPoint(sn.min),this.boundingBox.expandByPoint(sn.max))}}else this.boundingBox.makeEmpty();(isNaN(this.boundingBox.min.x)||isNaN(this.boundingBox.min.y)||isNaN(this.boundingBox.min.z))&&console.error('THREE.BufferGeometry.computeBoundingBox(): Computed min/max have NaN values. The "position" attribute is likely to have NaN values.',this)}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new Lu);const e=this.attributes.position,n=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingSphere(): GLBufferAttribute requires a manual bounding sphere.",this),this.boundingSphere.set(new q,1/0);return}if(e){const i=this.boundingSphere.center;if(sn.setFromBufferAttribute(e),n)for(let s=0,o=n.length;s<o;s++){const a=n[s];As.setFromBufferAttribute(a),this.morphTargetsRelative?(Nt.addVectors(sn.min,As.min),sn.expandByPoint(Nt),Nt.addVectors(sn.max,As.max),sn.expandByPoint(Nt)):(sn.expandByPoint(As.min),sn.expandByPoint(As.max))}sn.getCenter(i);let r=0;for(let s=0,o=e.count;s<o;s++)Nt.fromBufferAttribute(e,s),r=Math.max(r,i.distanceToSquared(Nt));if(n)for(let s=0,o=n.length;s<o;s++){const a=n[s],l=this.morphTargetsRelative;for(let c=0,u=a.count;c<u;c++)Nt.fromBufferAttribute(a,c),l&&(Fr.fromBufferAttribute(e,c),Nt.add(Fr)),r=Math.max(r,i.distanceToSquared(Nt))}this.boundingSphere.radius=Math.sqrt(r),isNaN(this.boundingSphere.radius)&&console.error('THREE.BufferGeometry.computeBoundingSphere(): Computed radius is NaN. The "position" attribute is likely to have NaN values.',this)}}computeTangents(){const e=this.index,n=this.attributes;if(e===null||n.position===void 0||n.normal===void 0||n.uv===void 0){console.error("THREE.BufferGeometry: .computeTangents() failed. Missing required attributes (index, position, normal or uv)");return}const i=n.position,r=n.normal,s=n.uv;this.hasAttribute("tangent")===!1&&this.setAttribute("tangent",new Vn(new Float32Array(4*i.count),4));const o=this.getAttribute("tangent"),a=[],l=[];for(let I=0;I<i.count;I++)a[I]=new q,l[I]=new q;const c=new q,u=new q,f=new q,d=new pt,p=new pt,g=new pt,x=new q,m=new q;function h(I,T,b){c.fromBufferAttribute(i,I),u.fromBufferAttribute(i,T),f.fromBufferAttribute(i,b),d.fromBufferAttribute(s,I),p.fromBufferAttribute(s,T),g.fromBufferAttribute(s,b),u.sub(c),f.sub(c),p.sub(d),g.sub(d);const L=1/(p.x*g.y-g.x*p.y);isFinite(L)&&(x.copy(u).multiplyScalar(g.y).addScaledVector(f,-p.y).multiplyScalar(L),m.copy(f).multiplyScalar(p.x).addScaledVector(u,-g.x).multiplyScalar(L),a[I].add(x),a[T].add(x),a[b].add(x),l[I].add(m),l[T].add(m),l[b].add(m))}let S=this.groups;S.length===0&&(S=[{start:0,count:e.count}]);for(let I=0,T=S.length;I<T;++I){const b=S[I],L=b.start,Q=b.count;for(let $=L,ae=L+Q;$<ae;$+=3)h(e.getX($+0),e.getX($+1),e.getX($+2))}const y=new q,_=new q,O=new q,R=new q;function D(I){O.fromBufferAttribute(r,I),R.copy(O);const T=a[I];y.copy(T),y.sub(O.multiplyScalar(O.dot(T))).normalize(),_.crossVectors(R,T);const L=_.dot(l[I])<0?-1:1;o.setXYZW(I,y.x,y.y,y.z,L)}for(let I=0,T=S.length;I<T;++I){const b=S[I],L=b.start,Q=b.count;for(let $=L,ae=L+Q;$<ae;$+=3)D(e.getX($+0)),D(e.getX($+1)),D(e.getX($+2))}}computeVertexNormals(){const e=this.index,n=this.getAttribute("position");if(n!==void 0){let i=this.getAttribute("normal");if(i===void 0)i=new Vn(new Float32Array(n.count*3),3),this.setAttribute("normal",i);else for(let d=0,p=i.count;d<p;d++)i.setXYZ(d,0,0,0);const r=new q,s=new q,o=new q,a=new q,l=new q,c=new q,u=new q,f=new q;if(e)for(let d=0,p=e.count;d<p;d+=3){const g=e.getX(d+0),x=e.getX(d+1),m=e.getX(d+2);r.fromBufferAttribute(n,g),s.fromBufferAttribute(n,x),o.fromBufferAttribute(n,m),u.subVectors(o,s),f.subVectors(r,s),u.cross(f),a.fromBufferAttribute(i,g),l.fromBufferAttribute(i,x),c.fromBufferAttribute(i,m),a.add(u),l.add(u),c.add(u),i.setXYZ(g,a.x,a.y,a.z),i.setXYZ(x,l.x,l.y,l.z),i.setXYZ(m,c.x,c.y,c.z)}else for(let d=0,p=n.count;d<p;d+=3)r.fromBufferAttribute(n,d+0),s.fromBufferAttribute(n,d+1),o.fromBufferAttribute(n,d+2),u.subVectors(o,s),f.subVectors(r,s),u.cross(f),i.setXYZ(d+0,u.x,u.y,u.z),i.setXYZ(d+1,u.x,u.y,u.z),i.setXYZ(d+2,u.x,u.y,u.z);this.normalizeNormals(),i.needsUpdate=!0}}normalizeNormals(){const e=this.attributes.normal;for(let n=0,i=e.count;n<i;n++)Nt.fromBufferAttribute(e,n),Nt.normalize(),e.setXYZ(n,Nt.x,Nt.y,Nt.z)}toNonIndexed(){function e(a,l){const c=a.array,u=a.itemSize,f=a.normalized,d=new c.constructor(l.length*u);let p=0,g=0;for(let x=0,m=l.length;x<m;x++){a.isInterleavedBufferAttribute?p=l[x]*a.data.stride+a.offset:p=l[x]*u;for(let h=0;h<u;h++)d[g++]=c[p++]}return new Vn(d,u,f)}if(this.index===null)return console.warn("THREE.BufferGeometry.toNonIndexed(): BufferGeometry is already non-indexed."),this;const n=new $i,i=this.index.array,r=this.attributes;for(const a in r){const l=r[a],c=e(l,i);n.setAttribute(a,c)}const s=this.morphAttributes;for(const a in s){const l=[],c=s[a];for(let u=0,f=c.length;u<f;u++){const d=c[u],p=e(d,i);l.push(p)}n.morphAttributes[a]=l}n.morphTargetsRelative=this.morphTargetsRelative;const o=this.groups;for(let a=0,l=o.length;a<l;a++){const c=o[a];n.addGroup(c.start,c.count,c.materialIndex)}return n}toJSON(){const e={metadata:{version:4.6,type:"BufferGeometry",generator:"BufferGeometry.toJSON"}};if(e.uuid=this.uuid,e.type=this.type,this.name!==""&&(e.name=this.name),Object.keys(this.userData).length>0&&(e.userData=this.userData),this.parameters!==void 0){const l=this.parameters;for(const c in l)l[c]!==void 0&&(e[c]=l[c]);return e}e.data={attributes:{}};const n=this.index;n!==null&&(e.data.index={type:n.array.constructor.name,array:Array.prototype.slice.call(n.array)});const i=this.attributes;for(const l in i){const c=i[l];e.data.attributes[l]=c.toJSON(e.data)}const r={};let s=!1;for(const l in this.morphAttributes){const c=this.morphAttributes[l],u=[];for(let f=0,d=c.length;f<d;f++){const p=c[f];u.push(p.toJSON(e.data))}u.length>0&&(r[l]=u,s=!0)}s&&(e.data.morphAttributes=r,e.data.morphTargetsRelative=this.morphTargetsRelative);const o=this.groups;o.length>0&&(e.data.groups=JSON.parse(JSON.stringify(o)));const a=this.boundingSphere;return a!==null&&(e.data.boundingSphere={center:a.center.toArray(),radius:a.radius}),e}clone(){return new this.constructor().copy(this)}copy(e){this.index=null,this.attributes={},this.morphAttributes={},this.groups=[],this.boundingBox=null,this.boundingSphere=null;const n={};this.name=e.name;const i=e.index;i!==null&&this.setIndex(i.clone(n));const r=e.attributes;for(const c in r){const u=r[c];this.setAttribute(c,u.clone(n))}const s=e.morphAttributes;for(const c in s){const u=[],f=s[c];for(let d=0,p=f.length;d<p;d++)u.push(f[d].clone(n));this.morphAttributes[c]=u}this.morphTargetsRelative=e.morphTargetsRelative;const o=e.groups;for(let c=0,u=o.length;c<u;c++){const f=o[c];this.addGroup(f.start,f.count,f.materialIndex)}const a=e.boundingBox;a!==null&&(this.boundingBox=a.clone());const l=e.boundingSphere;return l!==null&&(this.boundingSphere=l.clone()),this.drawRange.start=e.drawRange.start,this.drawRange.count=e.drawRange.count,this.userData=e.userData,this}dispose(){this.dispatchEvent({type:"dispose"})}}const Pd=new Pt,Zi=new DS,Do=new Lu,Dd=new q,Lo=new q,Uo=new q,Io=new q,Ll=new q,Oo=new q,Ld=new q,No=new q;class kn extends cn{constructor(e=new $i,n=new Uu){super(),this.isMesh=!0,this.type="Mesh",this.geometry=e,this.material=n,this.updateMorphTargets()}copy(e,n){return super.copy(e,n),e.morphTargetInfluences!==void 0&&(this.morphTargetInfluences=e.morphTargetInfluences.slice()),e.morphTargetDictionary!==void 0&&(this.morphTargetDictionary=Object.assign({},e.morphTargetDictionary)),this.material=Array.isArray(e.material)?e.material.slice():e.material,this.geometry=e.geometry,this}updateMorphTargets(){const n=this.geometry.morphAttributes,i=Object.keys(n);if(i.length>0){const r=n[i[0]];if(r!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let s=0,o=r.length;s<o;s++){const a=r[s].name||String(s);this.morphTargetInfluences.push(0),this.morphTargetDictionary[a]=s}}}}getVertexPosition(e,n){const i=this.geometry,r=i.attributes.position,s=i.morphAttributes.position,o=i.morphTargetsRelative;n.fromBufferAttribute(r,e);const a=this.morphTargetInfluences;if(s&&a){Oo.set(0,0,0);for(let l=0,c=s.length;l<c;l++){const u=a[l],f=s[l];u!==0&&(Ll.fromBufferAttribute(f,e),o?Oo.addScaledVector(Ll,u):Oo.addScaledVector(Ll.sub(n),u))}n.add(Oo)}return n}raycast(e,n){const i=this.geometry,r=this.material,s=this.matrixWorld;r!==void 0&&(i.boundingSphere===null&&i.computeBoundingSphere(),Do.copy(i.boundingSphere),Do.applyMatrix4(s),Zi.copy(e.ray).recast(e.near),!(Do.containsPoint(Zi.origin)===!1&&(Zi.intersectSphere(Do,Dd)===null||Zi.origin.distanceToSquared(Dd)>(e.far-e.near)**2))&&(Pd.copy(s).invert(),Zi.copy(e.ray).applyMatrix4(Pd),!(i.boundingBox!==null&&Zi.intersectsBox(i.boundingBox)===!1)&&this._computeIntersections(e,n,Zi)))}_computeIntersections(e,n,i){let r;const s=this.geometry,o=this.material,a=s.index,l=s.attributes.position,c=s.attributes.uv,u=s.attributes.uv1,f=s.attributes.normal,d=s.groups,p=s.drawRange;if(a!==null)if(Array.isArray(o))for(let g=0,x=d.length;g<x;g++){const m=d[g],h=o[m.materialIndex],S=Math.max(m.start,p.start),y=Math.min(a.count,Math.min(m.start+m.count,p.start+p.count));for(let _=S,O=y;_<O;_+=3){const R=a.getX(_),D=a.getX(_+1),I=a.getX(_+2);r=Fo(this,h,e,i,c,u,f,R,D,I),r&&(r.faceIndex=Math.floor(_/3),r.face.materialIndex=m.materialIndex,n.push(r))}}else{const g=Math.max(0,p.start),x=Math.min(a.count,p.start+p.count);for(let m=g,h=x;m<h;m+=3){const S=a.getX(m),y=a.getX(m+1),_=a.getX(m+2);r=Fo(this,o,e,i,c,u,f,S,y,_),r&&(r.faceIndex=Math.floor(m/3),n.push(r))}}else if(l!==void 0)if(Array.isArray(o))for(let g=0,x=d.length;g<x;g++){const m=d[g],h=o[m.materialIndex],S=Math.max(m.start,p.start),y=Math.min(l.count,Math.min(m.start+m.count,p.start+p.count));for(let _=S,O=y;_<O;_+=3){const R=_,D=_+1,I=_+2;r=Fo(this,h,e,i,c,u,f,R,D,I),r&&(r.faceIndex=Math.floor(_/3),r.face.materialIndex=m.materialIndex,n.push(r))}}else{const g=Math.max(0,p.start),x=Math.min(l.count,p.start+p.count);for(let m=g,h=x;m<h;m+=3){const S=m,y=m+1,_=m+2;r=Fo(this,o,e,i,c,u,f,S,y,_),r&&(r.faceIndex=Math.floor(m/3),n.push(r))}}}}function kS(t,e,n,i,r,s,o,a){let l;if(e.side===en?l=i.intersectTriangle(o,s,r,!0,a):l=i.intersectTriangle(r,s,o,e.side===Vi,a),l===null)return null;No.copy(a),No.applyMatrix4(t.matrixWorld);const c=n.ray.origin.distanceTo(No);return c<n.near||c>n.far?null:{distance:c,point:No.clone(),object:t}}function Fo(t,e,n,i,r,s,o,a,l,c){t.getVertexPosition(a,Lo),t.getVertexPosition(l,Uo),t.getVertexPosition(c,Io);const u=kS(t,e,n,i,Lo,Uo,Io,Ld);if(u){const f=new q;En.getBarycoord(Ld,Lo,Uo,Io,f),r&&(u.uv=En.getInterpolatedAttribute(r,a,l,c,f,new pt)),s&&(u.uv1=En.getInterpolatedAttribute(s,a,l,c,f,new pt)),o&&(u.normal=En.getInterpolatedAttribute(o,a,l,c,f,new q),u.normal.dot(i.direction)>0&&u.normal.multiplyScalar(-1));const d={a,b:l,c,normal:new q,materialIndex:0};En.getNormal(Lo,Uo,Io,d.normal),u.face=d,u.barycoord=f}return u}class fo extends $i{constructor(e=1,n=1,i=1,r=1,s=1,o=1){super(),this.type="BoxGeometry",this.parameters={width:e,height:n,depth:i,widthSegments:r,heightSegments:s,depthSegments:o};const a=this;r=Math.floor(r),s=Math.floor(s),o=Math.floor(o);const l=[],c=[],u=[],f=[];let d=0,p=0;g("z","y","x",-1,-1,i,n,e,o,s,0),g("z","y","x",1,-1,i,n,-e,o,s,1),g("x","z","y",1,1,e,i,n,r,o,2),g("x","z","y",1,-1,e,i,-n,r,o,3),g("x","y","z",1,-1,e,n,i,r,s,4),g("x","y","z",-1,-1,e,n,-i,r,s,5),this.setIndex(l),this.setAttribute("position",new Gn(c,3)),this.setAttribute("normal",new Gn(u,3)),this.setAttribute("uv",new Gn(f,2));function g(x,m,h,S,y,_,O,R,D,I,T){const b=_/D,L=O/I,Q=_/2,$=O/2,ae=R/2,le=D+1,J=I+1;let te=0,G=0;const _e=new q;for(let Se=0;Se<J;Se++){const De=Se*L-$;for(let Be=0;Be<le;Be++){const Je=Be*b-Q;_e[x]=Je*S,_e[m]=De*y,_e[h]=ae,c.push(_e.x,_e.y,_e.z),_e[x]=0,_e[m]=0,_e[h]=R>0?1:-1,u.push(_e.x,_e.y,_e.z),f.push(Be/D),f.push(1-Se/I),te+=1}}for(let Se=0;Se<I;Se++)for(let De=0;De<D;De++){const Be=d+De+le*Se,Je=d+De+le*(Se+1),ee=d+(De+1)+le*(Se+1),pe=d+(De+1)+le*Se;l.push(Be,Je,pe),l.push(Je,ee,pe),G+=6}a.addGroup(p,G,T),p+=G,d+=te}}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new fo(e.width,e.height,e.depth,e.widthSegments,e.heightSegments,e.depthSegments)}}function ns(t){const e={};for(const n in t){e[n]={};for(const i in t[n]){const r=t[n][i];r&&(r.isColor||r.isMatrix3||r.isMatrix4||r.isVector2||r.isVector3||r.isVector4||r.isTexture||r.isQuaternion)?r.isRenderTargetTexture?(console.warn("UniformsUtils: Textures of render targets cannot be cloned via cloneUniforms() or mergeUniforms()."),e[n][i]=null):e[n][i]=r.clone():Array.isArray(r)?e[n][i]=r.slice():e[n][i]=r}}return e}function $t(t){const e={};for(let n=0;n<t.length;n++){const i=ns(t[n]);for(const r in i)e[r]=i[r]}return e}function HS(t){const e=[];for(let n=0;n<t.length;n++)e.push(t[n].clone());return e}function Xm(t){const e=t.getRenderTarget();return e===null?t.outputColorSpace:e.isXRRenderTarget===!0?e.texture.colorSpace:it.workingColorSpace}const VS={clone:ns,merge:$t};var GS=`void main() {
	gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,WS=`void main() {
	gl_FragColor = vec4( 1.0, 0.0, 0.0, 1.0 );
}`;class Gi extends Fa{static get type(){return"ShaderMaterial"}constructor(e){super(),this.isShaderMaterial=!0,this.defines={},this.uniforms={},this.uniformsGroups=[],this.vertexShader=GS,this.fragmentShader=WS,this.linewidth=1,this.wireframe=!1,this.wireframeLinewidth=1,this.fog=!1,this.lights=!1,this.clipping=!1,this.forceSinglePass=!0,this.extensions={clipCullDistance:!1,multiDraw:!1},this.defaultAttributeValues={color:[1,1,1],uv:[0,0],uv1:[0,0]},this.index0AttributeName=void 0,this.uniformsNeedUpdate=!1,this.glslVersion=null,e!==void 0&&this.setValues(e)}copy(e){return super.copy(e),this.fragmentShader=e.fragmentShader,this.vertexShader=e.vertexShader,this.uniforms=ns(e.uniforms),this.uniformsGroups=HS(e.uniformsGroups),this.defines=Object.assign({},e.defines),this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.fog=e.fog,this.lights=e.lights,this.clipping=e.clipping,this.extensions=Object.assign({},e.extensions),this.glslVersion=e.glslVersion,this}toJSON(e){const n=super.toJSON(e);n.glslVersion=this.glslVersion,n.uniforms={};for(const r in this.uniforms){const o=this.uniforms[r].value;o&&o.isTexture?n.uniforms[r]={type:"t",value:o.toJSON(e).uuid}:o&&o.isColor?n.uniforms[r]={type:"c",value:o.getHex()}:o&&o.isVector2?n.uniforms[r]={type:"v2",value:o.toArray()}:o&&o.isVector3?n.uniforms[r]={type:"v3",value:o.toArray()}:o&&o.isVector4?n.uniforms[r]={type:"v4",value:o.toArray()}:o&&o.isMatrix3?n.uniforms[r]={type:"m3",value:o.toArray()}:o&&o.isMatrix4?n.uniforms[r]={type:"m4",value:o.toArray()}:n.uniforms[r]={value:o}}Object.keys(this.defines).length>0&&(n.defines=this.defines),n.vertexShader=this.vertexShader,n.fragmentShader=this.fragmentShader,n.lights=this.lights,n.clipping=this.clipping;const i={};for(const r in this.extensions)this.extensions[r]===!0&&(i[r]=!0);return Object.keys(i).length>0&&(n.extensions=i),n}}class qm extends cn{constructor(){super(),this.isCamera=!0,this.type="Camera",this.matrixWorldInverse=new Pt,this.projectionMatrix=new Pt,this.projectionMatrixInverse=new Pt,this.coordinateSystem=ci}copy(e,n){return super.copy(e,n),this.matrixWorldInverse.copy(e.matrixWorldInverse),this.projectionMatrix.copy(e.projectionMatrix),this.projectionMatrixInverse.copy(e.projectionMatrixInverse),this.coordinateSystem=e.coordinateSystem,this}getWorldDirection(e){return super.getWorldDirection(e).negate()}updateMatrixWorld(e){super.updateMatrixWorld(e),this.matrixWorldInverse.copy(this.matrixWorld).invert()}updateWorldMatrix(e,n){super.updateWorldMatrix(e,n),this.matrixWorldInverse.copy(this.matrixWorld).invert()}clone(){return new this.constructor().copy(this)}}const Pi=new q,Ud=new pt,Id=new pt;class pn extends qm{constructor(e=50,n=1,i=.1,r=2e3){super(),this.isPerspectiveCamera=!0,this.type="PerspectiveCamera",this.fov=e,this.zoom=1,this.near=i,this.far=r,this.focus=10,this.aspect=n,this.view=null,this.filmGauge=35,this.filmOffset=0,this.updateProjectionMatrix()}copy(e,n){return super.copy(e,n),this.fov=e.fov,this.zoom=e.zoom,this.near=e.near,this.far=e.far,this.focus=e.focus,this.aspect=e.aspect,this.view=e.view===null?null:Object.assign({},e.view),this.filmGauge=e.filmGauge,this.filmOffset=e.filmOffset,this}setFocalLength(e){const n=.5*this.getFilmHeight()/e;this.fov=Yc*2*Math.atan(n),this.updateProjectionMatrix()}getFocalLength(){const e=Math.tan(dl*.5*this.fov);return .5*this.getFilmHeight()/e}getEffectiveFOV(){return Yc*2*Math.atan(Math.tan(dl*.5*this.fov)/this.zoom)}getFilmWidth(){return this.filmGauge*Math.min(this.aspect,1)}getFilmHeight(){return this.filmGauge/Math.max(this.aspect,1)}getViewBounds(e,n,i){Pi.set(-1,-1,.5).applyMatrix4(this.projectionMatrixInverse),n.set(Pi.x,Pi.y).multiplyScalar(-e/Pi.z),Pi.set(1,1,.5).applyMatrix4(this.projectionMatrixInverse),i.set(Pi.x,Pi.y).multiplyScalar(-e/Pi.z)}getViewSize(e,n){return this.getViewBounds(e,Ud,Id),n.subVectors(Id,Ud)}setViewOffset(e,n,i,r,s,o){this.aspect=e/n,this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=n,this.view.offsetX=i,this.view.offsetY=r,this.view.width=s,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=this.near;let n=e*Math.tan(dl*.5*this.fov)/this.zoom,i=2*n,r=this.aspect*i,s=-.5*r;const o=this.view;if(this.view!==null&&this.view.enabled){const l=o.fullWidth,c=o.fullHeight;s+=o.offsetX*r/l,n-=o.offsetY*i/c,r*=o.width/l,i*=o.height/c}const a=this.filmOffset;a!==0&&(s+=e*a/this.getFilmWidth()),this.projectionMatrix.makePerspective(s,s+r,n,n-i,e,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const n=super.toJSON(e);return n.object.fov=this.fov,n.object.zoom=this.zoom,n.object.near=this.near,n.object.far=this.far,n.object.focus=this.focus,n.object.aspect=this.aspect,this.view!==null&&(n.object.view=Object.assign({},this.view)),n.object.filmGauge=this.filmGauge,n.object.filmOffset=this.filmOffset,n}}const Br=-90,zr=1;class $S extends cn{constructor(e,n,i){super(),this.type="CubeCamera",this.renderTarget=i,this.coordinateSystem=null,this.activeMipmapLevel=0;const r=new pn(Br,zr,e,n);r.layers=this.layers,this.add(r);const s=new pn(Br,zr,e,n);s.layers=this.layers,this.add(s);const o=new pn(Br,zr,e,n);o.layers=this.layers,this.add(o);const a=new pn(Br,zr,e,n);a.layers=this.layers,this.add(a);const l=new pn(Br,zr,e,n);l.layers=this.layers,this.add(l);const c=new pn(Br,zr,e,n);c.layers=this.layers,this.add(c)}updateCoordinateSystem(){const e=this.coordinateSystem,n=this.children.concat(),[i,r,s,o,a,l]=n;for(const c of n)this.remove(c);if(e===ci)i.up.set(0,1,0),i.lookAt(1,0,0),r.up.set(0,1,0),r.lookAt(-1,0,0),s.up.set(0,0,-1),s.lookAt(0,1,0),o.up.set(0,0,1),o.lookAt(0,-1,0),a.up.set(0,1,0),a.lookAt(0,0,1),l.up.set(0,1,0),l.lookAt(0,0,-1);else if(e===va)i.up.set(0,-1,0),i.lookAt(-1,0,0),r.up.set(0,-1,0),r.lookAt(1,0,0),s.up.set(0,0,1),s.lookAt(0,1,0),o.up.set(0,0,-1),o.lookAt(0,-1,0),a.up.set(0,-1,0),a.lookAt(0,0,1),l.up.set(0,-1,0),l.lookAt(0,0,-1);else throw new Error("THREE.CubeCamera.updateCoordinateSystem(): Invalid coordinate system: "+e);for(const c of n)this.add(c),c.updateMatrixWorld()}update(e,n){this.parent===null&&this.updateMatrixWorld();const{renderTarget:i,activeMipmapLevel:r}=this;this.coordinateSystem!==e.coordinateSystem&&(this.coordinateSystem=e.coordinateSystem,this.updateCoordinateSystem());const[s,o,a,l,c,u]=this.children,f=e.getRenderTarget(),d=e.getActiveCubeFace(),p=e.getActiveMipmapLevel(),g=e.xr.enabled;e.xr.enabled=!1;const x=i.texture.generateMipmaps;i.texture.generateMipmaps=!1,e.setRenderTarget(i,0,r),e.render(n,s),e.setRenderTarget(i,1,r),e.render(n,o),e.setRenderTarget(i,2,r),e.render(n,a),e.setRenderTarget(i,3,r),e.render(n,l),e.setRenderTarget(i,4,r),e.render(n,c),i.texture.generateMipmaps=x,e.setRenderTarget(i,5,r),e.render(n,u),e.setRenderTarget(f,d,p),e.xr.enabled=g,i.texture.needsPMREMUpdate=!0}}class jm extends tn{constructor(e,n,i,r,s,o,a,l,c,u){e=e!==void 0?e:[],n=n!==void 0?n:Jr,super(e,n,i,r,s,o,a,l,c,u),this.isCubeTexture=!0,this.flipY=!1}get images(){return this.image}set images(e){this.image=e}}class XS extends yr{constructor(e=1,n={}){super(e,e,n),this.isWebGLCubeRenderTarget=!0;const i={width:e,height:e,depth:1},r=[i,i,i,i,i,i];this.texture=new jm(r,n.mapping,n.wrapS,n.wrapT,n.magFilter,n.minFilter,n.format,n.type,n.anisotropy,n.colorSpace),this.texture.isRenderTargetTexture=!0,this.texture.generateMipmaps=n.generateMipmaps!==void 0?n.generateMipmaps:!1,this.texture.minFilter=n.minFilter!==void 0?n.minFilter:zn}fromEquirectangularTexture(e,n){this.texture.type=n.type,this.texture.colorSpace=n.colorSpace,this.texture.generateMipmaps=n.generateMipmaps,this.texture.minFilter=n.minFilter,this.texture.magFilter=n.magFilter;const i={uniforms:{tEquirect:{value:null}},vertexShader:`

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
			`},r=new fo(5,5,5),s=new Gi({name:"CubemapFromEquirect",uniforms:ns(i.uniforms),vertexShader:i.vertexShader,fragmentShader:i.fragmentShader,side:en,blending:Fi});s.uniforms.tEquirect.value=n;const o=new kn(r,s),a=n.minFilter;return n.minFilter===fr&&(n.minFilter=zn),new $S(1,10,this).update(e,o),n.minFilter=a,o.geometry.dispose(),o.material.dispose(),this}clear(e,n,i,r){const s=e.getRenderTarget();for(let o=0;o<6;o++)e.setRenderTarget(this,o),e.clear(n,i,r);e.setRenderTarget(s)}}const Ul=new q,qS=new q,jS=new Ke;class nr{constructor(e=new q(1,0,0),n=0){this.isPlane=!0,this.normal=e,this.constant=n}set(e,n){return this.normal.copy(e),this.constant=n,this}setComponents(e,n,i,r){return this.normal.set(e,n,i),this.constant=r,this}setFromNormalAndCoplanarPoint(e,n){return this.normal.copy(e),this.constant=-n.dot(this.normal),this}setFromCoplanarPoints(e,n,i){const r=Ul.subVectors(i,n).cross(qS.subVectors(e,n)).normalize();return this.setFromNormalAndCoplanarPoint(r,e),this}copy(e){return this.normal.copy(e.normal),this.constant=e.constant,this}normalize(){const e=1/this.normal.length();return this.normal.multiplyScalar(e),this.constant*=e,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(e){return this.normal.dot(e)+this.constant}distanceToSphere(e){return this.distanceToPoint(e.center)-e.radius}projectPoint(e,n){return n.copy(e).addScaledVector(this.normal,-this.distanceToPoint(e))}intersectLine(e,n){const i=e.delta(Ul),r=this.normal.dot(i);if(r===0)return this.distanceToPoint(e.start)===0?n.copy(e.start):null;const s=-(e.start.dot(this.normal)+this.constant)/r;return s<0||s>1?null:n.copy(e.start).addScaledVector(i,s)}intersectsLine(e){const n=this.distanceToPoint(e.start),i=this.distanceToPoint(e.end);return n<0&&i>0||i<0&&n>0}intersectsBox(e){return e.intersectsPlane(this)}intersectsSphere(e){return e.intersectsPlane(this)}coplanarPoint(e){return e.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(e,n){const i=n||jS.getNormalMatrix(e),r=this.coplanarPoint(Ul).applyMatrix4(e),s=this.normal.applyMatrix3(i).normalize();return this.constant=-r.dot(s),this}translate(e){return this.constant-=e.dot(this.normal),this}equals(e){return e.normal.equals(this.normal)&&e.constant===this.constant}clone(){return new this.constructor().copy(this)}}const Ji=new Lu,Bo=new q;class Ym{constructor(e=new nr,n=new nr,i=new nr,r=new nr,s=new nr,o=new nr){this.planes=[e,n,i,r,s,o]}set(e,n,i,r,s,o){const a=this.planes;return a[0].copy(e),a[1].copy(n),a[2].copy(i),a[3].copy(r),a[4].copy(s),a[5].copy(o),this}copy(e){const n=this.planes;for(let i=0;i<6;i++)n[i].copy(e.planes[i]);return this}setFromProjectionMatrix(e,n=ci){const i=this.planes,r=e.elements,s=r[0],o=r[1],a=r[2],l=r[3],c=r[4],u=r[5],f=r[6],d=r[7],p=r[8],g=r[9],x=r[10],m=r[11],h=r[12],S=r[13],y=r[14],_=r[15];if(i[0].setComponents(l-s,d-c,m-p,_-h).normalize(),i[1].setComponents(l+s,d+c,m+p,_+h).normalize(),i[2].setComponents(l+o,d+u,m+g,_+S).normalize(),i[3].setComponents(l-o,d-u,m-g,_-S).normalize(),i[4].setComponents(l-a,d-f,m-x,_-y).normalize(),n===ci)i[5].setComponents(l+a,d+f,m+x,_+y).normalize();else if(n===va)i[5].setComponents(a,f,x,y).normalize();else throw new Error("THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: "+n);return this}intersectsObject(e){if(e.boundingSphere!==void 0)e.boundingSphere===null&&e.computeBoundingSphere(),Ji.copy(e.boundingSphere).applyMatrix4(e.matrixWorld);else{const n=e.geometry;n.boundingSphere===null&&n.computeBoundingSphere(),Ji.copy(n.boundingSphere).applyMatrix4(e.matrixWorld)}return this.intersectsSphere(Ji)}intersectsSprite(e){return Ji.center.set(0,0,0),Ji.radius=.7071067811865476,Ji.applyMatrix4(e.matrixWorld),this.intersectsSphere(Ji)}intersectsSphere(e){const n=this.planes,i=e.center,r=-e.radius;for(let s=0;s<6;s++)if(n[s].distanceToPoint(i)<r)return!1;return!0}intersectsBox(e){const n=this.planes;for(let i=0;i<6;i++){const r=n[i];if(Bo.x=r.normal.x>0?e.max.x:e.min.x,Bo.y=r.normal.y>0?e.max.y:e.min.y,Bo.z=r.normal.z>0?e.max.z:e.min.z,r.distanceToPoint(Bo)<0)return!1}return!0}containsPoint(e){const n=this.planes;for(let i=0;i<6;i++)if(n[i].distanceToPoint(e)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}}function Km(){let t=null,e=!1,n=null,i=null;function r(s,o){n(s,o),i=t.requestAnimationFrame(r)}return{start:function(){e!==!0&&n!==null&&(i=t.requestAnimationFrame(r),e=!0)},stop:function(){t.cancelAnimationFrame(i),e=!1},setAnimationLoop:function(s){n=s},setContext:function(s){t=s}}}function YS(t){const e=new WeakMap;function n(a,l){const c=a.array,u=a.usage,f=c.byteLength,d=t.createBuffer();t.bindBuffer(l,d),t.bufferData(l,c,u),a.onUploadCallback();let p;if(c instanceof Float32Array)p=t.FLOAT;else if(c instanceof Uint16Array)a.isFloat16BufferAttribute?p=t.HALF_FLOAT:p=t.UNSIGNED_SHORT;else if(c instanceof Int16Array)p=t.SHORT;else if(c instanceof Uint32Array)p=t.UNSIGNED_INT;else if(c instanceof Int32Array)p=t.INT;else if(c instanceof Int8Array)p=t.BYTE;else if(c instanceof Uint8Array)p=t.UNSIGNED_BYTE;else if(c instanceof Uint8ClampedArray)p=t.UNSIGNED_BYTE;else throw new Error("THREE.WebGLAttributes: Unsupported buffer data format: "+c);return{buffer:d,type:p,bytesPerElement:c.BYTES_PER_ELEMENT,version:a.version,size:f}}function i(a,l,c){const u=l.array,f=l.updateRanges;if(t.bindBuffer(c,a),f.length===0)t.bufferSubData(c,0,u);else{f.sort((p,g)=>p.start-g.start);let d=0;for(let p=1;p<f.length;p++){const g=f[d],x=f[p];x.start<=g.start+g.count+1?g.count=Math.max(g.count,x.start+x.count-g.start):(++d,f[d]=x)}f.length=d+1;for(let p=0,g=f.length;p<g;p++){const x=f[p];t.bufferSubData(c,x.start*u.BYTES_PER_ELEMENT,u,x.start,x.count)}l.clearUpdateRanges()}l.onUploadCallback()}function r(a){return a.isInterleavedBufferAttribute&&(a=a.data),e.get(a)}function s(a){a.isInterleavedBufferAttribute&&(a=a.data);const l=e.get(a);l&&(t.deleteBuffer(l.buffer),e.delete(a))}function o(a,l){if(a.isInterleavedBufferAttribute&&(a=a.data),a.isGLBufferAttribute){const u=e.get(a);(!u||u.version<a.version)&&e.set(a,{buffer:a.buffer,type:a.type,bytesPerElement:a.elementSize,version:a.version});return}const c=e.get(a);if(c===void 0)e.set(a,n(a,l));else if(c.version<a.version){if(c.size!==a.array.byteLength)throw new Error("THREE.WebGLAttributes: The size of the buffer attribute's array buffer does not match the original size. Resizing buffer attributes is not supported.");i(c.buffer,a,l),c.version=a.version}}return{get:r,remove:s,update:o}}class Ba extends $i{constructor(e=1,n=1,i=1,r=1){super(),this.type="PlaneGeometry",this.parameters={width:e,height:n,widthSegments:i,heightSegments:r};const s=e/2,o=n/2,a=Math.floor(i),l=Math.floor(r),c=a+1,u=l+1,f=e/a,d=n/l,p=[],g=[],x=[],m=[];for(let h=0;h<u;h++){const S=h*d-o;for(let y=0;y<c;y++){const _=y*f-s;g.push(_,-S,0),x.push(0,0,1),m.push(y/a),m.push(1-h/l)}}for(let h=0;h<l;h++)for(let S=0;S<a;S++){const y=S+c*h,_=S+c*(h+1),O=S+1+c*(h+1),R=S+1+c*h;p.push(y,_,R),p.push(_,O,R)}this.setIndex(p),this.setAttribute("position",new Gn(g,3)),this.setAttribute("normal",new Gn(x,3)),this.setAttribute("uv",new Gn(m,2))}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new Ba(e.width,e.height,e.widthSegments,e.heightSegments)}}var KS=`#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif`,ZS=`#ifdef USE_ALPHAHASH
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
#endif`,JS=`#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif`,QS=`#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,eM=`#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif`,tM=`#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif`,nM=`#ifdef USE_AOMAP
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
#endif`,iM=`#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif`,rM=`#ifdef USE_BATCHING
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
#endif`,sM=`#ifdef USE_BATCHING
	mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
#endif`,oM=`vec3 transformed = vec3( position );
#ifdef USE_ALPHAHASH
	vPosition = vec3( position );
#endif`,aM=`vec3 objectNormal = vec3( normal );
#ifdef USE_TANGENT
	vec3 objectTangent = vec3( tangent.xyz );
#endif`,lM=`float G_BlinnPhong_Implicit( ) {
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
} // validated`,cM=`#ifdef USE_IRIDESCENCE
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
#endif`,uM=`#ifdef USE_BUMPMAP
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
#endif`,fM=`#if NUM_CLIPPING_PLANES > 0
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
#endif`,dM=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ NUM_CLIPPING_PLANES ];
#endif`,hM=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
#endif`,pM=`#if NUM_CLIPPING_PLANES > 0
	vClipPosition = - mvPosition.xyz;
#endif`,mM=`#if defined( USE_COLOR_ALPHA )
	diffuseColor *= vColor;
#elif defined( USE_COLOR )
	diffuseColor.rgb *= vColor;
#endif`,gM=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR )
	varying vec3 vColor;
#endif`,_M=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	varying vec3 vColor;
#endif`,vM=`#if defined( USE_COLOR_ALPHA )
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
#endif`,xM=`#define PI 3.141592653589793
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
} // validated`,yM=`#ifdef ENVMAP_TYPE_CUBE_UV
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
#endif`,SM=`vec3 transformedNormal = objectNormal;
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
#endif`,MM=`#ifdef USE_DISPLACEMENTMAP
	uniform sampler2D displacementMap;
	uniform float displacementScale;
	uniform float displacementBias;
#endif`,EM=`#ifdef USE_DISPLACEMENTMAP
	transformed += normalize( objectNormal ) * ( texture2D( displacementMap, vDisplacementMapUv ).x * displacementScale + displacementBias );
#endif`,bM=`#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif`,TM=`#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif`,AM="gl_FragColor = linearToOutputTexel( gl_FragColor );",wM=`vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}`,RM=`#ifdef USE_ENVMAP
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
#endif`,CM=`#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform float flipEnvMap;
	uniform mat3 envMapRotation;
	#ifdef ENVMAP_TYPE_CUBE
		uniform samplerCube envMap;
	#else
		uniform sampler2D envMap;
	#endif
	
#endif`,PM=`#ifdef USE_ENVMAP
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
#endif`,DM=`#ifdef USE_ENVMAP
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		
		varying vec3 vWorldPosition;
	#else
		varying vec3 vReflect;
		uniform float refractionRatio;
	#endif
#endif`,LM=`#ifdef USE_ENVMAP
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
#endif`,UM=`#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
#endif`,IM=`#ifdef USE_FOG
	varying float vFogDepth;
#endif`,OM=`#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`,NM=`#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`,FM=`#ifdef USE_GRADIENTMAP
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
}`,BM=`#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif`,zM=`LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;`,kM=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert`,HM=`uniform bool receiveShadow;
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
#endif`,VM=`#ifdef USE_ENVMAP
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
#endif`,GM=`ToonMaterial material;
material.diffuseColor = diffuseColor.rgb;`,WM=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Toon`,$M=`BlinnPhongMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularColor = specular;
material.specularShininess = shininess;
material.specularStrength = specularStrength;`,XM=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_BlinnPhong`,qM=`PhysicalMaterial material;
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
#endif`,jM=`struct PhysicalMaterial {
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
}`,YM=`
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
#endif`,KM=`#if defined( RE_IndirectDiffuse )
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
#endif`,ZM=`#if defined( RE_IndirectDiffuse )
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif`,JM=`#if defined( USE_LOGDEPTHBUF )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif`,QM=`#if defined( USE_LOGDEPTHBUF )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,eE=`#ifdef USE_LOGDEPTHBUF
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,tE=`#ifdef USE_LOGDEPTHBUF
	vFragDepth = 1.0 + gl_Position.w;
	vIsPerspective = float( isPerspectiveMatrix( projectionMatrix ) );
#endif`,nE=`#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif`,iE=`#ifdef USE_MAP
	uniform sampler2D map;
#endif`,rE=`#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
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
#endif`,sE=`#if defined( USE_POINTS_UV )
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
#endif`,oE=`float metalnessFactor = metalness;
#ifdef USE_METALNESSMAP
	vec4 texelMetalness = texture2D( metalnessMap, vMetalnessMapUv );
	metalnessFactor *= texelMetalness.b;
#endif`,aE=`#ifdef USE_METALNESSMAP
	uniform sampler2D metalnessMap;
#endif`,lE=`#ifdef USE_INSTANCING_MORPH
	float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	float morphTargetBaseInfluence = texelFetch( morphTexture, ivec2( 0, gl_InstanceID ), 0 ).r;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		morphTargetInfluences[i] =  texelFetch( morphTexture, ivec2( i + 1, gl_InstanceID ), 0 ).r;
	}
#endif`,cE=`#if defined( USE_MORPHCOLORS )
	vColor *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		#if defined( USE_COLOR_ALPHA )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ) * morphTargetInfluences[ i ];
		#elif defined( USE_COLOR )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ).rgb * morphTargetInfluences[ i ];
		#endif
	}
#endif`,uE=`#ifdef USE_MORPHNORMALS
	objectNormal *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) objectNormal += getMorph( gl_VertexID, i, 1 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,fE=`#ifdef USE_MORPHTARGETS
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
#endif`,dE=`#ifdef USE_MORPHTARGETS
	transformed *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) transformed += getMorph( gl_VertexID, i, 0 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,hE=`float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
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
vec3 nonPerturbedNormal = normal;`,pE=`#ifdef USE_NORMALMAP_OBJECTSPACE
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
#endif`,mE=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,gE=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,_E=`#ifndef FLAT_SHADED
	vNormal = normalize( transformedNormal );
	#ifdef USE_TANGENT
		vTangent = normalize( transformedTangent );
		vBitangent = normalize( cross( vNormal, vTangent ) * tangent.w );
	#endif
#endif`,vE=`#ifdef USE_NORMALMAP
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
#endif`,xE=`#ifdef USE_CLEARCOAT
	vec3 clearcoatNormal = nonPerturbedNormal;
#endif`,yE=`#ifdef USE_CLEARCOAT_NORMALMAP
	vec3 clearcoatMapN = texture2D( clearcoatNormalMap, vClearcoatNormalMapUv ).xyz * 2.0 - 1.0;
	clearcoatMapN.xy *= clearcoatNormalScale;
	clearcoatNormal = normalize( tbn2 * clearcoatMapN );
#endif`,SE=`#ifdef USE_CLEARCOATMAP
	uniform sampler2D clearcoatMap;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform sampler2D clearcoatNormalMap;
	uniform vec2 clearcoatNormalScale;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform sampler2D clearcoatRoughnessMap;
#endif`,ME=`#ifdef USE_IRIDESCENCEMAP
	uniform sampler2D iridescenceMap;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform sampler2D iridescenceThicknessMap;
#endif`,EE=`#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`,bE=`vec3 packNormalToRGB( const in vec3 normal ) {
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
}`,TE=`#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif`,AE=`vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
	mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
	mvPosition = instanceMatrix * mvPosition;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`,wE=`#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif`,RE=`#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif`,CE=`float roughnessFactor = roughness;
#ifdef USE_ROUGHNESSMAP
	vec4 texelRoughness = texture2D( roughnessMap, vRoughnessMapUv );
	roughnessFactor *= texelRoughness.g;
#endif`,PE=`#ifdef USE_ROUGHNESSMAP
	uniform sampler2D roughnessMap;
#endif`,DE=`#if NUM_SPOT_LIGHT_COORDS > 0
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
#endif`,LE=`#if NUM_SPOT_LIGHT_COORDS > 0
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
#endif`,UE=`#if ( defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 || NUM_POINT_LIGHT_SHADOWS > 0 ) ) || ( NUM_SPOT_LIGHT_COORDS > 0 )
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
#endif`,IE=`float getShadowMask() {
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
}`,OE=`#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x );
	mat4 boneMatY = getBoneMatrix( skinIndex.y );
	mat4 boneMatZ = getBoneMatrix( skinIndex.z );
	mat4 boneMatW = getBoneMatrix( skinIndex.w );
#endif`,NE=`#ifdef USE_SKINNING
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
#endif`,FE=`#ifdef USE_SKINNING
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 );
	vec4 skinned = vec4( 0.0 );
	skinned += boneMatX * skinVertex * skinWeight.x;
	skinned += boneMatY * skinVertex * skinWeight.y;
	skinned += boneMatZ * skinVertex * skinWeight.z;
	skinned += boneMatW * skinVertex * skinWeight.w;
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`,BE=`#ifdef USE_SKINNING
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
#endif`,zE=`float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif`,kE=`#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif`,HE=`#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif`,VE=`#ifndef saturate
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
vec3 CustomToneMapping( vec3 color ) { return color; }`,GE=`#ifdef USE_TRANSMISSION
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
#endif`,WE=`#ifdef USE_TRANSMISSION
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
#endif`,$E=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,XE=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,qE=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,jE=`#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
	vec4 worldPosition = vec4( transformed, 1.0 );
	#ifdef USE_BATCHING
		worldPosition = batchingMatrix * worldPosition;
	#endif
	#ifdef USE_INSTANCING
		worldPosition = instanceMatrix * worldPosition;
	#endif
	worldPosition = modelMatrix * worldPosition;
#endif`;const YE=`varying vec2 vUv;
uniform mat3 uvTransform;
void main() {
	vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`,KE=`uniform sampler2D t2D;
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
}`,ZE=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,JE=`#ifdef ENVMAP_TYPE_CUBE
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
}`,QE=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,eb=`uniform samplerCube tCube;
uniform float tFlip;
uniform float opacity;
varying vec3 vWorldDirection;
void main() {
	vec4 texColor = textureCube( tCube, vec3( tFlip * vWorldDirection.x, vWorldDirection.yz ) );
	gl_FragColor = texColor;
	gl_FragColor.a *= opacity;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,tb=`#include <common>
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
}`,nb=`#if DEPTH_PACKING == 3200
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
}`,ib=`#define DISTANCE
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
}`,rb=`#define DISTANCE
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
}`,sb=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
}`,ob=`uniform sampler2D tEquirect;
varying vec3 vWorldDirection;
#include <common>
void main() {
	vec3 direction = normalize( vWorldDirection );
	vec2 sampleUV = equirectUv( direction );
	gl_FragColor = texture2D( tEquirect, sampleUV );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,ab=`uniform float scale;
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
}`,lb=`uniform vec3 diffuse;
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
}`,cb=`#include <common>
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
}`,ub=`uniform vec3 diffuse;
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
}`,fb=`#define LAMBERT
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
}`,db=`#define LAMBERT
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
}`,hb=`#define MATCAP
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
}`,pb=`#define MATCAP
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
}`,mb=`#define NORMAL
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
}`,gb=`#define NORMAL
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
}`,_b=`#define PHONG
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
}`,vb=`#define PHONG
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
}`,xb=`#define STANDARD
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
}`,yb=`#define STANDARD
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
}`,Sb=`#define TOON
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
}`,Mb=`#define TOON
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
}`,Eb=`uniform float size;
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
}`,bb=`uniform vec3 diffuse;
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
}`,Tb=`#include <common>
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
}`,Ab=`uniform vec3 color;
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
}`,wb=`uniform float rotation;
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
}`,Rb=`uniform vec3 diffuse;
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
}`,Ze={alphahash_fragment:KS,alphahash_pars_fragment:ZS,alphamap_fragment:JS,alphamap_pars_fragment:QS,alphatest_fragment:eM,alphatest_pars_fragment:tM,aomap_fragment:nM,aomap_pars_fragment:iM,batching_pars_vertex:rM,batching_vertex:sM,begin_vertex:oM,beginnormal_vertex:aM,bsdfs:lM,iridescence_fragment:cM,bumpmap_pars_fragment:uM,clipping_planes_fragment:fM,clipping_planes_pars_fragment:dM,clipping_planes_pars_vertex:hM,clipping_planes_vertex:pM,color_fragment:mM,color_pars_fragment:gM,color_pars_vertex:_M,color_vertex:vM,common:xM,cube_uv_reflection_fragment:yM,defaultnormal_vertex:SM,displacementmap_pars_vertex:MM,displacementmap_vertex:EM,emissivemap_fragment:bM,emissivemap_pars_fragment:TM,colorspace_fragment:AM,colorspace_pars_fragment:wM,envmap_fragment:RM,envmap_common_pars_fragment:CM,envmap_pars_fragment:PM,envmap_pars_vertex:DM,envmap_physical_pars_fragment:VM,envmap_vertex:LM,fog_vertex:UM,fog_pars_vertex:IM,fog_fragment:OM,fog_pars_fragment:NM,gradientmap_pars_fragment:FM,lightmap_pars_fragment:BM,lights_lambert_fragment:zM,lights_lambert_pars_fragment:kM,lights_pars_begin:HM,lights_toon_fragment:GM,lights_toon_pars_fragment:WM,lights_phong_fragment:$M,lights_phong_pars_fragment:XM,lights_physical_fragment:qM,lights_physical_pars_fragment:jM,lights_fragment_begin:YM,lights_fragment_maps:KM,lights_fragment_end:ZM,logdepthbuf_fragment:JM,logdepthbuf_pars_fragment:QM,logdepthbuf_pars_vertex:eE,logdepthbuf_vertex:tE,map_fragment:nE,map_pars_fragment:iE,map_particle_fragment:rE,map_particle_pars_fragment:sE,metalnessmap_fragment:oE,metalnessmap_pars_fragment:aE,morphinstance_vertex:lE,morphcolor_vertex:cE,morphnormal_vertex:uE,morphtarget_pars_vertex:fE,morphtarget_vertex:dE,normal_fragment_begin:hE,normal_fragment_maps:pE,normal_pars_fragment:mE,normal_pars_vertex:gE,normal_vertex:_E,normalmap_pars_fragment:vE,clearcoat_normal_fragment_begin:xE,clearcoat_normal_fragment_maps:yE,clearcoat_pars_fragment:SE,iridescence_pars_fragment:ME,opaque_fragment:EE,packing:bE,premultiplied_alpha_fragment:TE,project_vertex:AE,dithering_fragment:wE,dithering_pars_fragment:RE,roughnessmap_fragment:CE,roughnessmap_pars_fragment:PE,shadowmap_pars_fragment:DE,shadowmap_pars_vertex:LE,shadowmap_vertex:UE,shadowmask_pars_fragment:IE,skinbase_vertex:OE,skinning_pars_vertex:NE,skinning_vertex:FE,skinnormal_vertex:BE,specularmap_fragment:zE,specularmap_pars_fragment:kE,tonemapping_fragment:HE,tonemapping_pars_fragment:VE,transmission_fragment:GE,transmission_pars_fragment:WE,uv_pars_fragment:$E,uv_pars_vertex:XE,uv_vertex:qE,worldpos_vertex:jE,background_vert:YE,background_frag:KE,backgroundCube_vert:ZE,backgroundCube_frag:JE,cube_vert:QE,cube_frag:eb,depth_vert:tb,depth_frag:nb,distanceRGBA_vert:ib,distanceRGBA_frag:rb,equirect_vert:sb,equirect_frag:ob,linedashed_vert:ab,linedashed_frag:lb,meshbasic_vert:cb,meshbasic_frag:ub,meshlambert_vert:fb,meshlambert_frag:db,meshmatcap_vert:hb,meshmatcap_frag:pb,meshnormal_vert:mb,meshnormal_frag:gb,meshphong_vert:_b,meshphong_frag:vb,meshphysical_vert:xb,meshphysical_frag:yb,meshtoon_vert:Sb,meshtoon_frag:Mb,points_vert:Eb,points_frag:bb,shadow_vert:Tb,shadow_frag:Ab,sprite_vert:wb,sprite_frag:Rb},Me={common:{diffuse:{value:new ft(16777215)},opacity:{value:1},map:{value:null},mapTransform:{value:new Ke},alphaMap:{value:null},alphaMapTransform:{value:new Ke},alphaTest:{value:0}},specularmap:{specularMap:{value:null},specularMapTransform:{value:new Ke}},envmap:{envMap:{value:null},envMapRotation:{value:new Ke},flipEnvMap:{value:-1},reflectivity:{value:1},ior:{value:1.5},refractionRatio:{value:.98}},aomap:{aoMap:{value:null},aoMapIntensity:{value:1},aoMapTransform:{value:new Ke}},lightmap:{lightMap:{value:null},lightMapIntensity:{value:1},lightMapTransform:{value:new Ke}},bumpmap:{bumpMap:{value:null},bumpMapTransform:{value:new Ke},bumpScale:{value:1}},normalmap:{normalMap:{value:null},normalMapTransform:{value:new Ke},normalScale:{value:new pt(1,1)}},displacementmap:{displacementMap:{value:null},displacementMapTransform:{value:new Ke},displacementScale:{value:1},displacementBias:{value:0}},emissivemap:{emissiveMap:{value:null},emissiveMapTransform:{value:new Ke}},metalnessmap:{metalnessMap:{value:null},metalnessMapTransform:{value:new Ke}},roughnessmap:{roughnessMap:{value:null},roughnessMapTransform:{value:new Ke}},gradientmap:{gradientMap:{value:null}},fog:{fogDensity:{value:25e-5},fogNear:{value:1},fogFar:{value:2e3},fogColor:{value:new ft(16777215)}},lights:{ambientLightColor:{value:[]},lightProbe:{value:[]},directionalLights:{value:[],properties:{direction:{},color:{}}},directionalLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},directionalShadowMap:{value:[]},directionalShadowMatrix:{value:[]},spotLights:{value:[],properties:{color:{},position:{},direction:{},distance:{},coneCos:{},penumbraCos:{},decay:{}}},spotLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},spotLightMap:{value:[]},spotShadowMap:{value:[]},spotLightMatrix:{value:[]},pointLights:{value:[],properties:{color:{},position:{},decay:{},distance:{}}},pointLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{},shadowCameraNear:{},shadowCameraFar:{}}},pointShadowMap:{value:[]},pointShadowMatrix:{value:[]},hemisphereLights:{value:[],properties:{direction:{},skyColor:{},groundColor:{}}},rectAreaLights:{value:[],properties:{color:{},position:{},width:{},height:{}}},ltc_1:{value:null},ltc_2:{value:null}},points:{diffuse:{value:new ft(16777215)},opacity:{value:1},size:{value:1},scale:{value:1},map:{value:null},alphaMap:{value:null},alphaMapTransform:{value:new Ke},alphaTest:{value:0},uvTransform:{value:new Ke}},sprite:{diffuse:{value:new ft(16777215)},opacity:{value:1},center:{value:new pt(.5,.5)},rotation:{value:0},map:{value:null},mapTransform:{value:new Ke},alphaMap:{value:null},alphaMapTransform:{value:new Ke},alphaTest:{value:0}}},Fn={basic:{uniforms:$t([Me.common,Me.specularmap,Me.envmap,Me.aomap,Me.lightmap,Me.fog]),vertexShader:Ze.meshbasic_vert,fragmentShader:Ze.meshbasic_frag},lambert:{uniforms:$t([Me.common,Me.specularmap,Me.envmap,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.fog,Me.lights,{emissive:{value:new ft(0)}}]),vertexShader:Ze.meshlambert_vert,fragmentShader:Ze.meshlambert_frag},phong:{uniforms:$t([Me.common,Me.specularmap,Me.envmap,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.fog,Me.lights,{emissive:{value:new ft(0)},specular:{value:new ft(1118481)},shininess:{value:30}}]),vertexShader:Ze.meshphong_vert,fragmentShader:Ze.meshphong_frag},standard:{uniforms:$t([Me.common,Me.envmap,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.roughnessmap,Me.metalnessmap,Me.fog,Me.lights,{emissive:{value:new ft(0)},roughness:{value:1},metalness:{value:0},envMapIntensity:{value:1}}]),vertexShader:Ze.meshphysical_vert,fragmentShader:Ze.meshphysical_frag},toon:{uniforms:$t([Me.common,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.gradientmap,Me.fog,Me.lights,{emissive:{value:new ft(0)}}]),vertexShader:Ze.meshtoon_vert,fragmentShader:Ze.meshtoon_frag},matcap:{uniforms:$t([Me.common,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.fog,{matcap:{value:null}}]),vertexShader:Ze.meshmatcap_vert,fragmentShader:Ze.meshmatcap_frag},points:{uniforms:$t([Me.points,Me.fog]),vertexShader:Ze.points_vert,fragmentShader:Ze.points_frag},dashed:{uniforms:$t([Me.common,Me.fog,{scale:{value:1},dashSize:{value:1},totalSize:{value:2}}]),vertexShader:Ze.linedashed_vert,fragmentShader:Ze.linedashed_frag},depth:{uniforms:$t([Me.common,Me.displacementmap]),vertexShader:Ze.depth_vert,fragmentShader:Ze.depth_frag},normal:{uniforms:$t([Me.common,Me.bumpmap,Me.normalmap,Me.displacementmap,{opacity:{value:1}}]),vertexShader:Ze.meshnormal_vert,fragmentShader:Ze.meshnormal_frag},sprite:{uniforms:$t([Me.sprite,Me.fog]),vertexShader:Ze.sprite_vert,fragmentShader:Ze.sprite_frag},background:{uniforms:{uvTransform:{value:new Ke},t2D:{value:null},backgroundIntensity:{value:1}},vertexShader:Ze.background_vert,fragmentShader:Ze.background_frag},backgroundCube:{uniforms:{envMap:{value:null},flipEnvMap:{value:-1},backgroundBlurriness:{value:0},backgroundIntensity:{value:1},backgroundRotation:{value:new Ke}},vertexShader:Ze.backgroundCube_vert,fragmentShader:Ze.backgroundCube_frag},cube:{uniforms:{tCube:{value:null},tFlip:{value:-1},opacity:{value:1}},vertexShader:Ze.cube_vert,fragmentShader:Ze.cube_frag},equirect:{uniforms:{tEquirect:{value:null}},vertexShader:Ze.equirect_vert,fragmentShader:Ze.equirect_frag},distanceRGBA:{uniforms:$t([Me.common,Me.displacementmap,{referencePosition:{value:new q},nearDistance:{value:1},farDistance:{value:1e3}}]),vertexShader:Ze.distanceRGBA_vert,fragmentShader:Ze.distanceRGBA_frag},shadow:{uniforms:$t([Me.lights,Me.fog,{color:{value:new ft(0)},opacity:{value:1}}]),vertexShader:Ze.shadow_vert,fragmentShader:Ze.shadow_frag}};Fn.physical={uniforms:$t([Fn.standard.uniforms,{clearcoat:{value:0},clearcoatMap:{value:null},clearcoatMapTransform:{value:new Ke},clearcoatNormalMap:{value:null},clearcoatNormalMapTransform:{value:new Ke},clearcoatNormalScale:{value:new pt(1,1)},clearcoatRoughness:{value:0},clearcoatRoughnessMap:{value:null},clearcoatRoughnessMapTransform:{value:new Ke},dispersion:{value:0},iridescence:{value:0},iridescenceMap:{value:null},iridescenceMapTransform:{value:new Ke},iridescenceIOR:{value:1.3},iridescenceThicknessMinimum:{value:100},iridescenceThicknessMaximum:{value:400},iridescenceThicknessMap:{value:null},iridescenceThicknessMapTransform:{value:new Ke},sheen:{value:0},sheenColor:{value:new ft(0)},sheenColorMap:{value:null},sheenColorMapTransform:{value:new Ke},sheenRoughness:{value:1},sheenRoughnessMap:{value:null},sheenRoughnessMapTransform:{value:new Ke},transmission:{value:0},transmissionMap:{value:null},transmissionMapTransform:{value:new Ke},transmissionSamplerSize:{value:new pt},transmissionSamplerMap:{value:null},thickness:{value:0},thicknessMap:{value:null},thicknessMapTransform:{value:new Ke},attenuationDistance:{value:0},attenuationColor:{value:new ft(0)},specularColor:{value:new ft(1,1,1)},specularColorMap:{value:null},specularColorMapTransform:{value:new Ke},specularIntensity:{value:1},specularIntensityMap:{value:null},specularIntensityMapTransform:{value:new Ke},anisotropyVector:{value:new pt},anisotropyMap:{value:null},anisotropyMapTransform:{value:new Ke}}]),vertexShader:Ze.meshphysical_vert,fragmentShader:Ze.meshphysical_frag};const zo={r:0,b:0,g:0},Qi=new vi,Cb=new Pt;function Pb(t,e,n,i,r,s,o){const a=new ft(0);let l=s===!0?0:1,c,u,f=null,d=0,p=null;function g(S){let y=S.isScene===!0?S.background:null;return y&&y.isTexture&&(y=(S.backgroundBlurriness>0?n:e).get(y)),y}function x(S){let y=!1;const _=g(S);_===null?h(a,l):_&&_.isColor&&(h(_,1),y=!0);const O=t.xr.getEnvironmentBlendMode();O==="additive"?i.buffers.color.setClear(0,0,0,1,o):O==="alpha-blend"&&i.buffers.color.setClear(0,0,0,0,o),(t.autoClear||y)&&(i.buffers.depth.setTest(!0),i.buffers.depth.setMask(!0),i.buffers.color.setMask(!0),t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil))}function m(S,y){const _=g(y);_&&(_.isCubeTexture||_.mapping===Oa)?(u===void 0&&(u=new kn(new fo(1,1,1),new Gi({name:"BackgroundCubeMaterial",uniforms:ns(Fn.backgroundCube.uniforms),vertexShader:Fn.backgroundCube.vertexShader,fragmentShader:Fn.backgroundCube.fragmentShader,side:en,depthTest:!1,depthWrite:!1,fog:!1})),u.geometry.deleteAttribute("normal"),u.geometry.deleteAttribute("uv"),u.onBeforeRender=function(O,R,D){this.matrixWorld.copyPosition(D.matrixWorld)},Object.defineProperty(u.material,"envMap",{get:function(){return this.uniforms.envMap.value}}),r.update(u)),Qi.copy(y.backgroundRotation),Qi.x*=-1,Qi.y*=-1,Qi.z*=-1,_.isCubeTexture&&_.isRenderTargetTexture===!1&&(Qi.y*=-1,Qi.z*=-1),u.material.uniforms.envMap.value=_,u.material.uniforms.flipEnvMap.value=_.isCubeTexture&&_.isRenderTargetTexture===!1?-1:1,u.material.uniforms.backgroundBlurriness.value=y.backgroundBlurriness,u.material.uniforms.backgroundIntensity.value=y.backgroundIntensity,u.material.uniforms.backgroundRotation.value.setFromMatrix4(Cb.makeRotationFromEuler(Qi)),u.material.toneMapped=it.getTransfer(_.colorSpace)!==ct,(f!==_||d!==_.version||p!==t.toneMapping)&&(u.material.needsUpdate=!0,f=_,d=_.version,p=t.toneMapping),u.layers.enableAll(),S.unshift(u,u.geometry,u.material,0,0,null)):_&&_.isTexture&&(c===void 0&&(c=new kn(new Ba(2,2),new Gi({name:"BackgroundMaterial",uniforms:ns(Fn.background.uniforms),vertexShader:Fn.background.vertexShader,fragmentShader:Fn.background.fragmentShader,side:Vi,depthTest:!1,depthWrite:!1,fog:!1})),c.geometry.deleteAttribute("normal"),Object.defineProperty(c.material,"map",{get:function(){return this.uniforms.t2D.value}}),r.update(c)),c.material.uniforms.t2D.value=_,c.material.uniforms.backgroundIntensity.value=y.backgroundIntensity,c.material.toneMapped=it.getTransfer(_.colorSpace)!==ct,_.matrixAutoUpdate===!0&&_.updateMatrix(),c.material.uniforms.uvTransform.value.copy(_.matrix),(f!==_||d!==_.version||p!==t.toneMapping)&&(c.material.needsUpdate=!0,f=_,d=_.version,p=t.toneMapping),c.layers.enableAll(),S.unshift(c,c.geometry,c.material,0,0,null))}function h(S,y){S.getRGB(zo,Xm(t)),i.buffers.color.setClear(zo.r,zo.g,zo.b,y,o)}return{getClearColor:function(){return a},setClearColor:function(S,y=1){a.set(S),l=y,h(a,l)},getClearAlpha:function(){return l},setClearAlpha:function(S){l=S,h(a,l)},render:x,addToRenderList:m}}function Db(t,e){const n=t.getParameter(t.MAX_VERTEX_ATTRIBS),i={},r=d(null);let s=r,o=!1;function a(b,L,Q,$,ae){let le=!1;const J=f($,Q,L);s!==J&&(s=J,c(s.object)),le=p(b,$,Q,ae),le&&g(b,$,Q,ae),ae!==null&&e.update(ae,t.ELEMENT_ARRAY_BUFFER),(le||o)&&(o=!1,_(b,L,Q,$),ae!==null&&t.bindBuffer(t.ELEMENT_ARRAY_BUFFER,e.get(ae).buffer))}function l(){return t.createVertexArray()}function c(b){return t.bindVertexArray(b)}function u(b){return t.deleteVertexArray(b)}function f(b,L,Q){const $=Q.wireframe===!0;let ae=i[b.id];ae===void 0&&(ae={},i[b.id]=ae);let le=ae[L.id];le===void 0&&(le={},ae[L.id]=le);let J=le[$];return J===void 0&&(J=d(l()),le[$]=J),J}function d(b){const L=[],Q=[],$=[];for(let ae=0;ae<n;ae++)L[ae]=0,Q[ae]=0,$[ae]=0;return{geometry:null,program:null,wireframe:!1,newAttributes:L,enabledAttributes:Q,attributeDivisors:$,object:b,attributes:{},index:null}}function p(b,L,Q,$){const ae=s.attributes,le=L.attributes;let J=0;const te=Q.getAttributes();for(const G in te)if(te[G].location>=0){const Se=ae[G];let De=le[G];if(De===void 0&&(G==="instanceMatrix"&&b.instanceMatrix&&(De=b.instanceMatrix),G==="instanceColor"&&b.instanceColor&&(De=b.instanceColor)),Se===void 0||Se.attribute!==De||De&&Se.data!==De.data)return!0;J++}return s.attributesNum!==J||s.index!==$}function g(b,L,Q,$){const ae={},le=L.attributes;let J=0;const te=Q.getAttributes();for(const G in te)if(te[G].location>=0){let Se=le[G];Se===void 0&&(G==="instanceMatrix"&&b.instanceMatrix&&(Se=b.instanceMatrix),G==="instanceColor"&&b.instanceColor&&(Se=b.instanceColor));const De={};De.attribute=Se,Se&&Se.data&&(De.data=Se.data),ae[G]=De,J++}s.attributes=ae,s.attributesNum=J,s.index=$}function x(){const b=s.newAttributes;for(let L=0,Q=b.length;L<Q;L++)b[L]=0}function m(b){h(b,0)}function h(b,L){const Q=s.newAttributes,$=s.enabledAttributes,ae=s.attributeDivisors;Q[b]=1,$[b]===0&&(t.enableVertexAttribArray(b),$[b]=1),ae[b]!==L&&(t.vertexAttribDivisor(b,L),ae[b]=L)}function S(){const b=s.newAttributes,L=s.enabledAttributes;for(let Q=0,$=L.length;Q<$;Q++)L[Q]!==b[Q]&&(t.disableVertexAttribArray(Q),L[Q]=0)}function y(b,L,Q,$,ae,le,J){J===!0?t.vertexAttribIPointer(b,L,Q,ae,le):t.vertexAttribPointer(b,L,Q,$,ae,le)}function _(b,L,Q,$){x();const ae=$.attributes,le=Q.getAttributes(),J=L.defaultAttributeValues;for(const te in le){const G=le[te];if(G.location>=0){let _e=ae[te];if(_e===void 0&&(te==="instanceMatrix"&&b.instanceMatrix&&(_e=b.instanceMatrix),te==="instanceColor"&&b.instanceColor&&(_e=b.instanceColor)),_e!==void 0){const Se=_e.normalized,De=_e.itemSize,Be=e.get(_e);if(Be===void 0)continue;const Je=Be.buffer,ee=Be.type,pe=Be.bytesPerElement,Ae=ee===t.INT||ee===t.UNSIGNED_INT||_e.gpuType===Au;if(_e.isInterleavedBufferAttribute){const ye=_e.data,Fe=ye.stride,ze=_e.offset;if(ye.isInstancedInterleavedBuffer){for(let Pe=0;Pe<G.locationSize;Pe++)h(G.location+Pe,ye.meshPerAttribute);b.isInstancedMesh!==!0&&$._maxInstanceCount===void 0&&($._maxInstanceCount=ye.meshPerAttribute*ye.count)}else for(let Pe=0;Pe<G.locationSize;Pe++)m(G.location+Pe);t.bindBuffer(t.ARRAY_BUFFER,Je);for(let Pe=0;Pe<G.locationSize;Pe++)y(G.location+Pe,De/G.locationSize,ee,Se,Fe*pe,(ze+De/G.locationSize*Pe)*pe,Ae)}else{if(_e.isInstancedBufferAttribute){for(let ye=0;ye<G.locationSize;ye++)h(G.location+ye,_e.meshPerAttribute);b.isInstancedMesh!==!0&&$._maxInstanceCount===void 0&&($._maxInstanceCount=_e.meshPerAttribute*_e.count)}else for(let ye=0;ye<G.locationSize;ye++)m(G.location+ye);t.bindBuffer(t.ARRAY_BUFFER,Je);for(let ye=0;ye<G.locationSize;ye++)y(G.location+ye,De/G.locationSize,ee,Se,De*pe,De/G.locationSize*ye*pe,Ae)}}else if(J!==void 0){const Se=J[te];if(Se!==void 0)switch(Se.length){case 2:t.vertexAttrib2fv(G.location,Se);break;case 3:t.vertexAttrib3fv(G.location,Se);break;case 4:t.vertexAttrib4fv(G.location,Se);break;default:t.vertexAttrib1fv(G.location,Se)}}}}S()}function O(){I();for(const b in i){const L=i[b];for(const Q in L){const $=L[Q];for(const ae in $)u($[ae].object),delete $[ae];delete L[Q]}delete i[b]}}function R(b){if(i[b.id]===void 0)return;const L=i[b.id];for(const Q in L){const $=L[Q];for(const ae in $)u($[ae].object),delete $[ae];delete L[Q]}delete i[b.id]}function D(b){for(const L in i){const Q=i[L];if(Q[b.id]===void 0)continue;const $=Q[b.id];for(const ae in $)u($[ae].object),delete $[ae];delete Q[b.id]}}function I(){T(),o=!0,s!==r&&(s=r,c(s.object))}function T(){r.geometry=null,r.program=null,r.wireframe=!1}return{setup:a,reset:I,resetDefaultState:T,dispose:O,releaseStatesOfGeometry:R,releaseStatesOfProgram:D,initAttributes:x,enableAttribute:m,disableUnusedAttributes:S}}function Lb(t,e,n){let i;function r(c){i=c}function s(c,u){t.drawArrays(i,c,u),n.update(u,i,1)}function o(c,u,f){f!==0&&(t.drawArraysInstanced(i,c,u,f),n.update(u,i,f))}function a(c,u,f){if(f===0)return;e.get("WEBGL_multi_draw").multiDrawArraysWEBGL(i,c,0,u,0,f);let p=0;for(let g=0;g<f;g++)p+=u[g];n.update(p,i,1)}function l(c,u,f,d){if(f===0)return;const p=e.get("WEBGL_multi_draw");if(p===null)for(let g=0;g<c.length;g++)o(c[g],u[g],d[g]);else{p.multiDrawArraysInstancedWEBGL(i,c,0,u,0,d,0,f);let g=0;for(let x=0;x<f;x++)g+=u[x]*d[x];n.update(g,i,1)}}this.setMode=r,this.render=s,this.renderInstances=o,this.renderMultiDraw=a,this.renderMultiDrawInstances=l}function Ub(t,e,n,i){let r;function s(){if(r!==void 0)return r;if(e.has("EXT_texture_filter_anisotropic")===!0){const D=e.get("EXT_texture_filter_anisotropic");r=t.getParameter(D.MAX_TEXTURE_MAX_ANISOTROPY_EXT)}else r=0;return r}function o(D){return!(D!==bn&&i.convert(D)!==t.getParameter(t.IMPLEMENTATION_COLOR_READ_FORMAT))}function a(D){const I=D===ao&&(e.has("EXT_color_buffer_half_float")||e.has("EXT_color_buffer_float"));return!(D!==_i&&i.convert(D)!==t.getParameter(t.IMPLEMENTATION_COLOR_READ_TYPE)&&D!==li&&!I)}function l(D){if(D==="highp"){if(t.getShaderPrecisionFormat(t.VERTEX_SHADER,t.HIGH_FLOAT).precision>0&&t.getShaderPrecisionFormat(t.FRAGMENT_SHADER,t.HIGH_FLOAT).precision>0)return"highp";D="mediump"}return D==="mediump"&&t.getShaderPrecisionFormat(t.VERTEX_SHADER,t.MEDIUM_FLOAT).precision>0&&t.getShaderPrecisionFormat(t.FRAGMENT_SHADER,t.MEDIUM_FLOAT).precision>0?"mediump":"lowp"}let c=n.precision!==void 0?n.precision:"highp";const u=l(c);u!==c&&(console.warn("THREE.WebGLRenderer:",c,"not supported, using",u,"instead."),c=u);const f=n.logarithmicDepthBuffer===!0,d=n.reverseDepthBuffer===!0&&e.has("EXT_clip_control"),p=t.getParameter(t.MAX_TEXTURE_IMAGE_UNITS),g=t.getParameter(t.MAX_VERTEX_TEXTURE_IMAGE_UNITS),x=t.getParameter(t.MAX_TEXTURE_SIZE),m=t.getParameter(t.MAX_CUBE_MAP_TEXTURE_SIZE),h=t.getParameter(t.MAX_VERTEX_ATTRIBS),S=t.getParameter(t.MAX_VERTEX_UNIFORM_VECTORS),y=t.getParameter(t.MAX_VARYING_VECTORS),_=t.getParameter(t.MAX_FRAGMENT_UNIFORM_VECTORS),O=g>0,R=t.getParameter(t.MAX_SAMPLES);return{isWebGL2:!0,getMaxAnisotropy:s,getMaxPrecision:l,textureFormatReadable:o,textureTypeReadable:a,precision:c,logarithmicDepthBuffer:f,reverseDepthBuffer:d,maxTextures:p,maxVertexTextures:g,maxTextureSize:x,maxCubemapSize:m,maxAttributes:h,maxVertexUniforms:S,maxVaryings:y,maxFragmentUniforms:_,vertexTextures:O,maxSamples:R}}function Ib(t){const e=this;let n=null,i=0,r=!1,s=!1;const o=new nr,a=new Ke,l={value:null,needsUpdate:!1};this.uniform=l,this.numPlanes=0,this.numIntersection=0,this.init=function(f,d){const p=f.length!==0||d||i!==0||r;return r=d,i=f.length,p},this.beginShadows=function(){s=!0,u(null)},this.endShadows=function(){s=!1},this.setGlobalState=function(f,d){n=u(f,d,0)},this.setState=function(f,d,p){const g=f.clippingPlanes,x=f.clipIntersection,m=f.clipShadows,h=t.get(f);if(!r||g===null||g.length===0||s&&!m)s?u(null):c();else{const S=s?0:i,y=S*4;let _=h.clippingState||null;l.value=_,_=u(g,d,y,p);for(let O=0;O!==y;++O)_[O]=n[O];h.clippingState=_,this.numIntersection=x?this.numPlanes:0,this.numPlanes+=S}};function c(){l.value!==n&&(l.value=n,l.needsUpdate=i>0),e.numPlanes=i,e.numIntersection=0}function u(f,d,p,g){const x=f!==null?f.length:0;let m=null;if(x!==0){if(m=l.value,g!==!0||m===null){const h=p+x*4,S=d.matrixWorldInverse;a.getNormalMatrix(S),(m===null||m.length<h)&&(m=new Float32Array(h));for(let y=0,_=p;y!==x;++y,_+=4)o.copy(f[y]).applyMatrix4(S,a),o.normal.toArray(m,_),m[_+3]=o.constant}l.value=m,l.needsUpdate=!0}return e.numPlanes=x,e.numIntersection=0,m}}function Ob(t){let e=new WeakMap;function n(o,a){return a===xc?o.mapping=Jr:a===yc&&(o.mapping=Qr),o}function i(o){if(o&&o.isTexture){const a=o.mapping;if(a===xc||a===yc)if(e.has(o)){const l=e.get(o).texture;return n(l,o.mapping)}else{const l=o.image;if(l&&l.height>0){const c=new XS(l.height);return c.fromEquirectangularTexture(t,o),e.set(o,c),o.addEventListener("dispose",r),n(c.texture,o.mapping)}else return null}}return o}function r(o){const a=o.target;a.removeEventListener("dispose",r);const l=e.get(a);l!==void 0&&(e.delete(a),l.dispose())}function s(){e=new WeakMap}return{get:i,dispose:s}}class Nb extends qm{constructor(e=-1,n=1,i=1,r=-1,s=.1,o=2e3){super(),this.isOrthographicCamera=!0,this.type="OrthographicCamera",this.zoom=1,this.view=null,this.left=e,this.right=n,this.top=i,this.bottom=r,this.near=s,this.far=o,this.updateProjectionMatrix()}copy(e,n){return super.copy(e,n),this.left=e.left,this.right=e.right,this.top=e.top,this.bottom=e.bottom,this.near=e.near,this.far=e.far,this.zoom=e.zoom,this.view=e.view===null?null:Object.assign({},e.view),this}setViewOffset(e,n,i,r,s,o){this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=n,this.view.offsetX=i,this.view.offsetY=r,this.view.width=s,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=(this.right-this.left)/(2*this.zoom),n=(this.top-this.bottom)/(2*this.zoom),i=(this.right+this.left)/2,r=(this.top+this.bottom)/2;let s=i-e,o=i+e,a=r+n,l=r-n;if(this.view!==null&&this.view.enabled){const c=(this.right-this.left)/this.view.fullWidth/this.zoom,u=(this.top-this.bottom)/this.view.fullHeight/this.zoom;s+=c*this.view.offsetX,o=s+c*this.view.width,a-=u*this.view.offsetY,l=a-u*this.view.height}this.projectionMatrix.makeOrthographic(s,o,a,l,this.near,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const n=super.toJSON(e);return n.object.zoom=this.zoom,n.object.left=this.left,n.object.right=this.right,n.object.top=this.top,n.object.bottom=this.bottom,n.object.near=this.near,n.object.far=this.far,this.view!==null&&(n.object.view=Object.assign({},this.view)),n}}const Gr=4,Od=[.125,.215,.35,.446,.526,.582],or=20,Il=new Nb,Nd=new ft;let Ol=null,Nl=0,Fl=0,Bl=!1;const ir=(1+Math.sqrt(5))/2,kr=1/ir,Fd=[new q(-ir,kr,0),new q(ir,kr,0),new q(-kr,0,ir),new q(kr,0,ir),new q(0,ir,-kr),new q(0,ir,kr),new q(-1,1,-1),new q(1,1,-1),new q(-1,1,1),new q(1,1,1)];class Bd{constructor(e){this._renderer=e,this._pingPongRenderTarget=null,this._lodMax=0,this._cubeSize=0,this._lodPlanes=[],this._sizeLods=[],this._sigmas=[],this._blurMaterial=null,this._cubemapMaterial=null,this._equirectMaterial=null,this._compileMaterial(this._blurMaterial)}fromScene(e,n=0,i=.1,r=100){Ol=this._renderer.getRenderTarget(),Nl=this._renderer.getActiveCubeFace(),Fl=this._renderer.getActiveMipmapLevel(),Bl=this._renderer.xr.enabled,this._renderer.xr.enabled=!1,this._setSize(256);const s=this._allocateTargets();return s.depthBuffer=!0,this._sceneToCubeUV(e,i,r,s),n>0&&this._blur(s,0,0,n),this._applyPMREM(s),this._cleanup(s),s}fromEquirectangular(e,n=null){return this._fromTexture(e,n)}fromCubemap(e,n=null){return this._fromTexture(e,n)}compileCubemapShader(){this._cubemapMaterial===null&&(this._cubemapMaterial=Hd(),this._compileMaterial(this._cubemapMaterial))}compileEquirectangularShader(){this._equirectMaterial===null&&(this._equirectMaterial=kd(),this._compileMaterial(this._equirectMaterial))}dispose(){this._dispose(),this._cubemapMaterial!==null&&this._cubemapMaterial.dispose(),this._equirectMaterial!==null&&this._equirectMaterial.dispose()}_setSize(e){this._lodMax=Math.floor(Math.log2(e)),this._cubeSize=Math.pow(2,this._lodMax)}_dispose(){this._blurMaterial!==null&&this._blurMaterial.dispose(),this._pingPongRenderTarget!==null&&this._pingPongRenderTarget.dispose();for(let e=0;e<this._lodPlanes.length;e++)this._lodPlanes[e].dispose()}_cleanup(e){this._renderer.setRenderTarget(Ol,Nl,Fl),this._renderer.xr.enabled=Bl,e.scissorTest=!1,ko(e,0,0,e.width,e.height)}_fromTexture(e,n){e.mapping===Jr||e.mapping===Qr?this._setSize(e.image.length===0?16:e.image[0].width||e.image[0].image.width):this._setSize(e.image.width/4),Ol=this._renderer.getRenderTarget(),Nl=this._renderer.getActiveCubeFace(),Fl=this._renderer.getActiveMipmapLevel(),Bl=this._renderer.xr.enabled,this._renderer.xr.enabled=!1;const i=n||this._allocateTargets();return this._textureToCubeUV(e,i),this._applyPMREM(i),this._cleanup(i),i}_allocateTargets(){const e=3*Math.max(this._cubeSize,112),n=4*this._cubeSize,i={magFilter:zn,minFilter:zn,generateMipmaps:!1,type:ao,format:bn,colorSpace:cs,depthBuffer:!1},r=zd(e,n,i);if(this._pingPongRenderTarget===null||this._pingPongRenderTarget.width!==e||this._pingPongRenderTarget.height!==n){this._pingPongRenderTarget!==null&&this._dispose(),this._pingPongRenderTarget=zd(e,n,i);const{_lodMax:s}=this;({sizeLods:this._sizeLods,lodPlanes:this._lodPlanes,sigmas:this._sigmas}=Fb(s)),this._blurMaterial=Bb(s,e,n)}return r}_compileMaterial(e){const n=new kn(this._lodPlanes[0],e);this._renderer.compile(n,Il)}_sceneToCubeUV(e,n,i,r){const a=new pn(90,1,n,i),l=[1,-1,1,1,1,1],c=[1,1,1,-1,-1,-1],u=this._renderer,f=u.autoClear,d=u.toneMapping;u.getClearColor(Nd),u.toneMapping=Bi,u.autoClear=!1;const p=new Uu({name:"PMREM.Background",side:en,depthWrite:!1,depthTest:!1}),g=new kn(new fo,p);let x=!1;const m=e.background;m?m.isColor&&(p.color.copy(m),e.background=null,x=!0):(p.color.copy(Nd),x=!0);for(let h=0;h<6;h++){const S=h%3;S===0?(a.up.set(0,l[h],0),a.lookAt(c[h],0,0)):S===1?(a.up.set(0,0,l[h]),a.lookAt(0,c[h],0)):(a.up.set(0,l[h],0),a.lookAt(0,0,c[h]));const y=this._cubeSize;ko(r,S*y,h>2?y:0,y,y),u.setRenderTarget(r),x&&u.render(g,a),u.render(e,a)}g.geometry.dispose(),g.material.dispose(),u.toneMapping=d,u.autoClear=f,e.background=m}_textureToCubeUV(e,n){const i=this._renderer,r=e.mapping===Jr||e.mapping===Qr;r?(this._cubemapMaterial===null&&(this._cubemapMaterial=Hd()),this._cubemapMaterial.uniforms.flipEnvMap.value=e.isRenderTargetTexture===!1?-1:1):this._equirectMaterial===null&&(this._equirectMaterial=kd());const s=r?this._cubemapMaterial:this._equirectMaterial,o=new kn(this._lodPlanes[0],s),a=s.uniforms;a.envMap.value=e;const l=this._cubeSize;ko(n,0,0,3*l,2*l),i.setRenderTarget(n),i.render(o,Il)}_applyPMREM(e){const n=this._renderer,i=n.autoClear;n.autoClear=!1;const r=this._lodPlanes.length;for(let s=1;s<r;s++){const o=Math.sqrt(this._sigmas[s]*this._sigmas[s]-this._sigmas[s-1]*this._sigmas[s-1]),a=Fd[(r-s-1)%Fd.length];this._blur(e,s-1,s,o,a)}n.autoClear=i}_blur(e,n,i,r,s){const o=this._pingPongRenderTarget;this._halfBlur(e,o,n,i,r,"latitudinal",s),this._halfBlur(o,e,i,i,r,"longitudinal",s)}_halfBlur(e,n,i,r,s,o,a){const l=this._renderer,c=this._blurMaterial;o!=="latitudinal"&&o!=="longitudinal"&&console.error("blur direction must be either latitudinal or longitudinal!");const u=3,f=new kn(this._lodPlanes[r],c),d=c.uniforms,p=this._sizeLods[i]-1,g=isFinite(s)?Math.PI/(2*p):2*Math.PI/(2*or-1),x=s/g,m=isFinite(s)?1+Math.floor(u*x):or;m>or&&console.warn(`sigmaRadians, ${s}, is too large and will clip, as it requested ${m} samples when the maximum is set to ${or}`);const h=[];let S=0;for(let D=0;D<or;++D){const I=D/x,T=Math.exp(-I*I/2);h.push(T),D===0?S+=T:D<m&&(S+=2*T)}for(let D=0;D<h.length;D++)h[D]=h[D]/S;d.envMap.value=e.texture,d.samples.value=m,d.weights.value=h,d.latitudinal.value=o==="latitudinal",a&&(d.poleAxis.value=a);const{_lodMax:y}=this;d.dTheta.value=g,d.mipInt.value=y-i;const _=this._sizeLods[r],O=3*_*(r>y-Gr?r-y+Gr:0),R=4*(this._cubeSize-_);ko(n,O,R,3*_,2*_),l.setRenderTarget(n),l.render(f,Il)}}function Fb(t){const e=[],n=[],i=[];let r=t;const s=t-Gr+1+Od.length;for(let o=0;o<s;o++){const a=Math.pow(2,r);n.push(a);let l=1/a;o>t-Gr?l=Od[o-t+Gr-1]:o===0&&(l=0),i.push(l);const c=1/(a-2),u=-c,f=1+c,d=[u,u,f,u,f,f,u,u,f,f,u,f],p=6,g=6,x=3,m=2,h=1,S=new Float32Array(x*g*p),y=new Float32Array(m*g*p),_=new Float32Array(h*g*p);for(let R=0;R<p;R++){const D=R%3*2/3-1,I=R>2?0:-1,T=[D,I,0,D+2/3,I,0,D+2/3,I+1,0,D,I,0,D+2/3,I+1,0,D,I+1,0];S.set(T,x*g*R),y.set(d,m*g*R);const b=[R,R,R,R,R,R];_.set(b,h*g*R)}const O=new $i;O.setAttribute("position",new Vn(S,x)),O.setAttribute("uv",new Vn(y,m)),O.setAttribute("faceIndex",new Vn(_,h)),e.push(O),r>Gr&&r--}return{lodPlanes:e,sizeLods:n,sigmas:i}}function zd(t,e,n){const i=new yr(t,e,n);return i.texture.mapping=Oa,i.texture.name="PMREM.cubeUv",i.scissorTest=!0,i}function ko(t,e,n,i,r){t.viewport.set(e,n,i,r),t.scissor.set(e,n,i,r)}function Bb(t,e,n){const i=new Float32Array(or),r=new q(0,1,0);return new Gi({name:"SphericalGaussianBlur",defines:{n:or,CUBEUV_TEXEL_WIDTH:1/e,CUBEUV_TEXEL_HEIGHT:1/n,CUBEUV_MAX_MIP:`${t}.0`},uniforms:{envMap:{value:null},samples:{value:1},weights:{value:i},latitudinal:{value:!1},dTheta:{value:0},mipInt:{value:0},poleAxis:{value:r}},vertexShader:Iu(),fragmentShader:`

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
		`,blending:Fi,depthTest:!1,depthWrite:!1})}function kd(){return new Gi({name:"EquirectangularToCubeUV",uniforms:{envMap:{value:null}},vertexShader:Iu(),fragmentShader:`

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
		`,blending:Fi,depthTest:!1,depthWrite:!1})}function Hd(){return new Gi({name:"CubemapToCubeUV",uniforms:{envMap:{value:null},flipEnvMap:{value:-1}},vertexShader:Iu(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			uniform float flipEnvMap;

			varying vec3 vOutputDirection;

			uniform samplerCube envMap;

			void main() {

				gl_FragColor = textureCube( envMap, vec3( flipEnvMap * vOutputDirection.x, vOutputDirection.yz ) );

			}
		`,blending:Fi,depthTest:!1,depthWrite:!1})}function Iu(){return`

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
	`}function zb(t){let e=new WeakMap,n=null;function i(a){if(a&&a.isTexture){const l=a.mapping,c=l===xc||l===yc,u=l===Jr||l===Qr;if(c||u){let f=e.get(a);const d=f!==void 0?f.texture.pmremVersion:0;if(a.isRenderTargetTexture&&a.pmremVersion!==d)return n===null&&(n=new Bd(t)),f=c?n.fromEquirectangular(a,f):n.fromCubemap(a,f),f.texture.pmremVersion=a.pmremVersion,e.set(a,f),f.texture;if(f!==void 0)return f.texture;{const p=a.image;return c&&p&&p.height>0||u&&p&&r(p)?(n===null&&(n=new Bd(t)),f=c?n.fromEquirectangular(a):n.fromCubemap(a),f.texture.pmremVersion=a.pmremVersion,e.set(a,f),a.addEventListener("dispose",s),f.texture):null}}}return a}function r(a){let l=0;const c=6;for(let u=0;u<c;u++)a[u]!==void 0&&l++;return l===c}function s(a){const l=a.target;l.removeEventListener("dispose",s);const c=e.get(l);c!==void 0&&(e.delete(l),c.dispose())}function o(){e=new WeakMap,n!==null&&(n.dispose(),n=null)}return{get:i,dispose:o}}function kb(t){const e={};function n(i){if(e[i]!==void 0)return e[i];let r;switch(i){case"WEBGL_depth_texture":r=t.getExtension("WEBGL_depth_texture")||t.getExtension("MOZ_WEBGL_depth_texture")||t.getExtension("WEBKIT_WEBGL_depth_texture");break;case"EXT_texture_filter_anisotropic":r=t.getExtension("EXT_texture_filter_anisotropic")||t.getExtension("MOZ_EXT_texture_filter_anisotropic")||t.getExtension("WEBKIT_EXT_texture_filter_anisotropic");break;case"WEBGL_compressed_texture_s3tc":r=t.getExtension("WEBGL_compressed_texture_s3tc")||t.getExtension("MOZ_WEBGL_compressed_texture_s3tc")||t.getExtension("WEBKIT_WEBGL_compressed_texture_s3tc");break;case"WEBGL_compressed_texture_pvrtc":r=t.getExtension("WEBGL_compressed_texture_pvrtc")||t.getExtension("WEBKIT_WEBGL_compressed_texture_pvrtc");break;default:r=t.getExtension(i)}return e[i]=r,r}return{has:function(i){return n(i)!==null},init:function(){n("EXT_color_buffer_float"),n("WEBGL_clip_cull_distance"),n("OES_texture_float_linear"),n("EXT_color_buffer_half_float"),n("WEBGL_multisampled_render_to_texture"),n("WEBGL_render_shared_exponent")},get:function(i){const r=n(i);return r===null&&Ds("THREE.WebGLRenderer: "+i+" extension not supported."),r}}}function Hb(t,e,n,i){const r={},s=new WeakMap;function o(f){const d=f.target;d.index!==null&&e.remove(d.index);for(const g in d.attributes)e.remove(d.attributes[g]);for(const g in d.morphAttributes){const x=d.morphAttributes[g];for(let m=0,h=x.length;m<h;m++)e.remove(x[m])}d.removeEventListener("dispose",o),delete r[d.id];const p=s.get(d);p&&(e.remove(p),s.delete(d)),i.releaseStatesOfGeometry(d),d.isInstancedBufferGeometry===!0&&delete d._maxInstanceCount,n.memory.geometries--}function a(f,d){return r[d.id]===!0||(d.addEventListener("dispose",o),r[d.id]=!0,n.memory.geometries++),d}function l(f){const d=f.attributes;for(const g in d)e.update(d[g],t.ARRAY_BUFFER);const p=f.morphAttributes;for(const g in p){const x=p[g];for(let m=0,h=x.length;m<h;m++)e.update(x[m],t.ARRAY_BUFFER)}}function c(f){const d=[],p=f.index,g=f.attributes.position;let x=0;if(p!==null){const S=p.array;x=p.version;for(let y=0,_=S.length;y<_;y+=3){const O=S[y+0],R=S[y+1],D=S[y+2];d.push(O,R,R,D,D,O)}}else if(g!==void 0){const S=g.array;x=g.version;for(let y=0,_=S.length/3-1;y<_;y+=3){const O=y+0,R=y+1,D=y+2;d.push(O,R,R,D,D,O)}}else return;const m=new(zm(d)?$m:Wm)(d,1);m.version=x;const h=s.get(f);h&&e.remove(h),s.set(f,m)}function u(f){const d=s.get(f);if(d){const p=f.index;p!==null&&d.version<p.version&&c(f)}else c(f);return s.get(f)}return{get:a,update:l,getWireframeAttribute:u}}function Vb(t,e,n){let i;function r(d){i=d}let s,o;function a(d){s=d.type,o=d.bytesPerElement}function l(d,p){t.drawElements(i,p,s,d*o),n.update(p,i,1)}function c(d,p,g){g!==0&&(t.drawElementsInstanced(i,p,s,d*o,g),n.update(p,i,g))}function u(d,p,g){if(g===0)return;e.get("WEBGL_multi_draw").multiDrawElementsWEBGL(i,p,0,s,d,0,g);let m=0;for(let h=0;h<g;h++)m+=p[h];n.update(m,i,1)}function f(d,p,g,x){if(g===0)return;const m=e.get("WEBGL_multi_draw");if(m===null)for(let h=0;h<d.length;h++)c(d[h]/o,p[h],x[h]);else{m.multiDrawElementsInstancedWEBGL(i,p,0,s,d,0,x,0,g);let h=0;for(let S=0;S<g;S++)h+=p[S]*x[S];n.update(h,i,1)}}this.setMode=r,this.setIndex=a,this.render=l,this.renderInstances=c,this.renderMultiDraw=u,this.renderMultiDrawInstances=f}function Gb(t){const e={geometries:0,textures:0},n={frame:0,calls:0,triangles:0,points:0,lines:0};function i(s,o,a){switch(n.calls++,o){case t.TRIANGLES:n.triangles+=a*(s/3);break;case t.LINES:n.lines+=a*(s/2);break;case t.LINE_STRIP:n.lines+=a*(s-1);break;case t.LINE_LOOP:n.lines+=a*s;break;case t.POINTS:n.points+=a*s;break;default:console.error("THREE.WebGLInfo: Unknown draw mode:",o);break}}function r(){n.calls=0,n.triangles=0,n.points=0,n.lines=0}return{memory:e,render:n,programs:null,autoReset:!0,reset:r,update:i}}function Wb(t,e,n){const i=new WeakMap,r=new Tt;function s(o,a,l){const c=o.morphTargetInfluences,u=a.morphAttributes.position||a.morphAttributes.normal||a.morphAttributes.color,f=u!==void 0?u.length:0;let d=i.get(a);if(d===void 0||d.count!==f){let b=function(){I.dispose(),i.delete(a),a.removeEventListener("dispose",b)};var p=b;d!==void 0&&d.texture.dispose();const g=a.morphAttributes.position!==void 0,x=a.morphAttributes.normal!==void 0,m=a.morphAttributes.color!==void 0,h=a.morphAttributes.position||[],S=a.morphAttributes.normal||[],y=a.morphAttributes.color||[];let _=0;g===!0&&(_=1),x===!0&&(_=2),m===!0&&(_=3);let O=a.attributes.position.count*_,R=1;O>e.maxTextureSize&&(R=Math.ceil(O/e.maxTextureSize),O=e.maxTextureSize);const D=new Float32Array(O*R*4*f),I=new Hm(D,O,R,f);I.type=li,I.needsUpdate=!0;const T=_*4;for(let L=0;L<f;L++){const Q=h[L],$=S[L],ae=y[L],le=O*R*4*L;for(let J=0;J<Q.count;J++){const te=J*T;g===!0&&(r.fromBufferAttribute(Q,J),D[le+te+0]=r.x,D[le+te+1]=r.y,D[le+te+2]=r.z,D[le+te+3]=0),x===!0&&(r.fromBufferAttribute($,J),D[le+te+4]=r.x,D[le+te+5]=r.y,D[le+te+6]=r.z,D[le+te+7]=0),m===!0&&(r.fromBufferAttribute(ae,J),D[le+te+8]=r.x,D[le+te+9]=r.y,D[le+te+10]=r.z,D[le+te+11]=ae.itemSize===4?r.w:1)}}d={count:f,texture:I,size:new pt(O,R)},i.set(a,d),a.addEventListener("dispose",b)}if(o.isInstancedMesh===!0&&o.morphTexture!==null)l.getUniforms().setValue(t,"morphTexture",o.morphTexture,n);else{let g=0;for(let m=0;m<c.length;m++)g+=c[m];const x=a.morphTargetsRelative?1:1-g;l.getUniforms().setValue(t,"morphTargetBaseInfluence",x),l.getUniforms().setValue(t,"morphTargetInfluences",c)}l.getUniforms().setValue(t,"morphTargetsTexture",d.texture,n),l.getUniforms().setValue(t,"morphTargetsTextureSize",d.size)}return{update:s}}function $b(t,e,n,i){let r=new WeakMap;function s(l){const c=i.render.frame,u=l.geometry,f=e.get(l,u);if(r.get(f)!==c&&(e.update(f),r.set(f,c)),l.isInstancedMesh&&(l.hasEventListener("dispose",a)===!1&&l.addEventListener("dispose",a),r.get(l)!==c&&(n.update(l.instanceMatrix,t.ARRAY_BUFFER),l.instanceColor!==null&&n.update(l.instanceColor,t.ARRAY_BUFFER),r.set(l,c))),l.isSkinnedMesh){const d=l.skeleton;r.get(d)!==c&&(d.update(),r.set(d,c))}return f}function o(){r=new WeakMap}function a(l){const c=l.target;c.removeEventListener("dispose",a),n.remove(c.instanceMatrix),c.instanceColor!==null&&n.remove(c.instanceColor)}return{update:s,dispose:o}}class Zm extends tn{constructor(e,n,i,r,s,o,a,l,c,u=Xr){if(u!==Xr&&u!==ts)throw new Error("DepthTexture format must be either THREE.DepthFormat or THREE.DepthStencilFormat");i===void 0&&u===Xr&&(i=xr),i===void 0&&u===ts&&(i=es),super(null,r,s,o,a,l,u,i,c),this.isDepthTexture=!0,this.image={width:e,height:n},this.magFilter=a!==void 0?a:wn,this.minFilter=l!==void 0?l:wn,this.flipY=!1,this.generateMipmaps=!1,this.compareFunction=null}copy(e){return super.copy(e),this.compareFunction=e.compareFunction,this}toJSON(e){const n=super.toJSON(e);return this.compareFunction!==null&&(n.compareFunction=this.compareFunction),n}}const Jm=new tn,Vd=new Zm(1,1),Qm=new Hm,eg=new CS,tg=new jm,Gd=[],Wd=[],$d=new Float32Array(16),Xd=new Float32Array(9),qd=new Float32Array(4);function fs(t,e,n){const i=t[0];if(i<=0||i>0)return t;const r=e*n;let s=Gd[r];if(s===void 0&&(s=new Float32Array(r),Gd[r]=s),e!==0){i.toArray(s,0);for(let o=1,a=0;o!==e;++o)a+=n,t[o].toArray(s,a)}return s}function Ut(t,e){if(t.length!==e.length)return!1;for(let n=0,i=t.length;n<i;n++)if(t[n]!==e[n])return!1;return!0}function It(t,e){for(let n=0,i=e.length;n<i;n++)t[n]=e[n]}function za(t,e){let n=Wd[e];n===void 0&&(n=new Int32Array(e),Wd[e]=n);for(let i=0;i!==e;++i)n[i]=t.allocateTextureUnit();return n}function Xb(t,e){const n=this.cache;n[0]!==e&&(t.uniform1f(this.addr,e),n[0]=e)}function qb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2f(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Ut(n,e))return;t.uniform2fv(this.addr,e),It(n,e)}}function jb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3f(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else if(e.r!==void 0)(n[0]!==e.r||n[1]!==e.g||n[2]!==e.b)&&(t.uniform3f(this.addr,e.r,e.g,e.b),n[0]=e.r,n[1]=e.g,n[2]=e.b);else{if(Ut(n,e))return;t.uniform3fv(this.addr,e),It(n,e)}}function Yb(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4f(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Ut(n,e))return;t.uniform4fv(this.addr,e),It(n,e)}}function Kb(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Ut(n,e))return;t.uniformMatrix2fv(this.addr,!1,e),It(n,e)}else{if(Ut(n,i))return;qd.set(i),t.uniformMatrix2fv(this.addr,!1,qd),It(n,i)}}function Zb(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Ut(n,e))return;t.uniformMatrix3fv(this.addr,!1,e),It(n,e)}else{if(Ut(n,i))return;Xd.set(i),t.uniformMatrix3fv(this.addr,!1,Xd),It(n,i)}}function Jb(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Ut(n,e))return;t.uniformMatrix4fv(this.addr,!1,e),It(n,e)}else{if(Ut(n,i))return;$d.set(i),t.uniformMatrix4fv(this.addr,!1,$d),It(n,i)}}function Qb(t,e){const n=this.cache;n[0]!==e&&(t.uniform1i(this.addr,e),n[0]=e)}function eT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2i(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Ut(n,e))return;t.uniform2iv(this.addr,e),It(n,e)}}function tT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3i(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else{if(Ut(n,e))return;t.uniform3iv(this.addr,e),It(n,e)}}function nT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4i(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Ut(n,e))return;t.uniform4iv(this.addr,e),It(n,e)}}function iT(t,e){const n=this.cache;n[0]!==e&&(t.uniform1ui(this.addr,e),n[0]=e)}function rT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2ui(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Ut(n,e))return;t.uniform2uiv(this.addr,e),It(n,e)}}function sT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3ui(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else{if(Ut(n,e))return;t.uniform3uiv(this.addr,e),It(n,e)}}function oT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4ui(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Ut(n,e))return;t.uniform4uiv(this.addr,e),It(n,e)}}function aT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r);let s;this.type===t.SAMPLER_2D_SHADOW?(Vd.compareFunction=Bm,s=Vd):s=Jm,n.setTexture2D(e||s,r)}function lT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTexture3D(e||eg,r)}function cT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTextureCube(e||tg,r)}function uT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTexture2DArray(e||Qm,r)}function fT(t){switch(t){case 5126:return Xb;case 35664:return qb;case 35665:return jb;case 35666:return Yb;case 35674:return Kb;case 35675:return Zb;case 35676:return Jb;case 5124:case 35670:return Qb;case 35667:case 35671:return eT;case 35668:case 35672:return tT;case 35669:case 35673:return nT;case 5125:return iT;case 36294:return rT;case 36295:return sT;case 36296:return oT;case 35678:case 36198:case 36298:case 36306:case 35682:return aT;case 35679:case 36299:case 36307:return lT;case 35680:case 36300:case 36308:case 36293:return cT;case 36289:case 36303:case 36311:case 36292:return uT}}function dT(t,e){t.uniform1fv(this.addr,e)}function hT(t,e){const n=fs(e,this.size,2);t.uniform2fv(this.addr,n)}function pT(t,e){const n=fs(e,this.size,3);t.uniform3fv(this.addr,n)}function mT(t,e){const n=fs(e,this.size,4);t.uniform4fv(this.addr,n)}function gT(t,e){const n=fs(e,this.size,4);t.uniformMatrix2fv(this.addr,!1,n)}function _T(t,e){const n=fs(e,this.size,9);t.uniformMatrix3fv(this.addr,!1,n)}function vT(t,e){const n=fs(e,this.size,16);t.uniformMatrix4fv(this.addr,!1,n)}function xT(t,e){t.uniform1iv(this.addr,e)}function yT(t,e){t.uniform2iv(this.addr,e)}function ST(t,e){t.uniform3iv(this.addr,e)}function MT(t,e){t.uniform4iv(this.addr,e)}function ET(t,e){t.uniform1uiv(this.addr,e)}function bT(t,e){t.uniform2uiv(this.addr,e)}function TT(t,e){t.uniform3uiv(this.addr,e)}function AT(t,e){t.uniform4uiv(this.addr,e)}function wT(t,e,n){const i=this.cache,r=e.length,s=za(n,r);Ut(i,s)||(t.uniform1iv(this.addr,s),It(i,s));for(let o=0;o!==r;++o)n.setTexture2D(e[o]||Jm,s[o])}function RT(t,e,n){const i=this.cache,r=e.length,s=za(n,r);Ut(i,s)||(t.uniform1iv(this.addr,s),It(i,s));for(let o=0;o!==r;++o)n.setTexture3D(e[o]||eg,s[o])}function CT(t,e,n){const i=this.cache,r=e.length,s=za(n,r);Ut(i,s)||(t.uniform1iv(this.addr,s),It(i,s));for(let o=0;o!==r;++o)n.setTextureCube(e[o]||tg,s[o])}function PT(t,e,n){const i=this.cache,r=e.length,s=za(n,r);Ut(i,s)||(t.uniform1iv(this.addr,s),It(i,s));for(let o=0;o!==r;++o)n.setTexture2DArray(e[o]||Qm,s[o])}function DT(t){switch(t){case 5126:return dT;case 35664:return hT;case 35665:return pT;case 35666:return mT;case 35674:return gT;case 35675:return _T;case 35676:return vT;case 5124:case 35670:return xT;case 35667:case 35671:return yT;case 35668:case 35672:return ST;case 35669:case 35673:return MT;case 5125:return ET;case 36294:return bT;case 36295:return TT;case 36296:return AT;case 35678:case 36198:case 36298:case 36306:case 35682:return wT;case 35679:case 36299:case 36307:return RT;case 35680:case 36300:case 36308:case 36293:return CT;case 36289:case 36303:case 36311:case 36292:return PT}}class LT{constructor(e,n,i){this.id=e,this.addr=i,this.cache=[],this.type=n.type,this.setValue=fT(n.type)}}class UT{constructor(e,n,i){this.id=e,this.addr=i,this.cache=[],this.type=n.type,this.size=n.size,this.setValue=DT(n.type)}}class IT{constructor(e){this.id=e,this.seq=[],this.map={}}setValue(e,n,i){const r=this.seq;for(let s=0,o=r.length;s!==o;++s){const a=r[s];a.setValue(e,n[a.id],i)}}}const zl=/(\w+)(\])?(\[|\.)?/g;function jd(t,e){t.seq.push(e),t.map[e.id]=e}function OT(t,e,n){const i=t.name,r=i.length;for(zl.lastIndex=0;;){const s=zl.exec(i),o=zl.lastIndex;let a=s[1];const l=s[2]==="]",c=s[3];if(l&&(a=a|0),c===void 0||c==="["&&o+2===r){jd(n,c===void 0?new LT(a,t,e):new UT(a,t,e));break}else{let f=n.map[a];f===void 0&&(f=new IT(a),jd(n,f)),n=f}}}class oa{constructor(e,n){this.seq=[],this.map={};const i=e.getProgramParameter(n,e.ACTIVE_UNIFORMS);for(let r=0;r<i;++r){const s=e.getActiveUniform(n,r),o=e.getUniformLocation(n,s.name);OT(s,o,this)}}setValue(e,n,i,r){const s=this.map[n];s!==void 0&&s.setValue(e,i,r)}setOptional(e,n,i){const r=n[i];r!==void 0&&this.setValue(e,i,r)}static upload(e,n,i,r){for(let s=0,o=n.length;s!==o;++s){const a=n[s],l=i[a.id];l.needsUpdate!==!1&&a.setValue(e,l.value,r)}}static seqWithValue(e,n){const i=[];for(let r=0,s=e.length;r!==s;++r){const o=e[r];o.id in n&&i.push(o)}return i}}function Yd(t,e,n){const i=t.createShader(e);return t.shaderSource(i,n),t.compileShader(i),i}const NT=37297;let FT=0;function BT(t,e){const n=t.split(`
`),i=[],r=Math.max(e-6,0),s=Math.min(e+6,n.length);for(let o=r;o<s;o++){const a=o+1;i.push(`${a===e?">":" "} ${a}: ${n[o]}`)}return i.join(`
`)}const Kd=new Ke;function zT(t){it._getMatrix(Kd,it.workingColorSpace,t);const e=`mat3( ${Kd.elements.map(n=>n.toFixed(4))} )`;switch(it.getTransfer(t)){case Na:return[e,"LinearTransferOETF"];case ct:return[e,"sRGBTransferOETF"];default:return console.warn("THREE.WebGLProgram: Unsupported color space: ",t),[e,"LinearTransferOETF"]}}function Zd(t,e,n){const i=t.getShaderParameter(e,t.COMPILE_STATUS),r=t.getShaderInfoLog(e).trim();if(i&&r==="")return"";const s=/ERROR: 0:(\d+)/.exec(r);if(s){const o=parseInt(s[1]);return n.toUpperCase()+`

`+r+`

`+BT(t.getShaderSource(e),o)}else return r}function kT(t,e){const n=zT(e);return[`vec4 ${t}( vec4 value ) {`,`	return ${n[1]}( vec4( value.rgb * ${n[0]}, value.a ) );`,"}"].join(`
`)}function HT(t,e){let n;switch(e){case tS:n="Linear";break;case nS:n="Reinhard";break;case iS:n="Cineon";break;case rS:n="ACESFilmic";break;case oS:n="AgX";break;case aS:n="Neutral";break;case sS:n="Custom";break;default:console.warn("THREE.WebGLProgram: Unsupported toneMapping:",e),n="Linear"}return"vec3 "+t+"( vec3 color ) { return "+n+"ToneMapping( color ); }"}const Ho=new q;function VT(){it.getLuminanceCoefficients(Ho);const t=Ho.x.toFixed(4),e=Ho.y.toFixed(4),n=Ho.z.toFixed(4);return["float luminance( const in vec3 rgb ) {",`	const vec3 weights = vec3( ${t}, ${e}, ${n} );`,"	return dot( weights, rgb );","}"].join(`
`)}function GT(t){return[t.extensionClipCullDistance?"#extension GL_ANGLE_clip_cull_distance : require":"",t.extensionMultiDraw?"#extension GL_ANGLE_multi_draw : require":""].filter(Ls).join(`
`)}function WT(t){const e=[];for(const n in t){const i=t[n];i!==!1&&e.push("#define "+n+" "+i)}return e.join(`
`)}function $T(t,e){const n={},i=t.getProgramParameter(e,t.ACTIVE_ATTRIBUTES);for(let r=0;r<i;r++){const s=t.getActiveAttrib(e,r),o=s.name;let a=1;s.type===t.FLOAT_MAT2&&(a=2),s.type===t.FLOAT_MAT3&&(a=3),s.type===t.FLOAT_MAT4&&(a=4),n[o]={type:s.type,location:t.getAttribLocation(e,o),locationSize:a}}return n}function Ls(t){return t!==""}function Jd(t,e){const n=e.numSpotLightShadows+e.numSpotLightMaps-e.numSpotLightShadowsWithMaps;return t.replace(/NUM_DIR_LIGHTS/g,e.numDirLights).replace(/NUM_SPOT_LIGHTS/g,e.numSpotLights).replace(/NUM_SPOT_LIGHT_MAPS/g,e.numSpotLightMaps).replace(/NUM_SPOT_LIGHT_COORDS/g,n).replace(/NUM_RECT_AREA_LIGHTS/g,e.numRectAreaLights).replace(/NUM_POINT_LIGHTS/g,e.numPointLights).replace(/NUM_HEMI_LIGHTS/g,e.numHemiLights).replace(/NUM_DIR_LIGHT_SHADOWS/g,e.numDirLightShadows).replace(/NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS/g,e.numSpotLightShadowsWithMaps).replace(/NUM_SPOT_LIGHT_SHADOWS/g,e.numSpotLightShadows).replace(/NUM_POINT_LIGHT_SHADOWS/g,e.numPointLightShadows)}function Qd(t,e){return t.replace(/NUM_CLIPPING_PLANES/g,e.numClippingPlanes).replace(/UNION_CLIPPING_PLANES/g,e.numClippingPlanes-e.numClipIntersection)}const XT=/^[ \t]*#include +<([\w\d./]+)>/gm;function Kc(t){return t.replace(XT,jT)}const qT=new Map;function jT(t,e){let n=Ze[e];if(n===void 0){const i=qT.get(e);if(i!==void 0)n=Ze[i],console.warn('THREE.WebGLRenderer: Shader chunk "%s" has been deprecated. Use "%s" instead.',e,i);else throw new Error("Can not resolve #include <"+e+">")}return Kc(n)}const YT=/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g;function eh(t){return t.replace(YT,KT)}function KT(t,e,n,i){let r="";for(let s=parseInt(e);s<parseInt(n);s++)r+=i.replace(/\[\s*i\s*\]/g,"[ "+s+" ]").replace(/UNROLLED_LOOP_INDEX/g,s);return r}function th(t){let e=`precision ${t.precision} float;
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
#define LOW_PRECISION`),e}function ZT(t){let e="SHADOWMAP_TYPE_BASIC";return t.shadowMapType===Tm?e="SHADOWMAP_TYPE_PCF":t.shadowMapType===Iy?e="SHADOWMAP_TYPE_PCF_SOFT":t.shadowMapType===ni&&(e="SHADOWMAP_TYPE_VSM"),e}function JT(t){let e="ENVMAP_TYPE_CUBE";if(t.envMap)switch(t.envMapMode){case Jr:case Qr:e="ENVMAP_TYPE_CUBE";break;case Oa:e="ENVMAP_TYPE_CUBE_UV";break}return e}function QT(t){let e="ENVMAP_MODE_REFLECTION";if(t.envMap)switch(t.envMapMode){case Qr:e="ENVMAP_MODE_REFRACTION";break}return e}function eA(t){let e="ENVMAP_BLENDING_NONE";if(t.envMap)switch(t.combine){case Am:e="ENVMAP_BLENDING_MULTIPLY";break;case Qy:e="ENVMAP_BLENDING_MIX";break;case eS:e="ENVMAP_BLENDING_ADD";break}return e}function tA(t){const e=t.envMapCubeUVHeight;if(e===null)return null;const n=Math.log2(e)-2,i=1/e;return{texelWidth:1/(3*Math.max(Math.pow(2,n),112)),texelHeight:i,maxMip:n}}function nA(t,e,n,i){const r=t.getContext(),s=n.defines;let o=n.vertexShader,a=n.fragmentShader;const l=ZT(n),c=JT(n),u=QT(n),f=eA(n),d=tA(n),p=GT(n),g=WT(s),x=r.createProgram();let m,h,S=n.glslVersion?"#version "+n.glslVersion+`
`:"";n.isRawShaderMaterial?(m=["#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g].filter(Ls).join(`
`),m.length>0&&(m+=`
`),h=["#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g].filter(Ls).join(`
`),h.length>0&&(h+=`
`)):(m=[th(n),"#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g,n.extensionClipCullDistance?"#define USE_CLIP_DISTANCE":"",n.batching?"#define USE_BATCHING":"",n.batchingColor?"#define USE_BATCHING_COLOR":"",n.instancing?"#define USE_INSTANCING":"",n.instancingColor?"#define USE_INSTANCING_COLOR":"",n.instancingMorph?"#define USE_INSTANCING_MORPH":"",n.useFog&&n.fog?"#define USE_FOG":"",n.useFog&&n.fogExp2?"#define FOG_EXP2":"",n.map?"#define USE_MAP":"",n.envMap?"#define USE_ENVMAP":"",n.envMap?"#define "+u:"",n.lightMap?"#define USE_LIGHTMAP":"",n.aoMap?"#define USE_AOMAP":"",n.bumpMap?"#define USE_BUMPMAP":"",n.normalMap?"#define USE_NORMALMAP":"",n.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",n.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",n.displacementMap?"#define USE_DISPLACEMENTMAP":"",n.emissiveMap?"#define USE_EMISSIVEMAP":"",n.anisotropy?"#define USE_ANISOTROPY":"",n.anisotropyMap?"#define USE_ANISOTROPYMAP":"",n.clearcoatMap?"#define USE_CLEARCOATMAP":"",n.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",n.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",n.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",n.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",n.specularMap?"#define USE_SPECULARMAP":"",n.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",n.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",n.roughnessMap?"#define USE_ROUGHNESSMAP":"",n.metalnessMap?"#define USE_METALNESSMAP":"",n.alphaMap?"#define USE_ALPHAMAP":"",n.alphaHash?"#define USE_ALPHAHASH":"",n.transmission?"#define USE_TRANSMISSION":"",n.transmissionMap?"#define USE_TRANSMISSIONMAP":"",n.thicknessMap?"#define USE_THICKNESSMAP":"",n.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",n.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",n.mapUv?"#define MAP_UV "+n.mapUv:"",n.alphaMapUv?"#define ALPHAMAP_UV "+n.alphaMapUv:"",n.lightMapUv?"#define LIGHTMAP_UV "+n.lightMapUv:"",n.aoMapUv?"#define AOMAP_UV "+n.aoMapUv:"",n.emissiveMapUv?"#define EMISSIVEMAP_UV "+n.emissiveMapUv:"",n.bumpMapUv?"#define BUMPMAP_UV "+n.bumpMapUv:"",n.normalMapUv?"#define NORMALMAP_UV "+n.normalMapUv:"",n.displacementMapUv?"#define DISPLACEMENTMAP_UV "+n.displacementMapUv:"",n.metalnessMapUv?"#define METALNESSMAP_UV "+n.metalnessMapUv:"",n.roughnessMapUv?"#define ROUGHNESSMAP_UV "+n.roughnessMapUv:"",n.anisotropyMapUv?"#define ANISOTROPYMAP_UV "+n.anisotropyMapUv:"",n.clearcoatMapUv?"#define CLEARCOATMAP_UV "+n.clearcoatMapUv:"",n.clearcoatNormalMapUv?"#define CLEARCOAT_NORMALMAP_UV "+n.clearcoatNormalMapUv:"",n.clearcoatRoughnessMapUv?"#define CLEARCOAT_ROUGHNESSMAP_UV "+n.clearcoatRoughnessMapUv:"",n.iridescenceMapUv?"#define IRIDESCENCEMAP_UV "+n.iridescenceMapUv:"",n.iridescenceThicknessMapUv?"#define IRIDESCENCE_THICKNESSMAP_UV "+n.iridescenceThicknessMapUv:"",n.sheenColorMapUv?"#define SHEEN_COLORMAP_UV "+n.sheenColorMapUv:"",n.sheenRoughnessMapUv?"#define SHEEN_ROUGHNESSMAP_UV "+n.sheenRoughnessMapUv:"",n.specularMapUv?"#define SPECULARMAP_UV "+n.specularMapUv:"",n.specularColorMapUv?"#define SPECULAR_COLORMAP_UV "+n.specularColorMapUv:"",n.specularIntensityMapUv?"#define SPECULAR_INTENSITYMAP_UV "+n.specularIntensityMapUv:"",n.transmissionMapUv?"#define TRANSMISSIONMAP_UV "+n.transmissionMapUv:"",n.thicknessMapUv?"#define THICKNESSMAP_UV "+n.thicknessMapUv:"",n.vertexTangents&&n.flatShading===!1?"#define USE_TANGENT":"",n.vertexColors?"#define USE_COLOR":"",n.vertexAlphas?"#define USE_COLOR_ALPHA":"",n.vertexUv1s?"#define USE_UV1":"",n.vertexUv2s?"#define USE_UV2":"",n.vertexUv3s?"#define USE_UV3":"",n.pointsUvs?"#define USE_POINTS_UV":"",n.flatShading?"#define FLAT_SHADED":"",n.skinning?"#define USE_SKINNING":"",n.morphTargets?"#define USE_MORPHTARGETS":"",n.morphNormals&&n.flatShading===!1?"#define USE_MORPHNORMALS":"",n.morphColors?"#define USE_MORPHCOLORS":"",n.morphTargetsCount>0?"#define MORPHTARGETS_TEXTURE_STRIDE "+n.morphTextureStride:"",n.morphTargetsCount>0?"#define MORPHTARGETS_COUNT "+n.morphTargetsCount:"",n.doubleSided?"#define DOUBLE_SIDED":"",n.flipSided?"#define FLIP_SIDED":"",n.shadowMapEnabled?"#define USE_SHADOWMAP":"",n.shadowMapEnabled?"#define "+l:"",n.sizeAttenuation?"#define USE_SIZEATTENUATION":"",n.numLightProbes>0?"#define USE_LIGHT_PROBES":"",n.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",n.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 modelMatrix;","uniform mat4 modelViewMatrix;","uniform mat4 projectionMatrix;","uniform mat4 viewMatrix;","uniform mat3 normalMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;","#ifdef USE_INSTANCING","	attribute mat4 instanceMatrix;","#endif","#ifdef USE_INSTANCING_COLOR","	attribute vec3 instanceColor;","#endif","#ifdef USE_INSTANCING_MORPH","	uniform sampler2D morphTexture;","#endif","attribute vec3 position;","attribute vec3 normal;","attribute vec2 uv;","#ifdef USE_UV1","	attribute vec2 uv1;","#endif","#ifdef USE_UV2","	attribute vec2 uv2;","#endif","#ifdef USE_UV3","	attribute vec2 uv3;","#endif","#ifdef USE_TANGENT","	attribute vec4 tangent;","#endif","#if defined( USE_COLOR_ALPHA )","	attribute vec4 color;","#elif defined( USE_COLOR )","	attribute vec3 color;","#endif","#ifdef USE_SKINNING","	attribute vec4 skinIndex;","	attribute vec4 skinWeight;","#endif",`
`].filter(Ls).join(`
`),h=[th(n),"#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g,n.useFog&&n.fog?"#define USE_FOG":"",n.useFog&&n.fogExp2?"#define FOG_EXP2":"",n.alphaToCoverage?"#define ALPHA_TO_COVERAGE":"",n.map?"#define USE_MAP":"",n.matcap?"#define USE_MATCAP":"",n.envMap?"#define USE_ENVMAP":"",n.envMap?"#define "+c:"",n.envMap?"#define "+u:"",n.envMap?"#define "+f:"",d?"#define CUBEUV_TEXEL_WIDTH "+d.texelWidth:"",d?"#define CUBEUV_TEXEL_HEIGHT "+d.texelHeight:"",d?"#define CUBEUV_MAX_MIP "+d.maxMip+".0":"",n.lightMap?"#define USE_LIGHTMAP":"",n.aoMap?"#define USE_AOMAP":"",n.bumpMap?"#define USE_BUMPMAP":"",n.normalMap?"#define USE_NORMALMAP":"",n.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",n.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",n.emissiveMap?"#define USE_EMISSIVEMAP":"",n.anisotropy?"#define USE_ANISOTROPY":"",n.anisotropyMap?"#define USE_ANISOTROPYMAP":"",n.clearcoat?"#define USE_CLEARCOAT":"",n.clearcoatMap?"#define USE_CLEARCOATMAP":"",n.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",n.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",n.dispersion?"#define USE_DISPERSION":"",n.iridescence?"#define USE_IRIDESCENCE":"",n.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",n.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",n.specularMap?"#define USE_SPECULARMAP":"",n.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",n.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",n.roughnessMap?"#define USE_ROUGHNESSMAP":"",n.metalnessMap?"#define USE_METALNESSMAP":"",n.alphaMap?"#define USE_ALPHAMAP":"",n.alphaTest?"#define USE_ALPHATEST":"",n.alphaHash?"#define USE_ALPHAHASH":"",n.sheen?"#define USE_SHEEN":"",n.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",n.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",n.transmission?"#define USE_TRANSMISSION":"",n.transmissionMap?"#define USE_TRANSMISSIONMAP":"",n.thicknessMap?"#define USE_THICKNESSMAP":"",n.vertexTangents&&n.flatShading===!1?"#define USE_TANGENT":"",n.vertexColors||n.instancingColor||n.batchingColor?"#define USE_COLOR":"",n.vertexAlphas?"#define USE_COLOR_ALPHA":"",n.vertexUv1s?"#define USE_UV1":"",n.vertexUv2s?"#define USE_UV2":"",n.vertexUv3s?"#define USE_UV3":"",n.pointsUvs?"#define USE_POINTS_UV":"",n.gradientMap?"#define USE_GRADIENTMAP":"",n.flatShading?"#define FLAT_SHADED":"",n.doubleSided?"#define DOUBLE_SIDED":"",n.flipSided?"#define FLIP_SIDED":"",n.shadowMapEnabled?"#define USE_SHADOWMAP":"",n.shadowMapEnabled?"#define "+l:"",n.premultipliedAlpha?"#define PREMULTIPLIED_ALPHA":"",n.numLightProbes>0?"#define USE_LIGHT_PROBES":"",n.decodeVideoTexture?"#define DECODE_VIDEO_TEXTURE":"",n.decodeVideoTextureEmissive?"#define DECODE_VIDEO_TEXTURE_EMISSIVE":"",n.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",n.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 viewMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;",n.toneMapping!==Bi?"#define TONE_MAPPING":"",n.toneMapping!==Bi?Ze.tonemapping_pars_fragment:"",n.toneMapping!==Bi?HT("toneMapping",n.toneMapping):"",n.dithering?"#define DITHERING":"",n.opaque?"#define OPAQUE":"",Ze.colorspace_pars_fragment,kT("linearToOutputTexel",n.outputColorSpace),VT(),n.useDepthPacking?"#define DEPTH_PACKING "+n.depthPacking:"",`
`].filter(Ls).join(`
`)),o=Kc(o),o=Jd(o,n),o=Qd(o,n),a=Kc(a),a=Jd(a,n),a=Qd(a,n),o=eh(o),a=eh(a),n.isRawShaderMaterial!==!0&&(S=`#version 300 es
`,m=[p,"#define attribute in","#define varying out","#define texture2D texture"].join(`
`)+`
`+m,h=["#define varying in",n.glslVersion===pd?"":"layout(location = 0) out highp vec4 pc_fragColor;",n.glslVersion===pd?"":"#define gl_FragColor pc_fragColor","#define gl_FragDepthEXT gl_FragDepth","#define texture2D texture","#define textureCube texture","#define texture2DProj textureProj","#define texture2DLodEXT textureLod","#define texture2DProjLodEXT textureProjLod","#define textureCubeLodEXT textureLod","#define texture2DGradEXT textureGrad","#define texture2DProjGradEXT textureProjGrad","#define textureCubeGradEXT textureGrad"].join(`
`)+`
`+h);const y=S+m+o,_=S+h+a,O=Yd(r,r.VERTEX_SHADER,y),R=Yd(r,r.FRAGMENT_SHADER,_);r.attachShader(x,O),r.attachShader(x,R),n.index0AttributeName!==void 0?r.bindAttribLocation(x,0,n.index0AttributeName):n.morphTargets===!0&&r.bindAttribLocation(x,0,"position"),r.linkProgram(x);function D(L){if(t.debug.checkShaderErrors){const Q=r.getProgramInfoLog(x).trim(),$=r.getShaderInfoLog(O).trim(),ae=r.getShaderInfoLog(R).trim();let le=!0,J=!0;if(r.getProgramParameter(x,r.LINK_STATUS)===!1)if(le=!1,typeof t.debug.onShaderError=="function")t.debug.onShaderError(r,x,O,R);else{const te=Zd(r,O,"vertex"),G=Zd(r,R,"fragment");console.error("THREE.WebGLProgram: Shader Error "+r.getError()+" - VALIDATE_STATUS "+r.getProgramParameter(x,r.VALIDATE_STATUS)+`

Material Name: `+L.name+`
Material Type: `+L.type+`

Program Info Log: `+Q+`
`+te+`
`+G)}else Q!==""?console.warn("THREE.WebGLProgram: Program Info Log:",Q):($===""||ae==="")&&(J=!1);J&&(L.diagnostics={runnable:le,programLog:Q,vertexShader:{log:$,prefix:m},fragmentShader:{log:ae,prefix:h}})}r.deleteShader(O),r.deleteShader(R),I=new oa(r,x),T=$T(r,x)}let I;this.getUniforms=function(){return I===void 0&&D(this),I};let T;this.getAttributes=function(){return T===void 0&&D(this),T};let b=n.rendererExtensionParallelShaderCompile===!1;return this.isReady=function(){return b===!1&&(b=r.getProgramParameter(x,NT)),b},this.destroy=function(){i.releaseStatesOfProgram(this),r.deleteProgram(x),this.program=void 0},this.type=n.shaderType,this.name=n.shaderName,this.id=FT++,this.cacheKey=e,this.usedTimes=1,this.program=x,this.vertexShader=O,this.fragmentShader=R,this}let iA=0;class rA{constructor(){this.shaderCache=new Map,this.materialCache=new Map}update(e){const n=e.vertexShader,i=e.fragmentShader,r=this._getShaderStage(n),s=this._getShaderStage(i),o=this._getShaderCacheForMaterial(e);return o.has(r)===!1&&(o.add(r),r.usedTimes++),o.has(s)===!1&&(o.add(s),s.usedTimes++),this}remove(e){const n=this.materialCache.get(e);for(const i of n)i.usedTimes--,i.usedTimes===0&&this.shaderCache.delete(i.code);return this.materialCache.delete(e),this}getVertexShaderID(e){return this._getShaderStage(e.vertexShader).id}getFragmentShaderID(e){return this._getShaderStage(e.fragmentShader).id}dispose(){this.shaderCache.clear(),this.materialCache.clear()}_getShaderCacheForMaterial(e){const n=this.materialCache;let i=n.get(e);return i===void 0&&(i=new Set,n.set(e,i)),i}_getShaderStage(e){const n=this.shaderCache;let i=n.get(e);return i===void 0&&(i=new sA(e),n.set(e,i)),i}}class sA{constructor(e){this.id=iA++,this.code=e,this.usedTimes=0}}function oA(t,e,n,i,r,s,o){const a=new Vm,l=new rA,c=new Set,u=[],f=r.logarithmicDepthBuffer,d=r.vertexTextures;let p=r.precision;const g={MeshDepthMaterial:"depth",MeshDistanceMaterial:"distanceRGBA",MeshNormalMaterial:"normal",MeshBasicMaterial:"basic",MeshLambertMaterial:"lambert",MeshPhongMaterial:"phong",MeshToonMaterial:"toon",MeshStandardMaterial:"physical",MeshPhysicalMaterial:"physical",MeshMatcapMaterial:"matcap",LineBasicMaterial:"basic",LineDashedMaterial:"dashed",PointsMaterial:"points",ShadowMaterial:"shadow",SpriteMaterial:"sprite"};function x(T){return c.add(T),T===0?"uv":`uv${T}`}function m(T,b,L,Q,$){const ae=Q.fog,le=$.geometry,J=T.isMeshStandardMaterial?Q.environment:null,te=(T.isMeshStandardMaterial?n:e).get(T.envMap||J),G=te&&te.mapping===Oa?te.image.height:null,_e=g[T.type];T.precision!==null&&(p=r.getMaxPrecision(T.precision),p!==T.precision&&console.warn("THREE.WebGLProgram.getParameters:",T.precision,"not supported, using",p,"instead."));const Se=le.morphAttributes.position||le.morphAttributes.normal||le.morphAttributes.color,De=Se!==void 0?Se.length:0;let Be=0;le.morphAttributes.position!==void 0&&(Be=1),le.morphAttributes.normal!==void 0&&(Be=2),le.morphAttributes.color!==void 0&&(Be=3);let Je,ee,pe,Ae;if(_e){const lt=Fn[_e];Je=lt.vertexShader,ee=lt.fragmentShader}else Je=T.vertexShader,ee=T.fragmentShader,l.update(T),pe=l.getVertexShaderID(T),Ae=l.getFragmentShaderID(T);const ye=t.getRenderTarget(),Fe=t.state.buffers.depth.getReversed(),ze=$.isInstancedMesh===!0,Pe=$.isBatchedMesh===!0,A=!!T.map,P=!!T.matcap,V=!!te,w=!!T.aoMap,ne=!!T.lightMap,K=!!T.bumpMap,se=!!T.normalMap,j=!!T.displacementMap,re=!!T.emissiveMap,H=!!T.metalnessMap,M=!!T.roughnessMap,v=T.anisotropy>0,U=T.clearcoat>0,N=T.dispersion>0,W=T.iridescence>0,X=T.sheen>0,me=T.transmission>0,he=v&&!!T.anisotropyMap,xe=U&&!!T.clearcoatMap,ke=U&&!!T.clearcoatNormalMap,de=U&&!!T.clearcoatRoughnessMap,be=W&&!!T.iridescenceMap,He=W&&!!T.iridescenceThicknessMap,Le=X&&!!T.sheenColorMap,Ee=X&&!!T.sheenRoughnessMap,Qe=!!T.specularMap,Xe=!!T.specularColorMap,mt=!!T.specularIntensityMap,B=me&&!!T.transmissionMap,Te=me&&!!T.thicknessMap,ie=!!T.gradientMap,ce=!!T.alphaMap,Ce=T.alphaTest>0,we=!!T.alphaHash,je=!!T.extensions;let Mt=Bi;T.toneMapped&&(ye===null||ye.isXRRenderTarget===!0)&&(Mt=t.toneMapping);const kt={shaderID:_e,shaderType:T.type,shaderName:T.name,vertexShader:Je,fragmentShader:ee,defines:T.defines,customVertexShaderID:pe,customFragmentShaderID:Ae,isRawShaderMaterial:T.isRawShaderMaterial===!0,glslVersion:T.glslVersion,precision:p,batching:Pe,batchingColor:Pe&&$._colorsTexture!==null,instancing:ze,instancingColor:ze&&$.instanceColor!==null,instancingMorph:ze&&$.morphTexture!==null,supportsVertexTextures:d,outputColorSpace:ye===null?t.outputColorSpace:ye.isXRRenderTarget===!0?ye.texture.colorSpace:cs,alphaToCoverage:!!T.alphaToCoverage,map:A,matcap:P,envMap:V,envMapMode:V&&te.mapping,envMapCubeUVHeight:G,aoMap:w,lightMap:ne,bumpMap:K,normalMap:se,displacementMap:d&&j,emissiveMap:re,normalMapObjectSpace:se&&T.normalMapType===dS,normalMapTangentSpace:se&&T.normalMapType===fS,metalnessMap:H,roughnessMap:M,anisotropy:v,anisotropyMap:he,clearcoat:U,clearcoatMap:xe,clearcoatNormalMap:ke,clearcoatRoughnessMap:de,dispersion:N,iridescence:W,iridescenceMap:be,iridescenceThicknessMap:He,sheen:X,sheenColorMap:Le,sheenRoughnessMap:Ee,specularMap:Qe,specularColorMap:Xe,specularIntensityMap:mt,transmission:me,transmissionMap:B,thicknessMap:Te,gradientMap:ie,opaque:T.transparent===!1&&T.blending===$r&&T.alphaToCoverage===!1,alphaMap:ce,alphaTest:Ce,alphaHash:we,combine:T.combine,mapUv:A&&x(T.map.channel),aoMapUv:w&&x(T.aoMap.channel),lightMapUv:ne&&x(T.lightMap.channel),bumpMapUv:K&&x(T.bumpMap.channel),normalMapUv:se&&x(T.normalMap.channel),displacementMapUv:j&&x(T.displacementMap.channel),emissiveMapUv:re&&x(T.emissiveMap.channel),metalnessMapUv:H&&x(T.metalnessMap.channel),roughnessMapUv:M&&x(T.roughnessMap.channel),anisotropyMapUv:he&&x(T.anisotropyMap.channel),clearcoatMapUv:xe&&x(T.clearcoatMap.channel),clearcoatNormalMapUv:ke&&x(T.clearcoatNormalMap.channel),clearcoatRoughnessMapUv:de&&x(T.clearcoatRoughnessMap.channel),iridescenceMapUv:be&&x(T.iridescenceMap.channel),iridescenceThicknessMapUv:He&&x(T.iridescenceThicknessMap.channel),sheenColorMapUv:Le&&x(T.sheenColorMap.channel),sheenRoughnessMapUv:Ee&&x(T.sheenRoughnessMap.channel),specularMapUv:Qe&&x(T.specularMap.channel),specularColorMapUv:Xe&&x(T.specularColorMap.channel),specularIntensityMapUv:mt&&x(T.specularIntensityMap.channel),transmissionMapUv:B&&x(T.transmissionMap.channel),thicknessMapUv:Te&&x(T.thicknessMap.channel),alphaMapUv:ce&&x(T.alphaMap.channel),vertexTangents:!!le.attributes.tangent&&(se||v),vertexColors:T.vertexColors,vertexAlphas:T.vertexColors===!0&&!!le.attributes.color&&le.attributes.color.itemSize===4,pointsUvs:$.isPoints===!0&&!!le.attributes.uv&&(A||ce),fog:!!ae,useFog:T.fog===!0,fogExp2:!!ae&&ae.isFogExp2,flatShading:T.flatShading===!0,sizeAttenuation:T.sizeAttenuation===!0,logarithmicDepthBuffer:f,reverseDepthBuffer:Fe,skinning:$.isSkinnedMesh===!0,morphTargets:le.morphAttributes.position!==void 0,morphNormals:le.morphAttributes.normal!==void 0,morphColors:le.morphAttributes.color!==void 0,morphTargetsCount:De,morphTextureStride:Be,numDirLights:b.directional.length,numPointLights:b.point.length,numSpotLights:b.spot.length,numSpotLightMaps:b.spotLightMap.length,numRectAreaLights:b.rectArea.length,numHemiLights:b.hemi.length,numDirLightShadows:b.directionalShadowMap.length,numPointLightShadows:b.pointShadowMap.length,numSpotLightShadows:b.spotShadowMap.length,numSpotLightShadowsWithMaps:b.numSpotLightShadowsWithMaps,numLightProbes:b.numLightProbes,numClippingPlanes:o.numPlanes,numClipIntersection:o.numIntersection,dithering:T.dithering,shadowMapEnabled:t.shadowMap.enabled&&L.length>0,shadowMapType:t.shadowMap.type,toneMapping:Mt,decodeVideoTexture:A&&T.map.isVideoTexture===!0&&it.getTransfer(T.map.colorSpace)===ct,decodeVideoTextureEmissive:re&&T.emissiveMap.isVideoTexture===!0&&it.getTransfer(T.emissiveMap.colorSpace)===ct,premultipliedAlpha:T.premultipliedAlpha,doubleSided:T.side===ai,flipSided:T.side===en,useDepthPacking:T.depthPacking>=0,depthPacking:T.depthPacking||0,index0AttributeName:T.index0AttributeName,extensionClipCullDistance:je&&T.extensions.clipCullDistance===!0&&i.has("WEBGL_clip_cull_distance"),extensionMultiDraw:(je&&T.extensions.multiDraw===!0||Pe)&&i.has("WEBGL_multi_draw"),rendererExtensionParallelShaderCompile:i.has("KHR_parallel_shader_compile"),customProgramCacheKey:T.customProgramCacheKey()};return kt.vertexUv1s=c.has(1),kt.vertexUv2s=c.has(2),kt.vertexUv3s=c.has(3),c.clear(),kt}function h(T){const b=[];if(T.shaderID?b.push(T.shaderID):(b.push(T.customVertexShaderID),b.push(T.customFragmentShaderID)),T.defines!==void 0)for(const L in T.defines)b.push(L),b.push(T.defines[L]);return T.isRawShaderMaterial===!1&&(S(b,T),y(b,T),b.push(t.outputColorSpace)),b.push(T.customProgramCacheKey),b.join()}function S(T,b){T.push(b.precision),T.push(b.outputColorSpace),T.push(b.envMapMode),T.push(b.envMapCubeUVHeight),T.push(b.mapUv),T.push(b.alphaMapUv),T.push(b.lightMapUv),T.push(b.aoMapUv),T.push(b.bumpMapUv),T.push(b.normalMapUv),T.push(b.displacementMapUv),T.push(b.emissiveMapUv),T.push(b.metalnessMapUv),T.push(b.roughnessMapUv),T.push(b.anisotropyMapUv),T.push(b.clearcoatMapUv),T.push(b.clearcoatNormalMapUv),T.push(b.clearcoatRoughnessMapUv),T.push(b.iridescenceMapUv),T.push(b.iridescenceThicknessMapUv),T.push(b.sheenColorMapUv),T.push(b.sheenRoughnessMapUv),T.push(b.specularMapUv),T.push(b.specularColorMapUv),T.push(b.specularIntensityMapUv),T.push(b.transmissionMapUv),T.push(b.thicknessMapUv),T.push(b.combine),T.push(b.fogExp2),T.push(b.sizeAttenuation),T.push(b.morphTargetsCount),T.push(b.morphAttributeCount),T.push(b.numDirLights),T.push(b.numPointLights),T.push(b.numSpotLights),T.push(b.numSpotLightMaps),T.push(b.numHemiLights),T.push(b.numRectAreaLights),T.push(b.numDirLightShadows),T.push(b.numPointLightShadows),T.push(b.numSpotLightShadows),T.push(b.numSpotLightShadowsWithMaps),T.push(b.numLightProbes),T.push(b.shadowMapType),T.push(b.toneMapping),T.push(b.numClippingPlanes),T.push(b.numClipIntersection),T.push(b.depthPacking)}function y(T,b){a.disableAll(),b.supportsVertexTextures&&a.enable(0),b.instancing&&a.enable(1),b.instancingColor&&a.enable(2),b.instancingMorph&&a.enable(3),b.matcap&&a.enable(4),b.envMap&&a.enable(5),b.normalMapObjectSpace&&a.enable(6),b.normalMapTangentSpace&&a.enable(7),b.clearcoat&&a.enable(8),b.iridescence&&a.enable(9),b.alphaTest&&a.enable(10),b.vertexColors&&a.enable(11),b.vertexAlphas&&a.enable(12),b.vertexUv1s&&a.enable(13),b.vertexUv2s&&a.enable(14),b.vertexUv3s&&a.enable(15),b.vertexTangents&&a.enable(16),b.anisotropy&&a.enable(17),b.alphaHash&&a.enable(18),b.batching&&a.enable(19),b.dispersion&&a.enable(20),b.batchingColor&&a.enable(21),T.push(a.mask),a.disableAll(),b.fog&&a.enable(0),b.useFog&&a.enable(1),b.flatShading&&a.enable(2),b.logarithmicDepthBuffer&&a.enable(3),b.reverseDepthBuffer&&a.enable(4),b.skinning&&a.enable(5),b.morphTargets&&a.enable(6),b.morphNormals&&a.enable(7),b.morphColors&&a.enable(8),b.premultipliedAlpha&&a.enable(9),b.shadowMapEnabled&&a.enable(10),b.doubleSided&&a.enable(11),b.flipSided&&a.enable(12),b.useDepthPacking&&a.enable(13),b.dithering&&a.enable(14),b.transmission&&a.enable(15),b.sheen&&a.enable(16),b.opaque&&a.enable(17),b.pointsUvs&&a.enable(18),b.decodeVideoTexture&&a.enable(19),b.decodeVideoTextureEmissive&&a.enable(20),b.alphaToCoverage&&a.enable(21),T.push(a.mask)}function _(T){const b=g[T.type];let L;if(b){const Q=Fn[b];L=VS.clone(Q.uniforms)}else L=T.uniforms;return L}function O(T,b){let L;for(let Q=0,$=u.length;Q<$;Q++){const ae=u[Q];if(ae.cacheKey===b){L=ae,++L.usedTimes;break}}return L===void 0&&(L=new nA(t,b,T,s),u.push(L)),L}function R(T){if(--T.usedTimes===0){const b=u.indexOf(T);u[b]=u[u.length-1],u.pop(),T.destroy()}}function D(T){l.remove(T)}function I(){l.dispose()}return{getParameters:m,getProgramCacheKey:h,getUniforms:_,acquireProgram:O,releaseProgram:R,releaseShaderCache:D,programs:u,dispose:I}}function aA(){let t=new WeakMap;function e(o){return t.has(o)}function n(o){let a=t.get(o);return a===void 0&&(a={},t.set(o,a)),a}function i(o){t.delete(o)}function r(o,a,l){t.get(o)[a]=l}function s(){t=new WeakMap}return{has:e,get:n,remove:i,update:r,dispose:s}}function lA(t,e){return t.groupOrder!==e.groupOrder?t.groupOrder-e.groupOrder:t.renderOrder!==e.renderOrder?t.renderOrder-e.renderOrder:t.material.id!==e.material.id?t.material.id-e.material.id:t.z!==e.z?t.z-e.z:t.id-e.id}function nh(t,e){return t.groupOrder!==e.groupOrder?t.groupOrder-e.groupOrder:t.renderOrder!==e.renderOrder?t.renderOrder-e.renderOrder:t.z!==e.z?e.z-t.z:t.id-e.id}function ih(){const t=[];let e=0;const n=[],i=[],r=[];function s(){e=0,n.length=0,i.length=0,r.length=0}function o(f,d,p,g,x,m){let h=t[e];return h===void 0?(h={id:f.id,object:f,geometry:d,material:p,groupOrder:g,renderOrder:f.renderOrder,z:x,group:m},t[e]=h):(h.id=f.id,h.object=f,h.geometry=d,h.material=p,h.groupOrder=g,h.renderOrder=f.renderOrder,h.z=x,h.group=m),e++,h}function a(f,d,p,g,x,m){const h=o(f,d,p,g,x,m);p.transmission>0?i.push(h):p.transparent===!0?r.push(h):n.push(h)}function l(f,d,p,g,x,m){const h=o(f,d,p,g,x,m);p.transmission>0?i.unshift(h):p.transparent===!0?r.unshift(h):n.unshift(h)}function c(f,d){n.length>1&&n.sort(f||lA),i.length>1&&i.sort(d||nh),r.length>1&&r.sort(d||nh)}function u(){for(let f=e,d=t.length;f<d;f++){const p=t[f];if(p.id===null)break;p.id=null,p.object=null,p.geometry=null,p.material=null,p.group=null}}return{opaque:n,transmissive:i,transparent:r,init:s,push:a,unshift:l,finish:u,sort:c}}function cA(){let t=new WeakMap;function e(i,r){const s=t.get(i);let o;return s===void 0?(o=new ih,t.set(i,[o])):r>=s.length?(o=new ih,s.push(o)):o=s[r],o}function n(){t=new WeakMap}return{get:e,dispose:n}}function uA(){const t={};return{get:function(e){if(t[e.id]!==void 0)return t[e.id];let n;switch(e.type){case"DirectionalLight":n={direction:new q,color:new ft};break;case"SpotLight":n={position:new q,direction:new q,color:new ft,distance:0,coneCos:0,penumbraCos:0,decay:0};break;case"PointLight":n={position:new q,color:new ft,distance:0,decay:0};break;case"HemisphereLight":n={direction:new q,skyColor:new ft,groundColor:new ft};break;case"RectAreaLight":n={color:new ft,position:new q,halfWidth:new q,halfHeight:new q};break}return t[e.id]=n,n}}}function fA(){const t={};return{get:function(e){if(t[e.id]!==void 0)return t[e.id];let n;switch(e.type){case"DirectionalLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new pt};break;case"SpotLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new pt};break;case"PointLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new pt,shadowCameraNear:1,shadowCameraFar:1e3};break}return t[e.id]=n,n}}}let dA=0;function hA(t,e){return(e.castShadow?2:0)-(t.castShadow?2:0)+(e.map?1:0)-(t.map?1:0)}function pA(t){const e=new uA,n=fA(),i={version:0,hash:{directionalLength:-1,pointLength:-1,spotLength:-1,rectAreaLength:-1,hemiLength:-1,numDirectionalShadows:-1,numPointShadows:-1,numSpotShadows:-1,numSpotMaps:-1,numLightProbes:-1},ambient:[0,0,0],probe:[],directional:[],directionalShadow:[],directionalShadowMap:[],directionalShadowMatrix:[],spot:[],spotLightMap:[],spotShadow:[],spotShadowMap:[],spotLightMatrix:[],rectArea:[],rectAreaLTC1:null,rectAreaLTC2:null,point:[],pointShadow:[],pointShadowMap:[],pointShadowMatrix:[],hemi:[],numSpotLightShadowsWithMaps:0,numLightProbes:0};for(let c=0;c<9;c++)i.probe.push(new q);const r=new q,s=new Pt,o=new Pt;function a(c){let u=0,f=0,d=0;for(let T=0;T<9;T++)i.probe[T].set(0,0,0);let p=0,g=0,x=0,m=0,h=0,S=0,y=0,_=0,O=0,R=0,D=0;c.sort(hA);for(let T=0,b=c.length;T<b;T++){const L=c[T],Q=L.color,$=L.intensity,ae=L.distance,le=L.shadow&&L.shadow.map?L.shadow.map.texture:null;if(L.isAmbientLight)u+=Q.r*$,f+=Q.g*$,d+=Q.b*$;else if(L.isLightProbe){for(let J=0;J<9;J++)i.probe[J].addScaledVector(L.sh.coefficients[J],$);D++}else if(L.isDirectionalLight){const J=e.get(L);if(J.color.copy(L.color).multiplyScalar(L.intensity),L.castShadow){const te=L.shadow,G=n.get(L);G.shadowIntensity=te.intensity,G.shadowBias=te.bias,G.shadowNormalBias=te.normalBias,G.shadowRadius=te.radius,G.shadowMapSize=te.mapSize,i.directionalShadow[p]=G,i.directionalShadowMap[p]=le,i.directionalShadowMatrix[p]=L.shadow.matrix,S++}i.directional[p]=J,p++}else if(L.isSpotLight){const J=e.get(L);J.position.setFromMatrixPosition(L.matrixWorld),J.color.copy(Q).multiplyScalar($),J.distance=ae,J.coneCos=Math.cos(L.angle),J.penumbraCos=Math.cos(L.angle*(1-L.penumbra)),J.decay=L.decay,i.spot[x]=J;const te=L.shadow;if(L.map&&(i.spotLightMap[O]=L.map,O++,te.updateMatrices(L),L.castShadow&&R++),i.spotLightMatrix[x]=te.matrix,L.castShadow){const G=n.get(L);G.shadowIntensity=te.intensity,G.shadowBias=te.bias,G.shadowNormalBias=te.normalBias,G.shadowRadius=te.radius,G.shadowMapSize=te.mapSize,i.spotShadow[x]=G,i.spotShadowMap[x]=le,_++}x++}else if(L.isRectAreaLight){const J=e.get(L);J.color.copy(Q).multiplyScalar($),J.halfWidth.set(L.width*.5,0,0),J.halfHeight.set(0,L.height*.5,0),i.rectArea[m]=J,m++}else if(L.isPointLight){const J=e.get(L);if(J.color.copy(L.color).multiplyScalar(L.intensity),J.distance=L.distance,J.decay=L.decay,L.castShadow){const te=L.shadow,G=n.get(L);G.shadowIntensity=te.intensity,G.shadowBias=te.bias,G.shadowNormalBias=te.normalBias,G.shadowRadius=te.radius,G.shadowMapSize=te.mapSize,G.shadowCameraNear=te.camera.near,G.shadowCameraFar=te.camera.far,i.pointShadow[g]=G,i.pointShadowMap[g]=le,i.pointShadowMatrix[g]=L.shadow.matrix,y++}i.point[g]=J,g++}else if(L.isHemisphereLight){const J=e.get(L);J.skyColor.copy(L.color).multiplyScalar($),J.groundColor.copy(L.groundColor).multiplyScalar($),i.hemi[h]=J,h++}}m>0&&(t.has("OES_texture_float_linear")===!0?(i.rectAreaLTC1=Me.LTC_FLOAT_1,i.rectAreaLTC2=Me.LTC_FLOAT_2):(i.rectAreaLTC1=Me.LTC_HALF_1,i.rectAreaLTC2=Me.LTC_HALF_2)),i.ambient[0]=u,i.ambient[1]=f,i.ambient[2]=d;const I=i.hash;(I.directionalLength!==p||I.pointLength!==g||I.spotLength!==x||I.rectAreaLength!==m||I.hemiLength!==h||I.numDirectionalShadows!==S||I.numPointShadows!==y||I.numSpotShadows!==_||I.numSpotMaps!==O||I.numLightProbes!==D)&&(i.directional.length=p,i.spot.length=x,i.rectArea.length=m,i.point.length=g,i.hemi.length=h,i.directionalShadow.length=S,i.directionalShadowMap.length=S,i.pointShadow.length=y,i.pointShadowMap.length=y,i.spotShadow.length=_,i.spotShadowMap.length=_,i.directionalShadowMatrix.length=S,i.pointShadowMatrix.length=y,i.spotLightMatrix.length=_+O-R,i.spotLightMap.length=O,i.numSpotLightShadowsWithMaps=R,i.numLightProbes=D,I.directionalLength=p,I.pointLength=g,I.spotLength=x,I.rectAreaLength=m,I.hemiLength=h,I.numDirectionalShadows=S,I.numPointShadows=y,I.numSpotShadows=_,I.numSpotMaps=O,I.numLightProbes=D,i.version=dA++)}function l(c,u){let f=0,d=0,p=0,g=0,x=0;const m=u.matrixWorldInverse;for(let h=0,S=c.length;h<S;h++){const y=c[h];if(y.isDirectionalLight){const _=i.directional[f];_.direction.setFromMatrixPosition(y.matrixWorld),r.setFromMatrixPosition(y.target.matrixWorld),_.direction.sub(r),_.direction.transformDirection(m),f++}else if(y.isSpotLight){const _=i.spot[p];_.position.setFromMatrixPosition(y.matrixWorld),_.position.applyMatrix4(m),_.direction.setFromMatrixPosition(y.matrixWorld),r.setFromMatrixPosition(y.target.matrixWorld),_.direction.sub(r),_.direction.transformDirection(m),p++}else if(y.isRectAreaLight){const _=i.rectArea[g];_.position.setFromMatrixPosition(y.matrixWorld),_.position.applyMatrix4(m),o.identity(),s.copy(y.matrixWorld),s.premultiply(m),o.extractRotation(s),_.halfWidth.set(y.width*.5,0,0),_.halfHeight.set(0,y.height*.5,0),_.halfWidth.applyMatrix4(o),_.halfHeight.applyMatrix4(o),g++}else if(y.isPointLight){const _=i.point[d];_.position.setFromMatrixPosition(y.matrixWorld),_.position.applyMatrix4(m),d++}else if(y.isHemisphereLight){const _=i.hemi[x];_.direction.setFromMatrixPosition(y.matrixWorld),_.direction.transformDirection(m),x++}}}return{setup:a,setupView:l,state:i}}function rh(t){const e=new pA(t),n=[],i=[];function r(u){c.camera=u,n.length=0,i.length=0}function s(u){n.push(u)}function o(u){i.push(u)}function a(){e.setup(n)}function l(u){e.setupView(n,u)}const c={lightsArray:n,shadowsArray:i,camera:null,lights:e,transmissionRenderTarget:{}};return{init:r,state:c,setupLights:a,setupLightsView:l,pushLight:s,pushShadow:o}}function mA(t){let e=new WeakMap;function n(r,s=0){const o=e.get(r);let a;return o===void 0?(a=new rh(t),e.set(r,[a])):s>=o.length?(a=new rh(t),o.push(a)):a=o[s],a}function i(){e=new WeakMap}return{get:n,dispose:i}}class gA extends Fa{static get type(){return"MeshDepthMaterial"}constructor(e){super(),this.isMeshDepthMaterial=!0,this.depthPacking=cS,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.setValues(e)}copy(e){return super.copy(e),this.depthPacking=e.depthPacking,this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this}}class _A extends Fa{static get type(){return"MeshDistanceMaterial"}constructor(e){super(),this.isMeshDistanceMaterial=!0,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.setValues(e)}copy(e){return super.copy(e),this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this}}const vA=`void main() {
	gl_Position = vec4( position, 1.0 );
}`,xA=`uniform sampler2D shadow_pass;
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
}`;function yA(t,e,n){let i=new Ym;const r=new pt,s=new pt,o=new Tt,a=new gA({depthPacking:uS}),l=new _A,c={},u=n.maxTextureSize,f={[Vi]:en,[en]:Vi,[ai]:ai},d=new Gi({defines:{VSM_SAMPLES:8},uniforms:{shadow_pass:{value:null},resolution:{value:new pt},radius:{value:4}},vertexShader:vA,fragmentShader:xA}),p=d.clone();p.defines.HORIZONTAL_PASS=1;const g=new $i;g.setAttribute("position",new Vn(new Float32Array([-1,-1,.5,3,-1,.5,-1,3,.5]),3));const x=new kn(g,d),m=this;this.enabled=!1,this.autoUpdate=!0,this.needsUpdate=!1,this.type=Tm;let h=this.type;this.render=function(R,D,I){if(m.enabled===!1||m.autoUpdate===!1&&m.needsUpdate===!1||R.length===0)return;const T=t.getRenderTarget(),b=t.getActiveCubeFace(),L=t.getActiveMipmapLevel(),Q=t.state;Q.setBlending(Fi),Q.buffers.color.setClear(1,1,1,1),Q.buffers.depth.setTest(!0),Q.setScissorTest(!1);const $=h!==ni&&this.type===ni,ae=h===ni&&this.type!==ni;for(let le=0,J=R.length;le<J;le++){const te=R[le],G=te.shadow;if(G===void 0){console.warn("THREE.WebGLShadowMap:",te,"has no shadow.");continue}if(G.autoUpdate===!1&&G.needsUpdate===!1)continue;r.copy(G.mapSize);const _e=G.getFrameExtents();if(r.multiply(_e),s.copy(G.mapSize),(r.x>u||r.y>u)&&(r.x>u&&(s.x=Math.floor(u/_e.x),r.x=s.x*_e.x,G.mapSize.x=s.x),r.y>u&&(s.y=Math.floor(u/_e.y),r.y=s.y*_e.y,G.mapSize.y=s.y)),G.map===null||$===!0||ae===!0){const De=this.type!==ni?{minFilter:wn,magFilter:wn}:{};G.map!==null&&G.map.dispose(),G.map=new yr(r.x,r.y,De),G.map.texture.name=te.name+".shadowMap",G.camera.updateProjectionMatrix()}t.setRenderTarget(G.map),t.clear();const Se=G.getViewportCount();for(let De=0;De<Se;De++){const Be=G.getViewport(De);o.set(s.x*Be.x,s.y*Be.y,s.x*Be.z,s.y*Be.w),Q.viewport(o),G.updateMatrices(te,De),i=G.getFrustum(),_(D,I,G.camera,te,this.type)}G.isPointLightShadow!==!0&&this.type===ni&&S(G,I),G.needsUpdate=!1}h=this.type,m.needsUpdate=!1,t.setRenderTarget(T,b,L)};function S(R,D){const I=e.update(x);d.defines.VSM_SAMPLES!==R.blurSamples&&(d.defines.VSM_SAMPLES=R.blurSamples,p.defines.VSM_SAMPLES=R.blurSamples,d.needsUpdate=!0,p.needsUpdate=!0),R.mapPass===null&&(R.mapPass=new yr(r.x,r.y)),d.uniforms.shadow_pass.value=R.map.texture,d.uniforms.resolution.value=R.mapSize,d.uniforms.radius.value=R.radius,t.setRenderTarget(R.mapPass),t.clear(),t.renderBufferDirect(D,null,I,d,x,null),p.uniforms.shadow_pass.value=R.mapPass.texture,p.uniforms.resolution.value=R.mapSize,p.uniforms.radius.value=R.radius,t.setRenderTarget(R.map),t.clear(),t.renderBufferDirect(D,null,I,p,x,null)}function y(R,D,I,T){let b=null;const L=I.isPointLight===!0?R.customDistanceMaterial:R.customDepthMaterial;if(L!==void 0)b=L;else if(b=I.isPointLight===!0?l:a,t.localClippingEnabled&&D.clipShadows===!0&&Array.isArray(D.clippingPlanes)&&D.clippingPlanes.length!==0||D.displacementMap&&D.displacementScale!==0||D.alphaMap&&D.alphaTest>0||D.map&&D.alphaTest>0){const Q=b.uuid,$=D.uuid;let ae=c[Q];ae===void 0&&(ae={},c[Q]=ae);let le=ae[$];le===void 0&&(le=b.clone(),ae[$]=le,D.addEventListener("dispose",O)),b=le}if(b.visible=D.visible,b.wireframe=D.wireframe,T===ni?b.side=D.shadowSide!==null?D.shadowSide:D.side:b.side=D.shadowSide!==null?D.shadowSide:f[D.side],b.alphaMap=D.alphaMap,b.alphaTest=D.alphaTest,b.map=D.map,b.clipShadows=D.clipShadows,b.clippingPlanes=D.clippingPlanes,b.clipIntersection=D.clipIntersection,b.displacementMap=D.displacementMap,b.displacementScale=D.displacementScale,b.displacementBias=D.displacementBias,b.wireframeLinewidth=D.wireframeLinewidth,b.linewidth=D.linewidth,I.isPointLight===!0&&b.isMeshDistanceMaterial===!0){const Q=t.properties.get(b);Q.light=I}return b}function _(R,D,I,T,b){if(R.visible===!1)return;if(R.layers.test(D.layers)&&(R.isMesh||R.isLine||R.isPoints)&&(R.castShadow||R.receiveShadow&&b===ni)&&(!R.frustumCulled||i.intersectsObject(R))){R.modelViewMatrix.multiplyMatrices(I.matrixWorldInverse,R.matrixWorld);const $=e.update(R),ae=R.material;if(Array.isArray(ae)){const le=$.groups;for(let J=0,te=le.length;J<te;J++){const G=le[J],_e=ae[G.materialIndex];if(_e&&_e.visible){const Se=y(R,_e,T,b);R.onBeforeShadow(t,R,D,I,$,Se,G),t.renderBufferDirect(I,null,$,Se,R,G),R.onAfterShadow(t,R,D,I,$,Se,G)}}}else if(ae.visible){const le=y(R,ae,T,b);R.onBeforeShadow(t,R,D,I,$,le,null),t.renderBufferDirect(I,null,$,le,R,null),R.onAfterShadow(t,R,D,I,$,le,null)}}const Q=R.children;for(let $=0,ae=Q.length;$<ae;$++)_(Q[$],D,I,T,b)}function O(R){R.target.removeEventListener("dispose",O);for(const I in c){const T=c[I],b=R.target.uuid;b in T&&(T[b].dispose(),delete T[b])}}}const SA={[dc]:hc,[pc]:_c,[mc]:vc,[Zr]:gc,[hc]:dc,[_c]:pc,[vc]:mc,[gc]:Zr};function MA(t,e){function n(){let B=!1;const Te=new Tt;let ie=null;const ce=new Tt(0,0,0,0);return{setMask:function(Ce){ie!==Ce&&!B&&(t.colorMask(Ce,Ce,Ce,Ce),ie=Ce)},setLocked:function(Ce){B=Ce},setClear:function(Ce,we,je,Mt,kt){kt===!0&&(Ce*=Mt,we*=Mt,je*=Mt),Te.set(Ce,we,je,Mt),ce.equals(Te)===!1&&(t.clearColor(Ce,we,je,Mt),ce.copy(Te))},reset:function(){B=!1,ie=null,ce.set(-1,0,0,0)}}}function i(){let B=!1,Te=!1,ie=null,ce=null,Ce=null;return{setReversed:function(we){if(Te!==we){const je=e.get("EXT_clip_control");Te?je.clipControlEXT(je.LOWER_LEFT_EXT,je.ZERO_TO_ONE_EXT):je.clipControlEXT(je.LOWER_LEFT_EXT,je.NEGATIVE_ONE_TO_ONE_EXT);const Mt=Ce;Ce=null,this.setClear(Mt)}Te=we},getReversed:function(){return Te},setTest:function(we){we?ye(t.DEPTH_TEST):Fe(t.DEPTH_TEST)},setMask:function(we){ie!==we&&!B&&(t.depthMask(we),ie=we)},setFunc:function(we){if(Te&&(we=SA[we]),ce!==we){switch(we){case dc:t.depthFunc(t.NEVER);break;case hc:t.depthFunc(t.ALWAYS);break;case pc:t.depthFunc(t.LESS);break;case Zr:t.depthFunc(t.LEQUAL);break;case mc:t.depthFunc(t.EQUAL);break;case gc:t.depthFunc(t.GEQUAL);break;case _c:t.depthFunc(t.GREATER);break;case vc:t.depthFunc(t.NOTEQUAL);break;default:t.depthFunc(t.LEQUAL)}ce=we}},setLocked:function(we){B=we},setClear:function(we){Ce!==we&&(Te&&(we=1-we),t.clearDepth(we),Ce=we)},reset:function(){B=!1,ie=null,ce=null,Ce=null,Te=!1}}}function r(){let B=!1,Te=null,ie=null,ce=null,Ce=null,we=null,je=null,Mt=null,kt=null;return{setTest:function(lt){B||(lt?ye(t.STENCIL_TEST):Fe(t.STENCIL_TEST))},setMask:function(lt){Te!==lt&&!B&&(t.stencilMask(lt),Te=lt)},setFunc:function(lt,_n,jn){(ie!==lt||ce!==_n||Ce!==jn)&&(t.stencilFunc(lt,_n,jn),ie=lt,ce=_n,Ce=jn)},setOp:function(lt,_n,jn){(we!==lt||je!==_n||Mt!==jn)&&(t.stencilOp(lt,_n,jn),we=lt,je=_n,Mt=jn)},setLocked:function(lt){B=lt},setClear:function(lt){kt!==lt&&(t.clearStencil(lt),kt=lt)},reset:function(){B=!1,Te=null,ie=null,ce=null,Ce=null,we=null,je=null,Mt=null,kt=null}}}const s=new n,o=new i,a=new r,l=new WeakMap,c=new WeakMap;let u={},f={},d=new WeakMap,p=[],g=null,x=!1,m=null,h=null,S=null,y=null,_=null,O=null,R=null,D=new ft(0,0,0),I=0,T=!1,b=null,L=null,Q=null,$=null,ae=null;const le=t.getParameter(t.MAX_COMBINED_TEXTURE_IMAGE_UNITS);let J=!1,te=0;const G=t.getParameter(t.VERSION);G.indexOf("WebGL")!==-1?(te=parseFloat(/^WebGL (\d)/.exec(G)[1]),J=te>=1):G.indexOf("OpenGL ES")!==-1&&(te=parseFloat(/^OpenGL ES (\d)/.exec(G)[1]),J=te>=2);let _e=null,Se={};const De=t.getParameter(t.SCISSOR_BOX),Be=t.getParameter(t.VIEWPORT),Je=new Tt().fromArray(De),ee=new Tt().fromArray(Be);function pe(B,Te,ie,ce){const Ce=new Uint8Array(4),we=t.createTexture();t.bindTexture(B,we),t.texParameteri(B,t.TEXTURE_MIN_FILTER,t.NEAREST),t.texParameteri(B,t.TEXTURE_MAG_FILTER,t.NEAREST);for(let je=0;je<ie;je++)B===t.TEXTURE_3D||B===t.TEXTURE_2D_ARRAY?t.texImage3D(Te,0,t.RGBA,1,1,ce,0,t.RGBA,t.UNSIGNED_BYTE,Ce):t.texImage2D(Te+je,0,t.RGBA,1,1,0,t.RGBA,t.UNSIGNED_BYTE,Ce);return we}const Ae={};Ae[t.TEXTURE_2D]=pe(t.TEXTURE_2D,t.TEXTURE_2D,1),Ae[t.TEXTURE_CUBE_MAP]=pe(t.TEXTURE_CUBE_MAP,t.TEXTURE_CUBE_MAP_POSITIVE_X,6),Ae[t.TEXTURE_2D_ARRAY]=pe(t.TEXTURE_2D_ARRAY,t.TEXTURE_2D_ARRAY,1,1),Ae[t.TEXTURE_3D]=pe(t.TEXTURE_3D,t.TEXTURE_3D,1,1),s.setClear(0,0,0,1),o.setClear(1),a.setClear(0),ye(t.DEPTH_TEST),o.setFunc(Zr),K(!1),se(ld),ye(t.CULL_FACE),w(Fi);function ye(B){u[B]!==!0&&(t.enable(B),u[B]=!0)}function Fe(B){u[B]!==!1&&(t.disable(B),u[B]=!1)}function ze(B,Te){return f[B]!==Te?(t.bindFramebuffer(B,Te),f[B]=Te,B===t.DRAW_FRAMEBUFFER&&(f[t.FRAMEBUFFER]=Te),B===t.FRAMEBUFFER&&(f[t.DRAW_FRAMEBUFFER]=Te),!0):!1}function Pe(B,Te){let ie=p,ce=!1;if(B){ie=d.get(Te),ie===void 0&&(ie=[],d.set(Te,ie));const Ce=B.textures;if(ie.length!==Ce.length||ie[0]!==t.COLOR_ATTACHMENT0){for(let we=0,je=Ce.length;we<je;we++)ie[we]=t.COLOR_ATTACHMENT0+we;ie.length=Ce.length,ce=!0}}else ie[0]!==t.BACK&&(ie[0]=t.BACK,ce=!0);ce&&t.drawBuffers(ie)}function A(B){return g!==B?(t.useProgram(B),g=B,!0):!1}const P={[sr]:t.FUNC_ADD,[Ny]:t.FUNC_SUBTRACT,[Fy]:t.FUNC_REVERSE_SUBTRACT};P[By]=t.MIN,P[zy]=t.MAX;const V={[ky]:t.ZERO,[Hy]:t.ONE,[Vy]:t.SRC_COLOR,[uc]:t.SRC_ALPHA,[jy]:t.SRC_ALPHA_SATURATE,[Xy]:t.DST_COLOR,[Wy]:t.DST_ALPHA,[Gy]:t.ONE_MINUS_SRC_COLOR,[fc]:t.ONE_MINUS_SRC_ALPHA,[qy]:t.ONE_MINUS_DST_COLOR,[$y]:t.ONE_MINUS_DST_ALPHA,[Yy]:t.CONSTANT_COLOR,[Ky]:t.ONE_MINUS_CONSTANT_COLOR,[Zy]:t.CONSTANT_ALPHA,[Jy]:t.ONE_MINUS_CONSTANT_ALPHA};function w(B,Te,ie,ce,Ce,we,je,Mt,kt,lt){if(B===Fi){x===!0&&(Fe(t.BLEND),x=!1);return}if(x===!1&&(ye(t.BLEND),x=!0),B!==Oy){if(B!==m||lt!==T){if((h!==sr||_!==sr)&&(t.blendEquation(t.FUNC_ADD),h=sr,_=sr),lt)switch(B){case $r:t.blendFuncSeparate(t.ONE,t.ONE_MINUS_SRC_ALPHA,t.ONE,t.ONE_MINUS_SRC_ALPHA);break;case cd:t.blendFunc(t.ONE,t.ONE);break;case ud:t.blendFuncSeparate(t.ZERO,t.ONE_MINUS_SRC_COLOR,t.ZERO,t.ONE);break;case fd:t.blendFuncSeparate(t.ZERO,t.SRC_COLOR,t.ZERO,t.SRC_ALPHA);break;default:console.error("THREE.WebGLState: Invalid blending: ",B);break}else switch(B){case $r:t.blendFuncSeparate(t.SRC_ALPHA,t.ONE_MINUS_SRC_ALPHA,t.ONE,t.ONE_MINUS_SRC_ALPHA);break;case cd:t.blendFunc(t.SRC_ALPHA,t.ONE);break;case ud:t.blendFuncSeparate(t.ZERO,t.ONE_MINUS_SRC_COLOR,t.ZERO,t.ONE);break;case fd:t.blendFunc(t.ZERO,t.SRC_COLOR);break;default:console.error("THREE.WebGLState: Invalid blending: ",B);break}S=null,y=null,O=null,R=null,D.set(0,0,0),I=0,m=B,T=lt}return}Ce=Ce||Te,we=we||ie,je=je||ce,(Te!==h||Ce!==_)&&(t.blendEquationSeparate(P[Te],P[Ce]),h=Te,_=Ce),(ie!==S||ce!==y||we!==O||je!==R)&&(t.blendFuncSeparate(V[ie],V[ce],V[we],V[je]),S=ie,y=ce,O=we,R=je),(Mt.equals(D)===!1||kt!==I)&&(t.blendColor(Mt.r,Mt.g,Mt.b,kt),D.copy(Mt),I=kt),m=B,T=!1}function ne(B,Te){B.side===ai?Fe(t.CULL_FACE):ye(t.CULL_FACE);let ie=B.side===en;Te&&(ie=!ie),K(ie),B.blending===$r&&B.transparent===!1?w(Fi):w(B.blending,B.blendEquation,B.blendSrc,B.blendDst,B.blendEquationAlpha,B.blendSrcAlpha,B.blendDstAlpha,B.blendColor,B.blendAlpha,B.premultipliedAlpha),o.setFunc(B.depthFunc),o.setTest(B.depthTest),o.setMask(B.depthWrite),s.setMask(B.colorWrite);const ce=B.stencilWrite;a.setTest(ce),ce&&(a.setMask(B.stencilWriteMask),a.setFunc(B.stencilFunc,B.stencilRef,B.stencilFuncMask),a.setOp(B.stencilFail,B.stencilZFail,B.stencilZPass)),re(B.polygonOffset,B.polygonOffsetFactor,B.polygonOffsetUnits),B.alphaToCoverage===!0?ye(t.SAMPLE_ALPHA_TO_COVERAGE):Fe(t.SAMPLE_ALPHA_TO_COVERAGE)}function K(B){b!==B&&(B?t.frontFace(t.CW):t.frontFace(t.CCW),b=B)}function se(B){B!==Ly?(ye(t.CULL_FACE),B!==L&&(B===ld?t.cullFace(t.BACK):B===Uy?t.cullFace(t.FRONT):t.cullFace(t.FRONT_AND_BACK))):Fe(t.CULL_FACE),L=B}function j(B){B!==Q&&(J&&t.lineWidth(B),Q=B)}function re(B,Te,ie){B?(ye(t.POLYGON_OFFSET_FILL),($!==Te||ae!==ie)&&(t.polygonOffset(Te,ie),$=Te,ae=ie)):Fe(t.POLYGON_OFFSET_FILL)}function H(B){B?ye(t.SCISSOR_TEST):Fe(t.SCISSOR_TEST)}function M(B){B===void 0&&(B=t.TEXTURE0+le-1),_e!==B&&(t.activeTexture(B),_e=B)}function v(B,Te,ie){ie===void 0&&(_e===null?ie=t.TEXTURE0+le-1:ie=_e);let ce=Se[ie];ce===void 0&&(ce={type:void 0,texture:void 0},Se[ie]=ce),(ce.type!==B||ce.texture!==Te)&&(_e!==ie&&(t.activeTexture(ie),_e=ie),t.bindTexture(B,Te||Ae[B]),ce.type=B,ce.texture=Te)}function U(){const B=Se[_e];B!==void 0&&B.type!==void 0&&(t.bindTexture(B.type,null),B.type=void 0,B.texture=void 0)}function N(){try{t.compressedTexImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function W(){try{t.compressedTexImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function X(){try{t.texSubImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function me(){try{t.texSubImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function he(){try{t.compressedTexSubImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function xe(){try{t.compressedTexSubImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function ke(){try{t.texStorage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function de(){try{t.texStorage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function be(){try{t.texImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function He(){try{t.texImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function Le(B){Je.equals(B)===!1&&(t.scissor(B.x,B.y,B.z,B.w),Je.copy(B))}function Ee(B){ee.equals(B)===!1&&(t.viewport(B.x,B.y,B.z,B.w),ee.copy(B))}function Qe(B,Te){let ie=c.get(Te);ie===void 0&&(ie=new WeakMap,c.set(Te,ie));let ce=ie.get(B);ce===void 0&&(ce=t.getUniformBlockIndex(Te,B.name),ie.set(B,ce))}function Xe(B,Te){const ce=c.get(Te).get(B);l.get(Te)!==ce&&(t.uniformBlockBinding(Te,ce,B.__bindingPointIndex),l.set(Te,ce))}function mt(){t.disable(t.BLEND),t.disable(t.CULL_FACE),t.disable(t.DEPTH_TEST),t.disable(t.POLYGON_OFFSET_FILL),t.disable(t.SCISSOR_TEST),t.disable(t.STENCIL_TEST),t.disable(t.SAMPLE_ALPHA_TO_COVERAGE),t.blendEquation(t.FUNC_ADD),t.blendFunc(t.ONE,t.ZERO),t.blendFuncSeparate(t.ONE,t.ZERO,t.ONE,t.ZERO),t.blendColor(0,0,0,0),t.colorMask(!0,!0,!0,!0),t.clearColor(0,0,0,0),t.depthMask(!0),t.depthFunc(t.LESS),o.setReversed(!1),t.clearDepth(1),t.stencilMask(4294967295),t.stencilFunc(t.ALWAYS,0,4294967295),t.stencilOp(t.KEEP,t.KEEP,t.KEEP),t.clearStencil(0),t.cullFace(t.BACK),t.frontFace(t.CCW),t.polygonOffset(0,0),t.activeTexture(t.TEXTURE0),t.bindFramebuffer(t.FRAMEBUFFER,null),t.bindFramebuffer(t.DRAW_FRAMEBUFFER,null),t.bindFramebuffer(t.READ_FRAMEBUFFER,null),t.useProgram(null),t.lineWidth(1),t.scissor(0,0,t.canvas.width,t.canvas.height),t.viewport(0,0,t.canvas.width,t.canvas.height),u={},_e=null,Se={},f={},d=new WeakMap,p=[],g=null,x=!1,m=null,h=null,S=null,y=null,_=null,O=null,R=null,D=new ft(0,0,0),I=0,T=!1,b=null,L=null,Q=null,$=null,ae=null,Je.set(0,0,t.canvas.width,t.canvas.height),ee.set(0,0,t.canvas.width,t.canvas.height),s.reset(),o.reset(),a.reset()}return{buffers:{color:s,depth:o,stencil:a},enable:ye,disable:Fe,bindFramebuffer:ze,drawBuffers:Pe,useProgram:A,setBlending:w,setMaterial:ne,setFlipSided:K,setCullFace:se,setLineWidth:j,setPolygonOffset:re,setScissorTest:H,activeTexture:M,bindTexture:v,unbindTexture:U,compressedTexImage2D:N,compressedTexImage3D:W,texImage2D:be,texImage3D:He,updateUBOMapping:Qe,uniformBlockBinding:Xe,texStorage2D:ke,texStorage3D:de,texSubImage2D:X,texSubImage3D:me,compressedTexSubImage2D:he,compressedTexSubImage3D:xe,scissor:Le,viewport:Ee,reset:mt}}function sh(t,e,n,i){const r=EA(i);switch(n){case Dm:return t*e;case Um:return t*e;case Im:return t*e*2;case Om:return t*e/r.components*r.byteLength;case Cu:return t*e/r.components*r.byteLength;case Nm:return t*e*2/r.components*r.byteLength;case Pu:return t*e*2/r.components*r.byteLength;case Lm:return t*e*3/r.components*r.byteLength;case bn:return t*e*4/r.components*r.byteLength;case Du:return t*e*4/r.components*r.byteLength;case ta:case na:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*8;case ia:case ra:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case bc:case Ac:return Math.max(t,16)*Math.max(e,8)/4;case Ec:case Tc:return Math.max(t,8)*Math.max(e,8)/2;case wc:case Rc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*8;case Cc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case Pc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case Dc:return Math.floor((t+4)/5)*Math.floor((e+3)/4)*16;case Lc:return Math.floor((t+4)/5)*Math.floor((e+4)/5)*16;case Uc:return Math.floor((t+5)/6)*Math.floor((e+4)/5)*16;case Ic:return Math.floor((t+5)/6)*Math.floor((e+5)/6)*16;case Oc:return Math.floor((t+7)/8)*Math.floor((e+4)/5)*16;case Nc:return Math.floor((t+7)/8)*Math.floor((e+5)/6)*16;case Fc:return Math.floor((t+7)/8)*Math.floor((e+7)/8)*16;case Bc:return Math.floor((t+9)/10)*Math.floor((e+4)/5)*16;case zc:return Math.floor((t+9)/10)*Math.floor((e+5)/6)*16;case kc:return Math.floor((t+9)/10)*Math.floor((e+7)/8)*16;case Hc:return Math.floor((t+9)/10)*Math.floor((e+9)/10)*16;case Vc:return Math.floor((t+11)/12)*Math.floor((e+9)/10)*16;case Gc:return Math.floor((t+11)/12)*Math.floor((e+11)/12)*16;case sa:case Wc:case $c:return Math.ceil(t/4)*Math.ceil(e/4)*16;case Fm:case Xc:return Math.ceil(t/4)*Math.ceil(e/4)*8;case qc:case jc:return Math.ceil(t/4)*Math.ceil(e/4)*16}throw new Error(`Unable to determine texture byte length for ${n} format.`)}function EA(t){switch(t){case _i:case Rm:return{byteLength:1,components:1};case Zs:case Cm:case ao:return{byteLength:2,components:1};case wu:case Ru:return{byteLength:2,components:4};case xr:case Au:case li:return{byteLength:4,components:1};case Pm:return{byteLength:4,components:3}}throw new Error(`Unknown texture type ${t}.`)}function bA(t,e,n,i,r,s,o){const a=e.has("WEBGL_multisampled_render_to_texture")?e.get("WEBGL_multisampled_render_to_texture"):null,l=typeof navigator>"u"?!1:/OculusBrowser/g.test(navigator.userAgent),c=new pt,u=new WeakMap;let f;const d=new WeakMap;let p=!1;try{p=typeof OffscreenCanvas<"u"&&new OffscreenCanvas(1,1).getContext("2d")!==null}catch{}function g(M,v){return p?new OffscreenCanvas(M,v):xa("canvas")}function x(M,v,U){let N=1;const W=H(M);if((W.width>U||W.height>U)&&(N=U/Math.max(W.width,W.height)),N<1)if(typeof HTMLImageElement<"u"&&M instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&M instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&M instanceof ImageBitmap||typeof VideoFrame<"u"&&M instanceof VideoFrame){const X=Math.floor(N*W.width),me=Math.floor(N*W.height);f===void 0&&(f=g(X,me));const he=v?g(X,me):f;return he.width=X,he.height=me,he.getContext("2d").drawImage(M,0,0,X,me),console.warn("THREE.WebGLRenderer: Texture has been resized from ("+W.width+"x"+W.height+") to ("+X+"x"+me+")."),he}else return"data"in M&&console.warn("THREE.WebGLRenderer: Image in DataTexture is too big ("+W.width+"x"+W.height+")."),M;return M}function m(M){return M.generateMipmaps}function h(M){t.generateMipmap(M)}function S(M){return M.isWebGLCubeRenderTarget?t.TEXTURE_CUBE_MAP:M.isWebGL3DRenderTarget?t.TEXTURE_3D:M.isWebGLArrayRenderTarget||M.isCompressedArrayTexture?t.TEXTURE_2D_ARRAY:t.TEXTURE_2D}function y(M,v,U,N,W=!1){if(M!==null){if(t[M]!==void 0)return t[M];console.warn("THREE.WebGLRenderer: Attempt to use non-existing WebGL internal format '"+M+"'")}let X=v;if(v===t.RED&&(U===t.FLOAT&&(X=t.R32F),U===t.HALF_FLOAT&&(X=t.R16F),U===t.UNSIGNED_BYTE&&(X=t.R8)),v===t.RED_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.R8UI),U===t.UNSIGNED_SHORT&&(X=t.R16UI),U===t.UNSIGNED_INT&&(X=t.R32UI),U===t.BYTE&&(X=t.R8I),U===t.SHORT&&(X=t.R16I),U===t.INT&&(X=t.R32I)),v===t.RG&&(U===t.FLOAT&&(X=t.RG32F),U===t.HALF_FLOAT&&(X=t.RG16F),U===t.UNSIGNED_BYTE&&(X=t.RG8)),v===t.RG_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RG8UI),U===t.UNSIGNED_SHORT&&(X=t.RG16UI),U===t.UNSIGNED_INT&&(X=t.RG32UI),U===t.BYTE&&(X=t.RG8I),U===t.SHORT&&(X=t.RG16I),U===t.INT&&(X=t.RG32I)),v===t.RGB_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RGB8UI),U===t.UNSIGNED_SHORT&&(X=t.RGB16UI),U===t.UNSIGNED_INT&&(X=t.RGB32UI),U===t.BYTE&&(X=t.RGB8I),U===t.SHORT&&(X=t.RGB16I),U===t.INT&&(X=t.RGB32I)),v===t.RGBA_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RGBA8UI),U===t.UNSIGNED_SHORT&&(X=t.RGBA16UI),U===t.UNSIGNED_INT&&(X=t.RGBA32UI),U===t.BYTE&&(X=t.RGBA8I),U===t.SHORT&&(X=t.RGBA16I),U===t.INT&&(X=t.RGBA32I)),v===t.RGB&&U===t.UNSIGNED_INT_5_9_9_9_REV&&(X=t.RGB9_E5),v===t.RGBA){const me=W?Na:it.getTransfer(N);U===t.FLOAT&&(X=t.RGBA32F),U===t.HALF_FLOAT&&(X=t.RGBA16F),U===t.UNSIGNED_BYTE&&(X=me===ct?t.SRGB8_ALPHA8:t.RGBA8),U===t.UNSIGNED_SHORT_4_4_4_4&&(X=t.RGBA4),U===t.UNSIGNED_SHORT_5_5_5_1&&(X=t.RGB5_A1)}return(X===t.R16F||X===t.R32F||X===t.RG16F||X===t.RG32F||X===t.RGBA16F||X===t.RGBA32F)&&e.get("EXT_color_buffer_float"),X}function _(M,v){let U;return M?v===null||v===xr||v===es?U=t.DEPTH24_STENCIL8:v===li?U=t.DEPTH32F_STENCIL8:v===Zs&&(U=t.DEPTH24_STENCIL8,console.warn("DepthTexture: 16 bit depth attachment is not supported with stencil. Using 24-bit attachment.")):v===null||v===xr||v===es?U=t.DEPTH_COMPONENT24:v===li?U=t.DEPTH_COMPONENT32F:v===Zs&&(U=t.DEPTH_COMPONENT16),U}function O(M,v){return m(M)===!0||M.isFramebufferTexture&&M.minFilter!==wn&&M.minFilter!==zn?Math.log2(Math.max(v.width,v.height))+1:M.mipmaps!==void 0&&M.mipmaps.length>0?M.mipmaps.length:M.isCompressedTexture&&Array.isArray(M.image)?v.mipmaps.length:1}function R(M){const v=M.target;v.removeEventListener("dispose",R),I(v),v.isVideoTexture&&u.delete(v)}function D(M){const v=M.target;v.removeEventListener("dispose",D),b(v)}function I(M){const v=i.get(M);if(v.__webglInit===void 0)return;const U=M.source,N=d.get(U);if(N){const W=N[v.__cacheKey];W.usedTimes--,W.usedTimes===0&&T(M),Object.keys(N).length===0&&d.delete(U)}i.remove(M)}function T(M){const v=i.get(M);t.deleteTexture(v.__webglTexture);const U=M.source,N=d.get(U);delete N[v.__cacheKey],o.memory.textures--}function b(M){const v=i.get(M);if(M.depthTexture&&(M.depthTexture.dispose(),i.remove(M.depthTexture)),M.isWebGLCubeRenderTarget)for(let N=0;N<6;N++){if(Array.isArray(v.__webglFramebuffer[N]))for(let W=0;W<v.__webglFramebuffer[N].length;W++)t.deleteFramebuffer(v.__webglFramebuffer[N][W]);else t.deleteFramebuffer(v.__webglFramebuffer[N]);v.__webglDepthbuffer&&t.deleteRenderbuffer(v.__webglDepthbuffer[N])}else{if(Array.isArray(v.__webglFramebuffer))for(let N=0;N<v.__webglFramebuffer.length;N++)t.deleteFramebuffer(v.__webglFramebuffer[N]);else t.deleteFramebuffer(v.__webglFramebuffer);if(v.__webglDepthbuffer&&t.deleteRenderbuffer(v.__webglDepthbuffer),v.__webglMultisampledFramebuffer&&t.deleteFramebuffer(v.__webglMultisampledFramebuffer),v.__webglColorRenderbuffer)for(let N=0;N<v.__webglColorRenderbuffer.length;N++)v.__webglColorRenderbuffer[N]&&t.deleteRenderbuffer(v.__webglColorRenderbuffer[N]);v.__webglDepthRenderbuffer&&t.deleteRenderbuffer(v.__webglDepthRenderbuffer)}const U=M.textures;for(let N=0,W=U.length;N<W;N++){const X=i.get(U[N]);X.__webglTexture&&(t.deleteTexture(X.__webglTexture),o.memory.textures--),i.remove(U[N])}i.remove(M)}let L=0;function Q(){L=0}function $(){const M=L;return M>=r.maxTextures&&console.warn("THREE.WebGLTextures: Trying to use "+M+" texture units while this GPU supports only "+r.maxTextures),L+=1,M}function ae(M){const v=[];return v.push(M.wrapS),v.push(M.wrapT),v.push(M.wrapR||0),v.push(M.magFilter),v.push(M.minFilter),v.push(M.anisotropy),v.push(M.internalFormat),v.push(M.format),v.push(M.type),v.push(M.generateMipmaps),v.push(M.premultiplyAlpha),v.push(M.flipY),v.push(M.unpackAlignment),v.push(M.colorSpace),v.join()}function le(M,v){const U=i.get(M);if(M.isVideoTexture&&j(M),M.isRenderTargetTexture===!1&&M.version>0&&U.__version!==M.version){const N=M.image;if(N===null)console.warn("THREE.WebGLRenderer: Texture marked for update but no image data found.");else if(N.complete===!1)console.warn("THREE.WebGLRenderer: Texture marked for update but image is incomplete");else{ee(U,M,v);return}}n.bindTexture(t.TEXTURE_2D,U.__webglTexture,t.TEXTURE0+v)}function J(M,v){const U=i.get(M);if(M.version>0&&U.__version!==M.version){ee(U,M,v);return}n.bindTexture(t.TEXTURE_2D_ARRAY,U.__webglTexture,t.TEXTURE0+v)}function te(M,v){const U=i.get(M);if(M.version>0&&U.__version!==M.version){ee(U,M,v);return}n.bindTexture(t.TEXTURE_3D,U.__webglTexture,t.TEXTURE0+v)}function G(M,v){const U=i.get(M);if(M.version>0&&U.__version!==M.version){pe(U,M,v);return}n.bindTexture(t.TEXTURE_CUBE_MAP,U.__webglTexture,t.TEXTURE0+v)}const _e={[Sc]:t.REPEAT,[ur]:t.CLAMP_TO_EDGE,[Mc]:t.MIRRORED_REPEAT},Se={[wn]:t.NEAREST,[lS]:t.NEAREST_MIPMAP_NEAREST,[So]:t.NEAREST_MIPMAP_LINEAR,[zn]:t.LINEAR,[fl]:t.LINEAR_MIPMAP_NEAREST,[fr]:t.LINEAR_MIPMAP_LINEAR},De={[hS]:t.NEVER,[xS]:t.ALWAYS,[pS]:t.LESS,[Bm]:t.LEQUAL,[mS]:t.EQUAL,[vS]:t.GEQUAL,[gS]:t.GREATER,[_S]:t.NOTEQUAL};function Be(M,v){if(v.type===li&&e.has("OES_texture_float_linear")===!1&&(v.magFilter===zn||v.magFilter===fl||v.magFilter===So||v.magFilter===fr||v.minFilter===zn||v.minFilter===fl||v.minFilter===So||v.minFilter===fr)&&console.warn("THREE.WebGLRenderer: Unable to use linear filtering with floating point textures. OES_texture_float_linear not supported on this device."),t.texParameteri(M,t.TEXTURE_WRAP_S,_e[v.wrapS]),t.texParameteri(M,t.TEXTURE_WRAP_T,_e[v.wrapT]),(M===t.TEXTURE_3D||M===t.TEXTURE_2D_ARRAY)&&t.texParameteri(M,t.TEXTURE_WRAP_R,_e[v.wrapR]),t.texParameteri(M,t.TEXTURE_MAG_FILTER,Se[v.magFilter]),t.texParameteri(M,t.TEXTURE_MIN_FILTER,Se[v.minFilter]),v.compareFunction&&(t.texParameteri(M,t.TEXTURE_COMPARE_MODE,t.COMPARE_REF_TO_TEXTURE),t.texParameteri(M,t.TEXTURE_COMPARE_FUNC,De[v.compareFunction])),e.has("EXT_texture_filter_anisotropic")===!0){if(v.magFilter===wn||v.minFilter!==So&&v.minFilter!==fr||v.type===li&&e.has("OES_texture_float_linear")===!1)return;if(v.anisotropy>1||i.get(v).__currentAnisotropy){const U=e.get("EXT_texture_filter_anisotropic");t.texParameterf(M,U.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(v.anisotropy,r.getMaxAnisotropy())),i.get(v).__currentAnisotropy=v.anisotropy}}}function Je(M,v){let U=!1;M.__webglInit===void 0&&(M.__webglInit=!0,v.addEventListener("dispose",R));const N=v.source;let W=d.get(N);W===void 0&&(W={},d.set(N,W));const X=ae(v);if(X!==M.__cacheKey){W[X]===void 0&&(W[X]={texture:t.createTexture(),usedTimes:0},o.memory.textures++,U=!0),W[X].usedTimes++;const me=W[M.__cacheKey];me!==void 0&&(W[M.__cacheKey].usedTimes--,me.usedTimes===0&&T(v)),M.__cacheKey=X,M.__webglTexture=W[X].texture}return U}function ee(M,v,U){let N=t.TEXTURE_2D;(v.isDataArrayTexture||v.isCompressedArrayTexture)&&(N=t.TEXTURE_2D_ARRAY),v.isData3DTexture&&(N=t.TEXTURE_3D);const W=Je(M,v),X=v.source;n.bindTexture(N,M.__webglTexture,t.TEXTURE0+U);const me=i.get(X);if(X.version!==me.__version||W===!0){n.activeTexture(t.TEXTURE0+U);const he=it.getPrimaries(it.workingColorSpace),xe=v.colorSpace===Oi?null:it.getPrimaries(v.colorSpace),ke=v.colorSpace===Oi||he===xe?t.NONE:t.BROWSER_DEFAULT_WEBGL;t.pixelStorei(t.UNPACK_FLIP_Y_WEBGL,v.flipY),t.pixelStorei(t.UNPACK_PREMULTIPLY_ALPHA_WEBGL,v.premultiplyAlpha),t.pixelStorei(t.UNPACK_ALIGNMENT,v.unpackAlignment),t.pixelStorei(t.UNPACK_COLORSPACE_CONVERSION_WEBGL,ke);let de=x(v.image,!1,r.maxTextureSize);de=re(v,de);const be=s.convert(v.format,v.colorSpace),He=s.convert(v.type);let Le=y(v.internalFormat,be,He,v.colorSpace,v.isVideoTexture);Be(N,v);let Ee;const Qe=v.mipmaps,Xe=v.isVideoTexture!==!0,mt=me.__version===void 0||W===!0,B=X.dataReady,Te=O(v,de);if(v.isDepthTexture)Le=_(v.format===ts,v.type),mt&&(Xe?n.texStorage2D(t.TEXTURE_2D,1,Le,de.width,de.height):n.texImage2D(t.TEXTURE_2D,0,Le,de.width,de.height,0,be,He,null));else if(v.isDataTexture)if(Qe.length>0){Xe&&mt&&n.texStorage2D(t.TEXTURE_2D,Te,Le,Qe[0].width,Qe[0].height);for(let ie=0,ce=Qe.length;ie<ce;ie++)Ee=Qe[ie],Xe?B&&n.texSubImage2D(t.TEXTURE_2D,ie,0,0,Ee.width,Ee.height,be,He,Ee.data):n.texImage2D(t.TEXTURE_2D,ie,Le,Ee.width,Ee.height,0,be,He,Ee.data);v.generateMipmaps=!1}else Xe?(mt&&n.texStorage2D(t.TEXTURE_2D,Te,Le,de.width,de.height),B&&n.texSubImage2D(t.TEXTURE_2D,0,0,0,de.width,de.height,be,He,de.data)):n.texImage2D(t.TEXTURE_2D,0,Le,de.width,de.height,0,be,He,de.data);else if(v.isCompressedTexture)if(v.isCompressedArrayTexture){Xe&&mt&&n.texStorage3D(t.TEXTURE_2D_ARRAY,Te,Le,Qe[0].width,Qe[0].height,de.depth);for(let ie=0,ce=Qe.length;ie<ce;ie++)if(Ee=Qe[ie],v.format!==bn)if(be!==null)if(Xe){if(B)if(v.layerUpdates.size>0){const Ce=sh(Ee.width,Ee.height,v.format,v.type);for(const we of v.layerUpdates){const je=Ee.data.subarray(we*Ce/Ee.data.BYTES_PER_ELEMENT,(we+1)*Ce/Ee.data.BYTES_PER_ELEMENT);n.compressedTexSubImage3D(t.TEXTURE_2D_ARRAY,ie,0,0,we,Ee.width,Ee.height,1,be,je)}v.clearLayerUpdates()}else n.compressedTexSubImage3D(t.TEXTURE_2D_ARRAY,ie,0,0,0,Ee.width,Ee.height,de.depth,be,Ee.data)}else n.compressedTexImage3D(t.TEXTURE_2D_ARRAY,ie,Le,Ee.width,Ee.height,de.depth,0,Ee.data,0,0);else console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()");else Xe?B&&n.texSubImage3D(t.TEXTURE_2D_ARRAY,ie,0,0,0,Ee.width,Ee.height,de.depth,be,He,Ee.data):n.texImage3D(t.TEXTURE_2D_ARRAY,ie,Le,Ee.width,Ee.height,de.depth,0,be,He,Ee.data)}else{Xe&&mt&&n.texStorage2D(t.TEXTURE_2D,Te,Le,Qe[0].width,Qe[0].height);for(let ie=0,ce=Qe.length;ie<ce;ie++)Ee=Qe[ie],v.format!==bn?be!==null?Xe?B&&n.compressedTexSubImage2D(t.TEXTURE_2D,ie,0,0,Ee.width,Ee.height,be,Ee.data):n.compressedTexImage2D(t.TEXTURE_2D,ie,Le,Ee.width,Ee.height,0,Ee.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()"):Xe?B&&n.texSubImage2D(t.TEXTURE_2D,ie,0,0,Ee.width,Ee.height,be,He,Ee.data):n.texImage2D(t.TEXTURE_2D,ie,Le,Ee.width,Ee.height,0,be,He,Ee.data)}else if(v.isDataArrayTexture)if(Xe){if(mt&&n.texStorage3D(t.TEXTURE_2D_ARRAY,Te,Le,de.width,de.height,de.depth),B)if(v.layerUpdates.size>0){const ie=sh(de.width,de.height,v.format,v.type);for(const ce of v.layerUpdates){const Ce=de.data.subarray(ce*ie/de.data.BYTES_PER_ELEMENT,(ce+1)*ie/de.data.BYTES_PER_ELEMENT);n.texSubImage3D(t.TEXTURE_2D_ARRAY,0,0,0,ce,de.width,de.height,1,be,He,Ce)}v.clearLayerUpdates()}else n.texSubImage3D(t.TEXTURE_2D_ARRAY,0,0,0,0,de.width,de.height,de.depth,be,He,de.data)}else n.texImage3D(t.TEXTURE_2D_ARRAY,0,Le,de.width,de.height,de.depth,0,be,He,de.data);else if(v.isData3DTexture)Xe?(mt&&n.texStorage3D(t.TEXTURE_3D,Te,Le,de.width,de.height,de.depth),B&&n.texSubImage3D(t.TEXTURE_3D,0,0,0,0,de.width,de.height,de.depth,be,He,de.data)):n.texImage3D(t.TEXTURE_3D,0,Le,de.width,de.height,de.depth,0,be,He,de.data);else if(v.isFramebufferTexture){if(mt)if(Xe)n.texStorage2D(t.TEXTURE_2D,Te,Le,de.width,de.height);else{let ie=de.width,ce=de.height;for(let Ce=0;Ce<Te;Ce++)n.texImage2D(t.TEXTURE_2D,Ce,Le,ie,ce,0,be,He,null),ie>>=1,ce>>=1}}else if(Qe.length>0){if(Xe&&mt){const ie=H(Qe[0]);n.texStorage2D(t.TEXTURE_2D,Te,Le,ie.width,ie.height)}for(let ie=0,ce=Qe.length;ie<ce;ie++)Ee=Qe[ie],Xe?B&&n.texSubImage2D(t.TEXTURE_2D,ie,0,0,be,He,Ee):n.texImage2D(t.TEXTURE_2D,ie,Le,be,He,Ee);v.generateMipmaps=!1}else if(Xe){if(mt){const ie=H(de);n.texStorage2D(t.TEXTURE_2D,Te,Le,ie.width,ie.height)}B&&n.texSubImage2D(t.TEXTURE_2D,0,0,0,be,He,de)}else n.texImage2D(t.TEXTURE_2D,0,Le,be,He,de);m(v)&&h(N),me.__version=X.version,v.onUpdate&&v.onUpdate(v)}M.__version=v.version}function pe(M,v,U){if(v.image.length!==6)return;const N=Je(M,v),W=v.source;n.bindTexture(t.TEXTURE_CUBE_MAP,M.__webglTexture,t.TEXTURE0+U);const X=i.get(W);if(W.version!==X.__version||N===!0){n.activeTexture(t.TEXTURE0+U);const me=it.getPrimaries(it.workingColorSpace),he=v.colorSpace===Oi?null:it.getPrimaries(v.colorSpace),xe=v.colorSpace===Oi||me===he?t.NONE:t.BROWSER_DEFAULT_WEBGL;t.pixelStorei(t.UNPACK_FLIP_Y_WEBGL,v.flipY),t.pixelStorei(t.UNPACK_PREMULTIPLY_ALPHA_WEBGL,v.premultiplyAlpha),t.pixelStorei(t.UNPACK_ALIGNMENT,v.unpackAlignment),t.pixelStorei(t.UNPACK_COLORSPACE_CONVERSION_WEBGL,xe);const ke=v.isCompressedTexture||v.image[0].isCompressedTexture,de=v.image[0]&&v.image[0].isDataTexture,be=[];for(let ce=0;ce<6;ce++)!ke&&!de?be[ce]=x(v.image[ce],!0,r.maxCubemapSize):be[ce]=de?v.image[ce].image:v.image[ce],be[ce]=re(v,be[ce]);const He=be[0],Le=s.convert(v.format,v.colorSpace),Ee=s.convert(v.type),Qe=y(v.internalFormat,Le,Ee,v.colorSpace),Xe=v.isVideoTexture!==!0,mt=X.__version===void 0||N===!0,B=W.dataReady;let Te=O(v,He);Be(t.TEXTURE_CUBE_MAP,v);let ie;if(ke){Xe&&mt&&n.texStorage2D(t.TEXTURE_CUBE_MAP,Te,Qe,He.width,He.height);for(let ce=0;ce<6;ce++){ie=be[ce].mipmaps;for(let Ce=0;Ce<ie.length;Ce++){const we=ie[Ce];v.format!==bn?Le!==null?Xe?B&&n.compressedTexSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce,0,0,we.width,we.height,Le,we.data):n.compressedTexImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce,Qe,we.width,we.height,0,we.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .setTextureCube()"):Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce,0,0,we.width,we.height,Le,Ee,we.data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce,Qe,we.width,we.height,0,Le,Ee,we.data)}}}else{if(ie=v.mipmaps,Xe&&mt){ie.length>0&&Te++;const ce=H(be[0]);n.texStorage2D(t.TEXTURE_CUBE_MAP,Te,Qe,ce.width,ce.height)}for(let ce=0;ce<6;ce++)if(de){Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,0,0,0,be[ce].width,be[ce].height,Le,Ee,be[ce].data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,0,Qe,be[ce].width,be[ce].height,0,Le,Ee,be[ce].data);for(let Ce=0;Ce<ie.length;Ce++){const je=ie[Ce].image[ce].image;Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce+1,0,0,je.width,je.height,Le,Ee,je.data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce+1,Qe,je.width,je.height,0,Le,Ee,je.data)}}else{Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,0,0,0,Le,Ee,be[ce]):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,0,Qe,Le,Ee,be[ce]);for(let Ce=0;Ce<ie.length;Ce++){const we=ie[Ce];Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce+1,0,0,Le,Ee,we.image[ce]):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ce,Ce+1,Qe,Le,Ee,we.image[ce])}}}m(v)&&h(t.TEXTURE_CUBE_MAP),X.__version=W.version,v.onUpdate&&v.onUpdate(v)}M.__version=v.version}function Ae(M,v,U,N,W,X){const me=s.convert(U.format,U.colorSpace),he=s.convert(U.type),xe=y(U.internalFormat,me,he,U.colorSpace),ke=i.get(v),de=i.get(U);if(de.__renderTarget=v,!ke.__hasExternalTextures){const be=Math.max(1,v.width>>X),He=Math.max(1,v.height>>X);W===t.TEXTURE_3D||W===t.TEXTURE_2D_ARRAY?n.texImage3D(W,X,xe,be,He,v.depth,0,me,he,null):n.texImage2D(W,X,xe,be,He,0,me,he,null)}n.bindFramebuffer(t.FRAMEBUFFER,M),se(v)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,N,W,de.__webglTexture,0,K(v)):(W===t.TEXTURE_2D||W>=t.TEXTURE_CUBE_MAP_POSITIVE_X&&W<=t.TEXTURE_CUBE_MAP_NEGATIVE_Z)&&t.framebufferTexture2D(t.FRAMEBUFFER,N,W,de.__webglTexture,X),n.bindFramebuffer(t.FRAMEBUFFER,null)}function ye(M,v,U){if(t.bindRenderbuffer(t.RENDERBUFFER,M),v.depthBuffer){const N=v.depthTexture,W=N&&N.isDepthTexture?N.type:null,X=_(v.stencilBuffer,W),me=v.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,he=K(v);se(v)?a.renderbufferStorageMultisampleEXT(t.RENDERBUFFER,he,X,v.width,v.height):U?t.renderbufferStorageMultisample(t.RENDERBUFFER,he,X,v.width,v.height):t.renderbufferStorage(t.RENDERBUFFER,X,v.width,v.height),t.framebufferRenderbuffer(t.FRAMEBUFFER,me,t.RENDERBUFFER,M)}else{const N=v.textures;for(let W=0;W<N.length;W++){const X=N[W],me=s.convert(X.format,X.colorSpace),he=s.convert(X.type),xe=y(X.internalFormat,me,he,X.colorSpace),ke=K(v);U&&se(v)===!1?t.renderbufferStorageMultisample(t.RENDERBUFFER,ke,xe,v.width,v.height):se(v)?a.renderbufferStorageMultisampleEXT(t.RENDERBUFFER,ke,xe,v.width,v.height):t.renderbufferStorage(t.RENDERBUFFER,xe,v.width,v.height)}}t.bindRenderbuffer(t.RENDERBUFFER,null)}function Fe(M,v){if(v&&v.isWebGLCubeRenderTarget)throw new Error("Depth Texture with cube render targets is not supported");if(n.bindFramebuffer(t.FRAMEBUFFER,M),!(v.depthTexture&&v.depthTexture.isDepthTexture))throw new Error("renderTarget.depthTexture must be an instance of THREE.DepthTexture");const N=i.get(v.depthTexture);N.__renderTarget=v,(!N.__webglTexture||v.depthTexture.image.width!==v.width||v.depthTexture.image.height!==v.height)&&(v.depthTexture.image.width=v.width,v.depthTexture.image.height=v.height,v.depthTexture.needsUpdate=!0),le(v.depthTexture,0);const W=N.__webglTexture,X=K(v);if(v.depthTexture.format===Xr)se(v)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,t.DEPTH_ATTACHMENT,t.TEXTURE_2D,W,0,X):t.framebufferTexture2D(t.FRAMEBUFFER,t.DEPTH_ATTACHMENT,t.TEXTURE_2D,W,0);else if(v.depthTexture.format===ts)se(v)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,t.DEPTH_STENCIL_ATTACHMENT,t.TEXTURE_2D,W,0,X):t.framebufferTexture2D(t.FRAMEBUFFER,t.DEPTH_STENCIL_ATTACHMENT,t.TEXTURE_2D,W,0);else throw new Error("Unknown depthTexture format")}function ze(M){const v=i.get(M),U=M.isWebGLCubeRenderTarget===!0;if(v.__boundDepthTexture!==M.depthTexture){const N=M.depthTexture;if(v.__depthDisposeCallback&&v.__depthDisposeCallback(),N){const W=()=>{delete v.__boundDepthTexture,delete v.__depthDisposeCallback,N.removeEventListener("dispose",W)};N.addEventListener("dispose",W),v.__depthDisposeCallback=W}v.__boundDepthTexture=N}if(M.depthTexture&&!v.__autoAllocateDepthBuffer){if(U)throw new Error("target.depthTexture not supported in Cube render targets");Fe(v.__webglFramebuffer,M)}else if(U){v.__webglDepthbuffer=[];for(let N=0;N<6;N++)if(n.bindFramebuffer(t.FRAMEBUFFER,v.__webglFramebuffer[N]),v.__webglDepthbuffer[N]===void 0)v.__webglDepthbuffer[N]=t.createRenderbuffer(),ye(v.__webglDepthbuffer[N],M,!1);else{const W=M.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,X=v.__webglDepthbuffer[N];t.bindRenderbuffer(t.RENDERBUFFER,X),t.framebufferRenderbuffer(t.FRAMEBUFFER,W,t.RENDERBUFFER,X)}}else if(n.bindFramebuffer(t.FRAMEBUFFER,v.__webglFramebuffer),v.__webglDepthbuffer===void 0)v.__webglDepthbuffer=t.createRenderbuffer(),ye(v.__webglDepthbuffer,M,!1);else{const N=M.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,W=v.__webglDepthbuffer;t.bindRenderbuffer(t.RENDERBUFFER,W),t.framebufferRenderbuffer(t.FRAMEBUFFER,N,t.RENDERBUFFER,W)}n.bindFramebuffer(t.FRAMEBUFFER,null)}function Pe(M,v,U){const N=i.get(M);v!==void 0&&Ae(N.__webglFramebuffer,M,M.texture,t.COLOR_ATTACHMENT0,t.TEXTURE_2D,0),U!==void 0&&ze(M)}function A(M){const v=M.texture,U=i.get(M),N=i.get(v);M.addEventListener("dispose",D);const W=M.textures,X=M.isWebGLCubeRenderTarget===!0,me=W.length>1;if(me||(N.__webglTexture===void 0&&(N.__webglTexture=t.createTexture()),N.__version=v.version,o.memory.textures++),X){U.__webglFramebuffer=[];for(let he=0;he<6;he++)if(v.mipmaps&&v.mipmaps.length>0){U.__webglFramebuffer[he]=[];for(let xe=0;xe<v.mipmaps.length;xe++)U.__webglFramebuffer[he][xe]=t.createFramebuffer()}else U.__webglFramebuffer[he]=t.createFramebuffer()}else{if(v.mipmaps&&v.mipmaps.length>0){U.__webglFramebuffer=[];for(let he=0;he<v.mipmaps.length;he++)U.__webglFramebuffer[he]=t.createFramebuffer()}else U.__webglFramebuffer=t.createFramebuffer();if(me)for(let he=0,xe=W.length;he<xe;he++){const ke=i.get(W[he]);ke.__webglTexture===void 0&&(ke.__webglTexture=t.createTexture(),o.memory.textures++)}if(M.samples>0&&se(M)===!1){U.__webglMultisampledFramebuffer=t.createFramebuffer(),U.__webglColorRenderbuffer=[],n.bindFramebuffer(t.FRAMEBUFFER,U.__webglMultisampledFramebuffer);for(let he=0;he<W.length;he++){const xe=W[he];U.__webglColorRenderbuffer[he]=t.createRenderbuffer(),t.bindRenderbuffer(t.RENDERBUFFER,U.__webglColorRenderbuffer[he]);const ke=s.convert(xe.format,xe.colorSpace),de=s.convert(xe.type),be=y(xe.internalFormat,ke,de,xe.colorSpace,M.isXRRenderTarget===!0),He=K(M);t.renderbufferStorageMultisample(t.RENDERBUFFER,He,be,M.width,M.height),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+he,t.RENDERBUFFER,U.__webglColorRenderbuffer[he])}t.bindRenderbuffer(t.RENDERBUFFER,null),M.depthBuffer&&(U.__webglDepthRenderbuffer=t.createRenderbuffer(),ye(U.__webglDepthRenderbuffer,M,!0)),n.bindFramebuffer(t.FRAMEBUFFER,null)}}if(X){n.bindTexture(t.TEXTURE_CUBE_MAP,N.__webglTexture),Be(t.TEXTURE_CUBE_MAP,v);for(let he=0;he<6;he++)if(v.mipmaps&&v.mipmaps.length>0)for(let xe=0;xe<v.mipmaps.length;xe++)Ae(U.__webglFramebuffer[he][xe],M,v,t.COLOR_ATTACHMENT0,t.TEXTURE_CUBE_MAP_POSITIVE_X+he,xe);else Ae(U.__webglFramebuffer[he],M,v,t.COLOR_ATTACHMENT0,t.TEXTURE_CUBE_MAP_POSITIVE_X+he,0);m(v)&&h(t.TEXTURE_CUBE_MAP),n.unbindTexture()}else if(me){for(let he=0,xe=W.length;he<xe;he++){const ke=W[he],de=i.get(ke);n.bindTexture(t.TEXTURE_2D,de.__webglTexture),Be(t.TEXTURE_2D,ke),Ae(U.__webglFramebuffer,M,ke,t.COLOR_ATTACHMENT0+he,t.TEXTURE_2D,0),m(ke)&&h(t.TEXTURE_2D)}n.unbindTexture()}else{let he=t.TEXTURE_2D;if((M.isWebGL3DRenderTarget||M.isWebGLArrayRenderTarget)&&(he=M.isWebGL3DRenderTarget?t.TEXTURE_3D:t.TEXTURE_2D_ARRAY),n.bindTexture(he,N.__webglTexture),Be(he,v),v.mipmaps&&v.mipmaps.length>0)for(let xe=0;xe<v.mipmaps.length;xe++)Ae(U.__webglFramebuffer[xe],M,v,t.COLOR_ATTACHMENT0,he,xe);else Ae(U.__webglFramebuffer,M,v,t.COLOR_ATTACHMENT0,he,0);m(v)&&h(he),n.unbindTexture()}M.depthBuffer&&ze(M)}function P(M){const v=M.textures;for(let U=0,N=v.length;U<N;U++){const W=v[U];if(m(W)){const X=S(M),me=i.get(W).__webglTexture;n.bindTexture(X,me),h(X),n.unbindTexture()}}}const V=[],w=[];function ne(M){if(M.samples>0){if(se(M)===!1){const v=M.textures,U=M.width,N=M.height;let W=t.COLOR_BUFFER_BIT;const X=M.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,me=i.get(M),he=v.length>1;if(he)for(let xe=0;xe<v.length;xe++)n.bindFramebuffer(t.FRAMEBUFFER,me.__webglMultisampledFramebuffer),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.RENDERBUFFER,null),n.bindFramebuffer(t.FRAMEBUFFER,me.__webglFramebuffer),t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.TEXTURE_2D,null,0);n.bindFramebuffer(t.READ_FRAMEBUFFER,me.__webglMultisampledFramebuffer),n.bindFramebuffer(t.DRAW_FRAMEBUFFER,me.__webglFramebuffer);for(let xe=0;xe<v.length;xe++){if(M.resolveDepthBuffer&&(M.depthBuffer&&(W|=t.DEPTH_BUFFER_BIT),M.stencilBuffer&&M.resolveStencilBuffer&&(W|=t.STENCIL_BUFFER_BIT)),he){t.framebufferRenderbuffer(t.READ_FRAMEBUFFER,t.COLOR_ATTACHMENT0,t.RENDERBUFFER,me.__webglColorRenderbuffer[xe]);const ke=i.get(v[xe]).__webglTexture;t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0,t.TEXTURE_2D,ke,0)}t.blitFramebuffer(0,0,U,N,0,0,U,N,W,t.NEAREST),l===!0&&(V.length=0,w.length=0,V.push(t.COLOR_ATTACHMENT0+xe),M.depthBuffer&&M.resolveDepthBuffer===!1&&(V.push(X),w.push(X),t.invalidateFramebuffer(t.DRAW_FRAMEBUFFER,w)),t.invalidateFramebuffer(t.READ_FRAMEBUFFER,V))}if(n.bindFramebuffer(t.READ_FRAMEBUFFER,null),n.bindFramebuffer(t.DRAW_FRAMEBUFFER,null),he)for(let xe=0;xe<v.length;xe++){n.bindFramebuffer(t.FRAMEBUFFER,me.__webglMultisampledFramebuffer),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.RENDERBUFFER,me.__webglColorRenderbuffer[xe]);const ke=i.get(v[xe]).__webglTexture;n.bindFramebuffer(t.FRAMEBUFFER,me.__webglFramebuffer),t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.TEXTURE_2D,ke,0)}n.bindFramebuffer(t.DRAW_FRAMEBUFFER,me.__webglMultisampledFramebuffer)}else if(M.depthBuffer&&M.resolveDepthBuffer===!1&&l){const v=M.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT;t.invalidateFramebuffer(t.DRAW_FRAMEBUFFER,[v])}}}function K(M){return Math.min(r.maxSamples,M.samples)}function se(M){const v=i.get(M);return M.samples>0&&e.has("WEBGL_multisampled_render_to_texture")===!0&&v.__useRenderToTexture!==!1}function j(M){const v=o.render.frame;u.get(M)!==v&&(u.set(M,v),M.update())}function re(M,v){const U=M.colorSpace,N=M.format,W=M.type;return M.isCompressedTexture===!0||M.isVideoTexture===!0||U!==cs&&U!==Oi&&(it.getTransfer(U)===ct?(N!==bn||W!==_i)&&console.warn("THREE.WebGLTextures: sRGB encoded textures have to use RGBAFormat and UnsignedByteType."):console.error("THREE.WebGLTextures: Unsupported texture color space:",U)),v}function H(M){return typeof HTMLImageElement<"u"&&M instanceof HTMLImageElement?(c.width=M.naturalWidth||M.width,c.height=M.naturalHeight||M.height):typeof VideoFrame<"u"&&M instanceof VideoFrame?(c.width=M.displayWidth,c.height=M.displayHeight):(c.width=M.width,c.height=M.height),c}this.allocateTextureUnit=$,this.resetTextureUnits=Q,this.setTexture2D=le,this.setTexture2DArray=J,this.setTexture3D=te,this.setTextureCube=G,this.rebindTextures=Pe,this.setupRenderTarget=A,this.updateRenderTargetMipmap=P,this.updateMultisampleRenderTarget=ne,this.setupDepthRenderbuffer=ze,this.setupFrameBufferTexture=Ae,this.useMultisampledRTT=se}function TA(t,e){function n(i,r=Oi){let s;const o=it.getTransfer(r);if(i===_i)return t.UNSIGNED_BYTE;if(i===wu)return t.UNSIGNED_SHORT_4_4_4_4;if(i===Ru)return t.UNSIGNED_SHORT_5_5_5_1;if(i===Pm)return t.UNSIGNED_INT_5_9_9_9_REV;if(i===Rm)return t.BYTE;if(i===Cm)return t.SHORT;if(i===Zs)return t.UNSIGNED_SHORT;if(i===Au)return t.INT;if(i===xr)return t.UNSIGNED_INT;if(i===li)return t.FLOAT;if(i===ao)return t.HALF_FLOAT;if(i===Dm)return t.ALPHA;if(i===Lm)return t.RGB;if(i===bn)return t.RGBA;if(i===Um)return t.LUMINANCE;if(i===Im)return t.LUMINANCE_ALPHA;if(i===Xr)return t.DEPTH_COMPONENT;if(i===ts)return t.DEPTH_STENCIL;if(i===Om)return t.RED;if(i===Cu)return t.RED_INTEGER;if(i===Nm)return t.RG;if(i===Pu)return t.RG_INTEGER;if(i===Du)return t.RGBA_INTEGER;if(i===ta||i===na||i===ia||i===ra)if(o===ct)if(s=e.get("WEBGL_compressed_texture_s3tc_srgb"),s!==null){if(i===ta)return s.COMPRESSED_SRGB_S3TC_DXT1_EXT;if(i===na)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT;if(i===ia)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT3_EXT;if(i===ra)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT}else return null;else if(s=e.get("WEBGL_compressed_texture_s3tc"),s!==null){if(i===ta)return s.COMPRESSED_RGB_S3TC_DXT1_EXT;if(i===na)return s.COMPRESSED_RGBA_S3TC_DXT1_EXT;if(i===ia)return s.COMPRESSED_RGBA_S3TC_DXT3_EXT;if(i===ra)return s.COMPRESSED_RGBA_S3TC_DXT5_EXT}else return null;if(i===Ec||i===bc||i===Tc||i===Ac)if(s=e.get("WEBGL_compressed_texture_pvrtc"),s!==null){if(i===Ec)return s.COMPRESSED_RGB_PVRTC_4BPPV1_IMG;if(i===bc)return s.COMPRESSED_RGB_PVRTC_2BPPV1_IMG;if(i===Tc)return s.COMPRESSED_RGBA_PVRTC_4BPPV1_IMG;if(i===Ac)return s.COMPRESSED_RGBA_PVRTC_2BPPV1_IMG}else return null;if(i===wc||i===Rc||i===Cc)if(s=e.get("WEBGL_compressed_texture_etc"),s!==null){if(i===wc||i===Rc)return o===ct?s.COMPRESSED_SRGB8_ETC2:s.COMPRESSED_RGB8_ETC2;if(i===Cc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:s.COMPRESSED_RGBA8_ETC2_EAC}else return null;if(i===Pc||i===Dc||i===Lc||i===Uc||i===Ic||i===Oc||i===Nc||i===Fc||i===Bc||i===zc||i===kc||i===Hc||i===Vc||i===Gc)if(s=e.get("WEBGL_compressed_texture_astc"),s!==null){if(i===Pc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_4x4_KHR:s.COMPRESSED_RGBA_ASTC_4x4_KHR;if(i===Dc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_5x4_KHR:s.COMPRESSED_RGBA_ASTC_5x4_KHR;if(i===Lc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_5x5_KHR:s.COMPRESSED_RGBA_ASTC_5x5_KHR;if(i===Uc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_6x5_KHR:s.COMPRESSED_RGBA_ASTC_6x5_KHR;if(i===Ic)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_6x6_KHR:s.COMPRESSED_RGBA_ASTC_6x6_KHR;if(i===Oc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x5_KHR:s.COMPRESSED_RGBA_ASTC_8x5_KHR;if(i===Nc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x6_KHR:s.COMPRESSED_RGBA_ASTC_8x6_KHR;if(i===Fc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x8_KHR:s.COMPRESSED_RGBA_ASTC_8x8_KHR;if(i===Bc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x5_KHR:s.COMPRESSED_RGBA_ASTC_10x5_KHR;if(i===zc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x6_KHR:s.COMPRESSED_RGBA_ASTC_10x6_KHR;if(i===kc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x8_KHR:s.COMPRESSED_RGBA_ASTC_10x8_KHR;if(i===Hc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x10_KHR:s.COMPRESSED_RGBA_ASTC_10x10_KHR;if(i===Vc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_12x10_KHR:s.COMPRESSED_RGBA_ASTC_12x10_KHR;if(i===Gc)return o===ct?s.COMPRESSED_SRGB8_ALPHA8_ASTC_12x12_KHR:s.COMPRESSED_RGBA_ASTC_12x12_KHR}else return null;if(i===sa||i===Wc||i===$c)if(s=e.get("EXT_texture_compression_bptc"),s!==null){if(i===sa)return o===ct?s.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT:s.COMPRESSED_RGBA_BPTC_UNORM_EXT;if(i===Wc)return s.COMPRESSED_RGB_BPTC_SIGNED_FLOAT_EXT;if(i===$c)return s.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT}else return null;if(i===Fm||i===Xc||i===qc||i===jc)if(s=e.get("EXT_texture_compression_rgtc"),s!==null){if(i===sa)return s.COMPRESSED_RED_RGTC1_EXT;if(i===Xc)return s.COMPRESSED_SIGNED_RED_RGTC1_EXT;if(i===qc)return s.COMPRESSED_RED_GREEN_RGTC2_EXT;if(i===jc)return s.COMPRESSED_SIGNED_RED_GREEN_RGTC2_EXT}else return null;return i===es?t.UNSIGNED_INT_24_8:t[i]!==void 0?t[i]:null}return{convert:n}}class AA extends pn{constructor(e=[]){super(),this.isArrayCamera=!0,this.cameras=e}}class Vo extends cn{constructor(){super(),this.isGroup=!0,this.type="Group"}}const wA={type:"move"};class kl{constructor(){this._targetRay=null,this._grip=null,this._hand=null}getHandSpace(){return this._hand===null&&(this._hand=new Vo,this._hand.matrixAutoUpdate=!1,this._hand.visible=!1,this._hand.joints={},this._hand.inputState={pinching:!1}),this._hand}getTargetRaySpace(){return this._targetRay===null&&(this._targetRay=new Vo,this._targetRay.matrixAutoUpdate=!1,this._targetRay.visible=!1,this._targetRay.hasLinearVelocity=!1,this._targetRay.linearVelocity=new q,this._targetRay.hasAngularVelocity=!1,this._targetRay.angularVelocity=new q),this._targetRay}getGripSpace(){return this._grip===null&&(this._grip=new Vo,this._grip.matrixAutoUpdate=!1,this._grip.visible=!1,this._grip.hasLinearVelocity=!1,this._grip.linearVelocity=new q,this._grip.hasAngularVelocity=!1,this._grip.angularVelocity=new q),this._grip}dispatchEvent(e){return this._targetRay!==null&&this._targetRay.dispatchEvent(e),this._grip!==null&&this._grip.dispatchEvent(e),this._hand!==null&&this._hand.dispatchEvent(e),this}connect(e){if(e&&e.hand){const n=this._hand;if(n)for(const i of e.hand.values())this._getHandJoint(n,i)}return this.dispatchEvent({type:"connected",data:e}),this}disconnect(e){return this.dispatchEvent({type:"disconnected",data:e}),this._targetRay!==null&&(this._targetRay.visible=!1),this._grip!==null&&(this._grip.visible=!1),this._hand!==null&&(this._hand.visible=!1),this}update(e,n,i){let r=null,s=null,o=null;const a=this._targetRay,l=this._grip,c=this._hand;if(e&&n.session.visibilityState!=="visible-blurred"){if(c&&e.hand){o=!0;for(const x of e.hand.values()){const m=n.getJointPose(x,i),h=this._getHandJoint(c,x);m!==null&&(h.matrix.fromArray(m.transform.matrix),h.matrix.decompose(h.position,h.rotation,h.scale),h.matrixWorldNeedsUpdate=!0,h.jointRadius=m.radius),h.visible=m!==null}const u=c.joints["index-finger-tip"],f=c.joints["thumb-tip"],d=u.position.distanceTo(f.position),p=.02,g=.005;c.inputState.pinching&&d>p+g?(c.inputState.pinching=!1,this.dispatchEvent({type:"pinchend",handedness:e.handedness,target:this})):!c.inputState.pinching&&d<=p-g&&(c.inputState.pinching=!0,this.dispatchEvent({type:"pinchstart",handedness:e.handedness,target:this}))}else l!==null&&e.gripSpace&&(s=n.getPose(e.gripSpace,i),s!==null&&(l.matrix.fromArray(s.transform.matrix),l.matrix.decompose(l.position,l.rotation,l.scale),l.matrixWorldNeedsUpdate=!0,s.linearVelocity?(l.hasLinearVelocity=!0,l.linearVelocity.copy(s.linearVelocity)):l.hasLinearVelocity=!1,s.angularVelocity?(l.hasAngularVelocity=!0,l.angularVelocity.copy(s.angularVelocity)):l.hasAngularVelocity=!1));a!==null&&(r=n.getPose(e.targetRaySpace,i),r===null&&s!==null&&(r=s),r!==null&&(a.matrix.fromArray(r.transform.matrix),a.matrix.decompose(a.position,a.rotation,a.scale),a.matrixWorldNeedsUpdate=!0,r.linearVelocity?(a.hasLinearVelocity=!0,a.linearVelocity.copy(r.linearVelocity)):a.hasLinearVelocity=!1,r.angularVelocity?(a.hasAngularVelocity=!0,a.angularVelocity.copy(r.angularVelocity)):a.hasAngularVelocity=!1,this.dispatchEvent(wA)))}return a!==null&&(a.visible=r!==null),l!==null&&(l.visible=s!==null),c!==null&&(c.visible=o!==null),this}_getHandJoint(e,n){if(e.joints[n.jointName]===void 0){const i=new Vo;i.matrixAutoUpdate=!1,i.visible=!1,e.joints[n.jointName]=i,e.add(i)}return e.joints[n.jointName]}}const RA=`
void main() {

	gl_Position = vec4( position, 1.0 );

}`,CA=`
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

}`;class PA{constructor(){this.texture=null,this.mesh=null,this.depthNear=0,this.depthFar=0}init(e,n,i){if(this.texture===null){const r=new tn,s=e.properties.get(r);s.__webglTexture=n.texture,(n.depthNear!=i.depthNear||n.depthFar!=i.depthFar)&&(this.depthNear=n.depthNear,this.depthFar=n.depthFar),this.texture=r}}getMesh(e){if(this.texture!==null&&this.mesh===null){const n=e.cameras[0].viewport,i=new Gi({vertexShader:RA,fragmentShader:CA,uniforms:{depthColor:{value:this.texture},depthWidth:{value:n.z},depthHeight:{value:n.w}}});this.mesh=new kn(new Ba(20,20),i)}return this.mesh}reset(){this.texture=null,this.mesh=null}getDepthTexture(){return this.texture}}class DA extends us{constructor(e,n){super();const i=this;let r=null,s=1,o=null,a="local-floor",l=1,c=null,u=null,f=null,d=null,p=null,g=null;const x=new PA,m=n.getContextAttributes();let h=null,S=null;const y=[],_=[],O=new pt;let R=null;const D=new pn;D.viewport=new Tt;const I=new pn;I.viewport=new Tt;const T=[D,I],b=new AA;let L=null,Q=null;this.cameraAutoUpdate=!0,this.enabled=!1,this.isPresenting=!1,this.getController=function(ee){let pe=y[ee];return pe===void 0&&(pe=new kl,y[ee]=pe),pe.getTargetRaySpace()},this.getControllerGrip=function(ee){let pe=y[ee];return pe===void 0&&(pe=new kl,y[ee]=pe),pe.getGripSpace()},this.getHand=function(ee){let pe=y[ee];return pe===void 0&&(pe=new kl,y[ee]=pe),pe.getHandSpace()};function $(ee){const pe=_.indexOf(ee.inputSource);if(pe===-1)return;const Ae=y[pe];Ae!==void 0&&(Ae.update(ee.inputSource,ee.frame,c||o),Ae.dispatchEvent({type:ee.type,data:ee.inputSource}))}function ae(){r.removeEventListener("select",$),r.removeEventListener("selectstart",$),r.removeEventListener("selectend",$),r.removeEventListener("squeeze",$),r.removeEventListener("squeezestart",$),r.removeEventListener("squeezeend",$),r.removeEventListener("end",ae),r.removeEventListener("inputsourceschange",le);for(let ee=0;ee<y.length;ee++){const pe=_[ee];pe!==null&&(_[ee]=null,y[ee].disconnect(pe))}L=null,Q=null,x.reset(),e.setRenderTarget(h),p=null,d=null,f=null,r=null,S=null,Je.stop(),i.isPresenting=!1,e.setPixelRatio(R),e.setSize(O.width,O.height,!1),i.dispatchEvent({type:"sessionend"})}this.setFramebufferScaleFactor=function(ee){s=ee,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change framebuffer scale while presenting.")},this.setReferenceSpaceType=function(ee){a=ee,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change reference space type while presenting.")},this.getReferenceSpace=function(){return c||o},this.setReferenceSpace=function(ee){c=ee},this.getBaseLayer=function(){return d!==null?d:p},this.getBinding=function(){return f},this.getFrame=function(){return g},this.getSession=function(){return r},this.setSession=async function(ee){if(r=ee,r!==null){if(h=e.getRenderTarget(),r.addEventListener("select",$),r.addEventListener("selectstart",$),r.addEventListener("selectend",$),r.addEventListener("squeeze",$),r.addEventListener("squeezestart",$),r.addEventListener("squeezeend",$),r.addEventListener("end",ae),r.addEventListener("inputsourceschange",le),m.xrCompatible!==!0&&await n.makeXRCompatible(),R=e.getPixelRatio(),e.getSize(O),r.renderState.layers===void 0){const pe={antialias:m.antialias,alpha:!0,depth:m.depth,stencil:m.stencil,framebufferScaleFactor:s};p=new XRWebGLLayer(r,n,pe),r.updateRenderState({baseLayer:p}),e.setPixelRatio(1),e.setSize(p.framebufferWidth,p.framebufferHeight,!1),S=new yr(p.framebufferWidth,p.framebufferHeight,{format:bn,type:_i,colorSpace:e.outputColorSpace,stencilBuffer:m.stencil})}else{let pe=null,Ae=null,ye=null;m.depth&&(ye=m.stencil?n.DEPTH24_STENCIL8:n.DEPTH_COMPONENT24,pe=m.stencil?ts:Xr,Ae=m.stencil?es:xr);const Fe={colorFormat:n.RGBA8,depthFormat:ye,scaleFactor:s};f=new XRWebGLBinding(r,n),d=f.createProjectionLayer(Fe),r.updateRenderState({layers:[d]}),e.setPixelRatio(1),e.setSize(d.textureWidth,d.textureHeight,!1),S=new yr(d.textureWidth,d.textureHeight,{format:bn,type:_i,depthTexture:new Zm(d.textureWidth,d.textureHeight,Ae,void 0,void 0,void 0,void 0,void 0,void 0,pe),stencilBuffer:m.stencil,colorSpace:e.outputColorSpace,samples:m.antialias?4:0,resolveDepthBuffer:d.ignoreDepthValues===!1})}S.isXRRenderTarget=!0,this.setFoveation(l),c=null,o=await r.requestReferenceSpace(a),Je.setContext(r),Je.start(),i.isPresenting=!0,i.dispatchEvent({type:"sessionstart"})}},this.getEnvironmentBlendMode=function(){if(r!==null)return r.environmentBlendMode},this.getDepthTexture=function(){return x.getDepthTexture()};function le(ee){for(let pe=0;pe<ee.removed.length;pe++){const Ae=ee.removed[pe],ye=_.indexOf(Ae);ye>=0&&(_[ye]=null,y[ye].disconnect(Ae))}for(let pe=0;pe<ee.added.length;pe++){const Ae=ee.added[pe];let ye=_.indexOf(Ae);if(ye===-1){for(let ze=0;ze<y.length;ze++)if(ze>=_.length){_.push(Ae),ye=ze;break}else if(_[ze]===null){_[ze]=Ae,ye=ze;break}if(ye===-1)break}const Fe=y[ye];Fe&&Fe.connect(Ae)}}const J=new q,te=new q;function G(ee,pe,Ae){J.setFromMatrixPosition(pe.matrixWorld),te.setFromMatrixPosition(Ae.matrixWorld);const ye=J.distanceTo(te),Fe=pe.projectionMatrix.elements,ze=Ae.projectionMatrix.elements,Pe=Fe[14]/(Fe[10]-1),A=Fe[14]/(Fe[10]+1),P=(Fe[9]+1)/Fe[5],V=(Fe[9]-1)/Fe[5],w=(Fe[8]-1)/Fe[0],ne=(ze[8]+1)/ze[0],K=Pe*w,se=Pe*ne,j=ye/(-w+ne),re=j*-w;if(pe.matrixWorld.decompose(ee.position,ee.quaternion,ee.scale),ee.translateX(re),ee.translateZ(j),ee.matrixWorld.compose(ee.position,ee.quaternion,ee.scale),ee.matrixWorldInverse.copy(ee.matrixWorld).invert(),Fe[10]===-1)ee.projectionMatrix.copy(pe.projectionMatrix),ee.projectionMatrixInverse.copy(pe.projectionMatrixInverse);else{const H=Pe+j,M=A+j,v=K-re,U=se+(ye-re),N=P*A/M*H,W=V*A/M*H;ee.projectionMatrix.makePerspective(v,U,N,W,H,M),ee.projectionMatrixInverse.copy(ee.projectionMatrix).invert()}}function _e(ee,pe){pe===null?ee.matrixWorld.copy(ee.matrix):ee.matrixWorld.multiplyMatrices(pe.matrixWorld,ee.matrix),ee.matrixWorldInverse.copy(ee.matrixWorld).invert()}this.updateCamera=function(ee){if(r===null)return;let pe=ee.near,Ae=ee.far;x.texture!==null&&(x.depthNear>0&&(pe=x.depthNear),x.depthFar>0&&(Ae=x.depthFar)),b.near=I.near=D.near=pe,b.far=I.far=D.far=Ae,(L!==b.near||Q!==b.far)&&(r.updateRenderState({depthNear:b.near,depthFar:b.far}),L=b.near,Q=b.far),D.layers.mask=ee.layers.mask|2,I.layers.mask=ee.layers.mask|4,b.layers.mask=D.layers.mask|I.layers.mask;const ye=ee.parent,Fe=b.cameras;_e(b,ye);for(let ze=0;ze<Fe.length;ze++)_e(Fe[ze],ye);Fe.length===2?G(b,D,I):b.projectionMatrix.copy(D.projectionMatrix),Se(ee,b,ye)};function Se(ee,pe,Ae){Ae===null?ee.matrix.copy(pe.matrixWorld):(ee.matrix.copy(Ae.matrixWorld),ee.matrix.invert(),ee.matrix.multiply(pe.matrixWorld)),ee.matrix.decompose(ee.position,ee.quaternion,ee.scale),ee.updateMatrixWorld(!0),ee.projectionMatrix.copy(pe.projectionMatrix),ee.projectionMatrixInverse.copy(pe.projectionMatrixInverse),ee.isPerspectiveCamera&&(ee.fov=Yc*2*Math.atan(1/ee.projectionMatrix.elements[5]),ee.zoom=1)}this.getCamera=function(){return b},this.getFoveation=function(){if(!(d===null&&p===null))return l},this.setFoveation=function(ee){l=ee,d!==null&&(d.fixedFoveation=ee),p!==null&&p.fixedFoveation!==void 0&&(p.fixedFoveation=ee)},this.hasDepthSensing=function(){return x.texture!==null},this.getDepthSensingMesh=function(){return x.getMesh(b)};let De=null;function Be(ee,pe){if(u=pe.getViewerPose(c||o),g=pe,u!==null){const Ae=u.views;p!==null&&(e.setRenderTargetFramebuffer(S,p.framebuffer),e.setRenderTarget(S));let ye=!1;Ae.length!==b.cameras.length&&(b.cameras.length=0,ye=!0);for(let ze=0;ze<Ae.length;ze++){const Pe=Ae[ze];let A=null;if(p!==null)A=p.getViewport(Pe);else{const V=f.getViewSubImage(d,Pe);A=V.viewport,ze===0&&(e.setRenderTargetTextures(S,V.colorTexture,d.ignoreDepthValues?void 0:V.depthStencilTexture),e.setRenderTarget(S))}let P=T[ze];P===void 0&&(P=new pn,P.layers.enable(ze),P.viewport=new Tt,T[ze]=P),P.matrix.fromArray(Pe.transform.matrix),P.matrix.decompose(P.position,P.quaternion,P.scale),P.projectionMatrix.fromArray(Pe.projectionMatrix),P.projectionMatrixInverse.copy(P.projectionMatrix).invert(),P.viewport.set(A.x,A.y,A.width,A.height),ze===0&&(b.matrix.copy(P.matrix),b.matrix.decompose(b.position,b.quaternion,b.scale)),ye===!0&&b.cameras.push(P)}const Fe=r.enabledFeatures;if(Fe&&Fe.includes("depth-sensing")){const ze=f.getDepthInformation(Ae[0]);ze&&ze.isValid&&ze.texture&&x.init(e,ze,r.renderState)}}for(let Ae=0;Ae<y.length;Ae++){const ye=_[Ae],Fe=y[Ae];ye!==null&&Fe!==void 0&&Fe.update(ye,pe,c||o)}De&&De(ee,pe),pe.detectedPlanes&&i.dispatchEvent({type:"planesdetected",data:pe}),g=null}const Je=new Km;Je.setAnimationLoop(Be),this.setAnimationLoop=function(ee){De=ee},this.dispose=function(){}}}const er=new vi,LA=new Pt;function UA(t,e){function n(m,h){m.matrixAutoUpdate===!0&&m.updateMatrix(),h.value.copy(m.matrix)}function i(m,h){h.color.getRGB(m.fogColor.value,Xm(t)),h.isFog?(m.fogNear.value=h.near,m.fogFar.value=h.far):h.isFogExp2&&(m.fogDensity.value=h.density)}function r(m,h,S,y,_){h.isMeshBasicMaterial||h.isMeshLambertMaterial?s(m,h):h.isMeshToonMaterial?(s(m,h),f(m,h)):h.isMeshPhongMaterial?(s(m,h),u(m,h)):h.isMeshStandardMaterial?(s(m,h),d(m,h),h.isMeshPhysicalMaterial&&p(m,h,_)):h.isMeshMatcapMaterial?(s(m,h),g(m,h)):h.isMeshDepthMaterial?s(m,h):h.isMeshDistanceMaterial?(s(m,h),x(m,h)):h.isMeshNormalMaterial?s(m,h):h.isLineBasicMaterial?(o(m,h),h.isLineDashedMaterial&&a(m,h)):h.isPointsMaterial?l(m,h,S,y):h.isSpriteMaterial?c(m,h):h.isShadowMaterial?(m.color.value.copy(h.color),m.opacity.value=h.opacity):h.isShaderMaterial&&(h.uniformsNeedUpdate=!1)}function s(m,h){m.opacity.value=h.opacity,h.color&&m.diffuse.value.copy(h.color),h.emissive&&m.emissive.value.copy(h.emissive).multiplyScalar(h.emissiveIntensity),h.map&&(m.map.value=h.map,n(h.map,m.mapTransform)),h.alphaMap&&(m.alphaMap.value=h.alphaMap,n(h.alphaMap,m.alphaMapTransform)),h.bumpMap&&(m.bumpMap.value=h.bumpMap,n(h.bumpMap,m.bumpMapTransform),m.bumpScale.value=h.bumpScale,h.side===en&&(m.bumpScale.value*=-1)),h.normalMap&&(m.normalMap.value=h.normalMap,n(h.normalMap,m.normalMapTransform),m.normalScale.value.copy(h.normalScale),h.side===en&&m.normalScale.value.negate()),h.displacementMap&&(m.displacementMap.value=h.displacementMap,n(h.displacementMap,m.displacementMapTransform),m.displacementScale.value=h.displacementScale,m.displacementBias.value=h.displacementBias),h.emissiveMap&&(m.emissiveMap.value=h.emissiveMap,n(h.emissiveMap,m.emissiveMapTransform)),h.specularMap&&(m.specularMap.value=h.specularMap,n(h.specularMap,m.specularMapTransform)),h.alphaTest>0&&(m.alphaTest.value=h.alphaTest);const S=e.get(h),y=S.envMap,_=S.envMapRotation;y&&(m.envMap.value=y,er.copy(_),er.x*=-1,er.y*=-1,er.z*=-1,y.isCubeTexture&&y.isRenderTargetTexture===!1&&(er.y*=-1,er.z*=-1),m.envMapRotation.value.setFromMatrix4(LA.makeRotationFromEuler(er)),m.flipEnvMap.value=y.isCubeTexture&&y.isRenderTargetTexture===!1?-1:1,m.reflectivity.value=h.reflectivity,m.ior.value=h.ior,m.refractionRatio.value=h.refractionRatio),h.lightMap&&(m.lightMap.value=h.lightMap,m.lightMapIntensity.value=h.lightMapIntensity,n(h.lightMap,m.lightMapTransform)),h.aoMap&&(m.aoMap.value=h.aoMap,m.aoMapIntensity.value=h.aoMapIntensity,n(h.aoMap,m.aoMapTransform))}function o(m,h){m.diffuse.value.copy(h.color),m.opacity.value=h.opacity,h.map&&(m.map.value=h.map,n(h.map,m.mapTransform))}function a(m,h){m.dashSize.value=h.dashSize,m.totalSize.value=h.dashSize+h.gapSize,m.scale.value=h.scale}function l(m,h,S,y){m.diffuse.value.copy(h.color),m.opacity.value=h.opacity,m.size.value=h.size*S,m.scale.value=y*.5,h.map&&(m.map.value=h.map,n(h.map,m.uvTransform)),h.alphaMap&&(m.alphaMap.value=h.alphaMap,n(h.alphaMap,m.alphaMapTransform)),h.alphaTest>0&&(m.alphaTest.value=h.alphaTest)}function c(m,h){m.diffuse.value.copy(h.color),m.opacity.value=h.opacity,m.rotation.value=h.rotation,h.map&&(m.map.value=h.map,n(h.map,m.mapTransform)),h.alphaMap&&(m.alphaMap.value=h.alphaMap,n(h.alphaMap,m.alphaMapTransform)),h.alphaTest>0&&(m.alphaTest.value=h.alphaTest)}function u(m,h){m.specular.value.copy(h.specular),m.shininess.value=Math.max(h.shininess,1e-4)}function f(m,h){h.gradientMap&&(m.gradientMap.value=h.gradientMap)}function d(m,h){m.metalness.value=h.metalness,h.metalnessMap&&(m.metalnessMap.value=h.metalnessMap,n(h.metalnessMap,m.metalnessMapTransform)),m.roughness.value=h.roughness,h.roughnessMap&&(m.roughnessMap.value=h.roughnessMap,n(h.roughnessMap,m.roughnessMapTransform)),h.envMap&&(m.envMapIntensity.value=h.envMapIntensity)}function p(m,h,S){m.ior.value=h.ior,h.sheen>0&&(m.sheenColor.value.copy(h.sheenColor).multiplyScalar(h.sheen),m.sheenRoughness.value=h.sheenRoughness,h.sheenColorMap&&(m.sheenColorMap.value=h.sheenColorMap,n(h.sheenColorMap,m.sheenColorMapTransform)),h.sheenRoughnessMap&&(m.sheenRoughnessMap.value=h.sheenRoughnessMap,n(h.sheenRoughnessMap,m.sheenRoughnessMapTransform))),h.clearcoat>0&&(m.clearcoat.value=h.clearcoat,m.clearcoatRoughness.value=h.clearcoatRoughness,h.clearcoatMap&&(m.clearcoatMap.value=h.clearcoatMap,n(h.clearcoatMap,m.clearcoatMapTransform)),h.clearcoatRoughnessMap&&(m.clearcoatRoughnessMap.value=h.clearcoatRoughnessMap,n(h.clearcoatRoughnessMap,m.clearcoatRoughnessMapTransform)),h.clearcoatNormalMap&&(m.clearcoatNormalMap.value=h.clearcoatNormalMap,n(h.clearcoatNormalMap,m.clearcoatNormalMapTransform),m.clearcoatNormalScale.value.copy(h.clearcoatNormalScale),h.side===en&&m.clearcoatNormalScale.value.negate())),h.dispersion>0&&(m.dispersion.value=h.dispersion),h.iridescence>0&&(m.iridescence.value=h.iridescence,m.iridescenceIOR.value=h.iridescenceIOR,m.iridescenceThicknessMinimum.value=h.iridescenceThicknessRange[0],m.iridescenceThicknessMaximum.value=h.iridescenceThicknessRange[1],h.iridescenceMap&&(m.iridescenceMap.value=h.iridescenceMap,n(h.iridescenceMap,m.iridescenceMapTransform)),h.iridescenceThicknessMap&&(m.iridescenceThicknessMap.value=h.iridescenceThicknessMap,n(h.iridescenceThicknessMap,m.iridescenceThicknessMapTransform))),h.transmission>0&&(m.transmission.value=h.transmission,m.transmissionSamplerMap.value=S.texture,m.transmissionSamplerSize.value.set(S.width,S.height),h.transmissionMap&&(m.transmissionMap.value=h.transmissionMap,n(h.transmissionMap,m.transmissionMapTransform)),m.thickness.value=h.thickness,h.thicknessMap&&(m.thicknessMap.value=h.thicknessMap,n(h.thicknessMap,m.thicknessMapTransform)),m.attenuationDistance.value=h.attenuationDistance,m.attenuationColor.value.copy(h.attenuationColor)),h.anisotropy>0&&(m.anisotropyVector.value.set(h.anisotropy*Math.cos(h.anisotropyRotation),h.anisotropy*Math.sin(h.anisotropyRotation)),h.anisotropyMap&&(m.anisotropyMap.value=h.anisotropyMap,n(h.anisotropyMap,m.anisotropyMapTransform))),m.specularIntensity.value=h.specularIntensity,m.specularColor.value.copy(h.specularColor),h.specularColorMap&&(m.specularColorMap.value=h.specularColorMap,n(h.specularColorMap,m.specularColorMapTransform)),h.specularIntensityMap&&(m.specularIntensityMap.value=h.specularIntensityMap,n(h.specularIntensityMap,m.specularIntensityMapTransform))}function g(m,h){h.matcap&&(m.matcap.value=h.matcap)}function x(m,h){const S=e.get(h).light;m.referencePosition.value.setFromMatrixPosition(S.matrixWorld),m.nearDistance.value=S.shadow.camera.near,m.farDistance.value=S.shadow.camera.far}return{refreshFogUniforms:i,refreshMaterialUniforms:r}}function IA(t,e,n,i){let r={},s={},o=[];const a=t.getParameter(t.MAX_UNIFORM_BUFFER_BINDINGS);function l(S,y){const _=y.program;i.uniformBlockBinding(S,_)}function c(S,y){let _=r[S.id];_===void 0&&(g(S),_=u(S),r[S.id]=_,S.addEventListener("dispose",m));const O=y.program;i.updateUBOMapping(S,O);const R=e.render.frame;s[S.id]!==R&&(d(S),s[S.id]=R)}function u(S){const y=f();S.__bindingPointIndex=y;const _=t.createBuffer(),O=S.__size,R=S.usage;return t.bindBuffer(t.UNIFORM_BUFFER,_),t.bufferData(t.UNIFORM_BUFFER,O,R),t.bindBuffer(t.UNIFORM_BUFFER,null),t.bindBufferBase(t.UNIFORM_BUFFER,y,_),_}function f(){for(let S=0;S<a;S++)if(o.indexOf(S)===-1)return o.push(S),S;return console.error("THREE.WebGLRenderer: Maximum number of simultaneously usable uniforms groups reached."),0}function d(S){const y=r[S.id],_=S.uniforms,O=S.__cache;t.bindBuffer(t.UNIFORM_BUFFER,y);for(let R=0,D=_.length;R<D;R++){const I=Array.isArray(_[R])?_[R]:[_[R]];for(let T=0,b=I.length;T<b;T++){const L=I[T];if(p(L,R,T,O)===!0){const Q=L.__offset,$=Array.isArray(L.value)?L.value:[L.value];let ae=0;for(let le=0;le<$.length;le++){const J=$[le],te=x(J);typeof J=="number"||typeof J=="boolean"?(L.__data[0]=J,t.bufferSubData(t.UNIFORM_BUFFER,Q+ae,L.__data)):J.isMatrix3?(L.__data[0]=J.elements[0],L.__data[1]=J.elements[1],L.__data[2]=J.elements[2],L.__data[3]=0,L.__data[4]=J.elements[3],L.__data[5]=J.elements[4],L.__data[6]=J.elements[5],L.__data[7]=0,L.__data[8]=J.elements[6],L.__data[9]=J.elements[7],L.__data[10]=J.elements[8],L.__data[11]=0):(J.toArray(L.__data,ae),ae+=te.storage/Float32Array.BYTES_PER_ELEMENT)}t.bufferSubData(t.UNIFORM_BUFFER,Q,L.__data)}}}t.bindBuffer(t.UNIFORM_BUFFER,null)}function p(S,y,_,O){const R=S.value,D=y+"_"+_;if(O[D]===void 0)return typeof R=="number"||typeof R=="boolean"?O[D]=R:O[D]=R.clone(),!0;{const I=O[D];if(typeof R=="number"||typeof R=="boolean"){if(I!==R)return O[D]=R,!0}else if(I.equals(R)===!1)return I.copy(R),!0}return!1}function g(S){const y=S.uniforms;let _=0;const O=16;for(let D=0,I=y.length;D<I;D++){const T=Array.isArray(y[D])?y[D]:[y[D]];for(let b=0,L=T.length;b<L;b++){const Q=T[b],$=Array.isArray(Q.value)?Q.value:[Q.value];for(let ae=0,le=$.length;ae<le;ae++){const J=$[ae],te=x(J),G=_%O,_e=G%te.boundary,Se=G+_e;_+=_e,Se!==0&&O-Se<te.storage&&(_+=O-Se),Q.__data=new Float32Array(te.storage/Float32Array.BYTES_PER_ELEMENT),Q.__offset=_,_+=te.storage}}}const R=_%O;return R>0&&(_+=O-R),S.__size=_,S.__cache={},this}function x(S){const y={boundary:0,storage:0};return typeof S=="number"||typeof S=="boolean"?(y.boundary=4,y.storage=4):S.isVector2?(y.boundary=8,y.storage=8):S.isVector3||S.isColor?(y.boundary=16,y.storage=12):S.isVector4?(y.boundary=16,y.storage=16):S.isMatrix3?(y.boundary=48,y.storage=48):S.isMatrix4?(y.boundary=64,y.storage=64):S.isTexture?console.warn("THREE.WebGLRenderer: Texture samplers can not be part of an uniforms group."):console.warn("THREE.WebGLRenderer: Unsupported uniform value type.",S),y}function m(S){const y=S.target;y.removeEventListener("dispose",m);const _=o.indexOf(y.__bindingPointIndex);o.splice(_,1),t.deleteBuffer(r[y.id]),delete r[y.id],delete s[y.id]}function h(){for(const S in r)t.deleteBuffer(r[S]);o=[],r={},s={}}return{bind:l,update:c,dispose:h}}class OA{constructor(e={}){const{canvas:n=SS(),context:i=null,depth:r=!0,stencil:s=!1,alpha:o=!1,antialias:a=!1,premultipliedAlpha:l=!0,preserveDrawingBuffer:c=!1,powerPreference:u="default",failIfMajorPerformanceCaveat:f=!1,reverseDepthBuffer:d=!1}=e;this.isWebGLRenderer=!0;let p;if(i!==null){if(typeof WebGLRenderingContext<"u"&&i instanceof WebGLRenderingContext)throw new Error("THREE.WebGLRenderer: WebGL 1 is not supported since r163.");p=i.getContextAttributes().alpha}else p=o;const g=new Uint32Array(4),x=new Int32Array(4);let m=null,h=null;const S=[],y=[];this.domElement=n,this.debug={checkShaderErrors:!0,onShaderError:null},this.autoClear=!0,this.autoClearColor=!0,this.autoClearDepth=!0,this.autoClearStencil=!0,this.sortObjects=!0,this.clippingPlanes=[],this.localClippingEnabled=!1,this._outputColorSpace=hn,this.toneMapping=Bi,this.toneMappingExposure=1;const _=this;let O=!1,R=0,D=0,I=null,T=-1,b=null;const L=new Tt,Q=new Tt;let $=null;const ae=new ft(0);let le=0,J=n.width,te=n.height,G=1,_e=null,Se=null;const De=new Tt(0,0,J,te),Be=new Tt(0,0,J,te);let Je=!1;const ee=new Ym;let pe=!1,Ae=!1;const ye=new Pt,Fe=new Pt,ze=new q,Pe=new Tt,A={background:null,fog:null,environment:null,overrideMaterial:null,isScene:!0};let P=!1;function V(){return I===null?G:1}let w=i;function ne(E,z){return n.getContext(E,z)}try{const E={alpha:!0,depth:r,stencil:s,antialias:a,premultipliedAlpha:l,preserveDrawingBuffer:c,powerPreference:u,failIfMajorPerformanceCaveat:f};if("setAttribute"in n&&n.setAttribute("data-engine",`three.js r${Tu}`),n.addEventListener("webglcontextlost",ce,!1),n.addEventListener("webglcontextrestored",Ce,!1),n.addEventListener("webglcontextcreationerror",we,!1),w===null){const z="webgl2";if(w=ne(z,E),w===null)throw ne(z)?new Error("Error creating WebGL context with your selected attributes."):new Error("Error creating WebGL context.")}}catch(E){throw console.error("THREE.WebGLRenderer: "+E.message),E}let K,se,j,re,H,M,v,U,N,W,X,me,he,xe,ke,de,be,He,Le,Ee,Qe,Xe,mt,B;function Te(){K=new kb(w),K.init(),Xe=new TA(w,K),se=new Ub(w,K,e,Xe),j=new MA(w,K),se.reverseDepthBuffer&&d&&j.buffers.depth.setReversed(!0),re=new Gb(w),H=new aA,M=new bA(w,K,j,H,se,Xe,re),v=new Ob(_),U=new zb(_),N=new YS(w),mt=new Db(w,N),W=new Hb(w,N,re,mt),X=new $b(w,W,N,re),Le=new Wb(w,se,M),de=new Ib(H),me=new oA(_,v,U,K,se,mt,de),he=new UA(_,H),xe=new cA,ke=new mA(K),He=new Pb(_,v,U,j,X,p,l),be=new yA(_,X,se),B=new IA(w,re,se,j),Ee=new Lb(w,K,re),Qe=new Vb(w,K,re),re.programs=me.programs,_.capabilities=se,_.extensions=K,_.properties=H,_.renderLists=xe,_.shadowMap=be,_.state=j,_.info=re}Te();const ie=new DA(_,w);this.xr=ie,this.getContext=function(){return w},this.getContextAttributes=function(){return w.getContextAttributes()},this.forceContextLoss=function(){const E=K.get("WEBGL_lose_context");E&&E.loseContext()},this.forceContextRestore=function(){const E=K.get("WEBGL_lose_context");E&&E.restoreContext()},this.getPixelRatio=function(){return G},this.setPixelRatio=function(E){E!==void 0&&(G=E,this.setSize(J,te,!1))},this.getSize=function(E){return E.set(J,te)},this.setSize=function(E,z,Y=!0){if(ie.isPresenting){console.warn("THREE.WebGLRenderer: Can't change size while VR device is presenting.");return}J=E,te=z,n.width=Math.floor(E*G),n.height=Math.floor(z*G),Y===!0&&(n.style.width=E+"px",n.style.height=z+"px"),this.setViewport(0,0,E,z)},this.getDrawingBufferSize=function(E){return E.set(J*G,te*G).floor()},this.setDrawingBufferSize=function(E,z,Y){J=E,te=z,G=Y,n.width=Math.floor(E*Y),n.height=Math.floor(z*Y),this.setViewport(0,0,E,z)},this.getCurrentViewport=function(E){return E.copy(L)},this.getViewport=function(E){return E.copy(De)},this.setViewport=function(E,z,Y,Z){E.isVector4?De.set(E.x,E.y,E.z,E.w):De.set(E,z,Y,Z),j.viewport(L.copy(De).multiplyScalar(G).round())},this.getScissor=function(E){return E.copy(Be)},this.setScissor=function(E,z,Y,Z){E.isVector4?Be.set(E.x,E.y,E.z,E.w):Be.set(E,z,Y,Z),j.scissor(Q.copy(Be).multiplyScalar(G).round())},this.getScissorTest=function(){return Je},this.setScissorTest=function(E){j.setScissorTest(Je=E)},this.setOpaqueSort=function(E){_e=E},this.setTransparentSort=function(E){Se=E},this.getClearColor=function(E){return E.copy(He.getClearColor())},this.setClearColor=function(){He.setClearColor.apply(He,arguments)},this.getClearAlpha=function(){return He.getClearAlpha()},this.setClearAlpha=function(){He.setClearAlpha.apply(He,arguments)},this.clear=function(E=!0,z=!0,Y=!0){let Z=0;if(E){let k=!1;if(I!==null){const ve=I.texture.format;k=ve===Du||ve===Pu||ve===Cu}if(k){const ve=I.texture.type,Re=ve===_i||ve===xr||ve===Zs||ve===es||ve===wu||ve===Ru,Ue=He.getClearColor(),Ie=He.getClearAlpha(),$e=Ue.r,Ye=Ue.g,Oe=Ue.b;Re?(g[0]=$e,g[1]=Ye,g[2]=Oe,g[3]=Ie,w.clearBufferuiv(w.COLOR,0,g)):(x[0]=$e,x[1]=Ye,x[2]=Oe,x[3]=Ie,w.clearBufferiv(w.COLOR,0,x))}else Z|=w.COLOR_BUFFER_BIT}z&&(Z|=w.DEPTH_BUFFER_BIT),Y&&(Z|=w.STENCIL_BUFFER_BIT,this.state.buffers.stencil.setMask(4294967295)),w.clear(Z)},this.clearColor=function(){this.clear(!0,!1,!1)},this.clearDepth=function(){this.clear(!1,!0,!1)},this.clearStencil=function(){this.clear(!1,!1,!0)},this.dispose=function(){n.removeEventListener("webglcontextlost",ce,!1),n.removeEventListener("webglcontextrestored",Ce,!1),n.removeEventListener("webglcontextcreationerror",we,!1),xe.dispose(),ke.dispose(),H.dispose(),v.dispose(),U.dispose(),X.dispose(),mt.dispose(),B.dispose(),me.dispose(),ie.dispose(),ie.removeEventListener("sessionstart",Wu),ie.removeEventListener("sessionend",$u),Xi.stop()};function ce(E){E.preventDefault(),console.log("THREE.WebGLRenderer: Context Lost."),O=!0}function Ce(){console.log("THREE.WebGLRenderer: Context Restored."),O=!1;const E=re.autoReset,z=be.enabled,Y=be.autoUpdate,Z=be.needsUpdate,k=be.type;Te(),re.autoReset=E,be.enabled=z,be.autoUpdate=Y,be.needsUpdate=Z,be.type=k}function we(E){console.error("THREE.WebGLRenderer: A WebGL context could not be created. Reason: ",E.statusMessage)}function je(E){const z=E.target;z.removeEventListener("dispose",je),Mt(z)}function Mt(E){kt(E),H.remove(E)}function kt(E){const z=H.get(E).programs;z!==void 0&&(z.forEach(function(Y){me.releaseProgram(Y)}),E.isShaderMaterial&&me.releaseShaderCache(E))}this.renderBufferDirect=function(E,z,Y,Z,k,ve){z===null&&(z=A);const Re=k.isMesh&&k.matrixWorld.determinant()<0,Ue=Sg(E,z,Y,Z,k);j.setMaterial(Z,Re);let Ie=Y.index,$e=1;if(Z.wireframe===!0){if(Ie=W.getWireframeAttribute(Y),Ie===void 0)return;$e=2}const Ye=Y.drawRange,Oe=Y.attributes.position;let rt=Ye.start*$e,gt=(Ye.start+Ye.count)*$e;ve!==null&&(rt=Math.max(rt,ve.start*$e),gt=Math.min(gt,(ve.start+ve.count)*$e)),Ie!==null?(rt=Math.max(rt,0),gt=Math.min(gt,Ie.count)):Oe!=null&&(rt=Math.max(rt,0),gt=Math.min(gt,Oe.count));const vt=gt-rt;if(vt<0||vt===1/0)return;mt.setup(k,Z,Ue,Y,Ie);let Yt,ot=Ee;if(Ie!==null&&(Yt=N.get(Ie),ot=Qe,ot.setIndex(Yt)),k.isMesh)Z.wireframe===!0?(j.setLineWidth(Z.wireframeLinewidth*V()),ot.setMode(w.LINES)):ot.setMode(w.TRIANGLES);else if(k.isLine){let Ne=Z.linewidth;Ne===void 0&&(Ne=1),j.setLineWidth(Ne*V()),k.isLineSegments?ot.setMode(w.LINES):k.isLineLoop?ot.setMode(w.LINE_LOOP):ot.setMode(w.LINE_STRIP)}else k.isPoints?ot.setMode(w.POINTS):k.isSprite&&ot.setMode(w.TRIANGLES);if(k.isBatchedMesh)if(k._multiDrawInstances!==null)ot.renderMultiDrawInstances(k._multiDrawStarts,k._multiDrawCounts,k._multiDrawCount,k._multiDrawInstances);else if(K.get("WEBGL_multi_draw"))ot.renderMultiDraw(k._multiDrawStarts,k._multiDrawCounts,k._multiDrawCount);else{const Ne=k._multiDrawStarts,Yn=k._multiDrawCounts,at=k._multiDrawCount,vn=Ie?N.get(Ie).bytesPerElement:1,br=H.get(Z).currentProgram.getUniforms();for(let nn=0;nn<at;nn++)br.setValue(w,"_gl_DrawID",nn),ot.render(Ne[nn]/vn,Yn[nn])}else if(k.isInstancedMesh)ot.renderInstances(rt,vt,k.count);else if(Y.isInstancedBufferGeometry){const Ne=Y._maxInstanceCount!==void 0?Y._maxInstanceCount:1/0,Yn=Math.min(Y.instanceCount,Ne);ot.renderInstances(rt,vt,Yn)}else ot.render(rt,vt)};function lt(E,z,Y){E.transparent===!0&&E.side===ai&&E.forceSinglePass===!1?(E.side=en,E.needsUpdate=!0,po(E,z,Y),E.side=Vi,E.needsUpdate=!0,po(E,z,Y),E.side=ai):po(E,z,Y)}this.compile=function(E,z,Y=null){Y===null&&(Y=E),h=ke.get(Y),h.init(z),y.push(h),Y.traverseVisible(function(k){k.isLight&&k.layers.test(z.layers)&&(h.pushLight(k),k.castShadow&&h.pushShadow(k))}),E!==Y&&E.traverseVisible(function(k){k.isLight&&k.layers.test(z.layers)&&(h.pushLight(k),k.castShadow&&h.pushShadow(k))}),h.setupLights();const Z=new Set;return E.traverse(function(k){if(!(k.isMesh||k.isPoints||k.isLine||k.isSprite))return;const ve=k.material;if(ve)if(Array.isArray(ve))for(let Re=0;Re<ve.length;Re++){const Ue=ve[Re];lt(Ue,Y,k),Z.add(Ue)}else lt(ve,Y,k),Z.add(ve)}),y.pop(),h=null,Z},this.compileAsync=function(E,z,Y=null){const Z=this.compile(E,z,Y);return new Promise(k=>{function ve(){if(Z.forEach(function(Re){H.get(Re).currentProgram.isReady()&&Z.delete(Re)}),Z.size===0){k(E);return}setTimeout(ve,10)}K.get("KHR_parallel_shader_compile")!==null?ve():setTimeout(ve,10)})};let _n=null;function jn(E){_n&&_n(E)}function Wu(){Xi.stop()}function $u(){Xi.start()}const Xi=new Km;Xi.setAnimationLoop(jn),typeof self<"u"&&Xi.setContext(self),this.setAnimationLoop=function(E){_n=E,ie.setAnimationLoop(E),E===null?Xi.stop():Xi.start()},ie.addEventListener("sessionstart",Wu),ie.addEventListener("sessionend",$u),this.render=function(E,z){if(z!==void 0&&z.isCamera!==!0){console.error("THREE.WebGLRenderer.render: camera is not an instance of THREE.Camera.");return}if(O===!0)return;if(E.matrixWorldAutoUpdate===!0&&E.updateMatrixWorld(),z.parent===null&&z.matrixWorldAutoUpdate===!0&&z.updateMatrixWorld(),ie.enabled===!0&&ie.isPresenting===!0&&(ie.cameraAutoUpdate===!0&&ie.updateCamera(z),z=ie.getCamera()),E.isScene===!0&&E.onBeforeRender(_,E,z,I),h=ke.get(E,y.length),h.init(z),y.push(h),Fe.multiplyMatrices(z.projectionMatrix,z.matrixWorldInverse),ee.setFromProjectionMatrix(Fe),Ae=this.localClippingEnabled,pe=de.init(this.clippingPlanes,Ae),m=xe.get(E,S.length),m.init(),S.push(m),ie.enabled===!0&&ie.isPresenting===!0){const ve=_.xr.getDepthSensingMesh();ve!==null&&Ga(ve,z,-1/0,_.sortObjects)}Ga(E,z,0,_.sortObjects),m.finish(),_.sortObjects===!0&&m.sort(_e,Se),P=ie.enabled===!1||ie.isPresenting===!1||ie.hasDepthSensing()===!1,P&&He.addToRenderList(m,E),this.info.render.frame++,pe===!0&&de.beginShadows();const Y=h.state.shadowsArray;be.render(Y,E,z),pe===!0&&de.endShadows(),this.info.autoReset===!0&&this.info.reset();const Z=m.opaque,k=m.transmissive;if(h.setupLights(),z.isArrayCamera){const ve=z.cameras;if(k.length>0)for(let Re=0,Ue=ve.length;Re<Ue;Re++){const Ie=ve[Re];qu(Z,k,E,Ie)}P&&He.render(E);for(let Re=0,Ue=ve.length;Re<Ue;Re++){const Ie=ve[Re];Xu(m,E,Ie,Ie.viewport)}}else k.length>0&&qu(Z,k,E,z),P&&He.render(E),Xu(m,E,z);I!==null&&(M.updateMultisampleRenderTarget(I),M.updateRenderTargetMipmap(I)),E.isScene===!0&&E.onAfterRender(_,E,z),mt.resetDefaultState(),T=-1,b=null,y.pop(),y.length>0?(h=y[y.length-1],pe===!0&&de.setGlobalState(_.clippingPlanes,h.state.camera)):h=null,S.pop(),S.length>0?m=S[S.length-1]:m=null};function Ga(E,z,Y,Z){if(E.visible===!1)return;if(E.layers.test(z.layers)){if(E.isGroup)Y=E.renderOrder;else if(E.isLOD)E.autoUpdate===!0&&E.update(z);else if(E.isLight)h.pushLight(E),E.castShadow&&h.pushShadow(E);else if(E.isSprite){if(!E.frustumCulled||ee.intersectsSprite(E)){Z&&Pe.setFromMatrixPosition(E.matrixWorld).applyMatrix4(Fe);const Re=X.update(E),Ue=E.material;Ue.visible&&m.push(E,Re,Ue,Y,Pe.z,null)}}else if((E.isMesh||E.isLine||E.isPoints)&&(!E.frustumCulled||ee.intersectsObject(E))){const Re=X.update(E),Ue=E.material;if(Z&&(E.boundingSphere!==void 0?(E.boundingSphere===null&&E.computeBoundingSphere(),Pe.copy(E.boundingSphere.center)):(Re.boundingSphere===null&&Re.computeBoundingSphere(),Pe.copy(Re.boundingSphere.center)),Pe.applyMatrix4(E.matrixWorld).applyMatrix4(Fe)),Array.isArray(Ue)){const Ie=Re.groups;for(let $e=0,Ye=Ie.length;$e<Ye;$e++){const Oe=Ie[$e],rt=Ue[Oe.materialIndex];rt&&rt.visible&&m.push(E,Re,rt,Y,Pe.z,Oe)}}else Ue.visible&&m.push(E,Re,Ue,Y,Pe.z,null)}}const ve=E.children;for(let Re=0,Ue=ve.length;Re<Ue;Re++)Ga(ve[Re],z,Y,Z)}function Xu(E,z,Y,Z){const k=E.opaque,ve=E.transmissive,Re=E.transparent;h.setupLightsView(Y),pe===!0&&de.setGlobalState(_.clippingPlanes,Y),Z&&j.viewport(L.copy(Z)),k.length>0&&ho(k,z,Y),ve.length>0&&ho(ve,z,Y),Re.length>0&&ho(Re,z,Y),j.buffers.depth.setTest(!0),j.buffers.depth.setMask(!0),j.buffers.color.setMask(!0),j.setPolygonOffset(!1)}function qu(E,z,Y,Z){if((Y.isScene===!0?Y.overrideMaterial:null)!==null)return;h.state.transmissionRenderTarget[Z.id]===void 0&&(h.state.transmissionRenderTarget[Z.id]=new yr(1,1,{generateMipmaps:!0,type:K.has("EXT_color_buffer_half_float")||K.has("EXT_color_buffer_float")?ao:_i,minFilter:fr,samples:4,stencilBuffer:s,resolveDepthBuffer:!1,resolveStencilBuffer:!1,colorSpace:it.workingColorSpace}));const ve=h.state.transmissionRenderTarget[Z.id],Re=Z.viewport||L;ve.setSize(Re.z,Re.w);const Ue=_.getRenderTarget();_.setRenderTarget(ve),_.getClearColor(ae),le=_.getClearAlpha(),le<1&&_.setClearColor(16777215,.5),_.clear(),P&&He.render(Y);const Ie=_.toneMapping;_.toneMapping=Bi;const $e=Z.viewport;if(Z.viewport!==void 0&&(Z.viewport=void 0),h.setupLightsView(Z),pe===!0&&de.setGlobalState(_.clippingPlanes,Z),ho(E,Y,Z),M.updateMultisampleRenderTarget(ve),M.updateRenderTargetMipmap(ve),K.has("WEBGL_multisampled_render_to_texture")===!1){let Ye=!1;for(let Oe=0,rt=z.length;Oe<rt;Oe++){const gt=z[Oe],vt=gt.object,Yt=gt.geometry,ot=gt.material,Ne=gt.group;if(ot.side===ai&&vt.layers.test(Z.layers)){const Yn=ot.side;ot.side=en,ot.needsUpdate=!0,ju(vt,Y,Z,Yt,ot,Ne),ot.side=Yn,ot.needsUpdate=!0,Ye=!0}}Ye===!0&&(M.updateMultisampleRenderTarget(ve),M.updateRenderTargetMipmap(ve))}_.setRenderTarget(Ue),_.setClearColor(ae,le),$e!==void 0&&(Z.viewport=$e),_.toneMapping=Ie}function ho(E,z,Y){const Z=z.isScene===!0?z.overrideMaterial:null;for(let k=0,ve=E.length;k<ve;k++){const Re=E[k],Ue=Re.object,Ie=Re.geometry,$e=Z===null?Re.material:Z,Ye=Re.group;Ue.layers.test(Y.layers)&&ju(Ue,z,Y,Ie,$e,Ye)}}function ju(E,z,Y,Z,k,ve){E.onBeforeRender(_,z,Y,Z,k,ve),E.modelViewMatrix.multiplyMatrices(Y.matrixWorldInverse,E.matrixWorld),E.normalMatrix.getNormalMatrix(E.modelViewMatrix),k.onBeforeRender(_,z,Y,Z,E,ve),k.transparent===!0&&k.side===ai&&k.forceSinglePass===!1?(k.side=en,k.needsUpdate=!0,_.renderBufferDirect(Y,z,Z,k,E,ve),k.side=Vi,k.needsUpdate=!0,_.renderBufferDirect(Y,z,Z,k,E,ve),k.side=ai):_.renderBufferDirect(Y,z,Z,k,E,ve),E.onAfterRender(_,z,Y,Z,k,ve)}function po(E,z,Y){z.isScene!==!0&&(z=A);const Z=H.get(E),k=h.state.lights,ve=h.state.shadowsArray,Re=k.state.version,Ue=me.getParameters(E,k.state,ve,z,Y),Ie=me.getProgramCacheKey(Ue);let $e=Z.programs;Z.environment=E.isMeshStandardMaterial?z.environment:null,Z.fog=z.fog,Z.envMap=(E.isMeshStandardMaterial?U:v).get(E.envMap||Z.environment),Z.envMapRotation=Z.environment!==null&&E.envMap===null?z.environmentRotation:E.envMapRotation,$e===void 0&&(E.addEventListener("dispose",je),$e=new Map,Z.programs=$e);let Ye=$e.get(Ie);if(Ye!==void 0){if(Z.currentProgram===Ye&&Z.lightsStateVersion===Re)return Ku(E,Ue),Ye}else Ue.uniforms=me.getUniforms(E),E.onBeforeCompile(Ue,_),Ye=me.acquireProgram(Ue,Ie),$e.set(Ie,Ye),Z.uniforms=Ue.uniforms;const Oe=Z.uniforms;return(!E.isShaderMaterial&&!E.isRawShaderMaterial||E.clipping===!0)&&(Oe.clippingPlanes=de.uniform),Ku(E,Ue),Z.needsLights=Eg(E),Z.lightsStateVersion=Re,Z.needsLights&&(Oe.ambientLightColor.value=k.state.ambient,Oe.lightProbe.value=k.state.probe,Oe.directionalLights.value=k.state.directional,Oe.directionalLightShadows.value=k.state.directionalShadow,Oe.spotLights.value=k.state.spot,Oe.spotLightShadows.value=k.state.spotShadow,Oe.rectAreaLights.value=k.state.rectArea,Oe.ltc_1.value=k.state.rectAreaLTC1,Oe.ltc_2.value=k.state.rectAreaLTC2,Oe.pointLights.value=k.state.point,Oe.pointLightShadows.value=k.state.pointShadow,Oe.hemisphereLights.value=k.state.hemi,Oe.directionalShadowMap.value=k.state.directionalShadowMap,Oe.directionalShadowMatrix.value=k.state.directionalShadowMatrix,Oe.spotShadowMap.value=k.state.spotShadowMap,Oe.spotLightMatrix.value=k.state.spotLightMatrix,Oe.spotLightMap.value=k.state.spotLightMap,Oe.pointShadowMap.value=k.state.pointShadowMap,Oe.pointShadowMatrix.value=k.state.pointShadowMatrix),Z.currentProgram=Ye,Z.uniformsList=null,Ye}function Yu(E){if(E.uniformsList===null){const z=E.currentProgram.getUniforms();E.uniformsList=oa.seqWithValue(z.seq,E.uniforms)}return E.uniformsList}function Ku(E,z){const Y=H.get(E);Y.outputColorSpace=z.outputColorSpace,Y.batching=z.batching,Y.batchingColor=z.batchingColor,Y.instancing=z.instancing,Y.instancingColor=z.instancingColor,Y.instancingMorph=z.instancingMorph,Y.skinning=z.skinning,Y.morphTargets=z.morphTargets,Y.morphNormals=z.morphNormals,Y.morphColors=z.morphColors,Y.morphTargetsCount=z.morphTargetsCount,Y.numClippingPlanes=z.numClippingPlanes,Y.numIntersection=z.numClipIntersection,Y.vertexAlphas=z.vertexAlphas,Y.vertexTangents=z.vertexTangents,Y.toneMapping=z.toneMapping}function Sg(E,z,Y,Z,k){z.isScene!==!0&&(z=A),M.resetTextureUnits();const ve=z.fog,Re=Z.isMeshStandardMaterial?z.environment:null,Ue=I===null?_.outputColorSpace:I.isXRRenderTarget===!0?I.texture.colorSpace:cs,Ie=(Z.isMeshStandardMaterial?U:v).get(Z.envMap||Re),$e=Z.vertexColors===!0&&!!Y.attributes.color&&Y.attributes.color.itemSize===4,Ye=!!Y.attributes.tangent&&(!!Z.normalMap||Z.anisotropy>0),Oe=!!Y.morphAttributes.position,rt=!!Y.morphAttributes.normal,gt=!!Y.morphAttributes.color;let vt=Bi;Z.toneMapped&&(I===null||I.isXRRenderTarget===!0)&&(vt=_.toneMapping);const Yt=Y.morphAttributes.position||Y.morphAttributes.normal||Y.morphAttributes.color,ot=Yt!==void 0?Yt.length:0,Ne=H.get(Z),Yn=h.state.lights;if(pe===!0&&(Ae===!0||E!==b)){const fn=E===b&&Z.id===T;de.setState(Z,E,fn)}let at=!1;Z.version===Ne.__version?(Ne.needsLights&&Ne.lightsStateVersion!==Yn.state.version||Ne.outputColorSpace!==Ue||k.isBatchedMesh&&Ne.batching===!1||!k.isBatchedMesh&&Ne.batching===!0||k.isBatchedMesh&&Ne.batchingColor===!0&&k.colorTexture===null||k.isBatchedMesh&&Ne.batchingColor===!1&&k.colorTexture!==null||k.isInstancedMesh&&Ne.instancing===!1||!k.isInstancedMesh&&Ne.instancing===!0||k.isSkinnedMesh&&Ne.skinning===!1||!k.isSkinnedMesh&&Ne.skinning===!0||k.isInstancedMesh&&Ne.instancingColor===!0&&k.instanceColor===null||k.isInstancedMesh&&Ne.instancingColor===!1&&k.instanceColor!==null||k.isInstancedMesh&&Ne.instancingMorph===!0&&k.morphTexture===null||k.isInstancedMesh&&Ne.instancingMorph===!1&&k.morphTexture!==null||Ne.envMap!==Ie||Z.fog===!0&&Ne.fog!==ve||Ne.numClippingPlanes!==void 0&&(Ne.numClippingPlanes!==de.numPlanes||Ne.numIntersection!==de.numIntersection)||Ne.vertexAlphas!==$e||Ne.vertexTangents!==Ye||Ne.morphTargets!==Oe||Ne.morphNormals!==rt||Ne.morphColors!==gt||Ne.toneMapping!==vt||Ne.morphTargetsCount!==ot)&&(at=!0):(at=!0,Ne.__version=Z.version);let vn=Ne.currentProgram;at===!0&&(vn=po(Z,z,k));let br=!1,nn=!1,ps=!1;const xt=vn.getUniforms(),Dn=Ne.uniforms;if(j.useProgram(vn.program)&&(br=!0,nn=!0,ps=!0),Z.id!==T&&(T=Z.id,nn=!0),br||b!==E){j.buffers.depth.getReversed()?(ye.copy(E.projectionMatrix),ES(ye),bS(ye),xt.setValue(w,"projectionMatrix",ye)):xt.setValue(w,"projectionMatrix",E.projectionMatrix),xt.setValue(w,"viewMatrix",E.matrixWorldInverse);const Ei=xt.map.cameraPosition;Ei!==void 0&&Ei.setValue(w,ze.setFromMatrixPosition(E.matrixWorld)),se.logarithmicDepthBuffer&&xt.setValue(w,"logDepthBufFC",2/(Math.log(E.far+1)/Math.LN2)),(Z.isMeshPhongMaterial||Z.isMeshToonMaterial||Z.isMeshLambertMaterial||Z.isMeshBasicMaterial||Z.isMeshStandardMaterial||Z.isShaderMaterial)&&xt.setValue(w,"isOrthographic",E.isOrthographicCamera===!0),b!==E&&(b=E,nn=!0,ps=!0)}if(k.isSkinnedMesh){xt.setOptional(w,k,"bindMatrix"),xt.setOptional(w,k,"bindMatrixInverse");const fn=k.skeleton;fn&&(fn.boneTexture===null&&fn.computeBoneTexture(),xt.setValue(w,"boneTexture",fn.boneTexture,M))}k.isBatchedMesh&&(xt.setOptional(w,k,"batchingTexture"),xt.setValue(w,"batchingTexture",k._matricesTexture,M),xt.setOptional(w,k,"batchingIdTexture"),xt.setValue(w,"batchingIdTexture",k._indirectTexture,M),xt.setOptional(w,k,"batchingColorTexture"),k._colorsTexture!==null&&xt.setValue(w,"batchingColorTexture",k._colorsTexture,M));const ms=Y.morphAttributes;if((ms.position!==void 0||ms.normal!==void 0||ms.color!==void 0)&&Le.update(k,Y,vn),(nn||Ne.receiveShadow!==k.receiveShadow)&&(Ne.receiveShadow=k.receiveShadow,xt.setValue(w,"receiveShadow",k.receiveShadow)),Z.isMeshGouraudMaterial&&Z.envMap!==null&&(Dn.envMap.value=Ie,Dn.flipEnvMap.value=Ie.isCubeTexture&&Ie.isRenderTargetTexture===!1?-1:1),Z.isMeshStandardMaterial&&Z.envMap===null&&z.environment!==null&&(Dn.envMapIntensity.value=z.environmentIntensity),nn&&(xt.setValue(w,"toneMappingExposure",_.toneMappingExposure),Ne.needsLights&&Mg(Dn,ps),ve&&Z.fog===!0&&he.refreshFogUniforms(Dn,ve),he.refreshMaterialUniforms(Dn,Z,G,te,h.state.transmissionRenderTarget[E.id]),oa.upload(w,Yu(Ne),Dn,M)),Z.isShaderMaterial&&Z.uniformsNeedUpdate===!0&&(oa.upload(w,Yu(Ne),Dn,M),Z.uniformsNeedUpdate=!1),Z.isSpriteMaterial&&xt.setValue(w,"center",k.center),xt.setValue(w,"modelViewMatrix",k.modelViewMatrix),xt.setValue(w,"normalMatrix",k.normalMatrix),xt.setValue(w,"modelMatrix",k.matrixWorld),Z.isShaderMaterial||Z.isRawShaderMaterial){const fn=Z.uniformsGroups;for(let Ei=0,bi=fn.length;Ei<bi;Ei++){const Zu=fn[Ei];B.update(Zu,vn),B.bind(Zu,vn)}}return vn}function Mg(E,z){E.ambientLightColor.needsUpdate=z,E.lightProbe.needsUpdate=z,E.directionalLights.needsUpdate=z,E.directionalLightShadows.needsUpdate=z,E.pointLights.needsUpdate=z,E.pointLightShadows.needsUpdate=z,E.spotLights.needsUpdate=z,E.spotLightShadows.needsUpdate=z,E.rectAreaLights.needsUpdate=z,E.hemisphereLights.needsUpdate=z}function Eg(E){return E.isMeshLambertMaterial||E.isMeshToonMaterial||E.isMeshPhongMaterial||E.isMeshStandardMaterial||E.isShadowMaterial||E.isShaderMaterial&&E.lights===!0}this.getActiveCubeFace=function(){return R},this.getActiveMipmapLevel=function(){return D},this.getRenderTarget=function(){return I},this.setRenderTargetTextures=function(E,z,Y){H.get(E.texture).__webglTexture=z,H.get(E.depthTexture).__webglTexture=Y;const Z=H.get(E);Z.__hasExternalTextures=!0,Z.__autoAllocateDepthBuffer=Y===void 0,Z.__autoAllocateDepthBuffer||K.has("WEBGL_multisampled_render_to_texture")===!0&&(console.warn("THREE.WebGLRenderer: Render-to-texture extension was disabled because an external texture was provided"),Z.__useRenderToTexture=!1)},this.setRenderTargetFramebuffer=function(E,z){const Y=H.get(E);Y.__webglFramebuffer=z,Y.__useDefaultFramebuffer=z===void 0},this.setRenderTarget=function(E,z=0,Y=0){I=E,R=z,D=Y;let Z=!0,k=null,ve=!1,Re=!1;if(E){const Ie=H.get(E);if(Ie.__useDefaultFramebuffer!==void 0)j.bindFramebuffer(w.FRAMEBUFFER,null),Z=!1;else if(Ie.__webglFramebuffer===void 0)M.setupRenderTarget(E);else if(Ie.__hasExternalTextures)M.rebindTextures(E,H.get(E.texture).__webglTexture,H.get(E.depthTexture).__webglTexture);else if(E.depthBuffer){const Oe=E.depthTexture;if(Ie.__boundDepthTexture!==Oe){if(Oe!==null&&H.has(Oe)&&(E.width!==Oe.image.width||E.height!==Oe.image.height))throw new Error("WebGLRenderTarget: Attached DepthTexture is initialized to the incorrect size.");M.setupDepthRenderbuffer(E)}}const $e=E.texture;($e.isData3DTexture||$e.isDataArrayTexture||$e.isCompressedArrayTexture)&&(Re=!0);const Ye=H.get(E).__webglFramebuffer;E.isWebGLCubeRenderTarget?(Array.isArray(Ye[z])?k=Ye[z][Y]:k=Ye[z],ve=!0):E.samples>0&&M.useMultisampledRTT(E)===!1?k=H.get(E).__webglMultisampledFramebuffer:Array.isArray(Ye)?k=Ye[Y]:k=Ye,L.copy(E.viewport),Q.copy(E.scissor),$=E.scissorTest}else L.copy(De).multiplyScalar(G).floor(),Q.copy(Be).multiplyScalar(G).floor(),$=Je;if(j.bindFramebuffer(w.FRAMEBUFFER,k)&&Z&&j.drawBuffers(E,k),j.viewport(L),j.scissor(Q),j.setScissorTest($),ve){const Ie=H.get(E.texture);w.framebufferTexture2D(w.FRAMEBUFFER,w.COLOR_ATTACHMENT0,w.TEXTURE_CUBE_MAP_POSITIVE_X+z,Ie.__webglTexture,Y)}else if(Re){const Ie=H.get(E.texture),$e=z||0;w.framebufferTextureLayer(w.FRAMEBUFFER,w.COLOR_ATTACHMENT0,Ie.__webglTexture,Y||0,$e)}T=-1},this.readRenderTargetPixels=function(E,z,Y,Z,k,ve,Re){if(!(E&&E.isWebGLRenderTarget)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");return}let Ue=H.get(E).__webglFramebuffer;if(E.isWebGLCubeRenderTarget&&Re!==void 0&&(Ue=Ue[Re]),Ue){j.bindFramebuffer(w.FRAMEBUFFER,Ue);try{const Ie=E.texture,$e=Ie.format,Ye=Ie.type;if(!se.textureFormatReadable($e)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in RGBA or implementation defined format.");return}if(!se.textureTypeReadable(Ye)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in UnsignedByteType or implementation defined type.");return}z>=0&&z<=E.width-Z&&Y>=0&&Y<=E.height-k&&w.readPixels(z,Y,Z,k,Xe.convert($e),Xe.convert(Ye),ve)}finally{const Ie=I!==null?H.get(I).__webglFramebuffer:null;j.bindFramebuffer(w.FRAMEBUFFER,Ie)}}},this.readRenderTargetPixelsAsync=async function(E,z,Y,Z,k,ve,Re){if(!(E&&E.isWebGLRenderTarget))throw new Error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");let Ue=H.get(E).__webglFramebuffer;if(E.isWebGLCubeRenderTarget&&Re!==void 0&&(Ue=Ue[Re]),Ue){const Ie=E.texture,$e=Ie.format,Ye=Ie.type;if(!se.textureFormatReadable($e))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in RGBA or implementation defined format.");if(!se.textureTypeReadable(Ye))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in UnsignedByteType or implementation defined type.");if(z>=0&&z<=E.width-Z&&Y>=0&&Y<=E.height-k){j.bindFramebuffer(w.FRAMEBUFFER,Ue);const Oe=w.createBuffer();w.bindBuffer(w.PIXEL_PACK_BUFFER,Oe),w.bufferData(w.PIXEL_PACK_BUFFER,ve.byteLength,w.STREAM_READ),w.readPixels(z,Y,Z,k,Xe.convert($e),Xe.convert(Ye),0);const rt=I!==null?H.get(I).__webglFramebuffer:null;j.bindFramebuffer(w.FRAMEBUFFER,rt);const gt=w.fenceSync(w.SYNC_GPU_COMMANDS_COMPLETE,0);return w.flush(),await MS(w,gt,4),w.bindBuffer(w.PIXEL_PACK_BUFFER,Oe),w.getBufferSubData(w.PIXEL_PACK_BUFFER,0,ve),w.deleteBuffer(Oe),w.deleteSync(gt),ve}else throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: requested read bounds are out of range.")}},this.copyFramebufferToTexture=function(E,z=null,Y=0){E.isTexture!==!0&&(Ds("WebGLRenderer: copyFramebufferToTexture function signature has changed."),z=arguments[0]||null,E=arguments[1]);const Z=Math.pow(2,-Y),k=Math.floor(E.image.width*Z),ve=Math.floor(E.image.height*Z),Re=z!==null?z.x:0,Ue=z!==null?z.y:0;M.setTexture2D(E,0),w.copyTexSubImage2D(w.TEXTURE_2D,Y,0,0,Re,Ue,k,ve),j.unbindTexture()},this.copyTextureToTexture=function(E,z,Y=null,Z=null,k=0){E.isTexture!==!0&&(Ds("WebGLRenderer: copyTextureToTexture function signature has changed."),Z=arguments[0]||null,E=arguments[1],z=arguments[2],k=arguments[3]||0,Y=null);let ve,Re,Ue,Ie,$e,Ye,Oe,rt,gt;const vt=E.isCompressedTexture?E.mipmaps[k]:E.image;Y!==null?(ve=Y.max.x-Y.min.x,Re=Y.max.y-Y.min.y,Ue=Y.isBox3?Y.max.z-Y.min.z:1,Ie=Y.min.x,$e=Y.min.y,Ye=Y.isBox3?Y.min.z:0):(ve=vt.width,Re=vt.height,Ue=vt.depth||1,Ie=0,$e=0,Ye=0),Z!==null?(Oe=Z.x,rt=Z.y,gt=Z.z):(Oe=0,rt=0,gt=0);const Yt=Xe.convert(z.format),ot=Xe.convert(z.type);let Ne;z.isData3DTexture?(M.setTexture3D(z,0),Ne=w.TEXTURE_3D):z.isDataArrayTexture||z.isCompressedArrayTexture?(M.setTexture2DArray(z,0),Ne=w.TEXTURE_2D_ARRAY):(M.setTexture2D(z,0),Ne=w.TEXTURE_2D),w.pixelStorei(w.UNPACK_FLIP_Y_WEBGL,z.flipY),w.pixelStorei(w.UNPACK_PREMULTIPLY_ALPHA_WEBGL,z.premultiplyAlpha),w.pixelStorei(w.UNPACK_ALIGNMENT,z.unpackAlignment);const Yn=w.getParameter(w.UNPACK_ROW_LENGTH),at=w.getParameter(w.UNPACK_IMAGE_HEIGHT),vn=w.getParameter(w.UNPACK_SKIP_PIXELS),br=w.getParameter(w.UNPACK_SKIP_ROWS),nn=w.getParameter(w.UNPACK_SKIP_IMAGES);w.pixelStorei(w.UNPACK_ROW_LENGTH,vt.width),w.pixelStorei(w.UNPACK_IMAGE_HEIGHT,vt.height),w.pixelStorei(w.UNPACK_SKIP_PIXELS,Ie),w.pixelStorei(w.UNPACK_SKIP_ROWS,$e),w.pixelStorei(w.UNPACK_SKIP_IMAGES,Ye);const ps=E.isDataArrayTexture||E.isData3DTexture,xt=z.isDataArrayTexture||z.isData3DTexture;if(E.isRenderTargetTexture||E.isDepthTexture){const Dn=H.get(E),ms=H.get(z),fn=H.get(Dn.__renderTarget),Ei=H.get(ms.__renderTarget);j.bindFramebuffer(w.READ_FRAMEBUFFER,fn.__webglFramebuffer),j.bindFramebuffer(w.DRAW_FRAMEBUFFER,Ei.__webglFramebuffer);for(let bi=0;bi<Ue;bi++)ps&&w.framebufferTextureLayer(w.READ_FRAMEBUFFER,w.COLOR_ATTACHMENT0,H.get(E).__webglTexture,k,Ye+bi),E.isDepthTexture?(xt&&w.framebufferTextureLayer(w.DRAW_FRAMEBUFFER,w.COLOR_ATTACHMENT0,H.get(z).__webglTexture,k,gt+bi),w.blitFramebuffer(Ie,$e,ve,Re,Oe,rt,ve,Re,w.DEPTH_BUFFER_BIT,w.NEAREST)):xt?w.copyTexSubImage3D(Ne,k,Oe,rt,gt+bi,Ie,$e,ve,Re):w.copyTexSubImage2D(Ne,k,Oe,rt,gt+bi,Ie,$e,ve,Re);j.bindFramebuffer(w.READ_FRAMEBUFFER,null),j.bindFramebuffer(w.DRAW_FRAMEBUFFER,null)}else xt?E.isDataTexture||E.isData3DTexture?w.texSubImage3D(Ne,k,Oe,rt,gt,ve,Re,Ue,Yt,ot,vt.data):z.isCompressedArrayTexture?w.compressedTexSubImage3D(Ne,k,Oe,rt,gt,ve,Re,Ue,Yt,vt.data):w.texSubImage3D(Ne,k,Oe,rt,gt,ve,Re,Ue,Yt,ot,vt):E.isDataTexture?w.texSubImage2D(w.TEXTURE_2D,k,Oe,rt,ve,Re,Yt,ot,vt.data):E.isCompressedTexture?w.compressedTexSubImage2D(w.TEXTURE_2D,k,Oe,rt,vt.width,vt.height,Yt,vt.data):w.texSubImage2D(w.TEXTURE_2D,k,Oe,rt,ve,Re,Yt,ot,vt);w.pixelStorei(w.UNPACK_ROW_LENGTH,Yn),w.pixelStorei(w.UNPACK_IMAGE_HEIGHT,at),w.pixelStorei(w.UNPACK_SKIP_PIXELS,vn),w.pixelStorei(w.UNPACK_SKIP_ROWS,br),w.pixelStorei(w.UNPACK_SKIP_IMAGES,nn),k===0&&z.generateMipmaps&&w.generateMipmap(Ne),j.unbindTexture()},this.copyTextureToTexture3D=function(E,z,Y=null,Z=null,k=0){return E.isTexture!==!0&&(Ds("WebGLRenderer: copyTextureToTexture3D function signature has changed."),Y=arguments[0]||null,Z=arguments[1]||null,E=arguments[2],z=arguments[3],k=arguments[4]||0),Ds('WebGLRenderer: copyTextureToTexture3D function has been deprecated. Use "copyTextureToTexture" instead.'),this.copyTextureToTexture(E,z,Y,Z,k)},this.initRenderTarget=function(E){H.get(E).__webglFramebuffer===void 0&&M.setupRenderTarget(E)},this.initTexture=function(E){E.isCubeTexture?M.setTextureCube(E,0):E.isData3DTexture?M.setTexture3D(E,0):E.isDataArrayTexture||E.isCompressedArrayTexture?M.setTexture2DArray(E,0):M.setTexture2D(E,0),j.unbindTexture()},this.resetState=function(){R=0,D=0,I=null,j.reset(),mt.reset()},typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}get coordinateSystem(){return ci}get outputColorSpace(){return this._outputColorSpace}set outputColorSpace(e){this._outputColorSpace=e;const n=this.getContext();n.drawingBufferColorspace=it._getDrawingBufferColorSpace(e),n.unpackColorSpace=it._getUnpackColorSpace()}}class NA extends cn{constructor(){super(),this.isScene=!0,this.type="Scene",this.background=null,this.environment=null,this.fog=null,this.backgroundBlurriness=0,this.backgroundIntensity=1,this.backgroundRotation=new vi,this.environmentIntensity=1,this.environmentRotation=new vi,this.overrideMaterial=null,typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}copy(e,n){return super.copy(e,n),e.background!==null&&(this.background=e.background.clone()),e.environment!==null&&(this.environment=e.environment.clone()),e.fog!==null&&(this.fog=e.fog.clone()),this.backgroundBlurriness=e.backgroundBlurriness,this.backgroundIntensity=e.backgroundIntensity,this.backgroundRotation.copy(e.backgroundRotation),this.environmentIntensity=e.environmentIntensity,this.environmentRotation.copy(e.environmentRotation),e.overrideMaterial!==null&&(this.overrideMaterial=e.overrideMaterial.clone()),this.matrixAutoUpdate=e.matrixAutoUpdate,this}toJSON(e){const n=super.toJSON(e);return this.fog!==null&&(n.object.fog=this.fog.toJSON()),this.backgroundBlurriness>0&&(n.object.backgroundBlurriness=this.backgroundBlurriness),this.backgroundIntensity!==1&&(n.object.backgroundIntensity=this.backgroundIntensity),n.object.backgroundRotation=this.backgroundRotation.toArray(),this.environmentIntensity!==1&&(n.object.environmentIntensity=this.environmentIntensity),n.object.environmentRotation=this.environmentRotation.toArray(),n}}class Ou extends $i{constructor(e=1,n=.4,i=64,r=8,s=2,o=3){super(),this.type="TorusKnotGeometry",this.parameters={radius:e,tube:n,tubularSegments:i,radialSegments:r,p:s,q:o},i=Math.floor(i),r=Math.floor(r);const a=[],l=[],c=[],u=[],f=new q,d=new q,p=new q,g=new q,x=new q,m=new q,h=new q;for(let y=0;y<=i;++y){const _=y/i*s*Math.PI*2;S(_,s,o,e,p),S(_+.01,s,o,e,g),m.subVectors(g,p),h.addVectors(g,p),x.crossVectors(m,h),h.crossVectors(x,m),x.normalize(),h.normalize();for(let O=0;O<=r;++O){const R=O/r*Math.PI*2,D=-n*Math.cos(R),I=n*Math.sin(R);f.x=p.x+(D*h.x+I*x.x),f.y=p.y+(D*h.y+I*x.y),f.z=p.z+(D*h.z+I*x.z),l.push(f.x,f.y,f.z),d.subVectors(f,p).normalize(),c.push(d.x,d.y,d.z),u.push(y/i),u.push(O/r)}}for(let y=1;y<=i;y++)for(let _=1;_<=r;_++){const O=(r+1)*(y-1)+(_-1),R=(r+1)*y+(_-1),D=(r+1)*y+_,I=(r+1)*(y-1)+_;a.push(O,R,I),a.push(R,D,I)}this.setIndex(a),this.setAttribute("position",new Gn(l,3)),this.setAttribute("normal",new Gn(c,3)),this.setAttribute("uv",new Gn(u,2));function S(y,_,O,R,D){const I=Math.cos(y),T=Math.sin(y),b=O/_*y,L=Math.cos(b);D.x=R*(2+L)*.5*I,D.y=R*(2+L)*T*.5,D.z=R*Math.sin(b)*.5}}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new Ou(e.radius,e.tube,e.tubularSegments,e.radialSegments,e.p,e.q)}}typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("register",{detail:{revision:Tu}}));typeof window<"u"&&(window.__THREE__?console.warn("WARNING: Multiple instances of Three.js being imported."):window.__THREE__=Tu);const FA=["id","title"],BA=["id"],zA=["id"],Et=jt({__name:"RaPillBadge",props:{label:{},tone:{default:"neutral"},title:{default:""},pillId:{default:void 0},dotId:{default:void 0},labelId:{default:void 0}},setup(t){return(e,n)=>(oe(),ue("span",{id:t.pillId,class:Bt(["ra-pill",`is-${t.tone}`]),title:t.title},[F("span",{id:t.dotId,class:"ra-pill__dot"},null,8,BA),F("span",{id:t.labelId},fe(t.label),9,zA)],10,FA))}}),kA={class:"ra-ctrl-stack"},HA={class:"ra-deck-hero"},VA={class:"ra-flex-row",style:{"margin-top":"10px"}},GA={class:"ra-deck-grid"},WA=["onClick"],$A={class:"ra-flex-row",style:{"justify-content":"space-between"}},XA={class:"ra-text-dim"},qA={class:"ra-deck-progress"},jA=jt({__name:"PageMain",props:{phases:{},metadata:{}},emits:["navigate"],setup(t,{emit:e}){const n=e,i=on(null);let r=null,s=0;return wa(()=>{try{const o=i.value;if(!o)return;const a=new NA,l=new pn(45,220/90,.1,100);l.position.z=5,r=new OA({alpha:!0,antialias:!0}),r.setSize(220,90),o.appendChild(r.domElement);const c=new kn(new Ou(1.1,.28,64,12),new Uu({color:6189796,wireframe:!0}));a.add(c);const u=()=>{r&&(c.rotation.y+=.01,c.rotation.x+=.006,r.render(a,l),s=requestAnimationFrame(u))};s=requestAnimationFrame(u)}catch{}}),pu(()=>{s&&cancelAnimationFrame(s),r==null||r.dispose()}),(o,a)=>(oe(),ue("div",kA,[F("section",HA,[F("div",null,[a[0]||(a[0]=F("h2",null,"ResonantAudio — 5-Phase Architecture & Planning Hub",-1)),a[1]||(a[1]=F("p",{class:"ra-text-dim"}," Live AST-synchronized documentation deck tracking Phases, 21 Milestones, Class UML, Function Flowcharts, and Module Data Flows. ",-1)),F("div",VA,[et(Ge(Et),{label:`${t.metadata.phase_count} Phases`,tone:"accent"},null,8,["label"]),et(Ge(Et),{label:`${t.metadata.milestone_count} Milestones`,tone:"ok"},null,8,["label"]),et(Ge(Et),{label:`${t.metadata.class_count} AST Classes`,tone:"neutral"},null,8,["label"]),et(Ge(Et),{label:`${t.metadata.module_count} Modules`,tone:"neutral"},null,8,["label"]),et(Ge(Et),{label:`${t.metadata.edge_count} UML Edges`,tone:"neutral"},null,8,["label"])])]),F("div",{ref_key:"threeMount",ref:i},null,512)]),F("section",GA,[(oe(!0),ue(We,null,tt(t.phases,l=>(oe(),ue("article",{key:l.id,class:"ra-deck-card is-clickable",onClick:c=>n("navigate",{page:"phase",p:l.id})},[F("div",$A,[F("strong",null,"Phase "+fe(l.number),1),et(Ge(Et),{label:`${l.done_count} / ${l.total_count} Done`,tone:l.done_count===l.total_count&&l.total_count>0?"ok":l.done_count>0?"warn":"neutral"},null,8,["label","tone"])]),F("h3",null,fe(l.title),1),F("p",XA,fe(l.goal),1),F("div",qA,[F("div",{class:"ra-deck-progress__bar",style:ss({width:`${l.total_count?l.done_count/l.total_count*100:0}%`})},null,4)])],8,WA))),128))])]))}});let Hl=null;const oh=new Map;function YA(){return Hl||(Hl=Ii.get("./deck_data/plans/index.json").catch(()=>({schema:1,plans:[]}))),Hl}async function KA(t){const e=oh.get(t);if(e)return e;const i=(await YA()).plans.find(s=>s.milestone_id===t);if(!i)return null;const r=await Ii.get(`./deck_data/${i.file}`);return oh.set(t,r),r}const ZA={class:"ra-deck-card ra-plan-card"},JA={class:"ra-flex-row",style:{"justify-content":"space-between"}},QA={class:"ra-flex-row"},ew={class:"ra-plan-mono"},tw={class:"ra-text-dim"},nw={key:0,class:"ra-plan-attr-list"},iw={class:"ra-plan-mono"},rw={key:1,class:"ra-plan-table"},sw={class:"ra-plan-mono"},ow={class:"ra-plan-mono"},aw=jt({__name:"PlanClassCard",props:{cls:{},codeClassId:{}},emits:["open-uml"],setup(t,{emit:e}){const n=e;return(i,r)=>(oe(),ue("article",ZA,[F("div",JA,[F("strong",null,fe(t.cls.name),1),F("div",QA,[et(Ge(Et),{label:t.cls.stereotype,tone:"accent"},null,8,["label"]),et(Ge(Et),{label:t.cls.change,tone:t.cls.change==="new"?"ok":t.cls.change==="edit"?"warn":"neutral"},null,8,["label","tone"]),t.codeClassId!==void 0?(oe(),ue("button",{key:0,type:"button",class:"ra-btn ra-btn--sm",onClick:r[0]||(r[0]=s=>n("open-uml",t.codeClassId))},"✓ In code → UML")):Jt("",!0)])]),F("code",ew,fe(t.cls.module),1),F("p",tw,fe(t.cls.doc),1),t.cls.attributes.length?(oe(),ue("ul",nw,[(oe(!0),ue(We,null,tt(t.cls.attributes,(s,o)=>(oe(),ue("li",{key:o},[F("code",iw,fe(s),1)]))),128))])):Jt("",!0),t.cls.methods.length?(oe(),ue("table",rw,[r[1]||(r[1]=F("thead",null,[F("tr",null,[F("th",null,"Method"),F("th",null,"Signature"),F("th",null,"Purpose")])],-1)),F("tbody",null,[(oe(!0),ue(We,null,tt(t.cls.methods,s=>(oe(),ue("tr",{key:s.name},[F("td",null,[F("code",sw,fe(s.name),1)]),F("td",null,[F("code",ow,fe(s.signature),1)]),F("td",null,fe(s.doc),1)]))),128))])])):Jt("",!0)]))}}),ah=["dsp_core","dsp_math","dsp_output_controls","dsp_nodes","dsp_graph","config","api","webapp","tools","tests"],Vl=250,Go=90,Wo=24,lw=40,cw=15,Gl=4,uw=16,fw=6,lh={new:0,edit:1,existing:2};function dw(t){const e=t.methods.map(r=>`${r.name}()`),n=e.length>0?e:t.attributes.map(r=>r.split(":")[0]??r),i=n.slice(0,Gl);return n.length>Gl&&i.push(`+${n.length-Gl} more`),i}function ch(t){const e=ah.indexOf(t);return e>=0?e:ah.length}function hw(t,e){const i=[...new Set(t.map(l=>l.layer))].sort((l,c)=>ch(l)-ch(c)).map((l,c)=>({layer:l,x:Wo+c*(Vl+Go)})),r=new Map;let s=0;for(const l of i){const c=t.filter(f=>f.layer===l.layer).sort((f,d)=>(lh[f.change]??3)-(lh[d.change]??3)||f.name.localeCompare(d.name));let u=Wo+26;for(const f of c){const d=dw(f),p=lw+d.length*cw+8;r.set(f.name,{cls:f,x:l.x,y:u,w:Vl,h:p,lines:d}),u+=p+uw}s=Math.max(s,u)}const o=[];e.forEach((l,c)=>{const u=r.get(l.src),f=r.get(l.dst);if(!u||!f)return;const d=c%8*fw,p=u.y+u.h/2,g=f.y+f.h/2;let x,m;if(f.x>u.x){const h=u.x+u.w,S=h+Go/2-20+d;x=`M${h},${p} H${S} V${g} H${f.x}`,m=S+4}else if(f.x<u.x){const h=u.x,S=h-Go/2+20-d;x=`M${h},${p} H${S} V${g} H${f.x+f.w}`,m=S+4}else{const h=u.x+u.w,S=h+18+d;x=`M${h},${p} H${S} V${g} H${f.x+f.w}`,m=S+4}o.push({rel:l,d:x,labelX:m,labelY:(p+g)/2,kind:l.kind})});const a=Wo*2+i.length*Vl+Math.max(0,i.length-1)*Go+40;return{boxes:[...r.values()],edges:o,columns:i,width:a,height:s+Wo}}const pw={class:"ra-plan-diagram"},mw=["viewBox","width","height"],gw=["x"],_w=["d","marker-end","marker-start"],vw=["x","y"],xw=["onClick"],yw=["x","y","width","height"],Sw=["x","y"],Mw=["x","y"],Ew=["x","y"],bw=jt({__name:"PlanClassDiagram",props:{classes:{},relations:{},selected:{},inCode:{}},emits:["select"],setup(t,{emit:e}){const n=t,i=e,r=ut(()=>hw(n.classes,n.relations));function s(a){if(a==="inherits"||a==="implements")return"url(#ra-plan-tri)";if(a==="uses")return"url(#ra-plan-arrow)"}function o(a,l){return n.selected!==void 0&&(n.selected===a||n.selected===l)}return(a,l)=>(oe(),ue("div",pw,[(oe(),ue("svg",{viewBox:`0 0 ${r.value.width} ${r.value.height}`,width:r.value.width,height:r.value.height},[l[0]||(l[0]=uv('<defs><marker id="ra-plan-tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto"><path d="M1,1 L11,6 L1,11 Z" class="ra-plan-marker-hollow"></path></marker><marker id="ra-plan-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto"><path d="M1,1 L11,6 L1,11" class="ra-plan-marker-open"></path></marker><marker id="ra-plan-diamond" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="14" markerHeight="10" orient="auto"><path d="M1,5 L8,1 L15,5 L8,9 Z" class="ra-plan-marker-solid"></path></marker></defs>',1)),(oe(!0),ue(We,null,tt(r.value.columns,c=>(oe(),ue("text",{key:c.layer,x:c.x,y:"22",class:"ra-plan-col-label"},fe(c.layer),9,gw))),128)),(oe(!0),ue(We,null,tt(r.value.edges,(c,u)=>(oe(),ue("g",{key:u,class:Bt(["ra-plan-edge",`is-${c.kind}`,{"is-active":o(c.rel.src,c.rel.dst)}])},[F("path",{d:c.d,"marker-end":s(c.kind),"marker-start":c.kind==="composes"?"url(#ra-plan-diamond)":void 0},null,8,_w),c.rel.label?(oe(),ue("text",{key:0,x:c.labelX,y:c.labelY,class:"ra-plan-edge-label"},fe(c.rel.label),9,vw)):Jt("",!0)],2))),128)),(oe(!0),ue(We,null,tt(r.value.boxes,c=>(oe(),ue("g",{key:c.cls.name,class:Bt(["ra-plan-box",`is-${c.cls.change}`,{"is-selected":t.selected===c.cls.name}]),onClick:u=>i("select",c.cls.name)},[F("rect",{x:c.x,y:c.y,width:c.w,height:c.h,rx:"6"},null,8,yw),F("text",{x:c.x+10,y:c.y+17,class:"ra-plan-box-name"},fe(c.cls.name),9,Sw),F("text",{x:c.x+10,y:c.y+32,class:"ra-plan-box-meta"}," «"+fe(c.cls.stereotype)+"» · "+fe(c.cls.change)+fe(t.inCode.has(c.cls.name)?" · ✓ in code":""),9,Mw),(oe(!0),ue(We,null,tt(c.lines,(u,f)=>(oe(),ue("text",{key:f,x:c.x+10,y:c.y+52+f*15,class:"ra-plan-box-line"},fe(u),9,Ew))),128))],10,xw))),128))],8,mw))]))}}),Tw={class:"ra-plan-diagram"},Aw=["viewBox","width","height"],ww=["x","width"],Rw=["x"],Cw=["x1","x2","y2"],Pw=["d"],Dw=["x","y"],Lw=["x","y"],ws=200,uh=46,fh=46,Uw=jt({__name:"PlanSequenceSvg",props:{sequence:{}},setup(t){const e=t,n=ut(()=>{const o=new Map;return e.sequence.participants.forEach((a,l)=>o.set(a,30+l*ws+ws/2)),o}),i=ut(()=>60+e.sequence.participants.length*ws),r=ut(()=>uh+(e.sequence.messages.length+1)*fh),s=ut(()=>e.sequence.messages.map((o,a)=>{const l=n.value.get(o.from)??0,c=n.value.get(o.to)??0,u=uh+24+a*fh,f=l===c,d=f?`M${l},${u} h40 v14 h-38`:`M${l},${u} H${c+(c>l?-4:4)}`,p=f?l+46:Math.min(l,c)+8;return{msg:o,d,textX:p,y:u,self:f}}));return(o,a)=>(oe(),ue("div",Tw,[(oe(),ue("svg",{viewBox:`0 0 ${i.value} ${r.value}`,width:i.value,height:r.value},[a[0]||(a[0]=F("defs",null,[F("marker",{id:"ra-plan-seq-arrow",viewBox:"0 0 10 10",refX:"9",refY:"5",markerWidth:"8",markerHeight:"8",orient:"auto"},[F("path",{d:"M0,0 L10,5 L0,10 Z",class:"ra-plan-marker-solid"})])],-1)),(oe(!0),ue(We,null,tt(t.sequence.participants,l=>(oe(),ue("g",{key:l},[F("rect",{x:(n.value.get(l)??0)-ws/2+8,y:"6",width:ws-16,height:"28",rx:"5",class:"ra-plan-lane-head"},null,8,ww),F("text",{x:n.value.get(l)??0,y:"24","text-anchor":"middle",class:"ra-plan-box-meta"},fe(l),9,Rw),F("line",{x1:n.value.get(l)??0,y1:"34",x2:n.value.get(l)??0,y2:r.value-6,class:"ra-plan-lifeline"},null,8,Cw)]))),128)),(oe(!0),ue(We,null,tt(s.value,(l,c)=>(oe(),ue("g",{key:c,class:"ra-plan-msg"},[F("path",{d:l.d,"marker-end":"url(#ra-plan-seq-arrow)"},null,8,Pw),F("text",{x:l.textX,y:l.y-6,class:"ra-plan-msg-text"},fe(c+1)+". "+fe(l.msg.text),9,Dw),l.msg.note?(oe(),ue("text",{key:0,x:l.textX,y:l.y+(l.self?28:14),class:"ra-plan-edge-label"},fe(l.msg.note),9,Lw)):Jt("",!0)]))),128))],8,Aw))]))}}),Iw={class:"ra-plan-steps"},Ow=["onClick"],Nw={class:"ra-flex-row",style:{"justify-content":"space-between"}},Fw={class:"ra-flex-row"},Bw={class:"ra-plan-attr-list"},zw={class:"ra-plan-mono"},kw={key:0,class:"ra-plan-chip-row"},Hw={class:"ra-plan-mono ra-text-dim"},Vw=jt({__name:"PlanStepList",props:{steps:{},activeStep:{},done:{type:Boolean}},emits:["select-step"],setup(t,{emit:e}){const n=e;return(i,r)=>(oe(),ue("ol",Iw,[(oe(!0),ue(We,null,tt(t.steps,s=>(oe(),ue("li",{key:s.id,class:Bt(["ra-deck-card is-clickable",{"is-selected":t.activeStep===s.id}]),onClick:o=>n("select-step",t.activeStep===s.id?void 0:s.id)},[F("div",Nw,[F("strong",null,fe(s.id)+" · "+fe(s.title),1),F("div",Fw,[et(Ge(Et),{label:s.layer,tone:"accent"},null,8,["label"]),et(Ge(Et),{label:t.done?"done":"open",tone:t.done?"ok":"neutral"},null,8,["label","tone"])])]),F("ul",Bw,[(oe(!0),ue(We,null,tt(s.files,o=>(oe(),ue("li",{key:o},[F("code",zw,fe(o),1)]))),128))]),s.tests.length?(oe(),ue("div",kw,[(oe(!0),ue(We,null,tt(s.tests,o=>(oe(),ue("span",{key:o,class:"ra-plan-chip"},fe(o),1))),128))])):Jt("",!0),F("code",Hw,"gate: "+fe(s.gate),1)],10,Ow))),128))]))}}),Gw={class:"ra-ctrl-stack"},Ww={class:"ra-flex-row",style:{"justify-content":"space-between"}},$w={class:"ra-text-dim"},Xw=["value"],qw=["value"],jw={class:"ra-plan-table"},Yw={class:"ra-plan-mono"},Kw={class:"ra-plan-mono"},Zw=jt({__name:"PlanTestMatrix",props:{tests:{},steps:{},activeStep:{}},emits:["select-step"],setup(t,{emit:e}){const n=t,i=e,r=ut(()=>{const o=n.steps.find(l=>l.id===n.activeStep);if(!o)return n.tests;const a=new Set(o.tests);return n.tests.filter(l=>a.has(l.id))}),s=ut(()=>n.tests.filter(o=>o.status==="written").length);return(o,a)=>(oe(),ue("div",Gw,[F("div",Ww,[F("span",$w,fe(s.value)+"/"+fe(t.tests.length)+" tests written"+fe(t.activeStep?` · filtered by ${t.activeStep}`:""),1),F("select",{class:"ra-field-input",style:{"max-width":"220px"},value:t.activeStep??"",onChange:a[0]||(a[0]=l=>i("select-step",l.target.value||void 0))},[a[1]||(a[1]=F("option",{value:""},"All steps",-1)),(oe(!0),ue(We,null,tt(t.steps,l=>(oe(),ue("option",{key:l.id,value:l.id},fe(l.id),9,qw))),128))],40,Xw)]),F("table",jw,[a[2]||(a[2]=F("thead",null,[F("tr",null,[F("th",null,"ID"),F("th",null,"Test"),F("th",null,"Verifies"),F("th",null,"Threshold"),F("th",null,"Status")])],-1)),F("tbody",null,[(oe(!0),ue(We,null,tt(r.value,l=>(oe(),ue("tr",{key:l.id},[F("td",null,[F("strong",null,fe(l.id),1)]),F("td",null,[F("code",Yw,fe(l.file)+"::"+fe(l.name),1)]),F("td",null,fe(l.verifies),1),F("td",null,[F("code",Kw,fe(l.threshold),1)]),F("td",null,[et(Ge(Et),{label:l.status,tone:l.status==="written"?"ok":"neutral"},null,8,["label","tone"])])]))),128))])])]))}}),Jw={key:0,class:"ra-deck-card"},Qw={key:1,class:"ra-deck-card"},eR={key:2,class:"ra-deck-card"},tR={key:3,class:"ra-ctrl-stack"},nR={class:"ra-deck-card"},iR={class:"ra-flex-row",style:{"justify-content":"space-between"}},rR={class:"ra-flex-row"},sR={class:"ra-plan-mono ra-text-dim"},oR={class:"ra-plan-chip-row"},aR=["href"],lR={class:"ra-deck-card"},cR={class:"ra-deck-card"},uR={class:"ra-deck-card"},fR={class:"ra-deck-card"},dR={class:"ra-plan-attr-list"},hR=jt({__name:"PlanView",props:{milestoneId:{},codeClasses:{}},emits:["open-uml"],setup(t,{emit:e}){const n=t,i=e,r=on(null),s=on("loading"),o=on(void 0),a=on(void 0);Ns(()=>n.milestoneId,async d=>{var p,g;s.value="loading",o.value=void 0,a.value=void 0;try{r.value=await KA(d),s.value=r.value?"ready":"none",o.value=(g=(p=r.value)==null?void 0:p.classes.find(x=>x.change==="new"))==null?void 0:g.name}catch{r.value=null,s.value="error"}},{immediate:!0});const l=ut(()=>{const d=new Map;for(const p of n.codeClasses)d.has(p.name)||d.set(p.name,p.id);return d}),c=ut(()=>new Set(l.value.keys())),u=ut(()=>{var d;return(d=r.value)==null?void 0:d.classes.find(p=>p.name===o.value)}),f=ut(()=>{var d,p;return((d=r.value)==null?void 0:d.status)==="done"?"ok":((p=r.value)==null?void 0:p.status)==="implementing"?"warn":"accent"});return(d,p)=>s.value==="loading"?(oe(),ue("div",Jw,"Loading plan data…")):s.value==="none"?(oe(),ue("div",Qw,"No plan data for this milestone (docs/deck_data/plans/).")):s.value==="error"||!r.value?(oe(),ue("div",eR,"Plan data failed to load.")):(oe(),ue("div",tR,[F("section",nR,[F("div",iR,[F("strong",null,fe(r.value.task_id)+" · "+fe(r.value.title),1),F("div",rR,[et(Ge(Et),{label:`v${r.value.version}`,tone:"neutral"},null,8,["label"]),et(Ge(Et),{label:r.value.status,tone:f.value},null,8,["label","tone"])])]),F("p",null,fe(r.value.summary),1),F("code",sR,fe(r.value.source_md),1),F("div",oR,[(oe(!0),ue(We,null,tt(r.value.research,g=>(oe(),ue("a",{key:g.id,class:"ra-plan-chip",href:g.url,target:"_blank",rel:"noopener"},"["+fe(g.id)+"] "+fe(g.label),9,aR))),128))])]),F("section",lR,[p[4]||(p[4]=F("strong",null,"Class diagram",-1)),p[5]||(p[5]=F("span",{class:"ra-text-dim"},"◇ composes · △ inherits/implements · ⇢ uses · click a box for its interface",-1)),et(bw,{classes:r.value.classes,relations:r.value.relations,selected:o.value,"in-code":c.value,onSelect:p[0]||(p[0]=g=>o.value=g)},null,8,["classes","relations","selected","in-code"])]),u.value?(oe(),On(aw,{key:0,cls:u.value,"code-class-id":l.value.get(u.value.name),onOpenUml:p[1]||(p[1]=g=>i("open-uml",g))},null,8,["cls","code-class-id"])):Jt("",!0),(oe(!0),ue(We,null,tt(r.value.sequences,g=>(oe(),ue("section",{key:g.id,class:"ra-deck-card"},[F("strong",null,"Sequence · "+fe(g.title),1),et(Uw,{sequence:g},null,8,["sequence"])]))),128)),F("section",cR,[p[6]||(p[6]=F("strong",null,"Implementation steps",-1)),et(Vw,{steps:r.value.steps,"active-step":a.value,done:r.value.status==="done",onSelectStep:p[2]||(p[2]=g=>a.value=g)},null,8,["steps","active-step","done"])]),F("section",uR,[p[7]||(p[7]=F("strong",null,"TDD test matrix",-1)),et(Zw,{tests:r.value.tests,steps:r.value.steps,"active-step":a.value,onSelectStep:p[3]||(p[3]=g=>a.value=g)},null,8,["tests","steps","active-step"])]),F("section",fR,[p[8]||(p[8]=F("strong",null,"Decisions",-1)),F("ul",dR,[(oe(!0),ue(We,null,tt(r.value.decisions,g=>(oe(),ue("li",{key:g.id},[F("strong",null,fe(g.id),1),zp(" — "+fe(g.text),1)]))),128))])])]))}}),pR={key:0,class:"ra-ctrl-stack"},mR={class:"ra-flex-row",style:{"justify-content":"space-between"}},gR=["value"],_R=["value"],vR={class:"ra-deck-hero"},xR={class:"ra-text-dim",style:{"margin-top":"6px"}},yR={class:"ra-deck-tabs"},SR={key:1,class:"ra-deck-grid"},MR={class:"ra-flex-row",style:{"justify-content":"space-between"}},ER={style:{"padding-left":"16px",display:"flex","flex-direction":"column",gap:"4px","font-size":"12px"}},bR=jt({__name:"PageMilestoneDetail",props:{milestones:{},selectedId:{},tab:{},classes:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=ut(()=>n.tab??"progress"),s=ut(()=>n.milestones.find(o=>o.id===n.selectedId)??n.milestones[0]);return(o,a)=>s.value?(oe(),ue("div",pR,[F("div",mR,[F("select",{class:"ra-field-input",style:{"max-width":"420px"},value:s.value.id,onChange:a[0]||(a[0]=l=>i("navigate",{page:"milestone",m:l.target.value,tab:r.value}))},[(oe(!0),ue(We,null,tt(t.milestones,l=>(oe(),ue("option",{key:l.id,value:l.id},"M"+fe(String(l.number).padStart(2,"0"))+": "+fe(l.title),9,_R))),128))],40,gR),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:a[1]||(a[1]=l=>i("navigate",{page:"milestones"}))},"All Milestones")]),F("section",vR,[F("div",null,[F("h2",null,"Milestone "+fe(String(s.value.number).padStart(2,"0"))+" — "+fe(s.value.title),1),F("p",xR,fe(s.value.focus),1)]),et(Ge(Et),{label:`${s.value.done_tasks}/${s.value.total_tasks} Tasks Done`,tone:s.value.status==="done"?"ok":s.value.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),F("div",yR,[F("button",{type:"button",class:Bt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="progress"}]),onClick:a[2]||(a[2]=l=>i("navigate",{page:"milestone",m:s.value.id,tab:"progress"}))},"Progress",2),F("button",{type:"button",class:Bt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="plan"}]),onClick:a[3]||(a[3]=l=>i("navigate",{page:"milestone",m:s.value.id,tab:"plan"}))},"Plan",2)]),r.value==="plan"?(oe(),On(hR,{key:0,"milestone-id":s.value.id,"code-classes":t.classes,onOpenUml:a[4]||(a[4]=l=>i("navigate",{page:"uml",cls:l}))},null,8,["milestone-id","code-classes"])):(oe(),ue("div",SR,[(oe(!0),ue(We,null,tt(s.value.tasks,l=>(oe(),ue("article",{key:l.id,class:"ra-deck-card"},[F("div",MR,[F("strong",null,fe(l.id)+": "+fe(l.title),1),et(Ge(Et),{label:`${l.done}/${l.total}`,tone:l.total>0&&l.done===l.total?"ok":"neutral"},null,8,["label","tone"])]),F("ul",ER,[(oe(!0),ue(We,null,tt(l.deliverables,(c,u)=>(oe(),ue("li",{key:u,style:ss({color:c.done?"var(--ra-success)":"var(--ra-text-muted)"})},fe(c.done?"[x]":"[ ]")+" "+fe(c.text),5))),128))])]))),128))]))])):Jt("",!0)}});var ng=typeof global=="object"&&global&&global.Object===Object&&global,TR=typeof self=="object"&&self&&self.Object===Object&&self,yi=ng||TR||Function("return this")(),Wi=yi.Symbol,ig=Object.prototype,AR=ig.hasOwnProperty,wR=ig.toString,Rs=Wi?Wi.toStringTag:void 0;function RR(t){var e=AR.call(t,Rs),n=t[Rs];try{t[Rs]=void 0;var i=!0}catch{}var r=wR.call(t);return i&&(e?t[Rs]=n:delete t[Rs]),r}var CR=Object.prototype,PR=CR.toString;function DR(t){return PR.call(t)}var LR="[object Null]",UR="[object Undefined]",dh=Wi?Wi.toStringTag:void 0;function ds(t){return t==null?t===void 0?UR:LR:dh&&dh in Object(t)?RR(t):DR(t)}function is(t){return t!=null&&typeof t=="object"}var IR="[object Symbol]";function Nu(t){return typeof t=="symbol"||is(t)&&ds(t)==IR}function OR(t,e){for(var n=-1,i=t==null?0:t.length,r=Array(i);++n<i;)r[n]=e(t[n],n,t);return r}var qn=Array.isArray,hh=Wi?Wi.prototype:void 0,ph=hh?hh.toString:void 0;function rg(t){if(typeof t=="string")return t;if(qn(t))return OR(t,rg)+"";if(Nu(t))return ph?ph.call(t):"";var e=t+"";return e=="0"&&1/t==-1/0?"-0":e}function Fu(t){var e=typeof t;return t!=null&&(e=="object"||e=="function")}function NR(t){return t}var FR="[object AsyncFunction]",BR="[object Function]",zR="[object GeneratorFunction]",kR="[object Proxy]";function sg(t){if(!Fu(t))return!1;var e=ds(t);return e==BR||e==zR||e==FR||e==kR}var Wl=yi["__core-js_shared__"],mh=(function(){var t=/[^.]+$/.exec(Wl&&Wl.keys&&Wl.keys.IE_PROTO||"");return t?"Symbol(src)_1."+t:""})();function HR(t){return!!mh&&mh in t}var VR=Function.prototype,GR=VR.toString;function Er(t){if(t!=null){try{return GR.call(t)}catch{}try{return t+""}catch{}}return""}var WR=/[\\^$.*+?()[\]{}|]/g,$R=/^\[object .+?Constructor\]$/,XR=Function.prototype,qR=Object.prototype,jR=XR.toString,YR=qR.hasOwnProperty,KR=RegExp("^"+jR.call(YR).replace(WR,"\\$&").replace(/hasOwnProperty|(function).*?(?=\\\()| for .+?(?=\\\])/g,"$1.*?")+"$");function ZR(t){if(!Fu(t)||HR(t))return!1;var e=sg(t)?KR:$R;return e.test(Er(t))}function JR(t,e){return t==null?void 0:t[e]}function hs(t,e){var n=JR(t,e);return ZR(n)?n:void 0}var Zc=hs(yi,"WeakMap");function QR(){}function e1(t,e,n,i){for(var r=t.length,s=n+-1;++s<r;)if(e(t[s],s,t))return s;return-1}function t1(t){return t!==t}function n1(t,e,n){for(var i=n-1,r=t.length;++i<r;)if(t[i]===e)return i;return-1}function i1(t,e,n){return e===e?n1(t,e,n):e1(t,t1,n)}function r1(t,e){var n=t==null?0:t.length;return!!n&&i1(t,e,0)>-1}var s1=9007199254740991,o1=/^(?:0|[1-9]\d*)$/;function og(t,e){var n=typeof t;return e=e??s1,!!e&&(n=="number"||n!="symbol"&&o1.test(t))&&t>-1&&t%1==0&&t<e}function ag(t,e){return t===e||t!==t&&e!==e}var a1=9007199254740991;function Bu(t){return typeof t=="number"&&t>-1&&t%1==0&&t<=a1}function lg(t){return t!=null&&Bu(t.length)&&!sg(t)}var l1=Object.prototype;function c1(t){var e=t&&t.constructor,n=typeof e=="function"&&e.prototype||l1;return t===n}function u1(t,e){for(var n=-1,i=Array(t);++n<t;)i[n]=e(n);return i}var f1="[object Arguments]";function gh(t){return is(t)&&ds(t)==f1}var cg=Object.prototype,d1=cg.hasOwnProperty,h1=cg.propertyIsEnumerable,ug=gh((function(){return arguments})())?gh:function(t){return is(t)&&d1.call(t,"callee")&&!h1.call(t,"callee")};function p1(){return!1}var fg=typeof ui=="object"&&ui&&!ui.nodeType&&ui,_h=fg&&typeof fi=="object"&&fi&&!fi.nodeType&&fi,m1=_h&&_h.exports===fg,vh=m1?yi.Buffer:void 0,g1=vh?vh.isBuffer:void 0,Jc=g1||p1,_1="[object Arguments]",v1="[object Array]",x1="[object Boolean]",y1="[object Date]",S1="[object Error]",M1="[object Function]",E1="[object Map]",b1="[object Number]",T1="[object Object]",A1="[object RegExp]",w1="[object Set]",R1="[object String]",C1="[object WeakMap]",P1="[object ArrayBuffer]",D1="[object DataView]",L1="[object Float32Array]",U1="[object Float64Array]",I1="[object Int8Array]",O1="[object Int16Array]",N1="[object Int32Array]",F1="[object Uint8Array]",B1="[object Uint8ClampedArray]",z1="[object Uint16Array]",k1="[object Uint32Array]",St={};St[L1]=St[U1]=St[I1]=St[O1]=St[N1]=St[F1]=St[B1]=St[z1]=St[k1]=!0;St[_1]=St[v1]=St[P1]=St[x1]=St[D1]=St[y1]=St[S1]=St[M1]=St[E1]=St[b1]=St[T1]=St[A1]=St[w1]=St[R1]=St[C1]=!1;function H1(t){return is(t)&&Bu(t.length)&&!!St[ds(t)]}function V1(t){return function(e){return t(e)}}var dg=typeof ui=="object"&&ui&&!ui.nodeType&&ui,Vs=dg&&typeof fi=="object"&&fi&&!fi.nodeType&&fi,G1=Vs&&Vs.exports===dg,$l=G1&&ng.process,xh=(function(){try{var t=Vs&&Vs.require&&Vs.require("util").types;return t||$l&&$l.binding&&$l.binding("util")}catch{}})(),yh=xh&&xh.isTypedArray,hg=yh?V1(yh):H1,W1=Object.prototype,$1=W1.hasOwnProperty;function X1(t,e){var n=qn(t),i=!n&&ug(t),r=!n&&!i&&Jc(t),s=!n&&!i&&!r&&hg(t),o=n||i||r||s,a=o?u1(t.length,String):[],l=a.length;for(var c in t)$1.call(t,c)&&!(o&&(c=="length"||r&&(c=="offset"||c=="parent")||s&&(c=="buffer"||c=="byteLength"||c=="byteOffset")||og(c,l)))&&a.push(c);return a}function q1(t,e){return function(n){return t(e(n))}}var j1=q1(Object.keys,Object),Y1=Object.prototype,K1=Y1.hasOwnProperty;function Z1(t){if(!c1(t))return j1(t);var e=[];for(var n in Object(t))K1.call(t,n)&&n!="constructor"&&e.push(n);return e}function zu(t){return lg(t)?X1(t):Z1(t)}var J1=/\.|\[(?:[^[\]]*|(["'])(?:(?!\1)[^\\]|\\.)*?\1)\]/,Q1=/^\w*$/;function ku(t,e){if(qn(t))return!1;var n=typeof t;return n=="number"||n=="symbol"||n=="boolean"||t==null||Nu(t)?!0:Q1.test(t)||!J1.test(t)||e!=null&&t in Object(e)}var Js=hs(Object,"create");function eC(){this.__data__=Js?Js(null):{},this.size=0}function tC(t){var e=this.has(t)&&delete this.__data__[t];return this.size-=e?1:0,e}var nC="__lodash_hash_undefined__",iC=Object.prototype,rC=iC.hasOwnProperty;function sC(t){var e=this.__data__;if(Js){var n=e[t];return n===nC?void 0:n}return rC.call(e,t)?e[t]:void 0}var oC=Object.prototype,aC=oC.hasOwnProperty;function lC(t){var e=this.__data__;return Js?e[t]!==void 0:aC.call(e,t)}var cC="__lodash_hash_undefined__";function uC(t,e){var n=this.__data__;return this.size+=this.has(t)?0:1,n[t]=Js&&e===void 0?cC:e,this}function Sr(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Sr.prototype.clear=eC;Sr.prototype.delete=tC;Sr.prototype.get=sC;Sr.prototype.has=lC;Sr.prototype.set=uC;function fC(){this.__data__=[],this.size=0}function ka(t,e){for(var n=t.length;n--;)if(ag(t[n][0],e))return n;return-1}var dC=Array.prototype,hC=dC.splice;function pC(t){var e=this.__data__,n=ka(e,t);if(n<0)return!1;var i=e.length-1;return n==i?e.pop():hC.call(e,n,1),--this.size,!0}function mC(t){var e=this.__data__,n=ka(e,t);return n<0?void 0:e[n][1]}function gC(t){return ka(this.__data__,t)>-1}function _C(t,e){var n=this.__data__,i=ka(n,t);return i<0?(++this.size,n.push([t,e])):n[i][1]=e,this}function Si(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Si.prototype.clear=fC;Si.prototype.delete=pC;Si.prototype.get=mC;Si.prototype.has=gC;Si.prototype.set=_C;var Qs=hs(yi,"Map");function vC(){this.size=0,this.__data__={hash:new Sr,map:new(Qs||Si),string:new Sr}}function xC(t){var e=typeof t;return e=="string"||e=="number"||e=="symbol"||e=="boolean"?t!=="__proto__":t===null}function Ha(t,e){var n=t.__data__;return xC(e)?n[typeof e=="string"?"string":"hash"]:n.map}function yC(t){var e=Ha(this,t).delete(t);return this.size-=e?1:0,e}function SC(t){return Ha(this,t).get(t)}function MC(t){return Ha(this,t).has(t)}function EC(t,e){var n=Ha(this,t),i=n.size;return n.set(t,e),this.size+=n.size==i?0:1,this}function Mi(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Mi.prototype.clear=vC;Mi.prototype.delete=yC;Mi.prototype.get=SC;Mi.prototype.has=MC;Mi.prototype.set=EC;var bC="Expected a function";function Hu(t,e){if(typeof t!="function"||e!=null&&typeof e!="function")throw new TypeError(bC);var n=function(){var i=arguments,r=e?e.apply(this,i):i[0],s=n.cache;if(s.has(r))return s.get(r);var o=t.apply(this,i);return n.cache=s.set(r,o)||s,o};return n.cache=new(Hu.Cache||Mi),n}Hu.Cache=Mi;var TC=500;function AC(t){var e=Hu(t,function(i){return n.size===TC&&n.clear(),i}),n=e.cache;return e}var wC=/[^.[\]]+|\[(?:(-?\d+(?:\.\d+)?)|(["'])((?:(?!\2)[^\\]|\\.)*?)\2)\]|(?=(?:\.|\[\])(?:\.|\[\]|$))/g,RC=/\\(\\)?/g,CC=AC(function(t){var e=[];return t.charCodeAt(0)===46&&e.push(""),t.replace(wC,function(n,i,r,s){e.push(r?s.replace(RC,"$1"):i||n)}),e});function PC(t){return t==null?"":rg(t)}function pg(t,e){return qn(t)?t:ku(t,e)?[t]:CC(PC(t))}function Va(t){if(typeof t=="string"||Nu(t))return t;var e=t+"";return e=="0"&&1/t==-1/0?"-0":e}function mg(t,e){e=pg(e,t);for(var n=0,i=e.length;t!=null&&n<i;)t=t[Va(e[n++])];return n&&n==i?t:void 0}function DC(t,e,n){var i=t==null?void 0:mg(t,e);return i===void 0?n:i}function LC(t,e){for(var n=-1,i=e.length,r=t.length;++n<i;)t[r+n]=e[n];return t}function UC(){this.__data__=new Si,this.size=0}function IC(t){var e=this.__data__,n=e.delete(t);return this.size=e.size,n}function OC(t){return this.__data__.get(t)}function NC(t){return this.__data__.has(t)}var FC=200;function BC(t,e){var n=this.__data__;if(n instanceof Si){var i=n.__data__;if(!Qs||i.length<FC-1)return i.push([t,e]),this.size=++n.size,this;n=this.__data__=new Mi(i)}return n.set(t,e),this.size=n.size,this}function pi(t){var e=this.__data__=new Si(t);this.size=e.size}pi.prototype.clear=UC;pi.prototype.delete=IC;pi.prototype.get=OC;pi.prototype.has=NC;pi.prototype.set=BC;function gg(t,e){for(var n=-1,i=t==null?0:t.length,r=0,s=[];++n<i;){var o=t[n];e(o,n,t)&&(s[r++]=o)}return s}function zC(){return[]}var kC=Object.prototype,HC=kC.propertyIsEnumerable,Sh=Object.getOwnPropertySymbols,VC=Sh?function(t){return t==null?[]:(t=Object(t),gg(Sh(t),function(e){return HC.call(t,e)}))}:zC;function GC(t,e,n){var i=e(t);return qn(t)?i:LC(i,n(t))}function Mh(t){return GC(t,zu,VC)}var Qc=hs(yi,"DataView"),eu=hs(yi,"Promise"),jr=hs(yi,"Set"),Eh="[object Map]",WC="[object Object]",bh="[object Promise]",Th="[object Set]",Ah="[object WeakMap]",wh="[object DataView]",$C=Er(Qc),XC=Er(Qs),qC=Er(eu),jC=Er(jr),YC=Er(Zc),Ui=ds;(Qc&&Ui(new Qc(new ArrayBuffer(1)))!=wh||Qs&&Ui(new Qs)!=Eh||eu&&Ui(eu.resolve())!=bh||jr&&Ui(new jr)!=Th||Zc&&Ui(new Zc)!=Ah)&&(Ui=function(t){var e=ds(t),n=e==WC?t.constructor:void 0,i=n?Er(n):"";if(i)switch(i){case $C:return wh;case XC:return Eh;case qC:return bh;case jC:return Th;case YC:return Ah}return e});var Rh=yi.Uint8Array,KC="__lodash_hash_undefined__";function ZC(t){return this.__data__.set(t,KC),this}function JC(t){return this.__data__.has(t)}function eo(t){var e=-1,n=t==null?0:t.length;for(this.__data__=new Mi;++e<n;)this.add(t[e])}eo.prototype.add=eo.prototype.push=ZC;eo.prototype.has=JC;function QC(t,e){for(var n=-1,i=t==null?0:t.length;++n<i;)if(e(t[n],n,t))return!0;return!1}function _g(t,e){return t.has(e)}var eP=1,tP=2;function vg(t,e,n,i,r,s){var o=n&eP,a=t.length,l=e.length;if(a!=l&&!(o&&l>a))return!1;var c=s.get(t),u=s.get(e);if(c&&u)return c==e&&u==t;var f=-1,d=!0,p=n&tP?new eo:void 0;for(s.set(t,e),s.set(e,t);++f<a;){var g=t[f],x=e[f];if(i)var m=o?i(x,g,f,e,t,s):i(g,x,f,t,e,s);if(m!==void 0){if(m)continue;d=!1;break}if(p){if(!QC(e,function(h,S){if(!_g(p,S)&&(g===h||r(g,h,n,i,s)))return p.push(S)})){d=!1;break}}else if(!(g===x||r(g,x,n,i,s))){d=!1;break}}return s.delete(t),s.delete(e),d}function nP(t){var e=-1,n=Array(t.size);return t.forEach(function(i,r){n[++e]=[r,i]}),n}function Vu(t){var e=-1,n=Array(t.size);return t.forEach(function(i){n[++e]=i}),n}var iP=1,rP=2,sP="[object Boolean]",oP="[object Date]",aP="[object Error]",lP="[object Map]",cP="[object Number]",uP="[object RegExp]",fP="[object Set]",dP="[object String]",hP="[object Symbol]",pP="[object ArrayBuffer]",mP="[object DataView]",Ch=Wi?Wi.prototype:void 0,Xl=Ch?Ch.valueOf:void 0;function gP(t,e,n,i,r,s,o){switch(n){case mP:if(t.byteLength!=e.byteLength||t.byteOffset!=e.byteOffset)return!1;t=t.buffer,e=e.buffer;case pP:return!(t.byteLength!=e.byteLength||!s(new Rh(t),new Rh(e)));case sP:case oP:case cP:return ag(+t,+e);case aP:return t.name==e.name&&t.message==e.message;case uP:case dP:return t==e+"";case lP:var a=nP;case fP:var l=i&iP;if(a||(a=Vu),t.size!=e.size&&!l)return!1;var c=o.get(t);if(c)return c==e;i|=rP,o.set(t,e);var u=vg(a(t),a(e),i,r,s,o);return o.delete(t),u;case hP:if(Xl)return Xl.call(t)==Xl.call(e)}return!1}var _P=1,vP=Object.prototype,xP=vP.hasOwnProperty;function yP(t,e,n,i,r,s){var o=n&_P,a=Mh(t),l=a.length,c=Mh(e),u=c.length;if(l!=u&&!o)return!1;for(var f=l;f--;){var d=a[f];if(!(o?d in e:xP.call(e,d)))return!1}var p=s.get(t),g=s.get(e);if(p&&g)return p==e&&g==t;var x=!0;s.set(t,e),s.set(e,t);for(var m=o;++f<l;){d=a[f];var h=t[d],S=e[d];if(i)var y=o?i(S,h,d,e,t,s):i(h,S,d,t,e,s);if(!(y===void 0?h===S||r(h,S,n,i,s):y)){x=!1;break}m||(m=d=="constructor")}if(x&&!m){var _=t.constructor,O=e.constructor;_!=O&&"constructor"in t&&"constructor"in e&&!(typeof _=="function"&&_ instanceof _&&typeof O=="function"&&O instanceof O)&&(x=!1)}return s.delete(t),s.delete(e),x}var SP=1,Ph="[object Arguments]",Dh="[object Array]",$o="[object Object]",MP=Object.prototype,Lh=MP.hasOwnProperty;function EP(t,e,n,i,r,s){var o=qn(t),a=qn(e),l=o?Dh:Ui(t),c=a?Dh:Ui(e);l=l==Ph?$o:l,c=c==Ph?$o:c;var u=l==$o,f=c==$o,d=l==c;if(d&&Jc(t)){if(!Jc(e))return!1;o=!0,u=!1}if(d&&!u)return s||(s=new pi),o||hg(t)?vg(t,e,n,i,r,s):gP(t,e,l,n,i,r,s);if(!(n&SP)){var p=u&&Lh.call(t,"__wrapped__"),g=f&&Lh.call(e,"__wrapped__");if(p||g){var x=p?t.value():t,m=g?e.value():e;return s||(s=new pi),r(x,m,n,i,s)}}return d?(s||(s=new pi),yP(t,e,n,i,r,s)):!1}function Gu(t,e,n,i,r){return t===e?!0:t==null||e==null||!is(t)&&!is(e)?t!==t&&e!==e:EP(t,e,n,i,Gu,r)}var bP=1,TP=2;function AP(t,e,n,i){var r=n.length,s=r;if(t==null)return!s;for(t=Object(t);r--;){var o=n[r];if(o[2]?o[1]!==t[o[0]]:!(o[0]in t))return!1}for(;++r<s;){o=n[r];var a=o[0],l=t[a],c=o[1];if(o[2]){if(l===void 0&&!(a in t))return!1}else{var u=new pi,f;if(!(f===void 0?Gu(c,l,bP|TP,i,u):f))return!1}}return!0}function xg(t){return t===t&&!Fu(t)}function wP(t){for(var e=zu(t),n=e.length;n--;){var i=e[n],r=t[i];e[n]=[i,r,xg(r)]}return e}function yg(t,e){return function(n){return n==null?!1:n[t]===e&&(e!==void 0||t in Object(n))}}function RP(t){var e=wP(t);return e.length==1&&e[0][2]?yg(e[0][0],e[0][1]):function(n){return n===t||AP(n,t,e)}}function CP(t,e){return t!=null&&e in Object(t)}function PP(t,e,n){e=pg(e,t);for(var i=-1,r=e.length,s=!1;++i<r;){var o=Va(e[i]);if(!(s=t!=null&&n(t,o)))break;t=t[o]}return s||++i!=r?s:(r=t==null?0:t.length,!!r&&Bu(r)&&og(o,r)&&(qn(t)||ug(t)))}function DP(t,e){return t!=null&&PP(t,e,CP)}var LP=1,UP=2;function IP(t,e){return ku(t)&&xg(e)?yg(Va(t),e):function(n){var i=DC(n,t);return i===void 0&&i===e?DP(n,t):Gu(e,i,LP|UP)}}function OP(t){return function(e){return e==null?void 0:e[t]}}function NP(t){return function(e){return mg(e,t)}}function FP(t){return ku(t)?OP(Va(t)):NP(t)}function BP(t){return typeof t=="function"?t:t==null?NR:typeof t=="object"?qn(t)?IP(t[0],t[1]):RP(t):FP(t)}function zP(t){return function(e,n,i){for(var r=-1,s=Object(e),o=i(e),a=o.length;a--;){var l=o[++r];if(n(s[l],l,s)===!1)break}return e}}var kP=zP();function HP(t,e){return t&&kP(t,e,zu)}function VP(t,e){return function(n,i){if(n==null)return n;if(!lg(n))return t(n,i);for(var r=n.length,s=-1,o=Object(n);++s<r&&i(o[s],s,o)!==!1;);return n}}var GP=VP(HP);function WP(t,e){var n=[];return GP(t,function(i,r,s){e(i,r,s)&&n.push(i)}),n}function $P(t,e){var n=qn(t)?gg:WP;return n(t,BP(e))}var XP=1/0,qP=jr&&1/Vu(new jr([,-0]))[1]==XP?function(t){return new jr(t)}:QR,jP=200;function YP(t,e,n){var i=-1,r=r1,s=t.length,o=!0,a=[],l=a;if(s>=jP){var c=qP(t);if(c)return Vu(c);o=!1,r=_g,l=new eo}else l=a;e:for(;++i<s;){var u=t[i],f=u;if(u=u!==0?u:0,o&&f===f){for(var d=l.length;d--;)if(l[d]===f)continue e;a.push(u)}else r(l,f,n)||(l!==a&&l.push(f),a.push(u))}return a}function Uh(t){return t&&t.length?YP(t):[]}const KP={class:"ra-ctrl-stack"},ZP={class:"ra-deck-hero"},JP={class:"ra-flex-row"},QP={class:"ra-deck-grid"},eD=["onClick"],tD={class:"ra-flex-row",style:{"justify-content":"space-between"}},nD={class:"ra-mono"},iD={class:"ra-text-dim"},rD={class:"ra-deck-progress"},sD=jt({__name:"PageMilestones",props:{milestones:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=on("all"),s=ut(()=>r.value==="all"?n.milestones:$P(n.milestones,{status:r.value}));return(o,a)=>(oe(),ue("div",KP,[F("div",ZP,[F("div",null,[F("h2",null,"Milestone Overview (All "+fe(t.milestones.length)+")",1),a[4]||(a[4]=F("p",{class:"ra-text-dim"},"Vertical-slice progression across Phases 1–5.",-1))]),F("div",JP,[F("button",{type:"button",class:Bt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="all"}]),onClick:a[0]||(a[0]=l=>r.value="all")},"All",2),F("button",{type:"button",class:Bt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="done"}]),onClick:a[1]||(a[1]=l=>r.value="done")},"Done",2),F("button",{type:"button",class:Bt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="in_progress"}]),onClick:a[2]||(a[2]=l=>r.value="in_progress")},"Partial / Review",2),F("button",{type:"button",class:Bt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="pending"}]),onClick:a[3]||(a[3]=l=>r.value="pending")},"Pending",2)])]),F("div",QP,[(oe(!0),ue(We,null,tt(s.value,l=>(oe(),ue("article",{key:l.id,class:"ra-deck-card is-clickable",onClick:c=>i("navigate",{page:"milestone",m:l.id})},[F("div",tD,[F("span",nD,"M"+fe(String(l.number).padStart(2,"0"))+" · "+fe(l.phase_id),1),et(Ge(Et),{label:l.status,tone:l.status==="done"?"ok":l.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),F("h4",null,fe(l.title),1),F("p",iD,fe(l.focus),1),F("div",rD,[F("div",{class:"ra-deck-progress__bar",style:ss({width:`${l.total_tasks?l.done_tasks/l.total_tasks*100:0}%`})},null,4)])],8,eD))),128))])]))}}),oD={class:"ra-uml-split"},aD={class:"ra-uml-sidebar"},lD=["onClick"],cD={class:"ra-mono"},uD={class:"ra-text-dim"},fD={key:0,class:"ra-uml-canvas-wrap"},dD={class:"ra-flex-row",style:{"justify-content":"space-between"}},hD={class:"ra-mono"},pD={class:"ra-text-dim"},mD={class:"ra-flex-row"},gD={class:"ra-uml-svg",viewBox:"0 0 840 340"},_D=["onClick"],vD=["y1"],xD=["y"],yD=["y"],SD=["onClick"],MD=["y"],ED=["y"],bD=["onClick"],TD=["y2"],AD=["y"],wD=["y"],RD=jt({__name:"PageModuleFlow",props:{modules:{},classes:{},selectedMod:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=ut(()=>n.modules.find(o=>o.module===n.selectedMod)??n.modules[0]??null),s=ut(()=>r.value?n.classes.filter(o=>r.value.class_ids.includes(o.id)):[]);return(o,a)=>(oe(),ue("div",oD,[F("aside",aD,[F("strong",null,"Modules ("+fe(t.modules.length)+")",1),(oe(!0),ue(We,null,tt(t.modules,l=>{var c;return oe(),ue("div",{key:l.module,class:Bt(["ra-uml-list-item",{"is-selected":((c=r.value)==null?void 0:c.module)===l.module}]),onClick:u=>i("navigate",{page:"module",mod:l.module})},[F("strong",cD,fe(l.module),1),F("span",uD,fe(l.layer)+" · "+fe(l.class_ids.length)+" classes",1)],10,lD)}),128))]),r.value?(oe(),ue("section",fD,[F("div",dD,[F("div",null,[F("h3",hD,fe(r.value.module),1),F("span",pD,fe(r.value.layer),1)]),F("div",mD,[et(Ge(Et),{label:`${r.value.inputs.length} Inputs`,tone:"accent"},null,8,["label"]),et(Ge(Et),{label:`${r.value.class_ids.length} Classes`,tone:"ok"},null,8,["label"]),et(Ge(Et),{label:`${r.value.outputs.length} Outputs`,tone:"neutral"},null,8,["label"])])]),(oe(),ue("svg",gD,[a[0]||(a[0]=F("text",{x:"24",y:"24",fill:"#38bdf8","font-size":"11","font-weight":"700"},"INPUTS / DEPENDENCIES",-1)),a[1]||(a[1]=F("text",{x:"340",y:"24",fill:"#2dce89","font-size":"11","font-weight":"700"},"INTERNAL CLASSES",-1)),a[2]||(a[2]=F("text",{x:"650",y:"24",fill:"#fb6340","font-size":"11","font-weight":"700"},"CONSUMERS / OUTPUTS",-1)),(oe(!0),ue(We,null,tt(r.value.inputs.slice(0,8),(l,c)=>(oe(),ue("g",{key:l,style:{cursor:"pointer"},onClick:u=>i("navigate",{page:"module",mod:l})},[F("line",{x1:210,y1:56+c*34,x2:"310",y2:"165",stroke:"#38bdf8","stroke-width":"1.4",opacity:"0.65"},null,8,vD),F("rect",{x:"20",y:40+c*34,width:"190",height:"28",rx:"6",fill:"#12151d",stroke:"#262c3b"},null,8,xD),F("text",{x:"30",y:58+c*34,fill:"#e2e8f0","font-size":"10","font-family":"monospace"},fe(l),9,yD)],8,_D))),128)),(oe(!0),ue(We,null,tt(s.value.slice(0,8),(l,c)=>(oe(),ue("g",{key:l.id,style:{cursor:"pointer"},onClick:u=>i("navigate",{page:"uml",cls:l.id})},[F("rect",{x:"310",y:40+c*34,width:"210",height:"28",rx:"6",fill:"#1f2533",stroke:"#2dce89"},null,8,MD),F("text",{x:"320",y:58+c*34,fill:"#ffffff","font-size":"11","font-weight":"700"},fe(l.name),9,ED)],8,SD))),128)),(oe(!0),ue(We,null,tt(r.value.outputs.slice(0,8),(l,c)=>(oe(),ue("g",{key:l,style:{cursor:"pointer"},onClick:u=>i("navigate",{page:"module",mod:l})},[F("line",{x1:"520",y1:"165",x2:630,y2:56+c*34,stroke:"#fb6340","stroke-width":"1.4",opacity:"0.65"},null,8,TD),F("rect",{x:"630",y:40+c*34,width:"190",height:"28",rx:"6",fill:"#12151d",stroke:"#262c3b"},null,8,AD),F("text",{x:"640",y:58+c*34,fill:"#e2e8f0","font-size":"10","font-family":"monospace"},fe(l),9,wD)],8,bD))),128))]))])):Jt("",!0)]))}}),CD={key:0,class:"ra-ctrl-stack"},PD={class:"ra-flex-row",style:{"justify-content":"space-between"}},DD=["value"],LD=["value"],UD={class:"ra-deck-hero"},ID={style:{"margin-top":"8px","line-height":"1.55"}},OD={class:"ra-deck-grid"},ND=["onClick"],FD={class:"ra-flex-row",style:{"justify-content":"space-between"}},BD={class:"ra-text-dim"},zD={class:"ra-mono ra-text-dim"},kD=jt({__name:"PagePhaseDetail",props:{phases:{},milestones:{},selectedPhaseId:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=ut(()=>n.phases.find(a=>a.id===n.selectedPhaseId)??n.phases[0]),s=ut(()=>r.value?n.milestones.filter(a=>a.phase_id===r.value.id):[]),o={1:"Establishes reliable local workstation startup, automated persistence of user audio preferences, and instant feedback controls between the desktop UI and the audio engine.",2:"Delivers real hardware microphone/headphone selection, ultra-low-latency browser monitoring, signal safety wiring, and side-by-side Raw vs. Processed A/B auditioning.",3:"Brings studio vocal clarity: automatic speaker echo cancellation (AEC), responsive noise gating against room hum, whisper boosting compression, and brickwall clip prevention.",4:"Adds surgical tone sculpting with live 80-bar voice spectrum metering and neural/dual-mic noise separation for loud mechanical keyboards or construction ambiance.",5:"Unlocks custom graph reordering, safe sandbox scripting, AI agent control over MCP, virtual cable auto-setup, and standalone desktop packaging."};return(a,l)=>r.value?(oe(),ue("div",CD,[F("div",PD,[F("select",{class:"ra-field-input",style:{"max-width":"340px"},value:r.value.id,onChange:l[0]||(l[0]=c=>i("navigate",{page:"phase",p:c.target.value}))},[(oe(!0),ue(We,null,tt(t.phases,c=>(oe(),ue("option",{key:c.id,value:c.id},"Phase "+fe(c.number)+": "+fe(c.title),9,LD))),128))],40,DD),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:l[1]||(l[1]=c=>i("navigate",{page:"main"}))},"Back to Main Hub")]),F("section",UD,[F("div",null,[F("h2",null,"Phase "+fe(r.value.number)+": "+fe(r.value.title),1),F("p",ID,fe(o[r.value.number]??r.value.goal),1)]),et(Ge(Et),{label:`${r.value.done_count}/${r.value.total_count} Milestones Complete`,tone:"accent"},null,8,["label"])]),F("section",OD,[(oe(!0),ue(We,null,tt(s.value,c=>(oe(),ue("article",{key:c.id,class:"ra-deck-card is-clickable",onClick:u=>i("navigate",{page:"milestone",m:c.id})},[F("div",FD,[F("strong",null,"Milestone "+fe(String(c.number).padStart(2,"0")),1),et(Ge(Et),{label:c.status,tone:c.status==="done"?"ok":c.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),F("h4",null,fe(c.title),1),F("p",BD,fe(c.focus),1),F("span",zD,"Tasks: "+fe(c.done_tasks)+" / "+fe(c.total_tasks),1)],8,ND))),128))])])):Jt("",!0)}}),HD=["viewBox"],VD=["x1","y1","x2","y2"],GD=["x","y"],WD=["x","y","stroke"],$D=["x","y","fill"],XD=["x","y"],qD=jt({__name:"CfgFlowchartSvg",props:{cfg:{}},setup(t){const e=t,n={entry:"#5e72e4",try:"#38bdf8",branch:"#fbbf24",loop:"#11cdef",except:"#fb6340",finally:"#a78bfa",return:"#2dce89",raise:"#f5365c",exit:"#546074",stmt:"#404b64"},i=ut(()=>{const o=new Map,a=new Map;for(const[f,d]of e.cfg.edges)a.set(f,[...a.get(f)??[],d]);o.set(0,0);const l=[0];for(;l.length>0;){const f=l.shift(),d=o.get(f)??0;for(const p of a.get(f)??[])!o.has(p)&&(o.get(p)??0)<d+1&&(o.set(p,d+1),l.push(p))}const c=new Map;for(const f of e.cfg.nodes){const d=o.get(f[0])??0;c.set(d,[...c.get(d)??[],f])}const u=new Map;for(const[f,d]of c.entries())d.forEach(([p,g,x],m)=>{u.set(p,{x:40+m*240,y:24+f*68,kind:g,label:x})});return u}),r=ut(()=>{let o=260;for(const a of i.value.values())o=Math.max(o,a.y+80);return o}),s=ut(()=>{let o=680;for(const a of i.value.values())o=Math.max(o,a.x+240);return o});return(o,a)=>(oe(),ue("svg",{class:"ra-cfg-svg",viewBox:`0 0 ${s.value} ${r.value}`},[a[0]||(a[0]=F("defs",null,[F("marker",{id:"ra-cfg-arrow",markerWidth:"8",markerHeight:"6",refX:"7",refY:"3",orient:"auto"},[F("polygon",{points:"0 0, 8 3, 0 6",fill:"#7789f2"})])],-1)),(oe(!0),ue(We,null,tt(t.cfg.edges,(l,c)=>(oe(),ue("g",{key:c},[i.value.get(l[0])&&i.value.get(l[1])?(oe(),ue("line",{key:0,x1:i.value.get(l[0]).x+100,y1:i.value.get(l[0]).y+34,x2:i.value.get(l[1]).x+100,y2:i.value.get(l[1]).y,stroke:"#7789f2","stroke-width":"1.6","marker-end":"url(#ra-cfg-arrow)"},null,8,VD)):Jt("",!0),i.value.get(l[0])&&i.value.get(l[1])?(oe(),ue("text",{key:1,x:(i.value.get(l[0]).x+i.value.get(l[1]).x)/2+106,y:(i.value.get(l[0]).y+34+i.value.get(l[1]).y)/2,fill:"#8a96a8","font-size":"10"},fe(l[2]),9,GD)):Jt("",!0)]))),128)),(oe(!0),ue(We,null,tt(Array.from(i.value.entries()),([l,c])=>(oe(),ue("g",{key:l},[F("rect",{x:c.x,y:c.y,width:"200",height:"34",rx:"6",fill:"#161a23",stroke:n[c.kind]??"#404b64","stroke-width":"1.6"},null,8,WD),F("text",{x:c.x+8,y:c.y+13,fill:n[c.kind]??"#e2e8f0","font-size":"9","font-weight":"700"},fe(c.kind.toUpperCase()),9,$D),F("text",{x:c.x+8,y:c.y+26,fill:"#e2e8f0","font-size":"10","font-family":"monospace"},fe(c.label.slice(0,27)),9,XD)]))),128))],8,HD))}}),jD={class:"ra-uml-split"},YD={class:"ra-uml-sidebar"},KD={value:"all"},ZD=["value"],JD=["onClick"],QD={class:"ra-text-dim ra-mono"},eL={key:0,class:"ra-uml-canvas-wrap"},tL={class:"ra-flex-row",style:{"justify-content":"space-between","flex-wrap":"wrap"}},nL={class:"ra-text-dim ra-mono"},iL={class:"ra-flex-row"},rL={class:"ra-uml-svg",viewBox:"0 0 800 420"},sL=["x1","y1","x2","y2","stroke","stroke-dasharray"],oL=["onClick"],aL=["x","y","fill","stroke"],lL=["x","y"],cL=["x","y"],uL={class:"ra-flex-row",style:{"flex-wrap":"wrap","margin-top":"8px"}},fL=["onClick"],dL={key:0,class:"ra-text-dim"},hL=jt({__name:"PageUmlGraph",props:{classes:{},edges:{},selectedClassId:{},selectedFnName:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=on(""),s=on("all"),o=on(null),a=on(!1),l=ut(()=>Uh(n.classes.map(x=>x.module)).sort()),c=ut(()=>{const x=r.value.trim().toLowerCase();return n.classes.filter(m=>s.value!=="all"&&m.module!==s.value?!1:x?m.name.toLowerCase().includes(x)||m.module.toLowerCase().includes(x):!0)}),u=ut(()=>n.classes.find(x=>x.id===n.selectedClassId)??c.value[0]??null),f=ut(()=>{var m,h,S;return n.selectedFnName&&((m=o.value)!=null&&m.methods[n.selectedFnName])?n.selectedFnName:((S=(h=u.value)==null?void 0:h.methods[0])==null?void 0:S.name)??""}),d=ut(()=>{if(!u.value)return[];const x=u.value.id;return n.edges.filter(m=>m.srcId===x||m.dstId===x).slice(0,14)}),p=ut(()=>{if(!u.value)return{nodes:[],links:[]};const x=u.value,m=Uh(d.value.map(_=>_.srcId===x.id?_.dstId:_.srcId)).map(_=>n.classes.find(O=>O.id===_)).filter(_=>!!_),h=[{cls:x,x:310,y:185,center:!0}];m.forEach((_,O)=>{const R=O/Math.max(1,m.length)*Math.PI*2;h.push({cls:_,x:310+Math.cos(R)*240,y:185+Math.sin(R)*145,center:!1})});const S=new Map(h.map(_=>[_.cls.id,_])),y=d.value.map(_=>{const O=S.get(_.srcId),R=S.get(_.dstId);return!O||!R?null:{x1:O.x+85,y1:O.y+22,x2:R.x+85,y2:R.y+22,kind:_.kind}}).filter(_=>!!_);return{nodes:h,links:y}});async function g(x){a.value=!0;try{o.value=await Ry(x)}finally{a.value=!1}}return Ns(()=>{var x;return(x=u.value)==null?void 0:x.id},x=>{x!==void 0&&g(x)},{immediate:!0}),(x,m)=>(oe(),ue("div",jD,[F("aside",YD,[F("strong",null,"Classes ("+fe(c.value.length)+" / "+fe(t.classes.length)+")",1),af(F("input",{"onUpdate:modelValue":m[0]||(m[0]=h=>r.value=h),class:"ra-field-input",placeholder:"Filter class or module..."},null,512),[[$v,r.value]]),af(F("select",{"onUpdate:modelValue":m[1]||(m[1]=h=>s.value=h),class:"ra-field-input"},[F("option",KD,"All Modules ("+fe(l.value.length)+")",1),(oe(!0),ue(We,null,tt(l.value,h=>(oe(),ue("option",{key:h,value:h},fe(h),9,ZD))),128))],512),[[Xv,s.value]]),(oe(!0),ue(We,null,tt(c.value,h=>{var S;return oe(),ue("div",{key:h.id,class:Bt(["ra-uml-list-item",{"is-selected":((S=u.value)==null?void 0:S.id)===h.id}]),onClick:y=>{var _;return i("navigate",{page:"uml",cls:h.id,fn:(_=h.methods[0])==null?void 0:_.name})}},[F("strong",null,fe(h.name),1),F("span",QD,fe(h.module),1)],10,JD)}),128))]),u.value?(oe(),ue("section",eL,[F("div",tL,[F("div",null,[F("h3",null,fe(u.value.name),1),F("span",nL,fe(u.value.file)+":"+fe(u.value.line)+" · "+fe(u.value.doc),1)]),F("div",iL,[et(Ge(Et),{label:u.value.module,tone:"accent"},null,8,["label"]),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:m[2]||(m[2]=h=>i("navigate",{page:"module",mod:u.value.module}))}," View Module Flow ")])]),(oe(),ue("svg",rL,[(oe(!0),ue(We,null,tt(p.value.links,(h,S)=>(oe(),ue("line",{key:S,x1:h.x1,y1:h.y1,x2:h.x2,y2:h.y2,stroke:h.kind==="inherits"?"#2dce89":"#5e72e4","stroke-width":"1.6","stroke-dasharray":h.kind==="uses"?"5 4":void 0},null,8,sL))),128)),(oe(!0),ue(We,null,tt(p.value.nodes,h=>(oe(),ue("g",{key:h.cls.id,style:{cursor:"pointer"},onClick:S=>{var y;return i("navigate",{page:"uml",cls:h.cls.id,fn:(y=h.cls.methods[0])==null?void 0:y.name})}},[F("rect",{x:h.x,y:h.y,width:"170",height:"44",rx:"7",fill:h.center?"#1f2533":"#12151d",stroke:h.center?"#38bdf8":"#262c3b","stroke-width":"2"},null,8,aL),F("text",{x:h.x+10,y:h.y+18,fill:"#e2e8f0","font-size":"11","font-weight":"700"},fe(h.cls.name.slice(0,22)),9,lL),F("text",{x:h.x+10,y:h.y+34,fill:"#8a96a8","font-size":"9","font-family":"monospace"},fe(h.cls.methods.length)+" methods",9,cL)],8,oL))),128))])),F("div",null,[m[3]||(m[3]=F("strong",null,"Methods — Click Any Function to Render Live AST Control-Flow Graph",-1)),F("div",uL,[(oe(!0),ue(We,null,tt(u.value.methods,h=>(oe(),ue("button",{key:h.name,type:"button",class:Bt(["ra-method-chip",{"is-active":f.value===h.name}]),onClick:S=>i("navigate",{page:"uml",cls:u.value.id,fn:h.name})},fe(h.name)+fe(h.signature),11,fL))),128))])]),a.value?(oe(),ue("div",dL,"Loading CFG chunk...")):o.value&&f.value&&o.value.methods[f.value]?(oe(),On(qD,{key:1,cfg:o.value.methods[f.value]},null,8,["cfg"])):Jt("",!0)])):Jt("",!0)]))}}),pL={class:"ra-app-root ra-deck-shell"},mL={class:"ra-deck-nav"},gL={class:"ra-deck-tabs"},_L=["onClick"],vL={class:"ra-deck-content"},xL={key:0,class:"ra-deck-card"},yL={key:1,class:"ra-deck-card"},SL=jt({__name:"AppDeck",setup(t){const{nav:e,navigate:n}=Dy(),i=on(null),r=on(""),s=[{id:"main",label:"1. Main Phases"},{id:"phase",label:"2. Phase Detail"},{id:"milestones",label:"3. Milestones"},{id:"milestone",label:"4. Milestone Detail"},{id:"uml",label:"5. UML & Function CFG"},{id:"module",label:"6. Module Flow"}];return wa(async()=>{try{i.value=await wy()}catch(o){r.value=`Serve docs/plans/ via HTTP to load JSON bundles (${String(o)}).`}}),(o,a)=>(oe(),ue("div",pL,[F("nav",mL,[a[0]||(a[0]=F("div",{class:"ra-flex-row"},[F("strong",null,"ResonantAudio Architecture Deck")],-1)),F("div",gL,[(oe(),ue(We,null,tt(s,l=>F("button",{key:l.id,type:"button",class:Bt(["ra-btn ra-btn--sm",{"ra-btn--primary":Ge(e).page===l.id}]),onClick:c=>Ge(n)({page:l.id,p:Ge(e).p,m:Ge(e).m,mod:Ge(e).mod,cls:Ge(e).cls,fn:Ge(e).fn})},fe(l.label),11,_L)),64))])]),F("main",vL,[r.value?(oe(),ue("div",xL,fe(r.value),1)):i.value?(oe(),ue(We,{key:2},[Ge(e).page==="main"?(oe(),On(jA,{key:0,phases:i.value.phases,metadata:i.value.metadata,onNavigate:Ge(n)},null,8,["phases","metadata","onNavigate"])):Ge(e).page==="phase"?(oe(),On(kD,{key:1,phases:i.value.phases,milestones:i.value.milestones,"selected-phase-id":Ge(e).p,onNavigate:Ge(n)},null,8,["phases","milestones","selected-phase-id","onNavigate"])):Ge(e).page==="milestones"?(oe(),On(sD,{key:2,milestones:i.value.milestones,onNavigate:Ge(n)},null,8,["milestones","onNavigate"])):Ge(e).page==="milestone"?(oe(),On(bR,{key:3,milestones:i.value.milestones,"selected-id":Ge(e).m,tab:Ge(e).tab,classes:i.value.classes,onNavigate:Ge(n)},null,8,["milestones","selected-id","tab","classes","onNavigate"])):Ge(e).page==="uml"?(oe(),On(hL,{key:4,classes:i.value.classes,edges:i.value.edges,"selected-class-id":Ge(e).cls,"selected-fn-name":Ge(e).fn,onNavigate:Ge(n)},null,8,["classes","edges","selected-class-id","selected-fn-name","onNavigate"])):(oe(),On(RD,{key:5,modules:i.value.modules,classes:i.value.classes,"selected-mod":Ge(e).mod,onNavigate:Ge(n)},null,8,["modules","classes","selected-mod","onNavigate"]))],64)):(oe(),ue("div",yL,"Loading AST/CFG & Plan bundles..."))])]))}});Kv(SL).mount("#ra-deck-root")});export default ML();
