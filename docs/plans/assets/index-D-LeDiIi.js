var Xg=(t,e)=>()=>(e||t((e={exports:{}}).exports,e),e.exports);var M2=Xg((ui,fi)=>{(function(){const e=document.createElement("link").relList;if(e&&e.supports&&e.supports("modulepreload"))return;for(const r of document.querySelectorAll('link[rel="modulepreload"]'))i(r);new MutationObserver(r=>{for(const s of r)if(s.type==="childList")for(const o of s.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&i(o)}).observe(document,{childList:!0,subtree:!0});function n(r){const s={};return r.integrity&&(s.integrity=r.integrity),r.referrerPolicy&&(s.referrerPolicy=r.referrerPolicy),r.crossOrigin==="use-credentials"?s.credentials="include":r.crossOrigin==="anonymous"?s.credentials="omit":s.credentials="same-origin",s}function i(r){if(r.ep)return;r.ep=!0;const s=n(r);fetch(r.href,s)}})();/**
* @vue/shared v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/function hu(t){const e=Object.create(null);for(const n of t.split(","))e[n]=1;return n=>n in e}const ht={},ar=[],Hn=()=>{},ep=()=>!1,wa=t=>t.charCodeAt(0)===111&&t.charCodeAt(1)===110&&(t.charCodeAt(2)>122||t.charCodeAt(2)<97),Aa=t=>t.startsWith("onUpdate:"),Ot=Object.assign,pu=(t,e)=>{const n=t.indexOf(e);n>-1&&t.splice(n,1)},qg=Object.prototype.hasOwnProperty,tt=(t,e)=>qg.call(t,e),We=Array.isArray,Oi=t=>rs(t)==="[object Map]",mr=t=>rs(t)==="[object Set]",ff=t=>rs(t)==="[object Date]",qe=t=>typeof t=="function",Et=t=>typeof t=="string",Wn=t=>typeof t=="symbol",dt=t=>t!==null&&typeof t=="object",tp=t=>(dt(t)||qe(t))&&qe(t.then)&&qe(t.catch),np=Object.prototype.toString,rs=t=>np.call(t),jg=t=>rs(t).slice(8,-1),ip=t=>rs(t)==="[object Object]",mu=t=>Et(t)&&t!=="NaN"&&t[0]!=="-"&&""+parseInt(t,10)===t,Us=hu(",key,ref,ref_for,ref_key,onVnodeBeforeMount,onVnodeMounted,onVnodeBeforeUpdate,onVnodeUpdated,onVnodeBeforeUnmount,onVnodeUnmounted"),Yg=1e4,Ra=t=>{let e=Object.create(null),n=0;return(i=>{const r=e[i];return r!==void 0?r:(++n>Yg&&(e=Object.create(null),n=1),e[i]=t(i))})},Kg=/-\w/g,wn=Ra(t=>t.replace(Kg,e=>e.slice(1).toUpperCase())),Zg=/\B([A-Z])/g,Wi=Ra(t=>t.replace(Zg,"-$1").toLowerCase()),rp=Ra(t=>t.charAt(0).toUpperCase()+t.slice(1)),Ja=Ra(t=>t?`on${rp(t)}`:""),Bn=(t,e)=>!Object.is(t,e),Zo=(t,...e)=>{for(let n=0;n<t.length;n++)t[n](...e)},sp=(t,e,n,i=!1)=>{Object.defineProperty(t,e,{configurable:!0,enumerable:!1,writable:i,value:n})},no=t=>{const e=parseFloat(t);return isNaN(e)?t:e};let df;const Ca=()=>df||(df=typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:typeof global<"u"?global:{});function ss(t){if(We(t)){const e={};for(let n=0;n<t.length;n++){const i=t[n],r=Et(i)?t_(i):ss(i);if(r)for(const s in r)e[s]=r[s]}return e}else if(Et(t)||dt(t))return t}const Jg=/;(?![^(]*\))/g,Qg=/:([^]+)/,e_=/"(?:[^"\\]|\\[^])*"|'(?:[^'\\]|\\[^])*'|\\[^]|\/\*[^]*?\*\//g;function t_(t){const e={};return t.replace(e_,n=>n.startsWith("/*")?"":n).split(Jg).forEach(n=>{if(n){const i=n.split(Qg);i.length>1&&(e[i[0].trim()]=i[1].trim())}}),e}function Rt(t){let e="";if(Et(t))e=t;else if(We(t))for(let n=0;n<t.length;n++){const i=Rt(t[n]);i&&(e+=i+" ")}else if(dt(t))for(const n in t)t[n]&&(e+=n+" ");return e.trim()}const n_="itemscope,allowfullscreen,disablepictureinpicture,disableremoteplayback,formnovalidate,ismap,nomodule,novalidate,playsinline,readonly",i_=hu(n_);function op(t){return!!t||t===""}function r_(t,e,n){if(t.length!==e.length)return!1;let i=!0;for(let r=0;i&&r<t.length;r++)i=Bi(t[r],e[r],n);return i}function hf(t,e,n){if(t.size!==e.size)return!1;const i=Array.from(e),r=new Uint8Array(i.length);for(const s of t){let o=-1;for(let a=0;a<i.length;a++)if(!r[a]&&Bi(s,i[a],n)){o=a;break}if(o<0)return!1;r[o]=1}return!0}function s_(t,e,n){let i=Oi(t),r=Oi(e);if(i||r||(i=mr(t),r=mr(e),i||r))return i&&r?hf(t,e,n):!1;const s=Object.keys(t).length,o=Object.keys(e).length;if(s!==o)return!1;for(const a in t){const l=tt(t,a),c=tt(e,a);if(l&&!c||!l&&c||!Bi(t[a],e[a],n))return!1}return mf(t)===mf(e)}function pf(t,e,n,i){n||(n=[new Map,new Map]);const[r,s]=n;if(r.has(t)||s.has(e))return r.get(t)===e&&s.get(e)===t;r.set(t,e),s.set(e,t);const o=i(t,e,n);return r.delete(t),s.delete(e),o}function Bi(t,e,n){if(t===e)return!0;let i=ff(t),r=ff(e);return i||r?i&&r?t.getTime()===e.getTime():!1:(i=Wn(t),r=Wn(e),i||r?t===e:(i=We(t),r=We(e),i||r?i&&r?pf(t,e,n,r_):!1:(i=dt(t),r=dt(e),i||r?!i||!r?!1:pf(t,e,n,s_):String(t)===String(e))))}function o_(t,e){return t.findIndex(n=>Bi(n,e))}function mf(t){return Object.getPrototypeOf(t)===null&&t[Symbol.toPrimitive]==null&&typeof t.toString!="function"&&typeof t.valueOf!="function"?rs(t):String(t)}const ap=t=>!!(t&&t.__v_isRef===!0),fe=t=>Et(t)?t:t==null?"":We(t)||dt(t)&&(t.toString===np||!qe(t.toString))?ap(t)?fe(t.value):JSON.stringify(t,lp,2):String(t),lp=(t,e)=>ap(e)?lp(t,e.value):Oi(e)?{[`Map(${e.size})`]:[...e.entries()].reduce((n,[i,r],s)=>(n[Qa(i,s)+" =>"]=r,n),{})}:mr(e)?{[`Set(${e.size})`]:[...e.values()].map(n=>Qa(n))}:Wn(e)?Qa(e):dt(e)&&!We(e)&&!ip(e)?String(e):e,Qa=(t,e="")=>{var n;return Wn(t)?`Symbol(${(n=t.description)!=null?n:e})`:t};/**
* @vue/reactivity v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/let At;class cp{constructor(e=!1){this.detached=e,this._active=!0,this._on=0,this.effects=[],this.cleanups=[],this._isPaused=!1,this._warnOnRun=!0,this.__v_skip=!0,!e&&At&&(At.active?(this.parent=At,this.index=(At.scopes||(At.scopes=[])).push(this)-1):(this._active=!1,this._warnOnRun=!1))}get active(){return this._active}pause(){if(this._active){this._isPaused=!0;let e,n;if(this.scopes){const i=this.scopes.slice();for(e=0,n=i.length;e<n;e++)i[e].pause()}for(e=0,n=this.effects.length;e<n;e++)this.effects[e].pause()}}resume(){if(this._active&&this._isPaused){this._isPaused=!1;let e,n;if(this.scopes){const r=this.scopes.slice();for(e=0,n=r.length;e<n;e++)r[e].resume()}const i=this.effects.slice();for(e=0,n=i.length;e<n;e++)i[e].resume()}}run(e){if(this._active){const n=At;try{return At=this,e()}finally{At=n}}}on(){++this._on===1&&(this.prevScope=At,At=this)}off(){if(this._on>0&&--this._on===0){if(At===this)At=this.prevScope;else{let e=At;for(;e;){if(e.prevScope===this){e.prevScope=this.prevScope;break}e=e.prevScope}}this.prevScope=void 0}}stop(e){if(this._active){this._active=!1;let n,i;for(n=0,i=this.effects.length;n<i;n++)this.effects[n].stop();for(this.effects.length=0,n=0,i=this.cleanups.length;n<i;n++)this.cleanups[n]();if(this.cleanups.length=0,this.scopes){const r=this.scopes.slice();for(n=0,i=r.length;n<i;n++)r[n].stop(!0);this.scopes.length=0}if(!this.detached&&this.parent&&!e){const r=this.parent.scopes.pop();r&&r!==this&&(this.parent.scopes[this.index]=r,r.index=this.index)}this.parent=void 0}}}function up(){return At}function a_(t,e=!1){At&&(At.active?At.cleanups.push(t):t())}let _t;const el=new WeakSet;class fp{constructor(e){this.fn=e,this.deps=void 0,this.depsTail=void 0,this.flags=5,this.next=void 0,this.cleanup=void 0,this.scheduler=void 0,At&&(At.active?At.effects.push(this):this.flags&=-2)}pause(){this.flags|=64}resume(){this.flags&64&&(this.flags&=-65,el.has(this)&&(el.delete(this),this.trigger()))}notify(){this.flags&2&&!(this.flags&32)||this.flags&8||hp(this)}run(){if(!(this.flags&1))return this.fn();this.flags|=2,gf(this),pp(this);const e=_t,n=An;_t=this,An=!0;try{return this.fn()}finally{mp(this),_t=e,An=n,this.flags&=-3}}stop(){if(this.flags&1){for(let e=this.deps;e;e=e.nextDep)vu(e);this.deps=this.depsTail=void 0,gf(this),this.onStop&&this.onStop(),this.flags&=-2}}trigger(){this.flags&64?el.add(this):this.scheduler?this.scheduler():this.runIfDirty()}runIfDirty(){ic(this)&&this.run()}get dirty(){return ic(this)}}let dp=0,Os,Ns;function hp(t,e=!1){if(t.flags|=8,e){t.next=Ns,Ns=t;return}t.next=Os,Os=t}function gu(){dp++}function _u(){if(--dp>0)return;if(Ns){let e=Ns;for(Ns=void 0;e;){const n=e.next;e.next=void 0,e.flags&=-9,e=n}}let t;for(;Os;){let e=Os;for(Os=void 0;e;){const n=e.next;if(e.next=void 0,e.flags&=-9,e.flags&1)try{e.trigger()}catch(i){t||(t=i)}e=n}}if(t)throw t}function pp(t){for(let e=t.deps;e;e=e.nextDep)e.version=-1,e.prevActiveLink=e.dep.activeLink,e.dep.activeLink=e}function mp(t){let e,n=t.depsTail,i=n;for(;i;){const r=i.prevDep;i.version===-1?(i===n&&(n=r),vu(i),l_(i)):e=i,i.dep.activeLink=i.prevActiveLink,i.prevActiveLink=void 0,i=r}t.deps=e,t.depsTail=n}function ic(t){for(let e=t.deps;e;e=e.nextDep)if(e.dep.version!==e.version||e.dep.computed&&(gp(e.dep.computed)||e.dep.version!==e.version))return!0;return!!t._dirty}function gp(t){if(t.flags&4&&!(t.flags&16)||(t.flags&=-17,t.globalVersion===Ws)||(t.globalVersion=Ws,!t.isSSR&&t.flags&128&&(!t.deps&&!t._dirty||!ic(t))))return;t.flags|=2;const e=t.dep,n=_t,i=An;_t=t,An=!0;try{pp(t);const r=t.fn(t._value);(e.version===0||Bn(r,t._value))&&(t.flags|=128,t._value=r,e.version++)}catch(r){throw e.version++,r}finally{_t=n,An=i,mp(t),t.flags&=-3}}function vu(t,e=!1){const{dep:n,prevSub:i,nextSub:r}=t;if(i&&(i.nextSub=r,t.prevSub=void 0),r&&(r.prevSub=i,t.nextSub=void 0),n.subs===t&&(n.subs=i,!i&&n.computed)){n.computed.flags&=-5;for(let s=n.computed.deps;s;s=s.nextDep)vu(s,!0)}!e&&!--n.sc&&n.map&&n.map.delete(n.key)}function l_(t){const{prevDep:e,nextDep:n}=t;e&&(e.nextDep=n,t.prevDep=void 0),n&&(n.prevDep=e,t.nextDep=void 0)}let An=!0;const _p=[];function $n(){_p.push(An),An=!1}function Xn(){const t=_p.pop();An=t===void 0?!0:t}function gf(t){const{cleanup:e}=t;if(t.cleanup=void 0,e){const n=_t;_t=void 0;try{e()}finally{_t=n}}}let Ws=0;class c_{constructor(e,n){this.sub=e,this.dep=n,this.version=n.version,this.nextDep=this.prevDep=this.nextSub=this.prevSub=this.prevActiveLink=void 0}}class xu{constructor(e){this.computed=e,this.version=0,this.activeLink=void 0,this.subs=void 0,this.map=void 0,this.key=void 0,this.sc=0,this.__v_skip=!0}track(e){if(!_t||!An||_t===this.computed)return;let n=this.activeLink;if(n===void 0||n.sub!==_t)n=this.activeLink=new c_(_t,this),_t.deps?(n.prevDep=_t.depsTail,_t.depsTail.nextDep=n,_t.depsTail=n):_t.deps=_t.depsTail=n,vp(n);else if(n.version===-1&&(n.version=this.version,n.nextDep)){const i=n.nextDep;i.prevDep=n.prevDep,n.prevDep&&(n.prevDep.nextDep=i),n.prevDep=_t.depsTail,n.nextDep=void 0,_t.depsTail.nextDep=n,_t.depsTail=n,_t.deps===n&&(_t.deps=i)}return n}trigger(e){this.version++,Ws++,this.notify(e)}notify(e){gu();try{for(let n=this.subs;n;n=n.prevSub)n.sub.notify()&&n.sub.dep.notify()}finally{_u()}}}function vp(t){if(t.dep.sc++,t.sub.flags&4){const e=t.dep.computed;if(e&&!t.dep.subs){e.flags|=20;for(let i=e.deps;i;i=i.nextDep)vp(i)}const n=t.dep.subs;n!==t&&(t.prevSub=n,n&&(n.nextSub=t)),t.dep.subs=t}}const rc=new WeakMap,dr=Symbol(""),sc=Symbol(""),Yr=Symbol("");function zt(t,e,n){if(An&&_t){let i=rc.get(t);i||rc.set(t,i=new Map);let r=i.get(n);r||(i.set(n,r=new xu),r.map=i,r.key=n),r.track()}}function oi(t,e,n,i,r,s){const o=rc.get(t);if(!o){Ws++;return}const a=l=>{l&&l.trigger()};if(gu(),e==="clear")o.forEach(a);else{const l=We(t),c=l&&mu(n);if(l&&n==="length"){const u=Number(i);o.forEach((f,h)=>{(h==="length"||h===Yr||!Wn(h)&&h>=u)&&a(f)})}else switch((n!==void 0||o.has(void 0))&&a(o.get(n)),c&&a(o.get(Yr)),e){case"add":l?c&&a(o.get("length")):(a(o.get(dr)),Oi(t)&&a(o.get(sc)));break;case"delete":l||(a(o.get(dr)),Oi(t)&&a(o.get(sc)));break;case"set":Oi(t)&&a(o.get(dr));break}}_u()}function br(t){const e=st(t);return e===t||(zt(e,"iterate",Yr),ln(t))?e:Cn(t)?di(t)?e.map(n=>ki(un(n))):e.map(ki):e.map(un)}function Pa(t){return zt(t=st(t),"iterate",Yr),t}const u_=t=>ki(un(t));function ri(t){return Cn(t)?di(t)?u_:ki:un}const f_={__proto__:null,[Symbol.iterator](){return tl(this,Symbol.iterator,ri(this))},concat(...t){return br(this).concat(...t.map(e=>We(e)?br(e):e))},entries(){const t=ri(this);return tl(this,"entries",e=>(e[1]=t(e[1]),e))},every(t,e){return Kn(this,"every",t,e,void 0,arguments)},filter(t,e){return Kn(this,"filter",t,e,n=>n.map(ri(this)),arguments)},find(t,e){return Kn(this,"find",t,e,n=>ri(this)(n),arguments)},findIndex(t,e){return Kn(this,"findIndex",t,e,void 0,arguments)},findLast(t,e){return Kn(this,"findLast",t,e,n=>ri(this)(n),arguments)},findLastIndex(t,e){return Kn(this,"findLastIndex",t,e,void 0,arguments)},forEach(t,e){return Kn(this,"forEach",t,e,void 0,arguments)},includes(...t){return nl(this,"includes",t)},indexOf(...t){return nl(this,"indexOf",t)},join(t){return br(this).join(t)},lastIndexOf(...t){return nl(this,"lastIndexOf",t)},map(t,e){return Kn(this,"map",t,e,void 0,arguments)},pop(){return gs(this,"pop")},push(...t){return gs(this,"push",t)},reduce(t,...e){return vf(this,"reduce",t,e)},reduceRight(t,...e){return vf(this,"reduceRight",t,e)},shift(){return gs(this,"shift")},some(t,e){return Kn(this,"some",t,e,void 0,arguments)},splice(...t){return gs(this,"splice",t)},toReversed(){return br(this).toReversed()},toSorted(t){return br(this).toSorted(t)},toSpliced(...t){return br(this).toSpliced(...t)},unshift(...t){return gs(this,"unshift",t)},values(){return tl(this,"values",ri(this))}};function tl(t,e,n){const i=Pa(t),r=i[e],s=r.call(i);if(i!==t&&!ln(t)){if(s[Symbol.toStringTag]==="Array Iterator"){const o=Object.create(Object.getPrototypeOf(s));return o.next=()=>_f(s.next(),n),r!==xp[e]&&Object.defineProperties(o,{return:{get(){const a=s.return;return typeof a=="function"?a.bind(s):a}},throw:{get(){const a=s.throw;return typeof a=="function"?a.bind(s):a}}}),o}s._next=s.next,s.next=()=>_f(s._next(),n)}return s}function _f(t,e){return t.done||(t.value=e(t.value)),t}const xp=Array.prototype;function Kn(t,e,n,i,r,s){const o=Pa(t),a=o!==t&&!ln(t),l=o[e];if(l!==xp[e]){const f=l.apply(t,s);return a?un(f):f}let c=n;if(o!==t)if(a){const f=ri(t);c=function(h,p){return n.call(this,f(h),p,t)}}else n.length>2&&(c=function(f,h){return n.call(this,f,h,t)});const u=l.call(o,c,i);return a&&r?r(u):u}function vf(t,e,n,i){const r=Pa(t),s=r!==t&&!ln(t);let o=n,a=!1;if(r!==t)if(s){const c=ri(t);a=i.length===0,o=function(u,f,h){return a&&(a=!1,u=c(u)),n.call(this,u,c(f),h,t)}}else n.length>3&&(o=function(c,u,f){return n.call(this,c,u,f,t)});const l=r[e](o,...i);return a?ri(t)(l):l}function nl(t,e,n){const i=st(t);zt(i,"iterate",Yr);const r=i[e](...n);return(r===-1||r===!1)&&Mu(n[0])?(n[0]=st(n[0]),i[e](...n)):r}function gs(t,e,n=[]){$n(),gu();const i=st(t)[e].apply(t,n);return _u(),Xn(),i}const d_=hu("__proto__,__v_isRef,__isVue"),yp=new Set(Object.getOwnPropertyNames(Symbol).filter(t=>t!=="arguments"&&t!=="caller").map(t=>Symbol[t]).filter(Wn));function h_(t){Wn(t)||(t=String(t));const e=st(this);return zt(e,"has",t),e.hasOwnProperty(t)}class Sp{constructor(e=!1,n=!1){this._isReadonly=e,this._isShallow=n}get(e,n,i){if(n==="__v_skip")return e.__v_skip;const r=this._isReadonly,s=this._isShallow;if(n==="__v_isReactive")return!r;if(n==="__v_isReadonly")return r;if(n==="__v_isShallow")return s;if(n==="__v_raw")return i===(r?s?E_:Tp:s?bp:Ep).get(e)||Object.getPrototypeOf(e)===Object.getPrototypeOf(i)?e:void 0;const o=We(e);if(!r){let l;if(o&&(l=f_[n]))return l;if(n==="hasOwnProperty")return h_}const a=Reflect.get(e,n,Ht(e)?e:i);if((Wn(n)?yp.has(n):d_(n))||(r||zt(e,"get",n),s))return a;if(Ht(a)){const l=o&&mu(n)?a:a.value;return r&&dt(l)?ac(l):l}return dt(a)?r?ac(a):La(a):a}}class Mp extends Sp{constructor(e=!1){super(!1,e)}set(e,n,i,r){let s=e[n];const o=We(e)&&mu(n);if(!this._isShallow){const c=Cn(s);if(!ln(i)&&!Cn(i)&&(s=st(s),i=st(i)),!o&&Ht(s)&&!Ht(i))return c||(s.value=i),!0}const a=o?Number(n)<e.length:tt(e,n),l=Reflect.set(e,n,i,Ht(e)?e:r);return e===st(r)&&l&&(a?Bn(i,s)&&oi(e,"set",n,i):oi(e,"add",n,i)),l}deleteProperty(e,n){const i=tt(e,n);e[n];const r=Reflect.deleteProperty(e,n);return r&&i&&oi(e,"delete",n,void 0),r}has(e,n){const i=Reflect.has(e,n);return(!Wn(n)||!yp.has(n))&&zt(e,"has",n),i}ownKeys(e){return zt(e,"iterate",We(e)?"length":dr),Reflect.ownKeys(e)}}class p_ extends Sp{constructor(e=!1){super(!0,e)}set(e,n){return!0}deleteProperty(e,n){return!0}}const m_=new Mp,g_=new p_,__=new Mp(!0),oc=t=>t,_o=t=>Reflect.getPrototypeOf(t);function v_(t,e,n){return function(...i){const r=this.__v_raw,s=st(r),o=Oi(s),a=t==="entries"||t===Symbol.iterator&&o,l=t==="keys"&&o,c=r[t](...i),u=n?oc:e?ki:un;return!e&&zt(s,"iterate",l?sc:dr),Ot(Object.create(c),{next(){const{value:f,done:h}=c.next();return h?{value:f,done:h}:{value:a?[u(f[0]),u(f[1])]:u(f),done:h}}})}}function vo(t){return function(...e){return t==="delete"?!1:t==="clear"?void 0:this}}function x_(t,e){const n={get(r){const s=this.__v_raw,o=st(s),a=st(r);t||(Bn(r,a)&&zt(o,"get",r),zt(o,"get",a));const{has:l}=_o(o),c=e?oc:t?ki:un;if(l.call(o,r))return c(s.get(r));if(l.call(o,a))return c(s.get(a));s!==o&&s.get(r)},get size(){const r=this.__v_raw;return!t&&zt(st(r),"iterate",dr),r.size},has(r){const s=this.__v_raw,o=st(s),a=st(r);return t||(Bn(r,a)&&zt(o,"has",r),zt(o,"has",a)),r===a?s.has(r):s.has(r)||s.has(a)},forEach(r,s){const o=this,a=o.__v_raw,l=st(a),c=e?oc:t?ki:un;return!t&&zt(l,"iterate",dr),a.forEach((u,f)=>r.call(s,c(u),c(f),o))}};return Ot(n,t?{add:vo("add"),set:vo("set"),delete:vo("delete"),clear:vo("clear")}:{add(r){const s=st(this),o=_o(s),a=st(r),l=!e&&!ln(r)&&!Cn(r)?a:r;return o.has.call(s,l)||Bn(r,l)&&o.has.call(s,r)||Bn(a,l)&&o.has.call(s,a)||(s.add(l),oi(s,"add",l,l)),this},set(r,s){!e&&!ln(s)&&!Cn(s)&&(s=st(s));const o=st(this),{has:a,get:l}=_o(o);let c=a.call(o,r);c||(r=st(r),c=a.call(o,r));const u=l.call(o,r);return o.set(r,s),c?Bn(s,u)&&oi(o,"set",r,s):oi(o,"add",r,s),this},delete(r){const s=st(this),{has:o,get:a}=_o(s);let l=o.call(s,r);l||(r=st(r),l=o.call(s,r)),a&&a.call(s,r);const c=s.delete(r);return l&&oi(s,"delete",r,void 0),c},clear(){const r=st(this),s=r.size!==0,o=r.clear();return s&&oi(r,"clear",void 0,void 0),o}}),["keys","values","entries",Symbol.iterator].forEach(r=>{n[r]=v_(r,t,e)}),n}function yu(t,e){const n=x_(t,e);return(i,r,s)=>r==="__v_isReactive"?!t:r==="__v_isReadonly"?t:r==="__v_isShallow"?e:r==="__v_raw"?i:Reflect.get(tt(n,r)&&r in i?n:i,r,s)}const y_={get:yu(!1,!1)},S_={get:yu(!1,!0)},M_={get:yu(!0,!1)},Ep=new WeakMap,bp=new WeakMap,Tp=new WeakMap,E_=new WeakMap;function b_(t){switch(t){case"Object":case"Array":return 1;case"Map":case"Set":case"WeakMap":case"WeakSet":return 2;default:return 0}}function La(t){return Cn(t)?t:Su(t,!1,m_,y_,Ep)}function T_(t){return Su(t,!1,__,S_,bp)}function ac(t){return Su(t,!0,g_,M_,Tp)}function Su(t,e,n,i,r){if(!dt(t)||t.__v_raw&&!(e&&t.__v_isReactive)||t.__v_skip||!Object.isExtensible(t))return t;const s=r.get(t);if(s)return s;const o=b_(jg(t));if(o===0)return t;const a=new Proxy(t,o===2?i:n);return r.set(t,a),a}function di(t){return Cn(t)?di(t.__v_raw):!!(t&&t.__v_isReactive)}function Cn(t){return!!(t&&t.__v_isReadonly)}function ln(t){return!!(t&&t.__v_isShallow)}function Mu(t){return t?!!t.__v_raw:!1}function st(t){const e=t&&t.__v_raw;return e?st(e):t}function w_(t){return!tt(t,"__v_skip")&&Object.isExtensible(t)&&sp(t,"__v_skip",!0),t}const un=t=>dt(t)?La(t):t,ki=t=>dt(t)?ac(t):t;function Ht(t){return t?t.__v_isRef===!0:!1}function Lt(t){return A_(t,!1)}function A_(t,e){return Ht(t)?t:new R_(t,e)}class R_{constructor(e,n){this.dep=new xu,this.__v_isRef=!0,this.__v_isShallow=!1,this._rawValue=n?e:st(e),this._value=n?e:un(e),this.__v_isShallow=n}get value(){return this.dep.track(),this._value}set value(e){const n=this._rawValue,i=this.__v_isShallow||ln(e)||Cn(e);e=i?e:st(e),Bn(e,n)&&(this._rawValue=e,this._value=i?e:un(e),this.dep.trigger())}}function Ve(t){return Ht(t)?t.value:t}const C_={get:(t,e,n)=>e==="__v_raw"?t:Ve(Reflect.get(t,e,n)),set:(t,e,n,i)=>{const r=t[e];return Ht(r)&&!Ht(n)?(r.value=n,!0):Reflect.set(t,e,n,i)}};function wp(t){return di(t)?t:new Proxy(t,C_)}class P_{constructor(e,n,i){this.fn=e,this.setter=n,this._value=void 0,this.dep=new xu(this),this.__v_isRef=!0,this.deps=void 0,this.depsTail=void 0,this.flags=16,this.globalVersion=Ws-1,this.next=void 0,this.effect=this,this.__v_isReadonly=!n,this.isSSR=i}notify(){if(this.flags|=16,!(this.flags&8)&&_t!==this)return hp(this,!0),!0}get value(){const e=this.dep.track();return gp(this),e&&(e.version=this.dep.version),this._value}set value(e){this.setter&&this.setter(e)}}function L_(t,e,n=!1){let i,r;return qe(t)?i=t:(i=t.get,r=t.set),new P_(i,r,n)}const xo={},ha=new WeakMap;let tr;function D_(t,e=!1,n=tr){if(n){let i=ha.get(n);i||ha.set(n,i=[]),i.push(t)}}function I_(t,e,n=ht){const{immediate:i,deep:r,once:s,scheduler:o,augmentJob:a,call:l,onStop:c}=n,u=R=>r?R:ln(R)||r===!1||r===0?Un(R,1):Un(R);let f,h,p,g,v=!1,m=!1;if(Ht(t)?(h=()=>t.value,v=ln(t)):di(t)?(h=()=>u(t),v=!0):We(t)?(m=!0,v=t.some(R=>di(R)||ln(R)),h=()=>t.map(R=>{if(Ht(R))return R.value;if(di(R))return u(R);if(qe(R))return l?l(R,2):R()})):qe(t)?e?h=l?()=>l(t,2):t:h=()=>{if(p){$n();try{p()}finally{Xn()}}const R=tr;tr=f;try{return l?l(t,3,[g]):t(g)}finally{tr=R}}:h=Hn,e&&r){const R=h,L=r===!0?1/0:r;h=()=>Un(R(),m?L+1:L)}const d=up(),S=()=>{f.stop(),d&&d.active&&pu(d.effects,f)};let y=!1;if(s&&e){const R=e;e=(...L)=>{y=!0;try{return R(...L)}finally{S()}}}let _=m?new Array(t.length).fill(xo):xo;const O=R=>{if(!(y||!(f.flags&1)||!f.dirty&&!R))if(e){const L=f.run();if(R||r||v||(m?L.some((I,E)=>Bn(I,_[E])):Bn(L,_))){const I=tr;$n();try{p&&p(),tr=f;const E=[L,_===xo?void 0:m&&_[0]===xo?[]:_,g];_=L,l?l(e,3,E):e(...E)}finally{tr=I,Xn()}}}else f.run()};return a&&a(O),f=new fp(h),f.scheduler=o?()=>o(O,!1):O,g=R=>D_(R,!1,f),p=f.onStop=()=>{const R=ha.get(f);if(R){if(l)l(R,4);else for(const L of R)L();ha.delete(f)}},c&&(f.onStop=()=>{p(),c()}),e?i?O(!0):_=f.run():o?o(O.bind(null,!0),!0):f.run(),S.pause=f.pause.bind(f),S.resume=f.resume.bind(f),S.stop=S,S}function Un(t,e=1/0,n){if(e<=0||!dt(t)||t.__v_skip||(n=n||new Map,(n.get(t)||0)>=e))return t;if(n.set(t,e),e--,Ht(t))Un(t.value,e,n);else if(We(t))if(di(t)&&!Cn(t)&&!ln(t)){const i=st(t);zt(i,"iterate",Yr);for(let r=0;r<i.length;r++){const s=i[r];Un(Ht(s)?s:un(s),e,n)}}else for(let i=0;i<t.length;i++)Un(t[i],e,n);else if(mr(t)||Oi(t))t.forEach(i=>{Un(i,e,n)});else if(ip(t)){for(const r in t)Un(t[r],e,n);const i=st(t);for(const r of Object.getOwnPropertySymbols(i))Object.prototype.propertyIsEnumerable.call(i,r)&&Un(t[r],e,n)}return t}/**
* @vue/runtime-core v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/function io(t,e,n,i){try{return i?t(...i):t()}catch(r){Da(r,e,n)}}function Pn(t,e,n,i){if(qe(t)){const r=io(t,e,n,i);return r&&tp(r)&&r.catch(s=>{Da(s,e,n,void 0,!0)}),r}if(We(t)){const r=[];for(let s=0;s<t.length;s++)r.push(Pn(t[s],e,n,i));return r}}function Da(t,e,n,i=!0,r=!1){const s=e?e.vnode:null,{errorHandler:o,throwUnhandledErrorInProduction:a}=e&&e.appContext.config||ht;if(e){let l=e.parent;const c=e.proxy,u=`https://vuejs.org/error-reference/#runtime-${n}`;for(;l;){const f=l.ec;if(f&&!l.isUnmounted&&(!r||l.scope.active)){for(let h=0;h<f.length;h++)if(f[h](t,c,u)===!1)return}l=l.parent}if(o){$n(),io(o,null,10,[t,c,u]),Xn();return}}U_(t,n,s,i,a)}function U_(t,e,n,i=!0,r=!1){if(r)throw t;console.error(t)}const Yt=[];let En=-1;const On=[];let Di=null,zr=0;const Ap=Promise.resolve();let pa=null;function Fs(t){const e=pa||Ap;return t?e.then(this?t.bind(this):t):e}function O_(t){let e=En+1,n=Yt.length;for(;e<n;){const i=e+n>>>1,r=Yt[i],s=$s(r);s<t||s===t&&r.flags&2?e=i+1:n=i}return e}function Eu(t){if(!(t.flags&1)){const e=$s(t),n=Yt[Yt.length-1];!n||!(t.flags&2)&&e>=$s(n)?Yt.push(t):Yt.splice(O_(e),0,t),t.flags|=1,Rp()}}function Rp(){pa||(pa=Ap.then(Lp))}function N_(t){if(!We(t))Di&&t.id===-1?Di.splice(zr+1,0,t):t.flags&1||(On.push(t),t.flags|=1);else for(let e=0;e<t.length;e++)On.push(t[e]);Rp()}function Cp(t,e,n,i=En+1){for(;i<Yt.length;i++){const r=Yt[i];if(r&&r.flags&2){if(t&&r.id!==t.uid||e!==void 0&&!(r.id>=e))continue;Yt.splice(i,1),i=t?i-1:En,r.flags&4&&(r.flags&=-2),r(),r.flags&4||(r.flags&=-2)}}}function Pp(t,e,n=0){if(On.length){let i=On,r=0;if(e){i=[];for(let o=0;o<On.length;o++){const a=On[o];(a.i!==void 0?!a.i||a.i.uid<n:e.has(a))?On[r++]=a:i.push(a)}}const s=[...new Set(i)].sort((o,a)=>$s(o)-$s(a));if(On.length=r,Di){for(let o=0;o<s.length;o++)Di.push(s[o]);return}for(Di=s,zr=0;zr<Di.length;zr++){const o=Di[zr];o.flags&4&&(o.flags&=-2),o.flags&8||o(),o.flags&=-2}Di=null,zr=0}}let il=!1;function F_(t,e){if(il){t();return}const n=e===void 0?void 0:new Set(On);t(),il=!0;try{Cp(void 0,e),Pp(void 0,n,e)}finally{il=!1}}const $s=t=>t.id==null?t.flags&2?-1:1/0:t.id;function Lp(t){try{for(En=0;En<Yt.length;En++){const e=Yt[En];e&&!(e.flags&8)&&(e.flags&4&&(e.flags&=-2),io(e,e.i,e.i?15:14),e.flags&4||(e.flags&=-2))}}finally{for(;En<Yt.length;En++){const e=Yt[En];e&&(e.flags&=-2)}En=-1,Yt.length=0,Pp(),pa=null,(Yt.length||On.length)&&Lp()}}let gn=null,Dp=null;function ma(t){const e=gn;return gn=t,Dp=t&&t.type.__scopeId||null,e}function B_(t,e=gn,n){if(!e||t._n)return t;const i=(...r)=>{i._d&&Cf(-1);const s=ma(e),o=hr.length;let a;try{a=t(...r)}finally{for(let l=hr.length;l>o;l--)tm();ma(s),i._d&&Cf(1)}return a};return i._n=!0,i._c=!0,i._d=!0,i}function lc(t,e){if(gn===null)return t;const n=Fa(gn),i=t.dirs||(t.dirs=[]);for(let r=0;r<e.length;r++){let[s,o,a,l=ht]=e[r];s&&(qe(s)&&(s={mounted:s,updated:s}),s.deep&&Un(o),i.push({dir:s,instance:n,value:o,oldValue:void 0,arg:a,modifiers:l}))}return t}function qi(t,e,n,i){let r=t;if(i==="beforeMount")t._mount=t;else if(i==="beforeUpdate"){const a=e&&e._mount;a&&(a._latest=t,t._mount=a)}else if(i==="mounted"){const a=t._latest;t._mount=t._latest=void 0,a&&(r=a,a._mount=void 0)}const s=r.dirs,o=e&&e.dirs;for(let a=0;a<s.length;a++){let l=s[a];o?l.oldValue=o[a].value:i==="mounted"&&l.oldValue!==void 0&&(l=Ot({},l,{oldValue:void 0}));let c=l.dir[i];c&&($n(),Pn(c,n,8,[t.el,l,r,e]),Xn())}}function k_(t,e){if(Kt){let n=Kt.provides;const i=Kt.parent&&Kt.parent.provides;i===n&&(n=Kt.provides=Object.create(i)),n[t]=e}}function Jo(t,e,n=!1){const i=Nv();if(i||Wr){let r=Wr?Wr._context.provides:i?i.parent==null||i.ce?i.vnode.appContext&&i.vnode.appContext.provides:i.parent.provides:void 0;if(r&&t in r)return r[t];if(arguments.length>1)return n&&qe(e)?e.call(i&&i.proxy):e}}const z_=Symbol.for("v-scx"),H_=()=>Jo(z_);function Gr(t,e,n){return Ip(t,e,n)}function Ip(t,e,n=ht){const{immediate:i,deep:r,flush:s,once:o}=n,a=Ot({},n),l=e&&i||!e&&s!=="post";let c;if(Ys){if(s==="sync"){const g=H_();c=g.__watcherHandles||(g.__watcherHandles=[])}else if(!l){const g=()=>{};return g.stop=Hn,g.resume=Hn,g.pause=Hn,g}}let u=Kt,f;if(u&&up()!==u.scope)if(u.scope.active){const g=u.scope.run(()=>new cp);g.run(()=>a_(()=>Promise.resolve().then(()=>{u=null,f&&(f.i=null)}))),a.onStop=()=>g.stop()}else u=null;a.call=(g,v,m)=>Pn(g,u,v,m);let h=!1;s==="post"?a.scheduler=g=>{g.i=u,qt(g,u&&u.suspense)}:s!=="sync"&&(h=!0,a.scheduler=(g,v)=>{v?g():Eu(g)}),a.augmentJob=g=>{f=g,e&&(g.flags|=4),h&&(g.flags|=2,u&&(g.id=u.uid,g.i=u))};const p=I_(t,e,a);return Ys&&(c?c.push(p):l&&p()),p}function V_(t,e,n){const i=this.proxy,r=Et(t)?t.includes(".")?Up(i,t):()=>i[t]:t.bind(i,i);let s;qe(e)?s=e:(s=e.handler,n=e);const o=so(this),a=Ip(r,s.bind(i),n);return o(),a}function Up(t,e){const n=e.split(".");return()=>{let i=t;for(let r=0;r<n.length&&i;r++)i=i[n[r]];return i}}const G_=Symbol("_vte"),Ia=t=>t.__isTeleport,rl=Symbol("_leaveCb");function W_(t){let e=t[0];if(t.length>1){for(const n of t)if(n.type!==Ln){e=n;break}}return e}function Op(t){if(!bu(t))return Ia(t.type)&&t.children?W_(t.children):t;if(t.component)return t.component.subTree;const{shapeFlag:e,children:n}=t;if(n){if(e&16)return n[0];if(e&32&&qe(n.default))return n.default()}}function Bs(t,e){if(t.shapeFlag&6&&t.component){t.transition=e;const n=t.component.subTree;Bs(Ia(n.type)&&Op(n)||n,e)}else if(t.shapeFlag&128){const n=t.suspense;if(n){const i=n.isHydrating?n.pendingBranch:n.activeBranch;i&&Bs(i,e.clone(i))}else t.ssContent.transition=e.clone(t.ssContent),t.ssFallback.transition=e.clone(t.ssFallback)}else if(t.transition=e,t.type===Ge&&We(t.children)){const n=Vp(t.children,!1);n&&Bs(n,e)}}function cc(t){if(t.component)return cc(t.component.subTree);if(t.type===Ge){const e=We(t.children)&&Vp(t.children,!1);return e?cc(e):void 0}if(t.type!==Ln)return t}function Vt(t,e){return qe(t)?Ot({name:t.name},e,{setup:t}):t}function Np(t){t.ids=[t.ids[0]+t.ids[2]+++"-",0,0]}function xf(t,e){let n;return!!((n=Object.getOwnPropertyDescriptor(t,e))&&!n.configurable)}const ga=new WeakMap;function ks(t,e,n,i,r=!1){if(We(t)){t.forEach((v,m)=>ks(v,e&&(We(e)?e[m]:e),n,i,r));return}if(zs(i)&&!r){i.shapeFlag&512&&i.type.__asyncResolved&&i.component.subTree.component&&ks(t,e,n,i.component.subTree);return}const s=i.shapeFlag&4?Fa(i.component):i.el,o=r?null:s,{i:a,r:l}=t,c=e&&e.r,u=a.refs===ht?a.refs={}:a.refs,f=a.setupState,h=st(f),p=f===ht?ep:v=>xf(u,v)?!1:tt(h,v),g=(v,m)=>!(m&&xf(u,m));if(c!=null&&c!==l){if(yf(e),Et(c))u[c]=null,p(c)&&(f[c]=null);else if(Ht(c)){const v=e;g(c,v.k)&&(c.value=null),v.k&&(u[v.k]=null)}}if(qe(l))io(l,a,12,[o,u]);else{const v=Et(l),m=Ht(l);if(v||m){const d=()=>{if(t.f){const S=v?p(l)?f[l]:u[l]:g()||!t.k?l.value:u[t.k];if(r)We(S)&&pu(S,s);else if(We(S))S.includes(s)||S.push(s);else if(v)u[l]=[s],p(l)&&(f[l]=u[l]);else{const y=[s];g(l,t.k)&&(l.value=y),t.k&&(u[t.k]=y)}}else v?(u[l]=o,p(l)&&(f[l]=o)):m&&(g(l,t.k)&&(l.value=o),t.k&&(u[t.k]=o))};if(o){const S=()=>{d(),ga.delete(t)};S.id=-1,ga.set(t,S),qt(S,n)}else yf(t),d()}}}function yf(t){const e=ga.get(t);e&&(e.flags|=8,ga.delete(t))}Ca().requestIdleCallback;Ca().cancelIdleCallback;const zs=t=>!!t.type.__asyncLoader,bu=t=>t.type.__isKeepAlive;function $_(t,e){Fp(t,"a",e)}function X_(t,e){Fp(t,"da",e)}function Fp(t,e,n=Kt){const i=t.__wdc||(t.__wdc=()=>{let r=n;for(;r;){if(r.isDeactivated)return;r=r.parent}return t()});if(Xs(e,i,n),n){let r=n.parent;for(;r&&r.parent;)bu(r.parent.vnode)&&q_(i,e,n,r),r=r.parent}}function q_(t,e,n,i){const r=Xs(e,t,i,!0),s=Xs("um",()=>pu(i[e],r),n);s.flags=16}function Xs(t,e,n=Kt,i=!1){if(n){const r=n[t]||(n[t]=[]),s=e.__weh||(e.__weh=(...o)=>{$n();const a=so(n),l=Pn(e,n,t,o);return a(),Xn(),l});return i?r.unshift(s):r.push(s),s}}const xi=t=>(e,n=Kt)=>{(!Ys||t==="sp")&&Xs(t,(...i)=>e(...i),n)},j_=xi("bm"),ro=xi("m"),Y_=xi("bu"),K_=xi("u"),Ua=xi("bum"),Z_=xi("um"),J_=xi("sp"),Q_=xi("rtg"),ev=xi("rtc");function tv(t,e=Kt){Xs("ec",t,e)}const nv=Symbol.for("v-ndc");function Qe(t,e,n,i){let r;const s=n,o=We(t);if(o||Et(t)){const a=o&&di(t);let l=!1,c=!1;a&&(l=!ln(t),c=Cn(t),t=Pa(t)),r=new Array(t.length);for(let u=0,f=t.length;u<f;u++)r[u]=e(l?c?ki(un(t[u])):un(t[u]):t[u],u,void 0,s)}else if(typeof t=="number")if(!Number.isInteger(t)||t<0)r=[];else{r=new Array(t);for(let a=0;a<t;a++)r[a]=e(a+1,a,void 0,s)}else if(dt(t))if(t[Symbol.iterator])r=Array.from(t,(a,l)=>e(a,l,void 0,s));else{const a=Object.keys(t);r=new Array(a.length);for(let l=0,c=a.length;l<c;l++){const u=a[l];r[l]=e(t[u],u,l,s)}}else r=[];return r}const uc=t=>t?am(t)?Fa(t):uc(t.parent):null,Hs=Ot(Object.create(null),{$:t=>t,$el:t=>t.vnode.el,$data:t=>t.data,$props:t=>t.props,$attrs:t=>t.attrs,$slots:t=>t.slots,$refs:t=>t.refs,$parent:t=>uc(t.parent),$root:t=>uc(t.root),$host:t=>t.ce,$emit:t=>t.emit,$options:t=>kp(t),$forceUpdate:t=>t.f||(t.f=()=>{Eu(t.update)}),$nextTick:t=>t.n||(t.n=Fs.bind(t.proxy)),$watch:t=>V_.bind(t)}),sl=(t,e)=>t!==ht&&!t.__isScriptSetup&&tt(t,e),iv={get({_:t},e){if(e==="__v_skip")return!0;const{ctx:n,setupState:i,data:r,props:s,accessCache:o,type:a,appContext:l}=t;if(e[0]!=="$"){const h=o[e];if(h!==void 0)switch(h){case 1:return i[e];case 2:return r[e];case 4:return n[e];case 3:return s[e]}else{if(sl(i,e))return o[e]=1,i[e];if(r!==ht&&tt(r,e))return o[e]=2,r[e];if(tt(s,e))return o[e]=3,s[e];if(n!==ht&&tt(n,e))return o[e]=4,n[e];fc&&(o[e]=0)}}const c=Hs[e];let u,f;if(c)return e==="$attrs"&&zt(t.attrs,"get",""),c(t);if((u=a.__cssModules)&&(u=u[e]))return u;if(n!==ht&&tt(n,e))return o[e]=4,n[e];if(f=l.config.globalProperties,tt(f,e))return f[e]},set({_:t},e,n){const{data:i,setupState:r,ctx:s}=t;return sl(r,e)?(r[e]=n,!0):i!==ht&&tt(i,e)?(i[e]=n,!0):tt(t.props,e)||e[0]==="$"&&e.slice(1)in t?!1:(s[e]=n,!0)},has({_:{data:t,setupState:e,accessCache:n,ctx:i,appContext:r,props:s,type:o}},a){let l;return!!(n[a]||t!==ht&&a[0]!=="$"&&tt(t,a)||sl(e,a)||tt(s,a)||tt(i,a)||tt(Hs,a)||tt(r.config.globalProperties,a)||(l=o.__cssModules)&&l[a])},defineProperty(t,e,n){return n.get!=null?t._.accessCache[e]=0:tt(n,"value")&&this.set(t,e,n.value,null),Reflect.defineProperty(t,e,n)}};function Sf(t){return We(t)?t.reduce((e,n)=>(e[n]=null,e),{}):t}let fc=!0;function rv(t){const e=kp(t),n=t.proxy,i=t.ctx;fc=!1,e.beforeCreate&&Mf(e.beforeCreate,t,"bc");const{data:r,computed:s,methods:o,watch:a,provide:l,inject:c,created:u,beforeMount:f,mounted:h,beforeUpdate:p,updated:g,activated:v,deactivated:m,beforeDestroy:d,beforeUnmount:S,destroyed:y,unmounted:_,render:O,renderTracked:R,renderTriggered:L,errorCaptured:I,serverPrefetch:E,expose:M,inheritAttrs:C,components:J,directives:$,filters:le}=e;if(c&&sv(c,i,null),o)for(const ne in o){const G=o[ne];qe(G)&&(i[ne]=G.bind(n))}if(r){const ne=r.call(n,n);dt(ne)&&(t.data=La(ne))}if(fc=!0,s)for(const ne in s){const G=s[ne],_e=qe(G)?G.bind(n,n):qe(G.get)?G.get.bind(n,n):Hn,Se=!qe(G)&&qe(G.set)?G.set.bind(n):Hn,Le=ot({get:_e,set:Se});Object.defineProperty(i,ne,{enumerable:!0,configurable:!0,get:()=>Le.value,set:Be=>Le.value=Be})}if(a)for(const ne in a)Bp(a[ne],i,n,ne);if(l){const ne=qe(l)?l.call(n):l;Reflect.ownKeys(ne).forEach(G=>{k_(G,ne[G])})}u&&Mf(u,t,"c");function Q(ne,G){We(G)?G.forEach(_e=>ne(_e.bind(n))):G&&ne(G.bind(n))}if(Q(j_,f),Q(ro,h),Q(Y_,p),Q(K_,g),Q($_,v),Q(X_,m),Q(tv,I),Q(ev,R),Q(Q_,L),Q(Ua,S),Q(Z_,_),Q(J_,E),We(M))if(M.length){const ne=t.exposed||(t.exposed={});M.forEach(G=>{Object.defineProperty(ne,G,{get:()=>n[G],set:_e=>n[G]=_e,enumerable:!0})})}else t.exposed||(t.exposed={});O&&t.render===Hn&&(t.render=O),C!=null&&(t.inheritAttrs=C),J&&(t.components=J),$&&(t.directives=$),E&&Np(t)}function sv(t,e,n=Hn){We(t)&&(t=dc(t));for(const i in t){const r=t[i];let s;dt(r)?"default"in r?s=Jo(r.from||i,r.default,!0):s=Jo(r.from||i):s=Jo(r),Ht(s)?Object.defineProperty(e,i,{enumerable:!0,configurable:!0,get:()=>s.value,set:o=>s.value=o}):e[i]=s}}function Mf(t,e,n){Pn(We(t)?t.map(i=>i.bind(e.proxy)):t.bind(e.proxy),e,n)}function Bp(t,e,n,i){let r=i.includes(".")?Up(n,i):()=>n[i];if(Et(t)){const s=e[t];qe(s)&&Gr(r,s)}else if(qe(t))Gr(r,t.bind(n));else if(dt(t))if(We(t))t.forEach(s=>Bp(s,e,n,i));else{const s=qe(t.handler)?t.handler.bind(n):e[t.handler];qe(s)&&Gr(r,s,t)}}function kp(t){const e=t.type,{mixins:n,extends:i}=e,{mixins:r,optionsCache:s,config:{optionMergeStrategies:o}}=t.appContext,a=s.get(e);let l;return a?l=a:!r.length&&!n&&!i?l=e:(l={},r.length&&r.forEach(c=>_a(l,c,o,!0)),_a(l,e,o)),dt(e)&&s.set(e,l),l}function _a(t,e,n,i=!1){const{mixins:r,extends:s}=e;s&&_a(t,s,n,!0),r&&r.forEach(o=>_a(t,o,n,!0));for(const o in e)if(!(i&&o==="expose")){const a=ov[o]||n&&n[o];t[o]=a?a(t[o],e[o]):e[o]}return t}const ov={data:Ef,props:bf,emits:bf,methods:Ps,computed:Ps,beforeCreate:Xt,created:Xt,beforeMount:Xt,mounted:Xt,beforeUpdate:Xt,updated:Xt,beforeDestroy:Xt,beforeUnmount:Xt,destroyed:Xt,unmounted:Xt,activated:Xt,deactivated:Xt,errorCaptured:Xt,serverPrefetch:Xt,components:Ps,directives:Ps,watch:lv,provide:Ef,inject:av};function Ef(t,e){return e?t?function(){return Ot(qe(t)?t.call(this,this):t,qe(e)?e.call(this,this):e)}:e:t}function av(t,e){return Ps(dc(t),dc(e))}function dc(t){if(We(t)){const e={};for(let n=0;n<t.length;n++)e[t[n]]=t[n];return e}return t}function Xt(t,e){return t?[...new Set([].concat(t,e))]:e}function Ps(t,e){return t?Ot(Object.create(null),t,e):e}function bf(t,e){return t?We(t)&&We(e)?[...new Set([...t,...e])]:Ot(Object.create(null),Sf(t),Sf(e??{})):e}function lv(t,e){if(!t)return e;if(!e)return t;const n=Ot(Object.create(null),t);for(const i in e)n[i]=Xt(t[i],e[i]);return n}function zp(){return{app:null,config:{isNativeTag:ep,performance:!1,globalProperties:{},optionMergeStrategies:{},errorHandler:void 0,warnHandler:void 0,compilerOptions:{}},mixins:[],components:{},directives:{},provides:Object.create(null),optionsCache:new WeakMap,propsCache:new WeakMap,emitsCache:new WeakMap}}let cv=0;function uv(t,e){return function(i,r=null){qe(i)||(i=Ot({},i)),r!=null&&!dt(r)&&(r=null);const s=zp(),o=new WeakSet,a=[];let l=!1;const c=s.app={_uid:cv++,_component:i,_props:r,_container:null,_context:s,_instance:null,version:Vv,get config(){return s.config},set config(u){},use(u,...f){return o.has(u)||(u&&qe(u.install)?(o.add(u),u.install(c,...f)):qe(u)&&(o.add(u),u(c,...f))),c},mixin(u){return s.mixins.includes(u)||s.mixins.push(u),c},component(u,f){return f?(s.components[u]=f,c):s.components[u]},directive(u,f){return f?(s.directives[u]=f,c):s.directives[u]},mount(u,f,h){if(!l){const p=c._ceVNode||it(i,r);return p.appContext=s,h===!0?h="svg":h===!1&&(h=void 0),t(p,u,h),l=!0,c._container=u,u.__vue_app__=c,Fa(p.component)}},onUnmount(u){a.push(u)},unmount(){l&&(Pn(a,c._instance,16),t(null,c._container),delete c._container.__vue_app__)},provide(u,f){return s.provides[u]=f,c},runWithContext(u){const f=Wr;Wr=c;try{return u()}finally{Wr=f}}};return c}}let Wr=null;const fv=(t,e)=>e==="modelValue"||e==="model-value"?t.modelModifiers:t[`${e}Modifiers`]||t[`${wn(e)}Modifiers`]||t[`${Wi(e)}Modifiers`];function dv(t,e,...n){if(t.isUnmounted)return;const i=t.vnode.props||ht;let r=n;const s=e.startsWith("update:"),o=s&&fv(i,e.slice(7));o&&(o.trim&&(r=n.map(u=>Et(u)?u.trim():u)),o.number&&(r=r.map(no)));let a,l=i[a=Ja(e)]||i[a=Ja(wn(e))];!l&&s&&(l=i[a=Ja(Wi(e))]),l&&Pn(l,t,6,r);const c=i[a+"Once"];if(c){if(!t.emitted)t.emitted={};else if(t.emitted[a])return;t.emitted[a]=!0,Pn(c,t,6,r)}}const hv=new WeakMap;function Hp(t,e,n=!1){const i=n?hv:e.emitsCache,r=i.get(t);if(r!==void 0)return r;const s=t.emits;let o={},a=!1;if(!qe(t)){const l=c=>{const u=Hp(c,e,!0);u&&(a=!0,Ot(o,u))};!n&&e.mixins.length&&e.mixins.forEach(l),t.extends&&l(t.extends),t.mixins&&t.mixins.forEach(l)}return!s&&!a?(dt(t)&&i.set(t,null),null):(We(s)?s.forEach(l=>o[l]=null):Ot(o,s),dt(t)&&i.set(t,o),o)}function Oa(t,e){return!t||!wa(e)?!1:(e=e.slice(2),e=e==="Once"?e:e.replace(/Once$/,""),tt(t,e[0].toLowerCase()+e.slice(1))||tt(t,Wi(e))||tt(t,e))}function Tf(t){const{type:e,vnode:n,proxy:i,withProxy:r,propsOptions:[s],slots:o,attrs:a,emit:l,render:c,renderCache:u,props:f,data:h,setupState:p,ctx:g,inheritAttrs:v}=t,m=ma(t);let d,S;try{if(n.shapeFlag&4){const _=r||i,O=_;d=Nn(c.call(O,_,u,f,p,h,g)),S=a}else{const _=e;d=Nn(_.length>1?_(f,{attrs:a,slots:o,emit:l}):_(f,null)),S=e.props?a:pv(a)}}catch(_){hr.length=0,Da(_,t,1),d=it(Ln)}let y=d;if(S&&v!==!1){const _=Object.keys(S),{shapeFlag:O}=y;_.length&&O&7&&(s&&_.some(Aa)&&(S=mv(S,s)),y=Kr(y,S,!1,!0))}if(n.dirs&&(y=Kr(y,null,!1,!0),y.dirs=y.dirs?y.dirs.concat(n.dirs):n.dirs),n.transition){const _=Ia(y.type)&&Op(y)||y;Bs(_,n.transition)}return d=y,ma(m),d}function Vp(t,e=!0){let n;for(let i=0;i<t.length;i++){const r=t[i];if(Au(r)){if(r.type!==Ln||r.children==="v-if"){if(n)return;n=r}}else return}return n}const pv=t=>{let e;for(const n in t)(n==="class"||n==="style"||wa(n))&&((e||(e={}))[n]=t[n]);return e},mv=(t,e)=>{const n={};for(const i in t)(!Aa(i)||!(i.slice(9)in e))&&(n[i]=t[i]);return n};function gv(t,e,n){const{props:i,children:r,component:s}=t,{props:o,children:a,patchFlag:l}=e,c=s.emitsOptions;if(e.dirs||e.transition)return!0;if(n&&l>=0){if(l&1024)return!0;if(l&16)return i?wf(i,o,c):!!o;if(l&8){const u=e.dynamicProps;for(let f=0;f<u.length;f++){const h=u[f];if(Gp(o,i,h)&&!Oa(c,h))return!0}}}else return(r||a)&&(!a||!a.$stable)?!0:i===o?!1:i?o?wf(i,o,c):!0:!!o;return!1}function wf(t,e,n){const i=Object.keys(e);if(i.length!==Object.keys(t).length)return!0;for(let r=0;r<i.length;r++){const s=i[r];if(!tt(t,s)||Gp(e,t,s)&&!Oa(n,s))return!0}return!1}function Gp(t,e,n){const i=t[n],r=e[n];return n==="style"&&dt(i)&&dt(r)?!Bi(i,r):i!==r}function _v({vnode:t,parent:e,suspense:n},i){for(;e;){const r=e.subTree;if(r.suspense&&r.suspense.activeBranch===t&&(r.suspense.vnode.el=r.el=i,t=r),r===t)(t=e.vnode).el=i,e=e.parent;else break}n&&n.activeBranch===t&&(n.vnode.el=i)}const Wp={},$p=()=>Object.create(Wp),Xp=t=>Object.getPrototypeOf(t)===Wp;function vv(t,e,n,i=!1){const r={},s=$p();t.propsDefaults=Object.create(null),qp(t,e,r,s);for(const o in t.propsOptions[0])o in r||(r[o]=void 0);n?t.props=i?r:T_(r):t.type.props?t.props=r:t.props=s,t.attrs=s}function xv(t,e,n,i){const{props:r,attrs:s,vnode:{patchFlag:o}}=t,a=st(r),[l]=t.propsOptions;let c=!1;if((i||o>0)&&!(o&16)){if(o&8){const u=t.vnode.dynamicProps;for(let f=0;f<u.length;f++){let h=u[f];if(Oa(t.emitsOptions,h))continue;const p=e[h];if(l)if(tt(s,h))p!==s[h]&&(s[h]=p,c=!0);else{const g=wn(h);r[g]=hc(l,a,g,p,t,!1)}else p!==s[h]&&(s[h]=p,c=!0)}}}else{qp(t,e,r,s)&&(c=!0);let u;for(const f in a)(!e||!tt(e,f)&&((u=Wi(f))===f||!tt(e,u)))&&(l?n&&(n[f]!==void 0||n[u]!==void 0)&&(r[f]=hc(l,a,f,void 0,t,!0)):delete r[f]);if(s!==a)for(const f in s)(!e||!tt(e,f))&&(delete s[f],c=!0)}c&&oi(t.attrs,"set","")}function qp(t,e,n,i){const[r,s]=t.propsOptions;let o=!1,a;if(e)for(let l in e){if(Us(l))continue;const c=e[l];let u;r&&tt(r,u=wn(l))?!s||!s.includes(u)?n[u]=c:(a||(a={}))[u]=c:Oa(t.emitsOptions,l)||(!(l in i)||c!==i[l])&&(i[l]=c,o=!0)}if(s){const l=st(n),c=a||ht;for(let u=0;u<s.length;u++){const f=s[u];n[f]=hc(r,l,f,c[f],t,!tt(c,f))}}return o}function hc(t,e,n,i,r,s){const o=t[n];if(o!=null){const a=tt(o,"default");if(a&&i===void 0){const l=o.default;if(o.type!==Function&&!o.skipFactory&&qe(l)){const{propsDefaults:c}=r;if(n in c)i=c[n];else{const u=so(r);i=c[n]=l.call(null,e),u()}}else i=l;r.ce&&r.ce._setProp(n,i)}o[0]&&(s&&!a?i=!1:o[1]&&(i===""||i===Wi(n))&&(i=!0))}return i}const yv=new WeakMap;function jp(t,e,n=!1){const i=n?yv:e.propsCache,r=i.get(t);if(r)return r;const s=t.props,o={},a=[];let l=!1;if(!qe(t)){const u=f=>{l=!0;const[h,p]=jp(f,e,!0);Ot(o,h),p&&a.push(...p)};!n&&e.mixins.length&&e.mixins.forEach(u),t.extends&&u(t.extends),t.mixins&&t.mixins.forEach(u)}if(!s&&!l)return dt(t)&&i.set(t,ar),ar;if(We(s))for(let u=0;u<s.length;u++){const f=wn(s[u]);Af(f)&&(o[f]=ht)}else if(s)for(const u in s){const f=wn(u);if(Af(f)){const h=s[u],p=o[f]=We(h)||qe(h)?{type:h}:Ot({},h),g=p.type;let v=!1,m=!0;if(We(g))for(let d=0;d<g.length;++d){const S=g[d],y=qe(S)&&S.name;if(y==="Boolean"){v=!0;break}else y==="String"&&(m=!1)}else v=qe(g)&&g.name==="Boolean";p[0]=v,p[1]=m,(v||tt(p,"default"))&&a.push(f)}}const c=[o,a];return dt(t)&&i.set(t,c),c}function Af(t){return t[0]!=="$"&&!Us(t)}const Tu=t=>t==="_"||t==="_ctx"||t==="$stable",wu=t=>We(t)?t.map(Nn):[Nn(t)],Sv=(t,e,n)=>{if(e._n)return e;const i=B_((...r)=>wu(e(...r)),n);return i._c=!1,i},Yp=(t,e,n)=>{const i=t._ctx;for(const r in t){if(Tu(r))continue;const s=t[r];if(qe(s))e[r]=Sv(r,s,i);else if(s!=null){const o=wu(s);e[r]=()=>o}}},Kp=(t,e)=>{const n=wu(e);t.slots.default=()=>n},Zp=(t,e,n)=>{for(const i in e)(n||!Tu(i))&&(t[i]=e[i])},Mv=(t,e,n)=>{const i=t.slots=$p();if(t.vnode.shapeFlag&32){const r=e._;r?(Zp(i,e,n),n&&sp(i,"_",r,!0)):Yp(e,i)}else e&&Kp(t,e)},Ev=(t,e,n)=>{const{vnode:i,slots:r}=t;let s=!0,o=ht;if(i.shapeFlag&32){const a=e._;a?n&&a===1?s=!1:Zp(r,e,n):(s=!e.$stable,Yp(e,r)),o=e}else e&&(Kp(t,e),o={default:1});if(s)for(const a in r)!Tu(a)&&o[a]==null&&delete r[a]},qt=Cv;function bv(t){return Tv(t)}function Tv(t,e){const n=Ca();n.__VUE__=!0;const{insert:i,remove:r,patchProp:s,createElement:o,createText:a,createComment:l,setText:c,setElementText:u,parentNode:f,nextSibling:h,setScopeId:p=Hn,insertStaticContent:g}=t,v=(w,D,V,A=null,ie=null,K=null,ae=void 0,j=null,oe=!!D.dynamicChildren)=>{if(w===D)return;w&&!_s(w,D)&&(A=ye(w),Be(w,ie,K,!0),w=null),D.patchFlag===-2&&(oe=!1,D.dynamicChildren=null),D.dynamicChildren&&w&&w.dynamicChildren&&w.dynamicChildren.hasOnce&&(D.dynamicChildren===ar&&(D.dynamicChildren=[]),D.dynamicChildren.hasOnce=!0);const{type:H,ref:b,shapeFlag:x}=D;switch(H){case Na:m(w,D,V,A);break;case Ln:d(w,D,V,A);break;case Qo:w==null&&S(D,V,A,ae);break;case Ge:J(w,D,V,A,ie,K,ae,j,oe);break;default:x&1?O(w,D,V,A,ie,K,ae,j,oe):x&6?$(w,D,V,A,ie,K,ae,j,oe):(x&64||x&128)&&H.process(w,D,V,A,ie,K,ae,j,oe,ke)}b!=null&&ie?ks(b,w&&w.ref,K,D||w,!D):b==null&&w&&w.ref!=null&&ks(w.ref,null,K,w,!0)},m=(w,D,V,A)=>{if(w==null)i(D.el=a(D.children),V,A);else{const ie=D.el=w.el;D.children!==w.children&&c(ie,D.children)}},d=(w,D,V,A)=>{w==null?i(D.el=l(D.children||""),V,A):D.el=w.el},S=(w,D,V,A)=>{[w.el,w.anchor]=g(w.children,D,V,A,w.el,w.anchor)},y=({el:w,anchor:D},V,A)=>{let ie;for(;w&&w!==D;)ie=h(w),i(w,V,A),w=ie;i(D,V,A)},_=({el:w,anchor:D})=>{let V;for(;w&&w!==D;)V=h(w),r(w),w=V;r(D)},O=(w,D,V,A,ie,K,ae,j,oe)=>{if(D.type==="svg"?ae="svg":D.type==="math"&&(ae="mathml"),w==null)R(D,V,A,ie,K,ae,j,oe);else{const H=w.el&&w.el._isVueCE?w.el:null;try{H&&H._beginPatch(),E(w,D,ie,K,ae,j,oe)}finally{H&&H._endPatch()}}},R=(w,D,V,A,ie,K,ae,j)=>{let oe,H;const{props:b,shapeFlag:x,transition:U,dirs:N}=w;if(oe=w.el=o(w.type,K,b&&b.is,b),x&8?u(oe,w.children):x&16&&I(w.children,oe,null,A,ie,ol(w,K),ae,j),N&&qi(w,null,A,"created"),L(oe,w,w.scopeId,ae,A),b){for(const X in b)X!=="value"&&!Us(X)&&s(oe,X,null,b[X],K,A);"value"in b&&s(oe,"value",null,b.value,K),(H=b.onVnodeBeforeMount)&&In(H,A,w)}N&&qi(w,null,A,"beforeMount");const W=wv(ie,U);W?U.beforeEnter(oe):U&&!U.persisted&&(oe[Rv]=!0),i(oe,D,V),((H=b&&b.onVnodeMounted)||W||N)&&qt(()=>{try{H&&In(H,A,w),W&&U.enter(oe),N&&qi(w,null,A,"mounted")}finally{}},ie)},L=(w,D,V,A,ie)=>{if(V&&p(w,V),A)for(let K=0;K<A.length;K++)p(w,A[K]);if(ie){let K=ie.subTree;if(D===K||em(K.type)&&(K.ssContent===D||K.ssFallback===D)){const ae=ie.vnode;L(w,ae,ae.scopeId,ae.slotScopeIds,ie.parent)}}},I=(w,D,V,A,ie,K,ae,j,oe=0)=>{for(let H=oe;H<w.length;H++){const b=w[H]=j?si(w[H]):Nn(w[H]);v(null,b,D,V,A,ie,K,ae,j)}},E=(w,D,V,A,ie,K,ae)=>{const j=D.el=w.el;let{patchFlag:oe,dynamicChildren:H,dirs:b}=D;oe|=w.patchFlag&16;const x=w.props||ht,U=D.props||ht;let N;if(V&&ji(V,!1),(N=U.onVnodeBeforeUpdate)&&In(N,V,D,w),b&&qi(D,w,V,"beforeUpdate"),V&&ji(V,!0),H&&(!w.dynamicChildren||w.dynamicChildren.length!==H.length)&&(oe=0,ae=!1,H=null),(x.innerHTML&&U.innerHTML==null||x.textContent&&U.textContent==null)&&u(j,""),H?M(w.dynamicChildren,H,j,V,A,ol(D,ie),K):ae||G(w,D,j,null,V,A,ol(D,ie),K,!1),oe>0){if(oe&16)C(j,x,U,V,ie);else if(oe&2&&x.class!==U.class&&s(j,"class",null,U.class,ie),oe&4&&s(j,"style",x.style,U.style,ie),oe&8){const W=D.dynamicProps;for(let X=0;X<W.length;X++){const me=W[X],he=x[me],xe=U[me];(xe!==he||me==="value")&&s(j,me,he,xe,ie,V)}}oe&1&&w.children!==D.children&&u(j,D.children)}else!ae&&H==null&&C(j,x,U,V,ie);((N=U.onVnodeUpdated)||b)&&qt(()=>{N&&In(N,V,D,w),b&&qi(D,w,V,"updated")},A)},M=(w,D,V,A,ie,K,ae)=>{for(let j=0;j<D.length;j++){const oe=w[j],H=D[j],b=oe.el||Vs(oe),x=b&&(oe.type===Ge||!_s(oe,H)||oe.shapeFlag&198)?f(b):V;v(oe,H,x,null,A,ie,K,ae,!0)}},C=(w,D,V,A,ie)=>{if(D!==V){if(D!==ht)for(const K in D)!Us(K)&&!(K in V)&&s(w,K,D[K],null,ie,A);for(const K in V){if(Us(K))continue;const ae=V[K],j=D[K];ae!==j&&K!=="value"&&s(w,K,j,ae,ie,A)}"value"in V&&s(w,"value",D.value,V.value,ie)}},J=(w,D,V,A,ie,K,ae,j,oe)=>{const H=D.el=w?w.el:a(""),b=D.anchor=w?w.anchor:a("");let{patchFlag:x,dynamicChildren:U,slotScopeIds:N}=D;N&&(j=j?j.concat(N):N),w==null?(i(H,V,A),i(b,V,A),I(D.children||[],V,b,ie,K,ae,j,oe)):x>0&&x&64&&U&&w.dynamicChildren&&w.dynamicChildren.length===U.length?(M(w.dynamicChildren,U,V,ie,K,ae,j),(D.key!=null||ie&&D===ie.subTree)&&Jp(w,D,!0)):G(w,D,V,b,ie,K,ae,j,oe)},$=(w,D,V,A,ie,K,ae,j,oe)=>{D.slotScopeIds=j,w==null?D.shapeFlag&512?ie.ctx.activate(D,V,A,ae,oe):le(D,V,A,ie,K,ae,oe):ce(w,D,oe)},le=(w,D,V,A,ie,K,ae)=>{const j=w.component=Ov(w,A,ie);if(bu(w)&&(j.ctx.renderer=ke),Fv(j,!1,ae),j.asyncDep){if(ie&&ie.registerDep(j,Q,ae,K),!w.el){const oe=j.subTree=it(Ln);d(null,oe,D,V),w.placeholder=oe.el}}else Q(j,w,D,V,ie,K,ae)},ce=(w,D,V)=>{const A=D.component=w.component;if(gv(w,D,V))if(A.asyncDep&&!A.asyncResolved){D.el=w.el,D.placeholder=w.placeholder,ne(A,D,V);return}else A.next=D,A.update();else D.el=w.el,D.placeholder=w.placeholder,A.vnode=D},Q=(w,D,V,A,ie,K,ae)=>{const j=()=>{if(w.isMounted){let{next:x,bu:U,u:N,parent:W,vnode:X}=w;{const de=Qp(w);if(de){x&&(x.el=X.el,ne(w,x,ae)),de.asyncDep.then(()=>{const be=()=>{w.job.flags&8||(ie&&ie.pendingBranch?qt(be,ie):H())};be.flags=48,qt(be,ie)});return}}let me=x,he;ji(w,!1),x?(x.el=X.el,ne(w,x,ae)):x=X,U&&Zo(U),(he=x.props&&x.props.onVnodeBeforeUpdate)&&In(he,W,x,X),ji(w,!0);const xe=Tf(w),ze=w.subTree;w.subTree=xe,v(ze,xe,f(ze.el||Vs(ze)),ye(ze),w,ie,K),x.el=xe.el,me===null&&_v(w,xe.el),N&&qt(N,ie),(he=x.props&&x.props.onVnodeUpdated)&&qt(()=>In(he,W,x,X),ie)}else{let x;const{el:U,props:N}=D,{bm:W,m:X,parent:me,root:he,type:xe}=w,ze=zs(D);ji(w,!1),W&&Zo(W),!ze&&(x=N&&N.onVnodeBeforeMount)&&In(x,me,D),ji(w,!0);{he.ce&&he.ce._hasShadowRoot()&&he.ce._injectChildStyle(xe,w.parent?w.parent.type:void 0);const de=w.subTree=Tf(w);v(null,de,V,A,w,ie,K),D.el=de.el}if(X&&qt(X,ie),!ze&&(x=N&&N.onVnodeMounted)){const de=D;qt(()=>In(x,me,de),ie)}(D.shapeFlag&256||me&&zs(me.vnode)&&me.vnode.shapeFlag&256)&&w.a&&qt(w.a,ie),w.isMounted=!0,D=V=A=null}};w.scope.on();const oe=w.effect=new fp(j);w.scope.off();const H=w.update=oe.run.bind(oe),b=w.job=oe.runIfDirty.bind(oe);b.i=w,b.id=w.uid,oe.scheduler=()=>Eu(b),ji(w,!0),H()},ne=(w,D,V)=>{D.component=w;const A=w.vnode.props;w.vnode=D,w.next=null,xv(w,D.props,A,V),Ev(w,D.children,V),$n(),Cp(w),Xn()},G=(w,D,V,A,ie,K,ae,j,oe=!1)=>{const H=w&&w.children,b=w?w.shapeFlag:0,x=D.children,{patchFlag:U,shapeFlag:N}=D;if(U>0){if(U&128){Se(H,x,V,A,ie,K,ae,j,oe);return}else if(U&256){_e(H,x,V,A,ie,K,ae,j,oe);return}}N&8?(b&16&&we(H,ie,K),x!==H&&u(V,x)):b&16?N&16?Se(H,x,V,A,ie,K,ae,j,oe):we(H,ie,K,!0):(b&8&&u(V,""),N&16&&I(x,V,A,ie,K,ae,j,oe))},_e=(w,D,V,A,ie,K,ae,j,oe)=>{w=w||ar,D=D||ar;const H=w.length,b=D.length,x=Math.min(H,b);let U;for(U=0;U<x;U++){const N=D[U]=oe?si(D[U]):Nn(D[U]);v(w[U],N,V,null,ie,K,ae,j,oe)}H>b?we(w,ie,K,!0,!1,x):I(D,V,A,ie,K,ae,j,oe,x)},Se=(w,D,V,A,ie,K,ae,j,oe)=>{let H=0;const b=D.length;let x=w.length-1,U=b-1;for(;H<=x&&H<=U;){const N=w[H],W=D[H]=oe?si(D[H]):Nn(D[H]);if(_s(N,W))v(N,W,V,null,ie,K,ae,j,oe);else break;H++}for(;H<=x&&H<=U;){const N=w[x],W=D[U]=oe?si(D[U]):Nn(D[U]);if(_s(N,W))v(N,W,V,null,ie,K,ae,j,oe);else break;x--,U--}if(H>x){if(H<=U){const N=U+1,W=N<b?D[N].el:A;for(;H<=U;)v(null,D[H]=oe?si(D[H]):Nn(D[H]),V,W,ie,K,ae,j,oe),H++}}else if(H>U)for(;H<=x;)Be(w[H],ie,K,!0),H++;else{const N=H,W=H,X=new Map;for(H=W;H<=U;H++){const De=D[H]=oe?si(D[H]):Nn(D[H]);De.key!=null&&X.set(De.key,H)}let me,he=0;const xe=U-W+1;let ze=!1,de=0;const be=new Array(xe);for(H=0;H<xe;H++)be[H]=0;for(H=N;H<=x;H++){const De=w[H];if(he>=xe){Be(De,ie,K,!0);continue}let Ee;if(De.key!=null)Ee=X.get(De.key);else for(me=W;me<=U;me++)if(be[me-W]===0&&_s(De,D[me])){Ee=me;break}Ee===void 0?Be(De,ie,K,!0):(be[Ee-W]=H+1,Ee>=de?de=Ee:ze=!0,v(De,D[Ee],V,null,ie,K,ae,j,oe),he++)}const He=ze?Av(be):ar;for(me=He.length-1,H=xe-1;H>=0;H--){const De=W+H,Ee=D[De],et=D[De+1],Xe=De+1<b?et.el||Vs(et):A;be[H]===0?v(null,Ee,V,Xe,ie,K,ae,j,oe):ze&&(me<0||H!==He[me]?Le(Ee,V,Xe,2):me--)}}},Le=(w,D,V,A,ie=null)=>{const{el:K,type:ae,transition:j,children:oe,shapeFlag:H}=w;if(H&6){Le(w.component.subTree,D,V,A);return}if(H&128){w.suspense.move(D,V,A);return}if(H&64){ae.move(w,D,V,ke);return}if(ae===Ge){i(K,D,V);for(let x=0;x<oe.length;x++)Le(oe[x],D,V,A);i(w.anchor,D,V);return}if(ae===Qo){y(w,D,V);return}if(A!==2&&H&1&&j)if(A===0)j.persisted&&!K[rl]?i(K,D,V):(j.beforeEnter(K),i(K,D,V),qt(()=>j.enter(K),ie));else{const{leave:x,delayLeave:U,afterLeave:N}=j,W=()=>{w.ctx.isUnmounted?r(K):i(K,D,V)},X=()=>{const me=K._isLeaving||!!K[rl];K._isLeaving&&K[rl](!0),j.persisted&&!me?W():x(K,()=>{W(),N&&N()})};U?U(K,W,X):X()}else i(K,D,V)},Be=(w,D,V,A=!1,ie=!1)=>{const{type:K,props:ae,ref:j,children:oe,dynamicChildren:H,shapeFlag:b,patchFlag:x,dirs:U,cacheIndex:N,memo:W}=w;if((x===-2||H&&H.hasOnce)&&(ie=!1),j!=null&&($n(),ks(j,null,V,w,!0),Xn()),N!=null&&(!w.ctx||w.ctx===D)&&(D.renderCache[N]=void 0),b&256&&D.ctx.deactivate(w))return;const X=b&1&&U,me=!zs(w);let he;if(me&&(he=ae&&ae.onVnodeBeforeUnmount)&&In(he,D,w),b&6)pe(w.component,V,A);else{if(b&128){w.suspense.unmount(V,A);return}X&&qi(w,null,D,"beforeUnmount"),b&64?w.type.remove(w,D,V,ke,A):H&&!H.hasOnce&&(K!==Ge||x>0&&x&64)?we(H,D,V,!1,!0):(K===Ge&&x&384||!ie&&b&16)&&we(oe,D,V),A&&Je(w)}const xe=W!=null&&N==null;(me&&(he=ae&&ae.onVnodeUnmounted)||X||xe)&&qt(()=>{he&&In(he,D,w),X&&qi(w,null,D,"unmounted"),xe&&(w.el=null)},V)},Je=w=>{const{type:D,el:V,anchor:A,transition:ie}=w,K=D===Ge;if(K&&!ie){te(V,A);return}if(D===Qo){_(w),ie&&!ie.persisted&&ie.afterLeave&&ie.afterLeave();return}const ae=K?cc(w):w,j=()=>{K?f(V)&&te(V,A):r(V),ie&&!ie.persisted&&ie.afterLeave&&ie.afterLeave()};if(ae&&ae.shapeFlag&1&&ie&&!ie.persisted){const{leave:oe,delayLeave:H}=ie,b=ae.el,x=()=>oe(b,j);H?H(b,j,x):x()}else j()},te=(w,D)=>{let V;for(;w!==D;)V=h(w),r(w),w=V;r(D)},pe=(w,D,V)=>{const{bum:A,scope:ie,job:K,subTree:ae,um:j,m:oe,a:H}=w;Rf(oe),Rf(H),A&&Zo(A),ie.stop(),K?(K.flags|=8,Be(ae,w,D,V)):ae&&(ae.transition=w.vnode.transition,Be(ae,w,D,V)),j&&qt(j,D);const b=()=>{w.isUnmounted=!0};b.flags=16,qt(b,D)},we=(w,D,V,A=!1,ie=!1,K=0)=>{for(let ae=K;ae<w.length;ae++)Be(w[ae],D,V,A,ie)},ye=w=>{if(w.shapeFlag&6)return ye(w.component.subTree);if(w.shapeFlag&128)return w.suspense.next();const D=h(w.anchor||w.el),V=D&&D[G_];return V?h(V):D},Fe=(w,D,V)=>{const A=w&&D._vnode?void 0:w&&w.component?w.component.uid:Uv();F_(()=>{w==null?D._vnode&&Be(D._vnode,null,null,!0):v(D._vnode||null,w,D,null,null,null,V),D._vnode=w},A)},ke={p:v,um:Be,m:Le,r:Je,mt:le,mc:I,pc:G,pbc:M,n:ye,o:t};return{render:Fe,hydrate:void 0,createApp:uv(Fe)}}function ol({type:t,props:e},n){return n==="svg"&&t==="foreignObject"||n==="mathml"&&t==="annotation-xml"&&e&&e.encoding&&e.encoding.includes("html")?void 0:n}function ji({effect:t,job:e},n){n?(t.flags|=32,e.flags|=4):(t.flags&=-33,e.flags&=-5)}function wv(t,e){return(!t||t&&!t.pendingBranch)&&e&&!e.persisted}function Jp(t,e,n=!1){const i=t.children,r=e.children;if(We(i)&&We(r))for(let s=0;s<i.length;s++){const o=i[s];let a=r[s];a.shapeFlag&1&&!a.dynamicChildren&&((a.patchFlag<=0||a.patchFlag===32)&&(a=r[s]=si(r[s]),a.el=o.el),!n&&a.patchFlag!==-2&&Jp(o,a)),a.type===Na&&(a.patchFlag===-1&&(a=r[s]=si(a)),a.el=o.el),a.type===Ln&&!a.el&&(a.el=o.el)}}function Av(t){const e=t.slice(),n=[0];let i,r,s,o,a;const l=t.length;for(i=0;i<l;i++){const c=t[i];if(c!==0){if(r=n[n.length-1],t[r]<c){e[i]=r,n.push(i);continue}for(s=0,o=n.length-1;s<o;)a=s+o>>1,t[n[a]]<c?s=a+1:o=a;c<t[n[s]]&&(s>0&&(e[i]=n[s-1]),n[s]=i)}}for(s=n.length,o=n[s-1];s-- >0;)n[s]=o,o=e[o];return n}function Qp(t){const e=t.subTree.component;if(e)return e.asyncDep&&!e.asyncResolved?e:Qp(e)}function Rf(t){if(t)for(let e=0;e<t.length;e++)t[e].flags|=8}function Vs(t){if(t.placeholder)return t.placeholder;const e=t.component;if(e)return Vs(e.subTree);const n=t.suspense;return n&&n.activeBranch?Vs(n.activeBranch):null}const em=t=>t.__isSuspense,Rv=Symbol("_deferredEnter");function Cv(t,e){e&&e.pendingBranch?We(t)?e.effects.push(...t):e.effects.push(t):N_(t)}const Ge=Symbol.for("v-fgt"),Na=Symbol.for("v-txt"),Ln=Symbol.for("v-cmt"),Qo=Symbol.for("v-stc"),hr=[];let an=null;function ee(t=!1){hr.push(an=t?null:[])}function tm(){hr.pop(),an=hr[hr.length-1]||null}let qs=1;function Cf(t,e=!1){qs+=t,t<0&&an&&e&&(an.hasOnce=!0)}function nm(t){return t.dynamicChildren=qs>0?an||ar:null,tm(),qs>0&&an&&an.push(t),t}function se(t,e,n,i,r,s){return nm(F(t,e,n,i,r,s,!0))}function pn(t,e,n,i,r){return nm(it(t,e,n,i,r,!0))}function Au(t){return t?t.__v_isVNode===!0:!1}function _s(t,e){return t.type===e.type&&t.key===e.key}const im=({key:t})=>t??null,ea=({ref:t,ref_key:e,ref_for:n})=>(typeof t=="number"&&(t=""+t),t!=null?Et(t)||Ht(t)||qe(t)?{i:gn,r:t,k:e,f:!!n}:t:null);function F(t,e=null,n=null,i=0,r=null,s=t===Ge?0:1,o=!1,a=!1){const l={__v_isVNode:!0,__v_skip:!0,type:t,props:e,key:e&&im(e),ref:e&&ea(e),scopeId:Dp,slotScopeIds:null,children:n,component:null,suspense:null,ssContent:null,ssFallback:null,dirs:null,transition:null,el:null,anchor:null,target:null,targetStart:null,targetAnchor:null,staticCount:0,shapeFlag:s,patchFlag:i,dynamicProps:r,dynamicChildren:null,appContext:null,ctx:gn};return a?(va(l,n),s&128&&t.normalize(l)):n&&(l.shapeFlag|=Et(n)?8:16),qs>0&&!o&&an&&(l.patchFlag>0||s&6)&&l.patchFlag!==32&&an.push(l),l}const it=Pv;function Pv(t,e=null,n=null,i=0,r=null,s=!1){if((!t||t===nv)&&(t=Ln),Au(t)){const a=Kr(t,e,!0);return n&&va(a,n),qs>0&&!s&&an&&(a.shapeFlag&6?an[an.indexOf(t)]=a:an.push(a)),a.patchFlag=-2,a}if(Hv(t)&&(t=t.__vccOpts),e){e=Lv(e);let{class:a,style:l}=e;a&&!Et(a)&&(e.class=Rt(a)),dt(l)&&(Mu(l)&&!We(l)&&(l=Ot({},l)),e.style=ss(l))}const o=Et(t)?1:em(t)?128:Ia(t)?64:dt(t)?4:qe(t)?2:0;return F(t,e,n,i,r,o,s,!0)}function Lv(t){return t?Mu(t)?Ot({},t):Xp(t)?Ot({},t[cm]||t):t:null}function Kr(t,e,n=!1,i=!1){const{props:r,ref:s,patchFlag:o,children:a,transition:l}=t,c=e?Dv(r||{},e):r,u={__v_isVNode:!0,__v_skip:!0,type:t.type,props:c,key:c&&im(c),ref:e&&e.ref?n&&s?We(s)?s.concat(ea(e)):[s,ea(e)]:ea(e):s,scopeId:t.scopeId,slotScopeIds:t.slotScopeIds,children:a,target:t.target,targetStart:t.targetStart,targetAnchor:t.targetAnchor,staticCount:t.staticCount,shapeFlag:t.shapeFlag,patchFlag:e&&t.type!==Ge?o===-1?16:o|16:o,dynamicProps:t.dynamicProps,dynamicChildren:t.dynamicChildren,appContext:t.appContext,dirs:t.dirs,transition:l,component:t.component,suspense:t.suspense,ssContent:t.ssContent&&Kr(t.ssContent),ssFallback:t.ssFallback&&Kr(t.ssFallback),placeholder:t.placeholder,el:t.el,anchor:t.anchor,ctx:t.ctx,ce:t.ce,cacheIndex:t.cacheIndex};return l&&i&&Bs(u,l.clone(u)),u}function rm(t=" ",e=0){return it(Na,null,t,e)}function sm(t,e){const n=it(Qo,null,t);return n.staticCount=e,n}function Ut(t="",e=!1){return e?(ee(),pn(Ln,null,t)):it(Ln,null,t)}function Nn(t){return t==null||typeof t=="boolean"?it(Ln):We(t)?it(Ge,null,t.slice()):Au(t)?si(t):it(Na,null,String(t))}function si(t){return t.el===null&&t.patchFlag!==-1||t.memo?t:Kr(t)}function va(t,e){let n=0;const{shapeFlag:i}=t;if(e==null)e=null;else if(We(e))n=16;else if(typeof e=="object")if(i&65){const r=e.default;r&&(r._c&&(r._d=!1),va(t,r()),r._c&&(r._d=!0));return}else{n=32;const r=e._;!r&&!Xp(e)?e._ctx=gn:r===3&&gn&&(gn.slots._===1?e._=1:(e._=2,t.patchFlag|=1024))}else if(qe(e)){if(i&65){va(t,{default:e});return}e={default:e,_ctx:gn},n=32}else e=String(e),i&64?(n=16,e=[rm(e)]):n=8;t.children=e,t.shapeFlag|=n}function Dv(...t){const e={};for(let n=0;n<t.length;n++){const i=t[n];for(const r in i)if(r==="class")e.class!==i.class&&(e.class=Rt([e.class,i.class]));else if(r==="style")e.style=ss([e.style,i.style]);else if(wa(r)){const s=e[r],o=i[r];o&&s!==o&&!(We(s)&&s.includes(o))?e[r]=s?[].concat(s,o):o:o==null&&s==null&&!Aa(r)&&(e[r]=o)}else r!==""&&(e[r]=i[r])}return e}function In(t,e,n,i=null){Pn(t,e,7,[n,i])}const Iv=zp();let om=0;function Uv(){return om}function Ov(t,e,n){const i=t.type,r=(e?e.appContext:t.appContext)||Iv,s={uid:om++,vnode:t,type:i,parent:e,appContext:r,root:null,next:null,subTree:null,effect:null,update:null,job:null,scope:new cp(!0),render:null,proxy:null,exposed:null,exposeProxy:null,withProxy:null,provides:e?e.provides:Object.create(r.provides),ids:e?e.ids:["",0,0],accessCache:null,renderCache:[],components:null,directives:null,propsOptions:jp(i,r),emitsOptions:Hp(i,r),emit:null,emitted:null,propsDefaults:ht,inheritAttrs:i.inheritAttrs,ctx:ht,data:ht,props:ht,attrs:ht,slots:ht,refs:ht,setupState:ht,setupContext:null,suspense:n,suspenseId:n?n.pendingId:0,asyncDep:null,asyncResolved:!1,isMounted:!1,isUnmounted:!1,isDeactivated:!1,bc:null,c:null,bm:null,m:null,bu:null,u:null,um:null,bum:null,da:null,a:null,rtg:null,rtc:null,ec:null,sp:null};return s.ctx={_:s},s.root=e?e.root:s,s.emit=dv.bind(null,s),t.ce&&t.ce(s),s}let Kt=null;const Nv=()=>Kt||gn;let xa,js;{const t=Ca(),e=(n,i)=>{let r;return(r=t[n])||(r=t[n]=[]),r.push(i),s=>{r.length>1?r.forEach(o=>o(s)):r[0](s)}};xa=e("__VUE_INSTANCE_SETTERS__",n=>Kt=n),js=e("__VUE_SSR_SETTERS__",n=>Ys=n)}const so=t=>{const e=Kt;return xa(t),t.scope.on(),()=>{t.scope.off(),xa(e)}},Pf=()=>{Kt&&Kt.scope.off(),xa(null)};function am(t){return t.vnode.shapeFlag&4}let Ys=!1;function Fv(t,e=!1,n=!1){e&&js(e);const{props:i,children:r}=t.vnode,s=am(t);vv(t,i,s,e),Mv(t,r,n||e);const o=s?Bv(t,e):void 0;return e&&js(!1),o}function Bv(t,e){const n=t.type;t.accessCache=Object.create(null),t.proxy=new Proxy(t.ctx,iv);const{setup:i}=n;if(i){$n();const r=t.setupContext=i.length>1?zv(t):null,s=so(t),o=io(i,t,0,[t.props,r]),a=tp(o);if(Xn(),s(),(a||t.sp)&&!zs(t)&&Np(t),a){if(o.then(Pf,Pf),e)return o.then(l=>{js(!0);try{Lf(t,l,e)}finally{js(!1)}}).catch(l=>{Da(l,t,0,void 0,!0),t.ssrRender=(c,u)=>u("<!---->")});t.asyncDep=o}else Lf(t,o)}else lm(t)}function Lf(t,e,n){qe(e)?t.type.__ssrInlineRender?t.ssrRender=e:t.render=e:dt(e)&&(t.setupState=wp(e)),lm(t)}function lm(t,e,n){const i=t.type;t.render||(t.render=i.render||Hn);{const r=so(t);$n();try{rv(t)}finally{Xn(),r()}}}const cm=Symbol(),kv={get(t,e){return zt(t,"get",""),e===cm?t:t[e]}};function zv(t){const e=n=>{t.exposed=n||{}};return{attrs:new Proxy(t.attrs,kv),slots:t.slots,emit:t.emit,expose:e}}function Fa(t){return t.exposed?t.exposeProxy||(t.exposeProxy=new Proxy(wp(w_(t.exposed)),{get(e,n){if(n in e)return e[n];if(n in Hs)return Hs[n](t)},has(e,n){return n in e||n in Hs}})):t.proxy}function Hv(t){return qe(t)&&"__vccOpts"in t}const ot=(t,e)=>L_(t,e,Ys),Vv="3.5.47";/**
* @vue/runtime-dom v3.5.47
* (c) 2018-present Yuxi (Evan) You and Vue contributors
* @license MIT
**/let pc;const Df=typeof window<"u"&&window.trustedTypes;if(Df)try{pc=Df.createPolicy("vue",{createHTML:t=>t})}catch{}const um=pc?t=>pc.createHTML(t):t=>t,Gv="http://www.w3.org/2000/svg",Wv="http://www.w3.org/1998/Math/MathML",ii=typeof document<"u"?document:null,If=ii&&ii.createElement("template"),$v={insert:(t,e,n)=>{e.insertBefore(t,n||null)},remove:t=>{const e=t.parentNode;e&&e.removeChild(t)},createElement:(t,e,n,i)=>{const r=e==="svg"?ii.createElementNS(Gv,t):e==="mathml"?ii.createElementNS(Wv,t):n?ii.createElement(t,{is:n}):ii.createElement(t);return t==="select"&&i&&i.multiple!=null&&r.setAttribute("multiple",i.multiple),r},createText:t=>ii.createTextNode(t),createComment:t=>ii.createComment(t),setText:(t,e)=>{t.nodeValue=e},setElementText:(t,e)=>{t.textContent=e},parentNode:t=>t.parentNode,nextSibling:t=>t.nextSibling,querySelector:t=>ii.querySelector(t),setScopeId(t,e){t.setAttribute(e,"")},insertStaticContent(t,e,n,i,r,s){const o=n?n.previousSibling:e.lastChild;if(r&&(r===s||r.nextSibling))for(;e.insertBefore(r.cloneNode(!0),n),!(r===s||!(r=r.nextSibling)););else{If.innerHTML=um(i==="svg"?`<svg>${t}</svg>`:i==="mathml"?`<math>${t}</math>`:t);const a=If.content;if(i==="svg"||i==="mathml"){const l=a.firstChild;for(;l.firstChild;)a.appendChild(l.firstChild);a.removeChild(l)}e.insertBefore(a,n)}return[o?o.nextSibling:e.firstChild,n?n.previousSibling:e.lastChild]}},Xv=Symbol("_vtc");function qv(t,e,n){const i=t[Xv];i&&(e=(e?[e,...i]:[...i]).join(" ")),e==null?t.removeAttribute("class"):n?t.setAttribute("class",e):t.className=e}const Uf=Symbol("_vod"),jv=Symbol("_vsh"),Yv=Symbol(""),Kv=/(?:^|;)\s*display\s*:/;function Zv(t,e,n){const i=t.style,r=Et(n);let s=!1;if(n&&!r){if(e)if(Et(e))for(const o of e.split(";")){const a=o.slice(0,o.indexOf(":")).trim();n[a]==null&&Ls(i,a,"")}else for(const o in e)n[o]==null&&Ls(i,o,"");for(const o in n){o==="display"&&(s=!0);const a=n[o];a!=null?Qv(t,o,!Et(e)&&e?e[o]:void 0,a)||Ls(i,o,a):Ls(i,o,"")}}else if(r){if(e!==n){const o=i[Yv];o&&(n+=";"+o),i.cssText=n,s=Kv.test(n)}}else e&&t.removeAttribute("style");Uf in t&&((!r||e!==n)&&(t[Uf]=s?i.display:""),t[jv]&&(i.display="none"))}const yo=/\s*!important$/;function Ls(t,e,n){if(We(n))n.forEach(i=>Ls(t,e,i));else if(n==null&&(n=""),e.startsWith("--"))yo.test(n)?t.setProperty(e,n.replace(yo,""),"important"):t.setProperty(e,n);else{const i=Jv(t,e);yo.test(n)?t.setProperty(Wi(i),n.replace(yo,""),"important"):t[i]=n}}const Of=["Webkit","Moz","ms"],al={};function Jv(t,e){const n=al[e];if(n)return n;let i=wn(e);if(i!=="filter"&&i in t)return al[e]=i;i=rp(i);for(let r=0;r<Of.length;r++){const s=Of[r]+i;if(s in t)return al[e]=s}return e}function Qv(t,e,n,i){return t.tagName==="TEXTAREA"&&(e==="width"||e==="height")&&Et(i)&&n===i}const Nf="http://www.w3.org/1999/xlink";function Ff(t,e,n,i,r,s=i_(e)){i&&e.startsWith("xlink:")?n==null?t.removeAttributeNS(Nf,e.slice(6,e.length)):t.setAttributeNS(Nf,e,n):n==null||s&&!op(n)?t.removeAttribute(e):t.setAttribute(e,s?"":Wn(n)?String(n):n)}function Bf(t,e,n,i,r){if(e==="innerHTML"||e==="textContent"){n!=null&&(t[e]=e==="innerHTML"?um(n):n);return}const s=t.tagName;if(e==="value"&&s!=="PROGRESS"&&!s.includes("-")){const a=s==="OPTION"?t.getAttribute("value")||"":t.value,l=n==null?t.type==="checkbox"?"on":"":String(n);(a!==l||!("_value"in t))&&(t.value=l),n==null&&t.removeAttribute(e),t._value=n;return}let o=!1;if(n===""||n==null){const a=typeof t[e];a==="boolean"?n=op(n):n==null&&a==="string"?(n="",o=!0):a==="number"&&(n=0,o=!0)}try{t[e]=n}catch{}o&&t.removeAttribute(r||e)}function rr(t,e,n,i){t.addEventListener(e,n,i)}function ex(t,e,n,i){t.removeEventListener(e,n,i)}const kf=Symbol("_vei");function tx(t,e,n,i,r=null){const s=t[kf]||(t[kf]={}),o=s[e];if(i&&o)o.value=i;else{const[a,l]=rx(e);if(i){const c=s[e]=ax(i,r);rr(t,a,c,l)}else o&&(ex(t,a,o,l),s[e]=void 0)}}const nx=/(Once|Passive|Capture)$/,ix=/^on:?(?:Once|Passive|Capture)$/;function rx(t){let e,n;for(;(n=t.match(nx))&&!ix.test(t);)e||(e={}),t=t.slice(0,t.length-n[1].length),e[n[1].toLowerCase()]=!0;return[t[2]===":"?t.slice(3):Wi(t.slice(2)),e]}let ll=0;const sx=Promise.resolve(),ox=()=>ll||(sx.then(()=>ll=0),ll=Date.now());function ax(t,e){const n=i=>{if(!i._vts)i._vts=Date.now();else if(i._vts<=n.attached)return;const r=n.value;if(We(r)){const s=i.stopImmediatePropagation;i.stopImmediatePropagation=()=>{s.call(i),i._stopped=!0};const o=r.slice(),a=[i];for(let l=0;l<o.length&&!i._stopped;l++){const c=o[l];c&&Pn(c,e,5,a)}}else Pn(r,e,5,[i])};return n.value=t,n.attached=ox(),n}const zf=t=>t.charCodeAt(0)===111&&t.charCodeAt(1)===110&&t.charCodeAt(2)>96&&t.charCodeAt(2)<123,lx=(t,e,n,i,r,s)=>{const o=r==="svg";e==="class"?qv(t,i,o):e==="style"?Zv(t,n,i):wa(e)?Aa(e)||tx(t,e,n,i,s):(e[0]==="."?(e=e.slice(1),!0):e[0]==="^"?(e=e.slice(1),!1):cx(t,e,i,o))?(Bf(t,e,i),!t.tagName.includes("-")&&(e==="value"||e==="checked"||e==="selected")&&Ff(t,e,i,o,s,e!=="value")):t._isVueCE&&(ux(t,e)||t._def.__asyncLoader&&(/[A-Z]/.test(e)||!Et(i)))?Bf(t,wn(e),i,s,e):(e==="true-value"?t._trueValue=i:e==="false-value"&&(t._falseValue=i),Ff(t,e,i,o))};function cx(t,e,n,i){if(i)return!!(e==="innerHTML"||e==="textContent"||e in t&&zf(e)&&qe(n));if(e==="spellcheck"||e==="draggable"||e==="translate"||e==="autocorrect"||e==="sandbox"&&t.tagName==="IFRAME"||e==="form"||e==="list"&&t.tagName==="INPUT"||e==="type"&&t.tagName==="TEXTAREA")return!1;if(e==="width"||e==="height"){const r=t.tagName;if(r==="IMG"||r==="VIDEO"||r==="CANVAS"||r==="SOURCE")return!1}return zf(e)&&Et(n)?!1:e in t}function ux(t,e){const n=t._def.props;if(!n)return!1;const i=wn(e);return Array.isArray(n)?n.some(r=>wn(r)===i):Object.keys(n).some(r=>wn(r)===i)}const ya=t=>{const e=t.props["onUpdate:modelValue"]||!1;return We(e)?n=>Zo(e,n):e};function fx(t){t.target.composing=!0}function Hf(t){const e=t.target;e.composing&&(e.composing=!1,e.dispatchEvent(new Event("input")))}const lr=Symbol("_assign"),So=Symbol("_initialValue");function cl(t,e,n){return e&&(t=t.trim()),n&&(t=no(t)),t}const fm={created(t,{modifiers:{lazy:e,trim:n,number:i}},r){t.parentNode&&(t.type==="text"?t[So]=t.defaultValue.replace(/[\r\n]/g,""):t.type==="textarea"&&(t[So]=t.defaultValue.replace(/\r\n?/g,`
`))),t[lr]=ya(r);const s=i||r.props&&r.props.type==="number";rr(t,e?"change":"input",o=>{o.target.composing||t[lr](cl(t.value,n,s))}),(n||s)&&rr(t,"change",()=>{t.value=cl(t.value,n,s)}),e||(rr(t,"compositionstart",fx),rr(t,"compositionend",Hf),rr(t,"change",Hf))},mounted(t,{value:e,modifiers:{trim:n,number:i}}){const r=e??"",s=t[So];delete t[So],s!==void 0&&(t.type==="text"||t.type==="textarea")&&t.value!==s?t[lr](cl(t.value,n,i)):t.value=r},beforeUpdate(t,{value:e,oldValue:n,modifiers:{lazy:i,trim:r,number:s}},o){if(t[lr]=ya(o),t.composing)return;const a=(s||t.type==="number")&&!/^0\d/.test(t.value)?no(t.value):t.value,l=e??"";if(a===l)return;const c=t.getRootNode();(c instanceof Document||c instanceof ShadowRoot)&&c.activeElement===t&&t.type!=="range"&&(i&&e===n||r&&t.value.trim()===l)||(t.value=l)}},dx={deep:!0,created(t,{value:e,modifiers:{number:n}},i){t._modelValue=e,rr(t,"change",()=>{const r=Array.prototype.filter.call(t.options,l=>l.selected).map(l=>n?no(Sa(l)):Sa(l)),s=t.multiple,o=s?mr(t._modelValue)?new Set(r):r:r[0],a=t._pendingValue=[s,s?We(o)?r.slice():r:o];try{t[lr](o)}finally{Fs(()=>{t._pendingValue===a&&(t._pendingValue=void 0)})}}),t[lr]=ya(i)},mounted(t,{value:e,modifiers:{number:n}}){Vf(t,e,n)},beforeUpdate(t,{value:e},n){t._modelValue=e,t[lr]=ya(n)},updated(t,{value:e,modifiers:{number:n}}){const i=t._pendingValue;t._pendingValue=void 0,(!i||i[0]!==t.multiple||!hx(e,i[1],i[0]))&&Vf(t,e,n)}};function hx(t,e,n){if(!n||We(t))return Bi(t,e);if(mr(t)){if(t.size!==e.length)return!1;for(const i of e)if(!t.has(i))return!1;return!0}return!1}function Vf(t,e,n=!1){const i=t.multiple,r=We(e);if(!(i&&!r&&!mr(e))){for(let s=0,o=t.options.length;s<o;s++){const a=t.options[s],l=Sa(a);if(i)if(r){const c=typeof l;c==="string"||c==="number"?a.selected=e.some(u=>String(u)===String(l)):a.selected=o_(e,l)>-1}else a.selected=e.has(l)||n&&typeof l=="string"&&e.has(no(l));else if(Bi(Sa(a),e)){t.selectedIndex!==s&&(t.selectedIndex=s);return}}!i&&t.selectedIndex!==-1&&(t.selectedIndex=-1)}}function Sa(t){return"_value"in t?t._value:t.value}const px=["ctrl","shift","alt","meta"],mx={stop:t=>t.stopPropagation(),prevent:t=>t.preventDefault(),self:t=>t.target!==t.currentTarget,ctrl:t=>!t.ctrlKey,shift:t=>!t.shiftKey,alt:t=>!t.altKey,meta:t=>!t.metaKey,left:t=>"button"in t&&t.button!==0,middle:t=>"button"in t&&t.button!==1,right:t=>"button"in t&&t.button!==2,exact:(t,e)=>px.some(n=>t[`${n}Key`]&&!e.includes(n))},Ru=(t,e)=>{if(!t)return t;const n=t._withMods||(t._withMods={}),i=e.join(".");return n[i]||(n[i]=((r,...s)=>{for(let o=0;o<e.length;o++){const a=mx[e[o]];if(a&&a(r,e))return}return t(r,...s)}))},gx={esc:"escape",space:" ",up:"arrow-up",left:"arrow-left",right:"arrow-right",down:"arrow-down",delete:"backspace"},_x=(t,e)=>{const n=t._withKeys||(t._withKeys={}),i=e.join("."),r=n[i];if(r)return r;const s=e.some(o=>o==="left"||o==="right");return n[i]=(o=>{if(!("key"in o))return s?t(o):void 0;const a=Wi(o.key);if(e.some(l=>l===a||gx[l]===a))return t(o)})},vx=Ot({patchProp:lx},$v);let Gf;function xx(){return Gf||(Gf=bv(vx))}const yx=((...t)=>{const e=xx().createApp(...t),{mount:n}=e;return e.mount=i=>{const r=Mx(i);if(!r)return;const s=e._component;!qe(s)&&!s.render&&!s.template&&(s.template=r.innerHTML),r.nodeType===1&&(r.textContent="");const o=n(r,!1,Sx(r));return r instanceof Element&&(r.removeAttribute("v-cloak"),r.setAttribute("data-v-app","")),o},e});function Sx(t){if(t instanceof SVGElement)return"svg";if(typeof MathMLElement=="function"&&t instanceof MathMLElement)return"mathml"}function Mx(t){return Et(t)?document.querySelector(t):t}function dm(t,e){return function(){return t.apply(e,arguments)}}const{toString:Ex}=Object.prototype,{getPrototypeOf:mi}=Object,{iterator:oo,toStringTag:hm}=Symbol,gi=(({hasOwnProperty:t})=>(e,n)=>t.call(e,n))(Object.prototype),pm=t=>typeof t=="string"&&(t==="__proto__"||t==="constructor"||t==="prototype"),Ba=(t,e,n)=>t===Object.prototype||!n&&e===null,bx=t=>{if(!Object.isExtensible(t))return!1;const e=Object.getOwnPropertyNames(t);return Object.getOwnPropertySymbols&&e.push(...Object.getOwnPropertySymbols(t)),e.every(n=>{if(pm(n))return!1;const i=Object.getOwnPropertyDescriptor(t,n);return!!i&&i.configurable&&i.writable===!0})},Cu=(t,e)=>{let n=t;const i=[];for(;n!=null;){if(i.indexOf(n)!==-1)return!1;i.push(n);const r=mi(n);if(Ba(n,r,n===t))return!1;if(gi(n,e))return!0;n=r}return!1},Tx=(t,e)=>t!=null&&Cu(t,e)?t[e]:void 0,wx=t=>{if(t==null||typeof t!="object"&&typeof t!="function")return t;const e=mi(t);if(e===null&&bx(t))return t;const n=Object.create(null),i=Object.create(null),r=[];let s=t;for(;s!=null&&r.indexOf(s)===-1;){r.push(s);const o=s===t?e:mi(s);if(Ba(s,o,s===t))break;const a=Object.getOwnPropertyNames(s);Object.getOwnPropertySymbols&&a.push(...Object.getOwnPropertySymbols(s));for(const l of a)pm(l)||gi(i,l)||(n[l]=t[l],i[l]=!0);s=o}return n},Pu=(t=>e=>{const n=Ex.call(e);return t[n]||(t[n]=n.slice(8,-1).toLowerCase())})(Object.create(null)),_n=t=>(t=t.toLowerCase(),e=>Pu(e)===t),ka=t=>e=>typeof e===t,{isArray:gr}=Array,_r=ka("undefined");function os(t){return t!==null&&!_r(t)&&t.constructor!==null&&!_r(t.constructor)&&en(t.constructor.isBuffer)&&t.constructor.isBuffer(t)}const mm=_n("ArrayBuffer");function Ax(t){let e;return typeof ArrayBuffer<"u"&&ArrayBuffer.isView?e=ArrayBuffer.isView(t):e=t&&t.buffer&&mm(t.buffer),e}const Rx=ka("string"),en=ka("function"),Cx=ka("number"),as=t=>t!==null&&typeof t=="object",Px=t=>t===!0||t===!1,ta=t=>{if(!as(t))return!1;const e=mi(t);return(e===null||e===Object.prototype||mi(e)===null)&&(Ba(t,e,!0)||!gi(t,hm)&&!gi(t,oo))},Lx=t=>{if(!as(t)||os(t))return!1;try{return Object.keys(t).length===0&&Object.getPrototypeOf(t)===Object.prototype}catch{return!1}},Dx=_n("Date"),Ix=_n("File"),Ux=t=>!!(t&&typeof t.uri<"u"),Ox=t=>t&&typeof t.getParts<"u",Nx=_n("Blob"),Fx=_n("FileList"),Bx=_n("Set"),kx=t=>as(t)&&en(t.pipe);function zx(){return typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:typeof global<"u"?global:{}}const Wf=zx(),$f=typeof Wf.FormData<"u"?Wf.FormData:void 0,Hx=t=>{if(!t)return!1;if($f&&t instanceof $f)return!0;const e=mi(t);if(!e||e===Object.prototype||!en(t.append))return!1;const n=Pu(t);return n==="formdata"||n==="object"&&en(t.toString)&&t.toString()==="[object FormData]"},Vx=_n("URLSearchParams"),[Gx,Wx,$x,Xx]=["ReadableStream","Request","Response","Headers"].map(_n),qx=t=>t.trim?t.trim():t.replace(/^[\s\uFEFF\xA0]+|[\s\uFEFF\xA0]+$/g,"");function ao(t,e,{allOwnKeys:n=!1}={}){if(t===null||typeof t>"u")return;let i,r;if(typeof t!="object"&&(t=[t]),gr(t))for(i=0,r=t.length;i<r;i++)e.call(null,t[i],i,t);else{if(os(t))return;const s=n?Object.getOwnPropertyNames(t):Object.keys(t),o=s.length;let a;for(i=0;i<o;i++)a=s[i],e.call(null,t[a],a,t)}}function jx(t,e){if(os(t))return null;e=e.toLowerCase();const n=Object.keys(t);let i=n.length,r;for(;i-- >0;)if(r=n[i],e===r.toLowerCase())return r;return null}const cr=typeof globalThis<"u"?globalThis:typeof self<"u"?self:typeof window<"u"?window:global,gm=t=>!_r(t)&&t!==cr;function mc(...t){const{caseless:e,skipUndefined:n}=gm(this)&&this||{},i={},r=e?Object.create(null):null,s=(o,a)=>{if(a==="__proto__"||a==="constructor"||a==="prototype")return;let l=a;if(r&&typeof a=="string"){const u=a.toLowerCase(),f=r[u];f!==void 0&&gi(i,f)?l=f:r[u]=a}const c=gi(i,l)?i[l]:void 0;ta(c)&&ta(o)?i[l]=mc(c,o):ta(o)?i[l]=mc({},o):gr(o)?i[l]=o.slice():(!n||!_r(o))&&(i[l]=o)};for(let o=0,a=t.length;o<a;o++){const l=t[o];if(!l||os(l)||(ao(l,s),typeof l!="object"||gr(l)||!Object.getOwnPropertySymbols))continue;const c=Object.getOwnPropertySymbols(l);for(let u=0;u<c.length;u++){const f=c[u];o0.call(l,f)&&s(l[f],f)}}return i}const Yx=(t,e,n,{allOwnKeys:i}={})=>(ao(e,(r,s)=>{n&&en(r)?Object.defineProperty(t,s,{__proto__:null,value:dm(r,n),writable:!0,enumerable:!0,configurable:!0}):Object.defineProperty(t,s,{__proto__:null,value:r,writable:!0,enumerable:!0,configurable:!0})},{allOwnKeys:i}),t),Kx=t=>(t.charCodeAt(0)===65279&&(t=t.slice(1)),t),Zx=(t,e,n,i)=>{t.prototype=Object.create(e.prototype,i),Object.defineProperty(t.prototype,"constructor",{__proto__:null,value:t,writable:!0,enumerable:!1,configurable:!0}),Object.defineProperty(t,"super",{__proto__:null,value:e.prototype}),n&&Object.assign(t.prototype,n)},Jx=(t,e,n,i)=>{let r,s,o;const a={};if(e=e||{},t==null)return e;do{for(r=Object.getOwnPropertyNames(t),s=r.length;s-- >0;)o=r[s],(!i||i(o,t,e))&&!a[o]&&(e[o]=t[o],a[o]=!0);t=n!==!1&&mi(t)}while(t&&(!n||n(t,e))&&t!==Object.prototype);return e},Qx=(t,e,n)=>{t=String(t),(n===void 0||n>t.length)&&(n=t.length),n-=e.length;const i=t.indexOf(e,n);return i!==-1&&i===n},e0=t=>{if(!t)return null;if(gr(t))return t;let e=t.length;if(!Number.isSafeInteger(e)||e<0||e>4294967295)return null;const n=new Set,i=new Set;let r=t;for(;r!=null&&n.size<e;){if(i.has(r))return null;i.add(r);const o=mi(r);if(Ba(r,o,r===t))break;Object.getOwnPropertyNames(r).forEach(a=>{const l=+a;Number.isInteger(l)&&l>=0&&l<e&&String(l)===a&&gi(r,a)&&n.add(l)}),r=o}if(n.size!==e)return null;const s=new Array(e);for(;e-- >0;)s[e]=t[e];return s},t0=(t=>e=>t&&e instanceof t)(typeof Uint8Array<"u"&&mi(Uint8Array)),n0=(t,e)=>{const i=(t&&t[oo]).call(t);let r;for(;(r=i.next())&&!r.done;){const s=r.value;e.call(t,s[0],s[1])}},i0=(t,e)=>{let n;const i=[];for(;(n=t.exec(e))!==null;)i.push(n);return i},r0=_n("HTMLFormElement"),s0=t=>t.toLowerCase().replace(/[-_\s]([a-z\d])(\w*)/g,function(n,i,r){return i.toUpperCase()+r}),{propertyIsEnumerable:o0}=Object.prototype,a0=_n("RegExp"),_m=(t,e)=>{const n=Object.getOwnPropertyDescriptors(t),i={};ao(n,(r,s)=>{let o;(o=e(r,s,t))!==!1&&(i[s]=o||r)}),Object.defineProperties(t,i)},l0=t=>{_m(t,(e,n)=>{if(en(t)&&["arguments","caller","callee"].includes(n))return!1;const i=t[n];if(en(i)){if(e.enumerable=!1,"writable"in e){e.writable=!1;return}e.set||(e.set=()=>{throw Error("Can not rewrite read-only method '"+n+"'")})}})},c0=(t,e)=>{const n={},i=r=>{r.forEach(s=>{n[s]=!0})};return gr(t)?i(t):i(String(t).split(e)),n},u0=()=>{},f0=(t,e)=>t!=null&&Number.isFinite(t=+t)?t:e;function d0(t){return!!(t&&en(t.append)&&t[hm]==="FormData"&&t[oo])}const h0=t=>{const e=new WeakSet,n=i=>{if(as(i)){if(e.has(i))return;if(os(i))return i;if(!("toJSON"in i)){e.add(i);let r;if(Bx(i)){r=[];for(const s of i){const o=n(s);!_r(o)&&r.push(o)}}else r=gr(i)?[]:{},ao(i,(s,o)=>{const a=n(s);!_r(a)&&(r[o]=a)});return e.delete(i),r}}return i};return n(t)},p0=_n("AsyncFunction"),m0=t=>t&&(as(t)||en(t))&&en(t.then)&&en(t.catch),vm=((t,e)=>t?setImmediate:e?((n,i)=>(cr.addEventListener("message",({source:r,data:s})=>{r===cr&&s===n&&i.length&&i.shift()()},!1),r=>{i.push(r),cr.postMessage(n,"*")}))(`axios@${Math.random()}`,[]):n=>setTimeout(n))(typeof setImmediate=="function",en(cr.postMessage)),g0=typeof queueMicrotask<"u"?queueMicrotask.bind(cr):typeof process<"u"&&process.nextTick||vm,xm=t=>t!=null&&en(t[oo]),_0=t=>t!=null&&Cu(t,oo)&&xm(t),P={isArray:gr,isArrayBuffer:mm,isBuffer:os,isFormData:Hx,isArrayBufferView:Ax,isString:Rx,isNumber:Cx,isBoolean:Px,isObject:as,isPlainObject:ta,isEmptyObject:Lx,isReadableStream:Gx,isRequest:Wx,isResponse:$x,isHeaders:Xx,isUndefined:_r,isDate:Dx,isFile:Ix,isReactNativeBlob:Ux,isReactNative:Ox,isBlob:Nx,isRegExp:a0,isFunction:en,isStream:kx,isURLSearchParams:Vx,isTypedArray:t0,isFileList:Fx,forEach:ao,merge:mc,extend:Yx,trim:qx,stripBOM:Kx,inherits:Zx,toFlatObject:Jx,kindOf:Pu,kindOfTest:_n,endsWith:Qx,toArray:e0,forEachEntry:n0,matchAll:i0,isHTMLForm:r0,hasOwnProperty:gi,hasOwnProp:gi,hasOwnInPrototypeChain:Cu,getSafeProp:Tx,toSafeFlatObject:wx,reduceDescriptors:_m,freezeMethods:l0,toObjectSet:c0,toCamelCase:s0,noop:u0,toFiniteNumber:f0,findKey:jx,global:cr,isContextDefined:gm,isSpecCompliantForm:d0,toJSONObject:h0,isAsyncFn:p0,isThenable:m0,setImmediate:vm,asap:g0,isIterable:xm,isSafeIterable:_0},v0=P.toObjectSet(["age","authorization","content-length","content-type","etag","expires","from","host","if-modified-since","if-unmodified-since","last-modified","location","max-forwards","proxy-authorization","referer","retry-after","user-agent"]),x0=t=>{const e=Object.create(null);let n,i,r;return t&&t.split(`
`).forEach(function(o){r=o.indexOf(":"),n=o.substring(0,r).trim().toLowerCase(),i=o.substring(r+1).trim();const a=P.hasOwnProp(e,n);!n||a&&P.hasOwnProp(v0,n)||(n==="set-cookie"?a?e[n].push(i):e[n]=[i]:e[n]=a?e[n]+", "+i:i)}),e};function y0(t){let e=0,n=t.length;for(;e<n;){const i=t.charCodeAt(e);if(i!==9&&i!==32)break;e+=1}for(;n>e;){const i=t.charCodeAt(n-1);if(i!==9&&i!==32)break;n-=1}return e===0&&n===t.length?t:t.slice(e,n)}const S0=new RegExp("[\\u0000-\\u0008\\u000a-\\u001f\\u007f]+","g"),M0=new RegExp("[^\\u0009\\u0020-\\u007e\\u0080-\\u00ff]+","g");function Lu(t,e){return P.isArray(t)?t.map(n=>Lu(n,e)):y0(String(t).replace(e,""))}const E0=t=>Lu(t,S0),b0=t=>Lu(t,M0);function ym(t){const e=Object.create(null);return P.forEach(t.toJSON(),(n,i)=>{e[i]=b0(n)}),e}const Xf=Symbol("internals");function vs(t){return t&&String(t).trim().toLowerCase()}function na(t){return t===!1||t==null?t:P.isArray(t)?t.map(na):E0(String(t))}function T0(t){const e=Object.create(null),n=/([^\s,;=]+)\s*(?:=\s*([^,;]+))?/g;let i;for(;i=n.exec(t);)e[i[1]]=i[2];return e}const w0=/^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$/;function ul(t){let e=0,n=t.length;for(;e<n;){const i=t.charCodeAt(e);if(i!==9&&i!==32)break;e+=1}for(;n>e;){const i=t.charCodeAt(n-1);if(i!==9&&i!==32)break;n-=1}return e===0&&n===t.length?t:t.slice(e,n)}function A0(t){const e=t.length-1;if(e<1||t.charCodeAt(0)!==34||t.charCodeAt(e)!==34)return t;let n="";for(let i=1;i<e;i++){const r=t.charCodeAt(i);if(r===34||r===92&&(i+=1,i>=e))return t;n+=t[i]}return n}function R0(t){const e=Object.create(null),n=String(t);let i=0,r=!1,s=!1;function o(a){const l=ul(n.slice(i,a)),c=l.indexOf("=");if(c<1)return;const u=ul(l.slice(0,c));if(!w0.test(u))return;const f=u.toLowerCase();if(f==="__proto__"||f==="constructor"||f==="prototype")return;const h=ul(l.slice(c+1));e[f]=A0(h)}for(let a=0;a<n.length;a++){const l=n.charCodeAt(a);r?s?s=!1:l===92?s=!0:l===34&&(r=!1):l===34?r=!0:(l===44||l===59)&&(o(a),i=a+1)}return o(n.length),e}const C0=t=>/^[-_a-zA-Z0-9^`|~,!#$%&'*+.]+$/.test(t.trim()),P0="__Proto__",qf=t=>t==="__proto__"?P0:t;function fl(t,e,n,i,r){if(P.isFunction(i))return i.call(t,e,n);if(r&&(e=n),!!P.isString(e)){if(P.isString(i))return e.indexOf(i)!==-1;if(P.isRegExp(i))return i.test(e)}}function L0(t){return t.trim().toLowerCase().replace(/([a-z\d])(\w*)/g,(e,n,i)=>n.toUpperCase()+i)}function D0(t,e){const n=P.toCamelCase(" "+e);["get","set","has"].forEach(i=>{Object.defineProperty(t,i+n,{__proto__:null,value:function(r,s,o){return this[i].call(this,e,r,s,o)},configurable:!0})})}let It=class{constructor(e){e&&this.set(e)}set(e,n,i){const r=this;function s(a,l,c){const u=vs(l);if(!u)return;const f=P.findKey(r,u);(!f||r[f]===void 0||c===!0||c===void 0&&r[f]!==!1)&&(r[qf(f||l)]=na(a))}const o=(a,l)=>P.forEach(a,(c,u)=>s(c,u,l));if(P.isPlainObject(e)||e instanceof this.constructor)o(e,n);else if(P.isString(e)&&(e=e.trim())&&!C0(e))o(x0(e),n);else if(P.isObject(e)&&P.isSafeIterable(e)){let a=Object.create(null),l,c;for(const u of e){if(!P.isArray(u))throw new TypeError("Object iterator must return a key-value pair");c=u[0],P.hasOwnProp(a,c)?(l=a[c],a[c]=P.isArray(l)?[...l,u[1]]:[l,u[1]]):a[c]=u[1]}o(a,n)}else e!=null&&s(n,e,i);return this}get(e,n){if(e=vs(e),e){const i=P.findKey(this,e);if(i){const r=this[i];if(!n)return r;if(n===!0)return T0(r);if(P.isFunction(n))return n.call(this,r,i);if(P.isRegExp(n))return n.exec(r);throw new TypeError("parser must be boolean|regexp|function")}}}has(e,n){if(e=vs(e),e){const i=P.findKey(this,e);return!!(i&&this[i]!==void 0&&(!n||fl(this,this[i],i,n)))}return!1}delete(e,n){const i=this;let r=!1;function s(o){if(o=vs(o),o){const a=P.findKey(i,o);a&&(!n||fl(i,i[a],a,n))&&(delete i[a],r=!0)}}return P.isArray(e)?e.forEach(s):s(e),r}clear(e){const n=Object.keys(this);let i=n.length,r=!1;for(;i--;){const s=n[i];(!e||fl(this,this[s],s,e,!0))&&(delete this[s],r=!0)}return r}normalize(e){const n=this,i=Object.create(null);return P.forEach(this,(r,s)=>{const o=P.findKey(i,s);if(o){n[o]=na(r),delete n[s];return}const a=qf(e?L0(s):String(s).trim());a!==s&&delete n[s],n[a]=na(r),i[a]=!0}),this}concat(...e){return this.constructor.concat(this,...e)}toJSON(e){const n=Object.create(null);return P.forEach(this,(i,r)=>{i!=null&&i!==!1&&(n[r]=e&&P.isArray(i)?i.join(", "):i)}),n}[Symbol.iterator](){return Object.entries(this.toJSON())[Symbol.iterator]()}toString(){return Object.entries(this.toJSON()).map(([e,n])=>e+": "+n).join(`
`)}getSetCookie(){const e=this.get("set-cookie");return P.isArray(e)?e:e==null||e===!1?[]:[e]}get[Symbol.toStringTag](){return"AxiosHeaders"}static from(e){return e instanceof this?e:new this(e)}static parseParameters(e){return R0(e)}static concat(e,...n){const i=new this(e);return n.forEach(r=>i.set(r)),i}static accessor(e){const i=(this[Xf]=this[Xf]={accessors:{}}).accessors,r=this.prototype;function s(o){const a=vs(o);i[a]||(D0(r,o),i[a]=!0)}return P.isArray(e)?e.forEach(s):s(e),this}};It.accessor(["Content-Type","Content-Length","Content-Encoding","Accept","Accept-Encoding","User-Agent","Authorization"]);P.reduceDescriptors(It.prototype,({value:t},e)=>{let n=e[0].toUpperCase()+e.slice(1);return{get:()=>t,set(i){this[n]=i}}});P.freezeMethods(It);const Ma="[REDACTED ****]";function I0(t){if(P.hasOwnProp(t,"toJSON"))return!0;let e=Object.getPrototypeOf(t);for(;e&&e!==Object.prototype;){if(P.hasOwnProp(e,"toJSON"))return!0;e=Object.getPrototypeOf(e)}return!1}function U0(t,e){const n=new Set(e.map(s=>String(s).toLowerCase())),i=[],r=s=>{if(s===null||typeof s!="object"||P.isBuffer(s))return s;if(i.indexOf(s)!==-1)return;s instanceof It&&(s=s.toJSON()),i.push(s);let o;if(P.isArray(s))o=[],s.forEach((a,l)=>{const c=r(a);P.isUndefined(c)||(o[l]=c)});else{if(!P.isPlainObject(s)&&I0(s))return i.pop(),s;o=Object.create(null);for(const[a,l]of Object.entries(s)){const c=n.has(a.toLowerCase())?Ma:r(l);P.isUndefined(c)||(o[a]=c)}}return i.pop(),o};return r(t)}function jf(t){try{return String(t)}catch{return""}}function O0(t){return t.errors.map(n=>{try{return n&&n.message?jf(n.message):jf(n)}catch{return""}}).filter(Boolean).join("; ")||t.name||"AggregateError"}const N0=`
Caused by: `,gc=Symbol("causeStack");function F0(t,e){const n=P.hasOwnProp(t,gc)&&t[gc];return n&&e.endsWith(n)?e.length-n.length:-1}function B0(t,e){try{const n=e&&e.stack;if(typeof n!="string"||!n)return;const i=t.stack;if(typeof i!="string"||!i)return;const r=N0+n;t.stack=i+r,Object.defineProperty(t,gc,{__proto__:null,value:r})}catch{}}let ge=class Sm extends Error{static from(e,n,i,r,s,o){let a=e.message;!a&&P.isArray(e.errors)&&e.errors.length&&(a=O0(e));const l=new Sm(a,n||e.code,i,r,s);return Object.defineProperty(l,"cause",{__proto__:null,value:e,writable:!0,enumerable:!1,configurable:!0}),l.name=e.name,B0(l,e),e.status!=null&&l.status==null&&(l.status=e.status),o&&Object.assign(l,o),l}constructor(e,n,i,r,s){super(e),Object.defineProperty(this,"message",{__proto__:null,value:e,enumerable:!0,writable:!0,configurable:!0}),this.name="AxiosError",this.isAxiosError=!0,n&&(this.code=n),i&&(this.config=i),r&&(this.request=r),s&&(this.response=s,this.status=s.status)}toJSON(){const e=this.config,n=e&&P.hasOwnProp(e,"redact")?e.redact:void 0,i=P.isArray(n)&&n.length>0?U0(e,n):P.toJSONObject(e);return{message:this.message,name:this.name,description:this.description,number:this.number,fileName:this.fileName,lineNumber:this.lineNumber,columnNumber:this.columnNumber,stack:this.stack,config:i,code:this.code,status:this.status}}};ge.ERR_BAD_OPTION_VALUE="ERR_BAD_OPTION_VALUE";ge.ERR_BAD_OPTION="ERR_BAD_OPTION";ge.ECONNABORTED="ECONNABORTED";ge.ETIMEDOUT="ETIMEDOUT";ge.ECONNREFUSED="ECONNREFUSED";ge.ERR_NETWORK="ERR_NETWORK";ge.ERR_FR_TOO_MANY_REDIRECTS="ERR_FR_TOO_MANY_REDIRECTS";ge.ERR_DEPRECATED="ERR_DEPRECATED";ge.ERR_BAD_RESPONSE="ERR_BAD_RESPONSE";ge.ERR_BAD_REQUEST="ERR_BAD_REQUEST";ge.ERR_CANCELED="ERR_CANCELED";ge.ERR_NOT_SUPPORT="ERR_NOT_SUPPORT";ge.ERR_INVALID_URL="ERR_INVALID_URL";ge.ERR_FORM_DATA_DEPTH_EXCEEDED="ERR_FORM_DATA_DEPTH_EXCEEDED";const k0=null,Mm=100;function _c(t){return P.isPlainObject(t)||P.isArray(t)}function Em(t){return P.endsWith(t,"[]")?t.slice(0,-2):t}function dl(t,e,n){return t?t.concat(e).map(function(r,s){return r=Em(r),!n&&s?"["+r+"]":r}).join(n?".":""):e}function z0(t){return P.isArray(t)&&!t.some(_c)}const H0=P.toFlatObject(P,{},null,function(e){return/^is[A-Z]/.test(e)});function za(t,e,n){if(!P.isObject(t))throw new TypeError("target must be an object");e=e||new FormData;const i=(S,y)=>{const _=P.getSafeProp(n,S);return P.isUndefined(_)?y:_},r=i("metaTokens",!0),s=i("visitor")||v,o=i("dots",!1),a=i("indexes",!1),l=i("Blob")||typeof Blob<"u"&&Blob,c=i("maxDepth",Mm),u=l&&P.isSpecCompliantForm(e),f=[];if(!P.isFunction(s))throw new TypeError("visitor must be a function");function h(S){if(S===null)return"";if(P.isDate(S))return S.toISOString();if(P.isBoolean(S))return S.toString();if(!u&&P.isBlob(S))throw new ge("Blob is not supported. Use a Buffer instead.");if(P.isArrayBuffer(S)||P.isTypedArray(S)){if(u&&typeof l=="function")return new l([S]);throw new ge("Blob is not supported. Use a Buffer instead.",ge.ERR_NOT_SUPPORT)}return S}function p(S){if(S>c)throw new ge("Object is too deeply nested ("+S+" levels). Max depth: "+c,ge.ERR_FORM_DATA_DEPTH_EXCEEDED)}function g(S,y){if(c===1/0)return JSON.stringify(S);const _=[];return JSON.stringify(S,function(R,L){if(!P.isObject(L))return L;for(;_.length&&_[_.length-1]!==this;)_.pop();return _.push(L),p(y+_.length-1),L})}function v(S,y,_){let O=S;if(P.isReactNative(e)&&P.isReactNativeBlob(S))return e.append(dl(_,y,o),h(S)),!1;if(S&&!_&&typeof S=="object"){if(P.endsWith(y,"{}"))y=r?y:y.slice(0,-2),S=g(S,1);else if(P.isArray(S)&&z0(S)||(P.isFileList(S)||P.endsWith(y,"[]"))&&(O=P.toArray(S)))return y=Em(y),O.forEach(function(L,I){!(P.isUndefined(L)||L===null)&&e.append(a===!0?dl([y],I,o):a===null?y:y+"[]",h(L))}),!1}return _c(S)?!0:(e.append(dl(_,y,o),h(S)),!1)}const m=Object.assign(H0,{defaultVisitor:v,convertValue:h,isVisitable:_c});function d(S,y,_=0){if(!P.isUndefined(S)){if(p(_),f.indexOf(S)!==-1)throw new Error("Circular reference detected in "+y.join("."));f.push(S),P.forEach(S,function(R,L){(!(P.isUndefined(R)||R===null)&&s.call(e,R,P.isString(L)?L.trim():L,y,m))===!0&&d(R,y?y.concat(L):[L],_+1)}),f.pop()}}if(!P.isObject(t))throw new TypeError("data must be an object");return d(t),e}function Yf(t){const e={"!":"%21","'":"%27","(":"%28",")":"%29","~":"%7E","%20":"+"};return encodeURIComponent(t).replace(/[!'()~]|%20/g,function(i){return e[i]})}function Du(t,e){this._pairs=[],t&&za(t,this,e)}const bm=Du.prototype;bm.append=function(e,n){this._pairs.push([e,n])};bm.toString=function(e){const n=e?i=>e.call(this,i,Yf):Yf;return this._pairs.map(function(r){return n(r[0])+"="+n(r[1])},"").join("&")};function V0(t){return encodeURIComponent(t).replace(/%3A/gi,":").replace(/%24/g,"$").replace(/%2C/gi,",").replace(/%20/g,"+")}function Tm(t,e,n){if(!e)return t;t=t||"";const i=P.isFunction(n)?{serialize:n}:n,r=P.getSafeProp(i,"encode")||V0,s=P.getSafeProp(i,"serialize");let o;if(s?o=s(e,i):o=P.isURLSearchParams(e)?e.toString():new Du(e,i).toString(r),o){const a=t.indexOf("#");a!==-1&&(t=t.slice(0,a)),t+=(t.indexOf("?")===-1?"?":"&")+o}return t}const xs=Symbol("internals");function wm(t){return t?t.length:0}function Kf(t){if(t)for(;t.length&&t[t.length-1]===null;)t.pop()}function G0(t){return typeof t=="string"&&t!==""&&String(Number(t))===t?Number(t):t}function ys(t,e){const n=t.handlers,i=wm(n);n!==e.handlersRef?(e.handlersRef=n,e.handlerEntries.clear()):i!==e.handlersLength&&(i?e.handlerEntries.forEach(function(s,o){n[s.index]!==s.handler&&e.handlerEntries.delete(o)}):e.handlerEntries.clear()),e.handlersLength=i}class Zf{constructor(){this.handlers=[],this[xs]={handlersRef:this.handlers,handlersLength:this.handlers.length,handlerEntries:new Map,iterationDepth:0,nextId:0}}use(e,n,i){const r={fulfilled:e,rejected:n,synchronous:i&&P.hasOwnInPrototypeChain(i,"synchronous")?i.synchronous:!1,runWhen:i&&P.hasOwnInPrototypeChain(i,"runWhen")?i.runWhen:null},s=this[xs];this.handlers==null&&(this.handlers=[]),ys(this,s);const o=s.nextId++;return this.handlers.push(r),s.handlerEntries.set(o,{handler:r,index:this.handlers.length-1}),s.handlersLength=this.handlers.length,o}eject(e){const n=this[xs];ys(this,n);const i=G0(e),r=n.handlerEntries.get(i);if(r){if(n.handlerEntries.delete(i),this.handlers[r.index]!==r.handler)return;this.handlers[r.index]=null,n.iterationDepth||(Kf(this.handlers),n.handlersLength=this.handlers.length)}}clear(){this.handlers&&(this.handlers=[],ys(this,this[xs]))}forEach(e){const n=this[xs];ys(this,n),n.iterationDepth++;try{P.forEach(this.handlers,function(r){r!==null&&e(r)})}finally{--n.iterationDepth||(ys(this,n),Kf(this.handlers),n.handlersLength=wm(this.handlers))}}}const Iu={silentJSONParsing:!0,forcedJSONParsing:!0,clarifyTimeoutError:!1,legacyInterceptorReqResOrdering:!0,advertiseZstdAcceptEncoding:!1,validateStatusUndefinedResolves:!0,encodeBasicAuthUsername:!1},W0=typeof URLSearchParams<"u"?URLSearchParams:Du,$0=typeof FormData<"u"?FormData:null,X0=typeof Blob<"u"?Blob:null,q0={isBrowser:!0,classes:{URLSearchParams:W0,FormData:$0,Blob:X0},protocols:["http","https","file","blob","url","data"]},Uu=typeof window<"u"&&typeof document<"u",vc=typeof navigator=="object"&&navigator||void 0,j0=Uu&&(!vc||["ReactNative","NativeScript","NS"].indexOf(vc.product)<0),Y0=typeof WorkerGlobalScope<"u"&&self instanceof WorkerGlobalScope&&typeof self.importScripts=="function",K0=Uu&&window.location.href||"http://localhost",Z0=Object.freeze(Object.defineProperty({__proto__:null,hasBrowserEnv:Uu,hasStandardBrowserEnv:j0,hasStandardBrowserWebWorkerEnv:Y0,navigator:vc,origin:K0},Symbol.toStringTag,{value:"Module"})),Ct={...Z0,...q0};function J0(t,e){return za(t,new Ct.classes.URLSearchParams,{visitor:function(n,i,r,s){return Ct.isNode&&P.isBuffer(n)?(this.append(i,n.toString("base64")),!1):s.defaultVisitor.apply(this,arguments)},...e})}const Jf=Mm;function Am(t){if(t>Jf)throw new ge("FormData field is too deeply nested ("+t+" levels). Max depth: "+Jf,ge.ERR_FORM_DATA_DEPTH_EXCEEDED)}function Q0(t){const e=[],n=/[^.[\]]+|\[([^.[\]]*)]/g;let i;for(;(i=n.exec(t))!==null;)Am(e.length),e.push(i[0]==="[]"?"":i[1]||i[0]);return e}function Rm(t){const e={},n=Object.keys(t);let i;const r=n.length;let s;for(i=0;i<r;i++)s=n[i],e[s]=t[s];return e}function Cm(t){if(!P.isArray(t))return t;const e=Object.keys(t);return e.length!==t.length||e.some((n,i)=>n!==String(i))?Rm(t):t}function ey(t){const e=[t];for(;e.length;){const n=e.pop();Object.keys(n).forEach(i=>{const r=n[i]=Cm(n[i]);(P.isArray(r)||P.isPlainObject(r))&&e.push(r)})}return t}function Pm(t){function e(n,i,r,s){Am(s);let o=n[s++];if(o==="__proto__")return!0;const a=Number.isFinite(+o),l=s>=n.length;return o=!o&&P.isArray(r)?r.length:o,l?(P.hasOwnProp(r,o)?(r[o]=Cm(r[o]),r[o]=P.isArray(r[o])?r[o].concat(i):[r[o],i]):r[o]=i,!a):((!P.hasOwnProp(r,o)||!P.isObject(r[o]))&&(r[o]=[]),e(n,i,r[o],s)&&P.isArray(r[o])&&(r[o]=Rm(r[o])),!a)}if(P.isFormData(t)&&P.isFunction(t.entries)){const n={};return P.forEachEntry(t,(i,r)=>{e(Q0(i),r,n,0)}),ey(n)}return null}const Lm=Object.freeze(["get","delete","head","options","post","put","patch","purge","link","unlink","query"]),Tr=(t,e)=>t!=null&&P.hasOwnProp(t,e)?t[e]:void 0;function ty(t,e,n){if(P.isString(t))try{return(e||JSON.parse)(t),P.trim(t)}catch(i){if(i.name!=="SyntaxError")throw i}return(n||JSON.stringify)(t)}const ls={transitional:Iu,adapter:["xhr","http","fetch"],transformRequest:[function(e,n){const i=n.getContentType()||"",r=i.indexOf("application/json")>-1,s=P.isObject(e);if(s&&P.isHTMLForm(e)&&(e=new FormData(e)),P.isFormData(e))return r?JSON.stringify(Pm(e)):e;if(P.isArrayBuffer(e)||P.isBuffer(e)||P.isStream(e)||P.isFile(e)||P.isBlob(e)||P.isReadableStream(e))return e;if(P.isArrayBufferView(e))return e.buffer;if(P.isURLSearchParams(e))return n.setContentType("application/x-www-form-urlencoded;charset=utf-8",!1),e.toString();let a;if(s){const l=Tr(this,"formSerializer");if(i.indexOf("application/x-www-form-urlencoded")>-1)return J0(e,l).toString();if((a=P.isFileList(e))||i.indexOf("multipart/form-data")>-1){const c=Tr(this,"env"),u=c&&c.FormData;return za(a?{"files[]":e}:e,u&&new u,l)}}return s||r?(n.setContentType("application/json",!1),ty(e)):e}],transformResponse:[function(e){const n=Tr(this,"transitional")||ls.transitional,i=n&&n.forcedJSONParsing,r=Tr(this,"responseType"),s=r==="json";if(P.isResponse(e)||P.isReadableStream(e))return e;if(e&&P.isString(e)&&(i&&!r||s)){const a=!(n&&n.silentJSONParsing)&&s;try{return JSON.parse(e,Tr(this,"parseReviver"))}catch(l){if(a)throw l.name==="SyntaxError"?ge.from(l,ge.ERR_BAD_RESPONSE,this,null,Tr(this,"response")):l}}return e}],timeout:0,xsrfCookieName:"XSRF-TOKEN",xsrfHeaderName:"X-XSRF-TOKEN",maxContentLength:-1,maxBodyLength:-1,env:{FormData:Ct.classes.FormData,Blob:Ct.classes.Blob},validateStatus:function(e){return e>=200&&e<300},headers:{common:{Accept:"application/json, text/plain, */*","Content-Type":void 0}}};P.forEach(Lm,t=>{ls.headers[t]={}});function hl(t,e){const n=this||ls,i=e||n,r=It.from(i.headers);let s=i.data;return P.forEach(t,function(a){s=a.call(n,s,r.normalize(),e?e.status:void 0)}),r.normalize(),s}function Dm(t){return!!(t&&t.__CANCEL__)}let lo=class extends ge{constructor(e,n,i){super(e??"canceled",ge.ERR_CANCELED,n,i),this.name="CanceledError",this.__CANCEL__=!0}};function Im(t,e,n){const i=n.config.validateStatus;!n.status||!i||i(n.status)?t(n):e(new ge("Request failed with status code "+n.status,n.status>=400&&n.status<500?ge.ERR_BAD_REQUEST:ge.ERR_BAD_RESPONSE,n.config,n.request,n))}const ny=/[\t\n\r]/g;function Um(t){if(typeof t!="string")return t;let e=0;for(;e<t.length&&t.charCodeAt(e)<=32;)e++;return t.slice(e).replace(ny,"")}function pl(t){const e=/^([-+\w]{1,25}):(?:\/\/)?/.exec(t);return e&&e[1].toLowerCase()||""}const Qf=t=>{try{return decodeURIComponent(t)}catch{return t}},Om=Ct.hasStandardBrowserEnv?{write(t,e,n,i,r,s,o){if(typeof document>"u")return;const a=[`${t}=${encodeURIComponent(e)}`];P.isNumber(n)&&a.push(`expires=${new Date(n).toUTCString()}`),P.isString(i)&&a.push(`path=${i}`),P.isString(r)&&a.push(`domain=${r}`),s===!0&&a.push("secure"),P.isString(o)&&a.push(`SameSite=${o}`),document.cookie=a.join("; ")},read(t){if(typeof document>"u")return null;const e=document.cookie;if(!e)return null;const n=e.split(";");for(let i=0;i<n.length;i++){const r=n[i].replace(/^\s+/,""),s=r.indexOf("=");if(s!==-1&&r.slice(0,s)===t)return Qf(r.slice(s+1))}return null},async readAsync(t){try{const e=typeof window<"u"&&window.cookieStore;if(e&&P.isFunction(e.get)){const n=await e.get(t);return n?Qf(n.value):null}}catch{}return this.read(t)},remove(t){this.write(t,"",Date.now()-864e5,"/")}}:{write(){},read(){return null},async readAsync(){return null},remove(){}};function iy(t,e){t=t||10;const n=new Array(t),i=new Array(t);let r=0,s=0,o;return e=e!==void 0?e:1e3,function(l){const c=Date.now(),u=i[s];o||(o=c),n[r]=l,i[r]=c;let f=s,h=0;for(;f!==r;)h+=n[f++],f=f%t;if(r=(r+1)%t,r===s&&(s=(s+1)%t),c-o<e)return;const p=u&&c-u;return p?Math.round(h*1e3/p):void 0}}function ry(t,e){let n=0,i=1e3/e,r,s;const o=(u,f=Date.now())=>{n=f,r=null,s&&(clearTimeout(s),s=null),t(...u)};return[(...u)=>{const f=Date.now(),h=f-n;h>=i?o(u,f):(r=u,s||(s=setTimeout(()=>{s=null,o(r)},i-h)))},()=>r&&o(r),(...u)=>o(u)]}const Ea=(t,e,n=3)=>{let i=0;const r=iy(50,250);return ry(s=>{if(!s||!P.isNumber(s.loaded))return;const o=s.loaded,a=s.lengthComputable?s.total:void 0,l=Math.max(0,a!=null?Math.min(o,a):o),c=Math.max(0,l-i),u=r(c);i=Math.max(i,l);const f={loaded:l,total:a,progress:a?l/a:void 0,bytes:c,rate:u||void 0,estimated:u&&a?(a-l)/u:void 0,event:s,lengthComputable:a!=null,[e?"download":"upload"]:!0};t(f)},n)},ed=(t,e)=>{const n=t!=null;return[i=>e[0]({lengthComputable:n,total:t,loaded:i}),e[1]]},td=(t,e=P.asap)=>(...n)=>e(()=>t(...n)),sy=Ct.hasStandardBrowserEnv?(t=>e=>(e=new URL(e,document.baseURI||Ct.origin),t.protocol===e.protocol&&t.host===e.host&&t.port===e.port))(new URL(Ct.origin)):()=>!0;function oy(t){return typeof t!="string"?!1:/^([a-z][a-z\d+\-.]*:)?\/\//i.test(t)}function ay(t,e){if(!e)return t;let n=t.length;for(;n>0&&t.charCodeAt(n-1)===47;)n--;return n===0?"/"+e.replace(/^[/\\\t\n\r]+/,""):t.slice(0,n)+"/"+e.replace(/^\/+/,"")}const ly=/^https?:(?!\/\/)/i;function cy(t){return t&&t.replace(/(^|&)([^=&]*=)?[^&]+/g,(e,n,i="")=>`${n}${i}${Ma}`)}function uy(t){const e=t.replace(/^(https?:\/{0,2})[^/?#]*@/i,`$1${Ma}@`),n=e.indexOf("#"),r=(n===-1?e:e.slice(0,n)).replace(/([?&][^=&#]*=)[^&#]*/g,`$1${Ma}`);return n===-1?r:`${r}#${cy(e.slice(n+1))}`}function nd(t,e){if(typeof t=="string"){const n=Um(t);if(ly.test(n))throw new ge(`Invalid URL ${JSON.stringify(uy(n))}: missing "//" after protocol`,ge.ERR_INVALID_URL,e)}}function Nm(t,e,n,i){nd(e,i);let r=!oy(e);return t&&(r||n===!1)?(nd(t,i),ay(t,e)):e}function fy(t){const e=[{value:t}],n=new WeakSet,i=new WeakSet;for(;e.length;){const{value:r,done:s}=e.pop();if(!P.isPlainObject(r)&&!P.isArray(r))continue;if(s){n.delete(r);continue}if(n.has(r))throw new ge("Circular reference detected in params",ge.ERR_BAD_OPTION_VALUE);if(i.has(r))continue;i.add(r),n.add(r),e.push({value:r,done:!0});const o=Object.keys(r);Object.getOwnPropertySymbols&&Object.getOwnPropertyDescriptor&&Object.getOwnPropertySymbols(r).forEach(a=>{const l=Object.getOwnPropertyDescriptor(r,a);l&&l.enumerable&&o.push(a)}),o.forEach(a=>{if(a==="__proto__"||a==="constructor"||a==="prototype"){const l=Object.getOwnPropertyDescriptor(r,a);l&&P.hasOwnProp(l,"value")&&e.push({value:l.value})}else e.push({value:r[a]})})}}const id=t=>t instanceof It?{...t}:t,xc=t=>Object.getOwnPropertySymbols&&Object.getOwnPropertyDescriptor?Object.keys(t).concat(Object.getOwnPropertySymbols(t).filter(e=>{const n=Object.getOwnPropertyDescriptor(t,e);return n&&n.enumerable})):Object.keys(t);function dy(t,e){const n=[],i=new WeakMap,r={};function s(a,l){if(!P.isPlainObject(l))return P.isArray(l)?l.slice():l;const c=P.isPlainObject(a)?a:r;let u=i.get(l);if(u||(u=new WeakMap,i.set(l,u)),u.has(c))return u.get(c);const f={};return u.set(c,f),n.push({base:c,source:l,result:f}),f}const o=P.isUndefined(e)?s(void 0,t):s(t,e);for(;n.length;){const{base:a,source:l,result:c}=n.pop(),u=new Set(xc(a)),f=new Set(xc(l));new Set([...u,...f]).forEach(p=>{if(p==="__proto__"||p==="constructor"||p==="prototype")return;const g=f.has(p),v=g?l[p]:void 0,m=(!g||P.isPlainObject(v))&&u.has(p)?a[p]:void 0;c[p]=g?s(m,v):s(void 0,m)})}return fy(o),o}function zi(t,e,n,i){return P.isPlainObject(t)&&P.isPlainObject(e)?P.merge.call({caseless:i},t,e):P.isPlainObject(e)?P.merge({},e):P.isArray(e)?e.slice():e}function Fm(t,e,n,i){if(P.isUndefined(e)){if(!P.isUndefined(t))return zi(void 0,t,n,i)}else return zi(t,e,n,i)}function ml(t,e){if(!P.isUndefined(e))return zi(void 0,e)}function yt(t,e){if(P.isUndefined(e)){if(!P.isUndefined(t))return zi(void 0,t)}else return zi(void 0,e)}function hy(t,e,n){const i=P.hasOwnProp(e,"transitional")?e.transitional:void 0;if(!P.isUndefined(i))if(P.isPlainObject(i)){if(P.hasOwnProp(i,n))return i[n]}else return;const r=P.hasOwnProp(t,"transitional")?t.transitional:void 0;if(P.isPlainObject(r)&&P.hasOwnProp(r,n))return r[n]}function yc(t,e,n,i,r){if(P.hasOwnProp(r,n))return zi(t,e);if(P.hasOwnProp(i,n))return zi(void 0,t)}function py(t,e,n){return Fm(id(t),id(e),n,!0)}const my=Object.freeze({__proto__:null,value:Object.prototype.hasOwnProperty,enumerable:!1,writable:!0,configurable:!0}),rd={url:ml,method:ml,data:ml,baseURL:yt,transformRequest:yt,transformResponse:yt,params:dy,paramsSerializer:yt,timeout:yt,timeoutErrorMessage:yt,withCredentials:yt,withXSRFToken:yt,adapter:yt,responseType:yt,xsrfCookieName:yt,xsrfHeaderName:yt,onUploadProgress:yt,onDownloadProgress:yt,decompress:yt,maxContentLength:yt,maxBodyLength:yt,beforeRedirect:yt,transport:yt,httpAgent:yt,httpsAgent:yt,cancelToken:yt,socketPath:yt,allowedSocketPaths:yt,responseEncoding:yt,validateStatus:yc,headers:py};function vr(t,e){t=t||{},e=e||{};const n=Object.create(null);Object.defineProperty(n,"hasOwnProperty",my);const i=xc({...t,...e});for(let r=0,s=i.length;r<s;r++){const o=i[r];if(o==="__proto__"||o==="constructor"||o==="prototype")continue;const a=P.hasOwnProp(rd,o)?rd[o]:Fm,l=P.hasOwnProp(t,o)?t[o]:void 0,c=P.hasOwnProp(e,o)?e[o]:void 0,u=a===yc?a(l,c,o,t,e):a(l,c,o);P.isUndefined(u)&&a!==yc||(n[o]=u)}return P.hasOwnProp(e,"validateStatus")&&P.isUndefined(e.validateStatus)&&hy(t,e,"validateStatusUndefinedResolves")===!1&&(P.hasOwnProp(t,"validateStatus")?n.validateStatus=zi(void 0,t.validateStatus):delete n.validateStatus),n}const gy=["content-type","content-length"];function _y(t,e,n){if(n!=="content-only"){t.set(e);return}Object.entries(e||{}).forEach(([i,r])=>{gy.includes(i.toLowerCase())&&t.set(i,r)})}const sd=t=>encodeURIComponent(t).replace(/%([0-9A-F]{2})/gi,(e,n)=>String.fromCharCode(parseInt(n,16))),vy=t=>Om.read(t);function Bm(t,e=vy){const n=vr({},t),i=p=>P.hasOwnProp(n,p)?n[p]:void 0,r=i("data");let s=i("withXSRFToken");const o=i("xsrfHeaderName"),a=i("xsrfCookieName");let l=i("headers");const c=i("auth"),u=i("baseURL"),f=i("allowAbsoluteUrls"),h=i("url");if(n.headers=l=It.from(l),n.url=Tm(Nm(u,h,f,n),i("params"),i("paramsSerializer")),c){const p=P.getSafeProp(c,"username")||"",g=P.getSafeProp(c,"password")||"",v=i("transitional"),m=v&&P.hasOwnProp(v,"encodeBasicAuthUsername")&&v.encodeBasicAuthUsername===!0;try{l.set("Authorization","Basic "+btoa((m?sd(p):p)+":"+(g?sd(g):"")))}catch(d){throw ge.from(d,ge.ERR_BAD_OPTION_VALUE,t)}}if(P.isFormData(r)){const p=P.getSafeProp(r,"getHeaders");Ct.hasStandardBrowserEnv||Ct.hasStandardBrowserWebWorkerEnv||P.isReactNative(r)?l.setContentType(void 0):P.isFunction(p)&&_y(l,p.call(r),i("formDataHeaderPolicy"))}if(Ct.hasStandardBrowserEnv&&(P.isFunction(s)&&(s=s(n)),s===!0||s==null&&sy(n.url))){const g=o&&a&&e(a);g&&l.set(o,g)}return n}const xy=typeof XMLHttpRequest<"u",yy=xy&&function(t){return new Promise(function(n,i){let r;try{const I=Ct.hasStandardBrowserEnv&&typeof window<"u"&&window.cookieStore;r=I&&P.isFunction(I.get)}catch{}let s;const o=Bm(t,r?I=>(s=I,null):void 0);let a=o.data;const l=It.from(o.headers).normalize();let{responseType:c,onUploadProgress:u,onDownloadProgress:f}=o,h,p,g,v,m,d,S;function y(){clearTimeout(p);try{m&&m()}catch(I){setTimeout(()=>{throw I})}try{d&&d()}catch(I){setTimeout(()=>{throw I})}_&&(v&&_.removeEventListener("progress",v),_.upload&&(g&&_.upload.removeEventListener("progress",g),m&&_.upload.removeEventListener("loadend",m))),o.cancelToken&&o.cancelToken.unsubscribe(h),o.signal&&o.signal.removeEventListener("abort",h)}let _=new XMLHttpRequest;_.open(o.method.toUpperCase(),o.url,!0),_.timeout=o.timeout;function O(I){if(!_)return;if(_.status===0&&(pl(Um(o.url))||pl(Ct.origin))!=="file"&&!(_.responseURL&&_.responseURL.startsWith("file:"))){i(new ge("Request aborted",ge.ECONNABORTED,t,_)),y(),_=null;return}try{I?S&&S(I):d&&d()}catch(J){setTimeout(()=>{throw J})}if(!_)return;const E=It.from("getAllResponseHeaders"in _&&_.getAllResponseHeaders()),C={data:!c||c==="text"||c==="json"?_.responseText:_.response,status:_.status,statusText:_.statusText,headers:E,config:t,request:_};Im(function($){n($),y()},function($){i($),y()},C),_=null}if("onloadend"in _?_.onloadend=O:_.onreadystatechange=function(){!_||_.readyState!==4||_.status===0&&!(_.responseURL&&_.responseURL.startsWith("file:"))||setTimeout(O)},_.onabort=function(){_&&(i(new ge("Request aborted",ge.ECONNABORTED,t,_)),y(),_=null)},_.onerror=function(E){const M=E&&E.message?E.message:"Network Error",C=new ge(M,ge.ERR_NETWORK,t,_);C.event=E||null,i(C),y(),_=null},_.ontimeout=function(){if(!_)return;let E=o.timeout?"timeout of "+o.timeout+"ms exceeded":"timeout exceeded";const M=o.transitional||Iu;o.timeoutErrorMessage&&(E=o.timeoutErrorMessage),i(new ge(E,M.clarifyTimeoutError?ge.ETIMEDOUT:ge.ECONNABORTED,t,_)),y(),_=null},a===void 0&&l.setContentType(null),P.isUndefined(o.withCredentials)||(_.withCredentials=!!o.withCredentials),c&&c!=="json"&&(_.responseType=o.responseType),f&&([v,d,S]=Ea(f,!0),_.addEventListener("progress",v)),u&&_.upload&&([g,m]=Ea(u),_.upload.addEventListener("progress",g),_.upload.addEventListener("loadend",m)),o.cancelToken||o.signal){if(h=I=>{if(!_)return;i(!I||I.type?new lo(null,t,_):I);const E=_;y(),_=null,E.abort()},o.cancelToken&&o.cancelToken.subscribe(h),!_)return;o.signal&&(o.signal.aborted?h():o.signal.addEventListener("abort",h))}if(!_)return;const R=pl(o.url);if(R&&!Ct.protocols.includes(R)){i(new ge("Unsupported protocol "+R+":",ge.ERR_BAD_REQUEST,t)),y();return}const L=()=>{_&&("setRequestHeader"in _&&P.forEach(ym(l),function(E,M){_.setRequestHeader(M,E)}),_.send(a||null))};if(s){const I=typeof performance<"u"&&P.isFunction(performance.now)?()=>performance.now():Date.now,E=_.timeout>0?I()+Number(_.timeout):void 0,M=()=>{if(!_)return;const C=_;C.ontimeout(),C.abort()};if(E!==void 0){const C=()=>{const J=E-I();J>0?p=setTimeout(C,Math.min(J,2147483647)):M()};C()}Om.readAsync(s).then(C=>{if(_){if(E!==void 0&&I()>=E){M();return}if(C){const J=P.hasOwnProp(o,"xsrfHeaderName")&&o.xsrfHeaderName;l.set(J,C)}L()}}).catch(C=>{_&&(i(ge.from(C,null,t,_)),y(),_=null)})}else L()})},Sy=(t,e)=>{if(t=t?t.filter(Boolean):[],!e&&!t.length)return;const n=new AbortController;let i=!1;const r=function(l){if(!i){i=!0,o();const c=l instanceof Error?l:this.reason;n.abort(c instanceof ge?c:new lo(c instanceof Error?c.message:c))}};let s=e&&setTimeout(()=>{s=null,r(new ge(`timeout of ${e}ms exceeded`,ge.ETIMEDOUT))},e);const o=()=>{t&&(s&&clearTimeout(s),s=null,t.forEach(l=>{const c=P.getSafeProp(l,"unsubscribe");P.isFunction(c)?c.call(l,r):l.removeEventListener("abort",r)}),t=null)};t.forEach(l=>{if(!i){if(l.aborted){r.call(l);return}l.addEventListener("abort",r,{once:!0})}});const{signal:a}=n;return a.unsubscribe=()=>P.asap(o),a},My=function*(t,e){let n=t.byteLength;if(n<e){yield t;return}let i=0,r;for(;i<n;)r=i+e,yield t.slice(i,r),i=r},Ey=async function*(t,e){for await(const n of by(t))yield*My(n,e)},by=async function*(t){if(t[Symbol.asyncIterator]){yield*t;return}const e=t.getReader();try{for(;;){const{done:n,value:i}=await e.read();if(n)break;yield i}}finally{await e.cancel()}},od=(t,e,n,i)=>{const r=Ey(t,e);let s=0,o,a=l=>{o||(o=!0,i&&i(l))};return new ReadableStream({async pull(l){try{const{done:c,value:u}=await r.next();if(c){a(),l.close();return}let f=u.byteLength;if(n){let h=s+=f;n(h)}l.enqueue(new Uint8Array(u))}catch(c){throw r.return().catch(()=>{}),a(c),c}},cancel(l){return a(l),r.return()}},{highWaterMark:2})},Li=`\r
`,ad=t=>String(t).replace(/\r\n|\r|\n/g,Li),ld=t=>String(t).replace(/[\r\n"]/g,e=>e==="\r"?"%0D":e===`
`?"%0A":"%22"),Ss=(t,e)=>{let n=0;for(let i=0;i<t.length;i++){const r=t.charCodeAt(i);e&&(r===13||r===10)?(r===13&&t.charCodeAt(i+1)===10&&i++,n+=2):r<128?n++:r<2048?n+=2:r>=55296&&r<=56319&&t.charCodeAt(i+1)>=56320&&t.charCodeAt(i+1)<=57343?(n+=4,i++):n+=3}return n};class ia extends TypeError{constructor(e,n){super(e),this.name="FormDataError",this.reason=n}}function Ty(t,e,n,i,r){if(!P.isFunction(e))throw new ia("Blob is not supported","blob");if(!P.isString(r)||!/^[A-Za-z0-9'()+_,./:=? -]{1,70}$/.test(r)||/ $/.test(r))throw new ia("Invalid multipart boundary","boundary");const s="--"+r+"--"+Li;let o=s.length;const a=[],l=u=>{if(o+u>n)throw i()};l(0);for(const[u,f]of t){const h=P.isString(f),p=h?Ss(f,!0):f.size;if(!Number.isFinite(p)||p<0)throw new ia("Unsupported FormData part size","part");l(p+Ss(u,!0)+(!h&&f.name?Ss(f.name,!1):0)+(!h&&f.type?Ss(f.type,!1):0));let g="--"+r+Li+'Content-Disposition: form-data; name="'+ld(ad(u))+'"';h||(g+='; filename="'+ld(P.isString(f.name)?f.name:"blob")+'"'+Li+"Content-Type: "+String(f.type||"application/octet-stream").replace(/[\r\n]/g,"")),g+=Li+Li;const v=Ss(g,!1)+p+Li.length;l(v),o+=v,a.push({header:g,value:f,isString:h})}const c=[];for(const u of a)c.push(u.header,u.isString?ad(u.value):u.value,Li);return c.push(s),new e(c,{type:"multipart/form-data; boundary="+r})}function wy(t,e,n,i,r){if(!P.isFunction(e))throw new ge("Blob is not supported",ge.ERR_NOT_SUPPORT);if(r===void 0)if(P.isFunction(Ct.generateString))r="axios-"+Ct.generateString(36,"0123456789abcdef");else{const s=P.global.crypto;if(!s||!P.isFunction(s.getRandomValues))throw new ge("Random byte generation is not supported",ge.ERR_NOT_SUPPORT);const o=new Uint8Array(18);s.getRandomValues(o),r="axios-"+Array.from(o,a=>("0"+a.toString(16)).slice(-2)).join("")}try{return Ty(t,e,n,i,r)}catch(s){if(s instanceof ia){const o=s.reason==="boundary"?ge.ERR_BAD_OPTION_VALUE:ge.ERR_BAD_REQUEST;throw new ge(s.message,o)}throw s}}const cd=t=>t>=48&&t<=57||t>=65&&t<=70||t>=97&&t<=102,km=(t,e,n)=>e+2<n&&cd(t.charCodeAt(e+1))&&cd(t.charCodeAt(e+2)),ud=t=>t<=57?t-48:(t&223)-55,Ay=t=>t>=65&&t<=90||t>=97&&t<=122||t>=48&&t<=57||t===43||t===47||t===45||t===95,Ry=t=>t===9||t===10||t===12||t===13||t===32,Cy=t=>{const e=Math.floor(t/4),n=t%4;return e*3+(n===2?1:n===3?2:0)},Py=t=>{const e=t.length;let n=0;return e>0&&t.charCodeAt(e-1)===61&&(n++,e>1&&t.charCodeAt(e-2)===61&&n++),Math.floor((e-n)*3/4)},Ly=t=>{const e=t.length;let n=0,i=0,r=!1;for(let s=0;s<e;s++){let o=t.charCodeAt(s);if(o===37&&km(t,s,e)&&(o=ud(t.charCodeAt(s+1))*16+ud(t.charCodeAt(s+2)),s+=2),!Ry(o)){if(o===61){i++;continue}if(!Ay(o)||i>0){r=!0;continue}n++}}return r||i>2||i>0&&(n+i)%4!==0||n%4===1?Py(t):Cy(n)},Dy=(t,e,n)=>{if(!t||typeof t!="string"||!/^data:/i.test(t))return 0;const i=t.indexOf(",");if(i<0)return 0;const r=t.slice(5,i),s=t.slice(i+1);if(n.test(r))return e(s);let a=0;for(let l=0,c=s.length;l<c;l++){const u=s.charCodeAt(l);if(u===37&&km(s,l,c))a+=1,l+=2;else if(u<128)a+=1;else if(u<2048)a+=2;else if(u>=55296&&u<=56319&&l+1<c){const f=s.charCodeAt(l+1);f>=56320&&f<=57343?(a+=4,l++):a+=3}else a+=3}return a};function Iy(t){const e=typeof t=="string"?t.indexOf("#"):-1;return Dy(e===-1?t:t.slice(0,e),Ly,/; *base64[\t\n\f\r ]*$/i)}const Ou="1.22.0",fd=64*1024,dd={cache:"default",redirect:"follow",referrer:"about:client",referrerPolicy:"",mode:"cors",integrity:"",keepalive:!1,priority:"auto",window:null},{isFunction:Hr}=P,Uy=t=>encodeURIComponent(t).replace(/%([0-9A-F]{2})/gi,(e,n)=>String.fromCharCode(parseInt(n,16))),hd=t=>{if(!P.isString(t))return t;try{return decodeURIComponent(t)}catch{return t}},Mo=(t,...e)=>{try{return!!t(...e)}catch{return!1}},zm=t=>{try{if(t!==null&&(typeof t=="object"||typeof t=="function")){const e=t.then;Hr(e)&&e.call(t,void 0,P.noop)}}catch{}},Oy=t=>{if(t!=null)try{const e=t.cancel;Hr(e)&&zm(e.call(t))}catch{}},Ny=t=>{const e=t.indexOf("://");let n=t;return e!==-1&&(n=n.slice(e+3)),n.includes("@")||n.includes(":")},Fy=t=>{const e=P.global!==void 0&&P.global!==null?P.global:globalThis,{ReadableStream:n,TextEncoder:i}=e;t=P.merge.call({skipUndefined:!0},{Request:e.Request,Response:e.Response,Blob:e.Blob},t);const r=P.hasOwnProp(t,"fetch")?t.fetch:void 0,{Request:s,Response:o,Blob:a}=t,l=r?Hr(r):typeof fetch=="function",c=Hr(s),u=Hr(o);if(!l)return!1;const f=l&&Hr(n),h=l&&(typeof i=="function"?(y=>_=>y.encode(_))(new i):async y=>new Uint8Array(await new s(y).arrayBuffer())),p=c&&f&&Mo(()=>{let y=!1;const _=new s(Ct.origin,{body:new n,method:"POST",get duplex(){return y=!0,"half"}}),O=_.headers.has("Content-Type");return _.body!=null&&zm(_.body.cancel()),y&&!O}),g=u&&f&&Mo(()=>{const y=new o("").body;try{return P.isReadableStream(y)}finally{Oy(y)}}),v=Object.assign(Object.create(null),dd);c&&!Mo(()=>new s(Ct.origin,v))&&(delete v.cache,Mo(()=>new s(Ct.origin,v))||(v.cache=dd.cache));const m={stream:g&&(y=>y.body)};l&&["text","arrayBuffer","blob","formData","stream"].forEach(y=>{!m[y]&&(m[y]=(_,O)=>{let R=_&&_[y];if(R)return R.call(_);throw new ge(`Response type '${y}' is not supported`,ge.ERR_NOT_SUPPORT,O)})});const d=async y=>{if(y==null)return 0;if(P.isBlob(y))return y.size;if(P.isArrayBufferView(y)||P.isArrayBuffer(y))return y.byteLength;if(P.isURLSearchParams(y)&&(y=y+""),P.isString(y))return(await h(y)).byteLength},S=async(y,_)=>{const O=P.toFiniteNumber(y.getContentLength());return O??d(_)};return async y=>{let{url:_,method:O,data:R,signal:L,cancelToken:I,timeout:E,onDownloadProgress:M,onUploadProgress:C,responseType:J,headers:$,withCredentials:le="same-origin",fetchOptions:ce,maxContentLength:Q,maxBodyLength:ne,maxRedirects:G}=Bm(y);const _e=P.isNumber(Q)&&Q>-1,Se=P.isNumber(ne)&&ne>-1,Le=Pe=>P.hasOwnProp(y,Pe)?y[Pe]:void 0;let Be=r||fetch;J=J?(J+"").toLowerCase():"text";let Je=Sy([L,I&&I.toAbortSignal()],E),te=null;const pe=Je&&Je.unsubscribe&&(()=>{Je.unsubscribe()});let we,ye=null,Fe=null;const ke=()=>new ge("Request body larger than maxBodyLength limit",ge.ERR_BAD_REQUEST,y,te);try{let Pe;const w=Le("auth");if(w){const N=P.getSafeProp(w,"username")||"",W=P.getSafeProp(w,"password")||"";Pe={username:N,password:W}}let D;if(Ny(_)){if(D=new URL(_,Ct.origin),!Pe&&(D.username||D.password)){const N=hd(D.username),W=hd(D.password);Pe={username:N,password:W}}(D.username||D.password)&&(D.username="",D.password="",_=D.href)}if(Pe&&($.delete("authorization"),$.set("Authorization","Basic "+btoa(Uy((Pe.username||"")+":"+(Pe.password||""))))),_e&&D&&D.protocol==="data:"&&Iy(D.href)>Q)throw new ge("maxContentLength size of "+Q+" exceeded",ge.ERR_BAD_RESPONSE,y,te);const V=P.isSpecCompliantForm(R)&&It.from(Le("headers")).getContentType();let A;if(P.isString(V)&&/^multipart\/form-data(?:\s*;|$)/i.test(V.trim())){const N=It.parseParameters(V);P.hasOwnProp(N,"boundary")&&(A=N.boundary)}if(P.isSpecCompliantForm(R)&&O!=="get"&&O!=="head"&&(Se||C&&p||A!==void 0)&&(R=wy(R,a,Se?ne:1/0,ke,A),$.setContentType(A===void 0?R.type:V),we=R.size),Se&&O!=="get"&&O!=="head"){const N=await d(R);if(typeof N=="number"&&isFinite(N)&&(we=N,N>ne))throw ke()}const ie=Se&&(P.isReadableStream(R)||P.isStream(R)),K=(N,W,X)=>od(N,fd,me=>{if(Se&&me>ne)throw ye=ke();W&&W(me)},X);if(p&&O!=="get"&&O!=="head"&&(C||ie)){if(we=we??await S($,R),we!==0||ie){let N=new s(_,{method:"POST",body:R,duplex:"half"}),W;if(P.isFormData(R)&&(W=N.headers.get("content-type"))&&$.setContentType(W),N.body){const[X,me]=C&&ed(we,Ea(td(C)))||[];R=K(N.body,X,me)}}}else if(ie&&!c&&f&&O!=="get"&&O!=="head")R=K(R);else if(ie&&c&&!p&&O!=="get"&&O!=="head")throw new ge("Stream request bodies are not supported by the current fetch implementation",ge.ERR_NOT_SUPPORT,y,te);P.isString(le)||(le=le?"include":"omit");const ae=c&&"credentials"in s.prototype;if(P.isFormData(R)){const N=$.getContentType();N&&/^multipart\/form-data/i.test(N)&&!/boundary=/i.test(N)&&$.delete("content-type")}$.set("User-Agent","axios/"+Ou,!1);const j=ce==null?ce:Object.assign(Object.create(null),ce);j&&(delete j.body,delete j.headers,delete j.method,delete j.signal,delete j.duplex,delete j.credentials);const oe=Object.assign(Object.create(null),j,{signal:Je,method:O.toUpperCase(),headers:ym($.normalize()),body:R,duplex:"half",credentials:ae?le:void 0});c&&(P.forEach(v,(N,W)=>{oe[W]===void 0&&(oe[W]=N)}),oe.signal===void 0&&(oe.signal=null),oe.body===void 0&&(oe.body=null)),G===0&&(oe.redirect="manual",j&&(j.redirect="manual")),te=c&&new s(_,oe);let H=await(c?Be(te,j):Be(_,oe));const b=It.from(H.headers);if(_e){const N=P.toFiniteNumber(b.getContentLength());if(N!=null&&N>Q)throw new ge("maxContentLength size of "+Q+" exceeded",ge.ERR_BAD_RESPONSE,y,te)}const x=g&&(J==="stream"||J==="response");if(g&&H.body&&(M||_e||x&&pe)){const N={};["status","statusText","headers"].forEach(ze=>{N[ze]=H[ze]});const W=P.toFiniteNumber(b.getContentLength()),[X,me]=M&&ed(W,Ea(td(M),!0))||[];let he=0;const xe=ze=>{if(_e&&(he=ze,he>Q))throw Fe=new ge("maxContentLength size of "+Q+" exceeded",ge.ERR_BAD_RESPONSE,y,te);X&&X(ze)};H=new o(od(H.body,fd,xe,()=>{me&&me(),pe&&pe()}),N)}J=J||"text";let U=await m[P.findKey(m,J)||"text"](H,y);if(_e&&!g&&!x){let N;if(U!=null&&(typeof U.byteLength=="number"?N=U.byteLength:typeof U.size=="number"?N=U.size:typeof U=="string"&&(N=typeof i=="function"?new i().encode(U).byteLength:U.length)),typeof N=="number"&&N>Q)throw new ge("maxContentLength size of "+Q+" exceeded",ge.ERR_BAD_RESPONSE,y,te)}return!x&&pe&&pe(),await new Promise((N,W)=>{Im(N,W,{data:U,headers:It.from(H.headers),status:H.status,statusText:H.statusText,config:y,request:te})})}catch(Pe){if(pe&&pe(),Je&&Je.aborted&&Je.reason instanceof ge){const w=Je.reason;throw w.config=y,te&&(w.request=te),Pe!==w&&Object.defineProperty(w,"cause",{__proto__:null,value:Pe,writable:!0,enumerable:!1,configurable:!0}),w}if(ye)throw te&&!ye.request&&(ye.request=te),ye;if(Fe)throw Fe;if(Pe instanceof ge)throw te&&!Pe.request&&(Pe.request=te),Pe;if(Pe&&Pe.name==="TypeError"&&/Load failed|fetch/i.test(Pe.message)){const w=new ge("Network Error",ge.ERR_NETWORK,y,te,Pe&&Pe.response);throw Object.defineProperty(w,"cause",{__proto__:null,value:Pe.cause||Pe,writable:!0,enumerable:!1,configurable:!0}),w}throw ge.from(Pe,Pe&&Pe.code,y,te,Pe&&Pe.response)}}},By=new Map,Hm=new WeakSet,ky=t=>{const e=Fy(t);return e&&Hm.add(e),e},zy=t=>Hm.has(t),Vm=t=>{const e=Object.create(null),n=t&&P.hasOwnProp(t,"env")&&t.env;["fetch","Request","Response","Blob"].forEach(p=>{n&&P.hasOwnProp(n,p)&&(e[p]=n[p])});const{fetch:i,Request:r,Response:s,Blob:o}=e,a=[r,s,i,o];let l=a.length,c=l,u,f,h=By;for(;c--;)u=a[c],f=h.get(u),f===void 0&&h.set(u,f=c?new Map:ky(e)),h=f;return f};Vm();const Ks={http:k0,xhr:yy,fetch:{get:Vm}};P.forEach(Ks,(t,e)=>{if(t){try{Object.defineProperty(t,"name",{__proto__:null,value:e})}catch{}Object.defineProperty(t,"adapterName",{__proto__:null,value:e})}});const pd=t=>`- ${t}`,Hy=t=>P.isFunction(t)||t===null||t===!1;function Vy(t,e){t=P.isArray(t)?t:[t];const{length:n}=t;let i,r;const s={};for(let o=0;o<n;o++){i=t[o];let a;if(r=i,!Hy(i)&&(r=Ks[(a=String(i)).toLowerCase()],r===void 0))throw new ge(`Unknown adapter '${a}'`);if(r&&(P.isFunction(r)||(r=r.get(e))))break;s[a||"#"+o]=r}if(!r){const o=Object.entries(s).map(([l,c])=>`adapter ${l} `+(c===!1?"is not supported by the environment":"is not available in the build"));let a=n?o.length>1?`since :
`+o.map(pd).join(`
`):" "+pd(o[0]):"as no adapter specified";throw new ge("There is no suitable adapter to dispatch the request "+a,ge.ERR_NOT_SUPPORT)}return r}function Gy(t){return!!t&&(t===Ks.xhr||t===Ks.http||zy(t))}const Zs={getAdapter:Vy,isBuiltinAdapter:Gy,adapters:Ks};function Gm(t,e){const n=P.getSafeProp(t,"url");if(n!=null||P.getSafeProp(t,"baseURL"))return;const i=e(),r=Zs.adapters.http;if(!(r&&i===r&&P.getSafeProp(t,"socketPath"))&&Zs.isBuiltinAdapter(i))throw new ge(`Invalid URL: url cannot be ${n===null?"null":"undefined"} when baseURL is not set`,ge.ERR_INVALID_URL,t)}function gl(t){if(t.cancelToken&&t.cancelToken.throwIfRequested(),t.signal&&t.signal.aborted)throw new lo(null,t)}function Wy(){return typeof performance<"u"&&P.isFunction(performance.now)?()=>performance.now():Date.now}function md(t,e){return Math.max(0,Math.round(t()-e))}function _l(t){const e=P.toSafeFlatObject(t);gl(e),e.headers=It.from(P.getSafeProp(e,"headers")),e.data=hl.call(e,e.transformRequest),["post","put","patch"].indexOf(e.method)!==-1&&e.headers.setContentType("application/x-www-form-urlencoded",!1);const n=Zs.getAdapter(e.adapter||ls.adapter,e);Gm(e,()=>n);const i=Wy(),r=i();return n(e).then(function(o){gl(e),o.duration=md(i,r),e.response=o;try{o.data=hl.call(e,e.transformResponse,o)}finally{delete e.response}return o.headers=It.from(o.headers),o},function(o){if(!Dm(o)&&(gl(e),o&&o.response)){o.response.duration=md(i,r),e.response=o.response;try{o.response.data=hl.call(e,e.transformResponse,o.response)}finally{delete e.response}o.response.headers=It.from(o.response.headers)}return Promise.reject(o)})}const Ha={};["object","boolean","number","function","string","symbol"].forEach((t,e)=>{Ha[t]=function(i){return typeof i===t||"a"+(e<1?"n ":" ")+t}});const gd={};Ha.transitional=function(e,n,i){function r(s,o){return"[Axios v"+Ou+"] Transitional option '"+s+"'"+o+(i?". "+i:"")}return(s,o,a)=>{if(e===!1)throw new ge(r(o," has been removed"+(n?" in "+n:"")),ge.ERR_DEPRECATED);return n&&!gd[o]&&(gd[o]=!0,console.warn(r(o," has been deprecated since v"+n+" and will be removed in the near future"))),e?e(s,o,a):!0}};Ha.spelling=function(e){return(n,i)=>(console.warn(`${i} is likely a misspelling of ${e}`),!0)};function $y(t,e,n){if(typeof t!="object"||t===null)throw new ge("options must be an object",ge.ERR_BAD_OPTION_VALUE);const i=Object.keys(t);let r=i.length;for(;r-- >0;){const s=i[r],o=Object.prototype.hasOwnProperty.call(e,s)?e[s]:void 0;if(o){const a=t[s],l=a===void 0||o(a,s,t);if(l!==!0)throw new ge("option "+s+" must be "+l,ge.ERR_BAD_OPTION_VALUE);continue}if(n!==!0)throw new ge("Unknown option "+s,ge.ERR_BAD_OPTION)}}const ra={assertOptions:$y,validators:Ha},Bt=ra.validators,vl=t=>{if(t==null||P.isPlainObject(t)||t instanceof It)return!0;try{return P.isObject(t)&&P.getSafeProp(t,Symbol.toStringTag)==="AxiosHeaders"&&["toJSON","set","get","has","delete","clear","normalize","concat","toString",Symbol.iterator].every(e=>P.isFunction(P.getSafeProp(t,e)))}catch{return!1}};let pr=class{constructor(e){this.defaults=e||{},this.interceptors={request:new Zf,response:new Zf}}async request(e,n){try{return await this._request(e,n)}catch(i){if(i instanceof Error)try{let r={};Error.captureStackTrace?Error.captureStackTrace(r):r=new Error;const s=r.stack;let o="";if(typeof s=="string"){const a=s.indexOf(`
`);o=a===-1?"":s.slice(a+1)}if(!i.stack)i.stack=o;else if(o){const a=o.indexOf(`
`),l=a===-1?-1:o.indexOf(`
`,a+1),c=l===-1?o:o.slice(l+1),u=String(i.stack),f=F0(i,u),h=f===-1?u:u.slice(0,f),p=f===-1?"":u.slice(f);h.endsWith(c)||(i.stack=h+`
`+o+p)}}catch{}throw i}}_request(e,n){typeof e=="string"?(n=n||{},n.url=e):n=e||{},n=vr(this.defaults,n);const{transitional:i,paramsSerializer:r,headers:s}=n;i!==void 0&&ra.assertOptions(i,{silentJSONParsing:Bt.transitional(Bt.boolean),forcedJSONParsing:Bt.transitional(Bt.boolean),clarifyTimeoutError:Bt.transitional(Bt.boolean),legacyInterceptorReqResOrdering:Bt.transitional(Bt.boolean),advertiseZstdAcceptEncoding:Bt.transitional(Bt.boolean),validateStatusUndefinedResolves:Bt.transitional(Bt.boolean),encodeBasicAuthUsername:Bt.transitional(Bt.boolean)},!1),r!=null&&(P.isFunction(r)?n.paramsSerializer={serialize:r}:ra.assertOptions(r,{encode:Bt.function,serialize:Bt.function},!0)),n.allowAbsoluteUrls!==void 0||(P.hasOwnProp(this.defaults,"allowAbsoluteUrls")&&this.defaults.allowAbsoluteUrls!==void 0?n.allowAbsoluteUrls=this.defaults.allowAbsoluteUrls:n.allowAbsoluteUrls=!0),ra.assertOptions(n,{baseUrl:Bt.spelling("baseURL"),withXsrfToken:Bt.spelling("withXSRFToken")},!0),n.method=(P.getSafeProp(n,"method")||P.getSafeProp(this.defaults,"method")||"get").toLowerCase();const o=P.getSafeProp(s,"common"),a=P.getSafeProp(s,n.method),l=s&&P.merge(vl(o)?o:void 0,vl(a)?a:void 0);s&&P.forEach(Lm.concat("common"),m=>{vl(P.getSafeProp(s,m))&&delete s[m]}),n.headers=It.concat(l,s);const c=[];let u=!0;this.interceptors.request.forEach(function(d){if(typeof d.runWhen=="function"&&d.runWhen(n)===!1)return;u=u&&d.synchronous;const S=n.transitional||Iu;S&&S.legacyInterceptorReqResOrdering?c.unshift(d.fulfilled,d.rejected):c.push(d.fulfilled,d.rejected)});const f=[];this.interceptors.response.forEach(function(d){f.push(d.fulfilled,d.rejected)});let h,p=0,g;if(!u){const m=[_l.bind(this),void 0];for(m.unshift(...c),m.push(...f),g=m.length,h=Promise.resolve(n);p<g;)h=h.then(m[p++],m[p++]);return h}g=c.length;let v=n;for(;p<g;){const m=c[p++],d=c[p++];try{v=m?m(v):v}catch(S){if(!d){h=Promise.reject(S);break}try{const y=d.call(this,S);P.isThenable(y)&&(h=Promise.resolve(y).then(()=>_l.call(this,v)))}catch(y){h=Promise.reject(y)}break}}if(!h)try{h=_l.call(this,v)}catch(m){h=Promise.reject(m)}for(p=0,g=f.length;p<g;)h=h.then(f[p++],f[p++]);return h}getUri(e){e=vr(this.defaults,e),Gm(e,()=>Zs.getAdapter(e.adapter||ls.adapter,e));const n=Nm(e.baseURL,e.url,e.allowAbsoluteUrls,e);return Tm(n,e.params,e.paramsSerializer)}};P.forEach(["delete","get","head","options"],function(e){pr.prototype[e]=async function(n,i){return this.request(vr(i||{},{method:e,url:n,data:i&&P.hasOwnProp(i,"data")?i.data:void 0}))}});P.forEach(["post","put","patch","query"],function(e){function n(i){return async function(s,o,a){return this.request(vr(a||{},{method:e,headers:i?{"Content-Type":"multipart/form-data"}:{},url:s,data:o}))}}pr.prototype[e]=n(),e!=="query"&&(pr.prototype[e+"Form"]=n(!0))});let Xy=class Wm{constructor(e){if(typeof e!="function")throw new TypeError("executor must be a function.");let n;this.promise=new Promise(function(s){n=s});const i=this;this.promise.then(r=>{if(!i._listeners)return;let s=i._listeners.length;for(;s-- >0;)i._listeners[s](r);i._listeners=null}),this.promise.then=r=>{let s;const o=new Promise(a=>{i.subscribe(a),s=a}).then(r);return o.cancel=function(){i.unsubscribe(s)},o},e(function(s,o,a){i.reason||(i.reason=new lo(s,o,a),n(i.reason))})}throwIfRequested(){if(this.reason)throw this.reason}subscribe(e){if(this.reason){e(this.reason);return}this._listeners?this._listeners.push(e):this._listeners=[e]}unsubscribe(e){if(!this._listeners)return;const n=this._listeners.indexOf(e);n!==-1&&this._listeners.splice(n,1)}toAbortSignal(){const e=new AbortController,n=i=>{e.abort(i)};return this.subscribe(n),e.signal.unsubscribe=()=>this.unsubscribe(n),e.signal}static source(){let e;return{token:new Wm(function(r){e=r}),cancel:e}}};function qy(t){return function(n){return t.apply(null,n)}}function jy(t){return P.isObject(t)&&t.isAxiosError===!0}const sa={Continue:100,SwitchingProtocols:101,Processing:102,EarlyHints:103,Ok:200,Created:201,Accepted:202,NonAuthoritativeInformation:203,NoContent:204,ResetContent:205,PartialContent:206,MultiStatus:207,AlreadyReported:208,ImUsed:226,MultipleChoices:300,MovedPermanently:301,Found:302,SeeOther:303,NotModified:304,UseProxy:305,Unused:306,TemporaryRedirect:307,PermanentRedirect:308,BadRequest:400,Unauthorized:401,PaymentRequired:402,Forbidden:403,NotFound:404,MethodNotAllowed:405,NotAcceptable:406,ProxyAuthenticationRequired:407,RequestTimeout:408,Conflict:409,Gone:410,LengthRequired:411,PreconditionFailed:412,PayloadTooLarge:413,ContentTooLarge:413,UriTooLong:414,UnsupportedMediaType:415,RangeNotSatisfiable:416,ExpectationFailed:417,ImATeapot:418,MisdirectedRequest:421,UnprocessableEntity:422,UnprocessableContent:422,Locked:423,FailedDependency:424,TooEarly:425,UpgradeRequired:426,PreconditionRequired:428,TooManyRequests:429,RequestHeaderFieldsTooLarge:431,UnavailableForLegalReasons:451,InternalServerError:500,NotImplemented:501,BadGateway:502,ServiceUnavailable:503,GatewayTimeout:504,HttpVersionNotSupported:505,VariantAlsoNegotiates:506,InsufficientStorage:507,LoopDetected:508,NotExtended:510,NetworkAuthenticationRequired:511,WebServerReturnsAnUnknownError:520,WebServerIsDown:521,ConnectionTimedOut:522,OriginIsUnreachable:523,TimeoutOccurred:524,SslHandshakeFailed:525,InvalidSslCertificate:526};Object.entries(sa).forEach(([t,e])=>{sa[e]===void 0&&(sa[e]=t)});function $m(t){const e=new pr(t),n=dm(pr.prototype.request,e);return P.extend(n,pr.prototype,e,{allOwnKeys:!0}),P.extend(n,e,null,{allOwnKeys:!0}),n.create=function(r){return $m(vr(t,r))},n}const Tt=$m(ls);Tt.Axios=pr;Tt.CanceledError=lo;Tt.CancelToken=Xy;Tt.isCancel=Dm;Tt.VERSION=Ou;Tt.toFormData=za;Tt.AxiosError=ge;Tt.Cancel=Tt.CanceledError;Tt.all=function(e){return Promise.all(e)};Tt.spread=qy;Tt.isAxiosError=jy;Tt.mergeConfig=vr;Tt.AxiosHeaders=It;Tt.formToJSON=t=>Pm(P.isHTMLForm(t)?new FormData(t):t);Tt.getAdapter=Zs.getAdapter;Tt.HttpStatusCode=sa;Tt.default=Tt;const{Axios:A2,AxiosError:R2,CanceledError:C2,isCancel:P2,CancelToken:L2,VERSION:D2,all:I2,Cancel:U2,isAxiosError:O2,spread:N2,toFormData:F2,AxiosHeaders:B2,HttpStatusCode:k2,formToJSON:z2,getAdapter:H2,mergeConfig:V2,create:G2}=Tt;class Yy{constructor(e=""){this.client=Tt.create({baseURL:e,timeout:1e4,headers:{"Content-Type":"application/json"}})}async get(e){return(await this.client.get(e)).data}async post(e,n){return(await this.client.post(e,n??{})).data}async put(e,n){return(await this.client.put(e,n??{})).data}async del(e){return(await this.client.delete(e)).data}async getBlob(e){return(await this.client.get(e,{responseType:"blob"})).data}}const Va=new Yy(""),_d=new Map;function Ky(t){const e=t.strings,n=t.classes.map(([r,s,o,a,l,c,u,f])=>({id:r,name:e[s]??"",module:e[o]??"",file:e[a]??"",line:l,doc:e[c]??"",bases:u.map(h=>e[h]??""),methods:f.map(([h,p,g])=>({name:e[h]??"",signature:e[p]??"()",kind:e[g]??"member"}))})),i=t.edges.map(([r,s,o])=>({srcId:r,dstId:s,kind:e[o]??"uses"}));return{classes:n,edges:i}}async function Ms(t,e){const n=await Va.get(t);if(!e(n)){const i=typeof n=="string"?"text/HTML instead of JSON":"JSON with an unexpected shape";throw new Error(`${t} returned ${i}; the server must expose docs/deck_data at ./deck_data/`)}return n}function xl(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)}async function Zy(){const[t,e,n,i,r]=await Promise.all([Ms("./deck_data/metadata.json",xl),Ms("./deck_data/phases.json",Array.isArray),Ms("./deck_data/milestones.json",Array.isArray),Ms("./deck_data/uml.bundle.json",o=>xl(o)&&Array.isArray(o.strings)&&Array.isArray(o.classes)&&Array.isArray(o.edges)),Ms("./deck_data/modules.bundle.json",o=>xl(o)&&Array.isArray(o.modules))]),s=Ky(i);return{metadata:t,phases:e,milestones:n,classes:s.classes,edges:s.edges,modules:r.modules}}async function Jy(t){const e=_d.get(t);if(e)return e;const n=await Va.get(`./deck_data/cfg/${t}.json`);return _d.set(t,n),n}const Qy=new Set(["main","phase","milestones","milestone","uml","module"]);function vd(t){const e=t.replace(/^#\/?/,""),[n,i]=e.split("?"),r=Qy.has(n)?n:"main",s=new URLSearchParams(i??""),o=s.get("cls"),a=s.get("tab");return{page:r,tab:a==="plan"||a==="progress"?a:void 0,p:s.get("p")??void 0,m:s.get("m")??void 0,mod:s.get("mod")??void 0,cls:o!==null&&Number.isFinite(Number(o))?Number(o):void 0,fn:s.get("fn")??void 0}}function eS(t){const e=new URLSearchParams;t.p&&e.set("p",t.p),t.m&&e.set("m",t.m),t.mod&&e.set("mod",t.mod),t.cls!==void 0&&e.set("cls",String(t.cls)),t.fn&&e.set("fn",t.fn),t.tab&&e.set("tab",t.tab);const n=e.toString();return`#/${t.page}${n?`?${n}`:""}`}function tS(){const t=Lt(vd(window.location.hash));function e(){t.value=vd(window.location.hash)}function n(i){const r=eS(i);window.location.hash!==r?window.location.hash=r:t.value=i}return ro(()=>{window.addEventListener("hashchange",e),window.location.hash||(window.location.hash="#/main")}),Ua(()=>{window.removeEventListener("hashchange",e)}),{nav:t,navigate:n}}/**
 * @license
 * Copyright 2010-2024 Three.js Authors
 * SPDX-License-Identifier: MIT
 */const Nu="170",nS=0,xd=1,iS=2,Xm=1,rS=2,ni=3,Hi=0,tn=1,ai=2,Ni=0,$r=1,yd=2,Sd=3,Md=4,sS=5,sr=100,oS=101,aS=102,lS=103,cS=104,uS=200,fS=201,dS=202,hS=203,Sc=204,Mc=205,pS=206,mS=207,gS=208,_S=209,vS=210,xS=211,yS=212,SS=213,MS=214,Ec=0,bc=1,Tc=2,Zr=3,wc=4,Ac=5,Rc=6,Cc=7,qm=0,ES=1,bS=2,Fi=0,TS=1,wS=2,AS=3,RS=4,CS=5,PS=6,LS=7,jm=300,Jr=301,Qr=302,Pc=303,Lc=304,Ga=306,Dc=1e3,ur=1001,Ic=1002,Rn=1003,DS=1004,Eo=1005,kn=1006,yl=1007,fr=1008,_i=1009,Ym=1010,Km=1011,Js=1012,Fu=1013,xr=1014,li=1015,co=1016,Bu=1017,ku=1018,es=1020,Zm=35902,Jm=1021,Qm=1022,Tn=1023,eg=1024,tg=1025,Xr=1026,ts=1027,ng=1028,zu=1029,ig=1030,Hu=1031,Vu=1033,oa=33776,aa=33777,la=33778,ca=33779,Uc=35840,Oc=35841,Nc=35842,Fc=35843,Bc=36196,kc=37492,zc=37496,Hc=37808,Vc=37809,Gc=37810,Wc=37811,$c=37812,Xc=37813,qc=37814,jc=37815,Yc=37816,Kc=37817,Zc=37818,Jc=37819,Qc=37820,eu=37821,ua=36492,tu=36494,nu=36495,rg=36283,iu=36284,ru=36285,su=36286,IS=3200,US=3201,OS=0,NS=1,Ui="",hn="srgb",cs="srgb-linear",Wa="linear",ut="srgb",wr=7680,Ed=519,FS=512,BS=513,kS=514,sg=515,zS=516,HS=517,VS=518,GS=519,bd=35044,Td="300 es",ci=2e3,ba=2001;class us{addEventListener(e,n){this._listeners===void 0&&(this._listeners={});const i=this._listeners;i[e]===void 0&&(i[e]=[]),i[e].indexOf(n)===-1&&i[e].push(n)}hasEventListener(e,n){if(this._listeners===void 0)return!1;const i=this._listeners;return i[e]!==void 0&&i[e].indexOf(n)!==-1}removeEventListener(e,n){if(this._listeners===void 0)return;const r=this._listeners[e];if(r!==void 0){const s=r.indexOf(n);s!==-1&&r.splice(s,1)}}dispatchEvent(e){if(this._listeners===void 0)return;const i=this._listeners[e.type];if(i!==void 0){e.target=this;const r=i.slice(0);for(let s=0,o=r.length;s<o;s++)r[s].call(this,e);e.target=null}}}const Wt=["00","01","02","03","04","05","06","07","08","09","0a","0b","0c","0d","0e","0f","10","11","12","13","14","15","16","17","18","19","1a","1b","1c","1d","1e","1f","20","21","22","23","24","25","26","27","28","29","2a","2b","2c","2d","2e","2f","30","31","32","33","34","35","36","37","38","39","3a","3b","3c","3d","3e","3f","40","41","42","43","44","45","46","47","48","49","4a","4b","4c","4d","4e","4f","50","51","52","53","54","55","56","57","58","59","5a","5b","5c","5d","5e","5f","60","61","62","63","64","65","66","67","68","69","6a","6b","6c","6d","6e","6f","70","71","72","73","74","75","76","77","78","79","7a","7b","7c","7d","7e","7f","80","81","82","83","84","85","86","87","88","89","8a","8b","8c","8d","8e","8f","90","91","92","93","94","95","96","97","98","99","9a","9b","9c","9d","9e","9f","a0","a1","a2","a3","a4","a5","a6","a7","a8","a9","aa","ab","ac","ad","ae","af","b0","b1","b2","b3","b4","b5","b6","b7","b8","b9","ba","bb","bc","bd","be","bf","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","ca","cb","cc","cd","ce","cf","d0","d1","d2","d3","d4","d5","d6","d7","d8","d9","da","db","dc","dd","de","df","e0","e1","e2","e3","e4","e5","e6","e7","e8","e9","ea","eb","ec","ed","ee","ef","f0","f1","f2","f3","f4","f5","f6","f7","f8","f9","fa","fb","fc","fd","fe","ff"],Sl=Math.PI/180,ou=180/Math.PI;function uo(){const t=Math.random()*4294967295|0,e=Math.random()*4294967295|0,n=Math.random()*4294967295|0,i=Math.random()*4294967295|0;return(Wt[t&255]+Wt[t>>8&255]+Wt[t>>16&255]+Wt[t>>24&255]+"-"+Wt[e&255]+Wt[e>>8&255]+"-"+Wt[e>>16&15|64]+Wt[e>>24&255]+"-"+Wt[n&63|128]+Wt[n>>8&255]+"-"+Wt[n>>16&255]+Wt[n>>24&255]+Wt[i&255]+Wt[i>>8&255]+Wt[i>>16&255]+Wt[i>>24&255]).toLowerCase()}function Qt(t,e,n){return Math.max(e,Math.min(n,t))}function WS(t,e){return(t%e+e)%e}function Ml(t,e,n){return(1-n)*t+n*e}function Es(t,e){switch(e.constructor){case Float32Array:return t;case Uint32Array:return t/4294967295;case Uint16Array:return t/65535;case Uint8Array:return t/255;case Int32Array:return Math.max(t/2147483647,-1);case Int16Array:return Math.max(t/32767,-1);case Int8Array:return Math.max(t/127,-1);default:throw new Error("Invalid component type.")}}function Jt(t,e){switch(e.constructor){case Float32Array:return t;case Uint32Array:return Math.round(t*4294967295);case Uint16Array:return Math.round(t*65535);case Uint8Array:return Math.round(t*255);case Int32Array:return Math.round(t*2147483647);case Int16Array:return Math.round(t*32767);case Int8Array:return Math.round(t*127);default:throw new Error("Invalid component type.")}}class pt{constructor(e=0,n=0){pt.prototype.isVector2=!0,this.x=e,this.y=n}get width(){return this.x}set width(e){this.x=e}get height(){return this.y}set height(e){this.y=e}set(e,n){return this.x=e,this.y=n,this}setScalar(e){return this.x=e,this.y=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y)}copy(e){return this.x=e.x,this.y=e.y,this}add(e){return this.x+=e.x,this.y+=e.y,this}addScalar(e){return this.x+=e,this.y+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this}subScalar(e){return this.x-=e,this.y-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this}multiply(e){return this.x*=e.x,this.y*=e.y,this}multiplyScalar(e){return this.x*=e,this.y*=e,this}divide(e){return this.x/=e.x,this.y/=e.y,this}divideScalar(e){return this.multiplyScalar(1/e)}applyMatrix3(e){const n=this.x,i=this.y,r=e.elements;return this.x=r[0]*n+r[3]*i+r[6],this.y=r[1]*n+r[4]*i+r[7],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(e){return this.x*e.x+this.y*e.y}cross(e){return this.x*e.y-this.y*e.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(e){const n=Math.sqrt(this.lengthSq()*e.lengthSq());if(n===0)return Math.PI/2;const i=this.dot(e)/n;return Math.acos(Qt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const n=this.x-e.x,i=this.y-e.y;return n*n+i*i}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this}equals(e){return e.x===this.x&&e.y===this.y}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this}rotateAround(e,n){const i=Math.cos(n),r=Math.sin(n),s=this.x-e.x,o=this.y-e.y;return this.x=s*i-o*r+e.x,this.y=s*r+o*i+e.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}}class Ke{constructor(e,n,i,r,s,o,a,l,c){Ke.prototype.isMatrix3=!0,this.elements=[1,0,0,0,1,0,0,0,1],e!==void 0&&this.set(e,n,i,r,s,o,a,l,c)}set(e,n,i,r,s,o,a,l,c){const u=this.elements;return u[0]=e,u[1]=r,u[2]=a,u[3]=n,u[4]=s,u[5]=l,u[6]=i,u[7]=o,u[8]=c,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(e){const n=this.elements,i=e.elements;return n[0]=i[0],n[1]=i[1],n[2]=i[2],n[3]=i[3],n[4]=i[4],n[5]=i[5],n[6]=i[6],n[7]=i[7],n[8]=i[8],this}extractBasis(e,n,i){return e.setFromMatrix3Column(this,0),n.setFromMatrix3Column(this,1),i.setFromMatrix3Column(this,2),this}setFromMatrix4(e){const n=e.elements;return this.set(n[0],n[4],n[8],n[1],n[5],n[9],n[2],n[6],n[10]),this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,n){const i=e.elements,r=n.elements,s=this.elements,o=i[0],a=i[3],l=i[6],c=i[1],u=i[4],f=i[7],h=i[2],p=i[5],g=i[8],v=r[0],m=r[3],d=r[6],S=r[1],y=r[4],_=r[7],O=r[2],R=r[5],L=r[8];return s[0]=o*v+a*S+l*O,s[3]=o*m+a*y+l*R,s[6]=o*d+a*_+l*L,s[1]=c*v+u*S+f*O,s[4]=c*m+u*y+f*R,s[7]=c*d+u*_+f*L,s[2]=h*v+p*S+g*O,s[5]=h*m+p*y+g*R,s[8]=h*d+p*_+g*L,this}multiplyScalar(e){const n=this.elements;return n[0]*=e,n[3]*=e,n[6]*=e,n[1]*=e,n[4]*=e,n[7]*=e,n[2]*=e,n[5]*=e,n[8]*=e,this}determinant(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8];return n*o*u-n*a*c-i*s*u+i*a*l+r*s*c-r*o*l}invert(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8],f=u*o-a*c,h=a*l-u*s,p=c*s-o*l,g=n*f+i*h+r*p;if(g===0)return this.set(0,0,0,0,0,0,0,0,0);const v=1/g;return e[0]=f*v,e[1]=(r*c-u*i)*v,e[2]=(a*i-r*o)*v,e[3]=h*v,e[4]=(u*n-r*l)*v,e[5]=(r*s-a*n)*v,e[6]=p*v,e[7]=(i*l-c*n)*v,e[8]=(o*n-i*s)*v,this}transpose(){let e;const n=this.elements;return e=n[1],n[1]=n[3],n[3]=e,e=n[2],n[2]=n[6],n[6]=e,e=n[5],n[5]=n[7],n[7]=e,this}getNormalMatrix(e){return this.setFromMatrix4(e).invert().transpose()}transposeIntoArray(e){const n=this.elements;return e[0]=n[0],e[1]=n[3],e[2]=n[6],e[3]=n[1],e[4]=n[4],e[5]=n[7],e[6]=n[2],e[7]=n[5],e[8]=n[8],this}setUvTransform(e,n,i,r,s,o,a){const l=Math.cos(s),c=Math.sin(s);return this.set(i*l,i*c,-i*(l*o+c*a)+o+e,-r*c,r*l,-r*(-c*o+l*a)+a+n,0,0,1),this}scale(e,n){return this.premultiply(El.makeScale(e,n)),this}rotate(e){return this.premultiply(El.makeRotation(-e)),this}translate(e,n){return this.premultiply(El.makeTranslation(e,n)),this}makeTranslation(e,n){return e.isVector2?this.set(1,0,e.x,0,1,e.y,0,0,1):this.set(1,0,e,0,1,n,0,0,1),this}makeRotation(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,-i,0,i,n,0,0,0,1),this}makeScale(e,n){return this.set(e,0,0,0,n,0,0,0,1),this}equals(e){const n=this.elements,i=e.elements;for(let r=0;r<9;r++)if(n[r]!==i[r])return!1;return!0}fromArray(e,n=0){for(let i=0;i<9;i++)this.elements[i]=e[i+n];return this}toArray(e=[],n=0){const i=this.elements;return e[n]=i[0],e[n+1]=i[1],e[n+2]=i[2],e[n+3]=i[3],e[n+4]=i[4],e[n+5]=i[5],e[n+6]=i[6],e[n+7]=i[7],e[n+8]=i[8],e}clone(){return new this.constructor().fromArray(this.elements)}}const El=new Ke;function og(t){for(let e=t.length-1;e>=0;--e)if(t[e]>=65535)return!0;return!1}function Ta(t){return document.createElementNS("http://www.w3.org/1999/xhtml",t)}function $S(){const t=Ta("canvas");return t.style.display="block",t}const wd={};function Ds(t){t in wd||(wd[t]=!0,console.warn(t))}function XS(t,e,n){return new Promise(function(i,r){function s(){switch(t.clientWaitSync(e,t.SYNC_FLUSH_COMMANDS_BIT,0)){case t.WAIT_FAILED:r();break;case t.TIMEOUT_EXPIRED:setTimeout(s,n);break;default:i()}}setTimeout(s,n)})}function qS(t){const e=t.elements;e[2]=.5*e[2]+.5*e[3],e[6]=.5*e[6]+.5*e[7],e[10]=.5*e[10]+.5*e[11],e[14]=.5*e[14]+.5*e[15]}function jS(t){const e=t.elements;e[11]===-1?(e[10]=-e[10]-1,e[14]=-e[14]):(e[10]=-e[10],e[14]=-e[14]+1)}const nt={enabled:!0,workingColorSpace:cs,spaces:{},convert:function(t,e,n){return this.enabled===!1||e===n||!e||!n||(this.spaces[e].transfer===ut&&(t.r=hi(t.r),t.g=hi(t.g),t.b=hi(t.b)),this.spaces[e].primaries!==this.spaces[n].primaries&&(t.applyMatrix3(this.spaces[e].toXYZ),t.applyMatrix3(this.spaces[n].fromXYZ)),this.spaces[n].transfer===ut&&(t.r=qr(t.r),t.g=qr(t.g),t.b=qr(t.b))),t},fromWorkingColorSpace:function(t,e){return this.convert(t,this.workingColorSpace,e)},toWorkingColorSpace:function(t,e){return this.convert(t,e,this.workingColorSpace)},getPrimaries:function(t){return this.spaces[t].primaries},getTransfer:function(t){return t===Ui?Wa:this.spaces[t].transfer},getLuminanceCoefficients:function(t,e=this.workingColorSpace){return t.fromArray(this.spaces[e].luminanceCoefficients)},define:function(t){Object.assign(this.spaces,t)},_getMatrix:function(t,e,n){return t.copy(this.spaces[e].toXYZ).multiply(this.spaces[n].fromXYZ)},_getDrawingBufferColorSpace:function(t){return this.spaces[t].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(t=this.workingColorSpace){return this.spaces[t].workingColorSpaceConfig.unpackColorSpace}};function hi(t){return t<.04045?t*.0773993808:Math.pow(t*.9478672986+.0521327014,2.4)}function qr(t){return t<.0031308?t*12.92:1.055*Math.pow(t,.41666)-.055}const Ad=[.64,.33,.3,.6,.15,.06],Rd=[.2126,.7152,.0722],Cd=[.3127,.329],Pd=new Ke().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),Ld=new Ke().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);nt.define({[cs]:{primaries:Ad,whitePoint:Cd,transfer:Wa,toXYZ:Pd,fromXYZ:Ld,luminanceCoefficients:Rd,workingColorSpaceConfig:{unpackColorSpace:hn},outputColorSpaceConfig:{drawingBufferColorSpace:hn}},[hn]:{primaries:Ad,whitePoint:Cd,transfer:ut,toXYZ:Pd,fromXYZ:Ld,luminanceCoefficients:Rd,outputColorSpaceConfig:{drawingBufferColorSpace:hn}}});let Ar;class YS{static getDataURL(e){if(/^data:/i.test(e.src)||typeof HTMLCanvasElement>"u")return e.src;let n;if(e instanceof HTMLCanvasElement)n=e;else{Ar===void 0&&(Ar=Ta("canvas")),Ar.width=e.width,Ar.height=e.height;const i=Ar.getContext("2d");e instanceof ImageData?i.putImageData(e,0,0):i.drawImage(e,0,0,e.width,e.height),n=Ar}return n.width>2048||n.height>2048?(console.warn("THREE.ImageUtils.getDataURL: Image converted to jpg for performance reasons",e),n.toDataURL("image/jpeg",.6)):n.toDataURL("image/png")}static sRGBToLinear(e){if(typeof HTMLImageElement<"u"&&e instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&e instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&e instanceof ImageBitmap){const n=Ta("canvas");n.width=e.width,n.height=e.height;const i=n.getContext("2d");i.drawImage(e,0,0,e.width,e.height);const r=i.getImageData(0,0,e.width,e.height),s=r.data;for(let o=0;o<s.length;o++)s[o]=hi(s[o]/255)*255;return i.putImageData(r,0,0),n}else if(e.data){const n=e.data.slice(0);for(let i=0;i<n.length;i++)n instanceof Uint8Array||n instanceof Uint8ClampedArray?n[i]=Math.floor(hi(n[i]/255)*255):n[i]=hi(n[i]);return{data:n,width:e.width,height:e.height}}else return console.warn("THREE.ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied."),e}}let KS=0;class ag{constructor(e=null){this.isSource=!0,Object.defineProperty(this,"id",{value:KS++}),this.uuid=uo(),this.data=e,this.dataReady=!0,this.version=0}set needsUpdate(e){e===!0&&this.version++}toJSON(e){const n=e===void 0||typeof e=="string";if(!n&&e.images[this.uuid]!==void 0)return e.images[this.uuid];const i={uuid:this.uuid,url:""},r=this.data;if(r!==null){let s;if(Array.isArray(r)){s=[];for(let o=0,a=r.length;o<a;o++)r[o].isDataTexture?s.push(bl(r[o].image)):s.push(bl(r[o]))}else s=bl(r);i.url=s}return n||(e.images[this.uuid]=i),i}}function bl(t){return typeof HTMLImageElement<"u"&&t instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&t instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&t instanceof ImageBitmap?YS.getDataURL(t):t.data?{data:Array.from(t.data),width:t.width,height:t.height,type:t.data.constructor.name}:(console.warn("THREE.Texture: Unable to serialize Texture."),{})}let ZS=0;class nn extends us{constructor(e=nn.DEFAULT_IMAGE,n=nn.DEFAULT_MAPPING,i=ur,r=ur,s=kn,o=fr,a=Tn,l=_i,c=nn.DEFAULT_ANISOTROPY,u=Ui){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:ZS++}),this.uuid=uo(),this.name="",this.source=new ag(e),this.mipmaps=[],this.mapping=n,this.channel=0,this.wrapS=i,this.wrapT=r,this.magFilter=s,this.minFilter=o,this.anisotropy=c,this.format=a,this.internalFormat=null,this.type=l,this.offset=new pt(0,0),this.repeat=new pt(1,1),this.center=new pt(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new Ke,this.generateMipmaps=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=u,this.userData={},this.version=0,this.onUpdate=null,this.isRenderTargetTexture=!1,this.pmremVersion=0}get image(){return this.source.data}set image(e=null){this.source.data=e}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}clone(){return new this.constructor().copy(this)}copy(e){return this.name=e.name,this.source=e.source,this.mipmaps=e.mipmaps.slice(0),this.mapping=e.mapping,this.channel=e.channel,this.wrapS=e.wrapS,this.wrapT=e.wrapT,this.magFilter=e.magFilter,this.minFilter=e.minFilter,this.anisotropy=e.anisotropy,this.format=e.format,this.internalFormat=e.internalFormat,this.type=e.type,this.offset.copy(e.offset),this.repeat.copy(e.repeat),this.center.copy(e.center),this.rotation=e.rotation,this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrix.copy(e.matrix),this.generateMipmaps=e.generateMipmaps,this.premultiplyAlpha=e.premultiplyAlpha,this.flipY=e.flipY,this.unpackAlignment=e.unpackAlignment,this.colorSpace=e.colorSpace,this.userData=JSON.parse(JSON.stringify(e.userData)),this.needsUpdate=!0,this}toJSON(e){const n=e===void 0||typeof e=="string";if(!n&&e.textures[this.uuid]!==void 0)return e.textures[this.uuid];const i={metadata:{version:4.6,type:"Texture",generator:"Texture.toJSON"},uuid:this.uuid,name:this.name,image:this.source.toJSON(e).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(i.userData=this.userData),n||(e.textures[this.uuid]=i),i}dispose(){this.dispatchEvent({type:"dispose"})}transformUv(e){if(this.mapping!==jm)return e;if(e.applyMatrix3(this.matrix),e.x<0||e.x>1)switch(this.wrapS){case Dc:e.x=e.x-Math.floor(e.x);break;case ur:e.x=e.x<0?0:1;break;case Ic:Math.abs(Math.floor(e.x)%2)===1?e.x=Math.ceil(e.x)-e.x:e.x=e.x-Math.floor(e.x);break}if(e.y<0||e.y>1)switch(this.wrapT){case Dc:e.y=e.y-Math.floor(e.y);break;case ur:e.y=e.y<0?0:1;break;case Ic:Math.abs(Math.floor(e.y)%2)===1?e.y=Math.ceil(e.y)-e.y:e.y=e.y-Math.floor(e.y);break}return this.flipY&&(e.y=1-e.y),e}set needsUpdate(e){e===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(e){e===!0&&this.pmremVersion++}}nn.DEFAULT_IMAGE=null;nn.DEFAULT_MAPPING=jm;nn.DEFAULT_ANISOTROPY=1;class bt{constructor(e=0,n=0,i=0,r=1){bt.prototype.isVector4=!0,this.x=e,this.y=n,this.z=i,this.w=r}get width(){return this.z}set width(e){this.z=e}get height(){return this.w}set height(e){this.w=e}set(e,n,i,r){return this.x=e,this.y=n,this.z=i,this.w=r,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this.w=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setW(e){return this.w=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;case 2:this.z=n;break;case 3:this.w=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this.w=e.w!==void 0?e.w:1,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this.w+=e.w,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this.w+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this.z=e.z+n.z,this.w=e.w+n.w,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this.z+=e.z*n,this.w+=e.w*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this.w-=e.w,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this.w-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this.z=e.z-n.z,this.w=e.w-n.w,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this.w*=e.w,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this.w*=e,this}applyMatrix4(e){const n=this.x,i=this.y,r=this.z,s=this.w,o=e.elements;return this.x=o[0]*n+o[4]*i+o[8]*r+o[12]*s,this.y=o[1]*n+o[5]*i+o[9]*r+o[13]*s,this.z=o[2]*n+o[6]*i+o[10]*r+o[14]*s,this.w=o[3]*n+o[7]*i+o[11]*r+o[15]*s,this}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this.w/=e.w,this}divideScalar(e){return this.multiplyScalar(1/e)}setAxisAngleFromQuaternion(e){this.w=2*Math.acos(e.w);const n=Math.sqrt(1-e.w*e.w);return n<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=e.x/n,this.y=e.y/n,this.z=e.z/n),this}setAxisAngleFromRotationMatrix(e){let n,i,r,s;const l=e.elements,c=l[0],u=l[4],f=l[8],h=l[1],p=l[5],g=l[9],v=l[2],m=l[6],d=l[10];if(Math.abs(u-h)<.01&&Math.abs(f-v)<.01&&Math.abs(g-m)<.01){if(Math.abs(u+h)<.1&&Math.abs(f+v)<.1&&Math.abs(g+m)<.1&&Math.abs(c+p+d-3)<.1)return this.set(1,0,0,0),this;n=Math.PI;const y=(c+1)/2,_=(p+1)/2,O=(d+1)/2,R=(u+h)/4,L=(f+v)/4,I=(g+m)/4;return y>_&&y>O?y<.01?(i=0,r=.707106781,s=.707106781):(i=Math.sqrt(y),r=R/i,s=L/i):_>O?_<.01?(i=.707106781,r=0,s=.707106781):(r=Math.sqrt(_),i=R/r,s=I/r):O<.01?(i=.707106781,r=.707106781,s=0):(s=Math.sqrt(O),i=L/s,r=I/s),this.set(i,r,s,n),this}let S=Math.sqrt((m-g)*(m-g)+(f-v)*(f-v)+(h-u)*(h-u));return Math.abs(S)<.001&&(S=1),this.x=(m-g)/S,this.y=(f-v)/S,this.z=(h-u)/S,this.w=Math.acos((c+p+d-1)/2),this}setFromMatrixPosition(e){const n=e.elements;return this.x=n[12],this.y=n[13],this.z=n[14],this.w=n[15],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this.w=Math.min(this.w,e.w),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this.w=Math.max(this.w,e.w),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this.z=Math.max(e.z,Math.min(n.z,this.z)),this.w=Math.max(e.w,Math.min(n.w,this.w)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this.z=Math.max(e,Math.min(n,this.z)),this.w=Math.max(e,Math.min(n,this.w)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z+this.w*e.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this.z+=(e.z-this.z)*n,this.w+=(e.w-this.w)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this.z=e.z+(n.z-e.z)*i,this.w=e.w+(n.w-e.w)*i,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z&&e.w===this.w}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this.z=e[n+2],this.w=e[n+3],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e[n+2]=this.z,e[n+3]=this.w,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this.z=e.getZ(n),this.w=e.getW(n),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}}class JS extends us{constructor(e=1,n=1,i={}){super(),this.isRenderTarget=!0,this.width=e,this.height=n,this.depth=1,this.scissor=new bt(0,0,e,n),this.scissorTest=!1,this.viewport=new bt(0,0,e,n);const r={width:e,height:n,depth:1};i=Object.assign({generateMipmaps:!1,internalFormat:null,minFilter:kn,depthBuffer:!0,stencilBuffer:!1,resolveDepthBuffer:!0,resolveStencilBuffer:!0,depthTexture:null,samples:0,count:1},i);const s=new nn(r,i.mapping,i.wrapS,i.wrapT,i.magFilter,i.minFilter,i.format,i.type,i.anisotropy,i.colorSpace);s.flipY=!1,s.generateMipmaps=i.generateMipmaps,s.internalFormat=i.internalFormat,this.textures=[];const o=i.count;for(let a=0;a<o;a++)this.textures[a]=s.clone(),this.textures[a].isRenderTargetTexture=!0;this.depthBuffer=i.depthBuffer,this.stencilBuffer=i.stencilBuffer,this.resolveDepthBuffer=i.resolveDepthBuffer,this.resolveStencilBuffer=i.resolveStencilBuffer,this.depthTexture=i.depthTexture,this.samples=i.samples}get texture(){return this.textures[0]}set texture(e){this.textures[0]=e}setSize(e,n,i=1){if(this.width!==e||this.height!==n||this.depth!==i){this.width=e,this.height=n,this.depth=i;for(let r=0,s=this.textures.length;r<s;r++)this.textures[r].image.width=e,this.textures[r].image.height=n,this.textures[r].image.depth=i;this.dispose()}this.viewport.set(0,0,e,n),this.scissor.set(0,0,e,n)}clone(){return new this.constructor().copy(this)}copy(e){this.width=e.width,this.height=e.height,this.depth=e.depth,this.scissor.copy(e.scissor),this.scissorTest=e.scissorTest,this.viewport.copy(e.viewport),this.textures.length=0;for(let i=0,r=e.textures.length;i<r;i++)this.textures[i]=e.textures[i].clone(),this.textures[i].isRenderTargetTexture=!0;const n=Object.assign({},e.texture.image);return this.texture.source=new ag(n),this.depthBuffer=e.depthBuffer,this.stencilBuffer=e.stencilBuffer,this.resolveDepthBuffer=e.resolveDepthBuffer,this.resolveStencilBuffer=e.resolveStencilBuffer,e.depthTexture!==null&&(this.depthTexture=e.depthTexture.clone()),this.samples=e.samples,this}dispose(){this.dispatchEvent({type:"dispose"})}}class yr extends JS{constructor(e=1,n=1,i={}){super(e,n,i),this.isWebGLRenderTarget=!0}}class lg extends nn{constructor(e=null,n=1,i=1,r=1){super(null),this.isDataArrayTexture=!0,this.image={data:e,width:n,height:i,depth:r},this.magFilter=Rn,this.minFilter=Rn,this.wrapR=ur,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1,this.layerUpdates=new Set}addLayerUpdate(e){this.layerUpdates.add(e)}clearLayerUpdates(){this.layerUpdates.clear()}}class QS extends nn{constructor(e=null,n=1,i=1,r=1){super(null),this.isData3DTexture=!0,this.image={data:e,width:n,height:i,depth:r},this.magFilter=Rn,this.minFilter=Rn,this.wrapR=ur,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}}class fo{constructor(e=0,n=0,i=0,r=1){this.isQuaternion=!0,this._x=e,this._y=n,this._z=i,this._w=r}static slerpFlat(e,n,i,r,s,o,a){let l=i[r+0],c=i[r+1],u=i[r+2],f=i[r+3];const h=s[o+0],p=s[o+1],g=s[o+2],v=s[o+3];if(a===0){e[n+0]=l,e[n+1]=c,e[n+2]=u,e[n+3]=f;return}if(a===1){e[n+0]=h,e[n+1]=p,e[n+2]=g,e[n+3]=v;return}if(f!==v||l!==h||c!==p||u!==g){let m=1-a;const d=l*h+c*p+u*g+f*v,S=d>=0?1:-1,y=1-d*d;if(y>Number.EPSILON){const O=Math.sqrt(y),R=Math.atan2(O,d*S);m=Math.sin(m*R)/O,a=Math.sin(a*R)/O}const _=a*S;if(l=l*m+h*_,c=c*m+p*_,u=u*m+g*_,f=f*m+v*_,m===1-a){const O=1/Math.sqrt(l*l+c*c+u*u+f*f);l*=O,c*=O,u*=O,f*=O}}e[n]=l,e[n+1]=c,e[n+2]=u,e[n+3]=f}static multiplyQuaternionsFlat(e,n,i,r,s,o){const a=i[r],l=i[r+1],c=i[r+2],u=i[r+3],f=s[o],h=s[o+1],p=s[o+2],g=s[o+3];return e[n]=a*g+u*f+l*p-c*h,e[n+1]=l*g+u*h+c*f-a*p,e[n+2]=c*g+u*p+a*h-l*f,e[n+3]=u*g-a*f-l*h-c*p,e}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get w(){return this._w}set w(e){this._w=e,this._onChangeCallback()}set(e,n,i,r){return this._x=e,this._y=n,this._z=i,this._w=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(e){return this._x=e.x,this._y=e.y,this._z=e.z,this._w=e.w,this._onChangeCallback(),this}setFromEuler(e,n=!0){const i=e._x,r=e._y,s=e._z,o=e._order,a=Math.cos,l=Math.sin,c=a(i/2),u=a(r/2),f=a(s/2),h=l(i/2),p=l(r/2),g=l(s/2);switch(o){case"XYZ":this._x=h*u*f+c*p*g,this._y=c*p*f-h*u*g,this._z=c*u*g+h*p*f,this._w=c*u*f-h*p*g;break;case"YXZ":this._x=h*u*f+c*p*g,this._y=c*p*f-h*u*g,this._z=c*u*g-h*p*f,this._w=c*u*f+h*p*g;break;case"ZXY":this._x=h*u*f-c*p*g,this._y=c*p*f+h*u*g,this._z=c*u*g+h*p*f,this._w=c*u*f-h*p*g;break;case"ZYX":this._x=h*u*f-c*p*g,this._y=c*p*f+h*u*g,this._z=c*u*g-h*p*f,this._w=c*u*f+h*p*g;break;case"YZX":this._x=h*u*f+c*p*g,this._y=c*p*f+h*u*g,this._z=c*u*g-h*p*f,this._w=c*u*f-h*p*g;break;case"XZY":this._x=h*u*f-c*p*g,this._y=c*p*f-h*u*g,this._z=c*u*g+h*p*f,this._w=c*u*f+h*p*g;break;default:console.warn("THREE.Quaternion: .setFromEuler() encountered an unknown order: "+o)}return n===!0&&this._onChangeCallback(),this}setFromAxisAngle(e,n){const i=n/2,r=Math.sin(i);return this._x=e.x*r,this._y=e.y*r,this._z=e.z*r,this._w=Math.cos(i),this._onChangeCallback(),this}setFromRotationMatrix(e){const n=e.elements,i=n[0],r=n[4],s=n[8],o=n[1],a=n[5],l=n[9],c=n[2],u=n[6],f=n[10],h=i+a+f;if(h>0){const p=.5/Math.sqrt(h+1);this._w=.25/p,this._x=(u-l)*p,this._y=(s-c)*p,this._z=(o-r)*p}else if(i>a&&i>f){const p=2*Math.sqrt(1+i-a-f);this._w=(u-l)/p,this._x=.25*p,this._y=(r+o)/p,this._z=(s+c)/p}else if(a>f){const p=2*Math.sqrt(1+a-i-f);this._w=(s-c)/p,this._x=(r+o)/p,this._y=.25*p,this._z=(l+u)/p}else{const p=2*Math.sqrt(1+f-i-a);this._w=(o-r)/p,this._x=(s+c)/p,this._y=(l+u)/p,this._z=.25*p}return this._onChangeCallback(),this}setFromUnitVectors(e,n){let i=e.dot(n)+1;return i<Number.EPSILON?(i=0,Math.abs(e.x)>Math.abs(e.z)?(this._x=-e.y,this._y=e.x,this._z=0,this._w=i):(this._x=0,this._y=-e.z,this._z=e.y,this._w=i)):(this._x=e.y*n.z-e.z*n.y,this._y=e.z*n.x-e.x*n.z,this._z=e.x*n.y-e.y*n.x,this._w=i),this.normalize()}angleTo(e){return 2*Math.acos(Math.abs(Qt(this.dot(e),-1,1)))}rotateTowards(e,n){const i=this.angleTo(e);if(i===0)return this;const r=Math.min(1,n/i);return this.slerp(e,r),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(e){return this._x*e._x+this._y*e._y+this._z*e._z+this._w*e._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let e=this.length();return e===0?(this._x=0,this._y=0,this._z=0,this._w=1):(e=1/e,this._x=this._x*e,this._y=this._y*e,this._z=this._z*e,this._w=this._w*e),this._onChangeCallback(),this}multiply(e){return this.multiplyQuaternions(this,e)}premultiply(e){return this.multiplyQuaternions(e,this)}multiplyQuaternions(e,n){const i=e._x,r=e._y,s=e._z,o=e._w,a=n._x,l=n._y,c=n._z,u=n._w;return this._x=i*u+o*a+r*c-s*l,this._y=r*u+o*l+s*a-i*c,this._z=s*u+o*c+i*l-r*a,this._w=o*u-i*a-r*l-s*c,this._onChangeCallback(),this}slerp(e,n){if(n===0)return this;if(n===1)return this.copy(e);const i=this._x,r=this._y,s=this._z,o=this._w;let a=o*e._w+i*e._x+r*e._y+s*e._z;if(a<0?(this._w=-e._w,this._x=-e._x,this._y=-e._y,this._z=-e._z,a=-a):this.copy(e),a>=1)return this._w=o,this._x=i,this._y=r,this._z=s,this;const l=1-a*a;if(l<=Number.EPSILON){const p=1-n;return this._w=p*o+n*this._w,this._x=p*i+n*this._x,this._y=p*r+n*this._y,this._z=p*s+n*this._z,this.normalize(),this}const c=Math.sqrt(l),u=Math.atan2(c,a),f=Math.sin((1-n)*u)/c,h=Math.sin(n*u)/c;return this._w=o*f+this._w*h,this._x=i*f+this._x*h,this._y=r*f+this._y*h,this._z=s*f+this._z*h,this._onChangeCallback(),this}slerpQuaternions(e,n,i){return this.copy(e).slerp(n,i)}random(){const e=2*Math.PI*Math.random(),n=2*Math.PI*Math.random(),i=Math.random(),r=Math.sqrt(1-i),s=Math.sqrt(i);return this.set(r*Math.sin(e),r*Math.cos(e),s*Math.sin(n),s*Math.cos(n))}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._w===this._w}fromArray(e,n=0){return this._x=e[n],this._y=e[n+1],this._z=e[n+2],this._w=e[n+3],this._onChangeCallback(),this}toArray(e=[],n=0){return e[n]=this._x,e[n+1]=this._y,e[n+2]=this._z,e[n+3]=this._w,e}fromBufferAttribute(e,n){return this._x=e.getX(n),this._y=e.getY(n),this._z=e.getZ(n),this._w=e.getW(n),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}}class q{constructor(e=0,n=0,i=0){q.prototype.isVector3=!0,this.x=e,this.y=n,this.z=i}set(e,n,i){return i===void 0&&(i=this.z),this.x=e,this.y=n,this.z=i,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setComponent(e,n){switch(e){case 0:this.x=n;break;case 1:this.y=n;break;case 2:this.z=n;break;default:throw new Error("index is out of range: "+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw new Error("index is out of range: "+e)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this}addVectors(e,n){return this.x=e.x+n.x,this.y=e.y+n.y,this.z=e.z+n.z,this}addScaledVector(e,n){return this.x+=e.x*n,this.y+=e.y*n,this.z+=e.z*n,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this}subVectors(e,n){return this.x=e.x-n.x,this.y=e.y-n.y,this.z=e.z-n.z,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this}multiplyVectors(e,n){return this.x=e.x*n.x,this.y=e.y*n.y,this.z=e.z*n.z,this}applyEuler(e){return this.applyQuaternion(Dd.setFromEuler(e))}applyAxisAngle(e,n){return this.applyQuaternion(Dd.setFromAxisAngle(e,n))}applyMatrix3(e){const n=this.x,i=this.y,r=this.z,s=e.elements;return this.x=s[0]*n+s[3]*i+s[6]*r,this.y=s[1]*n+s[4]*i+s[7]*r,this.z=s[2]*n+s[5]*i+s[8]*r,this}applyNormalMatrix(e){return this.applyMatrix3(e).normalize()}applyMatrix4(e){const n=this.x,i=this.y,r=this.z,s=e.elements,o=1/(s[3]*n+s[7]*i+s[11]*r+s[15]);return this.x=(s[0]*n+s[4]*i+s[8]*r+s[12])*o,this.y=(s[1]*n+s[5]*i+s[9]*r+s[13])*o,this.z=(s[2]*n+s[6]*i+s[10]*r+s[14])*o,this}applyQuaternion(e){const n=this.x,i=this.y,r=this.z,s=e.x,o=e.y,a=e.z,l=e.w,c=2*(o*r-a*i),u=2*(a*n-s*r),f=2*(s*i-o*n);return this.x=n+l*c+o*f-a*u,this.y=i+l*u+a*c-s*f,this.z=r+l*f+s*u-o*c,this}project(e){return this.applyMatrix4(e.matrixWorldInverse).applyMatrix4(e.projectionMatrix)}unproject(e){return this.applyMatrix4(e.projectionMatrixInverse).applyMatrix4(e.matrixWorld)}transformDirection(e){const n=this.x,i=this.y,r=this.z,s=e.elements;return this.x=s[0]*n+s[4]*i+s[8]*r,this.y=s[1]*n+s[5]*i+s[9]*r,this.z=s[2]*n+s[6]*i+s[10]*r,this.normalize()}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this}divideScalar(e){return this.multiplyScalar(1/e)}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this}clamp(e,n){return this.x=Math.max(e.x,Math.min(n.x,this.x)),this.y=Math.max(e.y,Math.min(n.y,this.y)),this.z=Math.max(e.z,Math.min(n.z,this.z)),this}clampScalar(e,n){return this.x=Math.max(e,Math.min(n,this.x)),this.y=Math.max(e,Math.min(n,this.y)),this.z=Math.max(e,Math.min(n,this.z)),this}clampLength(e,n){const i=this.length();return this.divideScalar(i||1).multiplyScalar(Math.max(e,Math.min(n,i)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,n){return this.x+=(e.x-this.x)*n,this.y+=(e.y-this.y)*n,this.z+=(e.z-this.z)*n,this}lerpVectors(e,n,i){return this.x=e.x+(n.x-e.x)*i,this.y=e.y+(n.y-e.y)*i,this.z=e.z+(n.z-e.z)*i,this}cross(e){return this.crossVectors(this,e)}crossVectors(e,n){const i=e.x,r=e.y,s=e.z,o=n.x,a=n.y,l=n.z;return this.x=r*l-s*a,this.y=s*o-i*l,this.z=i*a-r*o,this}projectOnVector(e){const n=e.lengthSq();if(n===0)return this.set(0,0,0);const i=e.dot(this)/n;return this.copy(e).multiplyScalar(i)}projectOnPlane(e){return Tl.copy(this).projectOnVector(e),this.sub(Tl)}reflect(e){return this.sub(Tl.copy(e).multiplyScalar(2*this.dot(e)))}angleTo(e){const n=Math.sqrt(this.lengthSq()*e.lengthSq());if(n===0)return Math.PI/2;const i=this.dot(e)/n;return Math.acos(Qt(i,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){const n=this.x-e.x,i=this.y-e.y,r=this.z-e.z;return n*n+i*i+r*r}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)+Math.abs(this.z-e.z)}setFromSpherical(e){return this.setFromSphericalCoords(e.radius,e.phi,e.theta)}setFromSphericalCoords(e,n,i){const r=Math.sin(n)*e;return this.x=r*Math.sin(i),this.y=Math.cos(n)*e,this.z=r*Math.cos(i),this}setFromCylindrical(e){return this.setFromCylindricalCoords(e.radius,e.theta,e.y)}setFromCylindricalCoords(e,n,i){return this.x=e*Math.sin(n),this.y=i,this.z=e*Math.cos(n),this}setFromMatrixPosition(e){const n=e.elements;return this.x=n[12],this.y=n[13],this.z=n[14],this}setFromMatrixScale(e){const n=this.setFromMatrixColumn(e,0).length(),i=this.setFromMatrixColumn(e,1).length(),r=this.setFromMatrixColumn(e,2).length();return this.x=n,this.y=i,this.z=r,this}setFromMatrixColumn(e,n){return this.fromArray(e.elements,n*4)}setFromMatrix3Column(e,n){return this.fromArray(e.elements,n*3)}setFromEuler(e){return this.x=e._x,this.y=e._y,this.z=e._z,this}setFromColor(e){return this.x=e.r,this.y=e.g,this.z=e.b,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z}fromArray(e,n=0){return this.x=e[n],this.y=e[n+1],this.z=e[n+2],this}toArray(e=[],n=0){return e[n]=this.x,e[n+1]=this.y,e[n+2]=this.z,e}fromBufferAttribute(e,n){return this.x=e.getX(n),this.y=e.getY(n),this.z=e.getZ(n),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){const e=Math.random()*Math.PI*2,n=Math.random()*2-1,i=Math.sqrt(1-n*n);return this.x=i*Math.cos(e),this.y=n,this.z=i*Math.sin(e),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}}const Tl=new q,Dd=new fo;class ho{constructor(e=new q(1/0,1/0,1/0),n=new q(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=e,this.max=n}set(e,n){return this.min.copy(e),this.max.copy(n),this}setFromArray(e){this.makeEmpty();for(let n=0,i=e.length;n<i;n+=3)this.expandByPoint(yn.fromArray(e,n));return this}setFromBufferAttribute(e){this.makeEmpty();for(let n=0,i=e.count;n<i;n++)this.expandByPoint(yn.fromBufferAttribute(e,n));return this}setFromPoints(e){this.makeEmpty();for(let n=0,i=e.length;n<i;n++)this.expandByPoint(e[n]);return this}setFromCenterAndSize(e,n){const i=yn.copy(n).multiplyScalar(.5);return this.min.copy(e).sub(i),this.max.copy(e).add(i),this}setFromObject(e,n=!1){return this.makeEmpty(),this.expandByObject(e,n)}clone(){return new this.constructor().copy(this)}copy(e){return this.min.copy(e.min),this.max.copy(e.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(e){return this.isEmpty()?e.set(0,0,0):e.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(e){return this.isEmpty()?e.set(0,0,0):e.subVectors(this.max,this.min)}expandByPoint(e){return this.min.min(e),this.max.max(e),this}expandByVector(e){return this.min.sub(e),this.max.add(e),this}expandByScalar(e){return this.min.addScalar(-e),this.max.addScalar(e),this}expandByObject(e,n=!1){e.updateWorldMatrix(!1,!1);const i=e.geometry;if(i!==void 0){const s=i.getAttribute("position");if(n===!0&&s!==void 0&&e.isInstancedMesh!==!0)for(let o=0,a=s.count;o<a;o++)e.isMesh===!0?e.getVertexPosition(o,yn):yn.fromBufferAttribute(s,o),yn.applyMatrix4(e.matrixWorld),this.expandByPoint(yn);else e.boundingBox!==void 0?(e.boundingBox===null&&e.computeBoundingBox(),bo.copy(e.boundingBox)):(i.boundingBox===null&&i.computeBoundingBox(),bo.copy(i.boundingBox)),bo.applyMatrix4(e.matrixWorld),this.union(bo)}const r=e.children;for(let s=0,o=r.length;s<o;s++)this.expandByObject(r[s],n);return this}containsPoint(e){return e.x>=this.min.x&&e.x<=this.max.x&&e.y>=this.min.y&&e.y<=this.max.y&&e.z>=this.min.z&&e.z<=this.max.z}containsBox(e){return this.min.x<=e.min.x&&e.max.x<=this.max.x&&this.min.y<=e.min.y&&e.max.y<=this.max.y&&this.min.z<=e.min.z&&e.max.z<=this.max.z}getParameter(e,n){return n.set((e.x-this.min.x)/(this.max.x-this.min.x),(e.y-this.min.y)/(this.max.y-this.min.y),(e.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(e){return e.max.x>=this.min.x&&e.min.x<=this.max.x&&e.max.y>=this.min.y&&e.min.y<=this.max.y&&e.max.z>=this.min.z&&e.min.z<=this.max.z}intersectsSphere(e){return this.clampPoint(e.center,yn),yn.distanceToSquared(e.center)<=e.radius*e.radius}intersectsPlane(e){let n,i;return e.normal.x>0?(n=e.normal.x*this.min.x,i=e.normal.x*this.max.x):(n=e.normal.x*this.max.x,i=e.normal.x*this.min.x),e.normal.y>0?(n+=e.normal.y*this.min.y,i+=e.normal.y*this.max.y):(n+=e.normal.y*this.max.y,i+=e.normal.y*this.min.y),e.normal.z>0?(n+=e.normal.z*this.min.z,i+=e.normal.z*this.max.z):(n+=e.normal.z*this.max.z,i+=e.normal.z*this.min.z),n<=-e.constant&&i>=-e.constant}intersectsTriangle(e){if(this.isEmpty())return!1;this.getCenter(bs),To.subVectors(this.max,bs),Rr.subVectors(e.a,bs),Cr.subVectors(e.b,bs),Pr.subVectors(e.c,bs),Ti.subVectors(Cr,Rr),wi.subVectors(Pr,Cr),Yi.subVectors(Rr,Pr);let n=[0,-Ti.z,Ti.y,0,-wi.z,wi.y,0,-Yi.z,Yi.y,Ti.z,0,-Ti.x,wi.z,0,-wi.x,Yi.z,0,-Yi.x,-Ti.y,Ti.x,0,-wi.y,wi.x,0,-Yi.y,Yi.x,0];return!wl(n,Rr,Cr,Pr,To)||(n=[1,0,0,0,1,0,0,0,1],!wl(n,Rr,Cr,Pr,To))?!1:(wo.crossVectors(Ti,wi),n=[wo.x,wo.y,wo.z],wl(n,Rr,Cr,Pr,To))}clampPoint(e,n){return n.copy(e).clamp(this.min,this.max)}distanceToPoint(e){return this.clampPoint(e,yn).distanceTo(e)}getBoundingSphere(e){return this.isEmpty()?e.makeEmpty():(this.getCenter(e.center),e.radius=this.getSize(yn).length()*.5),e}intersect(e){return this.min.max(e.min),this.max.min(e.max),this.isEmpty()&&this.makeEmpty(),this}union(e){return this.min.min(e.min),this.max.max(e.max),this}applyMatrix4(e){return this.isEmpty()?this:(Zn[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(e),Zn[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(e),Zn[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(e),Zn[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(e),Zn[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(e),Zn[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(e),Zn[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(e),Zn[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(e),this.setFromPoints(Zn),this)}translate(e){return this.min.add(e),this.max.add(e),this}equals(e){return e.min.equals(this.min)&&e.max.equals(this.max)}}const Zn=[new q,new q,new q,new q,new q,new q,new q,new q],yn=new q,bo=new ho,Rr=new q,Cr=new q,Pr=new q,Ti=new q,wi=new q,Yi=new q,bs=new q,To=new q,wo=new q,Ki=new q;function wl(t,e,n,i,r){for(let s=0,o=t.length-3;s<=o;s+=3){Ki.fromArray(t,s);const a=r.x*Math.abs(Ki.x)+r.y*Math.abs(Ki.y)+r.z*Math.abs(Ki.z),l=e.dot(Ki),c=n.dot(Ki),u=i.dot(Ki);if(Math.max(-Math.max(l,c,u),Math.min(l,c,u))>a)return!1}return!0}const eM=new ho,Ts=new q,Al=new q;class Gu{constructor(e=new q,n=-1){this.isSphere=!0,this.center=e,this.radius=n}set(e,n){return this.center.copy(e),this.radius=n,this}setFromPoints(e,n){const i=this.center;n!==void 0?i.copy(n):eM.setFromPoints(e).getCenter(i);let r=0;for(let s=0,o=e.length;s<o;s++)r=Math.max(r,i.distanceToSquared(e[s]));return this.radius=Math.sqrt(r),this}copy(e){return this.center.copy(e.center),this.radius=e.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(e){return e.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(e){return e.distanceTo(this.center)-this.radius}intersectsSphere(e){const n=this.radius+e.radius;return e.center.distanceToSquared(this.center)<=n*n}intersectsBox(e){return e.intersectsSphere(this)}intersectsPlane(e){return Math.abs(e.distanceToPoint(this.center))<=this.radius}clampPoint(e,n){const i=this.center.distanceToSquared(e);return n.copy(e),i>this.radius*this.radius&&(n.sub(this.center).normalize(),n.multiplyScalar(this.radius).add(this.center)),n}getBoundingBox(e){return this.isEmpty()?(e.makeEmpty(),e):(e.set(this.center,this.center),e.expandByScalar(this.radius),e)}applyMatrix4(e){return this.center.applyMatrix4(e),this.radius=this.radius*e.getMaxScaleOnAxis(),this}translate(e){return this.center.add(e),this}expandByPoint(e){if(this.isEmpty())return this.center.copy(e),this.radius=0,this;Ts.subVectors(e,this.center);const n=Ts.lengthSq();if(n>this.radius*this.radius){const i=Math.sqrt(n),r=(i-this.radius)*.5;this.center.addScaledVector(Ts,r/i),this.radius+=r}return this}union(e){return e.isEmpty()?this:this.isEmpty()?(this.copy(e),this):(this.center.equals(e.center)===!0?this.radius=Math.max(this.radius,e.radius):(Al.subVectors(e.center,this.center).setLength(e.radius),this.expandByPoint(Ts.copy(e.center).add(Al)),this.expandByPoint(Ts.copy(e.center).sub(Al))),this)}equals(e){return e.center.equals(this.center)&&e.radius===this.radius}clone(){return new this.constructor().copy(this)}}const Jn=new q,Rl=new q,Ao=new q,Ai=new q,Cl=new q,Ro=new q,Pl=new q;class tM{constructor(e=new q,n=new q(0,0,-1)){this.origin=e,this.direction=n}set(e,n){return this.origin.copy(e),this.direction.copy(n),this}copy(e){return this.origin.copy(e.origin),this.direction.copy(e.direction),this}at(e,n){return n.copy(this.origin).addScaledVector(this.direction,e)}lookAt(e){return this.direction.copy(e).sub(this.origin).normalize(),this}recast(e){return this.origin.copy(this.at(e,Jn)),this}closestPointToPoint(e,n){n.subVectors(e,this.origin);const i=n.dot(this.direction);return i<0?n.copy(this.origin):n.copy(this.origin).addScaledVector(this.direction,i)}distanceToPoint(e){return Math.sqrt(this.distanceSqToPoint(e))}distanceSqToPoint(e){const n=Jn.subVectors(e,this.origin).dot(this.direction);return n<0?this.origin.distanceToSquared(e):(Jn.copy(this.origin).addScaledVector(this.direction,n),Jn.distanceToSquared(e))}distanceSqToSegment(e,n,i,r){Rl.copy(e).add(n).multiplyScalar(.5),Ao.copy(n).sub(e).normalize(),Ai.copy(this.origin).sub(Rl);const s=e.distanceTo(n)*.5,o=-this.direction.dot(Ao),a=Ai.dot(this.direction),l=-Ai.dot(Ao),c=Ai.lengthSq(),u=Math.abs(1-o*o);let f,h,p,g;if(u>0)if(f=o*l-a,h=o*a-l,g=s*u,f>=0)if(h>=-g)if(h<=g){const v=1/u;f*=v,h*=v,p=f*(f+o*h+2*a)+h*(o*f+h+2*l)+c}else h=s,f=Math.max(0,-(o*h+a)),p=-f*f+h*(h+2*l)+c;else h=-s,f=Math.max(0,-(o*h+a)),p=-f*f+h*(h+2*l)+c;else h<=-g?(f=Math.max(0,-(-o*s+a)),h=f>0?-s:Math.min(Math.max(-s,-l),s),p=-f*f+h*(h+2*l)+c):h<=g?(f=0,h=Math.min(Math.max(-s,-l),s),p=h*(h+2*l)+c):(f=Math.max(0,-(o*s+a)),h=f>0?s:Math.min(Math.max(-s,-l),s),p=-f*f+h*(h+2*l)+c);else h=o>0?-s:s,f=Math.max(0,-(o*h+a)),p=-f*f+h*(h+2*l)+c;return i&&i.copy(this.origin).addScaledVector(this.direction,f),r&&r.copy(Rl).addScaledVector(Ao,h),p}intersectSphere(e,n){Jn.subVectors(e.center,this.origin);const i=Jn.dot(this.direction),r=Jn.dot(Jn)-i*i,s=e.radius*e.radius;if(r>s)return null;const o=Math.sqrt(s-r),a=i-o,l=i+o;return l<0?null:a<0?this.at(l,n):this.at(a,n)}intersectsSphere(e){return this.distanceSqToPoint(e.center)<=e.radius*e.radius}distanceToPlane(e){const n=e.normal.dot(this.direction);if(n===0)return e.distanceToPoint(this.origin)===0?0:null;const i=-(this.origin.dot(e.normal)+e.constant)/n;return i>=0?i:null}intersectPlane(e,n){const i=this.distanceToPlane(e);return i===null?null:this.at(i,n)}intersectsPlane(e){const n=e.distanceToPoint(this.origin);return n===0||e.normal.dot(this.direction)*n<0}intersectBox(e,n){let i,r,s,o,a,l;const c=1/this.direction.x,u=1/this.direction.y,f=1/this.direction.z,h=this.origin;return c>=0?(i=(e.min.x-h.x)*c,r=(e.max.x-h.x)*c):(i=(e.max.x-h.x)*c,r=(e.min.x-h.x)*c),u>=0?(s=(e.min.y-h.y)*u,o=(e.max.y-h.y)*u):(s=(e.max.y-h.y)*u,o=(e.min.y-h.y)*u),i>o||s>r||((s>i||isNaN(i))&&(i=s),(o<r||isNaN(r))&&(r=o),f>=0?(a=(e.min.z-h.z)*f,l=(e.max.z-h.z)*f):(a=(e.max.z-h.z)*f,l=(e.min.z-h.z)*f),i>l||a>r)||((a>i||i!==i)&&(i=a),(l<r||r!==r)&&(r=l),r<0)?null:this.at(i>=0?i:r,n)}intersectsBox(e){return this.intersectBox(e,Jn)!==null}intersectTriangle(e,n,i,r,s){Cl.subVectors(n,e),Ro.subVectors(i,e),Pl.crossVectors(Cl,Ro);let o=this.direction.dot(Pl),a;if(o>0){if(r)return null;a=1}else if(o<0)a=-1,o=-o;else return null;Ai.subVectors(this.origin,e);const l=a*this.direction.dot(Ro.crossVectors(Ai,Ro));if(l<0)return null;const c=a*this.direction.dot(Cl.cross(Ai));if(c<0||l+c>o)return null;const u=-a*Ai.dot(Pl);return u<0?null:this.at(u/o,s)}applyMatrix4(e){return this.origin.applyMatrix4(e),this.direction.transformDirection(e),this}equals(e){return e.origin.equals(this.origin)&&e.direction.equals(this.direction)}clone(){return new this.constructor().copy(this)}}class Pt{constructor(e,n,i,r,s,o,a,l,c,u,f,h,p,g,v,m){Pt.prototype.isMatrix4=!0,this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],e!==void 0&&this.set(e,n,i,r,s,o,a,l,c,u,f,h,p,g,v,m)}set(e,n,i,r,s,o,a,l,c,u,f,h,p,g,v,m){const d=this.elements;return d[0]=e,d[4]=n,d[8]=i,d[12]=r,d[1]=s,d[5]=o,d[9]=a,d[13]=l,d[2]=c,d[6]=u,d[10]=f,d[14]=h,d[3]=p,d[7]=g,d[11]=v,d[15]=m,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new Pt().fromArray(this.elements)}copy(e){const n=this.elements,i=e.elements;return n[0]=i[0],n[1]=i[1],n[2]=i[2],n[3]=i[3],n[4]=i[4],n[5]=i[5],n[6]=i[6],n[7]=i[7],n[8]=i[8],n[9]=i[9],n[10]=i[10],n[11]=i[11],n[12]=i[12],n[13]=i[13],n[14]=i[14],n[15]=i[15],this}copyPosition(e){const n=this.elements,i=e.elements;return n[12]=i[12],n[13]=i[13],n[14]=i[14],this}setFromMatrix3(e){const n=e.elements;return this.set(n[0],n[3],n[6],0,n[1],n[4],n[7],0,n[2],n[5],n[8],0,0,0,0,1),this}extractBasis(e,n,i){return e.setFromMatrixColumn(this,0),n.setFromMatrixColumn(this,1),i.setFromMatrixColumn(this,2),this}makeBasis(e,n,i){return this.set(e.x,n.x,i.x,0,e.y,n.y,i.y,0,e.z,n.z,i.z,0,0,0,0,1),this}extractRotation(e){const n=this.elements,i=e.elements,r=1/Lr.setFromMatrixColumn(e,0).length(),s=1/Lr.setFromMatrixColumn(e,1).length(),o=1/Lr.setFromMatrixColumn(e,2).length();return n[0]=i[0]*r,n[1]=i[1]*r,n[2]=i[2]*r,n[3]=0,n[4]=i[4]*s,n[5]=i[5]*s,n[6]=i[6]*s,n[7]=0,n[8]=i[8]*o,n[9]=i[9]*o,n[10]=i[10]*o,n[11]=0,n[12]=0,n[13]=0,n[14]=0,n[15]=1,this}makeRotationFromEuler(e){const n=this.elements,i=e.x,r=e.y,s=e.z,o=Math.cos(i),a=Math.sin(i),l=Math.cos(r),c=Math.sin(r),u=Math.cos(s),f=Math.sin(s);if(e.order==="XYZ"){const h=o*u,p=o*f,g=a*u,v=a*f;n[0]=l*u,n[4]=-l*f,n[8]=c,n[1]=p+g*c,n[5]=h-v*c,n[9]=-a*l,n[2]=v-h*c,n[6]=g+p*c,n[10]=o*l}else if(e.order==="YXZ"){const h=l*u,p=l*f,g=c*u,v=c*f;n[0]=h+v*a,n[4]=g*a-p,n[8]=o*c,n[1]=o*f,n[5]=o*u,n[9]=-a,n[2]=p*a-g,n[6]=v+h*a,n[10]=o*l}else if(e.order==="ZXY"){const h=l*u,p=l*f,g=c*u,v=c*f;n[0]=h-v*a,n[4]=-o*f,n[8]=g+p*a,n[1]=p+g*a,n[5]=o*u,n[9]=v-h*a,n[2]=-o*c,n[6]=a,n[10]=o*l}else if(e.order==="ZYX"){const h=o*u,p=o*f,g=a*u,v=a*f;n[0]=l*u,n[4]=g*c-p,n[8]=h*c+v,n[1]=l*f,n[5]=v*c+h,n[9]=p*c-g,n[2]=-c,n[6]=a*l,n[10]=o*l}else if(e.order==="YZX"){const h=o*l,p=o*c,g=a*l,v=a*c;n[0]=l*u,n[4]=v-h*f,n[8]=g*f+p,n[1]=f,n[5]=o*u,n[9]=-a*u,n[2]=-c*u,n[6]=p*f+g,n[10]=h-v*f}else if(e.order==="XZY"){const h=o*l,p=o*c,g=a*l,v=a*c;n[0]=l*u,n[4]=-f,n[8]=c*u,n[1]=h*f+v,n[5]=o*u,n[9]=p*f-g,n[2]=g*f-p,n[6]=a*u,n[10]=v*f+h}return n[3]=0,n[7]=0,n[11]=0,n[12]=0,n[13]=0,n[14]=0,n[15]=1,this}makeRotationFromQuaternion(e){return this.compose(nM,e,iM)}lookAt(e,n,i){const r=this.elements;return sn.subVectors(e,n),sn.lengthSq()===0&&(sn.z=1),sn.normalize(),Ri.crossVectors(i,sn),Ri.lengthSq()===0&&(Math.abs(i.z)===1?sn.x+=1e-4:sn.z+=1e-4,sn.normalize(),Ri.crossVectors(i,sn)),Ri.normalize(),Co.crossVectors(sn,Ri),r[0]=Ri.x,r[4]=Co.x,r[8]=sn.x,r[1]=Ri.y,r[5]=Co.y,r[9]=sn.y,r[2]=Ri.z,r[6]=Co.z,r[10]=sn.z,this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,n){const i=e.elements,r=n.elements,s=this.elements,o=i[0],a=i[4],l=i[8],c=i[12],u=i[1],f=i[5],h=i[9],p=i[13],g=i[2],v=i[6],m=i[10],d=i[14],S=i[3],y=i[7],_=i[11],O=i[15],R=r[0],L=r[4],I=r[8],E=r[12],M=r[1],C=r[5],J=r[9],$=r[13],le=r[2],ce=r[6],Q=r[10],ne=r[14],G=r[3],_e=r[7],Se=r[11],Le=r[15];return s[0]=o*R+a*M+l*le+c*G,s[4]=o*L+a*C+l*ce+c*_e,s[8]=o*I+a*J+l*Q+c*Se,s[12]=o*E+a*$+l*ne+c*Le,s[1]=u*R+f*M+h*le+p*G,s[5]=u*L+f*C+h*ce+p*_e,s[9]=u*I+f*J+h*Q+p*Se,s[13]=u*E+f*$+h*ne+p*Le,s[2]=g*R+v*M+m*le+d*G,s[6]=g*L+v*C+m*ce+d*_e,s[10]=g*I+v*J+m*Q+d*Se,s[14]=g*E+v*$+m*ne+d*Le,s[3]=S*R+y*M+_*le+O*G,s[7]=S*L+y*C+_*ce+O*_e,s[11]=S*I+y*J+_*Q+O*Se,s[15]=S*E+y*$+_*ne+O*Le,this}multiplyScalar(e){const n=this.elements;return n[0]*=e,n[4]*=e,n[8]*=e,n[12]*=e,n[1]*=e,n[5]*=e,n[9]*=e,n[13]*=e,n[2]*=e,n[6]*=e,n[10]*=e,n[14]*=e,n[3]*=e,n[7]*=e,n[11]*=e,n[15]*=e,this}determinant(){const e=this.elements,n=e[0],i=e[4],r=e[8],s=e[12],o=e[1],a=e[5],l=e[9],c=e[13],u=e[2],f=e[6],h=e[10],p=e[14],g=e[3],v=e[7],m=e[11],d=e[15];return g*(+s*l*f-r*c*f-s*a*h+i*c*h+r*a*p-i*l*p)+v*(+n*l*p-n*c*h+s*o*h-r*o*p+r*c*u-s*l*u)+m*(+n*c*f-n*a*p-s*o*f+i*o*p+s*a*u-i*c*u)+d*(-r*a*u-n*l*f+n*a*h+r*o*f-i*o*h+i*l*u)}transpose(){const e=this.elements;let n;return n=e[1],e[1]=e[4],e[4]=n,n=e[2],e[2]=e[8],e[8]=n,n=e[6],e[6]=e[9],e[9]=n,n=e[3],e[3]=e[12],e[12]=n,n=e[7],e[7]=e[13],e[13]=n,n=e[11],e[11]=e[14],e[14]=n,this}setPosition(e,n,i){const r=this.elements;return e.isVector3?(r[12]=e.x,r[13]=e.y,r[14]=e.z):(r[12]=e,r[13]=n,r[14]=i),this}invert(){const e=this.elements,n=e[0],i=e[1],r=e[2],s=e[3],o=e[4],a=e[5],l=e[6],c=e[7],u=e[8],f=e[9],h=e[10],p=e[11],g=e[12],v=e[13],m=e[14],d=e[15],S=f*m*c-v*h*c+v*l*p-a*m*p-f*l*d+a*h*d,y=g*h*c-u*m*c-g*l*p+o*m*p+u*l*d-o*h*d,_=u*v*c-g*f*c+g*a*p-o*v*p-u*a*d+o*f*d,O=g*f*l-u*v*l-g*a*h+o*v*h+u*a*m-o*f*m,R=n*S+i*y+r*_+s*O;if(R===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);const L=1/R;return e[0]=S*L,e[1]=(v*h*s-f*m*s-v*r*p+i*m*p+f*r*d-i*h*d)*L,e[2]=(a*m*s-v*l*s+v*r*c-i*m*c-a*r*d+i*l*d)*L,e[3]=(f*l*s-a*h*s-f*r*c+i*h*c+a*r*p-i*l*p)*L,e[4]=y*L,e[5]=(u*m*s-g*h*s+g*r*p-n*m*p-u*r*d+n*h*d)*L,e[6]=(g*l*s-o*m*s-g*r*c+n*m*c+o*r*d-n*l*d)*L,e[7]=(o*h*s-u*l*s+u*r*c-n*h*c-o*r*p+n*l*p)*L,e[8]=_*L,e[9]=(g*f*s-u*v*s-g*i*p+n*v*p+u*i*d-n*f*d)*L,e[10]=(o*v*s-g*a*s+g*i*c-n*v*c-o*i*d+n*a*d)*L,e[11]=(u*a*s-o*f*s-u*i*c+n*f*c+o*i*p-n*a*p)*L,e[12]=O*L,e[13]=(u*v*r-g*f*r+g*i*h-n*v*h-u*i*m+n*f*m)*L,e[14]=(g*a*r-o*v*r-g*i*l+n*v*l+o*i*m-n*a*m)*L,e[15]=(o*f*r-u*a*r+u*i*l-n*f*l-o*i*h+n*a*h)*L,this}scale(e){const n=this.elements,i=e.x,r=e.y,s=e.z;return n[0]*=i,n[4]*=r,n[8]*=s,n[1]*=i,n[5]*=r,n[9]*=s,n[2]*=i,n[6]*=r,n[10]*=s,n[3]*=i,n[7]*=r,n[11]*=s,this}getMaxScaleOnAxis(){const e=this.elements,n=e[0]*e[0]+e[1]*e[1]+e[2]*e[2],i=e[4]*e[4]+e[5]*e[5]+e[6]*e[6],r=e[8]*e[8]+e[9]*e[9]+e[10]*e[10];return Math.sqrt(Math.max(n,i,r))}makeTranslation(e,n,i){return e.isVector3?this.set(1,0,0,e.x,0,1,0,e.y,0,0,1,e.z,0,0,0,1):this.set(1,0,0,e,0,1,0,n,0,0,1,i,0,0,0,1),this}makeRotationX(e){const n=Math.cos(e),i=Math.sin(e);return this.set(1,0,0,0,0,n,-i,0,0,i,n,0,0,0,0,1),this}makeRotationY(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,0,i,0,0,1,0,0,-i,0,n,0,0,0,0,1),this}makeRotationZ(e){const n=Math.cos(e),i=Math.sin(e);return this.set(n,-i,0,0,i,n,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(e,n){const i=Math.cos(n),r=Math.sin(n),s=1-i,o=e.x,a=e.y,l=e.z,c=s*o,u=s*a;return this.set(c*o+i,c*a-r*l,c*l+r*a,0,c*a+r*l,u*a+i,u*l-r*o,0,c*l-r*a,u*l+r*o,s*l*l+i,0,0,0,0,1),this}makeScale(e,n,i){return this.set(e,0,0,0,0,n,0,0,0,0,i,0,0,0,0,1),this}makeShear(e,n,i,r,s,o){return this.set(1,i,s,0,e,1,o,0,n,r,1,0,0,0,0,1),this}compose(e,n,i){const r=this.elements,s=n._x,o=n._y,a=n._z,l=n._w,c=s+s,u=o+o,f=a+a,h=s*c,p=s*u,g=s*f,v=o*u,m=o*f,d=a*f,S=l*c,y=l*u,_=l*f,O=i.x,R=i.y,L=i.z;return r[0]=(1-(v+d))*O,r[1]=(p+_)*O,r[2]=(g-y)*O,r[3]=0,r[4]=(p-_)*R,r[5]=(1-(h+d))*R,r[6]=(m+S)*R,r[7]=0,r[8]=(g+y)*L,r[9]=(m-S)*L,r[10]=(1-(h+v))*L,r[11]=0,r[12]=e.x,r[13]=e.y,r[14]=e.z,r[15]=1,this}decompose(e,n,i){const r=this.elements;let s=Lr.set(r[0],r[1],r[2]).length();const o=Lr.set(r[4],r[5],r[6]).length(),a=Lr.set(r[8],r[9],r[10]).length();this.determinant()<0&&(s=-s),e.x=r[12],e.y=r[13],e.z=r[14],Sn.copy(this);const c=1/s,u=1/o,f=1/a;return Sn.elements[0]*=c,Sn.elements[1]*=c,Sn.elements[2]*=c,Sn.elements[4]*=u,Sn.elements[5]*=u,Sn.elements[6]*=u,Sn.elements[8]*=f,Sn.elements[9]*=f,Sn.elements[10]*=f,n.setFromRotationMatrix(Sn),i.x=s,i.y=o,i.z=a,this}makePerspective(e,n,i,r,s,o,a=ci){const l=this.elements,c=2*s/(n-e),u=2*s/(i-r),f=(n+e)/(n-e),h=(i+r)/(i-r);let p,g;if(a===ci)p=-(o+s)/(o-s),g=-2*o*s/(o-s);else if(a===ba)p=-o/(o-s),g=-o*s/(o-s);else throw new Error("THREE.Matrix4.makePerspective(): Invalid coordinate system: "+a);return l[0]=c,l[4]=0,l[8]=f,l[12]=0,l[1]=0,l[5]=u,l[9]=h,l[13]=0,l[2]=0,l[6]=0,l[10]=p,l[14]=g,l[3]=0,l[7]=0,l[11]=-1,l[15]=0,this}makeOrthographic(e,n,i,r,s,o,a=ci){const l=this.elements,c=1/(n-e),u=1/(i-r),f=1/(o-s),h=(n+e)*c,p=(i+r)*u;let g,v;if(a===ci)g=(o+s)*f,v=-2*f;else if(a===ba)g=s*f,v=-1*f;else throw new Error("THREE.Matrix4.makeOrthographic(): Invalid coordinate system: "+a);return l[0]=2*c,l[4]=0,l[8]=0,l[12]=-h,l[1]=0,l[5]=2*u,l[9]=0,l[13]=-p,l[2]=0,l[6]=0,l[10]=v,l[14]=-g,l[3]=0,l[7]=0,l[11]=0,l[15]=1,this}equals(e){const n=this.elements,i=e.elements;for(let r=0;r<16;r++)if(n[r]!==i[r])return!1;return!0}fromArray(e,n=0){for(let i=0;i<16;i++)this.elements[i]=e[i+n];return this}toArray(e=[],n=0){const i=this.elements;return e[n]=i[0],e[n+1]=i[1],e[n+2]=i[2],e[n+3]=i[3],e[n+4]=i[4],e[n+5]=i[5],e[n+6]=i[6],e[n+7]=i[7],e[n+8]=i[8],e[n+9]=i[9],e[n+10]=i[10],e[n+11]=i[11],e[n+12]=i[12],e[n+13]=i[13],e[n+14]=i[14],e[n+15]=i[15],e}}const Lr=new q,Sn=new Pt,nM=new q(0,0,0),iM=new q(1,1,1),Ri=new q,Co=new q,sn=new q,Id=new Pt,Ud=new fo;class vi{constructor(e=0,n=0,i=0,r=vi.DEFAULT_ORDER){this.isEuler=!0,this._x=e,this._y=n,this._z=i,this._order=r}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get order(){return this._order}set order(e){this._order=e,this._onChangeCallback()}set(e,n,i,r=this._order){return this._x=e,this._y=n,this._z=i,this._order=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(e){return this._x=e._x,this._y=e._y,this._z=e._z,this._order=e._order,this._onChangeCallback(),this}setFromRotationMatrix(e,n=this._order,i=!0){const r=e.elements,s=r[0],o=r[4],a=r[8],l=r[1],c=r[5],u=r[9],f=r[2],h=r[6],p=r[10];switch(n){case"XYZ":this._y=Math.asin(Qt(a,-1,1)),Math.abs(a)<.9999999?(this._x=Math.atan2(-u,p),this._z=Math.atan2(-o,s)):(this._x=Math.atan2(h,c),this._z=0);break;case"YXZ":this._x=Math.asin(-Qt(u,-1,1)),Math.abs(u)<.9999999?(this._y=Math.atan2(a,p),this._z=Math.atan2(l,c)):(this._y=Math.atan2(-f,s),this._z=0);break;case"ZXY":this._x=Math.asin(Qt(h,-1,1)),Math.abs(h)<.9999999?(this._y=Math.atan2(-f,p),this._z=Math.atan2(-o,c)):(this._y=0,this._z=Math.atan2(l,s));break;case"ZYX":this._y=Math.asin(-Qt(f,-1,1)),Math.abs(f)<.9999999?(this._x=Math.atan2(h,p),this._z=Math.atan2(l,s)):(this._x=0,this._z=Math.atan2(-o,c));break;case"YZX":this._z=Math.asin(Qt(l,-1,1)),Math.abs(l)<.9999999?(this._x=Math.atan2(-u,c),this._y=Math.atan2(-f,s)):(this._x=0,this._y=Math.atan2(a,p));break;case"XZY":this._z=Math.asin(-Qt(o,-1,1)),Math.abs(o)<.9999999?(this._x=Math.atan2(h,c),this._y=Math.atan2(a,s)):(this._x=Math.atan2(-u,p),this._y=0);break;default:console.warn("THREE.Euler: .setFromRotationMatrix() encountered an unknown order: "+n)}return this._order=n,i===!0&&this._onChangeCallback(),this}setFromQuaternion(e,n,i){return Id.makeRotationFromQuaternion(e),this.setFromRotationMatrix(Id,n,i)}setFromVector3(e,n=this._order){return this.set(e.x,e.y,e.z,n)}reorder(e){return Ud.setFromEuler(this),this.setFromQuaternion(Ud,e)}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._order===this._order}fromArray(e){return this._x=e[0],this._y=e[1],this._z=e[2],e[3]!==void 0&&(this._order=e[3]),this._onChangeCallback(),this}toArray(e=[],n=0){return e[n]=this._x,e[n+1]=this._y,e[n+2]=this._z,e[n+3]=this._order,e}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}}vi.DEFAULT_ORDER="XYZ";class cg{constructor(){this.mask=1}set(e){this.mask=(1<<e|0)>>>0}enable(e){this.mask|=1<<e|0}enableAll(){this.mask=-1}toggle(e){this.mask^=1<<e|0}disable(e){this.mask&=~(1<<e|0)}disableAll(){this.mask=0}test(e){return(this.mask&e.mask)!==0}isEnabled(e){return(this.mask&(1<<e|0))!==0}}let rM=0;const Od=new q,Dr=new fo,Qn=new Pt,Po=new q,ws=new q,sM=new q,oM=new fo,Nd=new q(1,0,0),Fd=new q(0,1,0),Bd=new q(0,0,1),kd={type:"added"},aM={type:"removed"},Ir={type:"childadded",child:null},Ll={type:"childremoved",child:null};class cn extends us{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:rM++}),this.uuid=uo(),this.name="",this.type="Object3D",this.parent=null,this.children=[],this.up=cn.DEFAULT_UP.clone();const e=new q,n=new vi,i=new fo,r=new q(1,1,1);function s(){i.setFromEuler(n,!1)}function o(){n.setFromQuaternion(i,void 0,!1)}n._onChange(s),i._onChange(o),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:e},rotation:{configurable:!0,enumerable:!0,value:n},quaternion:{configurable:!0,enumerable:!0,value:i},scale:{configurable:!0,enumerable:!0,value:r},modelViewMatrix:{value:new Pt},normalMatrix:{value:new Ke}}),this.matrix=new Pt,this.matrixWorld=new Pt,this.matrixAutoUpdate=cn.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=cn.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new cg,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.userData={}}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(e){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(e),this.matrix.decompose(this.position,this.quaternion,this.scale)}applyQuaternion(e){return this.quaternion.premultiply(e),this}setRotationFromAxisAngle(e,n){this.quaternion.setFromAxisAngle(e,n)}setRotationFromEuler(e){this.quaternion.setFromEuler(e,!0)}setRotationFromMatrix(e){this.quaternion.setFromRotationMatrix(e)}setRotationFromQuaternion(e){this.quaternion.copy(e)}rotateOnAxis(e,n){return Dr.setFromAxisAngle(e,n),this.quaternion.multiply(Dr),this}rotateOnWorldAxis(e,n){return Dr.setFromAxisAngle(e,n),this.quaternion.premultiply(Dr),this}rotateX(e){return this.rotateOnAxis(Nd,e)}rotateY(e){return this.rotateOnAxis(Fd,e)}rotateZ(e){return this.rotateOnAxis(Bd,e)}translateOnAxis(e,n){return Od.copy(e).applyQuaternion(this.quaternion),this.position.add(Od.multiplyScalar(n)),this}translateX(e){return this.translateOnAxis(Nd,e)}translateY(e){return this.translateOnAxis(Fd,e)}translateZ(e){return this.translateOnAxis(Bd,e)}localToWorld(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(this.matrixWorld)}worldToLocal(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(Qn.copy(this.matrixWorld).invert())}lookAt(e,n,i){e.isVector3?Po.copy(e):Po.set(e,n,i);const r=this.parent;this.updateWorldMatrix(!0,!1),ws.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?Qn.lookAt(ws,Po,this.up):Qn.lookAt(Po,ws,this.up),this.quaternion.setFromRotationMatrix(Qn),r&&(Qn.extractRotation(r.matrixWorld),Dr.setFromRotationMatrix(Qn),this.quaternion.premultiply(Dr.invert()))}add(e){if(arguments.length>1){for(let n=0;n<arguments.length;n++)this.add(arguments[n]);return this}return e===this?(console.error("THREE.Object3D.add: object can't be added as a child of itself.",e),this):(e&&e.isObject3D?(e.removeFromParent(),e.parent=this,this.children.push(e),e.dispatchEvent(kd),Ir.child=e,this.dispatchEvent(Ir),Ir.child=null):console.error("THREE.Object3D.add: object not an instance of THREE.Object3D.",e),this)}remove(e){if(arguments.length>1){for(let i=0;i<arguments.length;i++)this.remove(arguments[i]);return this}const n=this.children.indexOf(e);return n!==-1&&(e.parent=null,this.children.splice(n,1),e.dispatchEvent(aM),Ll.child=e,this.dispatchEvent(Ll),Ll.child=null),this}removeFromParent(){const e=this.parent;return e!==null&&e.remove(this),this}clear(){return this.remove(...this.children)}attach(e){return this.updateWorldMatrix(!0,!1),Qn.copy(this.matrixWorld).invert(),e.parent!==null&&(e.parent.updateWorldMatrix(!0,!1),Qn.multiply(e.parent.matrixWorld)),e.applyMatrix4(Qn),e.removeFromParent(),e.parent=this,this.children.push(e),e.updateWorldMatrix(!1,!0),e.dispatchEvent(kd),Ir.child=e,this.dispatchEvent(Ir),Ir.child=null,this}getObjectById(e){return this.getObjectByProperty("id",e)}getObjectByName(e){return this.getObjectByProperty("name",e)}getObjectByProperty(e,n){if(this[e]===n)return this;for(let i=0,r=this.children.length;i<r;i++){const o=this.children[i].getObjectByProperty(e,n);if(o!==void 0)return o}}getObjectsByProperty(e,n,i=[]){this[e]===n&&i.push(this);const r=this.children;for(let s=0,o=r.length;s<o;s++)r[s].getObjectsByProperty(e,n,i);return i}getWorldPosition(e){return this.updateWorldMatrix(!0,!1),e.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(ws,e,sM),e}getWorldScale(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(ws,oM,e),e}getWorldDirection(e){this.updateWorldMatrix(!0,!1);const n=this.matrixWorld.elements;return e.set(n[8],n[9],n[10]).normalize()}raycast(){}traverse(e){e(this);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].traverse(e)}traverseVisible(e){if(this.visible===!1)return;e(this);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].traverseVisible(e)}traverseAncestors(e){const n=this.parent;n!==null&&(e(n),n.traverseAncestors(e))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale),this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(e){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||e)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,e=!0);const n=this.children;for(let i=0,r=n.length;i<r;i++)n[i].updateMatrixWorld(e)}updateWorldMatrix(e,n){const i=this.parent;if(e===!0&&i!==null&&i.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),n===!0){const r=this.children;for(let s=0,o=r.length;s<o;s++)r[s].updateWorldMatrix(!1,!0)}}toJSON(e){const n=e===void 0||typeof e=="string",i={};n&&(e={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},i.metadata={version:4.6,type:"Object",generator:"Object3D.toJSON"});const r={};r.uuid=this.uuid,r.type=this.type,this.name!==""&&(r.name=this.name),this.castShadow===!0&&(r.castShadow=!0),this.receiveShadow===!0&&(r.receiveShadow=!0),this.visible===!1&&(r.visible=!1),this.frustumCulled===!1&&(r.frustumCulled=!1),this.renderOrder!==0&&(r.renderOrder=this.renderOrder),Object.keys(this.userData).length>0&&(r.userData=this.userData),r.layers=this.layers.mask,r.matrix=this.matrix.toArray(),r.up=this.up.toArray(),this.matrixAutoUpdate===!1&&(r.matrixAutoUpdate=!1),this.isInstancedMesh&&(r.type="InstancedMesh",r.count=this.count,r.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(r.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(r.type="BatchedMesh",r.perObjectFrustumCulled=this.perObjectFrustumCulled,r.sortObjects=this.sortObjects,r.drawRanges=this._drawRanges,r.reservedRanges=this._reservedRanges,r.visibility=this._visibility,r.active=this._active,r.bounds=this._bounds.map(a=>({boxInitialized:a.boxInitialized,boxMin:a.box.min.toArray(),boxMax:a.box.max.toArray(),sphereInitialized:a.sphereInitialized,sphereRadius:a.sphere.radius,sphereCenter:a.sphere.center.toArray()})),r.maxInstanceCount=this._maxInstanceCount,r.maxVertexCount=this._maxVertexCount,r.maxIndexCount=this._maxIndexCount,r.geometryInitialized=this._geometryInitialized,r.geometryCount=this._geometryCount,r.matricesTexture=this._matricesTexture.toJSON(e),this._colorsTexture!==null&&(r.colorsTexture=this._colorsTexture.toJSON(e)),this.boundingSphere!==null&&(r.boundingSphere={center:r.boundingSphere.center.toArray(),radius:r.boundingSphere.radius}),this.boundingBox!==null&&(r.boundingBox={min:r.boundingBox.min.toArray(),max:r.boundingBox.max.toArray()}));function s(a,l){return a[l.uuid]===void 0&&(a[l.uuid]=l.toJSON(e)),l.uuid}if(this.isScene)this.background&&(this.background.isColor?r.background=this.background.toJSON():this.background.isTexture&&(r.background=this.background.toJSON(e).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(r.environment=this.environment.toJSON(e).uuid);else if(this.isMesh||this.isLine||this.isPoints){r.geometry=s(e.geometries,this.geometry);const a=this.geometry.parameters;if(a!==void 0&&a.shapes!==void 0){const l=a.shapes;if(Array.isArray(l))for(let c=0,u=l.length;c<u;c++){const f=l[c];s(e.shapes,f)}else s(e.shapes,l)}}if(this.isSkinnedMesh&&(r.bindMode=this.bindMode,r.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(s(e.skeletons,this.skeleton),r.skeleton=this.skeleton.uuid)),this.material!==void 0)if(Array.isArray(this.material)){const a=[];for(let l=0,c=this.material.length;l<c;l++)a.push(s(e.materials,this.material[l]));r.material=a}else r.material=s(e.materials,this.material);if(this.children.length>0){r.children=[];for(let a=0;a<this.children.length;a++)r.children.push(this.children[a].toJSON(e).object)}if(this.animations.length>0){r.animations=[];for(let a=0;a<this.animations.length;a++){const l=this.animations[a];r.animations.push(s(e.animations,l))}}if(n){const a=o(e.geometries),l=o(e.materials),c=o(e.textures),u=o(e.images),f=o(e.shapes),h=o(e.skeletons),p=o(e.animations),g=o(e.nodes);a.length>0&&(i.geometries=a),l.length>0&&(i.materials=l),c.length>0&&(i.textures=c),u.length>0&&(i.images=u),f.length>0&&(i.shapes=f),h.length>0&&(i.skeletons=h),p.length>0&&(i.animations=p),g.length>0&&(i.nodes=g)}return i.object=r,i;function o(a){const l=[];for(const c in a){const u=a[c];delete u.metadata,l.push(u)}return l}}clone(e){return new this.constructor().copy(this,e)}copy(e,n=!0){if(this.name=e.name,this.up.copy(e.up),this.position.copy(e.position),this.rotation.order=e.rotation.order,this.quaternion.copy(e.quaternion),this.scale.copy(e.scale),this.matrix.copy(e.matrix),this.matrixWorld.copy(e.matrixWorld),this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrixWorldAutoUpdate=e.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=e.matrixWorldNeedsUpdate,this.layers.mask=e.layers.mask,this.visible=e.visible,this.castShadow=e.castShadow,this.receiveShadow=e.receiveShadow,this.frustumCulled=e.frustumCulled,this.renderOrder=e.renderOrder,this.animations=e.animations.slice(),this.userData=JSON.parse(JSON.stringify(e.userData)),n===!0)for(let i=0;i<e.children.length;i++){const r=e.children[i];this.add(r.clone())}return this}}cn.DEFAULT_UP=new q(0,1,0);cn.DEFAULT_MATRIX_AUTO_UPDATE=!0;cn.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;const Mn=new q,ei=new q,Dl=new q,ti=new q,Ur=new q,Or=new q,zd=new q,Il=new q,Ul=new q,Ol=new q,Nl=new bt,Fl=new bt,Bl=new bt;class bn{constructor(e=new q,n=new q,i=new q){this.a=e,this.b=n,this.c=i}static getNormal(e,n,i,r){r.subVectors(i,n),Mn.subVectors(e,n),r.cross(Mn);const s=r.lengthSq();return s>0?r.multiplyScalar(1/Math.sqrt(s)):r.set(0,0,0)}static getBarycoord(e,n,i,r,s){Mn.subVectors(r,n),ei.subVectors(i,n),Dl.subVectors(e,n);const o=Mn.dot(Mn),a=Mn.dot(ei),l=Mn.dot(Dl),c=ei.dot(ei),u=ei.dot(Dl),f=o*c-a*a;if(f===0)return s.set(0,0,0),null;const h=1/f,p=(c*l-a*u)*h,g=(o*u-a*l)*h;return s.set(1-p-g,g,p)}static containsPoint(e,n,i,r){return this.getBarycoord(e,n,i,r,ti)===null?!1:ti.x>=0&&ti.y>=0&&ti.x+ti.y<=1}static getInterpolation(e,n,i,r,s,o,a,l){return this.getBarycoord(e,n,i,r,ti)===null?(l.x=0,l.y=0,"z"in l&&(l.z=0),"w"in l&&(l.w=0),null):(l.setScalar(0),l.addScaledVector(s,ti.x),l.addScaledVector(o,ti.y),l.addScaledVector(a,ti.z),l)}static getInterpolatedAttribute(e,n,i,r,s,o){return Nl.setScalar(0),Fl.setScalar(0),Bl.setScalar(0),Nl.fromBufferAttribute(e,n),Fl.fromBufferAttribute(e,i),Bl.fromBufferAttribute(e,r),o.setScalar(0),o.addScaledVector(Nl,s.x),o.addScaledVector(Fl,s.y),o.addScaledVector(Bl,s.z),o}static isFrontFacing(e,n,i,r){return Mn.subVectors(i,n),ei.subVectors(e,n),Mn.cross(ei).dot(r)<0}set(e,n,i){return this.a.copy(e),this.b.copy(n),this.c.copy(i),this}setFromPointsAndIndices(e,n,i,r){return this.a.copy(e[n]),this.b.copy(e[i]),this.c.copy(e[r]),this}setFromAttributeAndIndices(e,n,i,r){return this.a.fromBufferAttribute(e,n),this.b.fromBufferAttribute(e,i),this.c.fromBufferAttribute(e,r),this}clone(){return new this.constructor().copy(this)}copy(e){return this.a.copy(e.a),this.b.copy(e.b),this.c.copy(e.c),this}getArea(){return Mn.subVectors(this.c,this.b),ei.subVectors(this.a,this.b),Mn.cross(ei).length()*.5}getMidpoint(e){return e.addVectors(this.a,this.b).add(this.c).multiplyScalar(1/3)}getNormal(e){return bn.getNormal(this.a,this.b,this.c,e)}getPlane(e){return e.setFromCoplanarPoints(this.a,this.b,this.c)}getBarycoord(e,n){return bn.getBarycoord(e,this.a,this.b,this.c,n)}getInterpolation(e,n,i,r,s){return bn.getInterpolation(e,this.a,this.b,this.c,n,i,r,s)}containsPoint(e){return bn.containsPoint(e,this.a,this.b,this.c)}isFrontFacing(e){return bn.isFrontFacing(this.a,this.b,this.c,e)}intersectsBox(e){return e.intersectsTriangle(this)}closestPointToPoint(e,n){const i=this.a,r=this.b,s=this.c;let o,a;Ur.subVectors(r,i),Or.subVectors(s,i),Il.subVectors(e,i);const l=Ur.dot(Il),c=Or.dot(Il);if(l<=0&&c<=0)return n.copy(i);Ul.subVectors(e,r);const u=Ur.dot(Ul),f=Or.dot(Ul);if(u>=0&&f<=u)return n.copy(r);const h=l*f-u*c;if(h<=0&&l>=0&&u<=0)return o=l/(l-u),n.copy(i).addScaledVector(Ur,o);Ol.subVectors(e,s);const p=Ur.dot(Ol),g=Or.dot(Ol);if(g>=0&&p<=g)return n.copy(s);const v=p*c-l*g;if(v<=0&&c>=0&&g<=0)return a=c/(c-g),n.copy(i).addScaledVector(Or,a);const m=u*g-p*f;if(m<=0&&f-u>=0&&p-g>=0)return zd.subVectors(s,r),a=(f-u)/(f-u+(p-g)),n.copy(r).addScaledVector(zd,a);const d=1/(m+v+h);return o=v*d,a=h*d,n.copy(i).addScaledVector(Ur,o).addScaledVector(Or,a)}equals(e){return e.a.equals(this.a)&&e.b.equals(this.b)&&e.c.equals(this.c)}}const ug={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},Ci={h:0,s:0,l:0},Lo={h:0,s:0,l:0};function kl(t,e,n){return n<0&&(n+=1),n>1&&(n-=1),n<1/6?t+(e-t)*6*n:n<1/2?e:n<2/3?t+(e-t)*6*(2/3-n):t}class ft{constructor(e,n,i){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(e,n,i)}set(e,n,i){if(n===void 0&&i===void 0){const r=e;r&&r.isColor?this.copy(r):typeof r=="number"?this.setHex(r):typeof r=="string"&&this.setStyle(r)}else this.setRGB(e,n,i);return this}setScalar(e){return this.r=e,this.g=e,this.b=e,this}setHex(e,n=hn){return e=Math.floor(e),this.r=(e>>16&255)/255,this.g=(e>>8&255)/255,this.b=(e&255)/255,nt.toWorkingColorSpace(this,n),this}setRGB(e,n,i,r=nt.workingColorSpace){return this.r=e,this.g=n,this.b=i,nt.toWorkingColorSpace(this,r),this}setHSL(e,n,i,r=nt.workingColorSpace){if(e=WS(e,1),n=Qt(n,0,1),i=Qt(i,0,1),n===0)this.r=this.g=this.b=i;else{const s=i<=.5?i*(1+n):i+n-i*n,o=2*i-s;this.r=kl(o,s,e+1/3),this.g=kl(o,s,e),this.b=kl(o,s,e-1/3)}return nt.toWorkingColorSpace(this,r),this}setStyle(e,n=hn){function i(s){s!==void 0&&parseFloat(s)<1&&console.warn("THREE.Color: Alpha component of "+e+" will be ignored.")}let r;if(r=/^(\w+)\(([^\)]*)\)/.exec(e)){let s;const o=r[1],a=r[2];switch(o){case"rgb":case"rgba":if(s=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setRGB(Math.min(255,parseInt(s[1],10))/255,Math.min(255,parseInt(s[2],10))/255,Math.min(255,parseInt(s[3],10))/255,n);if(s=/^\s*(\d+)\%\s*,\s*(\d+)\%\s*,\s*(\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setRGB(Math.min(100,parseInt(s[1],10))/100,Math.min(100,parseInt(s[2],10))/100,Math.min(100,parseInt(s[3],10))/100,n);break;case"hsl":case"hsla":if(s=/^\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\%\s*,\s*(\d*\.?\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return i(s[4]),this.setHSL(parseFloat(s[1])/360,parseFloat(s[2])/100,parseFloat(s[3])/100,n);break;default:console.warn("THREE.Color: Unknown color model "+e)}}else if(r=/^\#([A-Fa-f\d]+)$/.exec(e)){const s=r[1],o=s.length;if(o===3)return this.setRGB(parseInt(s.charAt(0),16)/15,parseInt(s.charAt(1),16)/15,parseInt(s.charAt(2),16)/15,n);if(o===6)return this.setHex(parseInt(s,16),n);console.warn("THREE.Color: Invalid hex color "+e)}else if(e&&e.length>0)return this.setColorName(e,n);return this}setColorName(e,n=hn){const i=ug[e.toLowerCase()];return i!==void 0?this.setHex(i,n):console.warn("THREE.Color: Unknown color "+e),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(e){return this.r=e.r,this.g=e.g,this.b=e.b,this}copySRGBToLinear(e){return this.r=hi(e.r),this.g=hi(e.g),this.b=hi(e.b),this}copyLinearToSRGB(e){return this.r=qr(e.r),this.g=qr(e.g),this.b=qr(e.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(e=hn){return nt.fromWorkingColorSpace($t.copy(this),e),Math.round(Qt($t.r*255,0,255))*65536+Math.round(Qt($t.g*255,0,255))*256+Math.round(Qt($t.b*255,0,255))}getHexString(e=hn){return("000000"+this.getHex(e).toString(16)).slice(-6)}getHSL(e,n=nt.workingColorSpace){nt.fromWorkingColorSpace($t.copy(this),n);const i=$t.r,r=$t.g,s=$t.b,o=Math.max(i,r,s),a=Math.min(i,r,s);let l,c;const u=(a+o)/2;if(a===o)l=0,c=0;else{const f=o-a;switch(c=u<=.5?f/(o+a):f/(2-o-a),o){case i:l=(r-s)/f+(r<s?6:0);break;case r:l=(s-i)/f+2;break;case s:l=(i-r)/f+4;break}l/=6}return e.h=l,e.s=c,e.l=u,e}getRGB(e,n=nt.workingColorSpace){return nt.fromWorkingColorSpace($t.copy(this),n),e.r=$t.r,e.g=$t.g,e.b=$t.b,e}getStyle(e=hn){nt.fromWorkingColorSpace($t.copy(this),e);const n=$t.r,i=$t.g,r=$t.b;return e!==hn?`color(${e} ${n.toFixed(3)} ${i.toFixed(3)} ${r.toFixed(3)})`:`rgb(${Math.round(n*255)},${Math.round(i*255)},${Math.round(r*255)})`}offsetHSL(e,n,i){return this.getHSL(Ci),this.setHSL(Ci.h+e,Ci.s+n,Ci.l+i)}add(e){return this.r+=e.r,this.g+=e.g,this.b+=e.b,this}addColors(e,n){return this.r=e.r+n.r,this.g=e.g+n.g,this.b=e.b+n.b,this}addScalar(e){return this.r+=e,this.g+=e,this.b+=e,this}sub(e){return this.r=Math.max(0,this.r-e.r),this.g=Math.max(0,this.g-e.g),this.b=Math.max(0,this.b-e.b),this}multiply(e){return this.r*=e.r,this.g*=e.g,this.b*=e.b,this}multiplyScalar(e){return this.r*=e,this.g*=e,this.b*=e,this}lerp(e,n){return this.r+=(e.r-this.r)*n,this.g+=(e.g-this.g)*n,this.b+=(e.b-this.b)*n,this}lerpColors(e,n,i){return this.r=e.r+(n.r-e.r)*i,this.g=e.g+(n.g-e.g)*i,this.b=e.b+(n.b-e.b)*i,this}lerpHSL(e,n){this.getHSL(Ci),e.getHSL(Lo);const i=Ml(Ci.h,Lo.h,n),r=Ml(Ci.s,Lo.s,n),s=Ml(Ci.l,Lo.l,n);return this.setHSL(i,r,s),this}setFromVector3(e){return this.r=e.x,this.g=e.y,this.b=e.z,this}applyMatrix3(e){const n=this.r,i=this.g,r=this.b,s=e.elements;return this.r=s[0]*n+s[3]*i+s[6]*r,this.g=s[1]*n+s[4]*i+s[7]*r,this.b=s[2]*n+s[5]*i+s[8]*r,this}equals(e){return e.r===this.r&&e.g===this.g&&e.b===this.b}fromArray(e,n=0){return this.r=e[n],this.g=e[n+1],this.b=e[n+2],this}toArray(e=[],n=0){return e[n]=this.r,e[n+1]=this.g,e[n+2]=this.b,e}fromBufferAttribute(e,n){return this.r=e.getX(n),this.g=e.getY(n),this.b=e.getZ(n),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}}const $t=new ft;ft.NAMES=ug;let lM=0;class $a extends us{static get type(){return"Material"}get type(){return this.constructor.type}set type(e){}constructor(){super(),this.isMaterial=!0,Object.defineProperty(this,"id",{value:lM++}),this.uuid=uo(),this.name="",this.blending=$r,this.side=Hi,this.vertexColors=!1,this.opacity=1,this.transparent=!1,this.alphaHash=!1,this.blendSrc=Sc,this.blendDst=Mc,this.blendEquation=sr,this.blendSrcAlpha=null,this.blendDstAlpha=null,this.blendEquationAlpha=null,this.blendColor=new ft(0,0,0),this.blendAlpha=0,this.depthFunc=Zr,this.depthTest=!0,this.depthWrite=!0,this.stencilWriteMask=255,this.stencilFunc=Ed,this.stencilRef=0,this.stencilFuncMask=255,this.stencilFail=wr,this.stencilZFail=wr,this.stencilZPass=wr,this.stencilWrite=!1,this.clippingPlanes=null,this.clipIntersection=!1,this.clipShadows=!1,this.shadowSide=null,this.colorWrite=!0,this.precision=null,this.polygonOffset=!1,this.polygonOffsetFactor=0,this.polygonOffsetUnits=0,this.dithering=!1,this.alphaToCoverage=!1,this.premultipliedAlpha=!1,this.forceSinglePass=!1,this.visible=!0,this.toneMapped=!0,this.userData={},this.version=0,this._alphaTest=0}get alphaTest(){return this._alphaTest}set alphaTest(e){this._alphaTest>0!=e>0&&this.version++,this._alphaTest=e}onBeforeRender(){}onBeforeCompile(){}customProgramCacheKey(){return this.onBeforeCompile.toString()}setValues(e){if(e!==void 0)for(const n in e){const i=e[n];if(i===void 0){console.warn(`THREE.Material: parameter '${n}' has value of undefined.`);continue}const r=this[n];if(r===void 0){console.warn(`THREE.Material: '${n}' is not a property of THREE.${this.type}.`);continue}r&&r.isColor?r.set(i):r&&r.isVector3&&i&&i.isVector3?r.copy(i):this[n]=i}}toJSON(e){const n=e===void 0||typeof e=="string";n&&(e={textures:{},images:{}});const i={metadata:{version:4.6,type:"Material",generator:"Material.toJSON"}};i.uuid=this.uuid,i.type=this.type,this.name!==""&&(i.name=this.name),this.color&&this.color.isColor&&(i.color=this.color.getHex()),this.roughness!==void 0&&(i.roughness=this.roughness),this.metalness!==void 0&&(i.metalness=this.metalness),this.sheen!==void 0&&(i.sheen=this.sheen),this.sheenColor&&this.sheenColor.isColor&&(i.sheenColor=this.sheenColor.getHex()),this.sheenRoughness!==void 0&&(i.sheenRoughness=this.sheenRoughness),this.emissive&&this.emissive.isColor&&(i.emissive=this.emissive.getHex()),this.emissiveIntensity!==void 0&&this.emissiveIntensity!==1&&(i.emissiveIntensity=this.emissiveIntensity),this.specular&&this.specular.isColor&&(i.specular=this.specular.getHex()),this.specularIntensity!==void 0&&(i.specularIntensity=this.specularIntensity),this.specularColor&&this.specularColor.isColor&&(i.specularColor=this.specularColor.getHex()),this.shininess!==void 0&&(i.shininess=this.shininess),this.clearcoat!==void 0&&(i.clearcoat=this.clearcoat),this.clearcoatRoughness!==void 0&&(i.clearcoatRoughness=this.clearcoatRoughness),this.clearcoatMap&&this.clearcoatMap.isTexture&&(i.clearcoatMap=this.clearcoatMap.toJSON(e).uuid),this.clearcoatRoughnessMap&&this.clearcoatRoughnessMap.isTexture&&(i.clearcoatRoughnessMap=this.clearcoatRoughnessMap.toJSON(e).uuid),this.clearcoatNormalMap&&this.clearcoatNormalMap.isTexture&&(i.clearcoatNormalMap=this.clearcoatNormalMap.toJSON(e).uuid,i.clearcoatNormalScale=this.clearcoatNormalScale.toArray()),this.dispersion!==void 0&&(i.dispersion=this.dispersion),this.iridescence!==void 0&&(i.iridescence=this.iridescence),this.iridescenceIOR!==void 0&&(i.iridescenceIOR=this.iridescenceIOR),this.iridescenceThicknessRange!==void 0&&(i.iridescenceThicknessRange=this.iridescenceThicknessRange),this.iridescenceMap&&this.iridescenceMap.isTexture&&(i.iridescenceMap=this.iridescenceMap.toJSON(e).uuid),this.iridescenceThicknessMap&&this.iridescenceThicknessMap.isTexture&&(i.iridescenceThicknessMap=this.iridescenceThicknessMap.toJSON(e).uuid),this.anisotropy!==void 0&&(i.anisotropy=this.anisotropy),this.anisotropyRotation!==void 0&&(i.anisotropyRotation=this.anisotropyRotation),this.anisotropyMap&&this.anisotropyMap.isTexture&&(i.anisotropyMap=this.anisotropyMap.toJSON(e).uuid),this.map&&this.map.isTexture&&(i.map=this.map.toJSON(e).uuid),this.matcap&&this.matcap.isTexture&&(i.matcap=this.matcap.toJSON(e).uuid),this.alphaMap&&this.alphaMap.isTexture&&(i.alphaMap=this.alphaMap.toJSON(e).uuid),this.lightMap&&this.lightMap.isTexture&&(i.lightMap=this.lightMap.toJSON(e).uuid,i.lightMapIntensity=this.lightMapIntensity),this.aoMap&&this.aoMap.isTexture&&(i.aoMap=this.aoMap.toJSON(e).uuid,i.aoMapIntensity=this.aoMapIntensity),this.bumpMap&&this.bumpMap.isTexture&&(i.bumpMap=this.bumpMap.toJSON(e).uuid,i.bumpScale=this.bumpScale),this.normalMap&&this.normalMap.isTexture&&(i.normalMap=this.normalMap.toJSON(e).uuid,i.normalMapType=this.normalMapType,i.normalScale=this.normalScale.toArray()),this.displacementMap&&this.displacementMap.isTexture&&(i.displacementMap=this.displacementMap.toJSON(e).uuid,i.displacementScale=this.displacementScale,i.displacementBias=this.displacementBias),this.roughnessMap&&this.roughnessMap.isTexture&&(i.roughnessMap=this.roughnessMap.toJSON(e).uuid),this.metalnessMap&&this.metalnessMap.isTexture&&(i.metalnessMap=this.metalnessMap.toJSON(e).uuid),this.emissiveMap&&this.emissiveMap.isTexture&&(i.emissiveMap=this.emissiveMap.toJSON(e).uuid),this.specularMap&&this.specularMap.isTexture&&(i.specularMap=this.specularMap.toJSON(e).uuid),this.specularIntensityMap&&this.specularIntensityMap.isTexture&&(i.specularIntensityMap=this.specularIntensityMap.toJSON(e).uuid),this.specularColorMap&&this.specularColorMap.isTexture&&(i.specularColorMap=this.specularColorMap.toJSON(e).uuid),this.envMap&&this.envMap.isTexture&&(i.envMap=this.envMap.toJSON(e).uuid,this.combine!==void 0&&(i.combine=this.combine)),this.envMapRotation!==void 0&&(i.envMapRotation=this.envMapRotation.toArray()),this.envMapIntensity!==void 0&&(i.envMapIntensity=this.envMapIntensity),this.reflectivity!==void 0&&(i.reflectivity=this.reflectivity),this.refractionRatio!==void 0&&(i.refractionRatio=this.refractionRatio),this.gradientMap&&this.gradientMap.isTexture&&(i.gradientMap=this.gradientMap.toJSON(e).uuid),this.transmission!==void 0&&(i.transmission=this.transmission),this.transmissionMap&&this.transmissionMap.isTexture&&(i.transmissionMap=this.transmissionMap.toJSON(e).uuid),this.thickness!==void 0&&(i.thickness=this.thickness),this.thicknessMap&&this.thicknessMap.isTexture&&(i.thicknessMap=this.thicknessMap.toJSON(e).uuid),this.attenuationDistance!==void 0&&this.attenuationDistance!==1/0&&(i.attenuationDistance=this.attenuationDistance),this.attenuationColor!==void 0&&(i.attenuationColor=this.attenuationColor.getHex()),this.size!==void 0&&(i.size=this.size),this.shadowSide!==null&&(i.shadowSide=this.shadowSide),this.sizeAttenuation!==void 0&&(i.sizeAttenuation=this.sizeAttenuation),this.blending!==$r&&(i.blending=this.blending),this.side!==Hi&&(i.side=this.side),this.vertexColors===!0&&(i.vertexColors=!0),this.opacity<1&&(i.opacity=this.opacity),this.transparent===!0&&(i.transparent=!0),this.blendSrc!==Sc&&(i.blendSrc=this.blendSrc),this.blendDst!==Mc&&(i.blendDst=this.blendDst),this.blendEquation!==sr&&(i.blendEquation=this.blendEquation),this.blendSrcAlpha!==null&&(i.blendSrcAlpha=this.blendSrcAlpha),this.blendDstAlpha!==null&&(i.blendDstAlpha=this.blendDstAlpha),this.blendEquationAlpha!==null&&(i.blendEquationAlpha=this.blendEquationAlpha),this.blendColor&&this.blendColor.isColor&&(i.blendColor=this.blendColor.getHex()),this.blendAlpha!==0&&(i.blendAlpha=this.blendAlpha),this.depthFunc!==Zr&&(i.depthFunc=this.depthFunc),this.depthTest===!1&&(i.depthTest=this.depthTest),this.depthWrite===!1&&(i.depthWrite=this.depthWrite),this.colorWrite===!1&&(i.colorWrite=this.colorWrite),this.stencilWriteMask!==255&&(i.stencilWriteMask=this.stencilWriteMask),this.stencilFunc!==Ed&&(i.stencilFunc=this.stencilFunc),this.stencilRef!==0&&(i.stencilRef=this.stencilRef),this.stencilFuncMask!==255&&(i.stencilFuncMask=this.stencilFuncMask),this.stencilFail!==wr&&(i.stencilFail=this.stencilFail),this.stencilZFail!==wr&&(i.stencilZFail=this.stencilZFail),this.stencilZPass!==wr&&(i.stencilZPass=this.stencilZPass),this.stencilWrite===!0&&(i.stencilWrite=this.stencilWrite),this.rotation!==void 0&&this.rotation!==0&&(i.rotation=this.rotation),this.polygonOffset===!0&&(i.polygonOffset=!0),this.polygonOffsetFactor!==0&&(i.polygonOffsetFactor=this.polygonOffsetFactor),this.polygonOffsetUnits!==0&&(i.polygonOffsetUnits=this.polygonOffsetUnits),this.linewidth!==void 0&&this.linewidth!==1&&(i.linewidth=this.linewidth),this.dashSize!==void 0&&(i.dashSize=this.dashSize),this.gapSize!==void 0&&(i.gapSize=this.gapSize),this.scale!==void 0&&(i.scale=this.scale),this.dithering===!0&&(i.dithering=!0),this.alphaTest>0&&(i.alphaTest=this.alphaTest),this.alphaHash===!0&&(i.alphaHash=!0),this.alphaToCoverage===!0&&(i.alphaToCoverage=!0),this.premultipliedAlpha===!0&&(i.premultipliedAlpha=!0),this.forceSinglePass===!0&&(i.forceSinglePass=!0),this.wireframe===!0&&(i.wireframe=!0),this.wireframeLinewidth>1&&(i.wireframeLinewidth=this.wireframeLinewidth),this.wireframeLinecap!=="round"&&(i.wireframeLinecap=this.wireframeLinecap),this.wireframeLinejoin!=="round"&&(i.wireframeLinejoin=this.wireframeLinejoin),this.flatShading===!0&&(i.flatShading=!0),this.visible===!1&&(i.visible=!1),this.toneMapped===!1&&(i.toneMapped=!1),this.fog===!1&&(i.fog=!1),Object.keys(this.userData).length>0&&(i.userData=this.userData);function r(s){const o=[];for(const a in s){const l=s[a];delete l.metadata,o.push(l)}return o}if(n){const s=r(e.textures),o=r(e.images);s.length>0&&(i.textures=s),o.length>0&&(i.images=o)}return i}clone(){return new this.constructor().copy(this)}copy(e){this.name=e.name,this.blending=e.blending,this.side=e.side,this.vertexColors=e.vertexColors,this.opacity=e.opacity,this.transparent=e.transparent,this.blendSrc=e.blendSrc,this.blendDst=e.blendDst,this.blendEquation=e.blendEquation,this.blendSrcAlpha=e.blendSrcAlpha,this.blendDstAlpha=e.blendDstAlpha,this.blendEquationAlpha=e.blendEquationAlpha,this.blendColor.copy(e.blendColor),this.blendAlpha=e.blendAlpha,this.depthFunc=e.depthFunc,this.depthTest=e.depthTest,this.depthWrite=e.depthWrite,this.stencilWriteMask=e.stencilWriteMask,this.stencilFunc=e.stencilFunc,this.stencilRef=e.stencilRef,this.stencilFuncMask=e.stencilFuncMask,this.stencilFail=e.stencilFail,this.stencilZFail=e.stencilZFail,this.stencilZPass=e.stencilZPass,this.stencilWrite=e.stencilWrite;const n=e.clippingPlanes;let i=null;if(n!==null){const r=n.length;i=new Array(r);for(let s=0;s!==r;++s)i[s]=n[s].clone()}return this.clippingPlanes=i,this.clipIntersection=e.clipIntersection,this.clipShadows=e.clipShadows,this.shadowSide=e.shadowSide,this.colorWrite=e.colorWrite,this.precision=e.precision,this.polygonOffset=e.polygonOffset,this.polygonOffsetFactor=e.polygonOffsetFactor,this.polygonOffsetUnits=e.polygonOffsetUnits,this.dithering=e.dithering,this.alphaTest=e.alphaTest,this.alphaHash=e.alphaHash,this.alphaToCoverage=e.alphaToCoverage,this.premultipliedAlpha=e.premultipliedAlpha,this.forceSinglePass=e.forceSinglePass,this.visible=e.visible,this.toneMapped=e.toneMapped,this.userData=JSON.parse(JSON.stringify(e.userData)),this}dispose(){this.dispatchEvent({type:"dispose"})}set needsUpdate(e){e===!0&&this.version++}onBuild(){console.warn("Material: onBuild() has been removed.")}}class Wu extends $a{static get type(){return"MeshBasicMaterial"}constructor(e){super(),this.isMeshBasicMaterial=!0,this.color=new ft(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new vi,this.combine=qm,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(e)}copy(e){return super.copy(e),this.color.copy(e.color),this.map=e.map,this.lightMap=e.lightMap,this.lightMapIntensity=e.lightMapIntensity,this.aoMap=e.aoMap,this.aoMapIntensity=e.aoMapIntensity,this.specularMap=e.specularMap,this.alphaMap=e.alphaMap,this.envMap=e.envMap,this.envMapRotation.copy(e.envMapRotation),this.combine=e.combine,this.reflectivity=e.reflectivity,this.refractionRatio=e.refractionRatio,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.wireframeLinecap=e.wireframeLinecap,this.wireframeLinejoin=e.wireframeLinejoin,this.fog=e.fog,this}}const wt=new q,Do=new pt;class Vn{constructor(e,n,i=!1){if(Array.isArray(e))throw new TypeError("THREE.BufferAttribute: array should be a Typed Array.");this.isBufferAttribute=!0,this.name="",this.array=e,this.itemSize=n,this.count=e!==void 0?e.length/n:0,this.normalized=i,this.usage=bd,this.updateRanges=[],this.gpuType=li,this.version=0}onUploadCallback(){}set needsUpdate(e){e===!0&&this.version++}setUsage(e){return this.usage=e,this}addUpdateRange(e,n){this.updateRanges.push({start:e,count:n})}clearUpdateRanges(){this.updateRanges.length=0}copy(e){return this.name=e.name,this.array=new e.array.constructor(e.array),this.itemSize=e.itemSize,this.count=e.count,this.normalized=e.normalized,this.usage=e.usage,this.gpuType=e.gpuType,this}copyAt(e,n,i){e*=this.itemSize,i*=n.itemSize;for(let r=0,s=this.itemSize;r<s;r++)this.array[e+r]=n.array[i+r];return this}copyArray(e){return this.array.set(e),this}applyMatrix3(e){if(this.itemSize===2)for(let n=0,i=this.count;n<i;n++)Do.fromBufferAttribute(this,n),Do.applyMatrix3(e),this.setXY(n,Do.x,Do.y);else if(this.itemSize===3)for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.applyMatrix3(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}applyMatrix4(e){for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.applyMatrix4(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}applyNormalMatrix(e){for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.applyNormalMatrix(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}transformDirection(e){for(let n=0,i=this.count;n<i;n++)wt.fromBufferAttribute(this,n),wt.transformDirection(e),this.setXYZ(n,wt.x,wt.y,wt.z);return this}set(e,n=0){return this.array.set(e,n),this}getComponent(e,n){let i=this.array[e*this.itemSize+n];return this.normalized&&(i=Es(i,this.array)),i}setComponent(e,n,i){return this.normalized&&(i=Jt(i,this.array)),this.array[e*this.itemSize+n]=i,this}getX(e){let n=this.array[e*this.itemSize];return this.normalized&&(n=Es(n,this.array)),n}setX(e,n){return this.normalized&&(n=Jt(n,this.array)),this.array[e*this.itemSize]=n,this}getY(e){let n=this.array[e*this.itemSize+1];return this.normalized&&(n=Es(n,this.array)),n}setY(e,n){return this.normalized&&(n=Jt(n,this.array)),this.array[e*this.itemSize+1]=n,this}getZ(e){let n=this.array[e*this.itemSize+2];return this.normalized&&(n=Es(n,this.array)),n}setZ(e,n){return this.normalized&&(n=Jt(n,this.array)),this.array[e*this.itemSize+2]=n,this}getW(e){let n=this.array[e*this.itemSize+3];return this.normalized&&(n=Es(n,this.array)),n}setW(e,n){return this.normalized&&(n=Jt(n,this.array)),this.array[e*this.itemSize+3]=n,this}setXY(e,n,i){return e*=this.itemSize,this.normalized&&(n=Jt(n,this.array),i=Jt(i,this.array)),this.array[e+0]=n,this.array[e+1]=i,this}setXYZ(e,n,i,r){return e*=this.itemSize,this.normalized&&(n=Jt(n,this.array),i=Jt(i,this.array),r=Jt(r,this.array)),this.array[e+0]=n,this.array[e+1]=i,this.array[e+2]=r,this}setXYZW(e,n,i,r,s){return e*=this.itemSize,this.normalized&&(n=Jt(n,this.array),i=Jt(i,this.array),r=Jt(r,this.array),s=Jt(s,this.array)),this.array[e+0]=n,this.array[e+1]=i,this.array[e+2]=r,this.array[e+3]=s,this}onUpload(e){return this.onUploadCallback=e,this}clone(){return new this.constructor(this.array,this.itemSize).copy(this)}toJSON(){const e={itemSize:this.itemSize,type:this.array.constructor.name,array:Array.from(this.array),normalized:this.normalized};return this.name!==""&&(e.name=this.name),this.usage!==bd&&(e.usage=this.usage),e}}class fg extends Vn{constructor(e,n,i){super(new Uint16Array(e),n,i)}}class dg extends Vn{constructor(e,n,i){super(new Uint32Array(e),n,i)}}class Gn extends Vn{constructor(e,n,i){super(new Float32Array(e),n,i)}}let cM=0;const dn=new Pt,zl=new cn,Nr=new q,on=new ho,As=new ho,kt=new q;class $i extends us{constructor(){super(),this.isBufferGeometry=!0,Object.defineProperty(this,"id",{value:cM++}),this.uuid=uo(),this.name="",this.type="BufferGeometry",this.index=null,this.indirect=null,this.attributes={},this.morphAttributes={},this.morphTargetsRelative=!1,this.groups=[],this.boundingBox=null,this.boundingSphere=null,this.drawRange={start:0,count:1/0},this.userData={}}getIndex(){return this.index}setIndex(e){return Array.isArray(e)?this.index=new(og(e)?dg:fg)(e,1):this.index=e,this}setIndirect(e){return this.indirect=e,this}getIndirect(){return this.indirect}getAttribute(e){return this.attributes[e]}setAttribute(e,n){return this.attributes[e]=n,this}deleteAttribute(e){return delete this.attributes[e],this}hasAttribute(e){return this.attributes[e]!==void 0}addGroup(e,n,i=0){this.groups.push({start:e,count:n,materialIndex:i})}clearGroups(){this.groups=[]}setDrawRange(e,n){this.drawRange.start=e,this.drawRange.count=n}applyMatrix4(e){const n=this.attributes.position;n!==void 0&&(n.applyMatrix4(e),n.needsUpdate=!0);const i=this.attributes.normal;if(i!==void 0){const s=new Ke().getNormalMatrix(e);i.applyNormalMatrix(s),i.needsUpdate=!0}const r=this.attributes.tangent;return r!==void 0&&(r.transformDirection(e),r.needsUpdate=!0),this.boundingBox!==null&&this.computeBoundingBox(),this.boundingSphere!==null&&this.computeBoundingSphere(),this}applyQuaternion(e){return dn.makeRotationFromQuaternion(e),this.applyMatrix4(dn),this}rotateX(e){return dn.makeRotationX(e),this.applyMatrix4(dn),this}rotateY(e){return dn.makeRotationY(e),this.applyMatrix4(dn),this}rotateZ(e){return dn.makeRotationZ(e),this.applyMatrix4(dn),this}translate(e,n,i){return dn.makeTranslation(e,n,i),this.applyMatrix4(dn),this}scale(e,n,i){return dn.makeScale(e,n,i),this.applyMatrix4(dn),this}lookAt(e){return zl.lookAt(e),zl.updateMatrix(),this.applyMatrix4(zl.matrix),this}center(){return this.computeBoundingBox(),this.boundingBox.getCenter(Nr).negate(),this.translate(Nr.x,Nr.y,Nr.z),this}setFromPoints(e){const n=this.getAttribute("position");if(n===void 0){const i=[];for(let r=0,s=e.length;r<s;r++){const o=e[r];i.push(o.x,o.y,o.z||0)}this.setAttribute("position",new Gn(i,3))}else{for(let i=0,r=n.count;i<r;i++){const s=e[i];n.setXYZ(i,s.x,s.y,s.z||0)}e.length>n.count&&console.warn("THREE.BufferGeometry: Buffer size too small for points data. Use .dispose() and create a new geometry."),n.needsUpdate=!0}return this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new ho);const e=this.attributes.position,n=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingBox(): GLBufferAttribute requires a manual bounding box.",this),this.boundingBox.set(new q(-1/0,-1/0,-1/0),new q(1/0,1/0,1/0));return}if(e!==void 0){if(this.boundingBox.setFromBufferAttribute(e),n)for(let i=0,r=n.length;i<r;i++){const s=n[i];on.setFromBufferAttribute(s),this.morphTargetsRelative?(kt.addVectors(this.boundingBox.min,on.min),this.boundingBox.expandByPoint(kt),kt.addVectors(this.boundingBox.max,on.max),this.boundingBox.expandByPoint(kt)):(this.boundingBox.expandByPoint(on.min),this.boundingBox.expandByPoint(on.max))}}else this.boundingBox.makeEmpty();(isNaN(this.boundingBox.min.x)||isNaN(this.boundingBox.min.y)||isNaN(this.boundingBox.min.z))&&console.error('THREE.BufferGeometry.computeBoundingBox(): Computed min/max have NaN values. The "position" attribute is likely to have NaN values.',this)}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new Gu);const e=this.attributes.position,n=this.morphAttributes.position;if(e&&e.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingSphere(): GLBufferAttribute requires a manual bounding sphere.",this),this.boundingSphere.set(new q,1/0);return}if(e){const i=this.boundingSphere.center;if(on.setFromBufferAttribute(e),n)for(let s=0,o=n.length;s<o;s++){const a=n[s];As.setFromBufferAttribute(a),this.morphTargetsRelative?(kt.addVectors(on.min,As.min),on.expandByPoint(kt),kt.addVectors(on.max,As.max),on.expandByPoint(kt)):(on.expandByPoint(As.min),on.expandByPoint(As.max))}on.getCenter(i);let r=0;for(let s=0,o=e.count;s<o;s++)kt.fromBufferAttribute(e,s),r=Math.max(r,i.distanceToSquared(kt));if(n)for(let s=0,o=n.length;s<o;s++){const a=n[s],l=this.morphTargetsRelative;for(let c=0,u=a.count;c<u;c++)kt.fromBufferAttribute(a,c),l&&(Nr.fromBufferAttribute(e,c),kt.add(Nr)),r=Math.max(r,i.distanceToSquared(kt))}this.boundingSphere.radius=Math.sqrt(r),isNaN(this.boundingSphere.radius)&&console.error('THREE.BufferGeometry.computeBoundingSphere(): Computed radius is NaN. The "position" attribute is likely to have NaN values.',this)}}computeTangents(){const e=this.index,n=this.attributes;if(e===null||n.position===void 0||n.normal===void 0||n.uv===void 0){console.error("THREE.BufferGeometry: .computeTangents() failed. Missing required attributes (index, position, normal or uv)");return}const i=n.position,r=n.normal,s=n.uv;this.hasAttribute("tangent")===!1&&this.setAttribute("tangent",new Vn(new Float32Array(4*i.count),4));const o=this.getAttribute("tangent"),a=[],l=[];for(let I=0;I<i.count;I++)a[I]=new q,l[I]=new q;const c=new q,u=new q,f=new q,h=new pt,p=new pt,g=new pt,v=new q,m=new q;function d(I,E,M){c.fromBufferAttribute(i,I),u.fromBufferAttribute(i,E),f.fromBufferAttribute(i,M),h.fromBufferAttribute(s,I),p.fromBufferAttribute(s,E),g.fromBufferAttribute(s,M),u.sub(c),f.sub(c),p.sub(h),g.sub(h);const C=1/(p.x*g.y-g.x*p.y);isFinite(C)&&(v.copy(u).multiplyScalar(g.y).addScaledVector(f,-p.y).multiplyScalar(C),m.copy(f).multiplyScalar(p.x).addScaledVector(u,-g.x).multiplyScalar(C),a[I].add(v),a[E].add(v),a[M].add(v),l[I].add(m),l[E].add(m),l[M].add(m))}let S=this.groups;S.length===0&&(S=[{start:0,count:e.count}]);for(let I=0,E=S.length;I<E;++I){const M=S[I],C=M.start,J=M.count;for(let $=C,le=C+J;$<le;$+=3)d(e.getX($+0),e.getX($+1),e.getX($+2))}const y=new q,_=new q,O=new q,R=new q;function L(I){O.fromBufferAttribute(r,I),R.copy(O);const E=a[I];y.copy(E),y.sub(O.multiplyScalar(O.dot(E))).normalize(),_.crossVectors(R,E);const C=_.dot(l[I])<0?-1:1;o.setXYZW(I,y.x,y.y,y.z,C)}for(let I=0,E=S.length;I<E;++I){const M=S[I],C=M.start,J=M.count;for(let $=C,le=C+J;$<le;$+=3)L(e.getX($+0)),L(e.getX($+1)),L(e.getX($+2))}}computeVertexNormals(){const e=this.index,n=this.getAttribute("position");if(n!==void 0){let i=this.getAttribute("normal");if(i===void 0)i=new Vn(new Float32Array(n.count*3),3),this.setAttribute("normal",i);else for(let h=0,p=i.count;h<p;h++)i.setXYZ(h,0,0,0);const r=new q,s=new q,o=new q,a=new q,l=new q,c=new q,u=new q,f=new q;if(e)for(let h=0,p=e.count;h<p;h+=3){const g=e.getX(h+0),v=e.getX(h+1),m=e.getX(h+2);r.fromBufferAttribute(n,g),s.fromBufferAttribute(n,v),o.fromBufferAttribute(n,m),u.subVectors(o,s),f.subVectors(r,s),u.cross(f),a.fromBufferAttribute(i,g),l.fromBufferAttribute(i,v),c.fromBufferAttribute(i,m),a.add(u),l.add(u),c.add(u),i.setXYZ(g,a.x,a.y,a.z),i.setXYZ(v,l.x,l.y,l.z),i.setXYZ(m,c.x,c.y,c.z)}else for(let h=0,p=n.count;h<p;h+=3)r.fromBufferAttribute(n,h+0),s.fromBufferAttribute(n,h+1),o.fromBufferAttribute(n,h+2),u.subVectors(o,s),f.subVectors(r,s),u.cross(f),i.setXYZ(h+0,u.x,u.y,u.z),i.setXYZ(h+1,u.x,u.y,u.z),i.setXYZ(h+2,u.x,u.y,u.z);this.normalizeNormals(),i.needsUpdate=!0}}normalizeNormals(){const e=this.attributes.normal;for(let n=0,i=e.count;n<i;n++)kt.fromBufferAttribute(e,n),kt.normalize(),e.setXYZ(n,kt.x,kt.y,kt.z)}toNonIndexed(){function e(a,l){const c=a.array,u=a.itemSize,f=a.normalized,h=new c.constructor(l.length*u);let p=0,g=0;for(let v=0,m=l.length;v<m;v++){a.isInterleavedBufferAttribute?p=l[v]*a.data.stride+a.offset:p=l[v]*u;for(let d=0;d<u;d++)h[g++]=c[p++]}return new Vn(h,u,f)}if(this.index===null)return console.warn("THREE.BufferGeometry.toNonIndexed(): BufferGeometry is already non-indexed."),this;const n=new $i,i=this.index.array,r=this.attributes;for(const a in r){const l=r[a],c=e(l,i);n.setAttribute(a,c)}const s=this.morphAttributes;for(const a in s){const l=[],c=s[a];for(let u=0,f=c.length;u<f;u++){const h=c[u],p=e(h,i);l.push(p)}n.morphAttributes[a]=l}n.morphTargetsRelative=this.morphTargetsRelative;const o=this.groups;for(let a=0,l=o.length;a<l;a++){const c=o[a];n.addGroup(c.start,c.count,c.materialIndex)}return n}toJSON(){const e={metadata:{version:4.6,type:"BufferGeometry",generator:"BufferGeometry.toJSON"}};if(e.uuid=this.uuid,e.type=this.type,this.name!==""&&(e.name=this.name),Object.keys(this.userData).length>0&&(e.userData=this.userData),this.parameters!==void 0){const l=this.parameters;for(const c in l)l[c]!==void 0&&(e[c]=l[c]);return e}e.data={attributes:{}};const n=this.index;n!==null&&(e.data.index={type:n.array.constructor.name,array:Array.prototype.slice.call(n.array)});const i=this.attributes;for(const l in i){const c=i[l];e.data.attributes[l]=c.toJSON(e.data)}const r={};let s=!1;for(const l in this.morphAttributes){const c=this.morphAttributes[l],u=[];for(let f=0,h=c.length;f<h;f++){const p=c[f];u.push(p.toJSON(e.data))}u.length>0&&(r[l]=u,s=!0)}s&&(e.data.morphAttributes=r,e.data.morphTargetsRelative=this.morphTargetsRelative);const o=this.groups;o.length>0&&(e.data.groups=JSON.parse(JSON.stringify(o)));const a=this.boundingSphere;return a!==null&&(e.data.boundingSphere={center:a.center.toArray(),radius:a.radius}),e}clone(){return new this.constructor().copy(this)}copy(e){this.index=null,this.attributes={},this.morphAttributes={},this.groups=[],this.boundingBox=null,this.boundingSphere=null;const n={};this.name=e.name;const i=e.index;i!==null&&this.setIndex(i.clone(n));const r=e.attributes;for(const c in r){const u=r[c];this.setAttribute(c,u.clone(n))}const s=e.morphAttributes;for(const c in s){const u=[],f=s[c];for(let h=0,p=f.length;h<p;h++)u.push(f[h].clone(n));this.morphAttributes[c]=u}this.morphTargetsRelative=e.morphTargetsRelative;const o=e.groups;for(let c=0,u=o.length;c<u;c++){const f=o[c];this.addGroup(f.start,f.count,f.materialIndex)}const a=e.boundingBox;a!==null&&(this.boundingBox=a.clone());const l=e.boundingSphere;return l!==null&&(this.boundingSphere=l.clone()),this.drawRange.start=e.drawRange.start,this.drawRange.count=e.drawRange.count,this.userData=e.userData,this}dispose(){this.dispatchEvent({type:"dispose"})}}const Hd=new Pt,Zi=new tM,Io=new Gu,Vd=new q,Uo=new q,Oo=new q,No=new q,Hl=new q,Fo=new q,Gd=new q,Bo=new q;class zn extends cn{constructor(e=new $i,n=new Wu){super(),this.isMesh=!0,this.type="Mesh",this.geometry=e,this.material=n,this.updateMorphTargets()}copy(e,n){return super.copy(e,n),e.morphTargetInfluences!==void 0&&(this.morphTargetInfluences=e.morphTargetInfluences.slice()),e.morphTargetDictionary!==void 0&&(this.morphTargetDictionary=Object.assign({},e.morphTargetDictionary)),this.material=Array.isArray(e.material)?e.material.slice():e.material,this.geometry=e.geometry,this}updateMorphTargets(){const n=this.geometry.morphAttributes,i=Object.keys(n);if(i.length>0){const r=n[i[0]];if(r!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let s=0,o=r.length;s<o;s++){const a=r[s].name||String(s);this.morphTargetInfluences.push(0),this.morphTargetDictionary[a]=s}}}}getVertexPosition(e,n){const i=this.geometry,r=i.attributes.position,s=i.morphAttributes.position,o=i.morphTargetsRelative;n.fromBufferAttribute(r,e);const a=this.morphTargetInfluences;if(s&&a){Fo.set(0,0,0);for(let l=0,c=s.length;l<c;l++){const u=a[l],f=s[l];u!==0&&(Hl.fromBufferAttribute(f,e),o?Fo.addScaledVector(Hl,u):Fo.addScaledVector(Hl.sub(n),u))}n.add(Fo)}return n}raycast(e,n){const i=this.geometry,r=this.material,s=this.matrixWorld;r!==void 0&&(i.boundingSphere===null&&i.computeBoundingSphere(),Io.copy(i.boundingSphere),Io.applyMatrix4(s),Zi.copy(e.ray).recast(e.near),!(Io.containsPoint(Zi.origin)===!1&&(Zi.intersectSphere(Io,Vd)===null||Zi.origin.distanceToSquared(Vd)>(e.far-e.near)**2))&&(Hd.copy(s).invert(),Zi.copy(e.ray).applyMatrix4(Hd),!(i.boundingBox!==null&&Zi.intersectsBox(i.boundingBox)===!1)&&this._computeIntersections(e,n,Zi)))}_computeIntersections(e,n,i){let r;const s=this.geometry,o=this.material,a=s.index,l=s.attributes.position,c=s.attributes.uv,u=s.attributes.uv1,f=s.attributes.normal,h=s.groups,p=s.drawRange;if(a!==null)if(Array.isArray(o))for(let g=0,v=h.length;g<v;g++){const m=h[g],d=o[m.materialIndex],S=Math.max(m.start,p.start),y=Math.min(a.count,Math.min(m.start+m.count,p.start+p.count));for(let _=S,O=y;_<O;_+=3){const R=a.getX(_),L=a.getX(_+1),I=a.getX(_+2);r=ko(this,d,e,i,c,u,f,R,L,I),r&&(r.faceIndex=Math.floor(_/3),r.face.materialIndex=m.materialIndex,n.push(r))}}else{const g=Math.max(0,p.start),v=Math.min(a.count,p.start+p.count);for(let m=g,d=v;m<d;m+=3){const S=a.getX(m),y=a.getX(m+1),_=a.getX(m+2);r=ko(this,o,e,i,c,u,f,S,y,_),r&&(r.faceIndex=Math.floor(m/3),n.push(r))}}else if(l!==void 0)if(Array.isArray(o))for(let g=0,v=h.length;g<v;g++){const m=h[g],d=o[m.materialIndex],S=Math.max(m.start,p.start),y=Math.min(l.count,Math.min(m.start+m.count,p.start+p.count));for(let _=S,O=y;_<O;_+=3){const R=_,L=_+1,I=_+2;r=ko(this,d,e,i,c,u,f,R,L,I),r&&(r.faceIndex=Math.floor(_/3),r.face.materialIndex=m.materialIndex,n.push(r))}}else{const g=Math.max(0,p.start),v=Math.min(l.count,p.start+p.count);for(let m=g,d=v;m<d;m+=3){const S=m,y=m+1,_=m+2;r=ko(this,o,e,i,c,u,f,S,y,_),r&&(r.faceIndex=Math.floor(m/3),n.push(r))}}}}function uM(t,e,n,i,r,s,o,a){let l;if(e.side===tn?l=i.intersectTriangle(o,s,r,!0,a):l=i.intersectTriangle(r,s,o,e.side===Hi,a),l===null)return null;Bo.copy(a),Bo.applyMatrix4(t.matrixWorld);const c=n.ray.origin.distanceTo(Bo);return c<n.near||c>n.far?null:{distance:c,point:Bo.clone(),object:t}}function ko(t,e,n,i,r,s,o,a,l,c){t.getVertexPosition(a,Uo),t.getVertexPosition(l,Oo),t.getVertexPosition(c,No);const u=uM(t,e,n,i,Uo,Oo,No,Gd);if(u){const f=new q;bn.getBarycoord(Gd,Uo,Oo,No,f),r&&(u.uv=bn.getInterpolatedAttribute(r,a,l,c,f,new pt)),s&&(u.uv1=bn.getInterpolatedAttribute(s,a,l,c,f,new pt)),o&&(u.normal=bn.getInterpolatedAttribute(o,a,l,c,f,new q),u.normal.dot(i.direction)>0&&u.normal.multiplyScalar(-1));const h={a,b:l,c,normal:new q,materialIndex:0};bn.getNormal(Uo,Oo,No,h.normal),u.face=h,u.barycoord=f}return u}class po extends $i{constructor(e=1,n=1,i=1,r=1,s=1,o=1){super(),this.type="BoxGeometry",this.parameters={width:e,height:n,depth:i,widthSegments:r,heightSegments:s,depthSegments:o};const a=this;r=Math.floor(r),s=Math.floor(s),o=Math.floor(o);const l=[],c=[],u=[],f=[];let h=0,p=0;g("z","y","x",-1,-1,i,n,e,o,s,0),g("z","y","x",1,-1,i,n,-e,o,s,1),g("x","z","y",1,1,e,i,n,r,o,2),g("x","z","y",1,-1,e,i,-n,r,o,3),g("x","y","z",1,-1,e,n,i,r,s,4),g("x","y","z",-1,-1,e,n,-i,r,s,5),this.setIndex(l),this.setAttribute("position",new Gn(c,3)),this.setAttribute("normal",new Gn(u,3)),this.setAttribute("uv",new Gn(f,2));function g(v,m,d,S,y,_,O,R,L,I,E){const M=_/L,C=O/I,J=_/2,$=O/2,le=R/2,ce=L+1,Q=I+1;let ne=0,G=0;const _e=new q;for(let Se=0;Se<Q;Se++){const Le=Se*C-$;for(let Be=0;Be<ce;Be++){const Je=Be*M-J;_e[v]=Je*S,_e[m]=Le*y,_e[d]=le,c.push(_e.x,_e.y,_e.z),_e[v]=0,_e[m]=0,_e[d]=R>0?1:-1,u.push(_e.x,_e.y,_e.z),f.push(Be/L),f.push(1-Se/I),ne+=1}}for(let Se=0;Se<I;Se++)for(let Le=0;Le<L;Le++){const Be=h+Le+ce*Se,Je=h+Le+ce*(Se+1),te=h+(Le+1)+ce*(Se+1),pe=h+(Le+1)+ce*Se;l.push(Be,Je,pe),l.push(Je,te,pe),G+=6}a.addGroup(p,G,E),p+=G,h+=ne}}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new po(e.width,e.height,e.depth,e.widthSegments,e.heightSegments,e.depthSegments)}}function ns(t){const e={};for(const n in t){e[n]={};for(const i in t[n]){const r=t[n][i];r&&(r.isColor||r.isMatrix3||r.isMatrix4||r.isVector2||r.isVector3||r.isVector4||r.isTexture||r.isQuaternion)?r.isRenderTargetTexture?(console.warn("UniformsUtils: Textures of render targets cannot be cloned via cloneUniforms() or mergeUniforms()."),e[n][i]=null):e[n][i]=r.clone():Array.isArray(r)?e[n][i]=r.slice():e[n][i]=r}}return e}function jt(t){const e={};for(let n=0;n<t.length;n++){const i=ns(t[n]);for(const r in i)e[r]=i[r]}return e}function fM(t){const e=[];for(let n=0;n<t.length;n++)e.push(t[n].clone());return e}function hg(t){const e=t.getRenderTarget();return e===null?t.outputColorSpace:e.isXRRenderTarget===!0?e.texture.colorSpace:nt.workingColorSpace}const dM={clone:ns,merge:jt};var hM=`void main() {
	gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,pM=`void main() {
	gl_FragColor = vec4( 1.0, 0.0, 0.0, 1.0 );
}`;class Vi extends $a{static get type(){return"ShaderMaterial"}constructor(e){super(),this.isShaderMaterial=!0,this.defines={},this.uniforms={},this.uniformsGroups=[],this.vertexShader=hM,this.fragmentShader=pM,this.linewidth=1,this.wireframe=!1,this.wireframeLinewidth=1,this.fog=!1,this.lights=!1,this.clipping=!1,this.forceSinglePass=!0,this.extensions={clipCullDistance:!1,multiDraw:!1},this.defaultAttributeValues={color:[1,1,1],uv:[0,0],uv1:[0,0]},this.index0AttributeName=void 0,this.uniformsNeedUpdate=!1,this.glslVersion=null,e!==void 0&&this.setValues(e)}copy(e){return super.copy(e),this.fragmentShader=e.fragmentShader,this.vertexShader=e.vertexShader,this.uniforms=ns(e.uniforms),this.uniformsGroups=fM(e.uniformsGroups),this.defines=Object.assign({},e.defines),this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this.fog=e.fog,this.lights=e.lights,this.clipping=e.clipping,this.extensions=Object.assign({},e.extensions),this.glslVersion=e.glslVersion,this}toJSON(e){const n=super.toJSON(e);n.glslVersion=this.glslVersion,n.uniforms={};for(const r in this.uniforms){const o=this.uniforms[r].value;o&&o.isTexture?n.uniforms[r]={type:"t",value:o.toJSON(e).uuid}:o&&o.isColor?n.uniforms[r]={type:"c",value:o.getHex()}:o&&o.isVector2?n.uniforms[r]={type:"v2",value:o.toArray()}:o&&o.isVector3?n.uniforms[r]={type:"v3",value:o.toArray()}:o&&o.isVector4?n.uniforms[r]={type:"v4",value:o.toArray()}:o&&o.isMatrix3?n.uniforms[r]={type:"m3",value:o.toArray()}:o&&o.isMatrix4?n.uniforms[r]={type:"m4",value:o.toArray()}:n.uniforms[r]={value:o}}Object.keys(this.defines).length>0&&(n.defines=this.defines),n.vertexShader=this.vertexShader,n.fragmentShader=this.fragmentShader,n.lights=this.lights,n.clipping=this.clipping;const i={};for(const r in this.extensions)this.extensions[r]===!0&&(i[r]=!0);return Object.keys(i).length>0&&(n.extensions=i),n}}class pg extends cn{constructor(){super(),this.isCamera=!0,this.type="Camera",this.matrixWorldInverse=new Pt,this.projectionMatrix=new Pt,this.projectionMatrixInverse=new Pt,this.coordinateSystem=ci}copy(e,n){return super.copy(e,n),this.matrixWorldInverse.copy(e.matrixWorldInverse),this.projectionMatrix.copy(e.projectionMatrix),this.projectionMatrixInverse.copy(e.projectionMatrixInverse),this.coordinateSystem=e.coordinateSystem,this}getWorldDirection(e){return super.getWorldDirection(e).negate()}updateMatrixWorld(e){super.updateMatrixWorld(e),this.matrixWorldInverse.copy(this.matrixWorld).invert()}updateWorldMatrix(e,n){super.updateWorldMatrix(e,n),this.matrixWorldInverse.copy(this.matrixWorld).invert()}clone(){return new this.constructor().copy(this)}}const Pi=new q,Wd=new pt,$d=new pt;class mn extends pg{constructor(e=50,n=1,i=.1,r=2e3){super(),this.isPerspectiveCamera=!0,this.type="PerspectiveCamera",this.fov=e,this.zoom=1,this.near=i,this.far=r,this.focus=10,this.aspect=n,this.view=null,this.filmGauge=35,this.filmOffset=0,this.updateProjectionMatrix()}copy(e,n){return super.copy(e,n),this.fov=e.fov,this.zoom=e.zoom,this.near=e.near,this.far=e.far,this.focus=e.focus,this.aspect=e.aspect,this.view=e.view===null?null:Object.assign({},e.view),this.filmGauge=e.filmGauge,this.filmOffset=e.filmOffset,this}setFocalLength(e){const n=.5*this.getFilmHeight()/e;this.fov=ou*2*Math.atan(n),this.updateProjectionMatrix()}getFocalLength(){const e=Math.tan(Sl*.5*this.fov);return .5*this.getFilmHeight()/e}getEffectiveFOV(){return ou*2*Math.atan(Math.tan(Sl*.5*this.fov)/this.zoom)}getFilmWidth(){return this.filmGauge*Math.min(this.aspect,1)}getFilmHeight(){return this.filmGauge/Math.max(this.aspect,1)}getViewBounds(e,n,i){Pi.set(-1,-1,.5).applyMatrix4(this.projectionMatrixInverse),n.set(Pi.x,Pi.y).multiplyScalar(-e/Pi.z),Pi.set(1,1,.5).applyMatrix4(this.projectionMatrixInverse),i.set(Pi.x,Pi.y).multiplyScalar(-e/Pi.z)}getViewSize(e,n){return this.getViewBounds(e,Wd,$d),n.subVectors($d,Wd)}setViewOffset(e,n,i,r,s,o){this.aspect=e/n,this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=n,this.view.offsetX=i,this.view.offsetY=r,this.view.width=s,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=this.near;let n=e*Math.tan(Sl*.5*this.fov)/this.zoom,i=2*n,r=this.aspect*i,s=-.5*r;const o=this.view;if(this.view!==null&&this.view.enabled){const l=o.fullWidth,c=o.fullHeight;s+=o.offsetX*r/l,n-=o.offsetY*i/c,r*=o.width/l,i*=o.height/c}const a=this.filmOffset;a!==0&&(s+=e*a/this.getFilmWidth()),this.projectionMatrix.makePerspective(s,s+r,n,n-i,e,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const n=super.toJSON(e);return n.object.fov=this.fov,n.object.zoom=this.zoom,n.object.near=this.near,n.object.far=this.far,n.object.focus=this.focus,n.object.aspect=this.aspect,this.view!==null&&(n.object.view=Object.assign({},this.view)),n.object.filmGauge=this.filmGauge,n.object.filmOffset=this.filmOffset,n}}const Fr=-90,Br=1;class mM extends cn{constructor(e,n,i){super(),this.type="CubeCamera",this.renderTarget=i,this.coordinateSystem=null,this.activeMipmapLevel=0;const r=new mn(Fr,Br,e,n);r.layers=this.layers,this.add(r);const s=new mn(Fr,Br,e,n);s.layers=this.layers,this.add(s);const o=new mn(Fr,Br,e,n);o.layers=this.layers,this.add(o);const a=new mn(Fr,Br,e,n);a.layers=this.layers,this.add(a);const l=new mn(Fr,Br,e,n);l.layers=this.layers,this.add(l);const c=new mn(Fr,Br,e,n);c.layers=this.layers,this.add(c)}updateCoordinateSystem(){const e=this.coordinateSystem,n=this.children.concat(),[i,r,s,o,a,l]=n;for(const c of n)this.remove(c);if(e===ci)i.up.set(0,1,0),i.lookAt(1,0,0),r.up.set(0,1,0),r.lookAt(-1,0,0),s.up.set(0,0,-1),s.lookAt(0,1,0),o.up.set(0,0,1),o.lookAt(0,-1,0),a.up.set(0,1,0),a.lookAt(0,0,1),l.up.set(0,1,0),l.lookAt(0,0,-1);else if(e===ba)i.up.set(0,-1,0),i.lookAt(-1,0,0),r.up.set(0,-1,0),r.lookAt(1,0,0),s.up.set(0,0,1),s.lookAt(0,1,0),o.up.set(0,0,-1),o.lookAt(0,-1,0),a.up.set(0,-1,0),a.lookAt(0,0,1),l.up.set(0,-1,0),l.lookAt(0,0,-1);else throw new Error("THREE.CubeCamera.updateCoordinateSystem(): Invalid coordinate system: "+e);for(const c of n)this.add(c),c.updateMatrixWorld()}update(e,n){this.parent===null&&this.updateMatrixWorld();const{renderTarget:i,activeMipmapLevel:r}=this;this.coordinateSystem!==e.coordinateSystem&&(this.coordinateSystem=e.coordinateSystem,this.updateCoordinateSystem());const[s,o,a,l,c,u]=this.children,f=e.getRenderTarget(),h=e.getActiveCubeFace(),p=e.getActiveMipmapLevel(),g=e.xr.enabled;e.xr.enabled=!1;const v=i.texture.generateMipmaps;i.texture.generateMipmaps=!1,e.setRenderTarget(i,0,r),e.render(n,s),e.setRenderTarget(i,1,r),e.render(n,o),e.setRenderTarget(i,2,r),e.render(n,a),e.setRenderTarget(i,3,r),e.render(n,l),e.setRenderTarget(i,4,r),e.render(n,c),i.texture.generateMipmaps=v,e.setRenderTarget(i,5,r),e.render(n,u),e.setRenderTarget(f,h,p),e.xr.enabled=g,i.texture.needsPMREMUpdate=!0}}class mg extends nn{constructor(e,n,i,r,s,o,a,l,c,u){e=e!==void 0?e:[],n=n!==void 0?n:Jr,super(e,n,i,r,s,o,a,l,c,u),this.isCubeTexture=!0,this.flipY=!1}get images(){return this.image}set images(e){this.image=e}}class gM extends yr{constructor(e=1,n={}){super(e,e,n),this.isWebGLCubeRenderTarget=!0;const i={width:e,height:e,depth:1},r=[i,i,i,i,i,i];this.texture=new mg(r,n.mapping,n.wrapS,n.wrapT,n.magFilter,n.minFilter,n.format,n.type,n.anisotropy,n.colorSpace),this.texture.isRenderTargetTexture=!0,this.texture.generateMipmaps=n.generateMipmaps!==void 0?n.generateMipmaps:!1,this.texture.minFilter=n.minFilter!==void 0?n.minFilter:kn}fromEquirectangularTexture(e,n){this.texture.type=n.type,this.texture.colorSpace=n.colorSpace,this.texture.generateMipmaps=n.generateMipmaps,this.texture.minFilter=n.minFilter,this.texture.magFilter=n.magFilter;const i={uniforms:{tEquirect:{value:null}},vertexShader:`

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
			`},r=new po(5,5,5),s=new Vi({name:"CubemapFromEquirect",uniforms:ns(i.uniforms),vertexShader:i.vertexShader,fragmentShader:i.fragmentShader,side:tn,blending:Ni});s.uniforms.tEquirect.value=n;const o=new zn(r,s),a=n.minFilter;return n.minFilter===fr&&(n.minFilter=kn),new mM(1,10,this).update(e,o),n.minFilter=a,o.geometry.dispose(),o.material.dispose(),this}clear(e,n,i,r){const s=e.getRenderTarget();for(let o=0;o<6;o++)e.setRenderTarget(this,o),e.clear(n,i,r);e.setRenderTarget(s)}}const Vl=new q,_M=new q,vM=new Ke;class nr{constructor(e=new q(1,0,0),n=0){this.isPlane=!0,this.normal=e,this.constant=n}set(e,n){return this.normal.copy(e),this.constant=n,this}setComponents(e,n,i,r){return this.normal.set(e,n,i),this.constant=r,this}setFromNormalAndCoplanarPoint(e,n){return this.normal.copy(e),this.constant=-n.dot(this.normal),this}setFromCoplanarPoints(e,n,i){const r=Vl.subVectors(i,n).cross(_M.subVectors(e,n)).normalize();return this.setFromNormalAndCoplanarPoint(r,e),this}copy(e){return this.normal.copy(e.normal),this.constant=e.constant,this}normalize(){const e=1/this.normal.length();return this.normal.multiplyScalar(e),this.constant*=e,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(e){return this.normal.dot(e)+this.constant}distanceToSphere(e){return this.distanceToPoint(e.center)-e.radius}projectPoint(e,n){return n.copy(e).addScaledVector(this.normal,-this.distanceToPoint(e))}intersectLine(e,n){const i=e.delta(Vl),r=this.normal.dot(i);if(r===0)return this.distanceToPoint(e.start)===0?n.copy(e.start):null;const s=-(e.start.dot(this.normal)+this.constant)/r;return s<0||s>1?null:n.copy(e.start).addScaledVector(i,s)}intersectsLine(e){const n=this.distanceToPoint(e.start),i=this.distanceToPoint(e.end);return n<0&&i>0||i<0&&n>0}intersectsBox(e){return e.intersectsPlane(this)}intersectsSphere(e){return e.intersectsPlane(this)}coplanarPoint(e){return e.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(e,n){const i=n||vM.getNormalMatrix(e),r=this.coplanarPoint(Vl).applyMatrix4(e),s=this.normal.applyMatrix3(i).normalize();return this.constant=-r.dot(s),this}translate(e){return this.constant-=e.dot(this.normal),this}equals(e){return e.normal.equals(this.normal)&&e.constant===this.constant}clone(){return new this.constructor().copy(this)}}const Ji=new Gu,zo=new q;class gg{constructor(e=new nr,n=new nr,i=new nr,r=new nr,s=new nr,o=new nr){this.planes=[e,n,i,r,s,o]}set(e,n,i,r,s,o){const a=this.planes;return a[0].copy(e),a[1].copy(n),a[2].copy(i),a[3].copy(r),a[4].copy(s),a[5].copy(o),this}copy(e){const n=this.planes;for(let i=0;i<6;i++)n[i].copy(e.planes[i]);return this}setFromProjectionMatrix(e,n=ci){const i=this.planes,r=e.elements,s=r[0],o=r[1],a=r[2],l=r[3],c=r[4],u=r[5],f=r[6],h=r[7],p=r[8],g=r[9],v=r[10],m=r[11],d=r[12],S=r[13],y=r[14],_=r[15];if(i[0].setComponents(l-s,h-c,m-p,_-d).normalize(),i[1].setComponents(l+s,h+c,m+p,_+d).normalize(),i[2].setComponents(l+o,h+u,m+g,_+S).normalize(),i[3].setComponents(l-o,h-u,m-g,_-S).normalize(),i[4].setComponents(l-a,h-f,m-v,_-y).normalize(),n===ci)i[5].setComponents(l+a,h+f,m+v,_+y).normalize();else if(n===ba)i[5].setComponents(a,f,v,y).normalize();else throw new Error("THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: "+n);return this}intersectsObject(e){if(e.boundingSphere!==void 0)e.boundingSphere===null&&e.computeBoundingSphere(),Ji.copy(e.boundingSphere).applyMatrix4(e.matrixWorld);else{const n=e.geometry;n.boundingSphere===null&&n.computeBoundingSphere(),Ji.copy(n.boundingSphere).applyMatrix4(e.matrixWorld)}return this.intersectsSphere(Ji)}intersectsSprite(e){return Ji.center.set(0,0,0),Ji.radius=.7071067811865476,Ji.applyMatrix4(e.matrixWorld),this.intersectsSphere(Ji)}intersectsSphere(e){const n=this.planes,i=e.center,r=-e.radius;for(let s=0;s<6;s++)if(n[s].distanceToPoint(i)<r)return!1;return!0}intersectsBox(e){const n=this.planes;for(let i=0;i<6;i++){const r=n[i];if(zo.x=r.normal.x>0?e.max.x:e.min.x,zo.y=r.normal.y>0?e.max.y:e.min.y,zo.z=r.normal.z>0?e.max.z:e.min.z,r.distanceToPoint(zo)<0)return!1}return!0}containsPoint(e){const n=this.planes;for(let i=0;i<6;i++)if(n[i].distanceToPoint(e)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}}function _g(){let t=null,e=!1,n=null,i=null;function r(s,o){n(s,o),i=t.requestAnimationFrame(r)}return{start:function(){e!==!0&&n!==null&&(i=t.requestAnimationFrame(r),e=!0)},stop:function(){t.cancelAnimationFrame(i),e=!1},setAnimationLoop:function(s){n=s},setContext:function(s){t=s}}}function xM(t){const e=new WeakMap;function n(a,l){const c=a.array,u=a.usage,f=c.byteLength,h=t.createBuffer();t.bindBuffer(l,h),t.bufferData(l,c,u),a.onUploadCallback();let p;if(c instanceof Float32Array)p=t.FLOAT;else if(c instanceof Uint16Array)a.isFloat16BufferAttribute?p=t.HALF_FLOAT:p=t.UNSIGNED_SHORT;else if(c instanceof Int16Array)p=t.SHORT;else if(c instanceof Uint32Array)p=t.UNSIGNED_INT;else if(c instanceof Int32Array)p=t.INT;else if(c instanceof Int8Array)p=t.BYTE;else if(c instanceof Uint8Array)p=t.UNSIGNED_BYTE;else if(c instanceof Uint8ClampedArray)p=t.UNSIGNED_BYTE;else throw new Error("THREE.WebGLAttributes: Unsupported buffer data format: "+c);return{buffer:h,type:p,bytesPerElement:c.BYTES_PER_ELEMENT,version:a.version,size:f}}function i(a,l,c){const u=l.array,f=l.updateRanges;if(t.bindBuffer(c,a),f.length===0)t.bufferSubData(c,0,u);else{f.sort((p,g)=>p.start-g.start);let h=0;for(let p=1;p<f.length;p++){const g=f[h],v=f[p];v.start<=g.start+g.count+1?g.count=Math.max(g.count,v.start+v.count-g.start):(++h,f[h]=v)}f.length=h+1;for(let p=0,g=f.length;p<g;p++){const v=f[p];t.bufferSubData(c,v.start*u.BYTES_PER_ELEMENT,u,v.start,v.count)}l.clearUpdateRanges()}l.onUploadCallback()}function r(a){return a.isInterleavedBufferAttribute&&(a=a.data),e.get(a)}function s(a){a.isInterleavedBufferAttribute&&(a=a.data);const l=e.get(a);l&&(t.deleteBuffer(l.buffer),e.delete(a))}function o(a,l){if(a.isInterleavedBufferAttribute&&(a=a.data),a.isGLBufferAttribute){const u=e.get(a);(!u||u.version<a.version)&&e.set(a,{buffer:a.buffer,type:a.type,bytesPerElement:a.elementSize,version:a.version});return}const c=e.get(a);if(c===void 0)e.set(a,n(a,l));else if(c.version<a.version){if(c.size!==a.array.byteLength)throw new Error("THREE.WebGLAttributes: The size of the buffer attribute's array buffer does not match the original size. Resizing buffer attributes is not supported.");i(c.buffer,a,l),c.version=a.version}}return{get:r,remove:s,update:o}}class Xa extends $i{constructor(e=1,n=1,i=1,r=1){super(),this.type="PlaneGeometry",this.parameters={width:e,height:n,widthSegments:i,heightSegments:r};const s=e/2,o=n/2,a=Math.floor(i),l=Math.floor(r),c=a+1,u=l+1,f=e/a,h=n/l,p=[],g=[],v=[],m=[];for(let d=0;d<u;d++){const S=d*h-o;for(let y=0;y<c;y++){const _=y*f-s;g.push(_,-S,0),v.push(0,0,1),m.push(y/a),m.push(1-d/l)}}for(let d=0;d<l;d++)for(let S=0;S<a;S++){const y=S+c*d,_=S+c*(d+1),O=S+1+c*(d+1),R=S+1+c*d;p.push(y,_,R),p.push(_,O,R)}this.setIndex(p),this.setAttribute("position",new Gn(g,3)),this.setAttribute("normal",new Gn(v,3)),this.setAttribute("uv",new Gn(m,2))}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new Xa(e.width,e.height,e.widthSegments,e.heightSegments)}}var yM=`#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif`,SM=`#ifdef USE_ALPHAHASH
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
#endif`,MM=`#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif`,EM=`#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,bM=`#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif`,TM=`#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif`,wM=`#ifdef USE_AOMAP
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
#endif`,AM=`#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif`,RM=`#ifdef USE_BATCHING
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
#endif`,CM=`#ifdef USE_BATCHING
	mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
#endif`,PM=`vec3 transformed = vec3( position );
#ifdef USE_ALPHAHASH
	vPosition = vec3( position );
#endif`,LM=`vec3 objectNormal = vec3( normal );
#ifdef USE_TANGENT
	vec3 objectTangent = vec3( tangent.xyz );
#endif`,DM=`float G_BlinnPhong_Implicit( ) {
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
} // validated`,IM=`#ifdef USE_IRIDESCENCE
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
#endif`,UM=`#ifdef USE_BUMPMAP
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
#endif`,OM=`#if NUM_CLIPPING_PLANES > 0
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
#endif`,NM=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ NUM_CLIPPING_PLANES ];
#endif`,FM=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
#endif`,BM=`#if NUM_CLIPPING_PLANES > 0
	vClipPosition = - mvPosition.xyz;
#endif`,kM=`#if defined( USE_COLOR_ALPHA )
	diffuseColor *= vColor;
#elif defined( USE_COLOR )
	diffuseColor.rgb *= vColor;
#endif`,zM=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR )
	varying vec3 vColor;
#endif`,HM=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	varying vec3 vColor;
#endif`,VM=`#if defined( USE_COLOR_ALPHA )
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
#endif`,GM=`#define PI 3.141592653589793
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
} // validated`,WM=`#ifdef ENVMAP_TYPE_CUBE_UV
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
#endif`,$M=`vec3 transformedNormal = objectNormal;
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
#endif`,XM=`#ifdef USE_DISPLACEMENTMAP
	uniform sampler2D displacementMap;
	uniform float displacementScale;
	uniform float displacementBias;
#endif`,qM=`#ifdef USE_DISPLACEMENTMAP
	transformed += normalize( objectNormal ) * ( texture2D( displacementMap, vDisplacementMapUv ).x * displacementScale + displacementBias );
#endif`,jM=`#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif`,YM=`#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif`,KM="gl_FragColor = linearToOutputTexel( gl_FragColor );",ZM=`vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}`,JM=`#ifdef USE_ENVMAP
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
#endif`,QM=`#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform float flipEnvMap;
	uniform mat3 envMapRotation;
	#ifdef ENVMAP_TYPE_CUBE
		uniform samplerCube envMap;
	#else
		uniform sampler2D envMap;
	#endif
	
#endif`,eE=`#ifdef USE_ENVMAP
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
#endif`,tE=`#ifdef USE_ENVMAP
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		
		varying vec3 vWorldPosition;
	#else
		varying vec3 vReflect;
		uniform float refractionRatio;
	#endif
#endif`,nE=`#ifdef USE_ENVMAP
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
#endif`,iE=`#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
#endif`,rE=`#ifdef USE_FOG
	varying float vFogDepth;
#endif`,sE=`#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`,oE=`#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`,aE=`#ifdef USE_GRADIENTMAP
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
}`,lE=`#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif`,cE=`LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;`,uE=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert`,fE=`uniform bool receiveShadow;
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
#endif`,dE=`#ifdef USE_ENVMAP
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
#endif`,hE=`ToonMaterial material;
material.diffuseColor = diffuseColor.rgb;`,pE=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Toon`,mE=`BlinnPhongMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularColor = specular;
material.specularShininess = shininess;
material.specularStrength = specularStrength;`,gE=`varying vec3 vViewPosition;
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
#define RE_IndirectDiffuse		RE_IndirectDiffuse_BlinnPhong`,_E=`PhysicalMaterial material;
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
#endif`,vE=`struct PhysicalMaterial {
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
}`,xE=`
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
#endif`,yE=`#if defined( RE_IndirectDiffuse )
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
#endif`,SE=`#if defined( RE_IndirectDiffuse )
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif`,ME=`#if defined( USE_LOGDEPTHBUF )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif`,EE=`#if defined( USE_LOGDEPTHBUF )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,bE=`#ifdef USE_LOGDEPTHBUF
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,TE=`#ifdef USE_LOGDEPTHBUF
	vFragDepth = 1.0 + gl_Position.w;
	vIsPerspective = float( isPerspectiveMatrix( projectionMatrix ) );
#endif`,wE=`#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif`,AE=`#ifdef USE_MAP
	uniform sampler2D map;
#endif`,RE=`#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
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
#endif`,CE=`#if defined( USE_POINTS_UV )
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
#endif`,PE=`float metalnessFactor = metalness;
#ifdef USE_METALNESSMAP
	vec4 texelMetalness = texture2D( metalnessMap, vMetalnessMapUv );
	metalnessFactor *= texelMetalness.b;
#endif`,LE=`#ifdef USE_METALNESSMAP
	uniform sampler2D metalnessMap;
#endif`,DE=`#ifdef USE_INSTANCING_MORPH
	float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	float morphTargetBaseInfluence = texelFetch( morphTexture, ivec2( 0, gl_InstanceID ), 0 ).r;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		morphTargetInfluences[i] =  texelFetch( morphTexture, ivec2( i + 1, gl_InstanceID ), 0 ).r;
	}
#endif`,IE=`#if defined( USE_MORPHCOLORS )
	vColor *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		#if defined( USE_COLOR_ALPHA )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ) * morphTargetInfluences[ i ];
		#elif defined( USE_COLOR )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ).rgb * morphTargetInfluences[ i ];
		#endif
	}
#endif`,UE=`#ifdef USE_MORPHNORMALS
	objectNormal *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) objectNormal += getMorph( gl_VertexID, i, 1 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,OE=`#ifdef USE_MORPHTARGETS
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
#endif`,NE=`#ifdef USE_MORPHTARGETS
	transformed *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) transformed += getMorph( gl_VertexID, i, 0 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,FE=`float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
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
vec3 nonPerturbedNormal = normal;`,BE=`#ifdef USE_NORMALMAP_OBJECTSPACE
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
#endif`,kE=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,zE=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,HE=`#ifndef FLAT_SHADED
	vNormal = normalize( transformedNormal );
	#ifdef USE_TANGENT
		vTangent = normalize( transformedTangent );
		vBitangent = normalize( cross( vNormal, vTangent ) * tangent.w );
	#endif
#endif`,VE=`#ifdef USE_NORMALMAP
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
#endif`,GE=`#ifdef USE_CLEARCOAT
	vec3 clearcoatNormal = nonPerturbedNormal;
#endif`,WE=`#ifdef USE_CLEARCOAT_NORMALMAP
	vec3 clearcoatMapN = texture2D( clearcoatNormalMap, vClearcoatNormalMapUv ).xyz * 2.0 - 1.0;
	clearcoatMapN.xy *= clearcoatNormalScale;
	clearcoatNormal = normalize( tbn2 * clearcoatMapN );
#endif`,$E=`#ifdef USE_CLEARCOATMAP
	uniform sampler2D clearcoatMap;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform sampler2D clearcoatNormalMap;
	uniform vec2 clearcoatNormalScale;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform sampler2D clearcoatRoughnessMap;
#endif`,XE=`#ifdef USE_IRIDESCENCEMAP
	uniform sampler2D iridescenceMap;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform sampler2D iridescenceThicknessMap;
#endif`,qE=`#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`,jE=`vec3 packNormalToRGB( const in vec3 normal ) {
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
}`,YE=`#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif`,KE=`vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
	mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
	mvPosition = instanceMatrix * mvPosition;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`,ZE=`#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif`,JE=`#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif`,QE=`float roughnessFactor = roughness;
#ifdef USE_ROUGHNESSMAP
	vec4 texelRoughness = texture2D( roughnessMap, vRoughnessMapUv );
	roughnessFactor *= texelRoughness.g;
#endif`,eb=`#ifdef USE_ROUGHNESSMAP
	uniform sampler2D roughnessMap;
#endif`,tb=`#if NUM_SPOT_LIGHT_COORDS > 0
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
#endif`,nb=`#if NUM_SPOT_LIGHT_COORDS > 0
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
#endif`,ib=`#if ( defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 || NUM_POINT_LIGHT_SHADOWS > 0 ) ) || ( NUM_SPOT_LIGHT_COORDS > 0 )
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
#endif`,rb=`float getShadowMask() {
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
}`,sb=`#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x );
	mat4 boneMatY = getBoneMatrix( skinIndex.y );
	mat4 boneMatZ = getBoneMatrix( skinIndex.z );
	mat4 boneMatW = getBoneMatrix( skinIndex.w );
#endif`,ob=`#ifdef USE_SKINNING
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
#endif`,ab=`#ifdef USE_SKINNING
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 );
	vec4 skinned = vec4( 0.0 );
	skinned += boneMatX * skinVertex * skinWeight.x;
	skinned += boneMatY * skinVertex * skinWeight.y;
	skinned += boneMatZ * skinVertex * skinWeight.z;
	skinned += boneMatW * skinVertex * skinWeight.w;
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`,lb=`#ifdef USE_SKINNING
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
#endif`,cb=`float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif`,ub=`#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif`,fb=`#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif`,db=`#ifndef saturate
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
vec3 CustomToneMapping( vec3 color ) { return color; }`,hb=`#ifdef USE_TRANSMISSION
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
#endif`,pb=`#ifdef USE_TRANSMISSION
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
#endif`,mb=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,gb=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,_b=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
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
#endif`,vb=`#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
	vec4 worldPosition = vec4( transformed, 1.0 );
	#ifdef USE_BATCHING
		worldPosition = batchingMatrix * worldPosition;
	#endif
	#ifdef USE_INSTANCING
		worldPosition = instanceMatrix * worldPosition;
	#endif
	worldPosition = modelMatrix * worldPosition;
#endif`;const xb=`varying vec2 vUv;
uniform mat3 uvTransform;
void main() {
	vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`,yb=`uniform sampler2D t2D;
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
}`,Sb=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,Mb=`#ifdef ENVMAP_TYPE_CUBE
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
}`,Eb=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,bb=`uniform samplerCube tCube;
uniform float tFlip;
uniform float opacity;
varying vec3 vWorldDirection;
void main() {
	vec4 texColor = textureCube( tCube, vec3( tFlip * vWorldDirection.x, vWorldDirection.yz ) );
	gl_FragColor = texColor;
	gl_FragColor.a *= opacity;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,Tb=`#include <common>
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
}`,wb=`#if DEPTH_PACKING == 3200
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
}`,Ab=`#define DISTANCE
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
}`,Rb=`#define DISTANCE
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
}`,Cb=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
}`,Pb=`uniform sampler2D tEquirect;
varying vec3 vWorldDirection;
#include <common>
void main() {
	vec3 direction = normalize( vWorldDirection );
	vec2 sampleUV = equirectUv( direction );
	gl_FragColor = texture2D( tEquirect, sampleUV );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,Lb=`uniform float scale;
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
}`,Db=`uniform vec3 diffuse;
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
}`,Ib=`#include <common>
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
}`,Ub=`uniform vec3 diffuse;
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
}`,Ob=`#define LAMBERT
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
}`,Nb=`#define LAMBERT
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
}`,Fb=`#define MATCAP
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
}`,Bb=`#define MATCAP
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
}`,kb=`#define NORMAL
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
}`,zb=`#define NORMAL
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
}`,Hb=`#define PHONG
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
}`,Vb=`#define PHONG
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
}`,Gb=`#define STANDARD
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
}`,Wb=`#define STANDARD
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
}`,$b=`#define TOON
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
}`,Xb=`#define TOON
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
}`,qb=`uniform float size;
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
}`,jb=`uniform vec3 diffuse;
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
}`,Yb=`#include <common>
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
}`,Kb=`uniform vec3 color;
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
}`,Zb=`uniform float rotation;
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
}`,Jb=`uniform vec3 diffuse;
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
}`,Ze={alphahash_fragment:yM,alphahash_pars_fragment:SM,alphamap_fragment:MM,alphamap_pars_fragment:EM,alphatest_fragment:bM,alphatest_pars_fragment:TM,aomap_fragment:wM,aomap_pars_fragment:AM,batching_pars_vertex:RM,batching_vertex:CM,begin_vertex:PM,beginnormal_vertex:LM,bsdfs:DM,iridescence_fragment:IM,bumpmap_pars_fragment:UM,clipping_planes_fragment:OM,clipping_planes_pars_fragment:NM,clipping_planes_pars_vertex:FM,clipping_planes_vertex:BM,color_fragment:kM,color_pars_fragment:zM,color_pars_vertex:HM,color_vertex:VM,common:GM,cube_uv_reflection_fragment:WM,defaultnormal_vertex:$M,displacementmap_pars_vertex:XM,displacementmap_vertex:qM,emissivemap_fragment:jM,emissivemap_pars_fragment:YM,colorspace_fragment:KM,colorspace_pars_fragment:ZM,envmap_fragment:JM,envmap_common_pars_fragment:QM,envmap_pars_fragment:eE,envmap_pars_vertex:tE,envmap_physical_pars_fragment:dE,envmap_vertex:nE,fog_vertex:iE,fog_pars_vertex:rE,fog_fragment:sE,fog_pars_fragment:oE,gradientmap_pars_fragment:aE,lightmap_pars_fragment:lE,lights_lambert_fragment:cE,lights_lambert_pars_fragment:uE,lights_pars_begin:fE,lights_toon_fragment:hE,lights_toon_pars_fragment:pE,lights_phong_fragment:mE,lights_phong_pars_fragment:gE,lights_physical_fragment:_E,lights_physical_pars_fragment:vE,lights_fragment_begin:xE,lights_fragment_maps:yE,lights_fragment_end:SE,logdepthbuf_fragment:ME,logdepthbuf_pars_fragment:EE,logdepthbuf_pars_vertex:bE,logdepthbuf_vertex:TE,map_fragment:wE,map_pars_fragment:AE,map_particle_fragment:RE,map_particle_pars_fragment:CE,metalnessmap_fragment:PE,metalnessmap_pars_fragment:LE,morphinstance_vertex:DE,morphcolor_vertex:IE,morphnormal_vertex:UE,morphtarget_pars_vertex:OE,morphtarget_vertex:NE,normal_fragment_begin:FE,normal_fragment_maps:BE,normal_pars_fragment:kE,normal_pars_vertex:zE,normal_vertex:HE,normalmap_pars_fragment:VE,clearcoat_normal_fragment_begin:GE,clearcoat_normal_fragment_maps:WE,clearcoat_pars_fragment:$E,iridescence_pars_fragment:XE,opaque_fragment:qE,packing:jE,premultiplied_alpha_fragment:YE,project_vertex:KE,dithering_fragment:ZE,dithering_pars_fragment:JE,roughnessmap_fragment:QE,roughnessmap_pars_fragment:eb,shadowmap_pars_fragment:tb,shadowmap_pars_vertex:nb,shadowmap_vertex:ib,shadowmask_pars_fragment:rb,skinbase_vertex:sb,skinning_pars_vertex:ob,skinning_vertex:ab,skinnormal_vertex:lb,specularmap_fragment:cb,specularmap_pars_fragment:ub,tonemapping_fragment:fb,tonemapping_pars_fragment:db,transmission_fragment:hb,transmission_pars_fragment:pb,uv_pars_fragment:mb,uv_pars_vertex:gb,uv_vertex:_b,worldpos_vertex:vb,background_vert:xb,background_frag:yb,backgroundCube_vert:Sb,backgroundCube_frag:Mb,cube_vert:Eb,cube_frag:bb,depth_vert:Tb,depth_frag:wb,distanceRGBA_vert:Ab,distanceRGBA_frag:Rb,equirect_vert:Cb,equirect_frag:Pb,linedashed_vert:Lb,linedashed_frag:Db,meshbasic_vert:Ib,meshbasic_frag:Ub,meshlambert_vert:Ob,meshlambert_frag:Nb,meshmatcap_vert:Fb,meshmatcap_frag:Bb,meshnormal_vert:kb,meshnormal_frag:zb,meshphong_vert:Hb,meshphong_frag:Vb,meshphysical_vert:Gb,meshphysical_frag:Wb,meshtoon_vert:$b,meshtoon_frag:Xb,points_vert:qb,points_frag:jb,shadow_vert:Yb,shadow_frag:Kb,sprite_vert:Zb,sprite_frag:Jb},Me={common:{diffuse:{value:new ft(16777215)},opacity:{value:1},map:{value:null},mapTransform:{value:new Ke},alphaMap:{value:null},alphaMapTransform:{value:new Ke},alphaTest:{value:0}},specularmap:{specularMap:{value:null},specularMapTransform:{value:new Ke}},envmap:{envMap:{value:null},envMapRotation:{value:new Ke},flipEnvMap:{value:-1},reflectivity:{value:1},ior:{value:1.5},refractionRatio:{value:.98}},aomap:{aoMap:{value:null},aoMapIntensity:{value:1},aoMapTransform:{value:new Ke}},lightmap:{lightMap:{value:null},lightMapIntensity:{value:1},lightMapTransform:{value:new Ke}},bumpmap:{bumpMap:{value:null},bumpMapTransform:{value:new Ke},bumpScale:{value:1}},normalmap:{normalMap:{value:null},normalMapTransform:{value:new Ke},normalScale:{value:new pt(1,1)}},displacementmap:{displacementMap:{value:null},displacementMapTransform:{value:new Ke},displacementScale:{value:1},displacementBias:{value:0}},emissivemap:{emissiveMap:{value:null},emissiveMapTransform:{value:new Ke}},metalnessmap:{metalnessMap:{value:null},metalnessMapTransform:{value:new Ke}},roughnessmap:{roughnessMap:{value:null},roughnessMapTransform:{value:new Ke}},gradientmap:{gradientMap:{value:null}},fog:{fogDensity:{value:25e-5},fogNear:{value:1},fogFar:{value:2e3},fogColor:{value:new ft(16777215)}},lights:{ambientLightColor:{value:[]},lightProbe:{value:[]},directionalLights:{value:[],properties:{direction:{},color:{}}},directionalLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},directionalShadowMap:{value:[]},directionalShadowMatrix:{value:[]},spotLights:{value:[],properties:{color:{},position:{},direction:{},distance:{},coneCos:{},penumbraCos:{},decay:{}}},spotLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},spotLightMap:{value:[]},spotShadowMap:{value:[]},spotLightMatrix:{value:[]},pointLights:{value:[],properties:{color:{},position:{},decay:{},distance:{}}},pointLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{},shadowCameraNear:{},shadowCameraFar:{}}},pointShadowMap:{value:[]},pointShadowMatrix:{value:[]},hemisphereLights:{value:[],properties:{direction:{},skyColor:{},groundColor:{}}},rectAreaLights:{value:[],properties:{color:{},position:{},width:{},height:{}}},ltc_1:{value:null},ltc_2:{value:null}},points:{diffuse:{value:new ft(16777215)},opacity:{value:1},size:{value:1},scale:{value:1},map:{value:null},alphaMap:{value:null},alphaMapTransform:{value:new Ke},alphaTest:{value:0},uvTransform:{value:new Ke}},sprite:{diffuse:{value:new ft(16777215)},opacity:{value:1},center:{value:new pt(.5,.5)},rotation:{value:0},map:{value:null},mapTransform:{value:new Ke},alphaMap:{value:null},alphaMapTransform:{value:new Ke},alphaTest:{value:0}}},Fn={basic:{uniforms:jt([Me.common,Me.specularmap,Me.envmap,Me.aomap,Me.lightmap,Me.fog]),vertexShader:Ze.meshbasic_vert,fragmentShader:Ze.meshbasic_frag},lambert:{uniforms:jt([Me.common,Me.specularmap,Me.envmap,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.fog,Me.lights,{emissive:{value:new ft(0)}}]),vertexShader:Ze.meshlambert_vert,fragmentShader:Ze.meshlambert_frag},phong:{uniforms:jt([Me.common,Me.specularmap,Me.envmap,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.fog,Me.lights,{emissive:{value:new ft(0)},specular:{value:new ft(1118481)},shininess:{value:30}}]),vertexShader:Ze.meshphong_vert,fragmentShader:Ze.meshphong_frag},standard:{uniforms:jt([Me.common,Me.envmap,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.roughnessmap,Me.metalnessmap,Me.fog,Me.lights,{emissive:{value:new ft(0)},roughness:{value:1},metalness:{value:0},envMapIntensity:{value:1}}]),vertexShader:Ze.meshphysical_vert,fragmentShader:Ze.meshphysical_frag},toon:{uniforms:jt([Me.common,Me.aomap,Me.lightmap,Me.emissivemap,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.gradientmap,Me.fog,Me.lights,{emissive:{value:new ft(0)}}]),vertexShader:Ze.meshtoon_vert,fragmentShader:Ze.meshtoon_frag},matcap:{uniforms:jt([Me.common,Me.bumpmap,Me.normalmap,Me.displacementmap,Me.fog,{matcap:{value:null}}]),vertexShader:Ze.meshmatcap_vert,fragmentShader:Ze.meshmatcap_frag},points:{uniforms:jt([Me.points,Me.fog]),vertexShader:Ze.points_vert,fragmentShader:Ze.points_frag},dashed:{uniforms:jt([Me.common,Me.fog,{scale:{value:1},dashSize:{value:1},totalSize:{value:2}}]),vertexShader:Ze.linedashed_vert,fragmentShader:Ze.linedashed_frag},depth:{uniforms:jt([Me.common,Me.displacementmap]),vertexShader:Ze.depth_vert,fragmentShader:Ze.depth_frag},normal:{uniforms:jt([Me.common,Me.bumpmap,Me.normalmap,Me.displacementmap,{opacity:{value:1}}]),vertexShader:Ze.meshnormal_vert,fragmentShader:Ze.meshnormal_frag},sprite:{uniforms:jt([Me.sprite,Me.fog]),vertexShader:Ze.sprite_vert,fragmentShader:Ze.sprite_frag},background:{uniforms:{uvTransform:{value:new Ke},t2D:{value:null},backgroundIntensity:{value:1}},vertexShader:Ze.background_vert,fragmentShader:Ze.background_frag},backgroundCube:{uniforms:{envMap:{value:null},flipEnvMap:{value:-1},backgroundBlurriness:{value:0},backgroundIntensity:{value:1},backgroundRotation:{value:new Ke}},vertexShader:Ze.backgroundCube_vert,fragmentShader:Ze.backgroundCube_frag},cube:{uniforms:{tCube:{value:null},tFlip:{value:-1},opacity:{value:1}},vertexShader:Ze.cube_vert,fragmentShader:Ze.cube_frag},equirect:{uniforms:{tEquirect:{value:null}},vertexShader:Ze.equirect_vert,fragmentShader:Ze.equirect_frag},distanceRGBA:{uniforms:jt([Me.common,Me.displacementmap,{referencePosition:{value:new q},nearDistance:{value:1},farDistance:{value:1e3}}]),vertexShader:Ze.distanceRGBA_vert,fragmentShader:Ze.distanceRGBA_frag},shadow:{uniforms:jt([Me.lights,Me.fog,{color:{value:new ft(0)},opacity:{value:1}}]),vertexShader:Ze.shadow_vert,fragmentShader:Ze.shadow_frag}};Fn.physical={uniforms:jt([Fn.standard.uniforms,{clearcoat:{value:0},clearcoatMap:{value:null},clearcoatMapTransform:{value:new Ke},clearcoatNormalMap:{value:null},clearcoatNormalMapTransform:{value:new Ke},clearcoatNormalScale:{value:new pt(1,1)},clearcoatRoughness:{value:0},clearcoatRoughnessMap:{value:null},clearcoatRoughnessMapTransform:{value:new Ke},dispersion:{value:0},iridescence:{value:0},iridescenceMap:{value:null},iridescenceMapTransform:{value:new Ke},iridescenceIOR:{value:1.3},iridescenceThicknessMinimum:{value:100},iridescenceThicknessMaximum:{value:400},iridescenceThicknessMap:{value:null},iridescenceThicknessMapTransform:{value:new Ke},sheen:{value:0},sheenColor:{value:new ft(0)},sheenColorMap:{value:null},sheenColorMapTransform:{value:new Ke},sheenRoughness:{value:1},sheenRoughnessMap:{value:null},sheenRoughnessMapTransform:{value:new Ke},transmission:{value:0},transmissionMap:{value:null},transmissionMapTransform:{value:new Ke},transmissionSamplerSize:{value:new pt},transmissionSamplerMap:{value:null},thickness:{value:0},thicknessMap:{value:null},thicknessMapTransform:{value:new Ke},attenuationDistance:{value:0},attenuationColor:{value:new ft(0)},specularColor:{value:new ft(1,1,1)},specularColorMap:{value:null},specularColorMapTransform:{value:new Ke},specularIntensity:{value:1},specularIntensityMap:{value:null},specularIntensityMapTransform:{value:new Ke},anisotropyVector:{value:new pt},anisotropyMap:{value:null},anisotropyMapTransform:{value:new Ke}}]),vertexShader:Ze.meshphysical_vert,fragmentShader:Ze.meshphysical_frag};const Ho={r:0,b:0,g:0},Qi=new vi,Qb=new Pt;function eT(t,e,n,i,r,s,o){const a=new ft(0);let l=s===!0?0:1,c,u,f=null,h=0,p=null;function g(S){let y=S.isScene===!0?S.background:null;return y&&y.isTexture&&(y=(S.backgroundBlurriness>0?n:e).get(y)),y}function v(S){let y=!1;const _=g(S);_===null?d(a,l):_&&_.isColor&&(d(_,1),y=!0);const O=t.xr.getEnvironmentBlendMode();O==="additive"?i.buffers.color.setClear(0,0,0,1,o):O==="alpha-blend"&&i.buffers.color.setClear(0,0,0,0,o),(t.autoClear||y)&&(i.buffers.depth.setTest(!0),i.buffers.depth.setMask(!0),i.buffers.color.setMask(!0),t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil))}function m(S,y){const _=g(y);_&&(_.isCubeTexture||_.mapping===Ga)?(u===void 0&&(u=new zn(new po(1,1,1),new Vi({name:"BackgroundCubeMaterial",uniforms:ns(Fn.backgroundCube.uniforms),vertexShader:Fn.backgroundCube.vertexShader,fragmentShader:Fn.backgroundCube.fragmentShader,side:tn,depthTest:!1,depthWrite:!1,fog:!1})),u.geometry.deleteAttribute("normal"),u.geometry.deleteAttribute("uv"),u.onBeforeRender=function(O,R,L){this.matrixWorld.copyPosition(L.matrixWorld)},Object.defineProperty(u.material,"envMap",{get:function(){return this.uniforms.envMap.value}}),r.update(u)),Qi.copy(y.backgroundRotation),Qi.x*=-1,Qi.y*=-1,Qi.z*=-1,_.isCubeTexture&&_.isRenderTargetTexture===!1&&(Qi.y*=-1,Qi.z*=-1),u.material.uniforms.envMap.value=_,u.material.uniforms.flipEnvMap.value=_.isCubeTexture&&_.isRenderTargetTexture===!1?-1:1,u.material.uniforms.backgroundBlurriness.value=y.backgroundBlurriness,u.material.uniforms.backgroundIntensity.value=y.backgroundIntensity,u.material.uniforms.backgroundRotation.value.setFromMatrix4(Qb.makeRotationFromEuler(Qi)),u.material.toneMapped=nt.getTransfer(_.colorSpace)!==ut,(f!==_||h!==_.version||p!==t.toneMapping)&&(u.material.needsUpdate=!0,f=_,h=_.version,p=t.toneMapping),u.layers.enableAll(),S.unshift(u,u.geometry,u.material,0,0,null)):_&&_.isTexture&&(c===void 0&&(c=new zn(new Xa(2,2),new Vi({name:"BackgroundMaterial",uniforms:ns(Fn.background.uniforms),vertexShader:Fn.background.vertexShader,fragmentShader:Fn.background.fragmentShader,side:Hi,depthTest:!1,depthWrite:!1,fog:!1})),c.geometry.deleteAttribute("normal"),Object.defineProperty(c.material,"map",{get:function(){return this.uniforms.t2D.value}}),r.update(c)),c.material.uniforms.t2D.value=_,c.material.uniforms.backgroundIntensity.value=y.backgroundIntensity,c.material.toneMapped=nt.getTransfer(_.colorSpace)!==ut,_.matrixAutoUpdate===!0&&_.updateMatrix(),c.material.uniforms.uvTransform.value.copy(_.matrix),(f!==_||h!==_.version||p!==t.toneMapping)&&(c.material.needsUpdate=!0,f=_,h=_.version,p=t.toneMapping),c.layers.enableAll(),S.unshift(c,c.geometry,c.material,0,0,null))}function d(S,y){S.getRGB(Ho,hg(t)),i.buffers.color.setClear(Ho.r,Ho.g,Ho.b,y,o)}return{getClearColor:function(){return a},setClearColor:function(S,y=1){a.set(S),l=y,d(a,l)},getClearAlpha:function(){return l},setClearAlpha:function(S){l=S,d(a,l)},render:v,addToRenderList:m}}function tT(t,e){const n=t.getParameter(t.MAX_VERTEX_ATTRIBS),i={},r=h(null);let s=r,o=!1;function a(M,C,J,$,le){let ce=!1;const Q=f($,J,C);s!==Q&&(s=Q,c(s.object)),ce=p(M,$,J,le),ce&&g(M,$,J,le),le!==null&&e.update(le,t.ELEMENT_ARRAY_BUFFER),(ce||o)&&(o=!1,_(M,C,J,$),le!==null&&t.bindBuffer(t.ELEMENT_ARRAY_BUFFER,e.get(le).buffer))}function l(){return t.createVertexArray()}function c(M){return t.bindVertexArray(M)}function u(M){return t.deleteVertexArray(M)}function f(M,C,J){const $=J.wireframe===!0;let le=i[M.id];le===void 0&&(le={},i[M.id]=le);let ce=le[C.id];ce===void 0&&(ce={},le[C.id]=ce);let Q=ce[$];return Q===void 0&&(Q=h(l()),ce[$]=Q),Q}function h(M){const C=[],J=[],$=[];for(let le=0;le<n;le++)C[le]=0,J[le]=0,$[le]=0;return{geometry:null,program:null,wireframe:!1,newAttributes:C,enabledAttributes:J,attributeDivisors:$,object:M,attributes:{},index:null}}function p(M,C,J,$){const le=s.attributes,ce=C.attributes;let Q=0;const ne=J.getAttributes();for(const G in ne)if(ne[G].location>=0){const Se=le[G];let Le=ce[G];if(Le===void 0&&(G==="instanceMatrix"&&M.instanceMatrix&&(Le=M.instanceMatrix),G==="instanceColor"&&M.instanceColor&&(Le=M.instanceColor)),Se===void 0||Se.attribute!==Le||Le&&Se.data!==Le.data)return!0;Q++}return s.attributesNum!==Q||s.index!==$}function g(M,C,J,$){const le={},ce=C.attributes;let Q=0;const ne=J.getAttributes();for(const G in ne)if(ne[G].location>=0){let Se=ce[G];Se===void 0&&(G==="instanceMatrix"&&M.instanceMatrix&&(Se=M.instanceMatrix),G==="instanceColor"&&M.instanceColor&&(Se=M.instanceColor));const Le={};Le.attribute=Se,Se&&Se.data&&(Le.data=Se.data),le[G]=Le,Q++}s.attributes=le,s.attributesNum=Q,s.index=$}function v(){const M=s.newAttributes;for(let C=0,J=M.length;C<J;C++)M[C]=0}function m(M){d(M,0)}function d(M,C){const J=s.newAttributes,$=s.enabledAttributes,le=s.attributeDivisors;J[M]=1,$[M]===0&&(t.enableVertexAttribArray(M),$[M]=1),le[M]!==C&&(t.vertexAttribDivisor(M,C),le[M]=C)}function S(){const M=s.newAttributes,C=s.enabledAttributes;for(let J=0,$=C.length;J<$;J++)C[J]!==M[J]&&(t.disableVertexAttribArray(J),C[J]=0)}function y(M,C,J,$,le,ce,Q){Q===!0?t.vertexAttribIPointer(M,C,J,le,ce):t.vertexAttribPointer(M,C,J,$,le,ce)}function _(M,C,J,$){v();const le=$.attributes,ce=J.getAttributes(),Q=C.defaultAttributeValues;for(const ne in ce){const G=ce[ne];if(G.location>=0){let _e=le[ne];if(_e===void 0&&(ne==="instanceMatrix"&&M.instanceMatrix&&(_e=M.instanceMatrix),ne==="instanceColor"&&M.instanceColor&&(_e=M.instanceColor)),_e!==void 0){const Se=_e.normalized,Le=_e.itemSize,Be=e.get(_e);if(Be===void 0)continue;const Je=Be.buffer,te=Be.type,pe=Be.bytesPerElement,we=te===t.INT||te===t.UNSIGNED_INT||_e.gpuType===Fu;if(_e.isInterleavedBufferAttribute){const ye=_e.data,Fe=ye.stride,ke=_e.offset;if(ye.isInstancedInterleavedBuffer){for(let Pe=0;Pe<G.locationSize;Pe++)d(G.location+Pe,ye.meshPerAttribute);M.isInstancedMesh!==!0&&$._maxInstanceCount===void 0&&($._maxInstanceCount=ye.meshPerAttribute*ye.count)}else for(let Pe=0;Pe<G.locationSize;Pe++)m(G.location+Pe);t.bindBuffer(t.ARRAY_BUFFER,Je);for(let Pe=0;Pe<G.locationSize;Pe++)y(G.location+Pe,Le/G.locationSize,te,Se,Fe*pe,(ke+Le/G.locationSize*Pe)*pe,we)}else{if(_e.isInstancedBufferAttribute){for(let ye=0;ye<G.locationSize;ye++)d(G.location+ye,_e.meshPerAttribute);M.isInstancedMesh!==!0&&$._maxInstanceCount===void 0&&($._maxInstanceCount=_e.meshPerAttribute*_e.count)}else for(let ye=0;ye<G.locationSize;ye++)m(G.location+ye);t.bindBuffer(t.ARRAY_BUFFER,Je);for(let ye=0;ye<G.locationSize;ye++)y(G.location+ye,Le/G.locationSize,te,Se,Le*pe,Le/G.locationSize*ye*pe,we)}}else if(Q!==void 0){const Se=Q[ne];if(Se!==void 0)switch(Se.length){case 2:t.vertexAttrib2fv(G.location,Se);break;case 3:t.vertexAttrib3fv(G.location,Se);break;case 4:t.vertexAttrib4fv(G.location,Se);break;default:t.vertexAttrib1fv(G.location,Se)}}}}S()}function O(){I();for(const M in i){const C=i[M];for(const J in C){const $=C[J];for(const le in $)u($[le].object),delete $[le];delete C[J]}delete i[M]}}function R(M){if(i[M.id]===void 0)return;const C=i[M.id];for(const J in C){const $=C[J];for(const le in $)u($[le].object),delete $[le];delete C[J]}delete i[M.id]}function L(M){for(const C in i){const J=i[C];if(J[M.id]===void 0)continue;const $=J[M.id];for(const le in $)u($[le].object),delete $[le];delete J[M.id]}}function I(){E(),o=!0,s!==r&&(s=r,c(s.object))}function E(){r.geometry=null,r.program=null,r.wireframe=!1}return{setup:a,reset:I,resetDefaultState:E,dispose:O,releaseStatesOfGeometry:R,releaseStatesOfProgram:L,initAttributes:v,enableAttribute:m,disableUnusedAttributes:S}}function nT(t,e,n){let i;function r(c){i=c}function s(c,u){t.drawArrays(i,c,u),n.update(u,i,1)}function o(c,u,f){f!==0&&(t.drawArraysInstanced(i,c,u,f),n.update(u,i,f))}function a(c,u,f){if(f===0)return;e.get("WEBGL_multi_draw").multiDrawArraysWEBGL(i,c,0,u,0,f);let p=0;for(let g=0;g<f;g++)p+=u[g];n.update(p,i,1)}function l(c,u,f,h){if(f===0)return;const p=e.get("WEBGL_multi_draw");if(p===null)for(let g=0;g<c.length;g++)o(c[g],u[g],h[g]);else{p.multiDrawArraysInstancedWEBGL(i,c,0,u,0,h,0,f);let g=0;for(let v=0;v<f;v++)g+=u[v]*h[v];n.update(g,i,1)}}this.setMode=r,this.render=s,this.renderInstances=o,this.renderMultiDraw=a,this.renderMultiDrawInstances=l}function iT(t,e,n,i){let r;function s(){if(r!==void 0)return r;if(e.has("EXT_texture_filter_anisotropic")===!0){const L=e.get("EXT_texture_filter_anisotropic");r=t.getParameter(L.MAX_TEXTURE_MAX_ANISOTROPY_EXT)}else r=0;return r}function o(L){return!(L!==Tn&&i.convert(L)!==t.getParameter(t.IMPLEMENTATION_COLOR_READ_FORMAT))}function a(L){const I=L===co&&(e.has("EXT_color_buffer_half_float")||e.has("EXT_color_buffer_float"));return!(L!==_i&&i.convert(L)!==t.getParameter(t.IMPLEMENTATION_COLOR_READ_TYPE)&&L!==li&&!I)}function l(L){if(L==="highp"){if(t.getShaderPrecisionFormat(t.VERTEX_SHADER,t.HIGH_FLOAT).precision>0&&t.getShaderPrecisionFormat(t.FRAGMENT_SHADER,t.HIGH_FLOAT).precision>0)return"highp";L="mediump"}return L==="mediump"&&t.getShaderPrecisionFormat(t.VERTEX_SHADER,t.MEDIUM_FLOAT).precision>0&&t.getShaderPrecisionFormat(t.FRAGMENT_SHADER,t.MEDIUM_FLOAT).precision>0?"mediump":"lowp"}let c=n.precision!==void 0?n.precision:"highp";const u=l(c);u!==c&&(console.warn("THREE.WebGLRenderer:",c,"not supported, using",u,"instead."),c=u);const f=n.logarithmicDepthBuffer===!0,h=n.reverseDepthBuffer===!0&&e.has("EXT_clip_control"),p=t.getParameter(t.MAX_TEXTURE_IMAGE_UNITS),g=t.getParameter(t.MAX_VERTEX_TEXTURE_IMAGE_UNITS),v=t.getParameter(t.MAX_TEXTURE_SIZE),m=t.getParameter(t.MAX_CUBE_MAP_TEXTURE_SIZE),d=t.getParameter(t.MAX_VERTEX_ATTRIBS),S=t.getParameter(t.MAX_VERTEX_UNIFORM_VECTORS),y=t.getParameter(t.MAX_VARYING_VECTORS),_=t.getParameter(t.MAX_FRAGMENT_UNIFORM_VECTORS),O=g>0,R=t.getParameter(t.MAX_SAMPLES);return{isWebGL2:!0,getMaxAnisotropy:s,getMaxPrecision:l,textureFormatReadable:o,textureTypeReadable:a,precision:c,logarithmicDepthBuffer:f,reverseDepthBuffer:h,maxTextures:p,maxVertexTextures:g,maxTextureSize:v,maxCubemapSize:m,maxAttributes:d,maxVertexUniforms:S,maxVaryings:y,maxFragmentUniforms:_,vertexTextures:O,maxSamples:R}}function rT(t){const e=this;let n=null,i=0,r=!1,s=!1;const o=new nr,a=new Ke,l={value:null,needsUpdate:!1};this.uniform=l,this.numPlanes=0,this.numIntersection=0,this.init=function(f,h){const p=f.length!==0||h||i!==0||r;return r=h,i=f.length,p},this.beginShadows=function(){s=!0,u(null)},this.endShadows=function(){s=!1},this.setGlobalState=function(f,h){n=u(f,h,0)},this.setState=function(f,h,p){const g=f.clippingPlanes,v=f.clipIntersection,m=f.clipShadows,d=t.get(f);if(!r||g===null||g.length===0||s&&!m)s?u(null):c();else{const S=s?0:i,y=S*4;let _=d.clippingState||null;l.value=_,_=u(g,h,y,p);for(let O=0;O!==y;++O)_[O]=n[O];d.clippingState=_,this.numIntersection=v?this.numPlanes:0,this.numPlanes+=S}};function c(){l.value!==n&&(l.value=n,l.needsUpdate=i>0),e.numPlanes=i,e.numIntersection=0}function u(f,h,p,g){const v=f!==null?f.length:0;let m=null;if(v!==0){if(m=l.value,g!==!0||m===null){const d=p+v*4,S=h.matrixWorldInverse;a.getNormalMatrix(S),(m===null||m.length<d)&&(m=new Float32Array(d));for(let y=0,_=p;y!==v;++y,_+=4)o.copy(f[y]).applyMatrix4(S,a),o.normal.toArray(m,_),m[_+3]=o.constant}l.value=m,l.needsUpdate=!0}return e.numPlanes=v,e.numIntersection=0,m}}function sT(t){let e=new WeakMap;function n(o,a){return a===Pc?o.mapping=Jr:a===Lc&&(o.mapping=Qr),o}function i(o){if(o&&o.isTexture){const a=o.mapping;if(a===Pc||a===Lc)if(e.has(o)){const l=e.get(o).texture;return n(l,o.mapping)}else{const l=o.image;if(l&&l.height>0){const c=new gM(l.height);return c.fromEquirectangularTexture(t,o),e.set(o,c),o.addEventListener("dispose",r),n(c.texture,o.mapping)}else return null}}return o}function r(o){const a=o.target;a.removeEventListener("dispose",r);const l=e.get(a);l!==void 0&&(e.delete(a),l.dispose())}function s(){e=new WeakMap}return{get:i,dispose:s}}class oT extends pg{constructor(e=-1,n=1,i=1,r=-1,s=.1,o=2e3){super(),this.isOrthographicCamera=!0,this.type="OrthographicCamera",this.zoom=1,this.view=null,this.left=e,this.right=n,this.top=i,this.bottom=r,this.near=s,this.far=o,this.updateProjectionMatrix()}copy(e,n){return super.copy(e,n),this.left=e.left,this.right=e.right,this.top=e.top,this.bottom=e.bottom,this.near=e.near,this.far=e.far,this.zoom=e.zoom,this.view=e.view===null?null:Object.assign({},e.view),this}setViewOffset(e,n,i,r,s,o){this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=e,this.view.fullHeight=n,this.view.offsetX=i,this.view.offsetY=r,this.view.width=s,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const e=(this.right-this.left)/(2*this.zoom),n=(this.top-this.bottom)/(2*this.zoom),i=(this.right+this.left)/2,r=(this.top+this.bottom)/2;let s=i-e,o=i+e,a=r+n,l=r-n;if(this.view!==null&&this.view.enabled){const c=(this.right-this.left)/this.view.fullWidth/this.zoom,u=(this.top-this.bottom)/this.view.fullHeight/this.zoom;s+=c*this.view.offsetX,o=s+c*this.view.width,a-=u*this.view.offsetY,l=a-u*this.view.height}this.projectionMatrix.makeOrthographic(s,o,a,l,this.near,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(e){const n=super.toJSON(e);return n.object.zoom=this.zoom,n.object.left=this.left,n.object.right=this.right,n.object.top=this.top,n.object.bottom=this.bottom,n.object.near=this.near,n.object.far=this.far,this.view!==null&&(n.object.view=Object.assign({},this.view)),n}}const Vr=4,Xd=[.125,.215,.35,.446,.526,.582],or=20,Gl=new oT,qd=new ft;let Wl=null,$l=0,Xl=0,ql=!1;const ir=(1+Math.sqrt(5))/2,kr=1/ir,jd=[new q(-ir,kr,0),new q(ir,kr,0),new q(-kr,0,ir),new q(kr,0,ir),new q(0,ir,-kr),new q(0,ir,kr),new q(-1,1,-1),new q(1,1,-1),new q(-1,1,1),new q(1,1,1)];class Yd{constructor(e){this._renderer=e,this._pingPongRenderTarget=null,this._lodMax=0,this._cubeSize=0,this._lodPlanes=[],this._sizeLods=[],this._sigmas=[],this._blurMaterial=null,this._cubemapMaterial=null,this._equirectMaterial=null,this._compileMaterial(this._blurMaterial)}fromScene(e,n=0,i=.1,r=100){Wl=this._renderer.getRenderTarget(),$l=this._renderer.getActiveCubeFace(),Xl=this._renderer.getActiveMipmapLevel(),ql=this._renderer.xr.enabled,this._renderer.xr.enabled=!1,this._setSize(256);const s=this._allocateTargets();return s.depthBuffer=!0,this._sceneToCubeUV(e,i,r,s),n>0&&this._blur(s,0,0,n),this._applyPMREM(s),this._cleanup(s),s}fromEquirectangular(e,n=null){return this._fromTexture(e,n)}fromCubemap(e,n=null){return this._fromTexture(e,n)}compileCubemapShader(){this._cubemapMaterial===null&&(this._cubemapMaterial=Jd(),this._compileMaterial(this._cubemapMaterial))}compileEquirectangularShader(){this._equirectMaterial===null&&(this._equirectMaterial=Zd(),this._compileMaterial(this._equirectMaterial))}dispose(){this._dispose(),this._cubemapMaterial!==null&&this._cubemapMaterial.dispose(),this._equirectMaterial!==null&&this._equirectMaterial.dispose()}_setSize(e){this._lodMax=Math.floor(Math.log2(e)),this._cubeSize=Math.pow(2,this._lodMax)}_dispose(){this._blurMaterial!==null&&this._blurMaterial.dispose(),this._pingPongRenderTarget!==null&&this._pingPongRenderTarget.dispose();for(let e=0;e<this._lodPlanes.length;e++)this._lodPlanes[e].dispose()}_cleanup(e){this._renderer.setRenderTarget(Wl,$l,Xl),this._renderer.xr.enabled=ql,e.scissorTest=!1,Vo(e,0,0,e.width,e.height)}_fromTexture(e,n){e.mapping===Jr||e.mapping===Qr?this._setSize(e.image.length===0?16:e.image[0].width||e.image[0].image.width):this._setSize(e.image.width/4),Wl=this._renderer.getRenderTarget(),$l=this._renderer.getActiveCubeFace(),Xl=this._renderer.getActiveMipmapLevel(),ql=this._renderer.xr.enabled,this._renderer.xr.enabled=!1;const i=n||this._allocateTargets();return this._textureToCubeUV(e,i),this._applyPMREM(i),this._cleanup(i),i}_allocateTargets(){const e=3*Math.max(this._cubeSize,112),n=4*this._cubeSize,i={magFilter:kn,minFilter:kn,generateMipmaps:!1,type:co,format:Tn,colorSpace:cs,depthBuffer:!1},r=Kd(e,n,i);if(this._pingPongRenderTarget===null||this._pingPongRenderTarget.width!==e||this._pingPongRenderTarget.height!==n){this._pingPongRenderTarget!==null&&this._dispose(),this._pingPongRenderTarget=Kd(e,n,i);const{_lodMax:s}=this;({sizeLods:this._sizeLods,lodPlanes:this._lodPlanes,sigmas:this._sigmas}=aT(s)),this._blurMaterial=lT(s,e,n)}return r}_compileMaterial(e){const n=new zn(this._lodPlanes[0],e);this._renderer.compile(n,Gl)}_sceneToCubeUV(e,n,i,r){const a=new mn(90,1,n,i),l=[1,-1,1,1,1,1],c=[1,1,1,-1,-1,-1],u=this._renderer,f=u.autoClear,h=u.toneMapping;u.getClearColor(qd),u.toneMapping=Fi,u.autoClear=!1;const p=new Wu({name:"PMREM.Background",side:tn,depthWrite:!1,depthTest:!1}),g=new zn(new po,p);let v=!1;const m=e.background;m?m.isColor&&(p.color.copy(m),e.background=null,v=!0):(p.color.copy(qd),v=!0);for(let d=0;d<6;d++){const S=d%3;S===0?(a.up.set(0,l[d],0),a.lookAt(c[d],0,0)):S===1?(a.up.set(0,0,l[d]),a.lookAt(0,c[d],0)):(a.up.set(0,l[d],0),a.lookAt(0,0,c[d]));const y=this._cubeSize;Vo(r,S*y,d>2?y:0,y,y),u.setRenderTarget(r),v&&u.render(g,a),u.render(e,a)}g.geometry.dispose(),g.material.dispose(),u.toneMapping=h,u.autoClear=f,e.background=m}_textureToCubeUV(e,n){const i=this._renderer,r=e.mapping===Jr||e.mapping===Qr;r?(this._cubemapMaterial===null&&(this._cubemapMaterial=Jd()),this._cubemapMaterial.uniforms.flipEnvMap.value=e.isRenderTargetTexture===!1?-1:1):this._equirectMaterial===null&&(this._equirectMaterial=Zd());const s=r?this._cubemapMaterial:this._equirectMaterial,o=new zn(this._lodPlanes[0],s),a=s.uniforms;a.envMap.value=e;const l=this._cubeSize;Vo(n,0,0,3*l,2*l),i.setRenderTarget(n),i.render(o,Gl)}_applyPMREM(e){const n=this._renderer,i=n.autoClear;n.autoClear=!1;const r=this._lodPlanes.length;for(let s=1;s<r;s++){const o=Math.sqrt(this._sigmas[s]*this._sigmas[s]-this._sigmas[s-1]*this._sigmas[s-1]),a=jd[(r-s-1)%jd.length];this._blur(e,s-1,s,o,a)}n.autoClear=i}_blur(e,n,i,r,s){const o=this._pingPongRenderTarget;this._halfBlur(e,o,n,i,r,"latitudinal",s),this._halfBlur(o,e,i,i,r,"longitudinal",s)}_halfBlur(e,n,i,r,s,o,a){const l=this._renderer,c=this._blurMaterial;o!=="latitudinal"&&o!=="longitudinal"&&console.error("blur direction must be either latitudinal or longitudinal!");const u=3,f=new zn(this._lodPlanes[r],c),h=c.uniforms,p=this._sizeLods[i]-1,g=isFinite(s)?Math.PI/(2*p):2*Math.PI/(2*or-1),v=s/g,m=isFinite(s)?1+Math.floor(u*v):or;m>or&&console.warn(`sigmaRadians, ${s}, is too large and will clip, as it requested ${m} samples when the maximum is set to ${or}`);const d=[];let S=0;for(let L=0;L<or;++L){const I=L/v,E=Math.exp(-I*I/2);d.push(E),L===0?S+=E:L<m&&(S+=2*E)}for(let L=0;L<d.length;L++)d[L]=d[L]/S;h.envMap.value=e.texture,h.samples.value=m,h.weights.value=d,h.latitudinal.value=o==="latitudinal",a&&(h.poleAxis.value=a);const{_lodMax:y}=this;h.dTheta.value=g,h.mipInt.value=y-i;const _=this._sizeLods[r],O=3*_*(r>y-Vr?r-y+Vr:0),R=4*(this._cubeSize-_);Vo(n,O,R,3*_,2*_),l.setRenderTarget(n),l.render(f,Gl)}}function aT(t){const e=[],n=[],i=[];let r=t;const s=t-Vr+1+Xd.length;for(let o=0;o<s;o++){const a=Math.pow(2,r);n.push(a);let l=1/a;o>t-Vr?l=Xd[o-t+Vr-1]:o===0&&(l=0),i.push(l);const c=1/(a-2),u=-c,f=1+c,h=[u,u,f,u,f,f,u,u,f,f,u,f],p=6,g=6,v=3,m=2,d=1,S=new Float32Array(v*g*p),y=new Float32Array(m*g*p),_=new Float32Array(d*g*p);for(let R=0;R<p;R++){const L=R%3*2/3-1,I=R>2?0:-1,E=[L,I,0,L+2/3,I,0,L+2/3,I+1,0,L,I,0,L+2/3,I+1,0,L,I+1,0];S.set(E,v*g*R),y.set(h,m*g*R);const M=[R,R,R,R,R,R];_.set(M,d*g*R)}const O=new $i;O.setAttribute("position",new Vn(S,v)),O.setAttribute("uv",new Vn(y,m)),O.setAttribute("faceIndex",new Vn(_,d)),e.push(O),r>Vr&&r--}return{lodPlanes:e,sizeLods:n,sigmas:i}}function Kd(t,e,n){const i=new yr(t,e,n);return i.texture.mapping=Ga,i.texture.name="PMREM.cubeUv",i.scissorTest=!0,i}function Vo(t,e,n,i,r){t.viewport.set(e,n,i,r),t.scissor.set(e,n,i,r)}function lT(t,e,n){const i=new Float32Array(or),r=new q(0,1,0);return new Vi({name:"SphericalGaussianBlur",defines:{n:or,CUBEUV_TEXEL_WIDTH:1/e,CUBEUV_TEXEL_HEIGHT:1/n,CUBEUV_MAX_MIP:`${t}.0`},uniforms:{envMap:{value:null},samples:{value:1},weights:{value:i},latitudinal:{value:!1},dTheta:{value:0},mipInt:{value:0},poleAxis:{value:r}},vertexShader:$u(),fragmentShader:`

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
		`,blending:Ni,depthTest:!1,depthWrite:!1})}function Zd(){return new Vi({name:"EquirectangularToCubeUV",uniforms:{envMap:{value:null}},vertexShader:$u(),fragmentShader:`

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
		`,blending:Ni,depthTest:!1,depthWrite:!1})}function Jd(){return new Vi({name:"CubemapToCubeUV",uniforms:{envMap:{value:null},flipEnvMap:{value:-1}},vertexShader:$u(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			uniform float flipEnvMap;

			varying vec3 vOutputDirection;

			uniform samplerCube envMap;

			void main() {

				gl_FragColor = textureCube( envMap, vec3( flipEnvMap * vOutputDirection.x, vOutputDirection.yz ) );

			}
		`,blending:Ni,depthTest:!1,depthWrite:!1})}function $u(){return`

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
	`}function cT(t){let e=new WeakMap,n=null;function i(a){if(a&&a.isTexture){const l=a.mapping,c=l===Pc||l===Lc,u=l===Jr||l===Qr;if(c||u){let f=e.get(a);const h=f!==void 0?f.texture.pmremVersion:0;if(a.isRenderTargetTexture&&a.pmremVersion!==h)return n===null&&(n=new Yd(t)),f=c?n.fromEquirectangular(a,f):n.fromCubemap(a,f),f.texture.pmremVersion=a.pmremVersion,e.set(a,f),f.texture;if(f!==void 0)return f.texture;{const p=a.image;return c&&p&&p.height>0||u&&p&&r(p)?(n===null&&(n=new Yd(t)),f=c?n.fromEquirectangular(a):n.fromCubemap(a),f.texture.pmremVersion=a.pmremVersion,e.set(a,f),a.addEventListener("dispose",s),f.texture):null}}}return a}function r(a){let l=0;const c=6;for(let u=0;u<c;u++)a[u]!==void 0&&l++;return l===c}function s(a){const l=a.target;l.removeEventListener("dispose",s);const c=e.get(l);c!==void 0&&(e.delete(l),c.dispose())}function o(){e=new WeakMap,n!==null&&(n.dispose(),n=null)}return{get:i,dispose:o}}function uT(t){const e={};function n(i){if(e[i]!==void 0)return e[i];let r;switch(i){case"WEBGL_depth_texture":r=t.getExtension("WEBGL_depth_texture")||t.getExtension("MOZ_WEBGL_depth_texture")||t.getExtension("WEBKIT_WEBGL_depth_texture");break;case"EXT_texture_filter_anisotropic":r=t.getExtension("EXT_texture_filter_anisotropic")||t.getExtension("MOZ_EXT_texture_filter_anisotropic")||t.getExtension("WEBKIT_EXT_texture_filter_anisotropic");break;case"WEBGL_compressed_texture_s3tc":r=t.getExtension("WEBGL_compressed_texture_s3tc")||t.getExtension("MOZ_WEBGL_compressed_texture_s3tc")||t.getExtension("WEBKIT_WEBGL_compressed_texture_s3tc");break;case"WEBGL_compressed_texture_pvrtc":r=t.getExtension("WEBGL_compressed_texture_pvrtc")||t.getExtension("WEBKIT_WEBGL_compressed_texture_pvrtc");break;default:r=t.getExtension(i)}return e[i]=r,r}return{has:function(i){return n(i)!==null},init:function(){n("EXT_color_buffer_float"),n("WEBGL_clip_cull_distance"),n("OES_texture_float_linear"),n("EXT_color_buffer_half_float"),n("WEBGL_multisampled_render_to_texture"),n("WEBGL_render_shared_exponent")},get:function(i){const r=n(i);return r===null&&Ds("THREE.WebGLRenderer: "+i+" extension not supported."),r}}}function fT(t,e,n,i){const r={},s=new WeakMap;function o(f){const h=f.target;h.index!==null&&e.remove(h.index);for(const g in h.attributes)e.remove(h.attributes[g]);for(const g in h.morphAttributes){const v=h.morphAttributes[g];for(let m=0,d=v.length;m<d;m++)e.remove(v[m])}h.removeEventListener("dispose",o),delete r[h.id];const p=s.get(h);p&&(e.remove(p),s.delete(h)),i.releaseStatesOfGeometry(h),h.isInstancedBufferGeometry===!0&&delete h._maxInstanceCount,n.memory.geometries--}function a(f,h){return r[h.id]===!0||(h.addEventListener("dispose",o),r[h.id]=!0,n.memory.geometries++),h}function l(f){const h=f.attributes;for(const g in h)e.update(h[g],t.ARRAY_BUFFER);const p=f.morphAttributes;for(const g in p){const v=p[g];for(let m=0,d=v.length;m<d;m++)e.update(v[m],t.ARRAY_BUFFER)}}function c(f){const h=[],p=f.index,g=f.attributes.position;let v=0;if(p!==null){const S=p.array;v=p.version;for(let y=0,_=S.length;y<_;y+=3){const O=S[y+0],R=S[y+1],L=S[y+2];h.push(O,R,R,L,L,O)}}else if(g!==void 0){const S=g.array;v=g.version;for(let y=0,_=S.length/3-1;y<_;y+=3){const O=y+0,R=y+1,L=y+2;h.push(O,R,R,L,L,O)}}else return;const m=new(og(h)?dg:fg)(h,1);m.version=v;const d=s.get(f);d&&e.remove(d),s.set(f,m)}function u(f){const h=s.get(f);if(h){const p=f.index;p!==null&&h.version<p.version&&c(f)}else c(f);return s.get(f)}return{get:a,update:l,getWireframeAttribute:u}}function dT(t,e,n){let i;function r(h){i=h}let s,o;function a(h){s=h.type,o=h.bytesPerElement}function l(h,p){t.drawElements(i,p,s,h*o),n.update(p,i,1)}function c(h,p,g){g!==0&&(t.drawElementsInstanced(i,p,s,h*o,g),n.update(p,i,g))}function u(h,p,g){if(g===0)return;e.get("WEBGL_multi_draw").multiDrawElementsWEBGL(i,p,0,s,h,0,g);let m=0;for(let d=0;d<g;d++)m+=p[d];n.update(m,i,1)}function f(h,p,g,v){if(g===0)return;const m=e.get("WEBGL_multi_draw");if(m===null)for(let d=0;d<h.length;d++)c(h[d]/o,p[d],v[d]);else{m.multiDrawElementsInstancedWEBGL(i,p,0,s,h,0,v,0,g);let d=0;for(let S=0;S<g;S++)d+=p[S]*v[S];n.update(d,i,1)}}this.setMode=r,this.setIndex=a,this.render=l,this.renderInstances=c,this.renderMultiDraw=u,this.renderMultiDrawInstances=f}function hT(t){const e={geometries:0,textures:0},n={frame:0,calls:0,triangles:0,points:0,lines:0};function i(s,o,a){switch(n.calls++,o){case t.TRIANGLES:n.triangles+=a*(s/3);break;case t.LINES:n.lines+=a*(s/2);break;case t.LINE_STRIP:n.lines+=a*(s-1);break;case t.LINE_LOOP:n.lines+=a*s;break;case t.POINTS:n.points+=a*s;break;default:console.error("THREE.WebGLInfo: Unknown draw mode:",o);break}}function r(){n.calls=0,n.triangles=0,n.points=0,n.lines=0}return{memory:e,render:n,programs:null,autoReset:!0,reset:r,update:i}}function pT(t,e,n){const i=new WeakMap,r=new bt;function s(o,a,l){const c=o.morphTargetInfluences,u=a.morphAttributes.position||a.morphAttributes.normal||a.morphAttributes.color,f=u!==void 0?u.length:0;let h=i.get(a);if(h===void 0||h.count!==f){let M=function(){I.dispose(),i.delete(a),a.removeEventListener("dispose",M)};var p=M;h!==void 0&&h.texture.dispose();const g=a.morphAttributes.position!==void 0,v=a.morphAttributes.normal!==void 0,m=a.morphAttributes.color!==void 0,d=a.morphAttributes.position||[],S=a.morphAttributes.normal||[],y=a.morphAttributes.color||[];let _=0;g===!0&&(_=1),v===!0&&(_=2),m===!0&&(_=3);let O=a.attributes.position.count*_,R=1;O>e.maxTextureSize&&(R=Math.ceil(O/e.maxTextureSize),O=e.maxTextureSize);const L=new Float32Array(O*R*4*f),I=new lg(L,O,R,f);I.type=li,I.needsUpdate=!0;const E=_*4;for(let C=0;C<f;C++){const J=d[C],$=S[C],le=y[C],ce=O*R*4*C;for(let Q=0;Q<J.count;Q++){const ne=Q*E;g===!0&&(r.fromBufferAttribute(J,Q),L[ce+ne+0]=r.x,L[ce+ne+1]=r.y,L[ce+ne+2]=r.z,L[ce+ne+3]=0),v===!0&&(r.fromBufferAttribute($,Q),L[ce+ne+4]=r.x,L[ce+ne+5]=r.y,L[ce+ne+6]=r.z,L[ce+ne+7]=0),m===!0&&(r.fromBufferAttribute(le,Q),L[ce+ne+8]=r.x,L[ce+ne+9]=r.y,L[ce+ne+10]=r.z,L[ce+ne+11]=le.itemSize===4?r.w:1)}}h={count:f,texture:I,size:new pt(O,R)},i.set(a,h),a.addEventListener("dispose",M)}if(o.isInstancedMesh===!0&&o.morphTexture!==null)l.getUniforms().setValue(t,"morphTexture",o.morphTexture,n);else{let g=0;for(let m=0;m<c.length;m++)g+=c[m];const v=a.morphTargetsRelative?1:1-g;l.getUniforms().setValue(t,"morphTargetBaseInfluence",v),l.getUniforms().setValue(t,"morphTargetInfluences",c)}l.getUniforms().setValue(t,"morphTargetsTexture",h.texture,n),l.getUniforms().setValue(t,"morphTargetsTextureSize",h.size)}return{update:s}}function mT(t,e,n,i){let r=new WeakMap;function s(l){const c=i.render.frame,u=l.geometry,f=e.get(l,u);if(r.get(f)!==c&&(e.update(f),r.set(f,c)),l.isInstancedMesh&&(l.hasEventListener("dispose",a)===!1&&l.addEventListener("dispose",a),r.get(l)!==c&&(n.update(l.instanceMatrix,t.ARRAY_BUFFER),l.instanceColor!==null&&n.update(l.instanceColor,t.ARRAY_BUFFER),r.set(l,c))),l.isSkinnedMesh){const h=l.skeleton;r.get(h)!==c&&(h.update(),r.set(h,c))}return f}function o(){r=new WeakMap}function a(l){const c=l.target;c.removeEventListener("dispose",a),n.remove(c.instanceMatrix),c.instanceColor!==null&&n.remove(c.instanceColor)}return{update:s,dispose:o}}class vg extends nn{constructor(e,n,i,r,s,o,a,l,c,u=Xr){if(u!==Xr&&u!==ts)throw new Error("DepthTexture format must be either THREE.DepthFormat or THREE.DepthStencilFormat");i===void 0&&u===Xr&&(i=xr),i===void 0&&u===ts&&(i=es),super(null,r,s,o,a,l,u,i,c),this.isDepthTexture=!0,this.image={width:e,height:n},this.magFilter=a!==void 0?a:Rn,this.minFilter=l!==void 0?l:Rn,this.flipY=!1,this.generateMipmaps=!1,this.compareFunction=null}copy(e){return super.copy(e),this.compareFunction=e.compareFunction,this}toJSON(e){const n=super.toJSON(e);return this.compareFunction!==null&&(n.compareFunction=this.compareFunction),n}}const xg=new nn,Qd=new vg(1,1),yg=new lg,Sg=new QS,Mg=new mg,eh=[],th=[],nh=new Float32Array(16),ih=new Float32Array(9),rh=new Float32Array(4);function fs(t,e,n){const i=t[0];if(i<=0||i>0)return t;const r=e*n;let s=eh[r];if(s===void 0&&(s=new Float32Array(r),eh[r]=s),e!==0){i.toArray(s,0);for(let o=1,a=0;o!==e;++o)a+=n,t[o].toArray(s,a)}return s}function Nt(t,e){if(t.length!==e.length)return!1;for(let n=0,i=t.length;n<i;n++)if(t[n]!==e[n])return!1;return!0}function Ft(t,e){for(let n=0,i=e.length;n<i;n++)t[n]=e[n]}function qa(t,e){let n=th[e];n===void 0&&(n=new Int32Array(e),th[e]=n);for(let i=0;i!==e;++i)n[i]=t.allocateTextureUnit();return n}function gT(t,e){const n=this.cache;n[0]!==e&&(t.uniform1f(this.addr,e),n[0]=e)}function _T(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2f(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Nt(n,e))return;t.uniform2fv(this.addr,e),Ft(n,e)}}function vT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3f(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else if(e.r!==void 0)(n[0]!==e.r||n[1]!==e.g||n[2]!==e.b)&&(t.uniform3f(this.addr,e.r,e.g,e.b),n[0]=e.r,n[1]=e.g,n[2]=e.b);else{if(Nt(n,e))return;t.uniform3fv(this.addr,e),Ft(n,e)}}function xT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4f(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Nt(n,e))return;t.uniform4fv(this.addr,e),Ft(n,e)}}function yT(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Nt(n,e))return;t.uniformMatrix2fv(this.addr,!1,e),Ft(n,e)}else{if(Nt(n,i))return;rh.set(i),t.uniformMatrix2fv(this.addr,!1,rh),Ft(n,i)}}function ST(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Nt(n,e))return;t.uniformMatrix3fv(this.addr,!1,e),Ft(n,e)}else{if(Nt(n,i))return;ih.set(i),t.uniformMatrix3fv(this.addr,!1,ih),Ft(n,i)}}function MT(t,e){const n=this.cache,i=e.elements;if(i===void 0){if(Nt(n,e))return;t.uniformMatrix4fv(this.addr,!1,e),Ft(n,e)}else{if(Nt(n,i))return;nh.set(i),t.uniformMatrix4fv(this.addr,!1,nh),Ft(n,i)}}function ET(t,e){const n=this.cache;n[0]!==e&&(t.uniform1i(this.addr,e),n[0]=e)}function bT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2i(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Nt(n,e))return;t.uniform2iv(this.addr,e),Ft(n,e)}}function TT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3i(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else{if(Nt(n,e))return;t.uniform3iv(this.addr,e),Ft(n,e)}}function wT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4i(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Nt(n,e))return;t.uniform4iv(this.addr,e),Ft(n,e)}}function AT(t,e){const n=this.cache;n[0]!==e&&(t.uniform1ui(this.addr,e),n[0]=e)}function RT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y)&&(t.uniform2ui(this.addr,e.x,e.y),n[0]=e.x,n[1]=e.y);else{if(Nt(n,e))return;t.uniform2uiv(this.addr,e),Ft(n,e)}}function CT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z)&&(t.uniform3ui(this.addr,e.x,e.y,e.z),n[0]=e.x,n[1]=e.y,n[2]=e.z);else{if(Nt(n,e))return;t.uniform3uiv(this.addr,e),Ft(n,e)}}function PT(t,e){const n=this.cache;if(e.x!==void 0)(n[0]!==e.x||n[1]!==e.y||n[2]!==e.z||n[3]!==e.w)&&(t.uniform4ui(this.addr,e.x,e.y,e.z,e.w),n[0]=e.x,n[1]=e.y,n[2]=e.z,n[3]=e.w);else{if(Nt(n,e))return;t.uniform4uiv(this.addr,e),Ft(n,e)}}function LT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r);let s;this.type===t.SAMPLER_2D_SHADOW?(Qd.compareFunction=sg,s=Qd):s=xg,n.setTexture2D(e||s,r)}function DT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTexture3D(e||Sg,r)}function IT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTextureCube(e||Mg,r)}function UT(t,e,n){const i=this.cache,r=n.allocateTextureUnit();i[0]!==r&&(t.uniform1i(this.addr,r),i[0]=r),n.setTexture2DArray(e||yg,r)}function OT(t){switch(t){case 5126:return gT;case 35664:return _T;case 35665:return vT;case 35666:return xT;case 35674:return yT;case 35675:return ST;case 35676:return MT;case 5124:case 35670:return ET;case 35667:case 35671:return bT;case 35668:case 35672:return TT;case 35669:case 35673:return wT;case 5125:return AT;case 36294:return RT;case 36295:return CT;case 36296:return PT;case 35678:case 36198:case 36298:case 36306:case 35682:return LT;case 35679:case 36299:case 36307:return DT;case 35680:case 36300:case 36308:case 36293:return IT;case 36289:case 36303:case 36311:case 36292:return UT}}function NT(t,e){t.uniform1fv(this.addr,e)}function FT(t,e){const n=fs(e,this.size,2);t.uniform2fv(this.addr,n)}function BT(t,e){const n=fs(e,this.size,3);t.uniform3fv(this.addr,n)}function kT(t,e){const n=fs(e,this.size,4);t.uniform4fv(this.addr,n)}function zT(t,e){const n=fs(e,this.size,4);t.uniformMatrix2fv(this.addr,!1,n)}function HT(t,e){const n=fs(e,this.size,9);t.uniformMatrix3fv(this.addr,!1,n)}function VT(t,e){const n=fs(e,this.size,16);t.uniformMatrix4fv(this.addr,!1,n)}function GT(t,e){t.uniform1iv(this.addr,e)}function WT(t,e){t.uniform2iv(this.addr,e)}function $T(t,e){t.uniform3iv(this.addr,e)}function XT(t,e){t.uniform4iv(this.addr,e)}function qT(t,e){t.uniform1uiv(this.addr,e)}function jT(t,e){t.uniform2uiv(this.addr,e)}function YT(t,e){t.uniform3uiv(this.addr,e)}function KT(t,e){t.uniform4uiv(this.addr,e)}function ZT(t,e,n){const i=this.cache,r=e.length,s=qa(n,r);Nt(i,s)||(t.uniform1iv(this.addr,s),Ft(i,s));for(let o=0;o!==r;++o)n.setTexture2D(e[o]||xg,s[o])}function JT(t,e,n){const i=this.cache,r=e.length,s=qa(n,r);Nt(i,s)||(t.uniform1iv(this.addr,s),Ft(i,s));for(let o=0;o!==r;++o)n.setTexture3D(e[o]||Sg,s[o])}function QT(t,e,n){const i=this.cache,r=e.length,s=qa(n,r);Nt(i,s)||(t.uniform1iv(this.addr,s),Ft(i,s));for(let o=0;o!==r;++o)n.setTextureCube(e[o]||Mg,s[o])}function ew(t,e,n){const i=this.cache,r=e.length,s=qa(n,r);Nt(i,s)||(t.uniform1iv(this.addr,s),Ft(i,s));for(let o=0;o!==r;++o)n.setTexture2DArray(e[o]||yg,s[o])}function tw(t){switch(t){case 5126:return NT;case 35664:return FT;case 35665:return BT;case 35666:return kT;case 35674:return zT;case 35675:return HT;case 35676:return VT;case 5124:case 35670:return GT;case 35667:case 35671:return WT;case 35668:case 35672:return $T;case 35669:case 35673:return XT;case 5125:return qT;case 36294:return jT;case 36295:return YT;case 36296:return KT;case 35678:case 36198:case 36298:case 36306:case 35682:return ZT;case 35679:case 36299:case 36307:return JT;case 35680:case 36300:case 36308:case 36293:return QT;case 36289:case 36303:case 36311:case 36292:return ew}}class nw{constructor(e,n,i){this.id=e,this.addr=i,this.cache=[],this.type=n.type,this.setValue=OT(n.type)}}class iw{constructor(e,n,i){this.id=e,this.addr=i,this.cache=[],this.type=n.type,this.size=n.size,this.setValue=tw(n.type)}}class rw{constructor(e){this.id=e,this.seq=[],this.map={}}setValue(e,n,i){const r=this.seq;for(let s=0,o=r.length;s!==o;++s){const a=r[s];a.setValue(e,n[a.id],i)}}}const jl=/(\w+)(\])?(\[|\.)?/g;function sh(t,e){t.seq.push(e),t.map[e.id]=e}function sw(t,e,n){const i=t.name,r=i.length;for(jl.lastIndex=0;;){const s=jl.exec(i),o=jl.lastIndex;let a=s[1];const l=s[2]==="]",c=s[3];if(l&&(a=a|0),c===void 0||c==="["&&o+2===r){sh(n,c===void 0?new nw(a,t,e):new iw(a,t,e));break}else{let f=n.map[a];f===void 0&&(f=new rw(a),sh(n,f)),n=f}}}class fa{constructor(e,n){this.seq=[],this.map={};const i=e.getProgramParameter(n,e.ACTIVE_UNIFORMS);for(let r=0;r<i;++r){const s=e.getActiveUniform(n,r),o=e.getUniformLocation(n,s.name);sw(s,o,this)}}setValue(e,n,i,r){const s=this.map[n];s!==void 0&&s.setValue(e,i,r)}setOptional(e,n,i){const r=n[i];r!==void 0&&this.setValue(e,i,r)}static upload(e,n,i,r){for(let s=0,o=n.length;s!==o;++s){const a=n[s],l=i[a.id];l.needsUpdate!==!1&&a.setValue(e,l.value,r)}}static seqWithValue(e,n){const i=[];for(let r=0,s=e.length;r!==s;++r){const o=e[r];o.id in n&&i.push(o)}return i}}function oh(t,e,n){const i=t.createShader(e);return t.shaderSource(i,n),t.compileShader(i),i}const ow=37297;let aw=0;function lw(t,e){const n=t.split(`
`),i=[],r=Math.max(e-6,0),s=Math.min(e+6,n.length);for(let o=r;o<s;o++){const a=o+1;i.push(`${a===e?">":" "} ${a}: ${n[o]}`)}return i.join(`
`)}const ah=new Ke;function cw(t){nt._getMatrix(ah,nt.workingColorSpace,t);const e=`mat3( ${ah.elements.map(n=>n.toFixed(4))} )`;switch(nt.getTransfer(t)){case Wa:return[e,"LinearTransferOETF"];case ut:return[e,"sRGBTransferOETF"];default:return console.warn("THREE.WebGLProgram: Unsupported color space: ",t),[e,"LinearTransferOETF"]}}function lh(t,e,n){const i=t.getShaderParameter(e,t.COMPILE_STATUS),r=t.getShaderInfoLog(e).trim();if(i&&r==="")return"";const s=/ERROR: 0:(\d+)/.exec(r);if(s){const o=parseInt(s[1]);return n.toUpperCase()+`

`+r+`

`+lw(t.getShaderSource(e),o)}else return r}function uw(t,e){const n=cw(e);return[`vec4 ${t}( vec4 value ) {`,`	return ${n[1]}( vec4( value.rgb * ${n[0]}, value.a ) );`,"}"].join(`
`)}function fw(t,e){let n;switch(e){case TS:n="Linear";break;case wS:n="Reinhard";break;case AS:n="Cineon";break;case RS:n="ACESFilmic";break;case PS:n="AgX";break;case LS:n="Neutral";break;case CS:n="Custom";break;default:console.warn("THREE.WebGLProgram: Unsupported toneMapping:",e),n="Linear"}return"vec3 "+t+"( vec3 color ) { return "+n+"ToneMapping( color ); }"}const Go=new q;function dw(){nt.getLuminanceCoefficients(Go);const t=Go.x.toFixed(4),e=Go.y.toFixed(4),n=Go.z.toFixed(4);return["float luminance( const in vec3 rgb ) {",`	const vec3 weights = vec3( ${t}, ${e}, ${n} );`,"	return dot( weights, rgb );","}"].join(`
`)}function hw(t){return[t.extensionClipCullDistance?"#extension GL_ANGLE_clip_cull_distance : require":"",t.extensionMultiDraw?"#extension GL_ANGLE_multi_draw : require":""].filter(Is).join(`
`)}function pw(t){const e=[];for(const n in t){const i=t[n];i!==!1&&e.push("#define "+n+" "+i)}return e.join(`
`)}function mw(t,e){const n={},i=t.getProgramParameter(e,t.ACTIVE_ATTRIBUTES);for(let r=0;r<i;r++){const s=t.getActiveAttrib(e,r),o=s.name;let a=1;s.type===t.FLOAT_MAT2&&(a=2),s.type===t.FLOAT_MAT3&&(a=3),s.type===t.FLOAT_MAT4&&(a=4),n[o]={type:s.type,location:t.getAttribLocation(e,o),locationSize:a}}return n}function Is(t){return t!==""}function ch(t,e){const n=e.numSpotLightShadows+e.numSpotLightMaps-e.numSpotLightShadowsWithMaps;return t.replace(/NUM_DIR_LIGHTS/g,e.numDirLights).replace(/NUM_SPOT_LIGHTS/g,e.numSpotLights).replace(/NUM_SPOT_LIGHT_MAPS/g,e.numSpotLightMaps).replace(/NUM_SPOT_LIGHT_COORDS/g,n).replace(/NUM_RECT_AREA_LIGHTS/g,e.numRectAreaLights).replace(/NUM_POINT_LIGHTS/g,e.numPointLights).replace(/NUM_HEMI_LIGHTS/g,e.numHemiLights).replace(/NUM_DIR_LIGHT_SHADOWS/g,e.numDirLightShadows).replace(/NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS/g,e.numSpotLightShadowsWithMaps).replace(/NUM_SPOT_LIGHT_SHADOWS/g,e.numSpotLightShadows).replace(/NUM_POINT_LIGHT_SHADOWS/g,e.numPointLightShadows)}function uh(t,e){return t.replace(/NUM_CLIPPING_PLANES/g,e.numClippingPlanes).replace(/UNION_CLIPPING_PLANES/g,e.numClippingPlanes-e.numClipIntersection)}const gw=/^[ \t]*#include +<([\w\d./]+)>/gm;function au(t){return t.replace(gw,vw)}const _w=new Map;function vw(t,e){let n=Ze[e];if(n===void 0){const i=_w.get(e);if(i!==void 0)n=Ze[i],console.warn('THREE.WebGLRenderer: Shader chunk "%s" has been deprecated. Use "%s" instead.',e,i);else throw new Error("Can not resolve #include <"+e+">")}return au(n)}const xw=/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g;function fh(t){return t.replace(xw,yw)}function yw(t,e,n,i){let r="";for(let s=parseInt(e);s<parseInt(n);s++)r+=i.replace(/\[\s*i\s*\]/g,"[ "+s+" ]").replace(/UNROLLED_LOOP_INDEX/g,s);return r}function dh(t){let e=`precision ${t.precision} float;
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
#define LOW_PRECISION`),e}function Sw(t){let e="SHADOWMAP_TYPE_BASIC";return t.shadowMapType===Xm?e="SHADOWMAP_TYPE_PCF":t.shadowMapType===rS?e="SHADOWMAP_TYPE_PCF_SOFT":t.shadowMapType===ni&&(e="SHADOWMAP_TYPE_VSM"),e}function Mw(t){let e="ENVMAP_TYPE_CUBE";if(t.envMap)switch(t.envMapMode){case Jr:case Qr:e="ENVMAP_TYPE_CUBE";break;case Ga:e="ENVMAP_TYPE_CUBE_UV";break}return e}function Ew(t){let e="ENVMAP_MODE_REFLECTION";if(t.envMap)switch(t.envMapMode){case Qr:e="ENVMAP_MODE_REFRACTION";break}return e}function bw(t){let e="ENVMAP_BLENDING_NONE";if(t.envMap)switch(t.combine){case qm:e="ENVMAP_BLENDING_MULTIPLY";break;case ES:e="ENVMAP_BLENDING_MIX";break;case bS:e="ENVMAP_BLENDING_ADD";break}return e}function Tw(t){const e=t.envMapCubeUVHeight;if(e===null)return null;const n=Math.log2(e)-2,i=1/e;return{texelWidth:1/(3*Math.max(Math.pow(2,n),112)),texelHeight:i,maxMip:n}}function ww(t,e,n,i){const r=t.getContext(),s=n.defines;let o=n.vertexShader,a=n.fragmentShader;const l=Sw(n),c=Mw(n),u=Ew(n),f=bw(n),h=Tw(n),p=hw(n),g=pw(s),v=r.createProgram();let m,d,S=n.glslVersion?"#version "+n.glslVersion+`
`:"";n.isRawShaderMaterial?(m=["#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g].filter(Is).join(`
`),m.length>0&&(m+=`
`),d=["#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g].filter(Is).join(`
`),d.length>0&&(d+=`
`)):(m=[dh(n),"#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g,n.extensionClipCullDistance?"#define USE_CLIP_DISTANCE":"",n.batching?"#define USE_BATCHING":"",n.batchingColor?"#define USE_BATCHING_COLOR":"",n.instancing?"#define USE_INSTANCING":"",n.instancingColor?"#define USE_INSTANCING_COLOR":"",n.instancingMorph?"#define USE_INSTANCING_MORPH":"",n.useFog&&n.fog?"#define USE_FOG":"",n.useFog&&n.fogExp2?"#define FOG_EXP2":"",n.map?"#define USE_MAP":"",n.envMap?"#define USE_ENVMAP":"",n.envMap?"#define "+u:"",n.lightMap?"#define USE_LIGHTMAP":"",n.aoMap?"#define USE_AOMAP":"",n.bumpMap?"#define USE_BUMPMAP":"",n.normalMap?"#define USE_NORMALMAP":"",n.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",n.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",n.displacementMap?"#define USE_DISPLACEMENTMAP":"",n.emissiveMap?"#define USE_EMISSIVEMAP":"",n.anisotropy?"#define USE_ANISOTROPY":"",n.anisotropyMap?"#define USE_ANISOTROPYMAP":"",n.clearcoatMap?"#define USE_CLEARCOATMAP":"",n.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",n.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",n.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",n.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",n.specularMap?"#define USE_SPECULARMAP":"",n.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",n.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",n.roughnessMap?"#define USE_ROUGHNESSMAP":"",n.metalnessMap?"#define USE_METALNESSMAP":"",n.alphaMap?"#define USE_ALPHAMAP":"",n.alphaHash?"#define USE_ALPHAHASH":"",n.transmission?"#define USE_TRANSMISSION":"",n.transmissionMap?"#define USE_TRANSMISSIONMAP":"",n.thicknessMap?"#define USE_THICKNESSMAP":"",n.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",n.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",n.mapUv?"#define MAP_UV "+n.mapUv:"",n.alphaMapUv?"#define ALPHAMAP_UV "+n.alphaMapUv:"",n.lightMapUv?"#define LIGHTMAP_UV "+n.lightMapUv:"",n.aoMapUv?"#define AOMAP_UV "+n.aoMapUv:"",n.emissiveMapUv?"#define EMISSIVEMAP_UV "+n.emissiveMapUv:"",n.bumpMapUv?"#define BUMPMAP_UV "+n.bumpMapUv:"",n.normalMapUv?"#define NORMALMAP_UV "+n.normalMapUv:"",n.displacementMapUv?"#define DISPLACEMENTMAP_UV "+n.displacementMapUv:"",n.metalnessMapUv?"#define METALNESSMAP_UV "+n.metalnessMapUv:"",n.roughnessMapUv?"#define ROUGHNESSMAP_UV "+n.roughnessMapUv:"",n.anisotropyMapUv?"#define ANISOTROPYMAP_UV "+n.anisotropyMapUv:"",n.clearcoatMapUv?"#define CLEARCOATMAP_UV "+n.clearcoatMapUv:"",n.clearcoatNormalMapUv?"#define CLEARCOAT_NORMALMAP_UV "+n.clearcoatNormalMapUv:"",n.clearcoatRoughnessMapUv?"#define CLEARCOAT_ROUGHNESSMAP_UV "+n.clearcoatRoughnessMapUv:"",n.iridescenceMapUv?"#define IRIDESCENCEMAP_UV "+n.iridescenceMapUv:"",n.iridescenceThicknessMapUv?"#define IRIDESCENCE_THICKNESSMAP_UV "+n.iridescenceThicknessMapUv:"",n.sheenColorMapUv?"#define SHEEN_COLORMAP_UV "+n.sheenColorMapUv:"",n.sheenRoughnessMapUv?"#define SHEEN_ROUGHNESSMAP_UV "+n.sheenRoughnessMapUv:"",n.specularMapUv?"#define SPECULARMAP_UV "+n.specularMapUv:"",n.specularColorMapUv?"#define SPECULAR_COLORMAP_UV "+n.specularColorMapUv:"",n.specularIntensityMapUv?"#define SPECULAR_INTENSITYMAP_UV "+n.specularIntensityMapUv:"",n.transmissionMapUv?"#define TRANSMISSIONMAP_UV "+n.transmissionMapUv:"",n.thicknessMapUv?"#define THICKNESSMAP_UV "+n.thicknessMapUv:"",n.vertexTangents&&n.flatShading===!1?"#define USE_TANGENT":"",n.vertexColors?"#define USE_COLOR":"",n.vertexAlphas?"#define USE_COLOR_ALPHA":"",n.vertexUv1s?"#define USE_UV1":"",n.vertexUv2s?"#define USE_UV2":"",n.vertexUv3s?"#define USE_UV3":"",n.pointsUvs?"#define USE_POINTS_UV":"",n.flatShading?"#define FLAT_SHADED":"",n.skinning?"#define USE_SKINNING":"",n.morphTargets?"#define USE_MORPHTARGETS":"",n.morphNormals&&n.flatShading===!1?"#define USE_MORPHNORMALS":"",n.morphColors?"#define USE_MORPHCOLORS":"",n.morphTargetsCount>0?"#define MORPHTARGETS_TEXTURE_STRIDE "+n.morphTextureStride:"",n.morphTargetsCount>0?"#define MORPHTARGETS_COUNT "+n.morphTargetsCount:"",n.doubleSided?"#define DOUBLE_SIDED":"",n.flipSided?"#define FLIP_SIDED":"",n.shadowMapEnabled?"#define USE_SHADOWMAP":"",n.shadowMapEnabled?"#define "+l:"",n.sizeAttenuation?"#define USE_SIZEATTENUATION":"",n.numLightProbes>0?"#define USE_LIGHT_PROBES":"",n.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",n.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 modelMatrix;","uniform mat4 modelViewMatrix;","uniform mat4 projectionMatrix;","uniform mat4 viewMatrix;","uniform mat3 normalMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;","#ifdef USE_INSTANCING","	attribute mat4 instanceMatrix;","#endif","#ifdef USE_INSTANCING_COLOR","	attribute vec3 instanceColor;","#endif","#ifdef USE_INSTANCING_MORPH","	uniform sampler2D morphTexture;","#endif","attribute vec3 position;","attribute vec3 normal;","attribute vec2 uv;","#ifdef USE_UV1","	attribute vec2 uv1;","#endif","#ifdef USE_UV2","	attribute vec2 uv2;","#endif","#ifdef USE_UV3","	attribute vec2 uv3;","#endif","#ifdef USE_TANGENT","	attribute vec4 tangent;","#endif","#if defined( USE_COLOR_ALPHA )","	attribute vec4 color;","#elif defined( USE_COLOR )","	attribute vec3 color;","#endif","#ifdef USE_SKINNING","	attribute vec4 skinIndex;","	attribute vec4 skinWeight;","#endif",`
`].filter(Is).join(`
`),d=[dh(n),"#define SHADER_TYPE "+n.shaderType,"#define SHADER_NAME "+n.shaderName,g,n.useFog&&n.fog?"#define USE_FOG":"",n.useFog&&n.fogExp2?"#define FOG_EXP2":"",n.alphaToCoverage?"#define ALPHA_TO_COVERAGE":"",n.map?"#define USE_MAP":"",n.matcap?"#define USE_MATCAP":"",n.envMap?"#define USE_ENVMAP":"",n.envMap?"#define "+c:"",n.envMap?"#define "+u:"",n.envMap?"#define "+f:"",h?"#define CUBEUV_TEXEL_WIDTH "+h.texelWidth:"",h?"#define CUBEUV_TEXEL_HEIGHT "+h.texelHeight:"",h?"#define CUBEUV_MAX_MIP "+h.maxMip+".0":"",n.lightMap?"#define USE_LIGHTMAP":"",n.aoMap?"#define USE_AOMAP":"",n.bumpMap?"#define USE_BUMPMAP":"",n.normalMap?"#define USE_NORMALMAP":"",n.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",n.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",n.emissiveMap?"#define USE_EMISSIVEMAP":"",n.anisotropy?"#define USE_ANISOTROPY":"",n.anisotropyMap?"#define USE_ANISOTROPYMAP":"",n.clearcoat?"#define USE_CLEARCOAT":"",n.clearcoatMap?"#define USE_CLEARCOATMAP":"",n.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",n.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",n.dispersion?"#define USE_DISPERSION":"",n.iridescence?"#define USE_IRIDESCENCE":"",n.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",n.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",n.specularMap?"#define USE_SPECULARMAP":"",n.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",n.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",n.roughnessMap?"#define USE_ROUGHNESSMAP":"",n.metalnessMap?"#define USE_METALNESSMAP":"",n.alphaMap?"#define USE_ALPHAMAP":"",n.alphaTest?"#define USE_ALPHATEST":"",n.alphaHash?"#define USE_ALPHAHASH":"",n.sheen?"#define USE_SHEEN":"",n.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",n.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",n.transmission?"#define USE_TRANSMISSION":"",n.transmissionMap?"#define USE_TRANSMISSIONMAP":"",n.thicknessMap?"#define USE_THICKNESSMAP":"",n.vertexTangents&&n.flatShading===!1?"#define USE_TANGENT":"",n.vertexColors||n.instancingColor||n.batchingColor?"#define USE_COLOR":"",n.vertexAlphas?"#define USE_COLOR_ALPHA":"",n.vertexUv1s?"#define USE_UV1":"",n.vertexUv2s?"#define USE_UV2":"",n.vertexUv3s?"#define USE_UV3":"",n.pointsUvs?"#define USE_POINTS_UV":"",n.gradientMap?"#define USE_GRADIENTMAP":"",n.flatShading?"#define FLAT_SHADED":"",n.doubleSided?"#define DOUBLE_SIDED":"",n.flipSided?"#define FLIP_SIDED":"",n.shadowMapEnabled?"#define USE_SHADOWMAP":"",n.shadowMapEnabled?"#define "+l:"",n.premultipliedAlpha?"#define PREMULTIPLIED_ALPHA":"",n.numLightProbes>0?"#define USE_LIGHT_PROBES":"",n.decodeVideoTexture?"#define DECODE_VIDEO_TEXTURE":"",n.decodeVideoTextureEmissive?"#define DECODE_VIDEO_TEXTURE_EMISSIVE":"",n.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",n.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 viewMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;",n.toneMapping!==Fi?"#define TONE_MAPPING":"",n.toneMapping!==Fi?Ze.tonemapping_pars_fragment:"",n.toneMapping!==Fi?fw("toneMapping",n.toneMapping):"",n.dithering?"#define DITHERING":"",n.opaque?"#define OPAQUE":"",Ze.colorspace_pars_fragment,uw("linearToOutputTexel",n.outputColorSpace),dw(),n.useDepthPacking?"#define DEPTH_PACKING "+n.depthPacking:"",`
`].filter(Is).join(`
`)),o=au(o),o=ch(o,n),o=uh(o,n),a=au(a),a=ch(a,n),a=uh(a,n),o=fh(o),a=fh(a),n.isRawShaderMaterial!==!0&&(S=`#version 300 es
`,m=[p,"#define attribute in","#define varying out","#define texture2D texture"].join(`
`)+`
`+m,d=["#define varying in",n.glslVersion===Td?"":"layout(location = 0) out highp vec4 pc_fragColor;",n.glslVersion===Td?"":"#define gl_FragColor pc_fragColor","#define gl_FragDepthEXT gl_FragDepth","#define texture2D texture","#define textureCube texture","#define texture2DProj textureProj","#define texture2DLodEXT textureLod","#define texture2DProjLodEXT textureProjLod","#define textureCubeLodEXT textureLod","#define texture2DGradEXT textureGrad","#define texture2DProjGradEXT textureProjGrad","#define textureCubeGradEXT textureGrad"].join(`
`)+`
`+d);const y=S+m+o,_=S+d+a,O=oh(r,r.VERTEX_SHADER,y),R=oh(r,r.FRAGMENT_SHADER,_);r.attachShader(v,O),r.attachShader(v,R),n.index0AttributeName!==void 0?r.bindAttribLocation(v,0,n.index0AttributeName):n.morphTargets===!0&&r.bindAttribLocation(v,0,"position"),r.linkProgram(v);function L(C){if(t.debug.checkShaderErrors){const J=r.getProgramInfoLog(v).trim(),$=r.getShaderInfoLog(O).trim(),le=r.getShaderInfoLog(R).trim();let ce=!0,Q=!0;if(r.getProgramParameter(v,r.LINK_STATUS)===!1)if(ce=!1,typeof t.debug.onShaderError=="function")t.debug.onShaderError(r,v,O,R);else{const ne=lh(r,O,"vertex"),G=lh(r,R,"fragment");console.error("THREE.WebGLProgram: Shader Error "+r.getError()+" - VALIDATE_STATUS "+r.getProgramParameter(v,r.VALIDATE_STATUS)+`

Material Name: `+C.name+`
Material Type: `+C.type+`

Program Info Log: `+J+`
`+ne+`
`+G)}else J!==""?console.warn("THREE.WebGLProgram: Program Info Log:",J):($===""||le==="")&&(Q=!1);Q&&(C.diagnostics={runnable:ce,programLog:J,vertexShader:{log:$,prefix:m},fragmentShader:{log:le,prefix:d}})}r.deleteShader(O),r.deleteShader(R),I=new fa(r,v),E=mw(r,v)}let I;this.getUniforms=function(){return I===void 0&&L(this),I};let E;this.getAttributes=function(){return E===void 0&&L(this),E};let M=n.rendererExtensionParallelShaderCompile===!1;return this.isReady=function(){return M===!1&&(M=r.getProgramParameter(v,ow)),M},this.destroy=function(){i.releaseStatesOfProgram(this),r.deleteProgram(v),this.program=void 0},this.type=n.shaderType,this.name=n.shaderName,this.id=aw++,this.cacheKey=e,this.usedTimes=1,this.program=v,this.vertexShader=O,this.fragmentShader=R,this}let Aw=0;class Rw{constructor(){this.shaderCache=new Map,this.materialCache=new Map}update(e){const n=e.vertexShader,i=e.fragmentShader,r=this._getShaderStage(n),s=this._getShaderStage(i),o=this._getShaderCacheForMaterial(e);return o.has(r)===!1&&(o.add(r),r.usedTimes++),o.has(s)===!1&&(o.add(s),s.usedTimes++),this}remove(e){const n=this.materialCache.get(e);for(const i of n)i.usedTimes--,i.usedTimes===0&&this.shaderCache.delete(i.code);return this.materialCache.delete(e),this}getVertexShaderID(e){return this._getShaderStage(e.vertexShader).id}getFragmentShaderID(e){return this._getShaderStage(e.fragmentShader).id}dispose(){this.shaderCache.clear(),this.materialCache.clear()}_getShaderCacheForMaterial(e){const n=this.materialCache;let i=n.get(e);return i===void 0&&(i=new Set,n.set(e,i)),i}_getShaderStage(e){const n=this.shaderCache;let i=n.get(e);return i===void 0&&(i=new Cw(e),n.set(e,i)),i}}class Cw{constructor(e){this.id=Aw++,this.code=e,this.usedTimes=0}}function Pw(t,e,n,i,r,s,o){const a=new cg,l=new Rw,c=new Set,u=[],f=r.logarithmicDepthBuffer,h=r.vertexTextures;let p=r.precision;const g={MeshDepthMaterial:"depth",MeshDistanceMaterial:"distanceRGBA",MeshNormalMaterial:"normal",MeshBasicMaterial:"basic",MeshLambertMaterial:"lambert",MeshPhongMaterial:"phong",MeshToonMaterial:"toon",MeshStandardMaterial:"physical",MeshPhysicalMaterial:"physical",MeshMatcapMaterial:"matcap",LineBasicMaterial:"basic",LineDashedMaterial:"dashed",PointsMaterial:"points",ShadowMaterial:"shadow",SpriteMaterial:"sprite"};function v(E){return c.add(E),E===0?"uv":`uv${E}`}function m(E,M,C,J,$){const le=J.fog,ce=$.geometry,Q=E.isMeshStandardMaterial?J.environment:null,ne=(E.isMeshStandardMaterial?n:e).get(E.envMap||Q),G=ne&&ne.mapping===Ga?ne.image.height:null,_e=g[E.type];E.precision!==null&&(p=r.getMaxPrecision(E.precision),p!==E.precision&&console.warn("THREE.WebGLProgram.getParameters:",E.precision,"not supported, using",p,"instead."));const Se=ce.morphAttributes.position||ce.morphAttributes.normal||ce.morphAttributes.color,Le=Se!==void 0?Se.length:0;let Be=0;ce.morphAttributes.position!==void 0&&(Be=1),ce.morphAttributes.normal!==void 0&&(Be=2),ce.morphAttributes.color!==void 0&&(Be=3);let Je,te,pe,we;if(_e){const ct=Fn[_e];Je=ct.vertexShader,te=ct.fragmentShader}else Je=E.vertexShader,te=E.fragmentShader,l.update(E),pe=l.getVertexShaderID(E),we=l.getFragmentShaderID(E);const ye=t.getRenderTarget(),Fe=t.state.buffers.depth.getReversed(),ke=$.isInstancedMesh===!0,Pe=$.isBatchedMesh===!0,w=!!E.map,D=!!E.matcap,V=!!ne,A=!!E.aoMap,ie=!!E.lightMap,K=!!E.bumpMap,ae=!!E.normalMap,j=!!E.displacementMap,oe=!!E.emissiveMap,H=!!E.metalnessMap,b=!!E.roughnessMap,x=E.anisotropy>0,U=E.clearcoat>0,N=E.dispersion>0,W=E.iridescence>0,X=E.sheen>0,me=E.transmission>0,he=x&&!!E.anisotropyMap,xe=U&&!!E.clearcoatMap,ze=U&&!!E.clearcoatNormalMap,de=U&&!!E.clearcoatRoughnessMap,be=W&&!!E.iridescenceMap,He=W&&!!E.iridescenceThicknessMap,De=X&&!!E.sheenColorMap,Ee=X&&!!E.sheenRoughnessMap,et=!!E.specularMap,Xe=!!E.specularColorMap,mt=!!E.specularIntensityMap,B=me&&!!E.transmissionMap,Te=me&&!!E.thicknessMap,re=!!E.gradientMap,ue=!!E.alphaMap,Ce=E.alphaTest>0,Ae=!!E.alphaHash,je=!!E.extensions;let Mt=Fi;E.toneMapped&&(ye===null||ye.isXRRenderTarget===!0)&&(Mt=t.toneMapping);const Gt={shaderID:_e,shaderType:E.type,shaderName:E.name,vertexShader:Je,fragmentShader:te,defines:E.defines,customVertexShaderID:pe,customFragmentShaderID:we,isRawShaderMaterial:E.isRawShaderMaterial===!0,glslVersion:E.glslVersion,precision:p,batching:Pe,batchingColor:Pe&&$._colorsTexture!==null,instancing:ke,instancingColor:ke&&$.instanceColor!==null,instancingMorph:ke&&$.morphTexture!==null,supportsVertexTextures:h,outputColorSpace:ye===null?t.outputColorSpace:ye.isXRRenderTarget===!0?ye.texture.colorSpace:cs,alphaToCoverage:!!E.alphaToCoverage,map:w,matcap:D,envMap:V,envMapMode:V&&ne.mapping,envMapCubeUVHeight:G,aoMap:A,lightMap:ie,bumpMap:K,normalMap:ae,displacementMap:h&&j,emissiveMap:oe,normalMapObjectSpace:ae&&E.normalMapType===NS,normalMapTangentSpace:ae&&E.normalMapType===OS,metalnessMap:H,roughnessMap:b,anisotropy:x,anisotropyMap:he,clearcoat:U,clearcoatMap:xe,clearcoatNormalMap:ze,clearcoatRoughnessMap:de,dispersion:N,iridescence:W,iridescenceMap:be,iridescenceThicknessMap:He,sheen:X,sheenColorMap:De,sheenRoughnessMap:Ee,specularMap:et,specularColorMap:Xe,specularIntensityMap:mt,transmission:me,transmissionMap:B,thicknessMap:Te,gradientMap:re,opaque:E.transparent===!1&&E.blending===$r&&E.alphaToCoverage===!1,alphaMap:ue,alphaTest:Ce,alphaHash:Ae,combine:E.combine,mapUv:w&&v(E.map.channel),aoMapUv:A&&v(E.aoMap.channel),lightMapUv:ie&&v(E.lightMap.channel),bumpMapUv:K&&v(E.bumpMap.channel),normalMapUv:ae&&v(E.normalMap.channel),displacementMapUv:j&&v(E.displacementMap.channel),emissiveMapUv:oe&&v(E.emissiveMap.channel),metalnessMapUv:H&&v(E.metalnessMap.channel),roughnessMapUv:b&&v(E.roughnessMap.channel),anisotropyMapUv:he&&v(E.anisotropyMap.channel),clearcoatMapUv:xe&&v(E.clearcoatMap.channel),clearcoatNormalMapUv:ze&&v(E.clearcoatNormalMap.channel),clearcoatRoughnessMapUv:de&&v(E.clearcoatRoughnessMap.channel),iridescenceMapUv:be&&v(E.iridescenceMap.channel),iridescenceThicknessMapUv:He&&v(E.iridescenceThicknessMap.channel),sheenColorMapUv:De&&v(E.sheenColorMap.channel),sheenRoughnessMapUv:Ee&&v(E.sheenRoughnessMap.channel),specularMapUv:et&&v(E.specularMap.channel),specularColorMapUv:Xe&&v(E.specularColorMap.channel),specularIntensityMapUv:mt&&v(E.specularIntensityMap.channel),transmissionMapUv:B&&v(E.transmissionMap.channel),thicknessMapUv:Te&&v(E.thicknessMap.channel),alphaMapUv:ue&&v(E.alphaMap.channel),vertexTangents:!!ce.attributes.tangent&&(ae||x),vertexColors:E.vertexColors,vertexAlphas:E.vertexColors===!0&&!!ce.attributes.color&&ce.attributes.color.itemSize===4,pointsUvs:$.isPoints===!0&&!!ce.attributes.uv&&(w||ue),fog:!!le,useFog:E.fog===!0,fogExp2:!!le&&le.isFogExp2,flatShading:E.flatShading===!0,sizeAttenuation:E.sizeAttenuation===!0,logarithmicDepthBuffer:f,reverseDepthBuffer:Fe,skinning:$.isSkinnedMesh===!0,morphTargets:ce.morphAttributes.position!==void 0,morphNormals:ce.morphAttributes.normal!==void 0,morphColors:ce.morphAttributes.color!==void 0,morphTargetsCount:Le,morphTextureStride:Be,numDirLights:M.directional.length,numPointLights:M.point.length,numSpotLights:M.spot.length,numSpotLightMaps:M.spotLightMap.length,numRectAreaLights:M.rectArea.length,numHemiLights:M.hemi.length,numDirLightShadows:M.directionalShadowMap.length,numPointLightShadows:M.pointShadowMap.length,numSpotLightShadows:M.spotShadowMap.length,numSpotLightShadowsWithMaps:M.numSpotLightShadowsWithMaps,numLightProbes:M.numLightProbes,numClippingPlanes:o.numPlanes,numClipIntersection:o.numIntersection,dithering:E.dithering,shadowMapEnabled:t.shadowMap.enabled&&C.length>0,shadowMapType:t.shadowMap.type,toneMapping:Mt,decodeVideoTexture:w&&E.map.isVideoTexture===!0&&nt.getTransfer(E.map.colorSpace)===ut,decodeVideoTextureEmissive:oe&&E.emissiveMap.isVideoTexture===!0&&nt.getTransfer(E.emissiveMap.colorSpace)===ut,premultipliedAlpha:E.premultipliedAlpha,doubleSided:E.side===ai,flipSided:E.side===tn,useDepthPacking:E.depthPacking>=0,depthPacking:E.depthPacking||0,index0AttributeName:E.index0AttributeName,extensionClipCullDistance:je&&E.extensions.clipCullDistance===!0&&i.has("WEBGL_clip_cull_distance"),extensionMultiDraw:(je&&E.extensions.multiDraw===!0||Pe)&&i.has("WEBGL_multi_draw"),rendererExtensionParallelShaderCompile:i.has("KHR_parallel_shader_compile"),customProgramCacheKey:E.customProgramCacheKey()};return Gt.vertexUv1s=c.has(1),Gt.vertexUv2s=c.has(2),Gt.vertexUv3s=c.has(3),c.clear(),Gt}function d(E){const M=[];if(E.shaderID?M.push(E.shaderID):(M.push(E.customVertexShaderID),M.push(E.customFragmentShaderID)),E.defines!==void 0)for(const C in E.defines)M.push(C),M.push(E.defines[C]);return E.isRawShaderMaterial===!1&&(S(M,E),y(M,E),M.push(t.outputColorSpace)),M.push(E.customProgramCacheKey),M.join()}function S(E,M){E.push(M.precision),E.push(M.outputColorSpace),E.push(M.envMapMode),E.push(M.envMapCubeUVHeight),E.push(M.mapUv),E.push(M.alphaMapUv),E.push(M.lightMapUv),E.push(M.aoMapUv),E.push(M.bumpMapUv),E.push(M.normalMapUv),E.push(M.displacementMapUv),E.push(M.emissiveMapUv),E.push(M.metalnessMapUv),E.push(M.roughnessMapUv),E.push(M.anisotropyMapUv),E.push(M.clearcoatMapUv),E.push(M.clearcoatNormalMapUv),E.push(M.clearcoatRoughnessMapUv),E.push(M.iridescenceMapUv),E.push(M.iridescenceThicknessMapUv),E.push(M.sheenColorMapUv),E.push(M.sheenRoughnessMapUv),E.push(M.specularMapUv),E.push(M.specularColorMapUv),E.push(M.specularIntensityMapUv),E.push(M.transmissionMapUv),E.push(M.thicknessMapUv),E.push(M.combine),E.push(M.fogExp2),E.push(M.sizeAttenuation),E.push(M.morphTargetsCount),E.push(M.morphAttributeCount),E.push(M.numDirLights),E.push(M.numPointLights),E.push(M.numSpotLights),E.push(M.numSpotLightMaps),E.push(M.numHemiLights),E.push(M.numRectAreaLights),E.push(M.numDirLightShadows),E.push(M.numPointLightShadows),E.push(M.numSpotLightShadows),E.push(M.numSpotLightShadowsWithMaps),E.push(M.numLightProbes),E.push(M.shadowMapType),E.push(M.toneMapping),E.push(M.numClippingPlanes),E.push(M.numClipIntersection),E.push(M.depthPacking)}function y(E,M){a.disableAll(),M.supportsVertexTextures&&a.enable(0),M.instancing&&a.enable(1),M.instancingColor&&a.enable(2),M.instancingMorph&&a.enable(3),M.matcap&&a.enable(4),M.envMap&&a.enable(5),M.normalMapObjectSpace&&a.enable(6),M.normalMapTangentSpace&&a.enable(7),M.clearcoat&&a.enable(8),M.iridescence&&a.enable(9),M.alphaTest&&a.enable(10),M.vertexColors&&a.enable(11),M.vertexAlphas&&a.enable(12),M.vertexUv1s&&a.enable(13),M.vertexUv2s&&a.enable(14),M.vertexUv3s&&a.enable(15),M.vertexTangents&&a.enable(16),M.anisotropy&&a.enable(17),M.alphaHash&&a.enable(18),M.batching&&a.enable(19),M.dispersion&&a.enable(20),M.batchingColor&&a.enable(21),E.push(a.mask),a.disableAll(),M.fog&&a.enable(0),M.useFog&&a.enable(1),M.flatShading&&a.enable(2),M.logarithmicDepthBuffer&&a.enable(3),M.reverseDepthBuffer&&a.enable(4),M.skinning&&a.enable(5),M.morphTargets&&a.enable(6),M.morphNormals&&a.enable(7),M.morphColors&&a.enable(8),M.premultipliedAlpha&&a.enable(9),M.shadowMapEnabled&&a.enable(10),M.doubleSided&&a.enable(11),M.flipSided&&a.enable(12),M.useDepthPacking&&a.enable(13),M.dithering&&a.enable(14),M.transmission&&a.enable(15),M.sheen&&a.enable(16),M.opaque&&a.enable(17),M.pointsUvs&&a.enable(18),M.decodeVideoTexture&&a.enable(19),M.decodeVideoTextureEmissive&&a.enable(20),M.alphaToCoverage&&a.enable(21),E.push(a.mask)}function _(E){const M=g[E.type];let C;if(M){const J=Fn[M];C=dM.clone(J.uniforms)}else C=E.uniforms;return C}function O(E,M){let C;for(let J=0,$=u.length;J<$;J++){const le=u[J];if(le.cacheKey===M){C=le,++C.usedTimes;break}}return C===void 0&&(C=new ww(t,M,E,s),u.push(C)),C}function R(E){if(--E.usedTimes===0){const M=u.indexOf(E);u[M]=u[u.length-1],u.pop(),E.destroy()}}function L(E){l.remove(E)}function I(){l.dispose()}return{getParameters:m,getProgramCacheKey:d,getUniforms:_,acquireProgram:O,releaseProgram:R,releaseShaderCache:L,programs:u,dispose:I}}function Lw(){let t=new WeakMap;function e(o){return t.has(o)}function n(o){let a=t.get(o);return a===void 0&&(a={},t.set(o,a)),a}function i(o){t.delete(o)}function r(o,a,l){t.get(o)[a]=l}function s(){t=new WeakMap}return{has:e,get:n,remove:i,update:r,dispose:s}}function Dw(t,e){return t.groupOrder!==e.groupOrder?t.groupOrder-e.groupOrder:t.renderOrder!==e.renderOrder?t.renderOrder-e.renderOrder:t.material.id!==e.material.id?t.material.id-e.material.id:t.z!==e.z?t.z-e.z:t.id-e.id}function hh(t,e){return t.groupOrder!==e.groupOrder?t.groupOrder-e.groupOrder:t.renderOrder!==e.renderOrder?t.renderOrder-e.renderOrder:t.z!==e.z?e.z-t.z:t.id-e.id}function ph(){const t=[];let e=0;const n=[],i=[],r=[];function s(){e=0,n.length=0,i.length=0,r.length=0}function o(f,h,p,g,v,m){let d=t[e];return d===void 0?(d={id:f.id,object:f,geometry:h,material:p,groupOrder:g,renderOrder:f.renderOrder,z:v,group:m},t[e]=d):(d.id=f.id,d.object=f,d.geometry=h,d.material=p,d.groupOrder=g,d.renderOrder=f.renderOrder,d.z=v,d.group=m),e++,d}function a(f,h,p,g,v,m){const d=o(f,h,p,g,v,m);p.transmission>0?i.push(d):p.transparent===!0?r.push(d):n.push(d)}function l(f,h,p,g,v,m){const d=o(f,h,p,g,v,m);p.transmission>0?i.unshift(d):p.transparent===!0?r.unshift(d):n.unshift(d)}function c(f,h){n.length>1&&n.sort(f||Dw),i.length>1&&i.sort(h||hh),r.length>1&&r.sort(h||hh)}function u(){for(let f=e,h=t.length;f<h;f++){const p=t[f];if(p.id===null)break;p.id=null,p.object=null,p.geometry=null,p.material=null,p.group=null}}return{opaque:n,transmissive:i,transparent:r,init:s,push:a,unshift:l,finish:u,sort:c}}function Iw(){let t=new WeakMap;function e(i,r){const s=t.get(i);let o;return s===void 0?(o=new ph,t.set(i,[o])):r>=s.length?(o=new ph,s.push(o)):o=s[r],o}function n(){t=new WeakMap}return{get:e,dispose:n}}function Uw(){const t={};return{get:function(e){if(t[e.id]!==void 0)return t[e.id];let n;switch(e.type){case"DirectionalLight":n={direction:new q,color:new ft};break;case"SpotLight":n={position:new q,direction:new q,color:new ft,distance:0,coneCos:0,penumbraCos:0,decay:0};break;case"PointLight":n={position:new q,color:new ft,distance:0,decay:0};break;case"HemisphereLight":n={direction:new q,skyColor:new ft,groundColor:new ft};break;case"RectAreaLight":n={color:new ft,position:new q,halfWidth:new q,halfHeight:new q};break}return t[e.id]=n,n}}}function Ow(){const t={};return{get:function(e){if(t[e.id]!==void 0)return t[e.id];let n;switch(e.type){case"DirectionalLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new pt};break;case"SpotLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new pt};break;case"PointLight":n={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new pt,shadowCameraNear:1,shadowCameraFar:1e3};break}return t[e.id]=n,n}}}let Nw=0;function Fw(t,e){return(e.castShadow?2:0)-(t.castShadow?2:0)+(e.map?1:0)-(t.map?1:0)}function Bw(t){const e=new Uw,n=Ow(),i={version:0,hash:{directionalLength:-1,pointLength:-1,spotLength:-1,rectAreaLength:-1,hemiLength:-1,numDirectionalShadows:-1,numPointShadows:-1,numSpotShadows:-1,numSpotMaps:-1,numLightProbes:-1},ambient:[0,0,0],probe:[],directional:[],directionalShadow:[],directionalShadowMap:[],directionalShadowMatrix:[],spot:[],spotLightMap:[],spotShadow:[],spotShadowMap:[],spotLightMatrix:[],rectArea:[],rectAreaLTC1:null,rectAreaLTC2:null,point:[],pointShadow:[],pointShadowMap:[],pointShadowMatrix:[],hemi:[],numSpotLightShadowsWithMaps:0,numLightProbes:0};for(let c=0;c<9;c++)i.probe.push(new q);const r=new q,s=new Pt,o=new Pt;function a(c){let u=0,f=0,h=0;for(let E=0;E<9;E++)i.probe[E].set(0,0,0);let p=0,g=0,v=0,m=0,d=0,S=0,y=0,_=0,O=0,R=0,L=0;c.sort(Fw);for(let E=0,M=c.length;E<M;E++){const C=c[E],J=C.color,$=C.intensity,le=C.distance,ce=C.shadow&&C.shadow.map?C.shadow.map.texture:null;if(C.isAmbientLight)u+=J.r*$,f+=J.g*$,h+=J.b*$;else if(C.isLightProbe){for(let Q=0;Q<9;Q++)i.probe[Q].addScaledVector(C.sh.coefficients[Q],$);L++}else if(C.isDirectionalLight){const Q=e.get(C);if(Q.color.copy(C.color).multiplyScalar(C.intensity),C.castShadow){const ne=C.shadow,G=n.get(C);G.shadowIntensity=ne.intensity,G.shadowBias=ne.bias,G.shadowNormalBias=ne.normalBias,G.shadowRadius=ne.radius,G.shadowMapSize=ne.mapSize,i.directionalShadow[p]=G,i.directionalShadowMap[p]=ce,i.directionalShadowMatrix[p]=C.shadow.matrix,S++}i.directional[p]=Q,p++}else if(C.isSpotLight){const Q=e.get(C);Q.position.setFromMatrixPosition(C.matrixWorld),Q.color.copy(J).multiplyScalar($),Q.distance=le,Q.coneCos=Math.cos(C.angle),Q.penumbraCos=Math.cos(C.angle*(1-C.penumbra)),Q.decay=C.decay,i.spot[v]=Q;const ne=C.shadow;if(C.map&&(i.spotLightMap[O]=C.map,O++,ne.updateMatrices(C),C.castShadow&&R++),i.spotLightMatrix[v]=ne.matrix,C.castShadow){const G=n.get(C);G.shadowIntensity=ne.intensity,G.shadowBias=ne.bias,G.shadowNormalBias=ne.normalBias,G.shadowRadius=ne.radius,G.shadowMapSize=ne.mapSize,i.spotShadow[v]=G,i.spotShadowMap[v]=ce,_++}v++}else if(C.isRectAreaLight){const Q=e.get(C);Q.color.copy(J).multiplyScalar($),Q.halfWidth.set(C.width*.5,0,0),Q.halfHeight.set(0,C.height*.5,0),i.rectArea[m]=Q,m++}else if(C.isPointLight){const Q=e.get(C);if(Q.color.copy(C.color).multiplyScalar(C.intensity),Q.distance=C.distance,Q.decay=C.decay,C.castShadow){const ne=C.shadow,G=n.get(C);G.shadowIntensity=ne.intensity,G.shadowBias=ne.bias,G.shadowNormalBias=ne.normalBias,G.shadowRadius=ne.radius,G.shadowMapSize=ne.mapSize,G.shadowCameraNear=ne.camera.near,G.shadowCameraFar=ne.camera.far,i.pointShadow[g]=G,i.pointShadowMap[g]=ce,i.pointShadowMatrix[g]=C.shadow.matrix,y++}i.point[g]=Q,g++}else if(C.isHemisphereLight){const Q=e.get(C);Q.skyColor.copy(C.color).multiplyScalar($),Q.groundColor.copy(C.groundColor).multiplyScalar($),i.hemi[d]=Q,d++}}m>0&&(t.has("OES_texture_float_linear")===!0?(i.rectAreaLTC1=Me.LTC_FLOAT_1,i.rectAreaLTC2=Me.LTC_FLOAT_2):(i.rectAreaLTC1=Me.LTC_HALF_1,i.rectAreaLTC2=Me.LTC_HALF_2)),i.ambient[0]=u,i.ambient[1]=f,i.ambient[2]=h;const I=i.hash;(I.directionalLength!==p||I.pointLength!==g||I.spotLength!==v||I.rectAreaLength!==m||I.hemiLength!==d||I.numDirectionalShadows!==S||I.numPointShadows!==y||I.numSpotShadows!==_||I.numSpotMaps!==O||I.numLightProbes!==L)&&(i.directional.length=p,i.spot.length=v,i.rectArea.length=m,i.point.length=g,i.hemi.length=d,i.directionalShadow.length=S,i.directionalShadowMap.length=S,i.pointShadow.length=y,i.pointShadowMap.length=y,i.spotShadow.length=_,i.spotShadowMap.length=_,i.directionalShadowMatrix.length=S,i.pointShadowMatrix.length=y,i.spotLightMatrix.length=_+O-R,i.spotLightMap.length=O,i.numSpotLightShadowsWithMaps=R,i.numLightProbes=L,I.directionalLength=p,I.pointLength=g,I.spotLength=v,I.rectAreaLength=m,I.hemiLength=d,I.numDirectionalShadows=S,I.numPointShadows=y,I.numSpotShadows=_,I.numSpotMaps=O,I.numLightProbes=L,i.version=Nw++)}function l(c,u){let f=0,h=0,p=0,g=0,v=0;const m=u.matrixWorldInverse;for(let d=0,S=c.length;d<S;d++){const y=c[d];if(y.isDirectionalLight){const _=i.directional[f];_.direction.setFromMatrixPosition(y.matrixWorld),r.setFromMatrixPosition(y.target.matrixWorld),_.direction.sub(r),_.direction.transformDirection(m),f++}else if(y.isSpotLight){const _=i.spot[p];_.position.setFromMatrixPosition(y.matrixWorld),_.position.applyMatrix4(m),_.direction.setFromMatrixPosition(y.matrixWorld),r.setFromMatrixPosition(y.target.matrixWorld),_.direction.sub(r),_.direction.transformDirection(m),p++}else if(y.isRectAreaLight){const _=i.rectArea[g];_.position.setFromMatrixPosition(y.matrixWorld),_.position.applyMatrix4(m),o.identity(),s.copy(y.matrixWorld),s.premultiply(m),o.extractRotation(s),_.halfWidth.set(y.width*.5,0,0),_.halfHeight.set(0,y.height*.5,0),_.halfWidth.applyMatrix4(o),_.halfHeight.applyMatrix4(o),g++}else if(y.isPointLight){const _=i.point[h];_.position.setFromMatrixPosition(y.matrixWorld),_.position.applyMatrix4(m),h++}else if(y.isHemisphereLight){const _=i.hemi[v];_.direction.setFromMatrixPosition(y.matrixWorld),_.direction.transformDirection(m),v++}}}return{setup:a,setupView:l,state:i}}function mh(t){const e=new Bw(t),n=[],i=[];function r(u){c.camera=u,n.length=0,i.length=0}function s(u){n.push(u)}function o(u){i.push(u)}function a(){e.setup(n)}function l(u){e.setupView(n,u)}const c={lightsArray:n,shadowsArray:i,camera:null,lights:e,transmissionRenderTarget:{}};return{init:r,state:c,setupLights:a,setupLightsView:l,pushLight:s,pushShadow:o}}function kw(t){let e=new WeakMap;function n(r,s=0){const o=e.get(r);let a;return o===void 0?(a=new mh(t),e.set(r,[a])):s>=o.length?(a=new mh(t),o.push(a)):a=o[s],a}function i(){e=new WeakMap}return{get:n,dispose:i}}class zw extends $a{static get type(){return"MeshDepthMaterial"}constructor(e){super(),this.isMeshDepthMaterial=!0,this.depthPacking=IS,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.setValues(e)}copy(e){return super.copy(e),this.depthPacking=e.depthPacking,this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this.wireframe=e.wireframe,this.wireframeLinewidth=e.wireframeLinewidth,this}}class Hw extends $a{static get type(){return"MeshDistanceMaterial"}constructor(e){super(),this.isMeshDistanceMaterial=!0,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.setValues(e)}copy(e){return super.copy(e),this.map=e.map,this.alphaMap=e.alphaMap,this.displacementMap=e.displacementMap,this.displacementScale=e.displacementScale,this.displacementBias=e.displacementBias,this}}const Vw=`void main() {
	gl_Position = vec4( position, 1.0 );
}`,Gw=`uniform sampler2D shadow_pass;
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
}`;function Ww(t,e,n){let i=new gg;const r=new pt,s=new pt,o=new bt,a=new zw({depthPacking:US}),l=new Hw,c={},u=n.maxTextureSize,f={[Hi]:tn,[tn]:Hi,[ai]:ai},h=new Vi({defines:{VSM_SAMPLES:8},uniforms:{shadow_pass:{value:null},resolution:{value:new pt},radius:{value:4}},vertexShader:Vw,fragmentShader:Gw}),p=h.clone();p.defines.HORIZONTAL_PASS=1;const g=new $i;g.setAttribute("position",new Vn(new Float32Array([-1,-1,.5,3,-1,.5,-1,3,.5]),3));const v=new zn(g,h),m=this;this.enabled=!1,this.autoUpdate=!0,this.needsUpdate=!1,this.type=Xm;let d=this.type;this.render=function(R,L,I){if(m.enabled===!1||m.autoUpdate===!1&&m.needsUpdate===!1||R.length===0)return;const E=t.getRenderTarget(),M=t.getActiveCubeFace(),C=t.getActiveMipmapLevel(),J=t.state;J.setBlending(Ni),J.buffers.color.setClear(1,1,1,1),J.buffers.depth.setTest(!0),J.setScissorTest(!1);const $=d!==ni&&this.type===ni,le=d===ni&&this.type!==ni;for(let ce=0,Q=R.length;ce<Q;ce++){const ne=R[ce],G=ne.shadow;if(G===void 0){console.warn("THREE.WebGLShadowMap:",ne,"has no shadow.");continue}if(G.autoUpdate===!1&&G.needsUpdate===!1)continue;r.copy(G.mapSize);const _e=G.getFrameExtents();if(r.multiply(_e),s.copy(G.mapSize),(r.x>u||r.y>u)&&(r.x>u&&(s.x=Math.floor(u/_e.x),r.x=s.x*_e.x,G.mapSize.x=s.x),r.y>u&&(s.y=Math.floor(u/_e.y),r.y=s.y*_e.y,G.mapSize.y=s.y)),G.map===null||$===!0||le===!0){const Le=this.type!==ni?{minFilter:Rn,magFilter:Rn}:{};G.map!==null&&G.map.dispose(),G.map=new yr(r.x,r.y,Le),G.map.texture.name=ne.name+".shadowMap",G.camera.updateProjectionMatrix()}t.setRenderTarget(G.map),t.clear();const Se=G.getViewportCount();for(let Le=0;Le<Se;Le++){const Be=G.getViewport(Le);o.set(s.x*Be.x,s.y*Be.y,s.x*Be.z,s.y*Be.w),J.viewport(o),G.updateMatrices(ne,Le),i=G.getFrustum(),_(L,I,G.camera,ne,this.type)}G.isPointLightShadow!==!0&&this.type===ni&&S(G,I),G.needsUpdate=!1}d=this.type,m.needsUpdate=!1,t.setRenderTarget(E,M,C)};function S(R,L){const I=e.update(v);h.defines.VSM_SAMPLES!==R.blurSamples&&(h.defines.VSM_SAMPLES=R.blurSamples,p.defines.VSM_SAMPLES=R.blurSamples,h.needsUpdate=!0,p.needsUpdate=!0),R.mapPass===null&&(R.mapPass=new yr(r.x,r.y)),h.uniforms.shadow_pass.value=R.map.texture,h.uniforms.resolution.value=R.mapSize,h.uniforms.radius.value=R.radius,t.setRenderTarget(R.mapPass),t.clear(),t.renderBufferDirect(L,null,I,h,v,null),p.uniforms.shadow_pass.value=R.mapPass.texture,p.uniforms.resolution.value=R.mapSize,p.uniforms.radius.value=R.radius,t.setRenderTarget(R.map),t.clear(),t.renderBufferDirect(L,null,I,p,v,null)}function y(R,L,I,E){let M=null;const C=I.isPointLight===!0?R.customDistanceMaterial:R.customDepthMaterial;if(C!==void 0)M=C;else if(M=I.isPointLight===!0?l:a,t.localClippingEnabled&&L.clipShadows===!0&&Array.isArray(L.clippingPlanes)&&L.clippingPlanes.length!==0||L.displacementMap&&L.displacementScale!==0||L.alphaMap&&L.alphaTest>0||L.map&&L.alphaTest>0){const J=M.uuid,$=L.uuid;let le=c[J];le===void 0&&(le={},c[J]=le);let ce=le[$];ce===void 0&&(ce=M.clone(),le[$]=ce,L.addEventListener("dispose",O)),M=ce}if(M.visible=L.visible,M.wireframe=L.wireframe,E===ni?M.side=L.shadowSide!==null?L.shadowSide:L.side:M.side=L.shadowSide!==null?L.shadowSide:f[L.side],M.alphaMap=L.alphaMap,M.alphaTest=L.alphaTest,M.map=L.map,M.clipShadows=L.clipShadows,M.clippingPlanes=L.clippingPlanes,M.clipIntersection=L.clipIntersection,M.displacementMap=L.displacementMap,M.displacementScale=L.displacementScale,M.displacementBias=L.displacementBias,M.wireframeLinewidth=L.wireframeLinewidth,M.linewidth=L.linewidth,I.isPointLight===!0&&M.isMeshDistanceMaterial===!0){const J=t.properties.get(M);J.light=I}return M}function _(R,L,I,E,M){if(R.visible===!1)return;if(R.layers.test(L.layers)&&(R.isMesh||R.isLine||R.isPoints)&&(R.castShadow||R.receiveShadow&&M===ni)&&(!R.frustumCulled||i.intersectsObject(R))){R.modelViewMatrix.multiplyMatrices(I.matrixWorldInverse,R.matrixWorld);const $=e.update(R),le=R.material;if(Array.isArray(le)){const ce=$.groups;for(let Q=0,ne=ce.length;Q<ne;Q++){const G=ce[Q],_e=le[G.materialIndex];if(_e&&_e.visible){const Se=y(R,_e,E,M);R.onBeforeShadow(t,R,L,I,$,Se,G),t.renderBufferDirect(I,null,$,Se,R,G),R.onAfterShadow(t,R,L,I,$,Se,G)}}}else if(le.visible){const ce=y(R,le,E,M);R.onBeforeShadow(t,R,L,I,$,ce,null),t.renderBufferDirect(I,null,$,ce,R,null),R.onAfterShadow(t,R,L,I,$,ce,null)}}const J=R.children;for(let $=0,le=J.length;$<le;$++)_(J[$],L,I,E,M)}function O(R){R.target.removeEventListener("dispose",O);for(const I in c){const E=c[I],M=R.target.uuid;M in E&&(E[M].dispose(),delete E[M])}}}const $w={[Ec]:bc,[Tc]:Rc,[wc]:Cc,[Zr]:Ac,[bc]:Ec,[Rc]:Tc,[Cc]:wc,[Ac]:Zr};function Xw(t,e){function n(){let B=!1;const Te=new bt;let re=null;const ue=new bt(0,0,0,0);return{setMask:function(Ce){re!==Ce&&!B&&(t.colorMask(Ce,Ce,Ce,Ce),re=Ce)},setLocked:function(Ce){B=Ce},setClear:function(Ce,Ae,je,Mt,Gt){Gt===!0&&(Ce*=Mt,Ae*=Mt,je*=Mt),Te.set(Ce,Ae,je,Mt),ue.equals(Te)===!1&&(t.clearColor(Ce,Ae,je,Mt),ue.copy(Te))},reset:function(){B=!1,re=null,ue.set(-1,0,0,0)}}}function i(){let B=!1,Te=!1,re=null,ue=null,Ce=null;return{setReversed:function(Ae){if(Te!==Ae){const je=e.get("EXT_clip_control");Te?je.clipControlEXT(je.LOWER_LEFT_EXT,je.ZERO_TO_ONE_EXT):je.clipControlEXT(je.LOWER_LEFT_EXT,je.NEGATIVE_ONE_TO_ONE_EXT);const Mt=Ce;Ce=null,this.setClear(Mt)}Te=Ae},getReversed:function(){return Te},setTest:function(Ae){Ae?ye(t.DEPTH_TEST):Fe(t.DEPTH_TEST)},setMask:function(Ae){re!==Ae&&!B&&(t.depthMask(Ae),re=Ae)},setFunc:function(Ae){if(Te&&(Ae=$w[Ae]),ue!==Ae){switch(Ae){case Ec:t.depthFunc(t.NEVER);break;case bc:t.depthFunc(t.ALWAYS);break;case Tc:t.depthFunc(t.LESS);break;case Zr:t.depthFunc(t.LEQUAL);break;case wc:t.depthFunc(t.EQUAL);break;case Ac:t.depthFunc(t.GEQUAL);break;case Rc:t.depthFunc(t.GREATER);break;case Cc:t.depthFunc(t.NOTEQUAL);break;default:t.depthFunc(t.LEQUAL)}ue=Ae}},setLocked:function(Ae){B=Ae},setClear:function(Ae){Ce!==Ae&&(Te&&(Ae=1-Ae),t.clearDepth(Ae),Ce=Ae)},reset:function(){B=!1,re=null,ue=null,Ce=null,Te=!1}}}function r(){let B=!1,Te=null,re=null,ue=null,Ce=null,Ae=null,je=null,Mt=null,Gt=null;return{setTest:function(ct){B||(ct?ye(t.STENCIL_TEST):Fe(t.STENCIL_TEST))},setMask:function(ct){Te!==ct&&!B&&(t.stencilMask(ct),Te=ct)},setFunc:function(ct,vn,jn){(re!==ct||ue!==vn||Ce!==jn)&&(t.stencilFunc(ct,vn,jn),re=ct,ue=vn,Ce=jn)},setOp:function(ct,vn,jn){(Ae!==ct||je!==vn||Mt!==jn)&&(t.stencilOp(ct,vn,jn),Ae=ct,je=vn,Mt=jn)},setLocked:function(ct){B=ct},setClear:function(ct){Gt!==ct&&(t.clearStencil(ct),Gt=ct)},reset:function(){B=!1,Te=null,re=null,ue=null,Ce=null,Ae=null,je=null,Mt=null,Gt=null}}}const s=new n,o=new i,a=new r,l=new WeakMap,c=new WeakMap;let u={},f={},h=new WeakMap,p=[],g=null,v=!1,m=null,d=null,S=null,y=null,_=null,O=null,R=null,L=new ft(0,0,0),I=0,E=!1,M=null,C=null,J=null,$=null,le=null;const ce=t.getParameter(t.MAX_COMBINED_TEXTURE_IMAGE_UNITS);let Q=!1,ne=0;const G=t.getParameter(t.VERSION);G.indexOf("WebGL")!==-1?(ne=parseFloat(/^WebGL (\d)/.exec(G)[1]),Q=ne>=1):G.indexOf("OpenGL ES")!==-1&&(ne=parseFloat(/^OpenGL ES (\d)/.exec(G)[1]),Q=ne>=2);let _e=null,Se={};const Le=t.getParameter(t.SCISSOR_BOX),Be=t.getParameter(t.VIEWPORT),Je=new bt().fromArray(Le),te=new bt().fromArray(Be);function pe(B,Te,re,ue){const Ce=new Uint8Array(4),Ae=t.createTexture();t.bindTexture(B,Ae),t.texParameteri(B,t.TEXTURE_MIN_FILTER,t.NEAREST),t.texParameteri(B,t.TEXTURE_MAG_FILTER,t.NEAREST);for(let je=0;je<re;je++)B===t.TEXTURE_3D||B===t.TEXTURE_2D_ARRAY?t.texImage3D(Te,0,t.RGBA,1,1,ue,0,t.RGBA,t.UNSIGNED_BYTE,Ce):t.texImage2D(Te+je,0,t.RGBA,1,1,0,t.RGBA,t.UNSIGNED_BYTE,Ce);return Ae}const we={};we[t.TEXTURE_2D]=pe(t.TEXTURE_2D,t.TEXTURE_2D,1),we[t.TEXTURE_CUBE_MAP]=pe(t.TEXTURE_CUBE_MAP,t.TEXTURE_CUBE_MAP_POSITIVE_X,6),we[t.TEXTURE_2D_ARRAY]=pe(t.TEXTURE_2D_ARRAY,t.TEXTURE_2D_ARRAY,1,1),we[t.TEXTURE_3D]=pe(t.TEXTURE_3D,t.TEXTURE_3D,1,1),s.setClear(0,0,0,1),o.setClear(1),a.setClear(0),ye(t.DEPTH_TEST),o.setFunc(Zr),K(!1),ae(xd),ye(t.CULL_FACE),A(Ni);function ye(B){u[B]!==!0&&(t.enable(B),u[B]=!0)}function Fe(B){u[B]!==!1&&(t.disable(B),u[B]=!1)}function ke(B,Te){return f[B]!==Te?(t.bindFramebuffer(B,Te),f[B]=Te,B===t.DRAW_FRAMEBUFFER&&(f[t.FRAMEBUFFER]=Te),B===t.FRAMEBUFFER&&(f[t.DRAW_FRAMEBUFFER]=Te),!0):!1}function Pe(B,Te){let re=p,ue=!1;if(B){re=h.get(Te),re===void 0&&(re=[],h.set(Te,re));const Ce=B.textures;if(re.length!==Ce.length||re[0]!==t.COLOR_ATTACHMENT0){for(let Ae=0,je=Ce.length;Ae<je;Ae++)re[Ae]=t.COLOR_ATTACHMENT0+Ae;re.length=Ce.length,ue=!0}}else re[0]!==t.BACK&&(re[0]=t.BACK,ue=!0);ue&&t.drawBuffers(re)}function w(B){return g!==B?(t.useProgram(B),g=B,!0):!1}const D={[sr]:t.FUNC_ADD,[oS]:t.FUNC_SUBTRACT,[aS]:t.FUNC_REVERSE_SUBTRACT};D[lS]=t.MIN,D[cS]=t.MAX;const V={[uS]:t.ZERO,[fS]:t.ONE,[dS]:t.SRC_COLOR,[Sc]:t.SRC_ALPHA,[vS]:t.SRC_ALPHA_SATURATE,[gS]:t.DST_COLOR,[pS]:t.DST_ALPHA,[hS]:t.ONE_MINUS_SRC_COLOR,[Mc]:t.ONE_MINUS_SRC_ALPHA,[_S]:t.ONE_MINUS_DST_COLOR,[mS]:t.ONE_MINUS_DST_ALPHA,[xS]:t.CONSTANT_COLOR,[yS]:t.ONE_MINUS_CONSTANT_COLOR,[SS]:t.CONSTANT_ALPHA,[MS]:t.ONE_MINUS_CONSTANT_ALPHA};function A(B,Te,re,ue,Ce,Ae,je,Mt,Gt,ct){if(B===Ni){v===!0&&(Fe(t.BLEND),v=!1);return}if(v===!1&&(ye(t.BLEND),v=!0),B!==sS){if(B!==m||ct!==E){if((d!==sr||_!==sr)&&(t.blendEquation(t.FUNC_ADD),d=sr,_=sr),ct)switch(B){case $r:t.blendFuncSeparate(t.ONE,t.ONE_MINUS_SRC_ALPHA,t.ONE,t.ONE_MINUS_SRC_ALPHA);break;case yd:t.blendFunc(t.ONE,t.ONE);break;case Sd:t.blendFuncSeparate(t.ZERO,t.ONE_MINUS_SRC_COLOR,t.ZERO,t.ONE);break;case Md:t.blendFuncSeparate(t.ZERO,t.SRC_COLOR,t.ZERO,t.SRC_ALPHA);break;default:console.error("THREE.WebGLState: Invalid blending: ",B);break}else switch(B){case $r:t.blendFuncSeparate(t.SRC_ALPHA,t.ONE_MINUS_SRC_ALPHA,t.ONE,t.ONE_MINUS_SRC_ALPHA);break;case yd:t.blendFunc(t.SRC_ALPHA,t.ONE);break;case Sd:t.blendFuncSeparate(t.ZERO,t.ONE_MINUS_SRC_COLOR,t.ZERO,t.ONE);break;case Md:t.blendFunc(t.ZERO,t.SRC_COLOR);break;default:console.error("THREE.WebGLState: Invalid blending: ",B);break}S=null,y=null,O=null,R=null,L.set(0,0,0),I=0,m=B,E=ct}return}Ce=Ce||Te,Ae=Ae||re,je=je||ue,(Te!==d||Ce!==_)&&(t.blendEquationSeparate(D[Te],D[Ce]),d=Te,_=Ce),(re!==S||ue!==y||Ae!==O||je!==R)&&(t.blendFuncSeparate(V[re],V[ue],V[Ae],V[je]),S=re,y=ue,O=Ae,R=je),(Mt.equals(L)===!1||Gt!==I)&&(t.blendColor(Mt.r,Mt.g,Mt.b,Gt),L.copy(Mt),I=Gt),m=B,E=!1}function ie(B,Te){B.side===ai?Fe(t.CULL_FACE):ye(t.CULL_FACE);let re=B.side===tn;Te&&(re=!re),K(re),B.blending===$r&&B.transparent===!1?A(Ni):A(B.blending,B.blendEquation,B.blendSrc,B.blendDst,B.blendEquationAlpha,B.blendSrcAlpha,B.blendDstAlpha,B.blendColor,B.blendAlpha,B.premultipliedAlpha),o.setFunc(B.depthFunc),o.setTest(B.depthTest),o.setMask(B.depthWrite),s.setMask(B.colorWrite);const ue=B.stencilWrite;a.setTest(ue),ue&&(a.setMask(B.stencilWriteMask),a.setFunc(B.stencilFunc,B.stencilRef,B.stencilFuncMask),a.setOp(B.stencilFail,B.stencilZFail,B.stencilZPass)),oe(B.polygonOffset,B.polygonOffsetFactor,B.polygonOffsetUnits),B.alphaToCoverage===!0?ye(t.SAMPLE_ALPHA_TO_COVERAGE):Fe(t.SAMPLE_ALPHA_TO_COVERAGE)}function K(B){M!==B&&(B?t.frontFace(t.CW):t.frontFace(t.CCW),M=B)}function ae(B){B!==nS?(ye(t.CULL_FACE),B!==C&&(B===xd?t.cullFace(t.BACK):B===iS?t.cullFace(t.FRONT):t.cullFace(t.FRONT_AND_BACK))):Fe(t.CULL_FACE),C=B}function j(B){B!==J&&(Q&&t.lineWidth(B),J=B)}function oe(B,Te,re){B?(ye(t.POLYGON_OFFSET_FILL),($!==Te||le!==re)&&(t.polygonOffset(Te,re),$=Te,le=re)):Fe(t.POLYGON_OFFSET_FILL)}function H(B){B?ye(t.SCISSOR_TEST):Fe(t.SCISSOR_TEST)}function b(B){B===void 0&&(B=t.TEXTURE0+ce-1),_e!==B&&(t.activeTexture(B),_e=B)}function x(B,Te,re){re===void 0&&(_e===null?re=t.TEXTURE0+ce-1:re=_e);let ue=Se[re];ue===void 0&&(ue={type:void 0,texture:void 0},Se[re]=ue),(ue.type!==B||ue.texture!==Te)&&(_e!==re&&(t.activeTexture(re),_e=re),t.bindTexture(B,Te||we[B]),ue.type=B,ue.texture=Te)}function U(){const B=Se[_e];B!==void 0&&B.type!==void 0&&(t.bindTexture(B.type,null),B.type=void 0,B.texture=void 0)}function N(){try{t.compressedTexImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function W(){try{t.compressedTexImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function X(){try{t.texSubImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function me(){try{t.texSubImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function he(){try{t.compressedTexSubImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function xe(){try{t.compressedTexSubImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function ze(){try{t.texStorage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function de(){try{t.texStorage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function be(){try{t.texImage2D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function He(){try{t.texImage3D.apply(t,arguments)}catch(B){console.error("THREE.WebGLState:",B)}}function De(B){Je.equals(B)===!1&&(t.scissor(B.x,B.y,B.z,B.w),Je.copy(B))}function Ee(B){te.equals(B)===!1&&(t.viewport(B.x,B.y,B.z,B.w),te.copy(B))}function et(B,Te){let re=c.get(Te);re===void 0&&(re=new WeakMap,c.set(Te,re));let ue=re.get(B);ue===void 0&&(ue=t.getUniformBlockIndex(Te,B.name),re.set(B,ue))}function Xe(B,Te){const ue=c.get(Te).get(B);l.get(Te)!==ue&&(t.uniformBlockBinding(Te,ue,B.__bindingPointIndex),l.set(Te,ue))}function mt(){t.disable(t.BLEND),t.disable(t.CULL_FACE),t.disable(t.DEPTH_TEST),t.disable(t.POLYGON_OFFSET_FILL),t.disable(t.SCISSOR_TEST),t.disable(t.STENCIL_TEST),t.disable(t.SAMPLE_ALPHA_TO_COVERAGE),t.blendEquation(t.FUNC_ADD),t.blendFunc(t.ONE,t.ZERO),t.blendFuncSeparate(t.ONE,t.ZERO,t.ONE,t.ZERO),t.blendColor(0,0,0,0),t.colorMask(!0,!0,!0,!0),t.clearColor(0,0,0,0),t.depthMask(!0),t.depthFunc(t.LESS),o.setReversed(!1),t.clearDepth(1),t.stencilMask(4294967295),t.stencilFunc(t.ALWAYS,0,4294967295),t.stencilOp(t.KEEP,t.KEEP,t.KEEP),t.clearStencil(0),t.cullFace(t.BACK),t.frontFace(t.CCW),t.polygonOffset(0,0),t.activeTexture(t.TEXTURE0),t.bindFramebuffer(t.FRAMEBUFFER,null),t.bindFramebuffer(t.DRAW_FRAMEBUFFER,null),t.bindFramebuffer(t.READ_FRAMEBUFFER,null),t.useProgram(null),t.lineWidth(1),t.scissor(0,0,t.canvas.width,t.canvas.height),t.viewport(0,0,t.canvas.width,t.canvas.height),u={},_e=null,Se={},f={},h=new WeakMap,p=[],g=null,v=!1,m=null,d=null,S=null,y=null,_=null,O=null,R=null,L=new ft(0,0,0),I=0,E=!1,M=null,C=null,J=null,$=null,le=null,Je.set(0,0,t.canvas.width,t.canvas.height),te.set(0,0,t.canvas.width,t.canvas.height),s.reset(),o.reset(),a.reset()}return{buffers:{color:s,depth:o,stencil:a},enable:ye,disable:Fe,bindFramebuffer:ke,drawBuffers:Pe,useProgram:w,setBlending:A,setMaterial:ie,setFlipSided:K,setCullFace:ae,setLineWidth:j,setPolygonOffset:oe,setScissorTest:H,activeTexture:b,bindTexture:x,unbindTexture:U,compressedTexImage2D:N,compressedTexImage3D:W,texImage2D:be,texImage3D:He,updateUBOMapping:et,uniformBlockBinding:Xe,texStorage2D:ze,texStorage3D:de,texSubImage2D:X,texSubImage3D:me,compressedTexSubImage2D:he,compressedTexSubImage3D:xe,scissor:De,viewport:Ee,reset:mt}}function gh(t,e,n,i){const r=qw(i);switch(n){case Jm:return t*e;case eg:return t*e;case tg:return t*e*2;case ng:return t*e/r.components*r.byteLength;case zu:return t*e/r.components*r.byteLength;case ig:return t*e*2/r.components*r.byteLength;case Hu:return t*e*2/r.components*r.byteLength;case Qm:return t*e*3/r.components*r.byteLength;case Tn:return t*e*4/r.components*r.byteLength;case Vu:return t*e*4/r.components*r.byteLength;case oa:case aa:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*8;case la:case ca:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case Oc:case Fc:return Math.max(t,16)*Math.max(e,8)/4;case Uc:case Nc:return Math.max(t,8)*Math.max(e,8)/2;case Bc:case kc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*8;case zc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case Hc:return Math.floor((t+3)/4)*Math.floor((e+3)/4)*16;case Vc:return Math.floor((t+4)/5)*Math.floor((e+3)/4)*16;case Gc:return Math.floor((t+4)/5)*Math.floor((e+4)/5)*16;case Wc:return Math.floor((t+5)/6)*Math.floor((e+4)/5)*16;case $c:return Math.floor((t+5)/6)*Math.floor((e+5)/6)*16;case Xc:return Math.floor((t+7)/8)*Math.floor((e+4)/5)*16;case qc:return Math.floor((t+7)/8)*Math.floor((e+5)/6)*16;case jc:return Math.floor((t+7)/8)*Math.floor((e+7)/8)*16;case Yc:return Math.floor((t+9)/10)*Math.floor((e+4)/5)*16;case Kc:return Math.floor((t+9)/10)*Math.floor((e+5)/6)*16;case Zc:return Math.floor((t+9)/10)*Math.floor((e+7)/8)*16;case Jc:return Math.floor((t+9)/10)*Math.floor((e+9)/10)*16;case Qc:return Math.floor((t+11)/12)*Math.floor((e+9)/10)*16;case eu:return Math.floor((t+11)/12)*Math.floor((e+11)/12)*16;case ua:case tu:case nu:return Math.ceil(t/4)*Math.ceil(e/4)*16;case rg:case iu:return Math.ceil(t/4)*Math.ceil(e/4)*8;case ru:case su:return Math.ceil(t/4)*Math.ceil(e/4)*16}throw new Error(`Unable to determine texture byte length for ${n} format.`)}function qw(t){switch(t){case _i:case Ym:return{byteLength:1,components:1};case Js:case Km:case co:return{byteLength:2,components:1};case Bu:case ku:return{byteLength:2,components:4};case xr:case Fu:case li:return{byteLength:4,components:1};case Zm:return{byteLength:4,components:3}}throw new Error(`Unknown texture type ${t}.`)}function jw(t,e,n,i,r,s,o){const a=e.has("WEBGL_multisampled_render_to_texture")?e.get("WEBGL_multisampled_render_to_texture"):null,l=typeof navigator>"u"?!1:/OculusBrowser/g.test(navigator.userAgent),c=new pt,u=new WeakMap;let f;const h=new WeakMap;let p=!1;try{p=typeof OffscreenCanvas<"u"&&new OffscreenCanvas(1,1).getContext("2d")!==null}catch{}function g(b,x){return p?new OffscreenCanvas(b,x):Ta("canvas")}function v(b,x,U){let N=1;const W=H(b);if((W.width>U||W.height>U)&&(N=U/Math.max(W.width,W.height)),N<1)if(typeof HTMLImageElement<"u"&&b instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&b instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&b instanceof ImageBitmap||typeof VideoFrame<"u"&&b instanceof VideoFrame){const X=Math.floor(N*W.width),me=Math.floor(N*W.height);f===void 0&&(f=g(X,me));const he=x?g(X,me):f;return he.width=X,he.height=me,he.getContext("2d").drawImage(b,0,0,X,me),console.warn("THREE.WebGLRenderer: Texture has been resized from ("+W.width+"x"+W.height+") to ("+X+"x"+me+")."),he}else return"data"in b&&console.warn("THREE.WebGLRenderer: Image in DataTexture is too big ("+W.width+"x"+W.height+")."),b;return b}function m(b){return b.generateMipmaps}function d(b){t.generateMipmap(b)}function S(b){return b.isWebGLCubeRenderTarget?t.TEXTURE_CUBE_MAP:b.isWebGL3DRenderTarget?t.TEXTURE_3D:b.isWebGLArrayRenderTarget||b.isCompressedArrayTexture?t.TEXTURE_2D_ARRAY:t.TEXTURE_2D}function y(b,x,U,N,W=!1){if(b!==null){if(t[b]!==void 0)return t[b];console.warn("THREE.WebGLRenderer: Attempt to use non-existing WebGL internal format '"+b+"'")}let X=x;if(x===t.RED&&(U===t.FLOAT&&(X=t.R32F),U===t.HALF_FLOAT&&(X=t.R16F),U===t.UNSIGNED_BYTE&&(X=t.R8)),x===t.RED_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.R8UI),U===t.UNSIGNED_SHORT&&(X=t.R16UI),U===t.UNSIGNED_INT&&(X=t.R32UI),U===t.BYTE&&(X=t.R8I),U===t.SHORT&&(X=t.R16I),U===t.INT&&(X=t.R32I)),x===t.RG&&(U===t.FLOAT&&(X=t.RG32F),U===t.HALF_FLOAT&&(X=t.RG16F),U===t.UNSIGNED_BYTE&&(X=t.RG8)),x===t.RG_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RG8UI),U===t.UNSIGNED_SHORT&&(X=t.RG16UI),U===t.UNSIGNED_INT&&(X=t.RG32UI),U===t.BYTE&&(X=t.RG8I),U===t.SHORT&&(X=t.RG16I),U===t.INT&&(X=t.RG32I)),x===t.RGB_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RGB8UI),U===t.UNSIGNED_SHORT&&(X=t.RGB16UI),U===t.UNSIGNED_INT&&(X=t.RGB32UI),U===t.BYTE&&(X=t.RGB8I),U===t.SHORT&&(X=t.RGB16I),U===t.INT&&(X=t.RGB32I)),x===t.RGBA_INTEGER&&(U===t.UNSIGNED_BYTE&&(X=t.RGBA8UI),U===t.UNSIGNED_SHORT&&(X=t.RGBA16UI),U===t.UNSIGNED_INT&&(X=t.RGBA32UI),U===t.BYTE&&(X=t.RGBA8I),U===t.SHORT&&(X=t.RGBA16I),U===t.INT&&(X=t.RGBA32I)),x===t.RGB&&U===t.UNSIGNED_INT_5_9_9_9_REV&&(X=t.RGB9_E5),x===t.RGBA){const me=W?Wa:nt.getTransfer(N);U===t.FLOAT&&(X=t.RGBA32F),U===t.HALF_FLOAT&&(X=t.RGBA16F),U===t.UNSIGNED_BYTE&&(X=me===ut?t.SRGB8_ALPHA8:t.RGBA8),U===t.UNSIGNED_SHORT_4_4_4_4&&(X=t.RGBA4),U===t.UNSIGNED_SHORT_5_5_5_1&&(X=t.RGB5_A1)}return(X===t.R16F||X===t.R32F||X===t.RG16F||X===t.RG32F||X===t.RGBA16F||X===t.RGBA32F)&&e.get("EXT_color_buffer_float"),X}function _(b,x){let U;return b?x===null||x===xr||x===es?U=t.DEPTH24_STENCIL8:x===li?U=t.DEPTH32F_STENCIL8:x===Js&&(U=t.DEPTH24_STENCIL8,console.warn("DepthTexture: 16 bit depth attachment is not supported with stencil. Using 24-bit attachment.")):x===null||x===xr||x===es?U=t.DEPTH_COMPONENT24:x===li?U=t.DEPTH_COMPONENT32F:x===Js&&(U=t.DEPTH_COMPONENT16),U}function O(b,x){return m(b)===!0||b.isFramebufferTexture&&b.minFilter!==Rn&&b.minFilter!==kn?Math.log2(Math.max(x.width,x.height))+1:b.mipmaps!==void 0&&b.mipmaps.length>0?b.mipmaps.length:b.isCompressedTexture&&Array.isArray(b.image)?x.mipmaps.length:1}function R(b){const x=b.target;x.removeEventListener("dispose",R),I(x),x.isVideoTexture&&u.delete(x)}function L(b){const x=b.target;x.removeEventListener("dispose",L),M(x)}function I(b){const x=i.get(b);if(x.__webglInit===void 0)return;const U=b.source,N=h.get(U);if(N){const W=N[x.__cacheKey];W.usedTimes--,W.usedTimes===0&&E(b),Object.keys(N).length===0&&h.delete(U)}i.remove(b)}function E(b){const x=i.get(b);t.deleteTexture(x.__webglTexture);const U=b.source,N=h.get(U);delete N[x.__cacheKey],o.memory.textures--}function M(b){const x=i.get(b);if(b.depthTexture&&(b.depthTexture.dispose(),i.remove(b.depthTexture)),b.isWebGLCubeRenderTarget)for(let N=0;N<6;N++){if(Array.isArray(x.__webglFramebuffer[N]))for(let W=0;W<x.__webglFramebuffer[N].length;W++)t.deleteFramebuffer(x.__webglFramebuffer[N][W]);else t.deleteFramebuffer(x.__webglFramebuffer[N]);x.__webglDepthbuffer&&t.deleteRenderbuffer(x.__webglDepthbuffer[N])}else{if(Array.isArray(x.__webglFramebuffer))for(let N=0;N<x.__webglFramebuffer.length;N++)t.deleteFramebuffer(x.__webglFramebuffer[N]);else t.deleteFramebuffer(x.__webglFramebuffer);if(x.__webglDepthbuffer&&t.deleteRenderbuffer(x.__webglDepthbuffer),x.__webglMultisampledFramebuffer&&t.deleteFramebuffer(x.__webglMultisampledFramebuffer),x.__webglColorRenderbuffer)for(let N=0;N<x.__webglColorRenderbuffer.length;N++)x.__webglColorRenderbuffer[N]&&t.deleteRenderbuffer(x.__webglColorRenderbuffer[N]);x.__webglDepthRenderbuffer&&t.deleteRenderbuffer(x.__webglDepthRenderbuffer)}const U=b.textures;for(let N=0,W=U.length;N<W;N++){const X=i.get(U[N]);X.__webglTexture&&(t.deleteTexture(X.__webglTexture),o.memory.textures--),i.remove(U[N])}i.remove(b)}let C=0;function J(){C=0}function $(){const b=C;return b>=r.maxTextures&&console.warn("THREE.WebGLTextures: Trying to use "+b+" texture units while this GPU supports only "+r.maxTextures),C+=1,b}function le(b){const x=[];return x.push(b.wrapS),x.push(b.wrapT),x.push(b.wrapR||0),x.push(b.magFilter),x.push(b.minFilter),x.push(b.anisotropy),x.push(b.internalFormat),x.push(b.format),x.push(b.type),x.push(b.generateMipmaps),x.push(b.premultiplyAlpha),x.push(b.flipY),x.push(b.unpackAlignment),x.push(b.colorSpace),x.join()}function ce(b,x){const U=i.get(b);if(b.isVideoTexture&&j(b),b.isRenderTargetTexture===!1&&b.version>0&&U.__version!==b.version){const N=b.image;if(N===null)console.warn("THREE.WebGLRenderer: Texture marked for update but no image data found.");else if(N.complete===!1)console.warn("THREE.WebGLRenderer: Texture marked for update but image is incomplete");else{te(U,b,x);return}}n.bindTexture(t.TEXTURE_2D,U.__webglTexture,t.TEXTURE0+x)}function Q(b,x){const U=i.get(b);if(b.version>0&&U.__version!==b.version){te(U,b,x);return}n.bindTexture(t.TEXTURE_2D_ARRAY,U.__webglTexture,t.TEXTURE0+x)}function ne(b,x){const U=i.get(b);if(b.version>0&&U.__version!==b.version){te(U,b,x);return}n.bindTexture(t.TEXTURE_3D,U.__webglTexture,t.TEXTURE0+x)}function G(b,x){const U=i.get(b);if(b.version>0&&U.__version!==b.version){pe(U,b,x);return}n.bindTexture(t.TEXTURE_CUBE_MAP,U.__webglTexture,t.TEXTURE0+x)}const _e={[Dc]:t.REPEAT,[ur]:t.CLAMP_TO_EDGE,[Ic]:t.MIRRORED_REPEAT},Se={[Rn]:t.NEAREST,[DS]:t.NEAREST_MIPMAP_NEAREST,[Eo]:t.NEAREST_MIPMAP_LINEAR,[kn]:t.LINEAR,[yl]:t.LINEAR_MIPMAP_NEAREST,[fr]:t.LINEAR_MIPMAP_LINEAR},Le={[FS]:t.NEVER,[GS]:t.ALWAYS,[BS]:t.LESS,[sg]:t.LEQUAL,[kS]:t.EQUAL,[VS]:t.GEQUAL,[zS]:t.GREATER,[HS]:t.NOTEQUAL};function Be(b,x){if(x.type===li&&e.has("OES_texture_float_linear")===!1&&(x.magFilter===kn||x.magFilter===yl||x.magFilter===Eo||x.magFilter===fr||x.minFilter===kn||x.minFilter===yl||x.minFilter===Eo||x.minFilter===fr)&&console.warn("THREE.WebGLRenderer: Unable to use linear filtering with floating point textures. OES_texture_float_linear not supported on this device."),t.texParameteri(b,t.TEXTURE_WRAP_S,_e[x.wrapS]),t.texParameteri(b,t.TEXTURE_WRAP_T,_e[x.wrapT]),(b===t.TEXTURE_3D||b===t.TEXTURE_2D_ARRAY)&&t.texParameteri(b,t.TEXTURE_WRAP_R,_e[x.wrapR]),t.texParameteri(b,t.TEXTURE_MAG_FILTER,Se[x.magFilter]),t.texParameteri(b,t.TEXTURE_MIN_FILTER,Se[x.minFilter]),x.compareFunction&&(t.texParameteri(b,t.TEXTURE_COMPARE_MODE,t.COMPARE_REF_TO_TEXTURE),t.texParameteri(b,t.TEXTURE_COMPARE_FUNC,Le[x.compareFunction])),e.has("EXT_texture_filter_anisotropic")===!0){if(x.magFilter===Rn||x.minFilter!==Eo&&x.minFilter!==fr||x.type===li&&e.has("OES_texture_float_linear")===!1)return;if(x.anisotropy>1||i.get(x).__currentAnisotropy){const U=e.get("EXT_texture_filter_anisotropic");t.texParameterf(b,U.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(x.anisotropy,r.getMaxAnisotropy())),i.get(x).__currentAnisotropy=x.anisotropy}}}function Je(b,x){let U=!1;b.__webglInit===void 0&&(b.__webglInit=!0,x.addEventListener("dispose",R));const N=x.source;let W=h.get(N);W===void 0&&(W={},h.set(N,W));const X=le(x);if(X!==b.__cacheKey){W[X]===void 0&&(W[X]={texture:t.createTexture(),usedTimes:0},o.memory.textures++,U=!0),W[X].usedTimes++;const me=W[b.__cacheKey];me!==void 0&&(W[b.__cacheKey].usedTimes--,me.usedTimes===0&&E(x)),b.__cacheKey=X,b.__webglTexture=W[X].texture}return U}function te(b,x,U){let N=t.TEXTURE_2D;(x.isDataArrayTexture||x.isCompressedArrayTexture)&&(N=t.TEXTURE_2D_ARRAY),x.isData3DTexture&&(N=t.TEXTURE_3D);const W=Je(b,x),X=x.source;n.bindTexture(N,b.__webglTexture,t.TEXTURE0+U);const me=i.get(X);if(X.version!==me.__version||W===!0){n.activeTexture(t.TEXTURE0+U);const he=nt.getPrimaries(nt.workingColorSpace),xe=x.colorSpace===Ui?null:nt.getPrimaries(x.colorSpace),ze=x.colorSpace===Ui||he===xe?t.NONE:t.BROWSER_DEFAULT_WEBGL;t.pixelStorei(t.UNPACK_FLIP_Y_WEBGL,x.flipY),t.pixelStorei(t.UNPACK_PREMULTIPLY_ALPHA_WEBGL,x.premultiplyAlpha),t.pixelStorei(t.UNPACK_ALIGNMENT,x.unpackAlignment),t.pixelStorei(t.UNPACK_COLORSPACE_CONVERSION_WEBGL,ze);let de=v(x.image,!1,r.maxTextureSize);de=oe(x,de);const be=s.convert(x.format,x.colorSpace),He=s.convert(x.type);let De=y(x.internalFormat,be,He,x.colorSpace,x.isVideoTexture);Be(N,x);let Ee;const et=x.mipmaps,Xe=x.isVideoTexture!==!0,mt=me.__version===void 0||W===!0,B=X.dataReady,Te=O(x,de);if(x.isDepthTexture)De=_(x.format===ts,x.type),mt&&(Xe?n.texStorage2D(t.TEXTURE_2D,1,De,de.width,de.height):n.texImage2D(t.TEXTURE_2D,0,De,de.width,de.height,0,be,He,null));else if(x.isDataTexture)if(et.length>0){Xe&&mt&&n.texStorage2D(t.TEXTURE_2D,Te,De,et[0].width,et[0].height);for(let re=0,ue=et.length;re<ue;re++)Ee=et[re],Xe?B&&n.texSubImage2D(t.TEXTURE_2D,re,0,0,Ee.width,Ee.height,be,He,Ee.data):n.texImage2D(t.TEXTURE_2D,re,De,Ee.width,Ee.height,0,be,He,Ee.data);x.generateMipmaps=!1}else Xe?(mt&&n.texStorage2D(t.TEXTURE_2D,Te,De,de.width,de.height),B&&n.texSubImage2D(t.TEXTURE_2D,0,0,0,de.width,de.height,be,He,de.data)):n.texImage2D(t.TEXTURE_2D,0,De,de.width,de.height,0,be,He,de.data);else if(x.isCompressedTexture)if(x.isCompressedArrayTexture){Xe&&mt&&n.texStorage3D(t.TEXTURE_2D_ARRAY,Te,De,et[0].width,et[0].height,de.depth);for(let re=0,ue=et.length;re<ue;re++)if(Ee=et[re],x.format!==Tn)if(be!==null)if(Xe){if(B)if(x.layerUpdates.size>0){const Ce=gh(Ee.width,Ee.height,x.format,x.type);for(const Ae of x.layerUpdates){const je=Ee.data.subarray(Ae*Ce/Ee.data.BYTES_PER_ELEMENT,(Ae+1)*Ce/Ee.data.BYTES_PER_ELEMENT);n.compressedTexSubImage3D(t.TEXTURE_2D_ARRAY,re,0,0,Ae,Ee.width,Ee.height,1,be,je)}x.clearLayerUpdates()}else n.compressedTexSubImage3D(t.TEXTURE_2D_ARRAY,re,0,0,0,Ee.width,Ee.height,de.depth,be,Ee.data)}else n.compressedTexImage3D(t.TEXTURE_2D_ARRAY,re,De,Ee.width,Ee.height,de.depth,0,Ee.data,0,0);else console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()");else Xe?B&&n.texSubImage3D(t.TEXTURE_2D_ARRAY,re,0,0,0,Ee.width,Ee.height,de.depth,be,He,Ee.data):n.texImage3D(t.TEXTURE_2D_ARRAY,re,De,Ee.width,Ee.height,de.depth,0,be,He,Ee.data)}else{Xe&&mt&&n.texStorage2D(t.TEXTURE_2D,Te,De,et[0].width,et[0].height);for(let re=0,ue=et.length;re<ue;re++)Ee=et[re],x.format!==Tn?be!==null?Xe?B&&n.compressedTexSubImage2D(t.TEXTURE_2D,re,0,0,Ee.width,Ee.height,be,Ee.data):n.compressedTexImage2D(t.TEXTURE_2D,re,De,Ee.width,Ee.height,0,Ee.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()"):Xe?B&&n.texSubImage2D(t.TEXTURE_2D,re,0,0,Ee.width,Ee.height,be,He,Ee.data):n.texImage2D(t.TEXTURE_2D,re,De,Ee.width,Ee.height,0,be,He,Ee.data)}else if(x.isDataArrayTexture)if(Xe){if(mt&&n.texStorage3D(t.TEXTURE_2D_ARRAY,Te,De,de.width,de.height,de.depth),B)if(x.layerUpdates.size>0){const re=gh(de.width,de.height,x.format,x.type);for(const ue of x.layerUpdates){const Ce=de.data.subarray(ue*re/de.data.BYTES_PER_ELEMENT,(ue+1)*re/de.data.BYTES_PER_ELEMENT);n.texSubImage3D(t.TEXTURE_2D_ARRAY,0,0,0,ue,de.width,de.height,1,be,He,Ce)}x.clearLayerUpdates()}else n.texSubImage3D(t.TEXTURE_2D_ARRAY,0,0,0,0,de.width,de.height,de.depth,be,He,de.data)}else n.texImage3D(t.TEXTURE_2D_ARRAY,0,De,de.width,de.height,de.depth,0,be,He,de.data);else if(x.isData3DTexture)Xe?(mt&&n.texStorage3D(t.TEXTURE_3D,Te,De,de.width,de.height,de.depth),B&&n.texSubImage3D(t.TEXTURE_3D,0,0,0,0,de.width,de.height,de.depth,be,He,de.data)):n.texImage3D(t.TEXTURE_3D,0,De,de.width,de.height,de.depth,0,be,He,de.data);else if(x.isFramebufferTexture){if(mt)if(Xe)n.texStorage2D(t.TEXTURE_2D,Te,De,de.width,de.height);else{let re=de.width,ue=de.height;for(let Ce=0;Ce<Te;Ce++)n.texImage2D(t.TEXTURE_2D,Ce,De,re,ue,0,be,He,null),re>>=1,ue>>=1}}else if(et.length>0){if(Xe&&mt){const re=H(et[0]);n.texStorage2D(t.TEXTURE_2D,Te,De,re.width,re.height)}for(let re=0,ue=et.length;re<ue;re++)Ee=et[re],Xe?B&&n.texSubImage2D(t.TEXTURE_2D,re,0,0,be,He,Ee):n.texImage2D(t.TEXTURE_2D,re,De,be,He,Ee);x.generateMipmaps=!1}else if(Xe){if(mt){const re=H(de);n.texStorage2D(t.TEXTURE_2D,Te,De,re.width,re.height)}B&&n.texSubImage2D(t.TEXTURE_2D,0,0,0,be,He,de)}else n.texImage2D(t.TEXTURE_2D,0,De,be,He,de);m(x)&&d(N),me.__version=X.version,x.onUpdate&&x.onUpdate(x)}b.__version=x.version}function pe(b,x,U){if(x.image.length!==6)return;const N=Je(b,x),W=x.source;n.bindTexture(t.TEXTURE_CUBE_MAP,b.__webglTexture,t.TEXTURE0+U);const X=i.get(W);if(W.version!==X.__version||N===!0){n.activeTexture(t.TEXTURE0+U);const me=nt.getPrimaries(nt.workingColorSpace),he=x.colorSpace===Ui?null:nt.getPrimaries(x.colorSpace),xe=x.colorSpace===Ui||me===he?t.NONE:t.BROWSER_DEFAULT_WEBGL;t.pixelStorei(t.UNPACK_FLIP_Y_WEBGL,x.flipY),t.pixelStorei(t.UNPACK_PREMULTIPLY_ALPHA_WEBGL,x.premultiplyAlpha),t.pixelStorei(t.UNPACK_ALIGNMENT,x.unpackAlignment),t.pixelStorei(t.UNPACK_COLORSPACE_CONVERSION_WEBGL,xe);const ze=x.isCompressedTexture||x.image[0].isCompressedTexture,de=x.image[0]&&x.image[0].isDataTexture,be=[];for(let ue=0;ue<6;ue++)!ze&&!de?be[ue]=v(x.image[ue],!0,r.maxCubemapSize):be[ue]=de?x.image[ue].image:x.image[ue],be[ue]=oe(x,be[ue]);const He=be[0],De=s.convert(x.format,x.colorSpace),Ee=s.convert(x.type),et=y(x.internalFormat,De,Ee,x.colorSpace),Xe=x.isVideoTexture!==!0,mt=X.__version===void 0||N===!0,B=W.dataReady;let Te=O(x,He);Be(t.TEXTURE_CUBE_MAP,x);let re;if(ze){Xe&&mt&&n.texStorage2D(t.TEXTURE_CUBE_MAP,Te,et,He.width,He.height);for(let ue=0;ue<6;ue++){re=be[ue].mipmaps;for(let Ce=0;Ce<re.length;Ce++){const Ae=re[Ce];x.format!==Tn?De!==null?Xe?B&&n.compressedTexSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce,0,0,Ae.width,Ae.height,De,Ae.data):n.compressedTexImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce,et,Ae.width,Ae.height,0,Ae.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .setTextureCube()"):Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce,0,0,Ae.width,Ae.height,De,Ee,Ae.data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce,et,Ae.width,Ae.height,0,De,Ee,Ae.data)}}}else{if(re=x.mipmaps,Xe&&mt){re.length>0&&Te++;const ue=H(be[0]);n.texStorage2D(t.TEXTURE_CUBE_MAP,Te,et,ue.width,ue.height)}for(let ue=0;ue<6;ue++)if(de){Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,0,0,0,be[ue].width,be[ue].height,De,Ee,be[ue].data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,0,et,be[ue].width,be[ue].height,0,De,Ee,be[ue].data);for(let Ce=0;Ce<re.length;Ce++){const je=re[Ce].image[ue].image;Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce+1,0,0,je.width,je.height,De,Ee,je.data):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce+1,et,je.width,je.height,0,De,Ee,je.data)}}else{Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,0,0,0,De,Ee,be[ue]):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,0,et,De,Ee,be[ue]);for(let Ce=0;Ce<re.length;Ce++){const Ae=re[Ce];Xe?B&&n.texSubImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce+1,0,0,De,Ee,Ae.image[ue]):n.texImage2D(t.TEXTURE_CUBE_MAP_POSITIVE_X+ue,Ce+1,et,De,Ee,Ae.image[ue])}}}m(x)&&d(t.TEXTURE_CUBE_MAP),X.__version=W.version,x.onUpdate&&x.onUpdate(x)}b.__version=x.version}function we(b,x,U,N,W,X){const me=s.convert(U.format,U.colorSpace),he=s.convert(U.type),xe=y(U.internalFormat,me,he,U.colorSpace),ze=i.get(x),de=i.get(U);if(de.__renderTarget=x,!ze.__hasExternalTextures){const be=Math.max(1,x.width>>X),He=Math.max(1,x.height>>X);W===t.TEXTURE_3D||W===t.TEXTURE_2D_ARRAY?n.texImage3D(W,X,xe,be,He,x.depth,0,me,he,null):n.texImage2D(W,X,xe,be,He,0,me,he,null)}n.bindFramebuffer(t.FRAMEBUFFER,b),ae(x)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,N,W,de.__webglTexture,0,K(x)):(W===t.TEXTURE_2D||W>=t.TEXTURE_CUBE_MAP_POSITIVE_X&&W<=t.TEXTURE_CUBE_MAP_NEGATIVE_Z)&&t.framebufferTexture2D(t.FRAMEBUFFER,N,W,de.__webglTexture,X),n.bindFramebuffer(t.FRAMEBUFFER,null)}function ye(b,x,U){if(t.bindRenderbuffer(t.RENDERBUFFER,b),x.depthBuffer){const N=x.depthTexture,W=N&&N.isDepthTexture?N.type:null,X=_(x.stencilBuffer,W),me=x.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,he=K(x);ae(x)?a.renderbufferStorageMultisampleEXT(t.RENDERBUFFER,he,X,x.width,x.height):U?t.renderbufferStorageMultisample(t.RENDERBUFFER,he,X,x.width,x.height):t.renderbufferStorage(t.RENDERBUFFER,X,x.width,x.height),t.framebufferRenderbuffer(t.FRAMEBUFFER,me,t.RENDERBUFFER,b)}else{const N=x.textures;for(let W=0;W<N.length;W++){const X=N[W],me=s.convert(X.format,X.colorSpace),he=s.convert(X.type),xe=y(X.internalFormat,me,he,X.colorSpace),ze=K(x);U&&ae(x)===!1?t.renderbufferStorageMultisample(t.RENDERBUFFER,ze,xe,x.width,x.height):ae(x)?a.renderbufferStorageMultisampleEXT(t.RENDERBUFFER,ze,xe,x.width,x.height):t.renderbufferStorage(t.RENDERBUFFER,xe,x.width,x.height)}}t.bindRenderbuffer(t.RENDERBUFFER,null)}function Fe(b,x){if(x&&x.isWebGLCubeRenderTarget)throw new Error("Depth Texture with cube render targets is not supported");if(n.bindFramebuffer(t.FRAMEBUFFER,b),!(x.depthTexture&&x.depthTexture.isDepthTexture))throw new Error("renderTarget.depthTexture must be an instance of THREE.DepthTexture");const N=i.get(x.depthTexture);N.__renderTarget=x,(!N.__webglTexture||x.depthTexture.image.width!==x.width||x.depthTexture.image.height!==x.height)&&(x.depthTexture.image.width=x.width,x.depthTexture.image.height=x.height,x.depthTexture.needsUpdate=!0),ce(x.depthTexture,0);const W=N.__webglTexture,X=K(x);if(x.depthTexture.format===Xr)ae(x)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,t.DEPTH_ATTACHMENT,t.TEXTURE_2D,W,0,X):t.framebufferTexture2D(t.FRAMEBUFFER,t.DEPTH_ATTACHMENT,t.TEXTURE_2D,W,0);else if(x.depthTexture.format===ts)ae(x)?a.framebufferTexture2DMultisampleEXT(t.FRAMEBUFFER,t.DEPTH_STENCIL_ATTACHMENT,t.TEXTURE_2D,W,0,X):t.framebufferTexture2D(t.FRAMEBUFFER,t.DEPTH_STENCIL_ATTACHMENT,t.TEXTURE_2D,W,0);else throw new Error("Unknown depthTexture format")}function ke(b){const x=i.get(b),U=b.isWebGLCubeRenderTarget===!0;if(x.__boundDepthTexture!==b.depthTexture){const N=b.depthTexture;if(x.__depthDisposeCallback&&x.__depthDisposeCallback(),N){const W=()=>{delete x.__boundDepthTexture,delete x.__depthDisposeCallback,N.removeEventListener("dispose",W)};N.addEventListener("dispose",W),x.__depthDisposeCallback=W}x.__boundDepthTexture=N}if(b.depthTexture&&!x.__autoAllocateDepthBuffer){if(U)throw new Error("target.depthTexture not supported in Cube render targets");Fe(x.__webglFramebuffer,b)}else if(U){x.__webglDepthbuffer=[];for(let N=0;N<6;N++)if(n.bindFramebuffer(t.FRAMEBUFFER,x.__webglFramebuffer[N]),x.__webglDepthbuffer[N]===void 0)x.__webglDepthbuffer[N]=t.createRenderbuffer(),ye(x.__webglDepthbuffer[N],b,!1);else{const W=b.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,X=x.__webglDepthbuffer[N];t.bindRenderbuffer(t.RENDERBUFFER,X),t.framebufferRenderbuffer(t.FRAMEBUFFER,W,t.RENDERBUFFER,X)}}else if(n.bindFramebuffer(t.FRAMEBUFFER,x.__webglFramebuffer),x.__webglDepthbuffer===void 0)x.__webglDepthbuffer=t.createRenderbuffer(),ye(x.__webglDepthbuffer,b,!1);else{const N=b.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,W=x.__webglDepthbuffer;t.bindRenderbuffer(t.RENDERBUFFER,W),t.framebufferRenderbuffer(t.FRAMEBUFFER,N,t.RENDERBUFFER,W)}n.bindFramebuffer(t.FRAMEBUFFER,null)}function Pe(b,x,U){const N=i.get(b);x!==void 0&&we(N.__webglFramebuffer,b,b.texture,t.COLOR_ATTACHMENT0,t.TEXTURE_2D,0),U!==void 0&&ke(b)}function w(b){const x=b.texture,U=i.get(b),N=i.get(x);b.addEventListener("dispose",L);const W=b.textures,X=b.isWebGLCubeRenderTarget===!0,me=W.length>1;if(me||(N.__webglTexture===void 0&&(N.__webglTexture=t.createTexture()),N.__version=x.version,o.memory.textures++),X){U.__webglFramebuffer=[];for(let he=0;he<6;he++)if(x.mipmaps&&x.mipmaps.length>0){U.__webglFramebuffer[he]=[];for(let xe=0;xe<x.mipmaps.length;xe++)U.__webglFramebuffer[he][xe]=t.createFramebuffer()}else U.__webglFramebuffer[he]=t.createFramebuffer()}else{if(x.mipmaps&&x.mipmaps.length>0){U.__webglFramebuffer=[];for(let he=0;he<x.mipmaps.length;he++)U.__webglFramebuffer[he]=t.createFramebuffer()}else U.__webglFramebuffer=t.createFramebuffer();if(me)for(let he=0,xe=W.length;he<xe;he++){const ze=i.get(W[he]);ze.__webglTexture===void 0&&(ze.__webglTexture=t.createTexture(),o.memory.textures++)}if(b.samples>0&&ae(b)===!1){U.__webglMultisampledFramebuffer=t.createFramebuffer(),U.__webglColorRenderbuffer=[],n.bindFramebuffer(t.FRAMEBUFFER,U.__webglMultisampledFramebuffer);for(let he=0;he<W.length;he++){const xe=W[he];U.__webglColorRenderbuffer[he]=t.createRenderbuffer(),t.bindRenderbuffer(t.RENDERBUFFER,U.__webglColorRenderbuffer[he]);const ze=s.convert(xe.format,xe.colorSpace),de=s.convert(xe.type),be=y(xe.internalFormat,ze,de,xe.colorSpace,b.isXRRenderTarget===!0),He=K(b);t.renderbufferStorageMultisample(t.RENDERBUFFER,He,be,b.width,b.height),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+he,t.RENDERBUFFER,U.__webglColorRenderbuffer[he])}t.bindRenderbuffer(t.RENDERBUFFER,null),b.depthBuffer&&(U.__webglDepthRenderbuffer=t.createRenderbuffer(),ye(U.__webglDepthRenderbuffer,b,!0)),n.bindFramebuffer(t.FRAMEBUFFER,null)}}if(X){n.bindTexture(t.TEXTURE_CUBE_MAP,N.__webglTexture),Be(t.TEXTURE_CUBE_MAP,x);for(let he=0;he<6;he++)if(x.mipmaps&&x.mipmaps.length>0)for(let xe=0;xe<x.mipmaps.length;xe++)we(U.__webglFramebuffer[he][xe],b,x,t.COLOR_ATTACHMENT0,t.TEXTURE_CUBE_MAP_POSITIVE_X+he,xe);else we(U.__webglFramebuffer[he],b,x,t.COLOR_ATTACHMENT0,t.TEXTURE_CUBE_MAP_POSITIVE_X+he,0);m(x)&&d(t.TEXTURE_CUBE_MAP),n.unbindTexture()}else if(me){for(let he=0,xe=W.length;he<xe;he++){const ze=W[he],de=i.get(ze);n.bindTexture(t.TEXTURE_2D,de.__webglTexture),Be(t.TEXTURE_2D,ze),we(U.__webglFramebuffer,b,ze,t.COLOR_ATTACHMENT0+he,t.TEXTURE_2D,0),m(ze)&&d(t.TEXTURE_2D)}n.unbindTexture()}else{let he=t.TEXTURE_2D;if((b.isWebGL3DRenderTarget||b.isWebGLArrayRenderTarget)&&(he=b.isWebGL3DRenderTarget?t.TEXTURE_3D:t.TEXTURE_2D_ARRAY),n.bindTexture(he,N.__webglTexture),Be(he,x),x.mipmaps&&x.mipmaps.length>0)for(let xe=0;xe<x.mipmaps.length;xe++)we(U.__webglFramebuffer[xe],b,x,t.COLOR_ATTACHMENT0,he,xe);else we(U.__webglFramebuffer,b,x,t.COLOR_ATTACHMENT0,he,0);m(x)&&d(he),n.unbindTexture()}b.depthBuffer&&ke(b)}function D(b){const x=b.textures;for(let U=0,N=x.length;U<N;U++){const W=x[U];if(m(W)){const X=S(b),me=i.get(W).__webglTexture;n.bindTexture(X,me),d(X),n.unbindTexture()}}}const V=[],A=[];function ie(b){if(b.samples>0){if(ae(b)===!1){const x=b.textures,U=b.width,N=b.height;let W=t.COLOR_BUFFER_BIT;const X=b.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT,me=i.get(b),he=x.length>1;if(he)for(let xe=0;xe<x.length;xe++)n.bindFramebuffer(t.FRAMEBUFFER,me.__webglMultisampledFramebuffer),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.RENDERBUFFER,null),n.bindFramebuffer(t.FRAMEBUFFER,me.__webglFramebuffer),t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.TEXTURE_2D,null,0);n.bindFramebuffer(t.READ_FRAMEBUFFER,me.__webglMultisampledFramebuffer),n.bindFramebuffer(t.DRAW_FRAMEBUFFER,me.__webglFramebuffer);for(let xe=0;xe<x.length;xe++){if(b.resolveDepthBuffer&&(b.depthBuffer&&(W|=t.DEPTH_BUFFER_BIT),b.stencilBuffer&&b.resolveStencilBuffer&&(W|=t.STENCIL_BUFFER_BIT)),he){t.framebufferRenderbuffer(t.READ_FRAMEBUFFER,t.COLOR_ATTACHMENT0,t.RENDERBUFFER,me.__webglColorRenderbuffer[xe]);const ze=i.get(x[xe]).__webglTexture;t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0,t.TEXTURE_2D,ze,0)}t.blitFramebuffer(0,0,U,N,0,0,U,N,W,t.NEAREST),l===!0&&(V.length=0,A.length=0,V.push(t.COLOR_ATTACHMENT0+xe),b.depthBuffer&&b.resolveDepthBuffer===!1&&(V.push(X),A.push(X),t.invalidateFramebuffer(t.DRAW_FRAMEBUFFER,A)),t.invalidateFramebuffer(t.READ_FRAMEBUFFER,V))}if(n.bindFramebuffer(t.READ_FRAMEBUFFER,null),n.bindFramebuffer(t.DRAW_FRAMEBUFFER,null),he)for(let xe=0;xe<x.length;xe++){n.bindFramebuffer(t.FRAMEBUFFER,me.__webglMultisampledFramebuffer),t.framebufferRenderbuffer(t.FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.RENDERBUFFER,me.__webglColorRenderbuffer[xe]);const ze=i.get(x[xe]).__webglTexture;n.bindFramebuffer(t.FRAMEBUFFER,me.__webglFramebuffer),t.framebufferTexture2D(t.DRAW_FRAMEBUFFER,t.COLOR_ATTACHMENT0+xe,t.TEXTURE_2D,ze,0)}n.bindFramebuffer(t.DRAW_FRAMEBUFFER,me.__webglMultisampledFramebuffer)}else if(b.depthBuffer&&b.resolveDepthBuffer===!1&&l){const x=b.stencilBuffer?t.DEPTH_STENCIL_ATTACHMENT:t.DEPTH_ATTACHMENT;t.invalidateFramebuffer(t.DRAW_FRAMEBUFFER,[x])}}}function K(b){return Math.min(r.maxSamples,b.samples)}function ae(b){const x=i.get(b);return b.samples>0&&e.has("WEBGL_multisampled_render_to_texture")===!0&&x.__useRenderToTexture!==!1}function j(b){const x=o.render.frame;u.get(b)!==x&&(u.set(b,x),b.update())}function oe(b,x){const U=b.colorSpace,N=b.format,W=b.type;return b.isCompressedTexture===!0||b.isVideoTexture===!0||U!==cs&&U!==Ui&&(nt.getTransfer(U)===ut?(N!==Tn||W!==_i)&&console.warn("THREE.WebGLTextures: sRGB encoded textures have to use RGBAFormat and UnsignedByteType."):console.error("THREE.WebGLTextures: Unsupported texture color space:",U)),x}function H(b){return typeof HTMLImageElement<"u"&&b instanceof HTMLImageElement?(c.width=b.naturalWidth||b.width,c.height=b.naturalHeight||b.height):typeof VideoFrame<"u"&&b instanceof VideoFrame?(c.width=b.displayWidth,c.height=b.displayHeight):(c.width=b.width,c.height=b.height),c}this.allocateTextureUnit=$,this.resetTextureUnits=J,this.setTexture2D=ce,this.setTexture2DArray=Q,this.setTexture3D=ne,this.setTextureCube=G,this.rebindTextures=Pe,this.setupRenderTarget=w,this.updateRenderTargetMipmap=D,this.updateMultisampleRenderTarget=ie,this.setupDepthRenderbuffer=ke,this.setupFrameBufferTexture=we,this.useMultisampledRTT=ae}function Yw(t,e){function n(i,r=Ui){let s;const o=nt.getTransfer(r);if(i===_i)return t.UNSIGNED_BYTE;if(i===Bu)return t.UNSIGNED_SHORT_4_4_4_4;if(i===ku)return t.UNSIGNED_SHORT_5_5_5_1;if(i===Zm)return t.UNSIGNED_INT_5_9_9_9_REV;if(i===Ym)return t.BYTE;if(i===Km)return t.SHORT;if(i===Js)return t.UNSIGNED_SHORT;if(i===Fu)return t.INT;if(i===xr)return t.UNSIGNED_INT;if(i===li)return t.FLOAT;if(i===co)return t.HALF_FLOAT;if(i===Jm)return t.ALPHA;if(i===Qm)return t.RGB;if(i===Tn)return t.RGBA;if(i===eg)return t.LUMINANCE;if(i===tg)return t.LUMINANCE_ALPHA;if(i===Xr)return t.DEPTH_COMPONENT;if(i===ts)return t.DEPTH_STENCIL;if(i===ng)return t.RED;if(i===zu)return t.RED_INTEGER;if(i===ig)return t.RG;if(i===Hu)return t.RG_INTEGER;if(i===Vu)return t.RGBA_INTEGER;if(i===oa||i===aa||i===la||i===ca)if(o===ut)if(s=e.get("WEBGL_compressed_texture_s3tc_srgb"),s!==null){if(i===oa)return s.COMPRESSED_SRGB_S3TC_DXT1_EXT;if(i===aa)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT;if(i===la)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT3_EXT;if(i===ca)return s.COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT}else return null;else if(s=e.get("WEBGL_compressed_texture_s3tc"),s!==null){if(i===oa)return s.COMPRESSED_RGB_S3TC_DXT1_EXT;if(i===aa)return s.COMPRESSED_RGBA_S3TC_DXT1_EXT;if(i===la)return s.COMPRESSED_RGBA_S3TC_DXT3_EXT;if(i===ca)return s.COMPRESSED_RGBA_S3TC_DXT5_EXT}else return null;if(i===Uc||i===Oc||i===Nc||i===Fc)if(s=e.get("WEBGL_compressed_texture_pvrtc"),s!==null){if(i===Uc)return s.COMPRESSED_RGB_PVRTC_4BPPV1_IMG;if(i===Oc)return s.COMPRESSED_RGB_PVRTC_2BPPV1_IMG;if(i===Nc)return s.COMPRESSED_RGBA_PVRTC_4BPPV1_IMG;if(i===Fc)return s.COMPRESSED_RGBA_PVRTC_2BPPV1_IMG}else return null;if(i===Bc||i===kc||i===zc)if(s=e.get("WEBGL_compressed_texture_etc"),s!==null){if(i===Bc||i===kc)return o===ut?s.COMPRESSED_SRGB8_ETC2:s.COMPRESSED_RGB8_ETC2;if(i===zc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:s.COMPRESSED_RGBA8_ETC2_EAC}else return null;if(i===Hc||i===Vc||i===Gc||i===Wc||i===$c||i===Xc||i===qc||i===jc||i===Yc||i===Kc||i===Zc||i===Jc||i===Qc||i===eu)if(s=e.get("WEBGL_compressed_texture_astc"),s!==null){if(i===Hc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_4x4_KHR:s.COMPRESSED_RGBA_ASTC_4x4_KHR;if(i===Vc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_5x4_KHR:s.COMPRESSED_RGBA_ASTC_5x4_KHR;if(i===Gc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_5x5_KHR:s.COMPRESSED_RGBA_ASTC_5x5_KHR;if(i===Wc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_6x5_KHR:s.COMPRESSED_RGBA_ASTC_6x5_KHR;if(i===$c)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_6x6_KHR:s.COMPRESSED_RGBA_ASTC_6x6_KHR;if(i===Xc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x5_KHR:s.COMPRESSED_RGBA_ASTC_8x5_KHR;if(i===qc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x6_KHR:s.COMPRESSED_RGBA_ASTC_8x6_KHR;if(i===jc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_8x8_KHR:s.COMPRESSED_RGBA_ASTC_8x8_KHR;if(i===Yc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x5_KHR:s.COMPRESSED_RGBA_ASTC_10x5_KHR;if(i===Kc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x6_KHR:s.COMPRESSED_RGBA_ASTC_10x6_KHR;if(i===Zc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x8_KHR:s.COMPRESSED_RGBA_ASTC_10x8_KHR;if(i===Jc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_10x10_KHR:s.COMPRESSED_RGBA_ASTC_10x10_KHR;if(i===Qc)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_12x10_KHR:s.COMPRESSED_RGBA_ASTC_12x10_KHR;if(i===eu)return o===ut?s.COMPRESSED_SRGB8_ALPHA8_ASTC_12x12_KHR:s.COMPRESSED_RGBA_ASTC_12x12_KHR}else return null;if(i===ua||i===tu||i===nu)if(s=e.get("EXT_texture_compression_bptc"),s!==null){if(i===ua)return o===ut?s.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT:s.COMPRESSED_RGBA_BPTC_UNORM_EXT;if(i===tu)return s.COMPRESSED_RGB_BPTC_SIGNED_FLOAT_EXT;if(i===nu)return s.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT}else return null;if(i===rg||i===iu||i===ru||i===su)if(s=e.get("EXT_texture_compression_rgtc"),s!==null){if(i===ua)return s.COMPRESSED_RED_RGTC1_EXT;if(i===iu)return s.COMPRESSED_SIGNED_RED_RGTC1_EXT;if(i===ru)return s.COMPRESSED_RED_GREEN_RGTC2_EXT;if(i===su)return s.COMPRESSED_SIGNED_RED_GREEN_RGTC2_EXT}else return null;return i===es?t.UNSIGNED_INT_24_8:t[i]!==void 0?t[i]:null}return{convert:n}}class Kw extends mn{constructor(e=[]){super(),this.isArrayCamera=!0,this.cameras=e}}class Wo extends cn{constructor(){super(),this.isGroup=!0,this.type="Group"}}const Zw={type:"move"};class Yl{constructor(){this._targetRay=null,this._grip=null,this._hand=null}getHandSpace(){return this._hand===null&&(this._hand=new Wo,this._hand.matrixAutoUpdate=!1,this._hand.visible=!1,this._hand.joints={},this._hand.inputState={pinching:!1}),this._hand}getTargetRaySpace(){return this._targetRay===null&&(this._targetRay=new Wo,this._targetRay.matrixAutoUpdate=!1,this._targetRay.visible=!1,this._targetRay.hasLinearVelocity=!1,this._targetRay.linearVelocity=new q,this._targetRay.hasAngularVelocity=!1,this._targetRay.angularVelocity=new q),this._targetRay}getGripSpace(){return this._grip===null&&(this._grip=new Wo,this._grip.matrixAutoUpdate=!1,this._grip.visible=!1,this._grip.hasLinearVelocity=!1,this._grip.linearVelocity=new q,this._grip.hasAngularVelocity=!1,this._grip.angularVelocity=new q),this._grip}dispatchEvent(e){return this._targetRay!==null&&this._targetRay.dispatchEvent(e),this._grip!==null&&this._grip.dispatchEvent(e),this._hand!==null&&this._hand.dispatchEvent(e),this}connect(e){if(e&&e.hand){const n=this._hand;if(n)for(const i of e.hand.values())this._getHandJoint(n,i)}return this.dispatchEvent({type:"connected",data:e}),this}disconnect(e){return this.dispatchEvent({type:"disconnected",data:e}),this._targetRay!==null&&(this._targetRay.visible=!1),this._grip!==null&&(this._grip.visible=!1),this._hand!==null&&(this._hand.visible=!1),this}update(e,n,i){let r=null,s=null,o=null;const a=this._targetRay,l=this._grip,c=this._hand;if(e&&n.session.visibilityState!=="visible-blurred"){if(c&&e.hand){o=!0;for(const v of e.hand.values()){const m=n.getJointPose(v,i),d=this._getHandJoint(c,v);m!==null&&(d.matrix.fromArray(m.transform.matrix),d.matrix.decompose(d.position,d.rotation,d.scale),d.matrixWorldNeedsUpdate=!0,d.jointRadius=m.radius),d.visible=m!==null}const u=c.joints["index-finger-tip"],f=c.joints["thumb-tip"],h=u.position.distanceTo(f.position),p=.02,g=.005;c.inputState.pinching&&h>p+g?(c.inputState.pinching=!1,this.dispatchEvent({type:"pinchend",handedness:e.handedness,target:this})):!c.inputState.pinching&&h<=p-g&&(c.inputState.pinching=!0,this.dispatchEvent({type:"pinchstart",handedness:e.handedness,target:this}))}else l!==null&&e.gripSpace&&(s=n.getPose(e.gripSpace,i),s!==null&&(l.matrix.fromArray(s.transform.matrix),l.matrix.decompose(l.position,l.rotation,l.scale),l.matrixWorldNeedsUpdate=!0,s.linearVelocity?(l.hasLinearVelocity=!0,l.linearVelocity.copy(s.linearVelocity)):l.hasLinearVelocity=!1,s.angularVelocity?(l.hasAngularVelocity=!0,l.angularVelocity.copy(s.angularVelocity)):l.hasAngularVelocity=!1));a!==null&&(r=n.getPose(e.targetRaySpace,i),r===null&&s!==null&&(r=s),r!==null&&(a.matrix.fromArray(r.transform.matrix),a.matrix.decompose(a.position,a.rotation,a.scale),a.matrixWorldNeedsUpdate=!0,r.linearVelocity?(a.hasLinearVelocity=!0,a.linearVelocity.copy(r.linearVelocity)):a.hasLinearVelocity=!1,r.angularVelocity?(a.hasAngularVelocity=!0,a.angularVelocity.copy(r.angularVelocity)):a.hasAngularVelocity=!1,this.dispatchEvent(Zw)))}return a!==null&&(a.visible=r!==null),l!==null&&(l.visible=s!==null),c!==null&&(c.visible=o!==null),this}_getHandJoint(e,n){if(e.joints[n.jointName]===void 0){const i=new Wo;i.matrixAutoUpdate=!1,i.visible=!1,e.joints[n.jointName]=i,e.add(i)}return e.joints[n.jointName]}}const Jw=`
void main() {

	gl_Position = vec4( position, 1.0 );

}`,Qw=`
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

}`;class eA{constructor(){this.texture=null,this.mesh=null,this.depthNear=0,this.depthFar=0}init(e,n,i){if(this.texture===null){const r=new nn,s=e.properties.get(r);s.__webglTexture=n.texture,(n.depthNear!=i.depthNear||n.depthFar!=i.depthFar)&&(this.depthNear=n.depthNear,this.depthFar=n.depthFar),this.texture=r}}getMesh(e){if(this.texture!==null&&this.mesh===null){const n=e.cameras[0].viewport,i=new Vi({vertexShader:Jw,fragmentShader:Qw,uniforms:{depthColor:{value:this.texture},depthWidth:{value:n.z},depthHeight:{value:n.w}}});this.mesh=new zn(new Xa(20,20),i)}return this.mesh}reset(){this.texture=null,this.mesh=null}getDepthTexture(){return this.texture}}class tA extends us{constructor(e,n){super();const i=this;let r=null,s=1,o=null,a="local-floor",l=1,c=null,u=null,f=null,h=null,p=null,g=null;const v=new eA,m=n.getContextAttributes();let d=null,S=null;const y=[],_=[],O=new pt;let R=null;const L=new mn;L.viewport=new bt;const I=new mn;I.viewport=new bt;const E=[L,I],M=new Kw;let C=null,J=null;this.cameraAutoUpdate=!0,this.enabled=!1,this.isPresenting=!1,this.getController=function(te){let pe=y[te];return pe===void 0&&(pe=new Yl,y[te]=pe),pe.getTargetRaySpace()},this.getControllerGrip=function(te){let pe=y[te];return pe===void 0&&(pe=new Yl,y[te]=pe),pe.getGripSpace()},this.getHand=function(te){let pe=y[te];return pe===void 0&&(pe=new Yl,y[te]=pe),pe.getHandSpace()};function $(te){const pe=_.indexOf(te.inputSource);if(pe===-1)return;const we=y[pe];we!==void 0&&(we.update(te.inputSource,te.frame,c||o),we.dispatchEvent({type:te.type,data:te.inputSource}))}function le(){r.removeEventListener("select",$),r.removeEventListener("selectstart",$),r.removeEventListener("selectend",$),r.removeEventListener("squeeze",$),r.removeEventListener("squeezestart",$),r.removeEventListener("squeezeend",$),r.removeEventListener("end",le),r.removeEventListener("inputsourceschange",ce);for(let te=0;te<y.length;te++){const pe=_[te];pe!==null&&(_[te]=null,y[te].disconnect(pe))}C=null,J=null,v.reset(),e.setRenderTarget(d),p=null,h=null,f=null,r=null,S=null,Je.stop(),i.isPresenting=!1,e.setPixelRatio(R),e.setSize(O.width,O.height,!1),i.dispatchEvent({type:"sessionend"})}this.setFramebufferScaleFactor=function(te){s=te,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change framebuffer scale while presenting.")},this.setReferenceSpaceType=function(te){a=te,i.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change reference space type while presenting.")},this.getReferenceSpace=function(){return c||o},this.setReferenceSpace=function(te){c=te},this.getBaseLayer=function(){return h!==null?h:p},this.getBinding=function(){return f},this.getFrame=function(){return g},this.getSession=function(){return r},this.setSession=async function(te){if(r=te,r!==null){if(d=e.getRenderTarget(),r.addEventListener("select",$),r.addEventListener("selectstart",$),r.addEventListener("selectend",$),r.addEventListener("squeeze",$),r.addEventListener("squeezestart",$),r.addEventListener("squeezeend",$),r.addEventListener("end",le),r.addEventListener("inputsourceschange",ce),m.xrCompatible!==!0&&await n.makeXRCompatible(),R=e.getPixelRatio(),e.getSize(O),r.renderState.layers===void 0){const pe={antialias:m.antialias,alpha:!0,depth:m.depth,stencil:m.stencil,framebufferScaleFactor:s};p=new XRWebGLLayer(r,n,pe),r.updateRenderState({baseLayer:p}),e.setPixelRatio(1),e.setSize(p.framebufferWidth,p.framebufferHeight,!1),S=new yr(p.framebufferWidth,p.framebufferHeight,{format:Tn,type:_i,colorSpace:e.outputColorSpace,stencilBuffer:m.stencil})}else{let pe=null,we=null,ye=null;m.depth&&(ye=m.stencil?n.DEPTH24_STENCIL8:n.DEPTH_COMPONENT24,pe=m.stencil?ts:Xr,we=m.stencil?es:xr);const Fe={colorFormat:n.RGBA8,depthFormat:ye,scaleFactor:s};f=new XRWebGLBinding(r,n),h=f.createProjectionLayer(Fe),r.updateRenderState({layers:[h]}),e.setPixelRatio(1),e.setSize(h.textureWidth,h.textureHeight,!1),S=new yr(h.textureWidth,h.textureHeight,{format:Tn,type:_i,depthTexture:new vg(h.textureWidth,h.textureHeight,we,void 0,void 0,void 0,void 0,void 0,void 0,pe),stencilBuffer:m.stencil,colorSpace:e.outputColorSpace,samples:m.antialias?4:0,resolveDepthBuffer:h.ignoreDepthValues===!1})}S.isXRRenderTarget=!0,this.setFoveation(l),c=null,o=await r.requestReferenceSpace(a),Je.setContext(r),Je.start(),i.isPresenting=!0,i.dispatchEvent({type:"sessionstart"})}},this.getEnvironmentBlendMode=function(){if(r!==null)return r.environmentBlendMode},this.getDepthTexture=function(){return v.getDepthTexture()};function ce(te){for(let pe=0;pe<te.removed.length;pe++){const we=te.removed[pe],ye=_.indexOf(we);ye>=0&&(_[ye]=null,y[ye].disconnect(we))}for(let pe=0;pe<te.added.length;pe++){const we=te.added[pe];let ye=_.indexOf(we);if(ye===-1){for(let ke=0;ke<y.length;ke++)if(ke>=_.length){_.push(we),ye=ke;break}else if(_[ke]===null){_[ke]=we,ye=ke;break}if(ye===-1)break}const Fe=y[ye];Fe&&Fe.connect(we)}}const Q=new q,ne=new q;function G(te,pe,we){Q.setFromMatrixPosition(pe.matrixWorld),ne.setFromMatrixPosition(we.matrixWorld);const ye=Q.distanceTo(ne),Fe=pe.projectionMatrix.elements,ke=we.projectionMatrix.elements,Pe=Fe[14]/(Fe[10]-1),w=Fe[14]/(Fe[10]+1),D=(Fe[9]+1)/Fe[5],V=(Fe[9]-1)/Fe[5],A=(Fe[8]-1)/Fe[0],ie=(ke[8]+1)/ke[0],K=Pe*A,ae=Pe*ie,j=ye/(-A+ie),oe=j*-A;if(pe.matrixWorld.decompose(te.position,te.quaternion,te.scale),te.translateX(oe),te.translateZ(j),te.matrixWorld.compose(te.position,te.quaternion,te.scale),te.matrixWorldInverse.copy(te.matrixWorld).invert(),Fe[10]===-1)te.projectionMatrix.copy(pe.projectionMatrix),te.projectionMatrixInverse.copy(pe.projectionMatrixInverse);else{const H=Pe+j,b=w+j,x=K-oe,U=ae+(ye-oe),N=D*w/b*H,W=V*w/b*H;te.projectionMatrix.makePerspective(x,U,N,W,H,b),te.projectionMatrixInverse.copy(te.projectionMatrix).invert()}}function _e(te,pe){pe===null?te.matrixWorld.copy(te.matrix):te.matrixWorld.multiplyMatrices(pe.matrixWorld,te.matrix),te.matrixWorldInverse.copy(te.matrixWorld).invert()}this.updateCamera=function(te){if(r===null)return;let pe=te.near,we=te.far;v.texture!==null&&(v.depthNear>0&&(pe=v.depthNear),v.depthFar>0&&(we=v.depthFar)),M.near=I.near=L.near=pe,M.far=I.far=L.far=we,(C!==M.near||J!==M.far)&&(r.updateRenderState({depthNear:M.near,depthFar:M.far}),C=M.near,J=M.far),L.layers.mask=te.layers.mask|2,I.layers.mask=te.layers.mask|4,M.layers.mask=L.layers.mask|I.layers.mask;const ye=te.parent,Fe=M.cameras;_e(M,ye);for(let ke=0;ke<Fe.length;ke++)_e(Fe[ke],ye);Fe.length===2?G(M,L,I):M.projectionMatrix.copy(L.projectionMatrix),Se(te,M,ye)};function Se(te,pe,we){we===null?te.matrix.copy(pe.matrixWorld):(te.matrix.copy(we.matrixWorld),te.matrix.invert(),te.matrix.multiply(pe.matrixWorld)),te.matrix.decompose(te.position,te.quaternion,te.scale),te.updateMatrixWorld(!0),te.projectionMatrix.copy(pe.projectionMatrix),te.projectionMatrixInverse.copy(pe.projectionMatrixInverse),te.isPerspectiveCamera&&(te.fov=ou*2*Math.atan(1/te.projectionMatrix.elements[5]),te.zoom=1)}this.getCamera=function(){return M},this.getFoveation=function(){if(!(h===null&&p===null))return l},this.setFoveation=function(te){l=te,h!==null&&(h.fixedFoveation=te),p!==null&&p.fixedFoveation!==void 0&&(p.fixedFoveation=te)},this.hasDepthSensing=function(){return v.texture!==null},this.getDepthSensingMesh=function(){return v.getMesh(M)};let Le=null;function Be(te,pe){if(u=pe.getViewerPose(c||o),g=pe,u!==null){const we=u.views;p!==null&&(e.setRenderTargetFramebuffer(S,p.framebuffer),e.setRenderTarget(S));let ye=!1;we.length!==M.cameras.length&&(M.cameras.length=0,ye=!0);for(let ke=0;ke<we.length;ke++){const Pe=we[ke];let w=null;if(p!==null)w=p.getViewport(Pe);else{const V=f.getViewSubImage(h,Pe);w=V.viewport,ke===0&&(e.setRenderTargetTextures(S,V.colorTexture,h.ignoreDepthValues?void 0:V.depthStencilTexture),e.setRenderTarget(S))}let D=E[ke];D===void 0&&(D=new mn,D.layers.enable(ke),D.viewport=new bt,E[ke]=D),D.matrix.fromArray(Pe.transform.matrix),D.matrix.decompose(D.position,D.quaternion,D.scale),D.projectionMatrix.fromArray(Pe.projectionMatrix),D.projectionMatrixInverse.copy(D.projectionMatrix).invert(),D.viewport.set(w.x,w.y,w.width,w.height),ke===0&&(M.matrix.copy(D.matrix),M.matrix.decompose(M.position,M.quaternion,M.scale)),ye===!0&&M.cameras.push(D)}const Fe=r.enabledFeatures;if(Fe&&Fe.includes("depth-sensing")){const ke=f.getDepthInformation(we[0]);ke&&ke.isValid&&ke.texture&&v.init(e,ke,r.renderState)}}for(let we=0;we<y.length;we++){const ye=_[we],Fe=y[we];ye!==null&&Fe!==void 0&&Fe.update(ye,pe,c||o)}Le&&Le(te,pe),pe.detectedPlanes&&i.dispatchEvent({type:"planesdetected",data:pe}),g=null}const Je=new _g;Je.setAnimationLoop(Be),this.setAnimationLoop=function(te){Le=te},this.dispose=function(){}}}const er=new vi,nA=new Pt;function iA(t,e){function n(m,d){m.matrixAutoUpdate===!0&&m.updateMatrix(),d.value.copy(m.matrix)}function i(m,d){d.color.getRGB(m.fogColor.value,hg(t)),d.isFog?(m.fogNear.value=d.near,m.fogFar.value=d.far):d.isFogExp2&&(m.fogDensity.value=d.density)}function r(m,d,S,y,_){d.isMeshBasicMaterial||d.isMeshLambertMaterial?s(m,d):d.isMeshToonMaterial?(s(m,d),f(m,d)):d.isMeshPhongMaterial?(s(m,d),u(m,d)):d.isMeshStandardMaterial?(s(m,d),h(m,d),d.isMeshPhysicalMaterial&&p(m,d,_)):d.isMeshMatcapMaterial?(s(m,d),g(m,d)):d.isMeshDepthMaterial?s(m,d):d.isMeshDistanceMaterial?(s(m,d),v(m,d)):d.isMeshNormalMaterial?s(m,d):d.isLineBasicMaterial?(o(m,d),d.isLineDashedMaterial&&a(m,d)):d.isPointsMaterial?l(m,d,S,y):d.isSpriteMaterial?c(m,d):d.isShadowMaterial?(m.color.value.copy(d.color),m.opacity.value=d.opacity):d.isShaderMaterial&&(d.uniformsNeedUpdate=!1)}function s(m,d){m.opacity.value=d.opacity,d.color&&m.diffuse.value.copy(d.color),d.emissive&&m.emissive.value.copy(d.emissive).multiplyScalar(d.emissiveIntensity),d.map&&(m.map.value=d.map,n(d.map,m.mapTransform)),d.alphaMap&&(m.alphaMap.value=d.alphaMap,n(d.alphaMap,m.alphaMapTransform)),d.bumpMap&&(m.bumpMap.value=d.bumpMap,n(d.bumpMap,m.bumpMapTransform),m.bumpScale.value=d.bumpScale,d.side===tn&&(m.bumpScale.value*=-1)),d.normalMap&&(m.normalMap.value=d.normalMap,n(d.normalMap,m.normalMapTransform),m.normalScale.value.copy(d.normalScale),d.side===tn&&m.normalScale.value.negate()),d.displacementMap&&(m.displacementMap.value=d.displacementMap,n(d.displacementMap,m.displacementMapTransform),m.displacementScale.value=d.displacementScale,m.displacementBias.value=d.displacementBias),d.emissiveMap&&(m.emissiveMap.value=d.emissiveMap,n(d.emissiveMap,m.emissiveMapTransform)),d.specularMap&&(m.specularMap.value=d.specularMap,n(d.specularMap,m.specularMapTransform)),d.alphaTest>0&&(m.alphaTest.value=d.alphaTest);const S=e.get(d),y=S.envMap,_=S.envMapRotation;y&&(m.envMap.value=y,er.copy(_),er.x*=-1,er.y*=-1,er.z*=-1,y.isCubeTexture&&y.isRenderTargetTexture===!1&&(er.y*=-1,er.z*=-1),m.envMapRotation.value.setFromMatrix4(nA.makeRotationFromEuler(er)),m.flipEnvMap.value=y.isCubeTexture&&y.isRenderTargetTexture===!1?-1:1,m.reflectivity.value=d.reflectivity,m.ior.value=d.ior,m.refractionRatio.value=d.refractionRatio),d.lightMap&&(m.lightMap.value=d.lightMap,m.lightMapIntensity.value=d.lightMapIntensity,n(d.lightMap,m.lightMapTransform)),d.aoMap&&(m.aoMap.value=d.aoMap,m.aoMapIntensity.value=d.aoMapIntensity,n(d.aoMap,m.aoMapTransform))}function o(m,d){m.diffuse.value.copy(d.color),m.opacity.value=d.opacity,d.map&&(m.map.value=d.map,n(d.map,m.mapTransform))}function a(m,d){m.dashSize.value=d.dashSize,m.totalSize.value=d.dashSize+d.gapSize,m.scale.value=d.scale}function l(m,d,S,y){m.diffuse.value.copy(d.color),m.opacity.value=d.opacity,m.size.value=d.size*S,m.scale.value=y*.5,d.map&&(m.map.value=d.map,n(d.map,m.uvTransform)),d.alphaMap&&(m.alphaMap.value=d.alphaMap,n(d.alphaMap,m.alphaMapTransform)),d.alphaTest>0&&(m.alphaTest.value=d.alphaTest)}function c(m,d){m.diffuse.value.copy(d.color),m.opacity.value=d.opacity,m.rotation.value=d.rotation,d.map&&(m.map.value=d.map,n(d.map,m.mapTransform)),d.alphaMap&&(m.alphaMap.value=d.alphaMap,n(d.alphaMap,m.alphaMapTransform)),d.alphaTest>0&&(m.alphaTest.value=d.alphaTest)}function u(m,d){m.specular.value.copy(d.specular),m.shininess.value=Math.max(d.shininess,1e-4)}function f(m,d){d.gradientMap&&(m.gradientMap.value=d.gradientMap)}function h(m,d){m.metalness.value=d.metalness,d.metalnessMap&&(m.metalnessMap.value=d.metalnessMap,n(d.metalnessMap,m.metalnessMapTransform)),m.roughness.value=d.roughness,d.roughnessMap&&(m.roughnessMap.value=d.roughnessMap,n(d.roughnessMap,m.roughnessMapTransform)),d.envMap&&(m.envMapIntensity.value=d.envMapIntensity)}function p(m,d,S){m.ior.value=d.ior,d.sheen>0&&(m.sheenColor.value.copy(d.sheenColor).multiplyScalar(d.sheen),m.sheenRoughness.value=d.sheenRoughness,d.sheenColorMap&&(m.sheenColorMap.value=d.sheenColorMap,n(d.sheenColorMap,m.sheenColorMapTransform)),d.sheenRoughnessMap&&(m.sheenRoughnessMap.value=d.sheenRoughnessMap,n(d.sheenRoughnessMap,m.sheenRoughnessMapTransform))),d.clearcoat>0&&(m.clearcoat.value=d.clearcoat,m.clearcoatRoughness.value=d.clearcoatRoughness,d.clearcoatMap&&(m.clearcoatMap.value=d.clearcoatMap,n(d.clearcoatMap,m.clearcoatMapTransform)),d.clearcoatRoughnessMap&&(m.clearcoatRoughnessMap.value=d.clearcoatRoughnessMap,n(d.clearcoatRoughnessMap,m.clearcoatRoughnessMapTransform)),d.clearcoatNormalMap&&(m.clearcoatNormalMap.value=d.clearcoatNormalMap,n(d.clearcoatNormalMap,m.clearcoatNormalMapTransform),m.clearcoatNormalScale.value.copy(d.clearcoatNormalScale),d.side===tn&&m.clearcoatNormalScale.value.negate())),d.dispersion>0&&(m.dispersion.value=d.dispersion),d.iridescence>0&&(m.iridescence.value=d.iridescence,m.iridescenceIOR.value=d.iridescenceIOR,m.iridescenceThicknessMinimum.value=d.iridescenceThicknessRange[0],m.iridescenceThicknessMaximum.value=d.iridescenceThicknessRange[1],d.iridescenceMap&&(m.iridescenceMap.value=d.iridescenceMap,n(d.iridescenceMap,m.iridescenceMapTransform)),d.iridescenceThicknessMap&&(m.iridescenceThicknessMap.value=d.iridescenceThicknessMap,n(d.iridescenceThicknessMap,m.iridescenceThicknessMapTransform))),d.transmission>0&&(m.transmission.value=d.transmission,m.transmissionSamplerMap.value=S.texture,m.transmissionSamplerSize.value.set(S.width,S.height),d.transmissionMap&&(m.transmissionMap.value=d.transmissionMap,n(d.transmissionMap,m.transmissionMapTransform)),m.thickness.value=d.thickness,d.thicknessMap&&(m.thicknessMap.value=d.thicknessMap,n(d.thicknessMap,m.thicknessMapTransform)),m.attenuationDistance.value=d.attenuationDistance,m.attenuationColor.value.copy(d.attenuationColor)),d.anisotropy>0&&(m.anisotropyVector.value.set(d.anisotropy*Math.cos(d.anisotropyRotation),d.anisotropy*Math.sin(d.anisotropyRotation)),d.anisotropyMap&&(m.anisotropyMap.value=d.anisotropyMap,n(d.anisotropyMap,m.anisotropyMapTransform))),m.specularIntensity.value=d.specularIntensity,m.specularColor.value.copy(d.specularColor),d.specularColorMap&&(m.specularColorMap.value=d.specularColorMap,n(d.specularColorMap,m.specularColorMapTransform)),d.specularIntensityMap&&(m.specularIntensityMap.value=d.specularIntensityMap,n(d.specularIntensityMap,m.specularIntensityMapTransform))}function g(m,d){d.matcap&&(m.matcap.value=d.matcap)}function v(m,d){const S=e.get(d).light;m.referencePosition.value.setFromMatrixPosition(S.matrixWorld),m.nearDistance.value=S.shadow.camera.near,m.farDistance.value=S.shadow.camera.far}return{refreshFogUniforms:i,refreshMaterialUniforms:r}}function rA(t,e,n,i){let r={},s={},o=[];const a=t.getParameter(t.MAX_UNIFORM_BUFFER_BINDINGS);function l(S,y){const _=y.program;i.uniformBlockBinding(S,_)}function c(S,y){let _=r[S.id];_===void 0&&(g(S),_=u(S),r[S.id]=_,S.addEventListener("dispose",m));const O=y.program;i.updateUBOMapping(S,O);const R=e.render.frame;s[S.id]!==R&&(h(S),s[S.id]=R)}function u(S){const y=f();S.__bindingPointIndex=y;const _=t.createBuffer(),O=S.__size,R=S.usage;return t.bindBuffer(t.UNIFORM_BUFFER,_),t.bufferData(t.UNIFORM_BUFFER,O,R),t.bindBuffer(t.UNIFORM_BUFFER,null),t.bindBufferBase(t.UNIFORM_BUFFER,y,_),_}function f(){for(let S=0;S<a;S++)if(o.indexOf(S)===-1)return o.push(S),S;return console.error("THREE.WebGLRenderer: Maximum number of simultaneously usable uniforms groups reached."),0}function h(S){const y=r[S.id],_=S.uniforms,O=S.__cache;t.bindBuffer(t.UNIFORM_BUFFER,y);for(let R=0,L=_.length;R<L;R++){const I=Array.isArray(_[R])?_[R]:[_[R]];for(let E=0,M=I.length;E<M;E++){const C=I[E];if(p(C,R,E,O)===!0){const J=C.__offset,$=Array.isArray(C.value)?C.value:[C.value];let le=0;for(let ce=0;ce<$.length;ce++){const Q=$[ce],ne=v(Q);typeof Q=="number"||typeof Q=="boolean"?(C.__data[0]=Q,t.bufferSubData(t.UNIFORM_BUFFER,J+le,C.__data)):Q.isMatrix3?(C.__data[0]=Q.elements[0],C.__data[1]=Q.elements[1],C.__data[2]=Q.elements[2],C.__data[3]=0,C.__data[4]=Q.elements[3],C.__data[5]=Q.elements[4],C.__data[6]=Q.elements[5],C.__data[7]=0,C.__data[8]=Q.elements[6],C.__data[9]=Q.elements[7],C.__data[10]=Q.elements[8],C.__data[11]=0):(Q.toArray(C.__data,le),le+=ne.storage/Float32Array.BYTES_PER_ELEMENT)}t.bufferSubData(t.UNIFORM_BUFFER,J,C.__data)}}}t.bindBuffer(t.UNIFORM_BUFFER,null)}function p(S,y,_,O){const R=S.value,L=y+"_"+_;if(O[L]===void 0)return typeof R=="number"||typeof R=="boolean"?O[L]=R:O[L]=R.clone(),!0;{const I=O[L];if(typeof R=="number"||typeof R=="boolean"){if(I!==R)return O[L]=R,!0}else if(I.equals(R)===!1)return I.copy(R),!0}return!1}function g(S){const y=S.uniforms;let _=0;const O=16;for(let L=0,I=y.length;L<I;L++){const E=Array.isArray(y[L])?y[L]:[y[L]];for(let M=0,C=E.length;M<C;M++){const J=E[M],$=Array.isArray(J.value)?J.value:[J.value];for(let le=0,ce=$.length;le<ce;le++){const Q=$[le],ne=v(Q),G=_%O,_e=G%ne.boundary,Se=G+_e;_+=_e,Se!==0&&O-Se<ne.storage&&(_+=O-Se),J.__data=new Float32Array(ne.storage/Float32Array.BYTES_PER_ELEMENT),J.__offset=_,_+=ne.storage}}}const R=_%O;return R>0&&(_+=O-R),S.__size=_,S.__cache={},this}function v(S){const y={boundary:0,storage:0};return typeof S=="number"||typeof S=="boolean"?(y.boundary=4,y.storage=4):S.isVector2?(y.boundary=8,y.storage=8):S.isVector3||S.isColor?(y.boundary=16,y.storage=12):S.isVector4?(y.boundary=16,y.storage=16):S.isMatrix3?(y.boundary=48,y.storage=48):S.isMatrix4?(y.boundary=64,y.storage=64):S.isTexture?console.warn("THREE.WebGLRenderer: Texture samplers can not be part of an uniforms group."):console.warn("THREE.WebGLRenderer: Unsupported uniform value type.",S),y}function m(S){const y=S.target;y.removeEventListener("dispose",m);const _=o.indexOf(y.__bindingPointIndex);o.splice(_,1),t.deleteBuffer(r[y.id]),delete r[y.id],delete s[y.id]}function d(){for(const S in r)t.deleteBuffer(r[S]);o=[],r={},s={}}return{bind:l,update:c,dispose:d}}class sA{constructor(e={}){const{canvas:n=$S(),context:i=null,depth:r=!0,stencil:s=!1,alpha:o=!1,antialias:a=!1,premultipliedAlpha:l=!0,preserveDrawingBuffer:c=!1,powerPreference:u="default",failIfMajorPerformanceCaveat:f=!1,reverseDepthBuffer:h=!1}=e;this.isWebGLRenderer=!0;let p;if(i!==null){if(typeof WebGLRenderingContext<"u"&&i instanceof WebGLRenderingContext)throw new Error("THREE.WebGLRenderer: WebGL 1 is not supported since r163.");p=i.getContextAttributes().alpha}else p=o;const g=new Uint32Array(4),v=new Int32Array(4);let m=null,d=null;const S=[],y=[];this.domElement=n,this.debug={checkShaderErrors:!0,onShaderError:null},this.autoClear=!0,this.autoClearColor=!0,this.autoClearDepth=!0,this.autoClearStencil=!0,this.sortObjects=!0,this.clippingPlanes=[],this.localClippingEnabled=!1,this._outputColorSpace=hn,this.toneMapping=Fi,this.toneMappingExposure=1;const _=this;let O=!1,R=0,L=0,I=null,E=-1,M=null;const C=new bt,J=new bt;let $=null;const le=new ft(0);let ce=0,Q=n.width,ne=n.height,G=1,_e=null,Se=null;const Le=new bt(0,0,Q,ne),Be=new bt(0,0,Q,ne);let Je=!1;const te=new gg;let pe=!1,we=!1;const ye=new Pt,Fe=new Pt,ke=new q,Pe=new bt,w={background:null,fog:null,environment:null,overrideMaterial:null,isScene:!0};let D=!1;function V(){return I===null?G:1}let A=i;function ie(T,k){return n.getContext(T,k)}try{const T={alpha:!0,depth:r,stencil:s,antialias:a,premultipliedAlpha:l,preserveDrawingBuffer:c,powerPreference:u,failIfMajorPerformanceCaveat:f};if("setAttribute"in n&&n.setAttribute("data-engine",`three.js r${Nu}`),n.addEventListener("webglcontextlost",ue,!1),n.addEventListener("webglcontextrestored",Ce,!1),n.addEventListener("webglcontextcreationerror",Ae,!1),A===null){const k="webgl2";if(A=ie(k,T),A===null)throw ie(k)?new Error("Error creating WebGL context with your selected attributes."):new Error("Error creating WebGL context.")}}catch(T){throw console.error("THREE.WebGLRenderer: "+T.message),T}let K,ae,j,oe,H,b,x,U,N,W,X,me,he,xe,ze,de,be,He,De,Ee,et,Xe,mt,B;function Te(){K=new uT(A),K.init(),Xe=new Yw(A,K),ae=new iT(A,K,e,Xe),j=new Xw(A,K),ae.reverseDepthBuffer&&h&&j.buffers.depth.setReversed(!0),oe=new hT(A),H=new Lw,b=new jw(A,K,j,H,ae,Xe,oe),x=new sT(_),U=new cT(_),N=new xM(A),mt=new tT(A,N),W=new fT(A,N,oe,mt),X=new mT(A,W,N,oe),De=new pT(A,ae,b),de=new rT(H),me=new Pw(_,x,U,K,ae,mt,de),he=new iA(_,H),xe=new Iw,ze=new kw(K),He=new eT(_,x,U,j,X,p,l),be=new Ww(_,X,ae),B=new rA(A,oe,ae,j),Ee=new nT(A,K,oe),et=new dT(A,K,oe),oe.programs=me.programs,_.capabilities=ae,_.extensions=K,_.properties=H,_.renderLists=xe,_.shadowMap=be,_.state=j,_.info=oe}Te();const re=new tA(_,A);this.xr=re,this.getContext=function(){return A},this.getContextAttributes=function(){return A.getContextAttributes()},this.forceContextLoss=function(){const T=K.get("WEBGL_lose_context");T&&T.loseContext()},this.forceContextRestore=function(){const T=K.get("WEBGL_lose_context");T&&T.restoreContext()},this.getPixelRatio=function(){return G},this.setPixelRatio=function(T){T!==void 0&&(G=T,this.setSize(Q,ne,!1))},this.getSize=function(T){return T.set(Q,ne)},this.setSize=function(T,k,Y=!0){if(re.isPresenting){console.warn("THREE.WebGLRenderer: Can't change size while VR device is presenting.");return}Q=T,ne=k,n.width=Math.floor(T*G),n.height=Math.floor(k*G),Y===!0&&(n.style.width=T+"px",n.style.height=k+"px"),this.setViewport(0,0,T,k)},this.getDrawingBufferSize=function(T){return T.set(Q*G,ne*G).floor()},this.setDrawingBufferSize=function(T,k,Y){Q=T,ne=k,G=Y,n.width=Math.floor(T*Y),n.height=Math.floor(k*Y),this.setViewport(0,0,T,k)},this.getCurrentViewport=function(T){return T.copy(C)},this.getViewport=function(T){return T.copy(Le)},this.setViewport=function(T,k,Y,Z){T.isVector4?Le.set(T.x,T.y,T.z,T.w):Le.set(T,k,Y,Z),j.viewport(C.copy(Le).multiplyScalar(G).round())},this.getScissor=function(T){return T.copy(Be)},this.setScissor=function(T,k,Y,Z){T.isVector4?Be.set(T.x,T.y,T.z,T.w):Be.set(T,k,Y,Z),j.scissor(J.copy(Be).multiplyScalar(G).round())},this.getScissorTest=function(){return Je},this.setScissorTest=function(T){j.setScissorTest(Je=T)},this.setOpaqueSort=function(T){_e=T},this.setTransparentSort=function(T){Se=T},this.getClearColor=function(T){return T.copy(He.getClearColor())},this.setClearColor=function(){He.setClearColor.apply(He,arguments)},this.getClearAlpha=function(){return He.getClearAlpha()},this.setClearAlpha=function(){He.setClearAlpha.apply(He,arguments)},this.clear=function(T=!0,k=!0,Y=!0){let Z=0;if(T){let z=!1;if(I!==null){const ve=I.texture.format;z=ve===Vu||ve===Hu||ve===zu}if(z){const ve=I.texture.type,Re=ve===_i||ve===xr||ve===Js||ve===es||ve===Bu||ve===ku,Ie=He.getClearColor(),Ue=He.getClearAlpha(),$e=Ie.r,Ye=Ie.g,Oe=Ie.b;Re?(g[0]=$e,g[1]=Ye,g[2]=Oe,g[3]=Ue,A.clearBufferuiv(A.COLOR,0,g)):(v[0]=$e,v[1]=Ye,v[2]=Oe,v[3]=Ue,A.clearBufferiv(A.COLOR,0,v))}else Z|=A.COLOR_BUFFER_BIT}k&&(Z|=A.DEPTH_BUFFER_BIT),Y&&(Z|=A.STENCIL_BUFFER_BIT,this.state.buffers.stencil.setMask(4294967295)),A.clear(Z)},this.clearColor=function(){this.clear(!0,!1,!1)},this.clearDepth=function(){this.clear(!1,!0,!1)},this.clearStencil=function(){this.clear(!1,!1,!0)},this.dispose=function(){n.removeEventListener("webglcontextlost",ue,!1),n.removeEventListener("webglcontextrestored",Ce,!1),n.removeEventListener("webglcontextcreationerror",Ae,!1),xe.dispose(),ze.dispose(),H.dispose(),x.dispose(),U.dispose(),X.dispose(),mt.dispose(),B.dispose(),me.dispose(),re.dispose(),re.removeEventListener("sessionstart",nf),re.removeEventListener("sessionend",rf),Xi.stop()};function ue(T){T.preventDefault(),console.log("THREE.WebGLRenderer: Context Lost."),O=!0}function Ce(){console.log("THREE.WebGLRenderer: Context Restored."),O=!1;const T=oe.autoReset,k=be.enabled,Y=be.autoUpdate,Z=be.needsUpdate,z=be.type;Te(),oe.autoReset=T,be.enabled=k,be.autoUpdate=Y,be.needsUpdate=Z,be.type=z}function Ae(T){console.error("THREE.WebGLRenderer: A WebGL context could not be created. Reason: ",T.statusMessage)}function je(T){const k=T.target;k.removeEventListener("dispose",je),Mt(k)}function Mt(T){Gt(T),H.remove(T)}function Gt(T){const k=H.get(T).programs;k!==void 0&&(k.forEach(function(Y){me.releaseProgram(Y)}),T.isShaderMaterial&&me.releaseShaderCache(T))}this.renderBufferDirect=function(T,k,Y,Z,z,ve){k===null&&(k=w);const Re=z.isMesh&&z.matrixWorld.determinant()<0,Ie=Gg(T,k,Y,Z,z);j.setMaterial(Z,Re);let Ue=Y.index,$e=1;if(Z.wireframe===!0){if(Ue=W.getWireframeAttribute(Y),Ue===void 0)return;$e=2}const Ye=Y.drawRange,Oe=Y.attributes.position;let rt=Ye.start*$e,gt=(Ye.start+Ye.count)*$e;ve!==null&&(rt=Math.max(rt,ve.start*$e),gt=Math.min(gt,(ve.start+ve.count)*$e)),Ue!==null?(rt=Math.max(rt,0),gt=Math.min(gt,Ue.count)):Oe!=null&&(rt=Math.max(rt,0),gt=Math.min(gt,Oe.count));const vt=gt-rt;if(vt<0||vt===1/0)return;mt.setup(z,Z,Ie,Y,Ue);let Zt,at=Ee;if(Ue!==null&&(Zt=N.get(Ue),at=et,at.setIndex(Zt)),z.isMesh)Z.wireframe===!0?(j.setLineWidth(Z.wireframeLinewidth*V()),at.setMode(A.LINES)):at.setMode(A.TRIANGLES);else if(z.isLine){let Ne=Z.linewidth;Ne===void 0&&(Ne=1),j.setLineWidth(Ne*V()),z.isLineSegments?at.setMode(A.LINES):z.isLineLoop?at.setMode(A.LINE_LOOP):at.setMode(A.LINE_STRIP)}else z.isPoints?at.setMode(A.POINTS):z.isSprite&&at.setMode(A.TRIANGLES);if(z.isBatchedMesh)if(z._multiDrawInstances!==null)at.renderMultiDrawInstances(z._multiDrawStarts,z._multiDrawCounts,z._multiDrawCount,z._multiDrawInstances);else if(K.get("WEBGL_multi_draw"))at.renderMultiDraw(z._multiDrawStarts,z._multiDrawCounts,z._multiDrawCount);else{const Ne=z._multiDrawStarts,Yn=z._multiDrawCounts,lt=z._multiDrawCount,xn=Ue?N.get(Ue).bytesPerElement:1,Er=H.get(Z).currentProgram.getUniforms();for(let rn=0;rn<lt;rn++)Er.setValue(A,"_gl_DrawID",rn),at.render(Ne[rn]/xn,Yn[rn])}else if(z.isInstancedMesh)at.renderInstances(rt,vt,z.count);else if(Y.isInstancedBufferGeometry){const Ne=Y._maxInstanceCount!==void 0?Y._maxInstanceCount:1/0,Yn=Math.min(Y.instanceCount,Ne);at.renderInstances(rt,vt,Yn)}else at.render(rt,vt)};function ct(T,k,Y){T.transparent===!0&&T.side===ai&&T.forceSinglePass===!1?(T.side=tn,T.needsUpdate=!0,go(T,k,Y),T.side=Hi,T.needsUpdate=!0,go(T,k,Y),T.side=ai):go(T,k,Y)}this.compile=function(T,k,Y=null){Y===null&&(Y=T),d=ze.get(Y),d.init(k),y.push(d),Y.traverseVisible(function(z){z.isLight&&z.layers.test(k.layers)&&(d.pushLight(z),z.castShadow&&d.pushShadow(z))}),T!==Y&&T.traverseVisible(function(z){z.isLight&&z.layers.test(k.layers)&&(d.pushLight(z),z.castShadow&&d.pushShadow(z))}),d.setupLights();const Z=new Set;return T.traverse(function(z){if(!(z.isMesh||z.isPoints||z.isLine||z.isSprite))return;const ve=z.material;if(ve)if(Array.isArray(ve))for(let Re=0;Re<ve.length;Re++){const Ie=ve[Re];ct(Ie,Y,z),Z.add(Ie)}else ct(ve,Y,z),Z.add(ve)}),y.pop(),d=null,Z},this.compileAsync=function(T,k,Y=null){const Z=this.compile(T,k,Y);return new Promise(z=>{function ve(){if(Z.forEach(function(Re){H.get(Re).currentProgram.isReady()&&Z.delete(Re)}),Z.size===0){z(T);return}setTimeout(ve,10)}K.get("KHR_parallel_shader_compile")!==null?ve():setTimeout(ve,10)})};let vn=null;function jn(T){vn&&vn(T)}function nf(){Xi.stop()}function rf(){Xi.start()}const Xi=new _g;Xi.setAnimationLoop(jn),typeof self<"u"&&Xi.setContext(self),this.setAnimationLoop=function(T){vn=T,re.setAnimationLoop(T),T===null?Xi.stop():Xi.start()},re.addEventListener("sessionstart",nf),re.addEventListener("sessionend",rf),this.render=function(T,k){if(k!==void 0&&k.isCamera!==!0){console.error("THREE.WebGLRenderer.render: camera is not an instance of THREE.Camera.");return}if(O===!0)return;if(T.matrixWorldAutoUpdate===!0&&T.updateMatrixWorld(),k.parent===null&&k.matrixWorldAutoUpdate===!0&&k.updateMatrixWorld(),re.enabled===!0&&re.isPresenting===!0&&(re.cameraAutoUpdate===!0&&re.updateCamera(k),k=re.getCamera()),T.isScene===!0&&T.onBeforeRender(_,T,k,I),d=ze.get(T,y.length),d.init(k),y.push(d),Fe.multiplyMatrices(k.projectionMatrix,k.matrixWorldInverse),te.setFromProjectionMatrix(Fe),we=this.localClippingEnabled,pe=de.init(this.clippingPlanes,we),m=xe.get(T,S.length),m.init(),S.push(m),re.enabled===!0&&re.isPresenting===!0){const ve=_.xr.getDepthSensingMesh();ve!==null&&Za(ve,k,-1/0,_.sortObjects)}Za(T,k,0,_.sortObjects),m.finish(),_.sortObjects===!0&&m.sort(_e,Se),D=re.enabled===!1||re.isPresenting===!1||re.hasDepthSensing()===!1,D&&He.addToRenderList(m,T),this.info.render.frame++,pe===!0&&de.beginShadows();const Y=d.state.shadowsArray;be.render(Y,T,k),pe===!0&&de.endShadows(),this.info.autoReset===!0&&this.info.reset();const Z=m.opaque,z=m.transmissive;if(d.setupLights(),k.isArrayCamera){const ve=k.cameras;if(z.length>0)for(let Re=0,Ie=ve.length;Re<Ie;Re++){const Ue=ve[Re];of(Z,z,T,Ue)}D&&He.render(T);for(let Re=0,Ie=ve.length;Re<Ie;Re++){const Ue=ve[Re];sf(m,T,Ue,Ue.viewport)}}else z.length>0&&of(Z,z,T,k),D&&He.render(T),sf(m,T,k);I!==null&&(b.updateMultisampleRenderTarget(I),b.updateRenderTargetMipmap(I)),T.isScene===!0&&T.onAfterRender(_,T,k),mt.resetDefaultState(),E=-1,M=null,y.pop(),y.length>0?(d=y[y.length-1],pe===!0&&de.setGlobalState(_.clippingPlanes,d.state.camera)):d=null,S.pop(),S.length>0?m=S[S.length-1]:m=null};function Za(T,k,Y,Z){if(T.visible===!1)return;if(T.layers.test(k.layers)){if(T.isGroup)Y=T.renderOrder;else if(T.isLOD)T.autoUpdate===!0&&T.update(k);else if(T.isLight)d.pushLight(T),T.castShadow&&d.pushShadow(T);else if(T.isSprite){if(!T.frustumCulled||te.intersectsSprite(T)){Z&&Pe.setFromMatrixPosition(T.matrixWorld).applyMatrix4(Fe);const Re=X.update(T),Ie=T.material;Ie.visible&&m.push(T,Re,Ie,Y,Pe.z,null)}}else if((T.isMesh||T.isLine||T.isPoints)&&(!T.frustumCulled||te.intersectsObject(T))){const Re=X.update(T),Ie=T.material;if(Z&&(T.boundingSphere!==void 0?(T.boundingSphere===null&&T.computeBoundingSphere(),Pe.copy(T.boundingSphere.center)):(Re.boundingSphere===null&&Re.computeBoundingSphere(),Pe.copy(Re.boundingSphere.center)),Pe.applyMatrix4(T.matrixWorld).applyMatrix4(Fe)),Array.isArray(Ie)){const Ue=Re.groups;for(let $e=0,Ye=Ue.length;$e<Ye;$e++){const Oe=Ue[$e],rt=Ie[Oe.materialIndex];rt&&rt.visible&&m.push(T,Re,rt,Y,Pe.z,Oe)}}else Ie.visible&&m.push(T,Re,Ie,Y,Pe.z,null)}}const ve=T.children;for(let Re=0,Ie=ve.length;Re<Ie;Re++)Za(ve[Re],k,Y,Z)}function sf(T,k,Y,Z){const z=T.opaque,ve=T.transmissive,Re=T.transparent;d.setupLightsView(Y),pe===!0&&de.setGlobalState(_.clippingPlanes,Y),Z&&j.viewport(C.copy(Z)),z.length>0&&mo(z,k,Y),ve.length>0&&mo(ve,k,Y),Re.length>0&&mo(Re,k,Y),j.buffers.depth.setTest(!0),j.buffers.depth.setMask(!0),j.buffers.color.setMask(!0),j.setPolygonOffset(!1)}function of(T,k,Y,Z){if((Y.isScene===!0?Y.overrideMaterial:null)!==null)return;d.state.transmissionRenderTarget[Z.id]===void 0&&(d.state.transmissionRenderTarget[Z.id]=new yr(1,1,{generateMipmaps:!0,type:K.has("EXT_color_buffer_half_float")||K.has("EXT_color_buffer_float")?co:_i,minFilter:fr,samples:4,stencilBuffer:s,resolveDepthBuffer:!1,resolveStencilBuffer:!1,colorSpace:nt.workingColorSpace}));const ve=d.state.transmissionRenderTarget[Z.id],Re=Z.viewport||C;ve.setSize(Re.z,Re.w);const Ie=_.getRenderTarget();_.setRenderTarget(ve),_.getClearColor(le),ce=_.getClearAlpha(),ce<1&&_.setClearColor(16777215,.5),_.clear(),D&&He.render(Y);const Ue=_.toneMapping;_.toneMapping=Fi;const $e=Z.viewport;if(Z.viewport!==void 0&&(Z.viewport=void 0),d.setupLightsView(Z),pe===!0&&de.setGlobalState(_.clippingPlanes,Z),mo(T,Y,Z),b.updateMultisampleRenderTarget(ve),b.updateRenderTargetMipmap(ve),K.has("WEBGL_multisampled_render_to_texture")===!1){let Ye=!1;for(let Oe=0,rt=k.length;Oe<rt;Oe++){const gt=k[Oe],vt=gt.object,Zt=gt.geometry,at=gt.material,Ne=gt.group;if(at.side===ai&&vt.layers.test(Z.layers)){const Yn=at.side;at.side=tn,at.needsUpdate=!0,af(vt,Y,Z,Zt,at,Ne),at.side=Yn,at.needsUpdate=!0,Ye=!0}}Ye===!0&&(b.updateMultisampleRenderTarget(ve),b.updateRenderTargetMipmap(ve))}_.setRenderTarget(Ie),_.setClearColor(le,ce),$e!==void 0&&(Z.viewport=$e),_.toneMapping=Ue}function mo(T,k,Y){const Z=k.isScene===!0?k.overrideMaterial:null;for(let z=0,ve=T.length;z<ve;z++){const Re=T[z],Ie=Re.object,Ue=Re.geometry,$e=Z===null?Re.material:Z,Ye=Re.group;Ie.layers.test(Y.layers)&&af(Ie,k,Y,Ue,$e,Ye)}}function af(T,k,Y,Z,z,ve){T.onBeforeRender(_,k,Y,Z,z,ve),T.modelViewMatrix.multiplyMatrices(Y.matrixWorldInverse,T.matrixWorld),T.normalMatrix.getNormalMatrix(T.modelViewMatrix),z.onBeforeRender(_,k,Y,Z,T,ve),z.transparent===!0&&z.side===ai&&z.forceSinglePass===!1?(z.side=tn,z.needsUpdate=!0,_.renderBufferDirect(Y,k,Z,z,T,ve),z.side=Hi,z.needsUpdate=!0,_.renderBufferDirect(Y,k,Z,z,T,ve),z.side=ai):_.renderBufferDirect(Y,k,Z,z,T,ve),T.onAfterRender(_,k,Y,Z,z,ve)}function go(T,k,Y){k.isScene!==!0&&(k=w);const Z=H.get(T),z=d.state.lights,ve=d.state.shadowsArray,Re=z.state.version,Ie=me.getParameters(T,z.state,ve,k,Y),Ue=me.getProgramCacheKey(Ie);let $e=Z.programs;Z.environment=T.isMeshStandardMaterial?k.environment:null,Z.fog=k.fog,Z.envMap=(T.isMeshStandardMaterial?U:x).get(T.envMap||Z.environment),Z.envMapRotation=Z.environment!==null&&T.envMap===null?k.environmentRotation:T.envMapRotation,$e===void 0&&(T.addEventListener("dispose",je),$e=new Map,Z.programs=$e);let Ye=$e.get(Ue);if(Ye!==void 0){if(Z.currentProgram===Ye&&Z.lightsStateVersion===Re)return cf(T,Ie),Ye}else Ie.uniforms=me.getUniforms(T),T.onBeforeCompile(Ie,_),Ye=me.acquireProgram(Ie,Ue),$e.set(Ue,Ye),Z.uniforms=Ie.uniforms;const Oe=Z.uniforms;return(!T.isShaderMaterial&&!T.isRawShaderMaterial||T.clipping===!0)&&(Oe.clippingPlanes=de.uniform),cf(T,Ie),Z.needsLights=$g(T),Z.lightsStateVersion=Re,Z.needsLights&&(Oe.ambientLightColor.value=z.state.ambient,Oe.lightProbe.value=z.state.probe,Oe.directionalLights.value=z.state.directional,Oe.directionalLightShadows.value=z.state.directionalShadow,Oe.spotLights.value=z.state.spot,Oe.spotLightShadows.value=z.state.spotShadow,Oe.rectAreaLights.value=z.state.rectArea,Oe.ltc_1.value=z.state.rectAreaLTC1,Oe.ltc_2.value=z.state.rectAreaLTC2,Oe.pointLights.value=z.state.point,Oe.pointLightShadows.value=z.state.pointShadow,Oe.hemisphereLights.value=z.state.hemi,Oe.directionalShadowMap.value=z.state.directionalShadowMap,Oe.directionalShadowMatrix.value=z.state.directionalShadowMatrix,Oe.spotShadowMap.value=z.state.spotShadowMap,Oe.spotLightMatrix.value=z.state.spotLightMatrix,Oe.spotLightMap.value=z.state.spotLightMap,Oe.pointShadowMap.value=z.state.pointShadowMap,Oe.pointShadowMatrix.value=z.state.pointShadowMatrix),Z.currentProgram=Ye,Z.uniformsList=null,Ye}function lf(T){if(T.uniformsList===null){const k=T.currentProgram.getUniforms();T.uniformsList=fa.seqWithValue(k.seq,T.uniforms)}return T.uniformsList}function cf(T,k){const Y=H.get(T);Y.outputColorSpace=k.outputColorSpace,Y.batching=k.batching,Y.batchingColor=k.batchingColor,Y.instancing=k.instancing,Y.instancingColor=k.instancingColor,Y.instancingMorph=k.instancingMorph,Y.skinning=k.skinning,Y.morphTargets=k.morphTargets,Y.morphNormals=k.morphNormals,Y.morphColors=k.morphColors,Y.morphTargetsCount=k.morphTargetsCount,Y.numClippingPlanes=k.numClippingPlanes,Y.numIntersection=k.numClipIntersection,Y.vertexAlphas=k.vertexAlphas,Y.vertexTangents=k.vertexTangents,Y.toneMapping=k.toneMapping}function Gg(T,k,Y,Z,z){k.isScene!==!0&&(k=w),b.resetTextureUnits();const ve=k.fog,Re=Z.isMeshStandardMaterial?k.environment:null,Ie=I===null?_.outputColorSpace:I.isXRRenderTarget===!0?I.texture.colorSpace:cs,Ue=(Z.isMeshStandardMaterial?U:x).get(Z.envMap||Re),$e=Z.vertexColors===!0&&!!Y.attributes.color&&Y.attributes.color.itemSize===4,Ye=!!Y.attributes.tangent&&(!!Z.normalMap||Z.anisotropy>0),Oe=!!Y.morphAttributes.position,rt=!!Y.morphAttributes.normal,gt=!!Y.morphAttributes.color;let vt=Fi;Z.toneMapped&&(I===null||I.isXRRenderTarget===!0)&&(vt=_.toneMapping);const Zt=Y.morphAttributes.position||Y.morphAttributes.normal||Y.morphAttributes.color,at=Zt!==void 0?Zt.length:0,Ne=H.get(Z),Yn=d.state.lights;if(pe===!0&&(we===!0||T!==M)){const fn=T===M&&Z.id===E;de.setState(Z,T,fn)}let lt=!1;Z.version===Ne.__version?(Ne.needsLights&&Ne.lightsStateVersion!==Yn.state.version||Ne.outputColorSpace!==Ie||z.isBatchedMesh&&Ne.batching===!1||!z.isBatchedMesh&&Ne.batching===!0||z.isBatchedMesh&&Ne.batchingColor===!0&&z.colorTexture===null||z.isBatchedMesh&&Ne.batchingColor===!1&&z.colorTexture!==null||z.isInstancedMesh&&Ne.instancing===!1||!z.isInstancedMesh&&Ne.instancing===!0||z.isSkinnedMesh&&Ne.skinning===!1||!z.isSkinnedMesh&&Ne.skinning===!0||z.isInstancedMesh&&Ne.instancingColor===!0&&z.instanceColor===null||z.isInstancedMesh&&Ne.instancingColor===!1&&z.instanceColor!==null||z.isInstancedMesh&&Ne.instancingMorph===!0&&z.morphTexture===null||z.isInstancedMesh&&Ne.instancingMorph===!1&&z.morphTexture!==null||Ne.envMap!==Ue||Z.fog===!0&&Ne.fog!==ve||Ne.numClippingPlanes!==void 0&&(Ne.numClippingPlanes!==de.numPlanes||Ne.numIntersection!==de.numIntersection)||Ne.vertexAlphas!==$e||Ne.vertexTangents!==Ye||Ne.morphTargets!==Oe||Ne.morphNormals!==rt||Ne.morphColors!==gt||Ne.toneMapping!==vt||Ne.morphTargetsCount!==at)&&(lt=!0):(lt=!0,Ne.__version=Z.version);let xn=Ne.currentProgram;lt===!0&&(xn=go(Z,k,z));let Er=!1,rn=!1,ps=!1;const xt=xn.getUniforms(),Dn=Ne.uniforms;if(j.useProgram(xn.program)&&(Er=!0,rn=!0,ps=!0),Z.id!==E&&(E=Z.id,rn=!0),Er||M!==T){j.buffers.depth.getReversed()?(ye.copy(T.projectionMatrix),qS(ye),jS(ye),xt.setValue(A,"projectionMatrix",ye)):xt.setValue(A,"projectionMatrix",T.projectionMatrix),xt.setValue(A,"viewMatrix",T.matrixWorldInverse);const Ei=xt.map.cameraPosition;Ei!==void 0&&Ei.setValue(A,ke.setFromMatrixPosition(T.matrixWorld)),ae.logarithmicDepthBuffer&&xt.setValue(A,"logDepthBufFC",2/(Math.log(T.far+1)/Math.LN2)),(Z.isMeshPhongMaterial||Z.isMeshToonMaterial||Z.isMeshLambertMaterial||Z.isMeshBasicMaterial||Z.isMeshStandardMaterial||Z.isShaderMaterial)&&xt.setValue(A,"isOrthographic",T.isOrthographicCamera===!0),M!==T&&(M=T,rn=!0,ps=!0)}if(z.isSkinnedMesh){xt.setOptional(A,z,"bindMatrix"),xt.setOptional(A,z,"bindMatrixInverse");const fn=z.skeleton;fn&&(fn.boneTexture===null&&fn.computeBoneTexture(),xt.setValue(A,"boneTexture",fn.boneTexture,b))}z.isBatchedMesh&&(xt.setOptional(A,z,"batchingTexture"),xt.setValue(A,"batchingTexture",z._matricesTexture,b),xt.setOptional(A,z,"batchingIdTexture"),xt.setValue(A,"batchingIdTexture",z._indirectTexture,b),xt.setOptional(A,z,"batchingColorTexture"),z._colorsTexture!==null&&xt.setValue(A,"batchingColorTexture",z._colorsTexture,b));const ms=Y.morphAttributes;if((ms.position!==void 0||ms.normal!==void 0||ms.color!==void 0)&&De.update(z,Y,xn),(rn||Ne.receiveShadow!==z.receiveShadow)&&(Ne.receiveShadow=z.receiveShadow,xt.setValue(A,"receiveShadow",z.receiveShadow)),Z.isMeshGouraudMaterial&&Z.envMap!==null&&(Dn.envMap.value=Ue,Dn.flipEnvMap.value=Ue.isCubeTexture&&Ue.isRenderTargetTexture===!1?-1:1),Z.isMeshStandardMaterial&&Z.envMap===null&&k.environment!==null&&(Dn.envMapIntensity.value=k.environmentIntensity),rn&&(xt.setValue(A,"toneMappingExposure",_.toneMappingExposure),Ne.needsLights&&Wg(Dn,ps),ve&&Z.fog===!0&&he.refreshFogUniforms(Dn,ve),he.refreshMaterialUniforms(Dn,Z,G,ne,d.state.transmissionRenderTarget[T.id]),fa.upload(A,lf(Ne),Dn,b)),Z.isShaderMaterial&&Z.uniformsNeedUpdate===!0&&(fa.upload(A,lf(Ne),Dn,b),Z.uniformsNeedUpdate=!1),Z.isSpriteMaterial&&xt.setValue(A,"center",z.center),xt.setValue(A,"modelViewMatrix",z.modelViewMatrix),xt.setValue(A,"normalMatrix",z.normalMatrix),xt.setValue(A,"modelMatrix",z.matrixWorld),Z.isShaderMaterial||Z.isRawShaderMaterial){const fn=Z.uniformsGroups;for(let Ei=0,bi=fn.length;Ei<bi;Ei++){const uf=fn[Ei];B.update(uf,xn),B.bind(uf,xn)}}return xn}function Wg(T,k){T.ambientLightColor.needsUpdate=k,T.lightProbe.needsUpdate=k,T.directionalLights.needsUpdate=k,T.directionalLightShadows.needsUpdate=k,T.pointLights.needsUpdate=k,T.pointLightShadows.needsUpdate=k,T.spotLights.needsUpdate=k,T.spotLightShadows.needsUpdate=k,T.rectAreaLights.needsUpdate=k,T.hemisphereLights.needsUpdate=k}function $g(T){return T.isMeshLambertMaterial||T.isMeshToonMaterial||T.isMeshPhongMaterial||T.isMeshStandardMaterial||T.isShadowMaterial||T.isShaderMaterial&&T.lights===!0}this.getActiveCubeFace=function(){return R},this.getActiveMipmapLevel=function(){return L},this.getRenderTarget=function(){return I},this.setRenderTargetTextures=function(T,k,Y){H.get(T.texture).__webglTexture=k,H.get(T.depthTexture).__webglTexture=Y;const Z=H.get(T);Z.__hasExternalTextures=!0,Z.__autoAllocateDepthBuffer=Y===void 0,Z.__autoAllocateDepthBuffer||K.has("WEBGL_multisampled_render_to_texture")===!0&&(console.warn("THREE.WebGLRenderer: Render-to-texture extension was disabled because an external texture was provided"),Z.__useRenderToTexture=!1)},this.setRenderTargetFramebuffer=function(T,k){const Y=H.get(T);Y.__webglFramebuffer=k,Y.__useDefaultFramebuffer=k===void 0},this.setRenderTarget=function(T,k=0,Y=0){I=T,R=k,L=Y;let Z=!0,z=null,ve=!1,Re=!1;if(T){const Ue=H.get(T);if(Ue.__useDefaultFramebuffer!==void 0)j.bindFramebuffer(A.FRAMEBUFFER,null),Z=!1;else if(Ue.__webglFramebuffer===void 0)b.setupRenderTarget(T);else if(Ue.__hasExternalTextures)b.rebindTextures(T,H.get(T.texture).__webglTexture,H.get(T.depthTexture).__webglTexture);else if(T.depthBuffer){const Oe=T.depthTexture;if(Ue.__boundDepthTexture!==Oe){if(Oe!==null&&H.has(Oe)&&(T.width!==Oe.image.width||T.height!==Oe.image.height))throw new Error("WebGLRenderTarget: Attached DepthTexture is initialized to the incorrect size.");b.setupDepthRenderbuffer(T)}}const $e=T.texture;($e.isData3DTexture||$e.isDataArrayTexture||$e.isCompressedArrayTexture)&&(Re=!0);const Ye=H.get(T).__webglFramebuffer;T.isWebGLCubeRenderTarget?(Array.isArray(Ye[k])?z=Ye[k][Y]:z=Ye[k],ve=!0):T.samples>0&&b.useMultisampledRTT(T)===!1?z=H.get(T).__webglMultisampledFramebuffer:Array.isArray(Ye)?z=Ye[Y]:z=Ye,C.copy(T.viewport),J.copy(T.scissor),$=T.scissorTest}else C.copy(Le).multiplyScalar(G).floor(),J.copy(Be).multiplyScalar(G).floor(),$=Je;if(j.bindFramebuffer(A.FRAMEBUFFER,z)&&Z&&j.drawBuffers(T,z),j.viewport(C),j.scissor(J),j.setScissorTest($),ve){const Ue=H.get(T.texture);A.framebufferTexture2D(A.FRAMEBUFFER,A.COLOR_ATTACHMENT0,A.TEXTURE_CUBE_MAP_POSITIVE_X+k,Ue.__webglTexture,Y)}else if(Re){const Ue=H.get(T.texture),$e=k||0;A.framebufferTextureLayer(A.FRAMEBUFFER,A.COLOR_ATTACHMENT0,Ue.__webglTexture,Y||0,$e)}E=-1},this.readRenderTargetPixels=function(T,k,Y,Z,z,ve,Re){if(!(T&&T.isWebGLRenderTarget)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");return}let Ie=H.get(T).__webglFramebuffer;if(T.isWebGLCubeRenderTarget&&Re!==void 0&&(Ie=Ie[Re]),Ie){j.bindFramebuffer(A.FRAMEBUFFER,Ie);try{const Ue=T.texture,$e=Ue.format,Ye=Ue.type;if(!ae.textureFormatReadable($e)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in RGBA or implementation defined format.");return}if(!ae.textureTypeReadable(Ye)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in UnsignedByteType or implementation defined type.");return}k>=0&&k<=T.width-Z&&Y>=0&&Y<=T.height-z&&A.readPixels(k,Y,Z,z,Xe.convert($e),Xe.convert(Ye),ve)}finally{const Ue=I!==null?H.get(I).__webglFramebuffer:null;j.bindFramebuffer(A.FRAMEBUFFER,Ue)}}},this.readRenderTargetPixelsAsync=async function(T,k,Y,Z,z,ve,Re){if(!(T&&T.isWebGLRenderTarget))throw new Error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");let Ie=H.get(T).__webglFramebuffer;if(T.isWebGLCubeRenderTarget&&Re!==void 0&&(Ie=Ie[Re]),Ie){const Ue=T.texture,$e=Ue.format,Ye=Ue.type;if(!ae.textureFormatReadable($e))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in RGBA or implementation defined format.");if(!ae.textureTypeReadable(Ye))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in UnsignedByteType or implementation defined type.");if(k>=0&&k<=T.width-Z&&Y>=0&&Y<=T.height-z){j.bindFramebuffer(A.FRAMEBUFFER,Ie);const Oe=A.createBuffer();A.bindBuffer(A.PIXEL_PACK_BUFFER,Oe),A.bufferData(A.PIXEL_PACK_BUFFER,ve.byteLength,A.STREAM_READ),A.readPixels(k,Y,Z,z,Xe.convert($e),Xe.convert(Ye),0);const rt=I!==null?H.get(I).__webglFramebuffer:null;j.bindFramebuffer(A.FRAMEBUFFER,rt);const gt=A.fenceSync(A.SYNC_GPU_COMMANDS_COMPLETE,0);return A.flush(),await XS(A,gt,4),A.bindBuffer(A.PIXEL_PACK_BUFFER,Oe),A.getBufferSubData(A.PIXEL_PACK_BUFFER,0,ve),A.deleteBuffer(Oe),A.deleteSync(gt),ve}else throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: requested read bounds are out of range.")}},this.copyFramebufferToTexture=function(T,k=null,Y=0){T.isTexture!==!0&&(Ds("WebGLRenderer: copyFramebufferToTexture function signature has changed."),k=arguments[0]||null,T=arguments[1]);const Z=Math.pow(2,-Y),z=Math.floor(T.image.width*Z),ve=Math.floor(T.image.height*Z),Re=k!==null?k.x:0,Ie=k!==null?k.y:0;b.setTexture2D(T,0),A.copyTexSubImage2D(A.TEXTURE_2D,Y,0,0,Re,Ie,z,ve),j.unbindTexture()},this.copyTextureToTexture=function(T,k,Y=null,Z=null,z=0){T.isTexture!==!0&&(Ds("WebGLRenderer: copyTextureToTexture function signature has changed."),Z=arguments[0]||null,T=arguments[1],k=arguments[2],z=arguments[3]||0,Y=null);let ve,Re,Ie,Ue,$e,Ye,Oe,rt,gt;const vt=T.isCompressedTexture?T.mipmaps[z]:T.image;Y!==null?(ve=Y.max.x-Y.min.x,Re=Y.max.y-Y.min.y,Ie=Y.isBox3?Y.max.z-Y.min.z:1,Ue=Y.min.x,$e=Y.min.y,Ye=Y.isBox3?Y.min.z:0):(ve=vt.width,Re=vt.height,Ie=vt.depth||1,Ue=0,$e=0,Ye=0),Z!==null?(Oe=Z.x,rt=Z.y,gt=Z.z):(Oe=0,rt=0,gt=0);const Zt=Xe.convert(k.format),at=Xe.convert(k.type);let Ne;k.isData3DTexture?(b.setTexture3D(k,0),Ne=A.TEXTURE_3D):k.isDataArrayTexture||k.isCompressedArrayTexture?(b.setTexture2DArray(k,0),Ne=A.TEXTURE_2D_ARRAY):(b.setTexture2D(k,0),Ne=A.TEXTURE_2D),A.pixelStorei(A.UNPACK_FLIP_Y_WEBGL,k.flipY),A.pixelStorei(A.UNPACK_PREMULTIPLY_ALPHA_WEBGL,k.premultiplyAlpha),A.pixelStorei(A.UNPACK_ALIGNMENT,k.unpackAlignment);const Yn=A.getParameter(A.UNPACK_ROW_LENGTH),lt=A.getParameter(A.UNPACK_IMAGE_HEIGHT),xn=A.getParameter(A.UNPACK_SKIP_PIXELS),Er=A.getParameter(A.UNPACK_SKIP_ROWS),rn=A.getParameter(A.UNPACK_SKIP_IMAGES);A.pixelStorei(A.UNPACK_ROW_LENGTH,vt.width),A.pixelStorei(A.UNPACK_IMAGE_HEIGHT,vt.height),A.pixelStorei(A.UNPACK_SKIP_PIXELS,Ue),A.pixelStorei(A.UNPACK_SKIP_ROWS,$e),A.pixelStorei(A.UNPACK_SKIP_IMAGES,Ye);const ps=T.isDataArrayTexture||T.isData3DTexture,xt=k.isDataArrayTexture||k.isData3DTexture;if(T.isRenderTargetTexture||T.isDepthTexture){const Dn=H.get(T),ms=H.get(k),fn=H.get(Dn.__renderTarget),Ei=H.get(ms.__renderTarget);j.bindFramebuffer(A.READ_FRAMEBUFFER,fn.__webglFramebuffer),j.bindFramebuffer(A.DRAW_FRAMEBUFFER,Ei.__webglFramebuffer);for(let bi=0;bi<Ie;bi++)ps&&A.framebufferTextureLayer(A.READ_FRAMEBUFFER,A.COLOR_ATTACHMENT0,H.get(T).__webglTexture,z,Ye+bi),T.isDepthTexture?(xt&&A.framebufferTextureLayer(A.DRAW_FRAMEBUFFER,A.COLOR_ATTACHMENT0,H.get(k).__webglTexture,z,gt+bi),A.blitFramebuffer(Ue,$e,ve,Re,Oe,rt,ve,Re,A.DEPTH_BUFFER_BIT,A.NEAREST)):xt?A.copyTexSubImage3D(Ne,z,Oe,rt,gt+bi,Ue,$e,ve,Re):A.copyTexSubImage2D(Ne,z,Oe,rt,gt+bi,Ue,$e,ve,Re);j.bindFramebuffer(A.READ_FRAMEBUFFER,null),j.bindFramebuffer(A.DRAW_FRAMEBUFFER,null)}else xt?T.isDataTexture||T.isData3DTexture?A.texSubImage3D(Ne,z,Oe,rt,gt,ve,Re,Ie,Zt,at,vt.data):k.isCompressedArrayTexture?A.compressedTexSubImage3D(Ne,z,Oe,rt,gt,ve,Re,Ie,Zt,vt.data):A.texSubImage3D(Ne,z,Oe,rt,gt,ve,Re,Ie,Zt,at,vt):T.isDataTexture?A.texSubImage2D(A.TEXTURE_2D,z,Oe,rt,ve,Re,Zt,at,vt.data):T.isCompressedTexture?A.compressedTexSubImage2D(A.TEXTURE_2D,z,Oe,rt,vt.width,vt.height,Zt,vt.data):A.texSubImage2D(A.TEXTURE_2D,z,Oe,rt,ve,Re,Zt,at,vt);A.pixelStorei(A.UNPACK_ROW_LENGTH,Yn),A.pixelStorei(A.UNPACK_IMAGE_HEIGHT,lt),A.pixelStorei(A.UNPACK_SKIP_PIXELS,xn),A.pixelStorei(A.UNPACK_SKIP_ROWS,Er),A.pixelStorei(A.UNPACK_SKIP_IMAGES,rn),z===0&&k.generateMipmaps&&A.generateMipmap(Ne),j.unbindTexture()},this.copyTextureToTexture3D=function(T,k,Y=null,Z=null,z=0){return T.isTexture!==!0&&(Ds("WebGLRenderer: copyTextureToTexture3D function signature has changed."),Y=arguments[0]||null,Z=arguments[1]||null,T=arguments[2],k=arguments[3],z=arguments[4]||0),Ds('WebGLRenderer: copyTextureToTexture3D function has been deprecated. Use "copyTextureToTexture" instead.'),this.copyTextureToTexture(T,k,Y,Z,z)},this.initRenderTarget=function(T){H.get(T).__webglFramebuffer===void 0&&b.setupRenderTarget(T)},this.initTexture=function(T){T.isCubeTexture?b.setTextureCube(T,0):T.isData3DTexture?b.setTexture3D(T,0):T.isDataArrayTexture||T.isCompressedArrayTexture?b.setTexture2DArray(T,0):b.setTexture2D(T,0),j.unbindTexture()},this.resetState=function(){R=0,L=0,I=null,j.reset(),mt.reset()},typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}get coordinateSystem(){return ci}get outputColorSpace(){return this._outputColorSpace}set outputColorSpace(e){this._outputColorSpace=e;const n=this.getContext();n.drawingBufferColorspace=nt._getDrawingBufferColorSpace(e),n.unpackColorSpace=nt._getUnpackColorSpace()}}class oA extends cn{constructor(){super(),this.isScene=!0,this.type="Scene",this.background=null,this.environment=null,this.fog=null,this.backgroundBlurriness=0,this.backgroundIntensity=1,this.backgroundRotation=new vi,this.environmentIntensity=1,this.environmentRotation=new vi,this.overrideMaterial=null,typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}copy(e,n){return super.copy(e,n),e.background!==null&&(this.background=e.background.clone()),e.environment!==null&&(this.environment=e.environment.clone()),e.fog!==null&&(this.fog=e.fog.clone()),this.backgroundBlurriness=e.backgroundBlurriness,this.backgroundIntensity=e.backgroundIntensity,this.backgroundRotation.copy(e.backgroundRotation),this.environmentIntensity=e.environmentIntensity,this.environmentRotation.copy(e.environmentRotation),e.overrideMaterial!==null&&(this.overrideMaterial=e.overrideMaterial.clone()),this.matrixAutoUpdate=e.matrixAutoUpdate,this}toJSON(e){const n=super.toJSON(e);return this.fog!==null&&(n.object.fog=this.fog.toJSON()),this.backgroundBlurriness>0&&(n.object.backgroundBlurriness=this.backgroundBlurriness),this.backgroundIntensity!==1&&(n.object.backgroundIntensity=this.backgroundIntensity),n.object.backgroundRotation=this.backgroundRotation.toArray(),this.environmentIntensity!==1&&(n.object.environmentIntensity=this.environmentIntensity),n.object.environmentRotation=this.environmentRotation.toArray(),n}}class Xu extends $i{constructor(e=1,n=.4,i=64,r=8,s=2,o=3){super(),this.type="TorusKnotGeometry",this.parameters={radius:e,tube:n,tubularSegments:i,radialSegments:r,p:s,q:o},i=Math.floor(i),r=Math.floor(r);const a=[],l=[],c=[],u=[],f=new q,h=new q,p=new q,g=new q,v=new q,m=new q,d=new q;for(let y=0;y<=i;++y){const _=y/i*s*Math.PI*2;S(_,s,o,e,p),S(_+.01,s,o,e,g),m.subVectors(g,p),d.addVectors(g,p),v.crossVectors(m,d),d.crossVectors(v,m),v.normalize(),d.normalize();for(let O=0;O<=r;++O){const R=O/r*Math.PI*2,L=-n*Math.cos(R),I=n*Math.sin(R);f.x=p.x+(L*d.x+I*v.x),f.y=p.y+(L*d.y+I*v.y),f.z=p.z+(L*d.z+I*v.z),l.push(f.x,f.y,f.z),h.subVectors(f,p).normalize(),c.push(h.x,h.y,h.z),u.push(y/i),u.push(O/r)}}for(let y=1;y<=i;y++)for(let _=1;_<=r;_++){const O=(r+1)*(y-1)+(_-1),R=(r+1)*y+(_-1),L=(r+1)*y+_,I=(r+1)*(y-1)+_;a.push(O,R,I),a.push(R,L,I)}this.setIndex(a),this.setAttribute("position",new Gn(l,3)),this.setAttribute("normal",new Gn(c,3)),this.setAttribute("uv",new Gn(u,2));function S(y,_,O,R,L){const I=Math.cos(y),E=Math.sin(y),M=O/_*y,C=Math.cos(M);L.x=R*(2+C)*.5*I,L.y=R*(2+C)*E*.5,L.z=R*Math.sin(M)*.5}}copy(e){return super.copy(e),this.parameters=Object.assign({},e.parameters),this}static fromJSON(e){return new Xu(e.radius,e.tube,e.tubularSegments,e.radialSegments,e.p,e.q)}}typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("register",{detail:{revision:Nu}}));typeof window<"u"&&(window.__THREE__?console.warn("WARNING: Multiple instances of Three.js being imported."):window.__THREE__=Nu);const aA=["id","title"],lA=["id"],cA=["id"],Dt=Vt({__name:"RaPillBadge",props:{label:{},tone:{default:"neutral"},title:{default:""},pillId:{default:void 0},dotId:{default:void 0},labelId:{default:void 0}},setup(t){return(e,n)=>(ee(),se("span",{id:t.pillId,class:Rt(["ra-pill",`is-${t.tone}`]),title:t.title},[F("span",{id:t.dotId,class:"ra-pill__dot"},null,8,lA),F("span",{id:t.labelId},fe(t.label),9,cA)],10,aA))}}),uA={class:"ra-ctrl-stack"},fA={class:"ra-deck-hero"},dA={class:"ra-flex-row",style:{"margin-top":"10px"}},hA={class:"ra-deck-grid"},pA=["onClick"],mA={class:"ra-flex-row",style:{"justify-content":"space-between"}},gA={class:"ra-text-dim"},_A={class:"ra-deck-progress"},vA=Vt({__name:"PageMain",props:{phases:{},metadata:{}},emits:["navigate"],setup(t,{emit:e}){const n=e,i=Lt(null);let r=null,s=0;return ro(()=>{try{const o=i.value;if(!o)return;const a=new oA,l=new mn(45,220/90,.1,100);l.position.z=5,r=new sA({alpha:!0,antialias:!0}),r.setSize(220,90),o.appendChild(r.domElement);const c=new zn(new Xu(1.1,.28,64,12),new Wu({color:6189796,wireframe:!0}));a.add(c);const u=()=>{r&&(c.rotation.y+=.01,c.rotation.x+=.006,r.render(a,l),s=requestAnimationFrame(u))};s=requestAnimationFrame(u)}catch{}}),Ua(()=>{s&&cancelAnimationFrame(s),r==null||r.dispose()}),(o,a)=>(ee(),se("div",uA,[F("section",fA,[F("div",null,[a[0]||(a[0]=F("h2",null,"ResonantAudio — 5-Phase Architecture & Planning Hub",-1)),a[1]||(a[1]=F("p",{class:"ra-text-dim"}," Live AST-synchronized documentation deck tracking Phases, 21 Milestones, Class UML, Function Flowcharts, and Module Data Flows. ",-1)),F("div",dA,[it(Ve(Dt),{label:`${t.metadata.phase_count} Phases`,tone:"accent"},null,8,["label"]),it(Ve(Dt),{label:`${t.metadata.milestone_count} Milestones`,tone:"ok"},null,8,["label"]),it(Ve(Dt),{label:`${t.metadata.class_count} AST Classes`,tone:"neutral"},null,8,["label"]),it(Ve(Dt),{label:`${t.metadata.module_count} Modules`,tone:"neutral"},null,8,["label"]),it(Ve(Dt),{label:`${t.metadata.edge_count} UML Edges`,tone:"neutral"},null,8,["label"])])]),F("div",{ref_key:"threeMount",ref:i},null,512)]),F("section",hA,[(ee(!0),se(Ge,null,Qe(t.phases,l=>(ee(),se("article",{key:l.id,class:"ra-deck-card is-clickable",onClick:c=>n("navigate",{page:"phase",p:l.id})},[F("div",mA,[F("strong",null,"Phase "+fe(l.number),1),it(Ve(Dt),{label:`${l.done_count} / ${l.total_count} Done`,tone:l.done_count===l.total_count&&l.total_count>0?"ok":l.done_count>0?"warn":"neutral"},null,8,["label","tone"])]),F("h3",null,fe(l.title),1),F("p",gA,fe(l.goal),1),F("div",_A,[F("div",{class:"ra-deck-progress__bar",style:ss({width:`${l.total_count?l.done_count/l.total_count*100:0}%`})},null,4)])],8,pA))),128))])]))}});let Kl=null;const _h=new Map;function xA(){return Kl||(Kl=Va.get("./deck_data/plans/index.json").catch(()=>({schema:1,plans:[]}))),Kl}async function yA(t){const e=_h.get(t);if(e)return e;const n=await Va.get(`./deck_data/${t}`);return _h.set(t,n),n}async function SA(t){const n=(await xA()).plans.filter(o=>o.milestone_id===t),i=await Promise.allSettled(n.map(o=>yA(o.file))),r=[],s=[];return i.forEach((o,a)=>{o.status==="fulfilled"?r.push(o.value):s.push(n[a].file)}),{docs:r,failed:s}}const MA={class:"ra-deck-card ra-plan-card"},EA={class:"ra-flex-row",style:{"justify-content":"space-between"}},bA={class:"ra-flex-row"},TA={class:"ra-plan-mono"},wA={class:"ra-text-dim"},AA={key:0,class:"ra-plan-attr-list"},RA={class:"ra-plan-mono"},CA={key:1,class:"ra-plan-table"},PA={class:"ra-plan-mono"},LA={class:"ra-plan-mono"},DA=Vt({__name:"PlanClassCard",props:{cls:{},codeClassId:{}},emits:["open-uml"],setup(t,{emit:e}){const n=e;return(i,r)=>(ee(),se("article",MA,[F("div",EA,[F("strong",null,fe(t.cls.name),1),F("div",bA,[it(Ve(Dt),{label:t.cls.stereotype,tone:"accent"},null,8,["label"]),it(Ve(Dt),{label:t.cls.change,tone:t.cls.change==="new"?"ok":t.cls.change==="edit"?"warn":"neutral"},null,8,["label","tone"]),t.codeClassId!==void 0?(ee(),se("button",{key:0,type:"button",class:"ra-btn ra-btn--sm",onClick:r[0]||(r[0]=s=>n("open-uml",t.codeClassId))},"✓ In code → UML")):Ut("",!0)])]),F("code",TA,fe(t.cls.module),1),F("p",wA,fe(t.cls.doc),1),t.cls.attributes.length?(ee(),se("ul",AA,[(ee(!0),se(Ge,null,Qe(t.cls.attributes,(s,o)=>(ee(),se("li",{key:o},[F("code",RA,fe(s),1)]))),128))])):Ut("",!0),t.cls.methods.length?(ee(),se("table",CA,[r[1]||(r[1]=F("thead",null,[F("tr",null,[F("th",null,"Method"),F("th",null,"Signature"),F("th",null,"Purpose")])],-1)),F("tbody",null,[(ee(!0),se(Ge,null,Qe(t.cls.methods,s=>(ee(),se("tr",{key:s.name},[F("td",null,[F("code",PA,fe(s.name),1)]),F("td",null,[F("code",LA,fe(s.signature),1)]),F("td",null,fe(s.doc),1)]))),128))])])):Ut("",!0)]))}}),vh=["dsp_core","dsp_math","dsp_output_controls","dsp_nodes","dsp_graph","config","api","webapp","tools","tests"],Zl=250,$o=90,Xo=24,IA=40,UA=15,Jl=4,OA=16,NA=6,xh={new:0,edit:1,existing:2};function FA(t){const e=t.methods.map(r=>`${r.name}()`),n=e.length>0?e:t.attributes.map(r=>r.split(":")[0]??r),i=n.slice(0,Jl);return n.length>Jl&&i.push(`+${n.length-Jl} more`),i}function yh(t){const e=vh.indexOf(t);return e>=0?e:vh.length}function BA(t,e){const i=[...new Set(t.map(l=>l.layer))].sort((l,c)=>yh(l)-yh(c)).map((l,c)=>({layer:l,x:Xo+c*(Zl+$o)})),r=new Map;let s=0;for(const l of i){const c=t.filter(f=>f.layer===l.layer).sort((f,h)=>(xh[f.change]??3)-(xh[h.change]??3)||f.name.localeCompare(h.name));let u=Xo+26;for(const f of c){const h=FA(f),p=IA+h.length*UA+8;r.set(f.name,{cls:f,x:l.x,y:u,w:Zl,h:p,lines:h}),u+=p+OA}s=Math.max(s,u)}const o=[];e.forEach((l,c)=>{const u=r.get(l.src),f=r.get(l.dst);if(!u||!f)return;const h=c%8*NA,p=u.y+u.h/2,g=f.y+f.h/2;let v,m;if(f.x>u.x){const d=u.x+u.w,S=d+$o/2-20+h;v=`M${d},${p} H${S} V${g} H${f.x}`,m=S+4}else if(f.x<u.x){const d=u.x,S=d-$o/2+20-h;v=`M${d},${p} H${S} V${g} H${f.x+f.w}`,m=S+4}else{const d=u.x+u.w,S=d+18+h;v=`M${d},${p} H${S} V${g} H${f.x+f.w}`,m=S+4}o.push({rel:l,d:v,labelX:m,labelY:(p+g)/2,kind:l.kind})});const a=Xo*2+i.length*Zl+Math.max(0,i.length-1)*$o+40;return{boxes:[...r.values()],edges:o,columns:i,width:a,height:s+Xo}}const kA={class:"ra-plan-diagram"},zA=["viewBox","width","height"],HA=["x"],VA=["d","marker-end","marker-start"],GA=["x","y"],WA=["onClick"],$A=["x","y","width","height"],XA=["x","y"],qA=["x","y"],jA=["x","y"],YA=Vt({__name:"PlanClassDiagram",props:{classes:{},relations:{},selected:{},inCode:{}},emits:["select"],setup(t,{emit:e}){const n=t,i=e,r=ot(()=>BA(n.classes,n.relations));function s(a){if(a==="inherits"||a==="implements")return"url(#ra-plan-tri)";if(a==="uses")return"url(#ra-plan-arrow)"}function o(a,l){return n.selected!==void 0&&(n.selected===a||n.selected===l)}return(a,l)=>(ee(),se("div",kA,[(ee(),se("svg",{viewBox:`0 0 ${r.value.width} ${r.value.height}`,width:r.value.width,height:r.value.height},[l[0]||(l[0]=sm('<defs><marker id="ra-plan-tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto"><path d="M1,1 L11,6 L1,11 Z" class="ra-plan-marker-hollow"></path></marker><marker id="ra-plan-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto"><path d="M1,1 L11,6 L1,11" class="ra-plan-marker-open"></path></marker><marker id="ra-plan-diamond" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="14" markerHeight="10" orient="auto"><path d="M1,5 L8,1 L15,5 L8,9 Z" class="ra-plan-marker-solid"></path></marker></defs>',1)),(ee(!0),se(Ge,null,Qe(r.value.columns,c=>(ee(),se("text",{key:c.layer,x:c.x,y:"22",class:"ra-plan-col-label"},fe(c.layer),9,HA))),128)),(ee(!0),se(Ge,null,Qe(r.value.edges,(c,u)=>(ee(),se("g",{key:u,class:Rt(["ra-plan-edge",`is-${c.kind}`,{"is-active":o(c.rel.src,c.rel.dst)}])},[F("path",{d:c.d,"marker-end":s(c.kind),"marker-start":c.kind==="composes"?"url(#ra-plan-diamond)":void 0},null,8,VA),c.rel.label?(ee(),se("text",{key:0,x:c.labelX,y:c.labelY,class:"ra-plan-edge-label"},fe(c.rel.label),9,GA)):Ut("",!0)],2))),128)),(ee(!0),se(Ge,null,Qe(r.value.boxes,c=>(ee(),se("g",{key:c.cls.name,class:Rt(["ra-plan-box",`is-${c.cls.change}`,{"is-selected":t.selected===c.cls.name}]),onClick:u=>i("select",c.cls.name)},[F("rect",{x:c.x,y:c.y,width:c.w,height:c.h,rx:"6"},null,8,$A),F("text",{x:c.x+10,y:c.y+17,class:"ra-plan-box-name"},fe(c.cls.name),9,XA),F("text",{x:c.x+10,y:c.y+32,class:"ra-plan-box-meta"}," «"+fe(c.cls.stereotype)+"» · "+fe(c.cls.change)+fe(t.inCode.has(c.cls.name)?" · ✓ in code":""),9,qA),(ee(!0),se(Ge,null,Qe(c.lines,(u,f)=>(ee(),se("text",{key:f,x:c.x+10,y:c.y+52+f*15,class:"ra-plan-box-line"},fe(u),9,jA))),128))],10,WA))),128))],8,zA))]))}}),KA={class:"ra-plan-diagram"},ZA=["viewBox","width","height"],JA=["x","width"],QA=["x"],eR=["x1","x2","y2"],tR=["d"],nR=["x","y"],iR=["x","y"],Rs=200,Sh=46,Mh=46,rR=Vt({__name:"PlanSequenceSvg",props:{sequence:{}},setup(t){const e=t,n=ot(()=>{const o=new Map;return e.sequence.participants.forEach((a,l)=>o.set(a,30+l*Rs+Rs/2)),o}),i=ot(()=>60+e.sequence.participants.length*Rs),r=ot(()=>Sh+(e.sequence.messages.length+1)*Mh),s=ot(()=>e.sequence.messages.map((o,a)=>{const l=n.value.get(o.from)??0,c=n.value.get(o.to)??0,u=Sh+24+a*Mh,f=l===c,h=f?`M${l},${u} h40 v14 h-38`:`M${l},${u} H${c+(c>l?-4:4)}`,p=f?l+46:Math.min(l,c)+8;return{msg:o,d:h,textX:p,y:u,self:f}}));return(o,a)=>(ee(),se("div",KA,[(ee(),se("svg",{viewBox:`0 0 ${i.value} ${r.value}`,width:i.value,height:r.value},[a[0]||(a[0]=F("defs",null,[F("marker",{id:"ra-plan-seq-arrow",viewBox:"0 0 10 10",refX:"9",refY:"5",markerWidth:"8",markerHeight:"8",orient:"auto"},[F("path",{d:"M0,0 L10,5 L0,10 Z",class:"ra-plan-marker-solid"})])],-1)),(ee(!0),se(Ge,null,Qe(t.sequence.participants,l=>(ee(),se("g",{key:l},[F("rect",{x:(n.value.get(l)??0)-Rs/2+8,y:"6",width:Rs-16,height:"28",rx:"5",class:"ra-plan-lane-head"},null,8,JA),F("text",{x:n.value.get(l)??0,y:"24","text-anchor":"middle",class:"ra-plan-box-meta"},fe(l),9,QA),F("line",{x1:n.value.get(l)??0,y1:"34",x2:n.value.get(l)??0,y2:r.value-6,class:"ra-plan-lifeline"},null,8,eR)]))),128)),(ee(!0),se(Ge,null,Qe(s.value,(l,c)=>(ee(),se("g",{key:c,class:"ra-plan-msg"},[F("path",{d:l.d,"marker-end":"url(#ra-plan-seq-arrow)"},null,8,tR),F("text",{x:l.textX,y:l.y-6,class:"ra-plan-msg-text"},fe(c+1)+". "+fe(l.msg.text),9,nR),l.msg.note?(ee(),se("text",{key:0,x:l.textX,y:l.y+(l.self?28:14),class:"ra-plan-edge-label"},fe(l.msg.note),9,iR)):Ut("",!0)]))),128))],8,ZA))]))}}),sR={class:"ra-plan-steps"},oR=["onClick"],aR={class:"ra-flex-row",style:{"justify-content":"space-between"}},lR={class:"ra-flex-row"},cR={class:"ra-plan-attr-list"},uR={class:"ra-plan-mono"},fR={key:0,class:"ra-plan-chip-row"},dR={class:"ra-plan-mono ra-text-dim"},hR=Vt({__name:"PlanStepList",props:{steps:{},activeStep:{},done:{type:Boolean}},emits:["select-step"],setup(t,{emit:e}){const n=e;return(i,r)=>(ee(),se("ol",sR,[(ee(!0),se(Ge,null,Qe(t.steps,s=>(ee(),se("li",{key:s.id,class:Rt(["ra-deck-card is-clickable",{"is-selected":t.activeStep===s.id}]),onClick:o=>n("select-step",t.activeStep===s.id?void 0:s.id)},[F("div",aR,[F("strong",null,fe(s.id)+" · "+fe(s.title),1),F("div",lR,[it(Ve(Dt),{label:s.layer,tone:"accent"},null,8,["label"]),it(Ve(Dt),{label:t.done?"done":"open",tone:t.done?"ok":"neutral"},null,8,["label","tone"])])]),F("ul",cR,[(ee(!0),se(Ge,null,Qe(s.files,o=>(ee(),se("li",{key:o},[F("code",uR,fe(o),1)]))),128))]),s.tests.length?(ee(),se("div",fR,[(ee(!0),se(Ge,null,Qe(s.tests,o=>(ee(),se("span",{key:o,class:"ra-plan-chip"},fe(o),1))),128))])):Ut("",!0),F("code",dR,"gate: "+fe(s.gate),1)],10,oR))),128))]))}}),pR={class:"ra-ctrl-stack"},mR={class:"ra-flex-row",style:{"justify-content":"space-between"}},gR={class:"ra-text-dim"},_R=["value"],vR=["value"],xR={class:"ra-plan-table"},yR={class:"ra-plan-mono"},SR={class:"ra-plan-mono"},MR=Vt({__name:"PlanTestMatrix",props:{tests:{},steps:{},activeStep:{}},emits:["select-step"],setup(t,{emit:e}){const n=t,i=e,r=ot(()=>{const o=n.steps.find(l=>l.id===n.activeStep);if(!o)return n.tests;const a=new Set(o.tests);return n.tests.filter(l=>a.has(l.id))}),s=ot(()=>n.tests.filter(o=>o.status==="written").length);return(o,a)=>(ee(),se("div",pR,[F("div",mR,[F("span",gR,fe(s.value)+"/"+fe(t.tests.length)+" tests written"+fe(t.activeStep?` · filtered by ${t.activeStep}`:""),1),F("select",{class:"ra-field-input",style:{"max-width":"220px"},value:t.activeStep??"",onChange:a[0]||(a[0]=l=>i("select-step",l.target.value||void 0))},[a[1]||(a[1]=F("option",{value:""},"All steps",-1)),(ee(!0),se(Ge,null,Qe(t.steps,l=>(ee(),se("option",{key:l.id,value:l.id},fe(l.id),9,vR))),128))],40,_R)]),F("table",xR,[a[2]||(a[2]=F("thead",null,[F("tr",null,[F("th",null,"ID"),F("th",null,"Test"),F("th",null,"Verifies"),F("th",null,"Threshold"),F("th",null,"Status")])],-1)),F("tbody",null,[(ee(!0),se(Ge,null,Qe(r.value,l=>(ee(),se("tr",{key:l.id},[F("td",null,[F("strong",null,fe(l.id),1)]),F("td",null,[F("code",yR,fe(l.file)+"::"+fe(l.name),1)]),F("td",null,fe(l.verifies),1),F("td",null,[F("code",SR,fe(l.threshold),1)]),F("td",null,[it(Ve(Dt),{label:l.status,tone:l.status==="written"?"ok":"neutral"},null,8,["label","tone"])])]))),128))])])]))}}),ER={key:0,class:"ra-deck-card"},bR={key:1,class:"ra-deck-card"},TR={key:2,class:"ra-deck-card"},wR={key:3,class:"ra-ctrl-stack"},AR={key:0,class:"ra-deck-card ra-text-dim"},RR={key:1,class:"ra-plan-chip-row"},CR=["onClick"],PR={class:"ra-deck-card"},LR={class:"ra-flex-row",style:{"justify-content":"space-between"}},DR={class:"ra-flex-row"},IR={class:"ra-plan-mono ra-text-dim"},UR={class:"ra-plan-chip-row"},OR=["href"],NR={class:"ra-deck-card"},FR={class:"ra-deck-card"},BR={class:"ra-deck-card"},kR={class:"ra-deck-card"},zR={class:"ra-plan-attr-list"},HR=Vt({__name:"PlanView",props:{milestoneId:{},codeClasses:{}},emits:["open-uml"],setup(t,{emit:e}){const n=t,i=e,r=Lt([]),s=Lt([]),o=Lt(void 0),a=ot(()=>r.value.find(d=>d.task_id===o.value)??r.value[0]??null),l=Lt("loading"),c=Lt(void 0),u=Lt(void 0);function f(){var d,S,y,_;c.value=((S=(d=a.value)==null?void 0:d.classes.find(O=>O.change==="new"))==null?void 0:S.name)??((_=(y=a.value)==null?void 0:y.classes[0])==null?void 0:_.name),u.value=void 0}function h(d){o.value=d,f()}Gr(()=>n.milestoneId,async d=>{var y;const S=()=>n.milestoneId===d;l.value="loading",s.value=[],c.value=void 0,u.value=void 0;try{const _=await SA(d);if(!S())return;r.value=_.docs,s.value=_.failed,o.value=(y=r.value[0])==null?void 0:y.task_id,l.value=r.value.length>0?"ready":_.failed.length>0?"error":"none",f()}catch{if(!S())return;r.value=[],l.value="error"}},{immediate:!0});const p=ot(()=>{const d=new Map;for(const S of n.codeClasses)d.has(S.name)||d.set(S.name,S.id);return d}),g=ot(()=>new Set(p.value.keys())),v=ot(()=>{var d;return(d=a.value)==null?void 0:d.classes.find(S=>S.name===c.value)}),m=ot(()=>{var d,S;return((d=a.value)==null?void 0:d.status)==="done"?"ok":((S=a.value)==null?void 0:S.status)==="implementing"?"warn":"accent"});return(d,S)=>l.value==="loading"?(ee(),se("div",ER,"Loading plan data…")):l.value==="none"?(ee(),se("div",bR,"No plan data for this milestone (docs/deck_data/plans/).")):l.value==="error"||!a.value?(ee(),se("div",TR,"Plan data failed to load.")):(ee(),se("div",wR,[s.value.length>0?(ee(),se("div",AR,"Some plan files failed to load: "+fe(s.value.join(", ")),1)):Ut("",!0),r.value.length>1?(ee(),se("div",RR,[(ee(!0),se(Ge,null,Qe(r.value,y=>(ee(),se("button",{key:y.task_id,type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":y.task_id===a.value.task_id}]),onClick:_=>h(y.task_id)},fe(y.task_id)+" · "+fe(y.status),11,CR))),128))])):Ut("",!0),F("section",PR,[F("div",LR,[F("strong",null,fe(a.value.task_id)+" · "+fe(a.value.title),1),F("div",DR,[it(Ve(Dt),{label:`v${a.value.version}`,tone:"neutral"},null,8,["label"]),it(Ve(Dt),{label:a.value.status,tone:m.value},null,8,["label","tone"])])]),F("p",null,fe(a.value.summary),1),F("code",IR,fe(a.value.source_md),1),F("div",UR,[(ee(!0),se(Ge,null,Qe(a.value.research,y=>(ee(),se("a",{key:y.id,class:"ra-plan-chip",href:y.url,target:"_blank",rel:"noopener"},"["+fe(y.id)+"] "+fe(y.label),9,OR))),128))])]),F("section",NR,[S[4]||(S[4]=F("strong",null,"Class diagram",-1)),S[5]||(S[5]=F("span",{class:"ra-text-dim"},"◇ composes · △ inherits/implements · ⇢ uses · click a box for its interface",-1)),it(YA,{classes:a.value.classes,relations:a.value.relations,selected:c.value,"in-code":g.value,onSelect:S[0]||(S[0]=y=>c.value=y)},null,8,["classes","relations","selected","in-code"])]),v.value?(ee(),pn(DA,{key:2,cls:v.value,"code-class-id":p.value.get(v.value.name),onOpenUml:S[1]||(S[1]=y=>i("open-uml",y))},null,8,["cls","code-class-id"])):Ut("",!0),(ee(!0),se(Ge,null,Qe(a.value.sequences,y=>(ee(),se("section",{key:y.id,class:"ra-deck-card"},[F("strong",null,"Sequence · "+fe(y.title),1),it(rR,{sequence:y},null,8,["sequence"])]))),128)),F("section",FR,[S[6]||(S[6]=F("strong",null,"Implementation steps",-1)),it(hR,{steps:a.value.steps,"active-step":u.value,done:a.value.status==="done",onSelectStep:S[2]||(S[2]=y=>u.value=y)},null,8,["steps","active-step","done"])]),F("section",BR,[S[7]||(S[7]=F("strong",null,"TDD test matrix",-1)),it(MR,{tests:a.value.tests,steps:a.value.steps,"active-step":u.value,onSelectStep:S[3]||(S[3]=y=>u.value=y)},null,8,["tests","steps","active-step"])]),F("section",kR,[S[8]||(S[8]=F("strong",null,"Decisions",-1)),F("ul",zR,[(ee(!0),se(Ge,null,Qe(a.value.decisions,y=>(ee(),se("li",{key:y.id},[F("strong",null,fe(y.id),1),rm(" — "+fe(y.text),1)]))),128))])])]))}}),VR={key:0,class:"ra-ctrl-stack"},GR={class:"ra-flex-row",style:{"justify-content":"space-between"}},WR=["value"],$R=["value"],XR={class:"ra-deck-hero"},qR={class:"ra-text-dim",style:{"margin-top":"6px"}},jR={class:"ra-deck-tabs"},YR={key:1,class:"ra-deck-grid"},KR={class:"ra-flex-row",style:{"justify-content":"space-between"}},ZR={style:{"padding-left":"16px",display:"flex","flex-direction":"column",gap:"4px","font-size":"12px"}},JR=Vt({__name:"PageMilestoneDetail",props:{milestones:{},selectedId:{},tab:{},classes:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=ot(()=>n.tab??"progress"),s=ot(()=>n.milestones.find(o=>o.id===n.selectedId)??n.milestones[0]);return(o,a)=>s.value?(ee(),se("div",VR,[F("div",GR,[F("select",{class:"ra-field-input",style:{"max-width":"420px"},value:s.value.id,onChange:a[0]||(a[0]=l=>i("navigate",{page:"milestone",m:l.target.value,tab:r.value}))},[(ee(!0),se(Ge,null,Qe(t.milestones,l=>(ee(),se("option",{key:l.id,value:l.id},"M"+fe(String(l.number).padStart(2,"0"))+": "+fe(l.title),9,$R))),128))],40,WR),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:a[1]||(a[1]=l=>i("navigate",{page:"milestones"}))},"All Milestones")]),F("section",XR,[F("div",null,[F("h2",null,"Milestone "+fe(String(s.value.number).padStart(2,"0"))+" — "+fe(s.value.title),1),F("p",qR,fe(s.value.focus),1)]),it(Ve(Dt),{label:`${s.value.done_tasks}/${s.value.total_tasks} Tasks Done`,tone:s.value.status==="done"?"ok":s.value.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),F("div",jR,[F("button",{type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="progress"}]),onClick:a[2]||(a[2]=l=>i("navigate",{page:"milestone",m:s.value.id,tab:"progress"}))},"Progress",2),F("button",{type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="plan"}]),onClick:a[3]||(a[3]=l=>i("navigate",{page:"milestone",m:s.value.id,tab:"plan"}))},"Plan",2)]),r.value==="plan"?(ee(),pn(HR,{key:0,"milestone-id":s.value.id,"code-classes":t.classes,onOpenUml:a[4]||(a[4]=l=>i("navigate",{page:"uml",cls:l}))},null,8,["milestone-id","code-classes"])):(ee(),se("div",YR,[(ee(!0),se(Ge,null,Qe(s.value.tasks,l=>(ee(),se("article",{key:l.id,class:"ra-deck-card"},[F("div",KR,[F("strong",null,fe(l.id)+": "+fe(l.title),1),it(Ve(Dt),{label:`${l.done}/${l.total}`,tone:l.total>0&&l.done===l.total?"ok":"neutral"},null,8,["label","tone"])]),F("ul",ZR,[(ee(!0),se(Ge,null,Qe(l.deliverables,(c,u)=>(ee(),se("li",{key:u,style:ss({color:c.done?"var(--ra-success)":"var(--ra-text-muted)"})},fe(c.done?"[x]":"[ ]")+" "+fe(c.text),5))),128))])]))),128))]))])):Ut("",!0)}});var Eg=typeof global=="object"&&global&&global.Object===Object&&global,QR=typeof self=="object"&&self&&self.Object===Object&&self,yi=Eg||QR||Function("return this")(),Gi=yi.Symbol,bg=Object.prototype,e1=bg.hasOwnProperty,t1=bg.toString,Cs=Gi?Gi.toStringTag:void 0;function n1(t){var e=e1.call(t,Cs),n=t[Cs];try{t[Cs]=void 0;var i=!0}catch{}var r=t1.call(t);return i&&(e?t[Cs]=n:delete t[Cs]),r}var i1=Object.prototype,r1=i1.toString;function s1(t){return r1.call(t)}var o1="[object Null]",a1="[object Undefined]",Eh=Gi?Gi.toStringTag:void 0;function ds(t){return t==null?t===void 0?a1:o1:Eh&&Eh in Object(t)?n1(t):s1(t)}function is(t){return t!=null&&typeof t=="object"}var l1="[object Symbol]";function qu(t){return typeof t=="symbol"||is(t)&&ds(t)==l1}function c1(t,e){for(var n=-1,i=t==null?0:t.length,r=Array(i);++n<i;)r[n]=e(t[n],n,t);return r}var qn=Array.isArray,bh=Gi?Gi.prototype:void 0,Th=bh?bh.toString:void 0;function Tg(t){if(typeof t=="string")return t;if(qn(t))return c1(t,Tg)+"";if(qu(t))return Th?Th.call(t):"";var e=t+"";return e=="0"&&1/t==-1/0?"-0":e}function ju(t){var e=typeof t;return t!=null&&(e=="object"||e=="function")}function u1(t){return t}var f1="[object AsyncFunction]",d1="[object Function]",h1="[object GeneratorFunction]",p1="[object Proxy]";function wg(t){if(!ju(t))return!1;var e=ds(t);return e==d1||e==h1||e==f1||e==p1}var Ql=yi["__core-js_shared__"],wh=(function(){var t=/[^.]+$/.exec(Ql&&Ql.keys&&Ql.keys.IE_PROTO||"");return t?"Symbol(src)_1."+t:""})();function m1(t){return!!wh&&wh in t}var g1=Function.prototype,_1=g1.toString;function Mr(t){if(t!=null){try{return _1.call(t)}catch{}try{return t+""}catch{}}return""}var v1=/[\\^$.*+?()[\]{}|]/g,x1=/^\[object .+?Constructor\]$/,y1=Function.prototype,S1=Object.prototype,M1=y1.toString,E1=S1.hasOwnProperty,b1=RegExp("^"+M1.call(E1).replace(v1,"\\$&").replace(/hasOwnProperty|(function).*?(?=\\\()| for .+?(?=\\\])/g,"$1.*?")+"$");function T1(t){if(!ju(t)||m1(t))return!1;var e=wg(t)?b1:x1;return e.test(Mr(t))}function w1(t,e){return t==null?void 0:t[e]}function hs(t,e){var n=w1(t,e);return T1(n)?n:void 0}var lu=hs(yi,"WeakMap");function A1(){}function R1(t,e,n,i){for(var r=t.length,s=n+-1;++s<r;)if(e(t[s],s,t))return s;return-1}function C1(t){return t!==t}function P1(t,e,n){for(var i=n-1,r=t.length;++i<r;)if(t[i]===e)return i;return-1}function L1(t,e,n){return e===e?P1(t,e,n):R1(t,C1,n)}function D1(t,e){var n=t==null?0:t.length;return!!n&&L1(t,e,0)>-1}var I1=9007199254740991,U1=/^(?:0|[1-9]\d*)$/;function Ag(t,e){var n=typeof t;return e=e??I1,!!e&&(n=="number"||n!="symbol"&&U1.test(t))&&t>-1&&t%1==0&&t<e}function Rg(t,e){return t===e||t!==t&&e!==e}var O1=9007199254740991;function Yu(t){return typeof t=="number"&&t>-1&&t%1==0&&t<=O1}function Cg(t){return t!=null&&Yu(t.length)&&!wg(t)}var N1=Object.prototype;function F1(t){var e=t&&t.constructor,n=typeof e=="function"&&e.prototype||N1;return t===n}function B1(t,e){for(var n=-1,i=Array(t);++n<t;)i[n]=e(n);return i}var k1="[object Arguments]";function Ah(t){return is(t)&&ds(t)==k1}var Pg=Object.prototype,z1=Pg.hasOwnProperty,H1=Pg.propertyIsEnumerable,Lg=Ah((function(){return arguments})())?Ah:function(t){return is(t)&&z1.call(t,"callee")&&!H1.call(t,"callee")};function V1(){return!1}var Dg=typeof ui=="object"&&ui&&!ui.nodeType&&ui,Rh=Dg&&typeof fi=="object"&&fi&&!fi.nodeType&&fi,G1=Rh&&Rh.exports===Dg,Ch=G1?yi.Buffer:void 0,W1=Ch?Ch.isBuffer:void 0,cu=W1||V1,$1="[object Arguments]",X1="[object Array]",q1="[object Boolean]",j1="[object Date]",Y1="[object Error]",K1="[object Function]",Z1="[object Map]",J1="[object Number]",Q1="[object Object]",eC="[object RegExp]",tC="[object Set]",nC="[object String]",iC="[object WeakMap]",rC="[object ArrayBuffer]",sC="[object DataView]",oC="[object Float32Array]",aC="[object Float64Array]",lC="[object Int8Array]",cC="[object Int16Array]",uC="[object Int32Array]",fC="[object Uint8Array]",dC="[object Uint8ClampedArray]",hC="[object Uint16Array]",pC="[object Uint32Array]",St={};St[oC]=St[aC]=St[lC]=St[cC]=St[uC]=St[fC]=St[dC]=St[hC]=St[pC]=!0;St[$1]=St[X1]=St[rC]=St[q1]=St[sC]=St[j1]=St[Y1]=St[K1]=St[Z1]=St[J1]=St[Q1]=St[eC]=St[tC]=St[nC]=St[iC]=!1;function mC(t){return is(t)&&Yu(t.length)&&!!St[ds(t)]}function gC(t){return function(e){return t(e)}}var Ig=typeof ui=="object"&&ui&&!ui.nodeType&&ui,Gs=Ig&&typeof fi=="object"&&fi&&!fi.nodeType&&fi,_C=Gs&&Gs.exports===Ig,ec=_C&&Eg.process,Ph=(function(){try{var t=Gs&&Gs.require&&Gs.require("util").types;return t||ec&&ec.binding&&ec.binding("util")}catch{}})(),Lh=Ph&&Ph.isTypedArray,Ug=Lh?gC(Lh):mC,vC=Object.prototype,xC=vC.hasOwnProperty;function yC(t,e){var n=qn(t),i=!n&&Lg(t),r=!n&&!i&&cu(t),s=!n&&!i&&!r&&Ug(t),o=n||i||r||s,a=o?B1(t.length,String):[],l=a.length;for(var c in t)xC.call(t,c)&&!(o&&(c=="length"||r&&(c=="offset"||c=="parent")||s&&(c=="buffer"||c=="byteLength"||c=="byteOffset")||Ag(c,l)))&&a.push(c);return a}function SC(t,e){return function(n){return t(e(n))}}var MC=SC(Object.keys,Object),EC=Object.prototype,bC=EC.hasOwnProperty;function TC(t){if(!F1(t))return MC(t);var e=[];for(var n in Object(t))bC.call(t,n)&&n!="constructor"&&e.push(n);return e}function Ku(t){return Cg(t)?yC(t):TC(t)}var wC=/\.|\[(?:[^[\]]*|(["'])(?:(?!\1)[^\\]|\\.)*?\1)\]/,AC=/^\w*$/;function Zu(t,e){if(qn(t))return!1;var n=typeof t;return n=="number"||n=="symbol"||n=="boolean"||t==null||qu(t)?!0:AC.test(t)||!wC.test(t)||e!=null&&t in Object(e)}var Qs=hs(Object,"create");function RC(){this.__data__=Qs?Qs(null):{},this.size=0}function CC(t){var e=this.has(t)&&delete this.__data__[t];return this.size-=e?1:0,e}var PC="__lodash_hash_undefined__",LC=Object.prototype,DC=LC.hasOwnProperty;function IC(t){var e=this.__data__;if(Qs){var n=e[t];return n===PC?void 0:n}return DC.call(e,t)?e[t]:void 0}var UC=Object.prototype,OC=UC.hasOwnProperty;function NC(t){var e=this.__data__;return Qs?e[t]!==void 0:OC.call(e,t)}var FC="__lodash_hash_undefined__";function BC(t,e){var n=this.__data__;return this.size+=this.has(t)?0:1,n[t]=Qs&&e===void 0?FC:e,this}function Sr(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Sr.prototype.clear=RC;Sr.prototype.delete=CC;Sr.prototype.get=IC;Sr.prototype.has=NC;Sr.prototype.set=BC;function kC(){this.__data__=[],this.size=0}function ja(t,e){for(var n=t.length;n--;)if(Rg(t[n][0],e))return n;return-1}var zC=Array.prototype,HC=zC.splice;function VC(t){var e=this.__data__,n=ja(e,t);if(n<0)return!1;var i=e.length-1;return n==i?e.pop():HC.call(e,n,1),--this.size,!0}function GC(t){var e=this.__data__,n=ja(e,t);return n<0?void 0:e[n][1]}function WC(t){return ja(this.__data__,t)>-1}function $C(t,e){var n=this.__data__,i=ja(n,t);return i<0?(++this.size,n.push([t,e])):n[i][1]=e,this}function Si(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Si.prototype.clear=kC;Si.prototype.delete=VC;Si.prototype.get=GC;Si.prototype.has=WC;Si.prototype.set=$C;var eo=hs(yi,"Map");function XC(){this.size=0,this.__data__={hash:new Sr,map:new(eo||Si),string:new Sr}}function qC(t){var e=typeof t;return e=="string"||e=="number"||e=="symbol"||e=="boolean"?t!=="__proto__":t===null}function Ya(t,e){var n=t.__data__;return qC(e)?n[typeof e=="string"?"string":"hash"]:n.map}function jC(t){var e=Ya(this,t).delete(t);return this.size-=e?1:0,e}function YC(t){return Ya(this,t).get(t)}function KC(t){return Ya(this,t).has(t)}function ZC(t,e){var n=Ya(this,t),i=n.size;return n.set(t,e),this.size+=n.size==i?0:1,this}function Mi(t){var e=-1,n=t==null?0:t.length;for(this.clear();++e<n;){var i=t[e];this.set(i[0],i[1])}}Mi.prototype.clear=XC;Mi.prototype.delete=jC;Mi.prototype.get=YC;Mi.prototype.has=KC;Mi.prototype.set=ZC;var JC="Expected a function";function Ju(t,e){if(typeof t!="function"||e!=null&&typeof e!="function")throw new TypeError(JC);var n=function(){var i=arguments,r=e?e.apply(this,i):i[0],s=n.cache;if(s.has(r))return s.get(r);var o=t.apply(this,i);return n.cache=s.set(r,o)||s,o};return n.cache=new(Ju.Cache||Mi),n}Ju.Cache=Mi;var QC=500;function eP(t){var e=Ju(t,function(i){return n.size===QC&&n.clear(),i}),n=e.cache;return e}var tP=/[^.[\]]+|\[(?:(-?\d+(?:\.\d+)?)|(["'])((?:(?!\2)[^\\]|\\.)*?)\2)\]|(?=(?:\.|\[\])(?:\.|\[\]|$))/g,nP=/\\(\\)?/g,iP=eP(function(t){var e=[];return t.charCodeAt(0)===46&&e.push(""),t.replace(tP,function(n,i,r,s){e.push(r?s.replace(nP,"$1"):i||n)}),e});function rP(t){return t==null?"":Tg(t)}function Og(t,e){return qn(t)?t:Zu(t,e)?[t]:iP(rP(t))}function Ka(t){if(typeof t=="string"||qu(t))return t;var e=t+"";return e=="0"&&1/t==-1/0?"-0":e}function Ng(t,e){e=Og(e,t);for(var n=0,i=e.length;t!=null&&n<i;)t=t[Ka(e[n++])];return n&&n==i?t:void 0}function sP(t,e,n){var i=t==null?void 0:Ng(t,e);return i===void 0?n:i}function oP(t,e){for(var n=-1,i=e.length,r=t.length;++n<i;)t[r+n]=e[n];return t}function aP(){this.__data__=new Si,this.size=0}function lP(t){var e=this.__data__,n=e.delete(t);return this.size=e.size,n}function cP(t){return this.__data__.get(t)}function uP(t){return this.__data__.has(t)}var fP=200;function dP(t,e){var n=this.__data__;if(n instanceof Si){var i=n.__data__;if(!eo||i.length<fP-1)return i.push([t,e]),this.size=++n.size,this;n=this.__data__=new Mi(i)}return n.set(t,e),this.size=n.size,this}function pi(t){var e=this.__data__=new Si(t);this.size=e.size}pi.prototype.clear=aP;pi.prototype.delete=lP;pi.prototype.get=cP;pi.prototype.has=uP;pi.prototype.set=dP;function Fg(t,e){for(var n=-1,i=t==null?0:t.length,r=0,s=[];++n<i;){var o=t[n];e(o,n,t)&&(s[r++]=o)}return s}function hP(){return[]}var pP=Object.prototype,mP=pP.propertyIsEnumerable,Dh=Object.getOwnPropertySymbols,gP=Dh?function(t){return t==null?[]:(t=Object(t),Fg(Dh(t),function(e){return mP.call(t,e)}))}:hP;function _P(t,e,n){var i=e(t);return qn(t)?i:oP(i,n(t))}function Ih(t){return _P(t,Ku,gP)}var uu=hs(yi,"DataView"),fu=hs(yi,"Promise"),jr=hs(yi,"Set"),Uh="[object Map]",vP="[object Object]",Oh="[object Promise]",Nh="[object Set]",Fh="[object WeakMap]",Bh="[object DataView]",xP=Mr(uu),yP=Mr(eo),SP=Mr(fu),MP=Mr(jr),EP=Mr(lu),Ii=ds;(uu&&Ii(new uu(new ArrayBuffer(1)))!=Bh||eo&&Ii(new eo)!=Uh||fu&&Ii(fu.resolve())!=Oh||jr&&Ii(new jr)!=Nh||lu&&Ii(new lu)!=Fh)&&(Ii=function(t){var e=ds(t),n=e==vP?t.constructor:void 0,i=n?Mr(n):"";if(i)switch(i){case xP:return Bh;case yP:return Uh;case SP:return Oh;case MP:return Nh;case EP:return Fh}return e});var kh=yi.Uint8Array,bP="__lodash_hash_undefined__";function TP(t){return this.__data__.set(t,bP),this}function wP(t){return this.__data__.has(t)}function to(t){var e=-1,n=t==null?0:t.length;for(this.__data__=new Mi;++e<n;)this.add(t[e])}to.prototype.add=to.prototype.push=TP;to.prototype.has=wP;function AP(t,e){for(var n=-1,i=t==null?0:t.length;++n<i;)if(e(t[n],n,t))return!0;return!1}function Bg(t,e){return t.has(e)}var RP=1,CP=2;function kg(t,e,n,i,r,s){var o=n&RP,a=t.length,l=e.length;if(a!=l&&!(o&&l>a))return!1;var c=s.get(t),u=s.get(e);if(c&&u)return c==e&&u==t;var f=-1,h=!0,p=n&CP?new to:void 0;for(s.set(t,e),s.set(e,t);++f<a;){var g=t[f],v=e[f];if(i)var m=o?i(v,g,f,e,t,s):i(g,v,f,t,e,s);if(m!==void 0){if(m)continue;h=!1;break}if(p){if(!AP(e,function(d,S){if(!Bg(p,S)&&(g===d||r(g,d,n,i,s)))return p.push(S)})){h=!1;break}}else if(!(g===v||r(g,v,n,i,s))){h=!1;break}}return s.delete(t),s.delete(e),h}function PP(t){var e=-1,n=Array(t.size);return t.forEach(function(i,r){n[++e]=[r,i]}),n}function Qu(t){var e=-1,n=Array(t.size);return t.forEach(function(i){n[++e]=i}),n}var LP=1,DP=2,IP="[object Boolean]",UP="[object Date]",OP="[object Error]",NP="[object Map]",FP="[object Number]",BP="[object RegExp]",kP="[object Set]",zP="[object String]",HP="[object Symbol]",VP="[object ArrayBuffer]",GP="[object DataView]",zh=Gi?Gi.prototype:void 0,tc=zh?zh.valueOf:void 0;function WP(t,e,n,i,r,s,o){switch(n){case GP:if(t.byteLength!=e.byteLength||t.byteOffset!=e.byteOffset)return!1;t=t.buffer,e=e.buffer;case VP:return!(t.byteLength!=e.byteLength||!s(new kh(t),new kh(e)));case IP:case UP:case FP:return Rg(+t,+e);case OP:return t.name==e.name&&t.message==e.message;case BP:case zP:return t==e+"";case NP:var a=PP;case kP:var l=i&LP;if(a||(a=Qu),t.size!=e.size&&!l)return!1;var c=o.get(t);if(c)return c==e;i|=DP,o.set(t,e);var u=kg(a(t),a(e),i,r,s,o);return o.delete(t),u;case HP:if(tc)return tc.call(t)==tc.call(e)}return!1}var $P=1,XP=Object.prototype,qP=XP.hasOwnProperty;function jP(t,e,n,i,r,s){var o=n&$P,a=Ih(t),l=a.length,c=Ih(e),u=c.length;if(l!=u&&!o)return!1;for(var f=l;f--;){var h=a[f];if(!(o?h in e:qP.call(e,h)))return!1}var p=s.get(t),g=s.get(e);if(p&&g)return p==e&&g==t;var v=!0;s.set(t,e),s.set(e,t);for(var m=o;++f<l;){h=a[f];var d=t[h],S=e[h];if(i)var y=o?i(S,d,h,e,t,s):i(d,S,h,t,e,s);if(!(y===void 0?d===S||r(d,S,n,i,s):y)){v=!1;break}m||(m=h=="constructor")}if(v&&!m){var _=t.constructor,O=e.constructor;_!=O&&"constructor"in t&&"constructor"in e&&!(typeof _=="function"&&_ instanceof _&&typeof O=="function"&&O instanceof O)&&(v=!1)}return s.delete(t),s.delete(e),v}var YP=1,Hh="[object Arguments]",Vh="[object Array]",qo="[object Object]",KP=Object.prototype,Gh=KP.hasOwnProperty;function ZP(t,e,n,i,r,s){var o=qn(t),a=qn(e),l=o?Vh:Ii(t),c=a?Vh:Ii(e);l=l==Hh?qo:l,c=c==Hh?qo:c;var u=l==qo,f=c==qo,h=l==c;if(h&&cu(t)){if(!cu(e))return!1;o=!0,u=!1}if(h&&!u)return s||(s=new pi),o||Ug(t)?kg(t,e,n,i,r,s):WP(t,e,l,n,i,r,s);if(!(n&YP)){var p=u&&Gh.call(t,"__wrapped__"),g=f&&Gh.call(e,"__wrapped__");if(p||g){var v=p?t.value():t,m=g?e.value():e;return s||(s=new pi),r(v,m,n,i,s)}}return h?(s||(s=new pi),jP(t,e,n,i,r,s)):!1}function ef(t,e,n,i,r){return t===e?!0:t==null||e==null||!is(t)&&!is(e)?t!==t&&e!==e:ZP(t,e,n,i,ef,r)}var JP=1,QP=2;function eL(t,e,n,i){var r=n.length,s=r;if(t==null)return!s;for(t=Object(t);r--;){var o=n[r];if(o[2]?o[1]!==t[o[0]]:!(o[0]in t))return!1}for(;++r<s;){o=n[r];var a=o[0],l=t[a],c=o[1];if(o[2]){if(l===void 0&&!(a in t))return!1}else{var u=new pi,f;if(!(f===void 0?ef(c,l,JP|QP,i,u):f))return!1}}return!0}function zg(t){return t===t&&!ju(t)}function tL(t){for(var e=Ku(t),n=e.length;n--;){var i=e[n],r=t[i];e[n]=[i,r,zg(r)]}return e}function Hg(t,e){return function(n){return n==null?!1:n[t]===e&&(e!==void 0||t in Object(n))}}function nL(t){var e=tL(t);return e.length==1&&e[0][2]?Hg(e[0][0],e[0][1]):function(n){return n===t||eL(n,t,e)}}function iL(t,e){return t!=null&&e in Object(t)}function rL(t,e,n){e=Og(e,t);for(var i=-1,r=e.length,s=!1;++i<r;){var o=Ka(e[i]);if(!(s=t!=null&&n(t,o)))break;t=t[o]}return s||++i!=r?s:(r=t==null?0:t.length,!!r&&Yu(r)&&Ag(o,r)&&(qn(t)||Lg(t)))}function sL(t,e){return t!=null&&rL(t,e,iL)}var oL=1,aL=2;function lL(t,e){return Zu(t)&&zg(e)?Hg(Ka(t),e):function(n){var i=sP(n,t);return i===void 0&&i===e?sL(n,t):ef(e,i,oL|aL)}}function cL(t){return function(e){return e==null?void 0:e[t]}}function uL(t){return function(e){return Ng(e,t)}}function fL(t){return Zu(t)?cL(Ka(t)):uL(t)}function dL(t){return typeof t=="function"?t:t==null?u1:typeof t=="object"?qn(t)?lL(t[0],t[1]):nL(t):fL(t)}function hL(t){return function(e,n,i){for(var r=-1,s=Object(e),o=i(e),a=o.length;a--;){var l=o[++r];if(n(s[l],l,s)===!1)break}return e}}var pL=hL();function mL(t,e){return t&&pL(t,e,Ku)}function gL(t,e){return function(n,i){if(n==null)return n;if(!Cg(n))return t(n,i);for(var r=n.length,s=-1,o=Object(n);++s<r&&i(o[s],s,o)!==!1;);return n}}var _L=gL(mL);function vL(t,e){var n=[];return _L(t,function(i,r,s){e(i,r,s)&&n.push(i)}),n}function xL(t,e){var n=qn(t)?Fg:vL;return n(t,dL(e))}var yL=1/0,SL=jr&&1/Qu(new jr([,-0]))[1]==yL?function(t){return new jr(t)}:A1,ML=200;function EL(t,e,n){var i=-1,r=D1,s=t.length,o=!0,a=[],l=a;if(s>=ML){var c=SL(t);if(c)return Qu(c);o=!1,r=Bg,l=new to}else l=a;e:for(;++i<s;){var u=t[i],f=u;if(u=u!==0?u:0,o&&f===f){for(var h=l.length;h--;)if(l[h]===f)continue e;a.push(u)}else r(l,f,n)||(l!==a&&l.push(f),a.push(u))}return a}function Wh(t){return t&&t.length?EL(t):[]}const bL={class:"ra-ctrl-stack"},TL={class:"ra-deck-hero"},wL={class:"ra-flex-row"},AL={class:"ra-deck-grid"},RL=["onClick"],CL={class:"ra-flex-row",style:{"justify-content":"space-between"}},PL={class:"ra-mono"},LL={class:"ra-text-dim"},DL={class:"ra-deck-progress"},IL=Vt({__name:"PageMilestones",props:{milestones:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=Lt("all"),s=ot(()=>r.value==="all"?n.milestones:xL(n.milestones,{status:r.value}));return(o,a)=>(ee(),se("div",bL,[F("div",TL,[F("div",null,[F("h2",null,"Milestone Overview (All "+fe(t.milestones.length)+")",1),a[4]||(a[4]=F("p",{class:"ra-text-dim"},"Vertical-slice progression across Phases 1–5.",-1))]),F("div",wL,[F("button",{type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="all"}]),onClick:a[0]||(a[0]=l=>r.value="all")},"All",2),F("button",{type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="done"}]),onClick:a[1]||(a[1]=l=>r.value="done")},"Done",2),F("button",{type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="in_progress"}]),onClick:a[2]||(a[2]=l=>r.value="in_progress")},"Partial / Review",2),F("button",{type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":r.value==="pending"}]),onClick:a[3]||(a[3]=l=>r.value="pending")},"Pending",2)])]),F("div",AL,[(ee(!0),se(Ge,null,Qe(s.value,l=>(ee(),se("article",{key:l.id,class:"ra-deck-card is-clickable",onClick:c=>i("navigate",{page:"milestone",m:l.id})},[F("div",CL,[F("span",PL,"M"+fe(String(l.number).padStart(2,"0"))+" · "+fe(l.phase_id),1),it(Ve(Dt),{label:l.status,tone:l.status==="done"?"ok":l.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),F("h4",null,fe(l.title),1),F("p",LL,fe(l.focus),1),F("div",DL,[F("div",{class:"ra-deck-progress__bar",style:ss({width:`${l.total_tasks?l.done_tasks/l.total_tasks*100:0}%`})},null,4)])],8,RL))),128))])]))}}),UL={class:"ra-modcanvas-uml"},OL=["d","marker-end"],NL=["onClick"],FL=["x","y","width","height"],BL=["x","y","width"],kL=["x","y"],zL=["x","y"],HL=["x","y"],VL=Vt({__name:"ModuleClassUml",props:{classes:{},links:{}},emits:["open-class"],setup(t,{emit:e}){const n=e;return(i,r)=>(ee(),se("g",UL,[(ee(!0),se(Ge,null,Qe(t.links,s=>(ee(),se("path",{key:s.key,d:s.d,class:Rt(["ra-modcanvas-uml__link",{"is-inherits":s.kind==="inherits"}]),"marker-end":s.kind==="inherits"?"url(#ra-mc-arrow-inherit)":"url(#ra-mc-arrow-uses)"},null,10,OL))),128)),(ee(!0),se(Ge,null,Qe(t.classes,s=>(ee(),se("g",{key:s.cls.id,class:"ra-modcanvas-uml__class",onClick:Ru(o=>n("open-class",s.cls.id),["stop"])},[F("title",null,fe(s.cls.name)+fe(s.cls.bases.length?` (${s.cls.bases.join(", ")})`:"")+" — open UML & CFG",1),F("rect",{x:s.x,y:s.y,width:s.w,height:s.h,rx:"6",class:"ra-modcanvas-uml__box"},null,8,FL),F("rect",{x:s.x,y:s.y,width:s.w,height:"24",rx:"6",class:"ra-modcanvas-uml__head"},null,8,BL),F("text",{x:s.x+10,y:s.y+16,class:"ra-modcanvas-uml__name"},fe(s.title),9,kL),(ee(!0),se(Ge,null,Qe(s.methods,(o,a)=>(ee(),se("text",{key:o+a,x:s.x+10,y:s.y+40+a*14,class:"ra-modcanvas-uml__method"},fe(o),9,zL))),128)),s.more>0?(ee(),se("text",{key:0,x:s.x+10,y:s.y+40+s.methods.length*14,class:"ra-modcanvas-uml__more"}," +"+fe(s.more)+" more ",9,HL)):Ut("",!0)],8,NL))),128))]))}}),GL=["Shared / Foundation","DSP Contracts","DSP Math","Output Controls & CLI","DSP Nodes","DSP Graph","Configuration","Audio & Telemetry","HTTP & Control API","Launcher & Entry","Developer Tooling"],WL={dsp_core:1,dsp_math:2,dsp_output_controls:3,dsp_cli:3,dsp_nodes:4,dsp_graph:5,config:6,audio:7,visualizer:7,api:8,app:9},$L=9,XL=10,qL=4,da=240,jL=58,$h=29,YL=150,KL=18,Xh=70,nc=220,jo=16,ZL=28,JL=14,qh=6,Yo=16,jh=46,QL=5,Ko=16;function du(t,e){return t.length>e?`${t.slice(0,e-1)}…`:t}function tf(t){return t.class_ids.length===0&&t.module!=="main"}function eD(t){const e=t.split(".");return e[0]==="tools"?XL:e[0]==="main"?$L:WL[e[1]??""]??0}function Vg(t,e,n,i){const r=e.get(t);if(!(!r||i.has(t))){i.add(t);for(const s of r.inputs){const o=e.get(s);o&&(tf(o)?Vg(s,e,n,i):n.add(s))}}}function tD(t,e){const n=new Set;return Vg(t,e,n,new Set),n.delete(t),[...n]}function Yh(t,e,n,i,r){const s=n-t,o=i-e;if(s===0&&o===0)return[t,e];const a=s!==0?r.w/2/Math.abs(s):Number.POSITIVE_INFINITY,l=o!==0?r.h/2/Math.abs(o):Number.POSITIVE_INFINITY,c=Math.min(a,l,1);return[t+s*c,e+o*c]}function nD(t,e){const n=t.x+t.w/2,i=t.y+t.h/2,r=e.x+e.w/2,s=e.y+e.h/2,[o,a]=Yh(n,i,r,s,t),[l,c]=Yh(r,s,n,i,e);return`M ${o} ${a} L ${l} ${c}`}function iD(t,e){const n=t.class_ids.map(u=>e.get(u)).filter(u=>!!u).sort((u,f)=>u.name.localeCompare(f.name)),i=Math.min(QL,Math.max(1,Math.ceil(Math.sqrt(n.length)))),r=n.map(u=>{const f=u.methods.slice(0,qh).map(g=>du(`${g.name}()`,30)),h=Math.max(0,u.methods.length-qh),p=f.length+(h>0?1:0);return{cls:u,methods:f,more:h,h:ZL+p*JL+10}}),s=[];let o=jh;for(let u=0;u<r.length;u+=i){const f=r.slice(u,u+i),h=Math.max(...f.map(p=>p.h));f.forEach((p,g)=>{s.push({cls:p.cls,title:du(p.cls.name,28),methods:p.methods,more:p.more,x:Yo+g*(nc+jo),y:o,w:nc,h})}),o+=h+jo}const a=Math.min(i,Math.max(1,n.length)),l=Math.max(da,Yo*2+a*nc+(a-1)*jo),c=n.length>0?o-jo+Yo:jh+Yo;return{w:l,h:c,classes:s}}function rD(t,e){const n=new Map(t.classes.map(s=>[s.cls.id,s])),i=[],r=new Set;for(const s of e){const o=n.get(s.srcId),a=n.get(s.dstId),l=`${s.srcId}-${s.dstId}-${s.kind}`;!o||!a||o===a||r.has(l)||(r.add(l),i.push({key:l,d:nD(o,a),kind:s.kind}))}return i}function sD(t,e){const n=t.y+Math.min(t.h/2,$h),i=e.y+Math.min(e.h/2,$h);if(t.col===e.col){const a=t.x+t.w,l=e.x+e.w,c=50+Math.abs(i-n)*.15;return`M ${a} ${n} C ${a+c} ${n}, ${l+c} ${i}, ${l} ${i}`}if(t.col<e.col){const a=t.x+t.w,l=e.x,c=Math.max(60,(l-a)/2);return`M ${a} ${n} C ${a+c} ${n}, ${l-c} ${i}, ${l} ${i}`}const r=t.x,s=e.x+e.w,o=Math.max(60,(r-s)/2);return`M ${r} ${n} C ${r-o} ${n}, ${s+o} ${i}, ${s} ${i}`}function Kh(t){if(t.length===0)return{x:0,y:0,w:1,h:1};const e=Math.min(...t.map(s=>s.x)),n=Math.min(...t.map(s=>s.y)),i=Math.max(...t.map(s=>s.x+s.w)),r=Math.max(...t.map(s=>s.y+s.h));return{x:e,y:n,w:i-e,h:r-n}}function oD(t){return[...t].sort((e,n)=>{const i=e.module==="main"?1:0,r=n.module==="main"?1:0;return i-r||e.module.localeCompare(n.module)})}function aD(t,e,n,i){const r=new Map(t.map(d=>[d.module,d])),s=new Map(e.map(d=>[d.id,d])),o=new Map;for(const d of t){if(tf(d))continue;const S=eD(d.module);o.set(S,[...o.get(S)??[],d])}const a=[],l=[];let c=0;GL.forEach((d,S)=>{const y=o.get(S);if(!y)return;let _=Xh,O=da;for(const R of oD(y)){const L=i.has(R.module),I=L?iD(R,s):{w:da,h:jL,classes:[]},E={mod:R,col:S,expanded:L,x:c,y:_,w:I.w,h:I.h,classes:[],innerLinks:[]};E.classes=I.classes.map(M=>({...M,x:M.x+c,y:M.y+_})),E.innerLinks=rD(E,n),a.push(E),O=Math.max(O,I.w),_+=I.h+KL}l.push({label:d,x:c,y:Xh-30}),c+=O+YL});const u=new Map(a.map(d=>[d.mod.module,d])),f=[];for(const d of a)for(const S of tD(d.mod.module,r)){const y=u.get(S);y&&f.push({key:`${S}->${d.mod.module}`,from:S,to:d.mod.module,d:sD(y,d)})}const h=a.filter(d=>d.col===qL),p=h.length>0?Kh(h):null,g=p?{x:p.x-Ko,y:p.y-Ko,w:p.w+Ko*2,h:p.h+Ko*2}:null,v=l.map(d=>({x:d.x,y:d.y-16,w:da,h:20})),m=Kh([...a,...v,...g?[g]:[]]);return{boxes:a,links:f,labels:l,group:g,bounds:m}}const lD=["x","y","width","height"],cD=["x","y","width","height"],uD=["x","y"],fD=["x","y"],dD=["x","y"],hD=["x","y"],pD=Vt({__name:"ModuleNodeBox",props:{box:{},tone:{},selected:{type:Boolean}},emits:["toggle","hover","open-class"],setup(t,{emit:e}){const n=t,i=e,r=ot(()=>du(n.box.mod.module,30));return(s,o)=>(ee(),se("g",{class:Rt(["ra-modcanvas-node",{"is-hot":t.tone==="hot","is-dim":t.tone==="dim","is-selected":t.selected,"is-expanded":t.box.expanded}]),onMouseenter:o[2]||(o[2]=a=>i("hover",t.box.mod.module)),onMouseleave:o[3]||(o[3]=a=>i("hover",null))},[F("rect",{x:t.box.x,y:t.box.y,width:t.box.w,height:t.box.h,rx:"10",class:"ra-modcanvas-node__frame"},null,8,lD),F("g",{class:"ra-modcanvas-node__header",onClick:o[0]||(o[0]=Ru(a=>i("toggle",t.box.mod.module),["stop"]))},[F("title",null,fe(t.box.mod.module)+" — click to "+fe(t.box.expanded?"collapse":"show internal UML"),1),F("rect",{x:t.box.x,y:t.box.y,width:t.box.w,height:t.box.expanded?40:t.box.h,rx:"10",class:"ra-modcanvas-node__hit"},null,8,cD),F("text",{x:t.box.x+12,y:t.box.y+23,class:"ra-modcanvas-node__name"},fe(r.value),9,uD),t.box.expanded?(ee(),se("text",{key:1,x:t.box.x+t.box.w-12,y:t.box.y+23,"text-anchor":"end",class:"ra-modcanvas-node__meta"},fe(t.box.mod.class_ids.length)+" classes ▴ ",9,dD)):(ee(),se("text",{key:0,x:t.box.x+12,y:t.box.y+43,class:"ra-modcanvas-node__meta"},fe(t.box.mod.layer)+" · "+fe(t.box.mod.class_ids.length)+" classes ",9,fD)),t.box.expanded?Ut("",!0):(ee(),se("text",{key:2,x:t.box.x+t.box.w-12,y:t.box.y+23,"text-anchor":"end",class:"ra-modcanvas-node__chev"},"▾",8,hD))]),t.box.expanded?(ee(),pn(VL,{key:0,classes:t.box.classes,links:t.box.innerLinks,onOpenClass:o[1]||(o[1]=a=>i("open-class",a))},null,8,["classes","links"])):Ut("",!0)],34))}}),Zh=.06,Jh=3,mD=.0015,gD=4;function Qh(t,e,n){return Math.min(n,Math.max(e,t))}function _D(t){const e=La({x:0,y:0,k:1});let n=null,i=!1;const r=ot(()=>`translate(${e.x} ${e.y}) scale(${e.k})`);function s(){var v;const g=(v=t.value)==null?void 0:v.getBoundingClientRect();return{w:(g==null?void 0:g.width)??1,h:(g==null?void 0:g.height)??1}}function o(g,v,m){const d=Qh(m,Zh,Jh);e.x=g-(g-e.x)*(d/e.k),e.y=v-(v-e.y)*(d/e.k),e.k=d}function a(g){var m;const v=(m=t.value)==null?void 0:m.getBoundingClientRect();v&&o(g.clientX-v.left,g.clientY-v.top,e.k*Math.exp(-g.deltaY*mD))}function l(g){if(!n)return;const v=g.clientX-n.sx,m=g.clientY-n.sy;Math.abs(v)+Math.abs(m)>gD&&(i=!0),e.x=n.vx+v,e.y=n.vy+m}function c(){n=null,window.removeEventListener("pointermove",l),window.removeEventListener("pointerup",c)}function u(g){g.button===0&&(n={sx:g.clientX,sy:g.clientY,vx:e.x,vy:e.y},i=!1,window.addEventListener("pointermove",l),window.addEventListener("pointerup",c))}function f(){return i}function h(g,v=40,m=1.1){const{w:d,h:S}=s(),y=Qh(Math.min((d-v*2)/g.w,(S-v*2)/g.h,m),Zh,Jh);e.k=y,e.x=(d-g.w*y)/2-g.x*y,e.y=(S-g.h*y)/2-g.y*y}function p(g){const{w:v,h:m}=s();o(v/2,m/2,e.k*g)}return Ua(c),{view:e,transform:r,onWheel:a,onPointerDown:u,wasDrag:f,fitTo:h,zoomBy:p}}const vD={class:"ra-modcanvas"},xD={class:"ra-modcanvas__toolbar"},yD={class:"ra-text-dim"},SD={id:"ra-modcanvas-modules"},MD=["value"],ED=["transform"],bD={key:0},TD=["x","y","width","height"],wD=["x","y"],AD=["d"],RD=Vt({__name:"PageModuleFlow",props:{modules:{},classes:{},edges:{},selectedMod:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=Lt(null),s=Lt(new Set),o=Lt(null),a=Lt(""),{transform:l,onWheel:c,onPointerDown:u,wasDrag:f,fitTo:h,zoomBy:p}=_D(r),g=ot(()=>n.modules.filter(E=>!tf(E))),v=ot(()=>aD(n.modules,n.classes,n.edges,s.value)),m=ot(()=>{const E=o.value;if(!E)return null;const M=new Set([E]);for(const C of v.value.links)C.from===E&&M.add(C.to),C.to===E&&M.add(C.from);return M});function d(E){return m.value?m.value.has(E.mod.module)?"hot":"dim":"normal"}function S(E,M){return o.value?E===o.value?"is-out":M===o.value?"is-in":"is-dim":""}function y(){h(v.value.bounds)}async function _(E){if(!g.value.some(C=>C.module===E))return;s.value=new Set([...s.value,E]),await Fs();const M=v.value.boxes.find(C=>C.mod.module===E);M&&h({x:M.x-160,y:M.y-60,w:M.w+320,h:M.h+120},30,1)}function O(E){if(f())return;const M=new Set(s.value);M.has(E)?M.delete(E):M.add(E),s.value=M}function R(E){f()||i("navigate",{page:"uml",cls:E})}function L(E){s.value=E?new Set(g.value.map(M=>M.module)):new Set,Fs(y)}function I(){const E=a.value.trim().toLowerCase();if(!E)return;const M=g.value.find(C=>C.module.toLowerCase()===E)??g.value.find(C=>C.module.toLowerCase().includes(E));M&&i("navigate",{page:"module",mod:M.module})}return Gr(()=>n.selectedMod,E=>{E&&_(E)}),ro(async()=>{await Fs(),n.selectedMod?await _(n.selectedMod):y()}),(E,M)=>(ee(),se("section",vD,[F("div",xD,[M[8]||(M[8]=F("strong",null,"Module Flow",-1)),F("span",yD,fe(g.value.length)+" modules · drag to pan · scroll to zoom · click a module for its UML",1),M[9]||(M[9]=F("span",{class:"ra-modcanvas__spacer"},null,-1)),lc(F("input",{"onUpdate:modelValue":M[0]||(M[0]=C=>a.value=C),class:"ra-modcanvas__search",list:"ra-modcanvas-modules",placeholder:"Find module…",onKeydown:_x(I,["enter"]),onChange:I},null,544),[[fm,a.value]]),F("datalist",SD,[(ee(!0),se(Ge,null,Qe(g.value,C=>(ee(),se("option",{key:C.module,value:C.module},null,8,MD))),128))]),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:M[1]||(M[1]=C=>Ve(p)(1.25))},"+"),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:M[2]||(M[2]=C=>Ve(p)(.8))},"−"),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:y},"Fit"),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:M[3]||(M[3]=C=>L(!0))},"Expand all"),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:M[4]||(M[4]=C=>L(!1))},"Collapse all")]),(ee(),se("svg",{ref_key:"svgRef",ref:r,class:"ra-modcanvas__svg",onWheel:M[6]||(M[6]=Ru((...C)=>Ve(c)&&Ve(c)(...C),["prevent"])),onPointerdown:M[7]||(M[7]=(...C)=>Ve(u)&&Ve(u)(...C))},[M[10]||(M[10]=sm('<defs><marker id="ra-mc-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" class="ra-modcanvas__arrow"></path></marker><marker id="ra-mc-arrow-uses" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" class="ra-modcanvas__arrow-uses"></path></marker><marker id="ra-mc-arrow-inherit" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" class="ra-modcanvas__arrow-inherit"></path></marker></defs>',1)),F("g",{transform:Ve(l)},[v.value.group?(ee(),se("g",bD,[F("rect",{x:v.value.group.x,y:v.value.group.y,width:v.value.group.w,height:v.value.group.h,rx:"14",class:"ra-modcanvas__group"},null,8,TD)])):Ut("",!0),(ee(!0),se(Ge,null,Qe(v.value.labels,C=>(ee(),se("text",{key:C.label,x:C.x,y:C.y,class:"ra-modcanvas__col-label"},fe(C.label),9,wD))),128)),(ee(!0),se(Ge,null,Qe(v.value.links,C=>(ee(),se("path",{key:C.key,d:C.d,class:Rt(["ra-modcanvas__link",S(C.from,C.to)]),"marker-end":"url(#ra-mc-arrow)"},null,10,AD))),128)),(ee(!0),se(Ge,null,Qe(v.value.boxes,C=>(ee(),pn(pD,{key:C.mod.module,box:C,tone:d(C),selected:C.mod.module===t.selectedMod,onToggle:O,onHover:M[5]||(M[5]=J=>o.value=J),onOpenClass:R},null,8,["box","tone","selected"]))),128))],8,ED)],544)),M[11]||(M[11]=F("div",{class:"ra-modcanvas__legend ra-text-dim"}," Arrow A → B: B imports A · inside a module: solid = uses, cyan = inherits · click a class for its CFG ",-1))]))}}),CD={key:0,class:"ra-ctrl-stack"},PD={class:"ra-flex-row",style:{"justify-content":"space-between"}},LD=["value"],DD=["value"],ID={class:"ra-deck-hero"},UD={style:{"margin-top":"8px","line-height":"1.55"}},OD={class:"ra-deck-grid"},ND=["onClick"],FD={class:"ra-flex-row",style:{"justify-content":"space-between"}},BD={class:"ra-text-dim"},kD={class:"ra-mono ra-text-dim"},zD=Vt({__name:"PagePhaseDetail",props:{phases:{},milestones:{},selectedPhaseId:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=ot(()=>n.phases.find(a=>a.id===n.selectedPhaseId)??n.phases[0]),s=ot(()=>r.value?n.milestones.filter(a=>a.phase_id===r.value.id):[]),o={1:"Establishes reliable local workstation startup, automated persistence of user audio preferences, and instant feedback controls between the desktop UI and the audio engine.",2:"Delivers real hardware microphone/headphone selection, ultra-low-latency browser monitoring, signal safety wiring, and side-by-side Raw vs. Processed A/B auditioning.",3:"Brings studio vocal clarity: automatic speaker echo cancellation (AEC), responsive noise gating against room hum, whisper boosting compression, and brickwall clip prevention.",4:"Adds surgical tone sculpting with live 80-bar voice spectrum metering and neural/dual-mic noise separation for loud mechanical keyboards or construction ambiance.",5:"Unlocks custom graph reordering, safe sandbox scripting, AI agent control over MCP, virtual cable auto-setup, and standalone desktop packaging."};return(a,l)=>r.value?(ee(),se("div",CD,[F("div",PD,[F("select",{class:"ra-field-input",style:{"max-width":"340px"},value:r.value.id,onChange:l[0]||(l[0]=c=>i("navigate",{page:"phase",p:c.target.value}))},[(ee(!0),se(Ge,null,Qe(t.phases,c=>(ee(),se("option",{key:c.id,value:c.id},"Phase "+fe(c.number)+": "+fe(c.title),9,DD))),128))],40,LD),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:l[1]||(l[1]=c=>i("navigate",{page:"main"}))},"Back to Main Hub")]),F("section",ID,[F("div",null,[F("h2",null,"Phase "+fe(r.value.number)+": "+fe(r.value.title),1),F("p",UD,fe(o[r.value.number]??r.value.goal),1)]),it(Ve(Dt),{label:`${r.value.done_count}/${r.value.total_count} Milestones Complete`,tone:"accent"},null,8,["label"])]),F("section",OD,[(ee(!0),se(Ge,null,Qe(s.value,c=>(ee(),se("article",{key:c.id,class:"ra-deck-card is-clickable",onClick:u=>i("navigate",{page:"milestone",m:c.id})},[F("div",FD,[F("strong",null,"Milestone "+fe(String(c.number).padStart(2,"0")),1),it(Ve(Dt),{label:c.status,tone:c.status==="done"?"ok":c.status==="in_progress"?"warn":"neutral"},null,8,["label","tone"])]),F("h4",null,fe(c.title),1),F("p",BD,fe(c.focus),1),F("span",kD,"Tasks: "+fe(c.done_tasks)+" / "+fe(c.total_tasks),1)],8,ND))),128))])])):Ut("",!0)}}),HD=["viewBox"],VD=["x1","y1","x2","y2"],GD=["x","y"],WD=["x","y","stroke"],$D=["x","y","fill"],XD=["x","y"],qD=Vt({__name:"CfgFlowchartSvg",props:{cfg:{}},setup(t){const e=t,n={entry:"#5e72e4",try:"#38bdf8",branch:"#fbbf24",loop:"#11cdef",except:"#fb6340",finally:"#a78bfa",return:"#2dce89",raise:"#f5365c",exit:"#546074",stmt:"#404b64"},i=ot(()=>{const o=new Map,a=new Map;for(const[f,h]of e.cfg.edges)a.set(f,[...a.get(f)??[],h]);o.set(0,0);const l=[0];for(;l.length>0;){const f=l.shift(),h=o.get(f)??0;for(const p of a.get(f)??[])!o.has(p)&&(o.get(p)??0)<h+1&&(o.set(p,h+1),l.push(p))}const c=new Map;for(const f of e.cfg.nodes){const h=o.get(f[0])??0;c.set(h,[...c.get(h)??[],f])}const u=new Map;for(const[f,h]of c.entries())h.forEach(([p,g,v],m)=>{u.set(p,{x:40+m*240,y:24+f*68,kind:g,label:v})});return u}),r=ot(()=>{let o=260;for(const a of i.value.values())o=Math.max(o,a.y+80);return o}),s=ot(()=>{let o=680;for(const a of i.value.values())o=Math.max(o,a.x+240);return o});return(o,a)=>(ee(),se("svg",{class:"ra-cfg-svg",viewBox:`0 0 ${s.value} ${r.value}`},[a[0]||(a[0]=F("defs",null,[F("marker",{id:"ra-cfg-arrow",markerWidth:"8",markerHeight:"6",refX:"7",refY:"3",orient:"auto"},[F("polygon",{points:"0 0, 8 3, 0 6",fill:"#7789f2"})])],-1)),(ee(!0),se(Ge,null,Qe(t.cfg.edges,(l,c)=>(ee(),se("g",{key:c},[i.value.get(l[0])&&i.value.get(l[1])?(ee(),se("line",{key:0,x1:i.value.get(l[0]).x+100,y1:i.value.get(l[0]).y+34,x2:i.value.get(l[1]).x+100,y2:i.value.get(l[1]).y,stroke:"#7789f2","stroke-width":"1.6","marker-end":"url(#ra-cfg-arrow)"},null,8,VD)):Ut("",!0),i.value.get(l[0])&&i.value.get(l[1])?(ee(),se("text",{key:1,x:(i.value.get(l[0]).x+i.value.get(l[1]).x)/2+106,y:(i.value.get(l[0]).y+34+i.value.get(l[1]).y)/2,fill:"#8a96a8","font-size":"10"},fe(l[2]),9,GD)):Ut("",!0)]))),128)),(ee(!0),se(Ge,null,Qe(Array.from(i.value.entries()),([l,c])=>(ee(),se("g",{key:l},[F("rect",{x:c.x,y:c.y,width:"200",height:"34",rx:"6",fill:"#161a23",stroke:n[c.kind]??"#404b64","stroke-width":"1.6"},null,8,WD),F("text",{x:c.x+8,y:c.y+13,fill:n[c.kind]??"#e2e8f0","font-size":"9","font-weight":"700"},fe(c.kind.toUpperCase()),9,$D),F("text",{x:c.x+8,y:c.y+26,fill:"#e2e8f0","font-size":"10","font-family":"monospace"},fe(c.label.slice(0,27)),9,XD)]))),128))],8,HD))}}),jD={class:"ra-uml-split"},YD={class:"ra-uml-sidebar"},KD={value:"all"},ZD=["value"],JD=["onClick"],QD={class:"ra-text-dim ra-mono"},e2={key:0,class:"ra-uml-canvas-wrap"},t2={class:"ra-flex-row",style:{"justify-content":"space-between","flex-wrap":"wrap"}},n2={class:"ra-text-dim ra-mono"},i2={class:"ra-flex-row"},r2={class:"ra-uml-svg",viewBox:"0 0 800 420"},s2=["x1","y1","x2","y2","stroke","stroke-dasharray"],o2=["onClick"],a2=["x","y","fill","stroke"],l2=["x","y"],c2=["x","y"],u2={class:"ra-flex-row",style:{"flex-wrap":"wrap","margin-top":"8px"}},f2=["onClick"],d2={key:0,class:"ra-text-dim"},h2=Vt({__name:"PageUmlGraph",props:{classes:{},edges:{},selectedClassId:{},selectedFnName:{}},emits:["navigate"],setup(t,{emit:e}){const n=t,i=e,r=Lt(""),s=Lt("all"),o=Lt(null),a=Lt(!1),l=ot(()=>Wh(n.classes.map(v=>v.module)).sort()),c=ot(()=>{const v=r.value.trim().toLowerCase();return n.classes.filter(m=>s.value!=="all"&&m.module!==s.value?!1:v?m.name.toLowerCase().includes(v)||m.module.toLowerCase().includes(v):!0)}),u=ot(()=>n.classes.find(v=>v.id===n.selectedClassId)??c.value[0]??null),f=ot(()=>{var m,d,S;return n.selectedFnName&&((m=o.value)!=null&&m.methods[n.selectedFnName])?n.selectedFnName:((S=(d=u.value)==null?void 0:d.methods[0])==null?void 0:S.name)??""}),h=ot(()=>{if(!u.value)return[];const v=u.value.id;return n.edges.filter(m=>m.srcId===v||m.dstId===v).slice(0,14)}),p=ot(()=>{if(!u.value)return{nodes:[],links:[]};const v=u.value,m=Wh(h.value.map(_=>_.srcId===v.id?_.dstId:_.srcId)).map(_=>n.classes.find(O=>O.id===_)).filter(_=>!!_),d=[{cls:v,x:310,y:185,center:!0}];m.forEach((_,O)=>{const R=O/Math.max(1,m.length)*Math.PI*2;d.push({cls:_,x:310+Math.cos(R)*240,y:185+Math.sin(R)*145,center:!1})});const S=new Map(d.map(_=>[_.cls.id,_])),y=h.value.map(_=>{const O=S.get(_.srcId),R=S.get(_.dstId);return!O||!R?null:{x1:O.x+85,y1:O.y+22,x2:R.x+85,y2:R.y+22,kind:_.kind}}).filter(_=>!!_);return{nodes:d,links:y}});async function g(v){a.value=!0;try{o.value=await Jy(v)}finally{a.value=!1}}return Gr(()=>{var v;return(v=u.value)==null?void 0:v.id},v=>{v!==void 0&&g(v)},{immediate:!0}),(v,m)=>(ee(),se("div",jD,[F("aside",YD,[F("strong",null,"Classes ("+fe(c.value.length)+" / "+fe(t.classes.length)+")",1),lc(F("input",{"onUpdate:modelValue":m[0]||(m[0]=d=>r.value=d),class:"ra-field-input",placeholder:"Filter class or module..."},null,512),[[fm,r.value]]),lc(F("select",{"onUpdate:modelValue":m[1]||(m[1]=d=>s.value=d),class:"ra-field-input"},[F("option",KD,"All Modules ("+fe(l.value.length)+")",1),(ee(!0),se(Ge,null,Qe(l.value,d=>(ee(),se("option",{key:d,value:d},fe(d),9,ZD))),128))],512),[[dx,s.value]]),(ee(!0),se(Ge,null,Qe(c.value,d=>{var S;return ee(),se("div",{key:d.id,class:Rt(["ra-uml-list-item",{"is-selected":((S=u.value)==null?void 0:S.id)===d.id}]),onClick:y=>{var _;return i("navigate",{page:"uml",cls:d.id,fn:(_=d.methods[0])==null?void 0:_.name})}},[F("strong",null,fe(d.name),1),F("span",QD,fe(d.module),1)],10,JD)}),128))]),u.value?(ee(),se("section",e2,[F("div",t2,[F("div",null,[F("h3",null,fe(u.value.name),1),F("span",n2,fe(u.value.file)+":"+fe(u.value.line)+" · "+fe(u.value.doc),1)]),F("div",i2,[it(Ve(Dt),{label:u.value.module,tone:"accent"},null,8,["label"]),F("button",{type:"button",class:"ra-btn ra-btn--sm",onClick:m[2]||(m[2]=d=>i("navigate",{page:"module",mod:u.value.module}))}," View Module Flow ")])]),(ee(),se("svg",r2,[(ee(!0),se(Ge,null,Qe(p.value.links,(d,S)=>(ee(),se("line",{key:S,x1:d.x1,y1:d.y1,x2:d.x2,y2:d.y2,stroke:d.kind==="inherits"?"#2dce89":"#5e72e4","stroke-width":"1.6","stroke-dasharray":d.kind==="uses"?"5 4":void 0},null,8,s2))),128)),(ee(!0),se(Ge,null,Qe(p.value.nodes,d=>(ee(),se("g",{key:d.cls.id,style:{cursor:"pointer"},onClick:S=>{var y;return i("navigate",{page:"uml",cls:d.cls.id,fn:(y=d.cls.methods[0])==null?void 0:y.name})}},[F("rect",{x:d.x,y:d.y,width:"170",height:"44",rx:"7",fill:d.center?"#1f2533":"#12151d",stroke:d.center?"#38bdf8":"#262c3b","stroke-width":"2"},null,8,a2),F("text",{x:d.x+10,y:d.y+18,fill:"#e2e8f0","font-size":"11","font-weight":"700"},fe(d.cls.name.slice(0,22)),9,l2),F("text",{x:d.x+10,y:d.y+34,fill:"#8a96a8","font-size":"9","font-family":"monospace"},fe(d.cls.methods.length)+" methods",9,c2)],8,o2))),128))])),F("div",null,[m[3]||(m[3]=F("strong",null,"Methods — Click Any Function to Render Live AST Control-Flow Graph",-1)),F("div",u2,[(ee(!0),se(Ge,null,Qe(u.value.methods,d=>(ee(),se("button",{key:d.name,type:"button",class:Rt(["ra-method-chip",{"is-active":f.value===d.name}]),onClick:S=>i("navigate",{page:"uml",cls:u.value.id,fn:d.name})},fe(d.name)+fe(d.signature),11,f2))),128))])]),a.value?(ee(),se("div",d2,"Loading CFG chunk...")):o.value&&f.value&&o.value.methods[f.value]?(ee(),pn(qD,{key:1,cfg:o.value.methods[f.value]},null,8,["cfg"])):Ut("",!0)])):Ut("",!0)]))}}),p2={class:"ra-app-root ra-deck-shell"},m2={class:"ra-deck-nav"},g2={class:"ra-deck-tabs"},_2=["onClick"],v2={class:"ra-deck-content"},x2={key:0,class:"ra-deck-card"},y2={key:1,class:"ra-deck-card"},S2=Vt({__name:"AppDeck",setup(t){const{nav:e,navigate:n}=tS(),i=Lt(null),r=Lt(""),s=[{id:"main",label:"1. Main Phases"},{id:"phase",label:"2. Phase Detail"},{id:"milestones",label:"3. Milestones"},{id:"milestone",label:"4. Milestone Detail"},{id:"uml",label:"5. UML & Function CFG"},{id:"module",label:"6. Module Flow"}];return ro(async()=>{try{i.value=await Zy()}catch(o){r.value=`Failed to load deck bundles: ${String(o)}`}}),(o,a)=>(ee(),se("div",p2,[F("nav",m2,[a[0]||(a[0]=F("div",{class:"ra-flex-row"},[F("strong",null,"ResonantAudio Architecture Deck")],-1)),F("div",g2,[(ee(),se(Ge,null,Qe(s,l=>F("button",{key:l.id,type:"button",class:Rt(["ra-btn ra-btn--sm",{"ra-btn--primary":Ve(e).page===l.id}]),onClick:c=>Ve(n)({page:l.id,p:Ve(e).p,m:Ve(e).m,mod:Ve(e).mod,cls:Ve(e).cls,fn:Ve(e).fn})},fe(l.label),11,_2)),64))])]),F("main",v2,[r.value?(ee(),se("div",x2,fe(r.value),1)):i.value?(ee(),se(Ge,{key:2},[Ve(e).page==="main"?(ee(),pn(vA,{key:0,phases:i.value.phases,metadata:i.value.metadata,onNavigate:Ve(n)},null,8,["phases","metadata","onNavigate"])):Ve(e).page==="phase"?(ee(),pn(zD,{key:1,phases:i.value.phases,milestones:i.value.milestones,"selected-phase-id":Ve(e).p,onNavigate:Ve(n)},null,8,["phases","milestones","selected-phase-id","onNavigate"])):Ve(e).page==="milestones"?(ee(),pn(IL,{key:2,milestones:i.value.milestones,onNavigate:Ve(n)},null,8,["milestones","onNavigate"])):Ve(e).page==="milestone"?(ee(),pn(JR,{key:3,milestones:i.value.milestones,"selected-id":Ve(e).m,tab:Ve(e).tab,classes:i.value.classes,onNavigate:Ve(n)},null,8,["milestones","selected-id","tab","classes","onNavigate"])):Ve(e).page==="uml"?(ee(),pn(h2,{key:4,classes:i.value.classes,edges:i.value.edges,"selected-class-id":Ve(e).cls,"selected-fn-name":Ve(e).fn,onNavigate:Ve(n)},null,8,["classes","edges","selected-class-id","selected-fn-name","onNavigate"])):(ee(),pn(RD,{key:5,modules:i.value.modules,classes:i.value.classes,edges:i.value.edges,"selected-mod":Ve(e).mod,onNavigate:Ve(n)},null,8,["modules","classes","edges","selected-mod","onNavigate"]))],64)):(ee(),se("div",y2,"Loading AST/CFG & Plan bundles..."))])]))}});yx(S2).mount("#ra-deck-root")});export default M2();
