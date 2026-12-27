// Every material in the game.
import * as THREE from 'three'; import { patch, BUMP, WETTEN, NOISE, U } from './shade.js';
const std = (o) => new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, envMapIntensity: 1, ...o });
const wet = (pud, lo = '.56') => WETTEN.replaceAll('PUD', pud).replaceAll('PLO', lo);
export const LIDX = {};                                     // layer name -> index, filled by the loader
const TEXF = /* glsl */`vec4 tA(vec2 st,float l){ return texture(uTA,vec3(st,l)); } vec3 tN(vec2 st,float l){ vec3 n=texture(uTN,vec3(st,l)).xyz; gAO*=mix(1.,n.z,.9); vec2 q=n.xy*2.-1.; return vec3(q,sqrt(max(.05,1.-dot(q,q)))); }`;
const sv = `attribute vec4 aC; attribute vec4 aM; attribute float aF; attribute vec2 aUV; varying vec4 vC; varying vec4 vM; varying float vF; varying vec2 vS; varying float vR;`;
const svv = `vC=aC; vM=aM; vF=aF; vS=vec2(aUV.x,-aUV.y);
#ifdef USE_INSTANCING
 vR=h21(instanceMatrix[3].xz*.37);
#else
 vR=h21(floor(position.xz*.05));
#endif
`;
const sf = `varying vec4 vC; varying vec4 vM; varying float vF; varying vec2 vS; varying float vR;\n${TEXF}\n${BUMP}`;
const has = (n) => `(mod(floor((vF+.5)/${n}.),2.)>.5)`;
const SURF = /* glsl */`
 vec3 base=vC.rgb*(${has(512)}?4.5:1.); float rg=vM.y, mt=vM.z; vec3 gn=tcN; float ly=floor(vM.x*255.+.5);
 if(ly<250.){ vec2 st=vS; vec4 t=tA(st,ly); vec3 n=tN(st,ly); diffuseColor.rgb=t.rgb*base; tcR=t.a*rg; tcN=bump(tcN,st,n,.9); } else { diffuseColor.rgb=base; tcR=rg; }
 tcM=mt; vec3 an=abs(gn); vec2 q=an.y>.6?vW.xz:(an.x>an.z?vW.zy:vW.xy); float g=fb(q*.55+3.); float stn=fb(vec2((an.x>an.z?vW.z:vW.x)*3.1,vW.y*.22));
 if(${has(64)}){ float r=vR*7.; vec3 pc=r<1.?vec3(.40,.41,.42):r<2.?vec3(.022,.024,.028):r<3.?vec3(.26,.022,.018):r<4.?vec3(.46,.45,.41):r<5.?vec3(.035,.075,.16):r<6.?vec3(.05,.10,.085):vec3(.17,.16,.14); diffuseColor.rgb=pc*mix(.8,1.,vC.g); float dt=smoothstep(.35,.8,g+(.55-vW.y*.0)*.12); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.075,.062,.046),dt*.55); tcR=mix(.24,.8,dt*.8); float ru=smoothstep(.70,.76,fb(q*2.6+vR*30.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.13,.05,.02),ru); tcR=mix(tcR,.95,ru); }
 if(${has(32)}){ float ru=smoothstep(.60,.68,fb(q*3.1+vR*9.)*.75+.25*g); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.15,.062,.025)*(.5+g),ru); tcR=mix(tcR,.95,ru); tcM*=1.-ru; diffuseColor.rgb*=mix(1.,.55,smoothstep(.45,.8,stn)); }
 if(${has(16)}){ vec2 w=vec2(vS.x+vS.y,vS.x-vS.y)*9.; vec2 l=abs(fract(w)-.5); if(max(l.x,l.y)<.44) discard; }
 if(ly>=250.) diffuseColor.rgb*=mix(1.,.62+.6*g,.55); float ind=gRoom<0.?1.:.55; diffuseColor.rgb*=mix(1.,mix(.50,1.08,smoothstep(.22,.62,stn)),.55*(1.-an.y)*ind); diffuseColor.rgb*=mix(1.,.62+.62*g,.4);
 if(${has(128)}){ vec2 hs=vec2(an.x>an.z?vW.z:vW.x,vW.y); float rb=abs(fract(hs.x*26.)-.5)*2.; float rr=abs(fract(hs.y*9.)-.5)*2.; diffuseColor.rgb=mix(vec3(.10,.105,.11),vec3(.62,.64,.65),rb*rb)*(.55+.45*smoothstep(.0,.25,1.-rr)); tcR=.12; tcM=.35; float on=uHL.w*smoothstep(1.9,1.2,distance(vW,uHL.xyz)); tcE=vec3(1.,.86,.62)*on*(5.+7.*rb); }
 float hgt=an.y<.5?smoothstep(.55,.0,fract(vW.y*.0)+0.):0.;
 if(${has(4)}) tcE=base*vM.w*6.; if(${has(8)}) tcE=base*(vM.w*8.+uLamp*(gRoom<0.?2.2:.0)); if(${has(256)}) tcE=diffuseColor.rgb*.012;
 if(${has(2)}){ tcR=.05+.25*smoothstep(.5,.8,g); }
`;
export function staticMat(opts = {}) {
  const m = std({ side: opts.double ? THREE.DoubleSide : THREE.FrontSide }); return patch(m, { name: 'static' + (opts.fp ? 'fp' : ''), vertHead: sv, vert: svv, fragHead: 'uniform float uFlash;\n' + sf, surf: SURF + (opts.fp ? 'gRoom=gRoom; tcR=max(tcR*(1.-.35*uWet*tcOut),.08);' : `float isF=${has(1)}?1.:0.;` + wet('(.35+.65*isF)', '(isF>.5?.54:.70)') + ' if(gRoom>=0.&&isF>.5&&tcN.y>.8){ gRefl=smoothstep(.5,.2,tcR)*.8; }') });
}
export function glassMat() {
  const m = new THREE.MeshStandardMaterial({ color: 0x0a0f10, roughness: .06, metalness: 0, transparent: true, opacity: .34, depthWrite: false, side: THREE.DoubleSide }); return patch(m, { name: 'glass', vertHead: sv, vert: svv, fragHead: sf, surf: `vec2 q=abs(tcN.x)>.6?vW.zy:abs(tcN.y)>.6?vW.xz:vW.xy; float d=fb(q*1.7+4.); float s=smoothstep(.52,.9,fb(vec2(q.x*7.,q.y*.7))); diffuseColor.rgb=mix(vec3(.010,.014,.015),vec3(.17,.16,.14),d*.35+s*.3); diffuseColor.a=clamp(.26+d*.24+s*.25,0.,.9); tcR=.05+d*.3; float beads=smoothstep(.72,.78,vn(q*70.))*uWet*tcOut; tcN=normalize(tcN+vec3(beads*.2)); ` });
}
export function roadMat() {
  const m = std({}); return patch(m, {
    name: 'road', vertHead: 'attribute vec2 aUV; attribute float aK; varying vec2 vS; varying float vK;', vert: 'vS=aUV; vK=aK;', fragHead: `varying vec2 vS; varying float vK;\n${TEXF}\n${BUMP}\nuniform float uL[8];`,
    surf: /* glsl */`
 vec2 w=vec2(vW.x,vW.z); float k=floor(vK+.5); float big=fb(w*.09), md=fb(w*.7+3.);
 vec2 s1=w*.30, s2=w*.23; float l1=uL[0]; vec4 t=tA(s1,l1); vec3 n=tN(s1,l1); if(k>2.5){ t=tA(w*.27,uL[1]); n=tN(w*.27,uL[1]); } vec4 mu=tA(s2,uL[2]); vec3 mn=tN(s2,uL[2]);
 float edge=0.; if(k<.5) edge=smoothstep(4.3,5.5,abs(vS.x)+md*1.1-.4); else if(k<1.5) edge=smoothstep(5.1,6.1,abs(vS.x)+md*.7-.3)*.5; else if(k<2.5) edge=smoothstep(.2,2.6,abs(vS.x)+md*2.2-.6); else edge=smoothstep(.56,.72,big*.6+md*.45);
 vec3 c=t.rgb*(k<1.5?vec3(.62,.63,.66):vec3(.86,.85,.83)); float r=t.a; 
 if(k<.5){ float wr=smoothstep(.35,.62,fb(w*3.1)+.12); float ln=smoothstep(.075,.055,abs(abs(vS.x)-4.15)); float dash=smoothstep(.07,.05,abs(vS.x))*step(fract(vS.y/9.),.62); c=mix(c,vec3(.52,.52,.48),ln*wr*.8); c=mix(c,vec3(.55,.36,.05),dash*wr*.85); float tyre=exp(-pow((abs(abs(vS.x)-2.05)-.82)/.28,2.)); c*=1.-.22*tyre; }
 c=mix(c,mu.rgb*vec3(.80,.74,.66),edge); r=mix(r,mu.a*.9,edge); n=normalize(mix(n,mn,edge)); c*=.70+.55*big; diffuseColor.rgb=c; tcR=r; tcN=bump(tcN,s1,n,mix(.85,1.4,edge));` + wet('(k>2.5?.85:1.)', '(k>2.5?.60:.50+.10*step(.5,k)-.10*edge)')
  });
}
export function terrainMat() {
  const m = std({}); return patch(m, {
    name: 'terrain', vertHead: 'attribute vec4 aC; varying vec4 vC;', vert: 'vC=aC;', fragHead: `varying vec4 vC;\n${TEXF}\n${BUMP}\nuniform float uL[8];`,
    surf: /* glsl */`
 vec2 w=vW.xz; vec2 sa=w*.33, sb=vec2(w.x*.8-w.y*.6,w.x*.6+w.y*.8)*.29, sc=w*.26; vec3 an=abs(tcN); vec2 sr=(an.x>an.z?vW.zy:vW.xy)*.16;
 vec4 A=tA(sa,uL[3]),B=tA(sb,uL[4]),C=tA(sr,uL[5]),D=tA(sc,uL[2]); float n1=fb(w*.6+9.); vec4 h=vec4(dot(A.rgb,vec3(.4)),dot(B.rgb,vec3(.5)),dot(C.rgb,vec3(.4)),dot(D.rgb,vec3(.6))); vec4 g=vec4(vC.r*(1.1-vC.g)*(.6+n1),vC.g*(.6+n1*.7),vC.b*1.7,vC.a*(.5+n1)); g=g+h*.6*step(.02,g); float mx=max(max(g.x,g.y),max(g.z,g.w))-.18; g=max(g-mx,0.); g/=max(dot(g,vec4(1.)),1e-4);
 vec3 c=A.rgb*vec3(.72,.60,.48)*g.x+B.rgb*vec3(.62,.70,.45)*g.y+C.rgb*vec3(.72,.72,.70)*g.z+D.rgb*vec3(.80,.74,.66)*g.w; tcR=dot(vec4(A.a,B.a,C.a,D.a),g); vec3 n=tN(sa,uL[3])*g.x+tN(sb,uL[4])*g.y+tN(sr,uL[5])*g.z+tN(sc,uL[2])*g.w; gAO=mix(1.,gAO,.35); tcN=bump(tcN,sa,normalize(n),1.3); c*=.62+.6*fb(w*.11); diffuseColor.rgb=c;` + wet('(g.w*.9)', '.60')
  });
}
/** leaves, needles, grass: alpha cut, light coming through, wind */
export function plantMat(map, o = {}) {
  const m = std({ map, side: THREE.DoubleSide, alphaTest: o.cut ?? .42, alphaToCoverage: true, vertexColors: false }); m.userData.u = { uTint: { value: new THREE.Color(...(o.tint || [1, 1, 1])) }, uTint2: { value: new THREE.Color(...(o.tint2 || o.tint || [1, 1, 1])) } };
  return patch(m, {
    name: 'plant' + (o.key || ''), vertHead: 'attribute float aW; varying float vAO; varying float vR;', vert: `{ vec3 ip=vec3(0.);
#ifdef USE_INSTANCING
 ip=instanceMatrix[3].xyz;
#endif
 vR=h21(ip.xz); float ph=dot(ip.xz,vec2(.11,.13)); float g=.55+.45*sin(uT*.55+ph*3.)*sin(uT*.31+ph*1.7); float s=sin(uT*1.6+ph*6.)*.6+sin(uT*3.1+ph*13.+position.y)*.3; transformed.xz+=vec2(s,s*.6)*g*aW*${(o.wind ?? .12).toFixed(3)}*uWind; transformed+=vec3(sin(uT*7.+position.x*9.+position.y*5.),0.,cos(uT*8.3+position.z*9.))*.008*aW*uWind; vAO=clamp(${o.ao || '1.'},0.,1.); }`, fragHead: 'varying float vAO; varying float vR; uniform vec3 uTint,uTint2;',
    surf: `diffuseColor.rgb*=mix(uTint,uTint2,vR)*mix(.45,1.,vAO); tcR=.62; gAO=mix(.35,1.,vAO); diffuseColor.rgb*=mix(1.,.72,uWet*tcOut); tcR=mix(tcR,.38,uWet*tcOut); tcN=normalize(mix(tcN,vec3(0.,1.,0.),${(o.up ?? .45).toFixed(2)}));`
  });
}
export function barkMat(map) { const m = std({ map }); return patch(m, { name: 'bark', surf: 'diffuseColor.rgb*=vec3(.62,.58,.54); tcR=.9;' + wet('0.') }); }
// ---------------------------------------------------------------- people
const jaw = `attribute vec4 aC; varying vec4 vC;`, jawv = `vC=aC;`;
export const JAWH = `attribute vec4 aC; varying vec4 vC; uniform float uJaw; uniform vec3 uJawP;`;
const JAWV = `vC=aC; { float a=uJaw*aC.x; vec3 p=transformed-uJawP; float c=cos(a),s=sin(a); transformed=vec3(p.x,p.y*c-p.z*s,p.y*s+p.z*c)+uJawP; }`;
const bloodF = `uniform float uGore; `;
export function skinMat(D, N, u, o = {}) {
  const m = std({ map: D, normalMap: N, normalScale: new THREE.Vector2(.8, .8) }); m.userData.u = u; return patch(m, { name: 'skin' + (o.live ? 'L' : ''), skin: true, sss: o.live ? .85 : .55, vertHead: JAWH, vert: JAWV, fragHead: `varying vec4 vC; ${bloodF}`, surf: `vec3 bc=diffuseColor.rgb; float bl=clamp((bc.r-max(bc.g,bc.b)*1.45)*9.,0.,1.); tcR=${o.live ? '.52' : '.66'}-.36*bl; tcR=mix(tcR,tcR*.62,uWet*tcOut); ${o.live ? '' : 'diffuseColor.rgb=pow(diffuseColor.rgb,vec3(.80))*vec3(.98,.95,.90);'} float ug=uGore*smoothstep(.30,.62,fb(vW.xy*9.+vW.z*7.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.07,.004,.003),ug); tcR=mix(tcR,.16,ug); gAO=mix(.55,1.,vC.z);` });
}
export function clothMat(D, N, u) {
  const m = std({ map: D, normalMap: N, side: THREE.DoubleSide }); m.userData.u = u; return patch(m, { name: 'cloth', skin: true, sss: .2, vertHead: JAWH, vert: JAWV, fragHead: `varying vec4 vC; ${bloodF}`, surf: `vec3 bc=diffuseColor.rgb; float bl=clamp((bc.r-max(bc.g,bc.b)*1.5)*8.,0.,1.); tcR=.92-.42*bl; tcR=mix(tcR,tcR*.80,uWet*tcOut); diffuseColor.rgb*=mix(1.,.62,uWet*tcOut); float ug=uGore*smoothstep(.34,.66,fb(vW.xy*6.+vW.z*5.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.055,.004,.003),ug); tcR=mix(tcR,.2,ug);` });
}
export function eyeMat(u, live = false) {
  const m = std({ color: 0xffffff }); m.userData.u = u; return patch(m, { name: 'eye' + (live ? 'L' : ''), skin: true, vertHead: JAWH + 'varying vec2 vE;', vert: JAWV + 'vE=uv;', fragHead: 'varying vec4 vC; varying vec2 vE;', surf: `vec2 q=(vE-.5)*2.; float r=length(q); float a=atan(q.y,q.x); float ir=smoothstep(.30,.285,r); float v=smoothstep(.60,.72,fb(vec2(a*5.,r*3.)))*smoothstep(.3,.9,r); vec3 sc=${live ? 'vec3(.70,.66,.62)' : 'mix(vec3(.52,.47,.38),vec3(.34,.10,.07),v*.8+smoothstep(.45,1.,r)*.45)'}; float st=.7+.5*vn(vec2(a*22.,r*4.)); vec3 ic=${live ? 'vec3(.10,.055,.03)' : 'vec3(.46,.50,.47)'}*st; ic=mix(ic,vec3(${live ? '.004' : '.20,.22,.21'}),smoothstep(.13,.10,r)); ic*=mix(.45,1.,smoothstep(.30,.24,r)); diffuseColor.rgb=mix(sc,ic,ir); tcR=.09; tcE=${live ? 'vec3(0.)' : 'diffuseColor.rgb*.006'};` });
}
export function teethMat(u, live = false) {
  const m = std({ color: 0xffffff }); m.userData.u = u; return patch(m, { name: 'teeth' + (live ? 'L' : ''), skin: true, vertHead: JAWH, vert: JAWV, fragHead: 'varying vec4 vC;', surf: `float n=fb(vW.xy*160.+vW.z*90.); vec3 t=${live ? 'vec3(.62,.58,.50)' : 'mix(vec3(.46,.36,.19),vec3(.09,.045,.02),smoothstep(.42,.75,n))'}; diffuseColor.rgb=mix(vec3(.11,.016,.014)*(.5+n),t,vC.y); tcR=.24; gAO=.55;` });
}
export function hairMat(map, u, col = [.02, .016, .014]) {
  const m = std({ map, side: THREE.DoubleSide, alphaTest: .32, alphaToCoverage: true }); m.userData.u = { ...u, uHair: { value: new THREE.Color(...col) } }; return patch(m, { name: 'hair', skin: true, vertHead: JAWH, vert: JAWV, fragHead: 'varying vec4 vC; uniform vec3 uHair;', surf: `diffuseColor.rgb=uHair*(.45+1.1*diffuseColor.r)*(.6+.8*vC.y); tcR=mix(.52,.30,uWet*tcOut); gAO=mix(.45,1.,vC.z);` });
}
export const NOISE_ = NOISE;
/** stains and paper lying on other surfaces */
export function decal(m, key, inst) {
  return patch(m, { name: 'decal' + key, vertHead: inst ? 'attribute vec4 aR; ' : '', vert: inst ? '\n#ifdef USE_MAP\n vMapUv=mix(aR.xy,aR.zw,vec2(uv.x,1.-uv.y));\n#endif\n' : '', surf: 'if(diffuseColor.a<.02) discard; float bl=clamp((diffuseColor.r-max(diffuseColor.g,diffuseColor.b)*1.4)*9.,0.,1.); diffuseColor.rgb*=mix(vec3(.8),vec3(.55,.30,.30),bl); tcR=mix(.8,.12,bl); tcR=mix(tcR,tcR*.5,uWet*tcOut*(1.-bl)); gRefl=0.;' });
}
