// Shared shading: one patch on MeshStandardMaterial gives every surface wetness, rooms that keep light in, and screen-space reflections.
import * as THREE from 'three';
export const U = {
  uT: { value: 0 }, uWet: { value: 1 }, uRain: { value: 0 }, uRooms: { value: Array.from({ length: 10 }, () => new THREE.Vector4(9e9, 9e9, 9e9, 9e9)) }, uRoomH: { value: new Float32Array(10) }, uRoomId: { value: new Float32Array(10).fill(-9) }, uLR: { value: new Float32Array(10).fill(-1) },
  uPrev: { value: null }, uPrevD: { value: null }, uRes: { value: new THREE.Vector2(1, 1) }, uProj: { value: new THREE.Matrix4() }, uIProj: { value: new THREE.Matrix4() }, uSSR: { value: 1 }, uTA: { value: null }, uTN: { value: null }, uAmb: { value: 1 }, uLamp: { value: 0 }, uFlash: { value: 0 }, uWind: { value: 1 }, uBounce: { value: new THREE.Vector4() }, uBounceC: { value: new THREE.Color(0, 0, 0) }, uHL: { value: new THREE.Vector4() }
};
export const NOISE = /* glsl */`
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+1.),f.x),f.y); }
float fb(vec2 p){ return (vn(p)*.5+vn(p*2.03+7.1)*.25+vn(p*4.1+3.3)*.125+vn(p*8.2+1.7)*.0625)*1.067; }`;
const HEAD = /* glsl */`
precision highp sampler2DArray;
uniform float uT,uWet,uRain,uSSR,uAmb,uLamp,uWind; uniform vec4 uRooms[10]; uniform float uRoomH[10]; uniform float uRoomId[10]; uniform float uLR[10]; uniform sampler2D uPrev,uPrevD; uniform vec2 uRes; uniform mat4 uProj,uIProj; uniform sampler2DArray uTA,uTN; uniform vec4 uBounce,uHL; uniform vec3 uBounceC;
varying vec3 vW; varying vec3 vWN; float gRoom=-1.; float gAO=1.; float gRefl=0.; vec3 gBump=vec3(0.);
${NOISE}
float roomOf(vec3 p){ for(int i=0;i<10;i++){ vec4 r=uRooms[i]; if(p.x>r.x&&p.z>r.y&&p.x<r.z&&p.z<r.w&&p.y<uRoomH[i]) return uRoomId[i]; } return -1.; }
float lightRoom(int i){ float r=uLR[i]; return r<0.?(gRoom<0.?1.:.06):(abs(r-gRoom)<.5?1.:(gRoom<0.?.05:.0)); }
/* ripples from falling drops */
vec2 ripple(vec2 p){ vec2 o=vec2(0.); for(int k=0;k<2;k++){ vec2 q=p*(3.2+float(k)*1.9)+float(k)*5.3; vec2 c=floor(q); float h=h21(c); float t=fract(uT*(.9+h*.7)+h*7.); vec2 d=fract(q)-.5-(vec2(h21(c+3.1),h21(c+9.7))-.5)*.5; float r=length(d); float w=sin((r-t*.42)*46.)*smoothstep(.09,.0,abs(r-t*.42))*(1.-t); o+=normalize(d+1e-4)*w; } return o*uRain; }
/* previous frame as a mirror */
vec4 ssr(vec3 P, vec3 N, float rough){
  vec3 V=normalize(P); vec3 R=reflect(V,N); if(R.z>.35) return vec4(0.); float jit=h21(gl_FragCoord.xy+fract(uT)*61.); float st=.10+.9*jit*.25; vec3 q=P+N*.03; float s=.16; vec2 uv; float hit=0.; 
  for(int i=0;i<26;i++){ q+=R*s*(i==0?(.4+jit):1.); s*=1.17; vec4 c=uProj*vec4(q,1.); uv=c.xy/c.w*.5+.5; if(uv.x<0.||uv.x>1.||uv.y<0.||uv.y>1.||c.w<0.) break; float d=texture2D(uPrevD,uv).x; if(d>=.99999) continue; vec4 v=uIProj*vec4(uv*2.-1.,d*2.-1.,1.); float z=v.z/v.w; float dz=z-q.z; if(dz>0.&&dz<s*1.6+.25){ vec3 a=q-R*s/1.17,b=q; for(int k=0;k<5;k++){ vec3 m=(a+b)*.5; vec4 e=uProj*vec4(m,1.); vec2 w=e.xy/e.w*.5+.5; vec4 f=uIProj*vec4(w*2.-1.,texture2D(uPrevD,w).x*2.-1.,1.); if(f.z/f.w>m.z) b=m; else a=m; uv=w; } hit=1.; break; } }
  if(hit<.5) return vec4(0.); vec2 e=smoothstep(vec2(0.),vec2(.12),uv)*smoothstep(vec2(0.),vec2(.12),1.-uv); float bl=rough*2.4; vec3 c=texture2D(uPrev,uv).rgb*.4; for(int k=0;k<4;k++){ float a=float(k)*1.571+jit*6.283; c+=texture2D(uPrev,uv+vec2(cos(a),sin(a)*1.7)*bl*.016).rgb*.15; } return vec4(min(c,vec3(12.)),e.x*e.y*smoothstep(.35,-.1,R.z)); }
`;
/** surf: GLSL run where the base colour is known. It may change diffuseColor, tcR (rough), tcM (metal), tcE (emissive), tcN (world normal). */
export function patch(m, { vert = '', vertHead = '', surf = '', fragHead = '', skin = false, name = 'x', defines = {}, sss = 0, noAmbRoom = false } = {}) {
  m.customProgramCacheKey = () => 'tc_' + name; m.defines = Object.assign(m.defines || {}, defines);
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, m.userData.u || {});
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec3 vWN; uniform float uT,uWind,uRain;\n${NOISE}\n${vertHead}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${vert}`)
      .replace('#include <project_vertex>', `#include <project_vertex>\n vec4 tcw=vec4(transformed,1.); vec3 tcn=objectNormal;\n#ifdef USE_INSTANCING\n tcw=instanceMatrix*tcw; tcn=mat3(instanceMatrix)*tcn;\n#endif\n vW=(modelMatrix*tcw).xyz; vWN=normalize(mat3(modelMatrix)*tcn);`);
    let f = s.fragmentShader.replace('#include <common>', `#include <common>\n${HEAD}\n${fragHead}`)
      .replace('#include <map_fragment>', `#include <map_fragment>\n float tcR=roughness, tcM=metalness; vec3 tcE=vec3(0.); vec3 tcN=normalize(vWN)*(gl_FrontFacing?1.:-1.); gRoom=roomOf(vW+tcN*.06); float tcOut=gRoom<0.?1.:0.;\n${surf}\n`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(tcR,.03,1.);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=tcM;')
      .replace('#include <normal_fragment_begin>', skin ? '#include <normal_fragment_begin>' : 'vec3 normal=normalize((viewMatrix*vec4(tcN,0.)).xyz); vec3 nonPerturbedNormal=normal; float faceDirection=1.;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance+=tcE;');
    f = f.replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getPointLightInfo( pointLight, geometryPosition, directLight );', 'getPointLightInfo( pointLight, geometryPosition, directLight ); directLight.color*=lightRoom(UNROLLED_LOOP_INDEX);'))
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
 { float am=uAmb*(gRoom<0.?1.:${noAmbRoom ? '.35' : '.10'})*gAO; reflectedLight.indirectDiffuse*=am; reflectedLight.indirectSpecular*=am*(gRoom<0.?1.:.6);
   vec3 bd=uBounce.xyz-vW; float bl=dot(bd,bd); reflectedLight.indirectDiffuse+=BRDF_Lambert(material.diffuseColor)*uBounceC*uBounce.w*(.45+.55*max(0.,dot(tcN,bd/sqrt(bl+1e-3))))/(1.+bl*.55)*gAO;
#if NUM_POINT_LIGHTS > 0
   { vec3 fl=vec3(0.); for(int i=0;i<NUM_POINT_LIGHTS;i++){ vec3 d=pointLights[i].position+vViewPosition; float q=dot(d,d); float w=1.-smoothstep(.4,1.,sqrt(q)/max(pointLights[i].distance,.01)); fl+=pointLights[i].color*lightRoom(i)*w*(.7+.3*dot(normal,d/sqrt(q+1e-3)))/(q+2.5); } reflectedLight.indirectDiffuse+=BRDF_Lambert(material.diffuseColor)*fl*(gRoom>=0.?.62:.36)*gAO; }
#endif
   if(gRefl>.01&&uSSR>.5){ vec4 r=ssr(-vViewPosition,normal,material.roughness); float fr=.028+.972*pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),5.); reflectedLight.indirectSpecular=mix(reflectedLight.indirectSpecular,r.rgb*fr,r.a*gRefl); } }`);
    if (sss) f = f.replace('void RE_Direct_Physical(', 'void RE_Direct_X(').replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment.replace('float dotNL = saturate( dot( geometryNormal, directLight.direction ) );\n\tvec3 irradiance = dotNL * directLight.color;', `float ndl=dot( geometryNormal, directLight.direction ); float dotNL = saturate( ndl );\n\tvec3 irradiance = dotNL * directLight.color; vec3 wrap=max(vec3(0.),(vec3(ndl)+vec3(.34,.15,.10))/(1.+vec3(.34,.15,.10))); wrap*=wrap; vec3 scat=mix(vec3(dotNL),wrap,${sss.toFixed(2)})*directLight.color;`).replace('reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );', 'reflectedLight.directDiffuse += scat * BRDF_Lambert( material.diffuseColor );'));
    s.fragmentShader = f; m.userData.shader = s;
  }; return m;
}
/** tangent frame from derivatives; st has v pointing down the image, maps store y down */
export const BUMP = /* glsl */`
vec3 bump(vec3 N, vec2 st, vec3 nm, float k){ vec3 dp1=dFdx(vW),dp2=dFdy(vW); vec2 d1=dFdx(st),d2=dFdy(st); vec3 q=cross(dp2,N),r=cross(N,dp1); vec3 T=q*d1.x+r*d2.x,B=q*d1.y+r*d2.y; float d=max(dot(T,T),dot(B,B)); float s=d==0.?0.:inversesqrt(d); return normalize(T*s*nm.x*k+B*s*nm.y*k+N*max(nm.z,.2)); }`;
export const WETTEN = /* glsl */`
{ float up=smoothstep(.35,.9,tcN.y); float wt=uWet*tcOut; float pn=fb(vW.xz*.23+11.)*.8+.2*fb(vW.xz*.9); float pud=PUD*smoothstep(PLO,PLO+.10,pn)*up*wt; diffuseColor.rgb*=mix(1.,.52,wt*(.35+.65*up)); tcR=mix(tcR,tcR*.42,wt*(.45+.55*up)); tcR=mix(tcR,.035,pud); diffuseColor.rgb*=mix(1.,.42,pud); vec3 fl=vec3(0.,1.,0.); vec2 rp=ripple(vW.xz)*.14; tcN=normalize(mix(tcN,fl,pud*.96)+vec3(rp.x,0.,rp.y)*pud); gRefl=max(pud,up*smoothstep(.42,.16,tcR)); }`;
