const out=document.getElementById('c'),g=out.getContext('2d'),W=1080,H=1920,TAU=Math.PI*2;
const gc=document.createElement('canvas');gc.width=W;gc.height=H;
const gl=gc.getContext('webgl2',{antialias:true,preserveDrawingBuffer:true});
/* ---------- tiny 3D engine ---------- */
const V={add:(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub:(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul:(a,s)=>[a[0]*s,a[1]*s,a[2]*s],
 len:a=>Math.hypot(...a),norm:a=>{const l=Math.hypot(...a)||1;return[a[0]/l,a[1]/l,a[2]/l]},cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot:(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]};
const mm=(a,b)=>{const o=new Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o};
const basis=(x,y,z,p)=>[...x,0,...y,0,...z,0,...p,1];
const persp=(f,a,n,fa)=>{const t=1/Math.tan(f/2);return[t/a,0,0,0,0,t,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0]};
const ortho=(s,n,fa)=>[1/s,0,0,0,0,1/s,0,0,0,0,-2/(fa-n),0,0,0,-(fa+n)/(fa-n),1];
const look=(e,c)=>{const z=V.norm(V.sub(e,c)),x=V.norm(V.cross([0,1,0],z)),y=V.cross(z,x);return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-V.dot(x,e),-V.dot(y,e),-V.dot(z,e),1]};
function prog(v,f){const p=gl.createProgram();[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]].forEach(([t,s])=>{const h=gl.createShader(t);gl.shaderSource(h,'#version 300 es\nprecision highp float;\n'+s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(h);gl.attachShader(p,h)});gl.bindAttribLocation(p,0,'p');gl.bindAttribLocation(p,1,'n');gl.linkProgram(p);return p}
const depthP=prog('in vec3 p;uniform mat4 M,L;void main(){gl_Position=L*M*vec4(p,1);}','out vec4 o;void main(){o=vec4(1);}');
const mainP=prog(`in vec3 p,n;uniform mat4 M,L,VP;out vec3 N,Wp;out vec4 S;
void main(){vec4 w=M*vec4(p,1);Wp=w.xyz;N=transpose(inverse(mat3(M)))*n;S=L*w;gl_Position=VP*w;}`,
`in vec3 N,Wp;in vec4 S;uniform vec3 col,eye,key,rim,amb,fog;uniform float em,spec,alpha;uniform highp sampler2DShadow sm;out vec4 o;
void main(){vec3 n=normalize(N),v=normalize(eye-Wp),l=normalize(vec3(.45,.8,.55));
 vec3 s=S.xyz/S.w*.5+.5;float sh=1.;if(s.x>0.&&s.x<1.&&s.y>0.&&s.y<1.){sh=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)sh+=texture(sm,vec3(s.xy+vec2(i,j)/900.,s.z-.004));sh/=9.;}
 float d=max(dot(n,l),0.)*sh,w=.5+.5*n.y;
 vec3 c=col*(amb*(.55+.45*w)+key*d)+rim*pow(1.-max(dot(n,v),0.),3.)*.9+key*spec*pow(max(dot(n,normalize(l+v)),0.),40.)*sh;
 c=mix(c,col,em);c=mix(c,fog,clamp((length(eye-Wp)-24.)/30.,0.,.85));o=vec4(c,alpha);}`);
function mesh(verts){const vao=gl.createVertexArray();gl.bindVertexArray(vao);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(verts),gl.STATIC_DRAW);
 gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,24,0);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.FLOAT,false,24,12);return{vao,n:verts.length/6}}
/* surface of revolution from a profile [r,y,nr,ny] */
function lathe(prof,seg=28,a0=0,a1=TAU){const v=[];for(let i=0;i<prof.length-1;i++)for(let j=0;j<seg;j++){const q=(k,m)=>{const[r,y,nr,ny]=prof[k],a=a0+(a1-a0)*m/seg;return[r*Math.cos(a),y,r*Math.sin(a),nr*Math.cos(a),ny,nr*Math.sin(a)]};
 v.push(...q(i,j),...q(i+1,j),...q(i+1,j+1),...q(i,j),...q(i+1,j+1),...q(i,j+1))}return mesh(v)}
const arc=(a0,a1,n,r,y)=>Array.from({length:n+1},(_,i)=>{const a=a0+(a1-a0)*i/n;return[r*Math.cos(a),y+r*Math.sin(a),Math.cos(a),Math.sin(a)]});
const sphere=lathe(arc(-Math.PI/2,Math.PI/2,18,1,0));
const cap=lathe(arc(.05,Math.PI/2,10,1,0));
const cube=(()=>{const v=[];for(const[n,a,b]of[[[0,0,1],[1,0,0],[0,1,0]],[[0,0,-1],[-1,0,0],[0,1,0]],[[1,0,0],[0,0,-1],[0,1,0]],[[-1,0,0],[0,0,1],[0,1,0]],[[0,1,0],[1,0,0],[0,0,-1]],[[0,-1,0],[1,0,0],[0,0,1]]]){
 const q=(i,j)=>[...V.add(n,V.add(V.mul(a,i),V.mul(b,j))).map(x=>x*.5),...n];v.push(...q(-1,-1),...q(1,-1),...q(1,1),...q(-1,-1),...q(1,1),...q(-1,1))}return mesh(v)})();
const cyl=lathe([[0,-.5,0,-1],[1,-.5,0,-1],[1,-.5,1,0],[1,.5,1,0],[1,.5,0,1],[0,.5,0,1]],48);
const cone=lathe([[1,-.5,1,0],[.08,.5,1,0]],32);
const caps={};
function capsuleMesh(r0,r1,L){const k=[r0,r1,L].map(x=>x.toFixed(2)).join();if(!caps[k])caps[k]=lathe([...arc(-Math.PI/2,0,8,r0,0),...arc(0,Math.PI/2,8,r1,L)],20);return caps[k]}
let list=[],glows=[];
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255);
const put=(m,M,c,o={})=>list.push({m,M,c:hex(c),...o});
const ball=(p,s,c,o)=>{const S=Array.isArray(s)?s:[s,s,s];put(sphere,basis([S[0],0,0],[0,S[1],0],[0,0,S[2]],p),c,o)};
const box=(p,s,c,o,ry=0)=>put(cube,basis([Math.cos(ry)*s[0],0,-Math.sin(ry)*s[0]],[0,s[1],0],[Math.sin(ry)*s[2],0,Math.cos(ry)*s[2]],p),c,o);
function capsule(a,b,r0,r1,c,o,flat=1){const d=V.sub(b,a),L=V.len(d),y=V.norm(d);let x=V.norm(V.cross(y,[0,0,1]));if(!V.len(x))x=[1,0,0];const z=V.cross(x,y);put(capsuleMesh(r0,r1,L),basis(x,y,V.mul(z,flat),a),c,o)}
/* ---------- character ---------- */
const POSE={
 sing:{l:[.5,.7,.5],r:[.45,2.6,.9],ll:[.1,0],rl:[.1,0],lean:0,tilt:.05},
 reach:{l:[1.9,.2,.3],r:[.45,2.6,.9],ll:[.3,-.1],rl:[.08,0],lean:.12,tilt:-.2},
 belt:{l:[1.2,.9,.8],r:[.6,2.5,1],ll:[.28,0],rl:[.28,0],lean:-.08,tilt:-.3},
 heart:{l:[.2,1.9,1.3],r:[.45,2.6,.9],ll:[.05,0],rl:[.2,-.2],lean:.08,tilt:.22},
 wide:{l:[2.3,.3,.2],r:[.55,2.5,1],ll:[.35,0],rl:[.35,0],lean:0,tilt:-.25},
 shock:{l:[.8,2.0,1.1],r:[.5,2.4,1],ll:[.03,0],rl:[.03,0],lean:0,tilt:.05},
 wave:{l:[2.6,.3,.3],r:[.45,2.6,.9],ll:[.1,0],rl:[.1,0],lean:0,tilt:.2},
 armsup:{l:[2.9,.2,.2],r:[2.9,.2,.3],ll:[.08,0],rl:[.08,0],lean:-.05,tilt:0},
 hips:{l:[.6,1.9,.5],r:[.6,1.9,.5],ll:[.05,0],rl:[.05,0],lean:0,tilt:.1},
 point:{l:[1.5,.2,.9],r:[.45,2.6,.9],ll:[.1,0],rl:[.2,-.1],lean:.1,tilt:-.1},
 clap:{l:[1.0,1.9,1.4],r:[1.0,1.9,1.4],ll:[.05,0],rl:[.05,0],lean:.05,tilt:0},
 shrug:{l:[.7,1.6,.6],r:[.7,1.6,.6],ll:[.05,0],rl:[.05,0],lean:0,tilt:.3},
 stepL:{l:[.9,1.2,.7],r:[.45,2.6,.9],ll:[.5,-.2],rl:[-.1,0],lean:.1,tilt:.1},
 stepR:{l:[1.4,.5,.5],r:[.45,2.6,.9],ll:[-.1,0],rl:[.5,-.2],lean:-.1,tilt:-.1},
 crouch:{l:[.9,1.0,.8],r:[.45,2.6,.9],ll:[.7,-.9],rl:[.7,-.9],lean:.18,tilt:0},
 bang:{l:[1.2,1.3,.8],r:[.45,2.6,.9],ll:[.15,0],rl:[.15,0],lean:.38,tilt:.1},
 bow:{l:[.2,.3,.2],r:[.2,.3,.3],ll:[.05,0],rl:[.05,0],lean:.7,tilt:0},
 chop:{l:[1.3,1.2,1.0],r:[.45,2.6,.9],ll:[.2,0],rl:[.2,0],lean:.1,tilt:-.05},
 pointup:{l:[2.9,.3,.5],r:[.45,2.6,.9],ll:[.1,0],rl:[.1,0],lean:-.1,tilt:-.2},
 sit:{l:[.35,.3,.4],r:[.35,.3,.4],ll:[.1,0],rl:[.1,0],lean:0,tilt:.2}};
const STYLES={pop:['sing','reach','heart','belt'],dance:['stepL','armsup','stepR','clap'],rap:['chop','bang','point','hips'],hype:['wave','armsup','wide','crouch'],chill:['shrug','hips','heart','sing'],mix:['wave','stepL','chop','heart','clap','reach']};
const STYLE_BPM={pop:72,dance:108,rap:90,hype:120,chill:60,mix:84};
const cl=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),ease=t=>{t=cl(t);return t*t*(3-2*t)},lerp=(a,b,t)=>a+(b-a)*t;
const mix=(a,b,t)=>{const o={};for(const k in a)o[k]=Array.isArray(a[k])?a[k].map((v,i)=>lerp(v,b[k][i],t)):lerp(a[k],b[k],t);return o};
function person(pos,yaw,pose,o){
 const c=Math.cos(yaw),s=Math.sin(yaw),RL=o.roll||0,cr=Math.cos(RL),sr=Math.sin(RL),P=p=>{const x=p[0]*cr-p[1]*sr,y=p[0]*sr+p[1]*cr;return[pos[0]+x*c+p[2]*s,pos[1]+y,pos[2]-x*s+p[2]*c]};
 const cap2=(a,b,r0,r1,col,f)=>capsule(P(a),P(b),r0,r1,col,{spec:.08},f),
  sp=(p,r,col,e={})=>{const S=Array.isArray(r)?r:[r,r,r];put(sphere,basis([c*S[0],0,-s*S[0]],[0,S[1],0],[s*S[2],0,c*S[2]],P(p)),col,e)};
 if(o.chicken)o={...o,top:'#ffe04a',pants:'#ff8c1a',shoe:'#ff8c1a',long:0};
 const{skin='#f2bd97',top='#ff4f8b',pants='#2f2a66',hair='#2a1610',shoe='#f4f4fa',long=1,mic=0,mood='smile',t=0}=o;
 const bob=pose.bob||0,leg=(q,side)=>{const kl=side<0?o.kL:o.kR;if(kl>0){const th=kl*1.65,ph_=th*.2,k=[side*(.3+Math.sin(th)*.4),-Math.cos(th)*1.3,Math.sin(th)*1.2];return[k,[k[0],k[1]-Math.cos(ph_)*1.25,k[2]-Math.sin(ph_)*1.25]]}const a=q[0],b=a+q[1],k=[side*(.3+Math.sin(a)*1.3),-Math.cos(a)*1.3,Math.abs(q[1])*.35];return[k,[k[0]+side*Math.sin(b)*1.25,k[1]-Math.cos(b)*1.25,0]]};
 const A=leg(pose.ll,-1),B=leg(pose.rl,1),hy=Math.max(-A[1][1],-B[1][1])+.22-bob*.12;
 const HX=o.hx||0;[[A,-1],[B,1]].forEach(([[k,f],side])=>{const tl=(side<0?o.tL:o.tR)||0,h=[side*.3+HX,hy,0],K=[k[0]+HX*.5,hy+k[1],k[2]],F=[f[0],hy+f[1]+tl*.4,f[2]];cap2(h,K,.31,.22,pants);cap2(K,F,.22,.15,pants);if(tl>.05)sp([F[0]+side*.03,F[1]-.2,.2],[.2,.26,.2],shoe,{spec:.3});else sp([F[0]+side*.03,F[1]-.02,.18],[.23,.17,.4],shoe,{spec:.3})});
 const ch=[Math.sin(pose.lean)*1.5,hy+Math.cos(pose.lean)*1.5,0];
 cap2([HX*.6,hy+.05,0],ch,.42,.56,top,.68);sp([HX,hy,0],[.47,.3,.34],pants);
 const TLT=pose.tilt+(o.htl||0),hd=[ch[0]+Math.sin(pose.lean+TLT)*1.02,ch[1]+Math.cos(pose.lean+TLT)*1.02,.05];
 cap2([ch[0],ch[1]+.3,0],hd,.17,.17,skin);
 /* head */
 sp(hd,[.63,.68,.6],skin,{spec:.06});
 const H3=(x,y,z)=>[hd[0]+x,hd[1]+y,hd[2]+z];
 put(cap,basis([c*.69,0,-s*.69],[s*-.0,.73,-.19],[s*.66,.1,c*.66],P(H3(0,.1,-.05))),hair,{spec:.25});
 sp(H3(0,.05,-.2),[.66,.66,.52],hair,{spec:.2});
 sp(H3(-.2,.52,.36),[.42,.17,.24],hair,{spec:.25});sp(H3(.24,.55,.32),[.36,.15,.24],hair,{spec:.25});
 if(long){cap2(H3(-.46,.05,-.25),H3(-.55,-.85,-.2),.27,.19,hair);cap2(H3(.46,.05,-.25),H3(.55,-.85,-.2),.27,.19,hair);sp(H3(0,-.35,-.34),[.58,.78,.3],hair)}
 [-1,1].forEach(e=>{const wide=mood=='shock';
  if(mood=='closed'){cap2(H3(e*.33,.01,.53),H3(e*.14,.01,.57),.028,.028,'#2a1610')}
  else{sp(H3(e*.23,.02,.51),[.13,wide?.17:.14,.09],'#ffffff',{spec:.5});sp(H3(e*.225,.01,.59),wide?.055:.08,'#3a2014',{spec:1});sp(H3(e*.2,.05,.662),.022,'#ffffff',{em:1})}
  const lift=wide?.1:0;cap2(H3(e*.36,.22+lift,.5),H3(e*.11,.24+lift+(wide?.07:0),.56),.033,.033,'#2a1610');
  sp(H3(e*.36,-.17,.44),[.11,.07,.05],'#ff8f8f',{alpha:.6});sp(H3(e*.62,-.04,0),[.09,.14,.1],skin)});
 sp(H3(0,-.11,.6),[.065,.08,.07],skin);
 if(mood=='sing'||mood=='shock')sp(H3(0,-.33,.52),[mood=='shock'?.09:.14,.07+.09*Math.abs(Math.sin(t*9)),.08],'#6e1830',{em:.4});
 else for(let i=-3;i<3;i++)cap2(H3(i*.05,-.31+i*i*.006,.55-Math.abs(i)*.006),H3((i+1)*.05,-.31+(i+1)*(i+1)*.006,.55-Math.abs(i+1)*.006),.028,.028,'#a63a4a');
 /* arms */
 [[pose.l,-1],[pose.r,1]].forEach(([q,side])=>{const[a,el,fw]=q,sh=[ch[0]+side*.62,ch[1]+.02+((side<0?o.shL:o.shR)||0),0];
  const el1=[sh[0]+side*Math.sin(a)*.95,sh[1]-Math.cos(a)*.95,sh[2]+Math.sin(fw*.45)*.55],b=a+el;
  let hand=[el1[0]+side*Math.sin(b)*.9*Math.cos(fw*.3),el1[1]-Math.cos(b)*.9,el1[2]+Math.sin(fw)*.6];
  if(mic&&side==1&&el>2){hand=[hd[0]+.22,hd[1]-.92,hd[2]+.68]}
  sp(sh,.27,top);cap2(sh,el1,.24,.18,top);cap2(el1,hand,.16,.11,skin);sp(hand,[.17,.19,.15],skin);
  if(mic&&side==1){const tip=[hand[0]-.12,hand[1]+.32,hand[2]-.02];cap2([hand[0]+.05,hand[1]-.2,hand[2]],tip,.08,.09,'#22222c');sp(tip,.17,'#c9ccd8',{spec:1})}
  if(o.chicken){const Y='#ffe04a',W_='#fff6d0';cap2(sh,el1,.36,.34,Y,.7);for(let k=0;k<4;k++){const u=.25+k*.25,q=[sh[0]+(el1[0]-sh[0])*u,sh[1]+(el1[1]-sh[1])*u,sh[2]+(el1[2]-sh[2])*u];cap2(q,[q[0]+side*.05,q[1]-.55-.05*k,q[2]-.12],.2,.11,k%2?W_:Y,.5)}
   for(let k=0;k<2;k++){const u=.3+k*.4,q=[el1[0]+(hand[0]-el1[0])*u,el1[1]+(hand[1]-el1[1])*u,el1[2]+(hand[2]-el1[2])*u];cap2(q,[q[0]+side*.04,q[1]-.5,q[2]-.1],.18,.1,k%2?Y:W_,.5)}}});
 if(o.chicken){const Y='#ffe04a',W_='#fff6d0',R_='#f2293a',O_='#ff8c1a',m=[(ch[0]+HX)*.5,hy+.72,0];
  sp(m,[1.02,1.08,.86],Y,{spec:.05});sp([m[0],m[1]-.02,.3],[.72,.84,.66],W_,{spec:.05});              // round body, pale belly
  for(let r=0;r<3;r++)for(let k=-2+(r%2)*.5;k<=2;k++)sp([m[0]+k*.27,m[1]+.42-r*.34,.3+.62*Math.sqrt(Math.max(0,1-(k*.27/.74)**2-((.42-r*.34)/.9)**2))],[.12,.15,.06],r%2?'#ffeeb0':'#ffffff');
  [-1,0,1].forEach(k=>cap2([m[0]+k*.25,m[1]-.2,-.7],[m[0]+k*.55,m[1]+.75,-1.35],.24,.13,k?Y:W_));       // tail
  sp(H3(0,.13,-.2),[.84,.84,.66],Y,{spec:.05});sp(H3(0,.5,.12),[.74,.4,.56],Y,{spec:.05});[-1,1].forEach(e=>cap2(H3(e*.66,.3,.1),H3(e*.5,-.6,.12),.2,.2,Y)); // hood around the face
  [[-.02,.96,.3,.2],[0,1.12,.02,.25],[.02,1.0,-.28,.2]].forEach(([x,y,z,r])=>sp(H3(x,y,z),[r*.6,r*1.25,r],R_,{spec:.3}));    // comb
  [-1,1].forEach(e=>{sp(H3(e*.27,.66,.56),[.17,.19,.12],'#ffffff',{spec:.6});sp(H3(e*.25,.66,.67),.085,'#1a1020',{spec:1})});
  for(let k=0;k<6;k++)sp(H3(0,.48-k*.012,.62+k*.075),[.24-k*.035,.13-k*.016,.1],O_,{spec:.3});           // beak above the face
  [[A,-1],[B,1]].forEach(([[k,f],side])=>{const F=[f[0]+side*.03,hy+f[1]-.06,.2];[-1,0,1].forEach(j=>cap2([F[0],F[1],F[2]-.1],[F[0]+j*.3,F[1]-.04,F[2]+.55-Math.abs(j)*.1],.15,.1,O_))});
 }}
/* ---------- sets ---------- */
let env={};
function roomStage(T){env={key:[.82,.76,.7],amb:[.42,.4,.56],rim:[.25,.45,.9],fog:hex('#0b0a22')};
 box([0,-.25,0],[60,.5,60],'#17142e',{spec:.6});
 const col=(STORY.stage&&STORY.stage.eq)||['#2a1c6e','#3b2390','#1d4ea8','#7a2c9e','#b0387f'];
 box([0,5.5,-6.6],[16,14,.2],'#07061a',{em:1});
 for(let i=0;i<15;i++){const h=3+Math.round(5*Math.abs(Math.sin(i*.9+T*1.7)*Math.sin(i*.37+T*.8)));
  for(let k=0;k<22;k++){const on=k<h+3;box([-5.6+i*.8,.3+k*.46,-6.4],[.68,.34,.1],on?col[Math.min(4,Math.floor(k/3))]:'#100e2a',{em:1})}}
 for(const x of[-3.9,3.9]){box([x,1.6,-3],[1.3,3.2,1],'#0d0c16',{spec:.4});for(const y of[.8,2.2]){ball([x,y,-2.5],[.48,.48,.12],'#26243a',{spec:.8});ball([x,y,-2.38],[.16,.16,.1],'#6a67a0',{spec:1})}}
 put(cyl,basis([3,0,0],[0,.06,0],[0,0,3],[0,.02,0]),'#55e0ff',{em:1});
 put(cyl,basis([2.86,0,0],[0,.14,0],[0,0,2.86],[0,.05,0]),'#2b2552',{spec:.9});
 capsule([-6,9.6,-3],[6,9.6,-3],.09,.09,'#8a88a8',{spec:.8});capsule([-6,10.1,-3],[6,10.1,-3],.09,.09,'#8a88a8',{spec:.8});
 [-3,-1.5,0,1.5,3].forEach((x,i)=>{const c=((STORY.stage&&STORY.stage.spot)||['#ff5fa8','#5fd0ff','#ffffff','#5fd0ff','#ff5fa8'])[i],sw=Math.sin(T*.7+i*1.4)*1.6;
  ball([x,9.35,-3],.26,'#22202e',{spec:.8});ball([x,9.15,-2.95],.15,c,{em:1});
  glows.push({m:cone,M:basis([1.25,0,0],[-sw,9,0],[0,0,1.25],[x+sw*.5,4.7,-2.9]),c:hex(c),alpha:.055})});
 for(let i=0;i<24;i++)ball([Math.sin(i*7.3)*4.5,(i*.77+T*.18)%9,-2+Math.cos(i*3.1)*2.5],.03,'#bfe8ff',{em:1})}

function room(T){const k=STORY.set||'stage';if(k=='studio')return roomStudio(T);if(k=='bedroom')return roomBedroom(T);if(k=='street')return roomStreet(T);if(k=='shop')return roomShop(T);if(k=='bath')return roomBath(T);return roomStage(T)}
function roomStudio(T){env={key:[1,.95,.86],amb:[.62,.6,.7],rim:[.5,.6,.9],fog:hex('#cfc6e6')};
 box([0,-.25,0],[60,.5,60],'#c99a63',{spec:.5});for(let i=-12;i<12;i++)box([i*1.2,-.0,0],[.04,.02,60],'#a67a48');
 box([0,6,-7],[40,16,.3],'#efeaf7');
 for(let i=0;i<5;i++){const x=-6.4+i*3.2;box([x,4.2,-6.8],[3,6.4,.1],'#a9c9ec',{spec:1});box([x,4.2,-6.75],[3.15,6.55,.08],'#6d5a8f')}
 capsule([-8,2.3,-6.4],[8,2.3,-6.4],.09,.09,'#d8c9a8',{spec:.9});
 for(const x of[-3.2,3.2]){ball([x,.35,-4],[.55,.35,.55],'#e86fa8');ball([x+.9,.25,-4.5],[.4,.25,.4],'#6fc7e8')}
 box([-9,5,-2],[.2,10,10],'#d9d2ee');for(let i=0;i<14;i++)ball([Math.sin(i*7.3)*5,(i*.9+T*.12)%8,-2+Math.cos(i*3.1)*2],.035,'#fff8d8',{em:1})}
function roomBedroom(T){env={key:[.95,.78,.72],amb:[.5,.4,.58],rim:[.9,.45,.7],fog:hex('#2a1740')};
 box([0,-.25,0],[60,.5,60],'#6b4a3a',{spec:.3});box([0,5,-6.6],[24,12,.3],'#4a2c6e');
 ball([0,.02,1],[3.6,.04,3.6],'#c25b9a');
 box([-5,.9,-4.6],[4.2,1.4,3.6],'#5a3d8f');box([-5,1.7,-4.6],[4.3,.35,3.7],'#f2d4e6');box([-6.4,2.1,-4.6],[1.3,.4,2],'#fff');
 [[-1.8,5.4,'#ff6b9d'],[0.3,5.9,'#6bd5ff'],[2.4,5.3,'#ffe14d'],[4.4,5.8,'#9a84e6']].forEach(([x,y,c],i)=>{box([x,y,-6.4],[1.6,2.2,.06],'#1a1030');box([x,y,-6.35],[1.4,2,.05],c,{em:1})});
 for(let i=0;i<22;i++){const x=-9+i*.85,y=8.2-Math.sin(i*.6)*.55;ball([x,y,-6.3],.1,['#ff6b9d','#ffe14d','#6bd5ff','#fff'][i%4],{em:1});ball([x,y,-6.3],.22,['#ff6b9d','#ffe14d','#6bd5ff','#fff'][i%4],{alpha:.07,em:1})}
 box([5.6,1.6,-5],[3,.2,1.6],'#7c5a3a');box([5.6,.75,-5],[.2,1.5,1.4],'#7c5a3a');ball([6.4,2.3,-5],[.25,.4,.25],'#ffd98a',{em:1});
 ball([-2.8,.45,-3],[.7,.45,.7],'#ff8cc0');ball([-3.5,.3,-2.5],[.45,.3,.45],'#8cd7ff')}
function bigBed(){box([-4.6,.8,-3.2],[9.6,1.3,4.6],'#5a3d8f');box([-4.6,1.5,-3.2],[9.4,.3,4.4],'#f2d4e6');box([-8.2,1.9,-3.2],[1.7,.5,2],'#ffffff');box([-2.2,2.3,-2.9],[4.6,.9,3.2],'#6bd5ff',{spec:.1})}
function roomStreet(T){env={key:[1,.86,.8],amb:[.46,.4,.5],rim:[1,.45,.75],fog:hex('#0a0d24')};
 box([0,-.25,0],[60,.5,60],'#171822',{spec:.7});box([0,.02,-3],[60,.02,.12],'#d8d8e8');
 for(let b=0;b<7;b++){const x=-10+b*3.4,h=5+((b*37)%5)*1.6;box([x,h/2,-8],[3,h,2.6],['#1d1b3a','#241f45','#1a2142'][b%3]);
  for(let r=0;r<Math.floor(h/1.1);r++)for(let c=0;c<3;c++)if(Math.sin(b*9+r*3+c*5)>-.2)box([x-.95+c*.95,.8+r*1.1,-6.68],[.5,.6,.05],'#ffd98a',{em:1})}
 box([-4,2.2,-6.4],[3.4,1.1,.12],'#111',{});box([-4,2.2,-6.3],[3.1,.8,.08],'#ff3da6',{em:1});box([4.2,3.4,-6.4],[2.6,1,.12],'#111');box([4.2,3.4,-6.3],[2.3,.7,.08],'#3de0ff',{em:1});
 for(const x of[-6,6]){capsule([x,0,-1],[x,6.5,-1],.12,.12,'#2a2a3a',{spec:.5});capsule([x,6.5,-1],[x-.9*Math.sign(x),6.9,-1],.08,.08,'#2a2a3a');ball([x-.9*Math.sign(x),6.8,-1],.28,'#ffe9b0',{em:1});ball([x-.9*Math.sign(x),6.8,-1],.9,'#ffe9b0',{alpha:.06,em:1})}
 for(let i=0;i<40;i++)ball([Math.sin(i*5.7)*9,(i*.37+T*.9)%10,-4+Math.cos(i*2.3)*3],.025,'#bcd0ff',{em:1})}
function roomShop(T){env={key:[1,.95,.88],amb:[.6,.6,.68],rim:[.5,.7,1],fog:hex('#cfe6ee')};
 box([0,-.25,0],[60,.5,60],'#b9c4d6',{spec:.6});for(let i=-8;i<9;i++){box([i*2,.01,0],[.05,.02,60],'#9aa7bd');box([0,.01,-7+i*2],[60,.02,.05],'#9aa7bd')}
 box([0,6,-7],[40,16,.3],'#3c4a78');
 const C=['#ff6b9d','#ffe14d','#6bd5ff','#3ee67a','#ff9f1c','#b197fc','#ffffff'];
 for(let r=0;r<4;r++){box([0,.9+r*1.75,-6],[17,.14,1.5],'#e9eef7',{spec:.4});for(let k=0;k<17;k++){const h=.75+((k*7+r*3)%4)*.12,x=-7.6+k*.95;if((k+r)%5==0)capsule([x,1.25+r*1.75,-5.9],[x,1.6+r*1.75,-5.9],.28,.2,C[(k*3+r)%7],{spec:.5});else box([x,.97+r*1.75+h/2,-5.9],[.62,h,.6],C[(k*3+r)%7],{spec:.3})}}
 for(const x of[-8.4,0,8.4])box([x,3.6,-6.1],[.16,7.2,1.6],'#d4dcea')}
function roomBath(T){env={key:[.9,.97,1],amb:[.52,.6,.7],rim:[.5,.8,1],fog:hex('#bfe3f0')};
 box([0,-.25,0],[60,.5,60],'#8fb8cc',{spec:.8});box([0,6,-5],[40,16,.3],'#4fa3c4');
 for(let x=-9;x<10;x++)box([x*1.1,5,-4.83],[.05,14,.03],'#d5f1fa');for(let y=0;y<11;y++)box([0,y*1.1,-4.83],[30,.05,.03],'#d5f1fa');
 capsule([1.9,0,-4],[1.9,8.3,-4],.08,.08,'#e8eef4',{spec:1});capsule([1.9,8.3,-4],[.2,8.3,-.8],.08,.08,'#e8eef4',{spec:1});put(cyl,basis([.75,0,0],[0,.12,0],[0,0,.75],[0,8.15,-.6]),'#e8eef4',{spec:1});
 for(let i=0;i<70;i++){const x=Math.sin(i*5.7)*1.1,z=-.6+Math.cos(i*3.3)*.9,y=8-((i*.37+T*9)%8);capsule([x,y,z],[x,y-.28,z],.022,.022,'#e6fbff',{em:1})}}
function roomPlain(){}
function judges(z=6.2){for(const x of[-2.6,0,2.6]){ball([x,1.15,z+.5],[.5,.55,.5],'#24101a');capsule([x,-.3,z+.6],[x,.35,z+.6],.8,.75,'#1c0c16',{})}box([0,.05,z],[9,.9,.8],'#3a1a12',{spec:.3});box([0,.52,z],[9.1,.08,.9],'#c99a55',{spec:.5})}
/* ---------- render ---------- */
const sm=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,sm);gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,1536,1536);
[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]].forEach(([k,v])=>gl.texParameteri(gl.TEXTURE_2D,k,v));
const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,sm,0);
function render(eye,target){const U=(p,n)=>gl.getUniformLocation(p,n),L=mm(ortho(8,1,40),look([7,14,10],[0,2,0])),VP=mm(persp(.54,W/H,.5,80),look(eye,target));
 gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.depthMask(true);
 gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.viewport(0,0,1536,1536);gl.clear(gl.DEPTH_BUFFER_BIT);gl.useProgram(depthP);gl.uniformMatrix4fv(U(depthP,'L'),false,L);
 for(const d of list){if(d.em||d.alpha)continue;gl.uniformMatrix4fv(U(depthP,'M'),false,d.M);gl.bindVertexArray(d.m.vao);gl.drawArrays(gl.TRIANGLES,0,d.m.n)}
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,W,H);gl.clearColor(.08,.03,.1,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.useProgram(mainP);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,sm);gl.uniform1i(U(mainP,'sm'),0);
 gl.uniformMatrix4fv(U(mainP,'L'),false,L);gl.uniformMatrix4fv(U(mainP,'VP'),false,VP);gl.uniform3fv(U(mainP,'eye'),eye);for(const k of['key','amb','rim','fog'])gl.uniform3fv(U(mainP,k),env[k]);
 const one=d=>{gl.uniformMatrix4fv(U(mainP,'M'),false,d.M);gl.uniform3fv(U(mainP,'col'),d.c);gl.uniform1f(U(mainP,'em'),d.em||0);gl.uniform1f(U(mainP,'spec'),d.spec||0);gl.uniform1f(U(mainP,'alpha'),d.alpha||1);gl.bindVertexArray(d.m.vao);gl.drawArrays(gl.TRIANGLES,0,d.m.n)};
 list.filter(d=>!d.alpha).forEach(one);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);list.filter(d=>d.alpha).forEach(one);
 gl.blendFunc(gl.SRC_ALPHA,gl.ONE);glows.forEach(d=>one({...d,em:1}));gl.depthMask(true)}
/* ---------- text + app screens ---------- */
const R=(x,y,w,h,f,r=0)=>{g.fillStyle=f;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()};
function T2(s,x,y,size,col,al='center'){g.font=`${size}px PB`;g.textAlign=al;g.textBaseline='middle';g.fillStyle=col;g.fillText(s,x,y)}
function caption(lines,t){const s=1+.15*Math.pow(1-cl(t/.18),2);g.save();g.translate(540,270);g.scale(s,s);g.translate(-540,-270);
 lines.forEach((l,i)=>{let z=78;g.font=`${z}px PB`;while(g.measureText(l).width>940){z-=3;g.font=`${z}px PB`}g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';g.lineWidth=18;g.strokeStyle='#0b0714';g.strokeText(l,540,250+i*94);g.fillStyle=i?'#ffe14d':'#fff';g.fillText(l,540,250+i*94)});g.restore()}
function pill(s,y,bg){g.font='50px PB';const w=g.measureText(s).width+70;R(540-w/2,y-46,w,92,bg,46);T2(s,540,y+3,50,'#111')}
function phone(t,screen){const k=ease(t/.4),y=500+(1-k)*900;g.save();
 R(215,y,650,1130,'#2d1b4e',80);const bg=g.createLinearGradient(0,y,0,y+1100);bg.addColorStop(0,'#F1E9FF');bg.addColorStop(1,'#FFEFF5');R(235,y+20,610,1090,bg,64);R(445,y+40,190,44,'#2d1b4e',22);
 T2('app preview',540,y+1075,28,'#6B5080');T2('★',540,y+150,80,'#9A84E6');
 const row=(i,a,b,col)=>{if(t<.3+i*.3)return;R(280,y+310+i*180,520,155,'#fff',36);R(305,y+338+i*180,22,100,col,11);T2(a,355,y+362+i*180,42,'#2D1B4E','left');T2(b,355,y+417+i*180,30,'#6B5080','left')};
 if(screen==0){T2('Your weekly plan',540,y+250,50,'#2D1B4E');row(0,'Singing','warm-up + your song','#F28DBE');row(1,'Dance','choreo for your level','#4DBFA0');row(2,'Rap','flow on a beat','#9A84E6');row(3,'Timers','step-by-step sessions','#FF7A8E')}
 if(screen==1){T2('Video feedback',540,y+250,50,'#2D1B4E');R(280,y+310,520,390,'#9A84E6',36);g.fillStyle='#fff';g.beginPath();g.moveTo(505,y+445);g.lineTo(505,y+565);g.lineTo(610,y+505);g.fill();
  R(280,y+725,520,14,'#E7DBF7',7);R(280,y+725,520*cl(t/2.5),14,'#F28DBE',7);
  ['timing','sharp stops','pitch','breath'].forEach((s,i)=>{if(t<.5+i*.3)return;const x=280+(i%2)*270,yy=y+775+Math.floor(i/2)*105;R(x,yy,250,85,'#fff',42);T2(s,x+125,yy+44,34,'#2D1B4E')});T2('Videos stay on your phone',540,y+1015,30,'#6B5080')}
 if(screen==2){T2('Audition prep',540,y+250,50,'#2D1B4E');row(0,'Self-introduction','practise your opening','#9A84E6');row(1,'Surprise challenges','be ready for anything','#FF7A8E');row(2,'Mistake recovery','keep going like a pro','#4DBFA0');row(3,'Open auditions','links to official pages','#F28DBE')}
 g.restore()}
/* ---------- timeline ---------- */
let D,CAPS,OPT_T,CR,APPNAME,STORY;
const OPTS_=()=>STORY.options.map((o,i)=>(STORY.labels||['A','B','C'])[i]+'  '+o);
function wrap(str){g.font='68px PB';const w=str.split(' '),L=[''];w.forEach(x=>{const n=(L.at(-1)+' '+x).trim();if(g.measureText(n).width>920&&L.at(-1))L.push(x);else L[L.length-1]=n});return L}
function subt(str,t){const s=1+.08*Math.pow(1-cl(t/.25),2);g.save();g.translate(540,270);g.scale(s,s);g.translate(-540,-270);g.font='68px PB';g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';
 wrap(str).forEach((l,i)=>{g.lineWidth=16;g.strokeStyle='#0b0714';g.strokeText(l,540,215+i*86);g.fillStyle=i%2?'#ffe14d':'#fff';g.fillText(l,540,215+i*86)});g.restore()}

const backE=x=>{x=cl(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
function rhymeBoard(i,t){const rows=STORY.rows,n=rows.length,beat=60/(STORY.bpm_game||80),cols=['#ff6b9d','#6bd5ff','#ffe14d','#b197fc','#ffffff'];
 g.save();g.fillStyle='rgba(20,8,60,.66)';g.fillRect(0,650,W,170+n*190);
 pill('🎤 Your turn: end each line with the word',595,'#ffd166');
 const RB=STORY.beats_row||6,bt=t/beat,act=cl(Math.floor((bt-1)/RB),0,n-1),SX=[170,375,580];
 rows.forEach((r,k)=>{const y=720+k*190,on=bt>=1&&act==k,b0=(1+RB*k)*beat,bw=b0+(RB-1)*beat;g.fillStyle=on?'rgba(255,255,255,.16)':'rgba(0,0,0,.25)';g.beginPath();g.roundRect(40,y,1000,150,75);g.fill();g.lineWidth=4;g.strokeStyle=on?'#ff6b9d':'rgba(255,255,255,.25)';g.stroke();
  const tj=[0,2,4,RB-1].map(q=>b0+q*beat);
  const pop=(t>=bw&&t<bw+.3)?1+.12*(1-(t-bw)/.3):1;
  g.save();g.translate(885,y+75);g.scale(pop,pop);g.fillStyle=cols[k%cols.length];g.beginPath();g.roundRect(-125,-60,250,120,60);g.fill();g.lineWidth=6;g.strokeStyle='#fff';g.stroke();T2(r.w,0,0,70,'#1b1035');g.restore();
  if(on){const px=[...SX,885],q0=t>=tj[2]?2:t>=tj[1]?1:0,fr=cl((t-tj[q0])/(tj[q0+1]-tj[q0]),0,1),bx=px[q0]+(px[q0+1]-px[q0])*fr,by2=y+75-Math.sin(Math.PI*fr)*80-46;
   g.save();g.translate(bx,by2);g.rotate(t*3);g.fillStyle='#ffe14d';g.shadowColor='#ffe14d';g.shadowBlur=22;g.beginPath();for(let p=0;p<10;p++){const rr=p%2?11:27,an=p*Math.PI/5-Math.PI/2;g.lineTo(Math.cos(an)*rr,Math.sin(an)*rr)}g.closePath();g.fill();g.restore()}});
 {const yy=720+act*190+136;for(let d=0;d<RB;d++){const on=Math.floor((bt-1)%RB)==d&&bt>=1;g.fillStyle=on?'#ffe14d':'rgba(255,255,255,.3)';g.beginPath();g.arc(540+(d-(RB-1)/2)*46,yy,on?9:6,0,TAU);g.fill()}}
 g.restore()}
function NOTE_NAME(n){const N=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][n%12];return n==60?'Middle C':n<60?'Low '+N:'Note '+N}
function snowfall(T){g.save();g.fillStyle='#fff';for(let k=0;k<90;k++){const sd=(k*7919%1000)/1000,sp=.06+(k*131%100)/1500,x=(sd*W+Math.sin(T*1.1+k)*35+W)%W,y=(((T*sp*H+(k*337%1000)/1000*H))%(H+40))-20,r=3+(k%5)*1.6;g.globalAlpha=.55+(k%4)*.1;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()}g.restore()}
/* ---------- story mode: a list of beats (two characters, camera cuts, options, app screen) ---------- */
const CAMS_={wide:[[0,6,21],[0,4.5,0]],two:[[0,5.8,22],[0,4.4,0]],mid:[[0,5.6,15.5],[0,4.9,0]],close:[[0,5.7,10.5],[0,5.35,0]],low:[[1.5,1.9,16],[0,5.3,0]],side:[[7,5.4,14],[0,4.9,0]],left:[[-7,5.4,14],[0,4.9,0]],high:[[0,10,18],[0,4,0]]};
function movesAt(m,beat,fast){const k=fast?Math.floor(beat):Math.floor(beat/2),b=fast?beat:beat/2,q=mix(POSE[m[k%m.length]],POSE[m[(k+1)%m.length]],ease((b%1-.55)/.4));q.bob=Math.abs(Math.sin(beat*Math.PI))*.5;return q}
function drawBeats(T){let a=0,i=0;while(i<D.length-1&&T>=a+D[i]){a+=D[i];i++}const t=T-a,B=STORY.beats[i],u=cl(t/D[i]);list=[];glows=[];
 const set0=STORY.set;if(B.set)STORY.set=B.set;room(T);const nowSet=STORY.set||'stage';STORY.set=set0;
 const beat=T*(STORY.tempo||STYLE_BPM[STORY.style||'pop'])/60,tl=t*(STORY.tempo||STYLE_BPM[STORY.style||'pop'])/60+(B.fast?.0:.9);
 const c=CAMS_[B.cam||(B.friend?'two':['mid','wide','close','low'][i%4])],punch=i==0?1+.28*Math.pow(1-cl(t/.38),3):1+.10*Math.pow(1-cl(t/.22),3),zz=(1-.05*u)*punch,fx=B.focus=='f'?2.1:B.friend?0:0;
 let eye=[c[0][0]*zz+fx,c[0][1],c[0][2]*zz],tg=[c[1][0]+fx,c[1][1],c[1][2]];
 if(B.shake){const k=.12*(1-u);eye[0]+=Math.sin(t*50)*k;eye[1]+=Math.cos(t*43)*k}
 const x0=B.friend?-1.55:0,yaw=(B.friend?.35:Math.sin(T*.6)*.12);
 if(B.lie){bigBed();person([-3.6,1.95,-3.2],0,{l:[.3,.7,.5],r:[.35,.6,.4],ll:[.05,0],rl:[.05,0],lean:0,tilt:0,bob:0},{roll:Math.PI/2,mic:0,mood:'closed',t:T,...(STORY.look||{})});const z=B.lie==2?ease(u):0;eye=[-6.4-1.6*z,6.4-1.6*z,17-9*z];tg=[-6.4-1.6*z,2.4,-3.2]}
 else person([x0,.12,0],yaw,movesAt(B.moves||['shrug','sing'],B.fast?beat:tl,B.fast),{mic:B.mic==null?0:B.mic,mood:B.mood||'smile',t:T,...(STORY.look||{}),...(B.look||{})});
 if(B.friend)person([1.65,.12,0],-.45,movesAt(B.friend.moves||['shrug','hips'],B.friend.fast?beat:tl+.4,B.friend.fast),{mic:0,mood:B.friend.mood||'smile',t:T+.7,top:'#22b8a6',pants:'#3a3f5c',hair:'#20222e',long:0,skin:'#c98d62',...(STORY.friend||{}),...(B.friend.look||{})});
 if(B.prop)person(B.prop.pos||[0,.12,-2.2],B.prop.yaw||0,movesAt(B.prop.moves||['wide'],tl*.5,0),{mic:0,mood:B.prop.mood||'closed',t:T,...(B.prop.look||{})});
 if(B.judges)judges(5.4);
 render(eye,tg);g.drawImage(gc,0,0);
 {const gr=g.createLinearGradient(0,0,0,560);gr.addColorStop(0,'rgba(24,10,48,.62)');gr.addColorStop(.6,'rgba(24,10,48,.38)');gr.addColorStop(1,'rgba(24,10,48,0)');g.fillStyle=gr;g.fillRect(0,0,W,560)}
 if(B.app!=null){g.fillStyle='rgba(10,5,22,.5)';g.fillRect(0,0,W,H);phone(t*2.2+.25,B.app)}
 if(B.opts)B.opts.forEach((s,k)=>{const at=B.timer||B.all?0:D[i]*(B.optAt||.12)+k*D[i]*(1-(B.optAt||.12))/B.opts.length;if(t<at)return;const pop=B.timer||B.all?1:1+.14*Math.pow(1-cl((t-at)/.22),2);g.save();const dim=B.pick!=null&&B.pick!=k;g.globalAlpha=dim?.28:1;g.translate(540,1180+k*118);g.scale(pop*(B.pick==k?1.12:1),pop*(B.pick==k?1.12:1));g.translate(-540,-1180-k*118);pill((B.plain?'':'ABC'[k]+'  ')+s,1180+k*118,B.pick==k?'#3ee67a':['#ff6b9d','#4fc3ff','#ffe14d'][k]);g.restore()});
 if(B.timer){const N_=B.timer===true||B.timer==1?3:B.timer,rem=N_*(1-u);g.beginPath();g.arc(900,620,92,0,TAU);g.fillStyle='rgba(11,7,20,.85)';g.fill();g.lineWidth=14;g.strokeStyle='#ff3b4e';g.beginPath();g.arc(900,620,92,-Math.PI/2,-Math.PI/2+TAU*rem/N_);g.stroke();T2(String(Math.max(1,Math.ceil(rem))),900,626,104,'#fff')}
 if(B.list)B.list.forEach((s,k)=>{const at=D[i]*k/B.list.length;if(t<at&&!B.all)return;const pop=B.all?1:1+.14*Math.pow(1-cl((t-at)/.22),2);g.save();g.translate(540,1180+k*118);g.scale(pop,pop);g.translate(-540,-1180-k*118);pill((k+1)+'  '+s,1180+k*118,['#ff6b9d','#4fc3ff','#ffe14d'][k%3]);g.restore()});
 if(B.pill){const pop=1+.12*Math.pow(1-cl(t/.22),2);g.save();g.translate(540,1440);g.scale(pop,pop);g.translate(-540,-1440);pill(B.pill,1440,B.pillc||'#F9B8D6');g.restore()}
 if(B.who&&B.who!='n'&&!B.think){const nm=B.name||{me:STORY.me||'You',f:STORY.fname||'Your friend',j:'Judge'}[B.who];g.font='40px PB';const w=g.measureText(nm).width+50;R(540-w/2,86,w,62,B.who=='me'?'#ff6b9d':B.who=='f'?'#22b8a6':'#ffd166',31);T2(nm,540,119,38,'#111')}
 if(B.think){const k=.94+.06*Math.sin(T*3),pop=ease(t/.25);g.save();g.fillStyle='rgba(120,84,214,.88)';g.strokeStyle='#fff';g.lineWidth=7;
  const C=[[170,300,105],[330,225,110],[540,205,125],[750,225,110],[910,300,105],[750,385,105],[540,400,115],[330,385,105]];g.beginPath();C.forEach(([x,y,r])=>{g.moveTo(x+r*pop,y);g.arc(x,y,Math.max(0,r*pop),0,TAU)});g.stroke();g.beginPath();C.forEach(([x,y,r])=>{g.moveTo(x+r*pop,y);g.arc(x,y,Math.max(0,r*pop-2),0,TAU)});g.fill();if(pop>.7)g.fillRect(170,225,740,175);
  [[690,545,34],[650,612,22],[622,662,14]].forEach(([x,y,r])=>{g.beginPath();g.arc(x,y,Math.max(0,r*k*pop),0,TAU);g.fill();g.lineWidth=5;g.stroke()});g.restore()}
 subt(B.t,t);if((STORY.format||'abc')=='abc'||STORY.fiction)T2('animated story',40,60,28,'rgba(255,255,255,.7)','left')}
function draw(T){if(STORY.beats)return drawBeats(T);let a=0,i=0;while(i<D.length-1&&T>=a+D[i]){a+=D[i];i++}const t=T-a;list=[];glows=[];
 {const _s=STORY.set;if(STORY.lie&&i>=2)STORY.set='stage';room(T);STORY.set=_s;if(STORY.lie&&i<2)bigBed()}
 const sty=STORY.style||'pop',seq=STORY.moves||STYLES[sty],beat=T*(STORY.tempo||STYLE_BPM[sty])/60,n=Math.floor(beat),SL=seq.length;
 let pose=mix(POSE[seq[(n>>1)%SL]],POSE[seq[((n>>1)+1)%SL]],ease(((beat/2)%1-.6)/.4));pose.bob=0;let mood=n%6<5?'sing':'closed',eye=[Math.sin(T*.12)*2.5,6,21],tg=[0,4.75,0],yaw=Math.sin(T*.35)*.18;
 const ABC=(STORY.format||'abc')=='abc',cam=STORY.cam||'sway';
 if(cam=='orbit'){eye=[Math.sin(T*.45)*8,5.6,20];yaw=-Math.sin(T*.45)*.3}else if(cam=='low'){eye=[Math.sin(T*.2)*3,2.6,18];tg=[0,5.2,0]}else if(cam=='push'){eye=[0,6,24-Math.min(T,12)*.6]}else if(cam=='high'){eye=[Math.sin(T*.3)*3,9,19];tg=[0,3.8,0]}
 if(ABC&&i==0){if(t<CR){pose=mix(POSE.sing,POSE.belt,ease(t/CR));mood='sing'}else{const z=ease((t-CR)/.8);pose=mix(POSE.belt,POSE.shock,ease((t-CR)/.3));mood='shock';eye=[0,5.9,21-5*z];tg=[0,4.75+.35*z,0];yaw=0}}
 if(ABC&&(i==1||i==2)){pose=POSE.shock;mood='shock'}
 if(ABC&&i==3){pose=mix(POSE.shock,POSE.belt,ease(t/.8));mood=t>1.5?'sing':'smile'}
 if(STORY.format=='challenge'&&i==2&&!STORY.beat){pose=POSE.sing;mood='sing'}
 if(!ABC&&i==3)mood='smile';
 let HTL=0,HXX=0,TLL=0,TRR=0;if(STORY.headonly||STORY.hips||STORY.toes){const pat=STORY.pattern||'LRLRLRLR',ph=beat%1,go=i<=3&&beat>0,ch_=pat[n%pat.length],e_=go?Math.sin(Math.min(1,ph*1.5)*Math.PI)*(ph<.67?1:0):0;pose={l:[.12,.15,0],r:[.12,.15,0],ll:[.05,0],rl:[.05,0],lean:0,tilt:0,bob:0};yaw=0;eye=[0,5.6,19];tg=[0,4.2,0];mood=STORY.headonly&&i==3?'smile':'smile';
  if(STORY.headonly){eye=[0,5.4,15.5];tg=[0,4.5,0];HTL=(ch_=='L'?-1:ch_=='R'?1:0)*.5*e_}
  if(STORY.hips){HXX=(ch_=='L'?-1:ch_=='R'?1:0)*.55*e_}
  if(STORY.toes){const u=go?(ph<.8?Math.min(1,ph*4):1-(ph-.8)*5):0;if(ch_=='L'||ch_=='B')TLL=u;if(ch_=='R'||ch_=='B')TRR=u}}
 let KLL=0,KRR=0,JMP=0;if(STORY.knees){const pat=STORY.pattern||'LRLRLRLR',ph=beat%1,go=i<=3&&beat>0,ch_=pat[n%pat.length],up=go?Math.sin(Math.min(1,ph*1.6)*Math.PI)*.9:0;pose={l:[.35,.5,0],r:[.35,.5,0],ll:[.05,0],rl:[.05,0],lean:0,tilt:0,bob:0};yaw=0;eye=[0,5.6,19];tg=[0,4.2,0];mood='smile';if(ch_=='L')KLL=up;if(ch_=='R')KRR=up;if(ch_=='J'){KLL=up*.8;KRR=up*.8;JMP=up*1.6}}
 let SHL=0,SHR=0;if(STORY.shoulders){const pat=STORY.pattern||'LRLRBLRB',ph=beat%1,lift=i<=3&&beat>0?.62*Math.exp(-ph*3.2):0,ch_=pat[n%pat.length];pose={l:[.1,.12,0],r:[.1,.12,0],ll:[.05,0],rl:[.05,0],lean:0,tilt:0,bob:0};yaw=0;eye=[0,5.4,15.5];tg=[0,4.5,0];mood="smile";if(i==1||i==2){mood='smile'};if(ch_=='L'||ch_=='B')SHL=lift;if(ch_=='R'||ch_=='B')SHR=lift}
 const SM=STORY.sm&&STORY.sm[i];if(SM){const sq=SM.moves,k=SM.fast?n:n>>1,bb=SM.fast?beat:beat/2;pose=mix(POSE[sq[k%sq.length]],POSE[sq[(k+1)%sq.length]],ease(((bb)%1-.6)/.4));pose.bob=0;if(SM.mood)mood=SM.mood}
 let PP=[0,.12,0],RLL=0;
 if(STORY.lie){PP=[-3.6,1.95,-3.2];RLL=Math.PI/2;yaw=0;pose=POSE.sing;mood='closed';pose={...pose,l:[.3,.7,.5],ll:[.05,0],rl:[.05,0],lean:0,tilt:0,bob:0};
  if(i==0){eye=[-4.7,5,21];tg=[-4.7,2,-3.2]}
  if(i==1){const z=ease(t/Math.max(.1,D[1]));eye=[-4.7-3.6*z,5-2.2*z,21-15*z];tg=[-4.7-3.7*z,2,-3.2]}
  if(i>=2){PP=[0,.12,0];RLL=0;pose=mix(POSE.hips,POSE.armsup,ease(Math.sin(beat*Math.PI)*.5+.5));pose.bob=0;mood='sing';eye=[0,6,21];tg=[0,4.75,0]}
  }

 person([PP[0],PP[1]+JMP,PP[2]],yaw,pose,{htl:HTL,hx:HXX,tL:TLL,tR:TRR,kL:KLL,kR:KRR,shL:SHL,shR:SHR,roll:RLL,mic:STORY.lie?0:1,mood,t:T,...(STORY.look||{})});if(i<4&&(STORY.set||'stage')=='stage')judges(5.4);
 render(eye,tg);g.drawImage(gc,0,0);{const gr=g.createLinearGradient(0,0,0,560);gr.addColorStop(0,'rgba(24,10,48,.62)');gr.addColorStop(.6,'rgba(24,10,48,.38)');gr.addColorStop(1,'rgba(24,10,48,0)');g.fillStyle=gr;g.fillRect(0,0,W,560)}if(STORY.snow&&i<4)snowfall(T);
 if(i==0&&STORY.tag0)pill(STORY.tag0.text,540,STORY.tag0.color);if(i==1&&STORY.tag1)pill(STORY.tag1.text,540,STORY.tag1.color);
 if((i==1||i==2)&&STORY.options.length&&!(STORY.format||'abc').match(/challenge|myth|learn|meme/)){OPTS_().forEach((s,k)=>{if(i==1&&t<OPT_T[k])return;const pop=i==1?1+.12*Math.pow(1-cl((t-OPT_T[k])/.25),2):1;g.save();g.translate(540,410+k*102);g.scale(pop,pop);g.translate(-540,-410-k*102);pill(s,410+k*102,['#ff4f8b','#4fc3ff','#ffe14d'][k]);g.restore()})}
 if(STORY.format=='rhyme'&&(i==1||i==2))rhymeBoard(i,t);
 if(i==2&&['myth','learn'].includes(STORY.format)&&STORY.tag2)pill(STORY.tag2.text,680,STORY.tag2.color);
 if(i==3&&STORY.tag3)pill(STORY.tag3.text,540,STORY.tag3.color);
 if(i==3&&STORY.logo_flash){const a_=cl((t-.5)/.2,0,1)*(1-cl((t-1.6)/.25,0,1));if(a_>0){g.save();g.globalAlpha=a_;const p_=1+.1*Math.pow(1-cl((t-.5)/.25,0,1),2);g.translate(540,300);g.scale(p_,p_);g.translate(-540,-300);pill(APPNAME||'TraineeTrail',300,'#ff6b9d');g.restore()}}
 if(i==2&&['abc','challenge'].includes(STORY.format||'abc')){const ch=STORY.format=='challenge',tot=ch?10:3,off=ch?1.3:0,rem=cl(tot-(t-off),0,tot),left=Math.ceil(rem);if(t>=off&&t<off+tot+.05){g.save();g.translate(540,1160);if(STORY.shoulders||STORY.knees||STORY.headonly||STORY.hips||STORY.toes){g.translate(300,-690);g.scale(.62,.62)}g.beginPath();g.arc(0,0,150,0,TAU);g.fillStyle='rgba(11,7,20,.85)';g.fill();g.lineWidth=20;g.strokeStyle='#ff3b4e';g.beginPath();g.arc(0,0,150,-Math.PI/2,-Math.PI/2+TAU*rem/tot);g.stroke();T2(String(Math.max(left,1)),0,8,170,'#fff');g.restore()}
  if(ch){pill(STORY.tag2?STORY.tag2.text:'♪ '+NOTE_NAME(STORY.note||60)+' · "ahh"',540,'#4fc3ff')}pill((ch?'':'💬 ')+(STORY.timer_label||'comment A, B or C'),(STORY.shoulders||STORY.knees||STORY.headonly||STORY.hips||STORY.toes)?1500:1390,'#fff')}
 if((STORY.shoulders||STORY.knees||STORY.headonly||STORY.hips||STORY.toes)&&i<=2){const pat=STORY.pattern||'LRLRBLRB',SP=200,YH=1330,TOP=470,LX=150,RX=930,col={L:'#6bd5ff',R:'#ff6b9d',J:'#b197fc',B:'#ffe14d'};
  g.save();[[LX,'#6bd5ff'],[RX,'#ff6b9d']].forEach(([x,c])=>{g.globalAlpha=.16;g.fillStyle=c;g.beginPath();g.roundRect(x-80,TOP-40,160,YH-TOP+130,40);g.fill()});
  g.globalAlpha=.9;g.lineWidth=8;g.strokeStyle='rgba(255,255,255,.85)';g.beginPath();g.moveTo(40,YH);g.lineTo(1040,YH);g.stroke();
  if(beat>0)for(let j=Math.floor(beat)-1;j<=Math.floor(beat)+5;j++){if(j<0)continue;const ch=pat[j%pat.length],y=YH-(j+.3-beat)*SP;if(y<TOP-30||y>YH+90)continue;
   const near=Math.abs(j+.3-beat)<.16,fade=Math.min(1,(y-TOP)/120)*(y>YH?Math.max(0,1-(y-YH)/90):1),sc=near?1.3:1,xs=ch=='L'?[LX]:ch=='R'?[RX]:[];
   g.globalAlpha=Math.max(0,fade);
   if(ch=='J'||ch=='B'){g.save();g.globalAlpha=Math.max(0,fade)*.8;g.translate(540,y);g.scale(sc,1+(sc-1)*.6);g.fillStyle=col[ch];g.beginPath();g.roundRect(-440,-44,880,88,44);g.fill();if(near){g.lineWidth=8;g.strokeStyle='#fff';g.stroke()}T2(ch=='J'?'JUMP':'BOTH',0,4,44,'#1b1035');g.restore()}
   xs.forEach(x=>{g.save();g.translate(x,y);g.scale(sc,sc);g.fillStyle=col[ch];g.beginPath();g.arc(0,0,62,0,TAU);g.fill();g.lineWidth=near?9:0;g.strokeStyle='#fff';if(near)g.stroke();T2(ch,0,4,60,'#1b1035');g.restore()});
   if(near){g.save();g.globalAlpha=.55*Math.max(0,fade);g.lineWidth=10;g.strokeStyle='#fff';(ch=='L'||ch=='R'?[ch=='L'?LX:RX]:[LX,RX]).forEach(x=>{g.beginPath();g.arc(x,YH,92+30*Math.abs(j+.3-beat)*6,0,TAU);g.stroke()});g.restore()}}
  g.restore()}
 if(i==3&&STORY.answer!=null)pill(OPTS_()[STORY.answer],540,'#3ee67a');
 if(i>=4&&i<=6){g.fillStyle='rgba(10,5,22,.55)';g.fillRect(0,0,W,H);g.save();const z4=1+.025*Math.min(t/3,1);g.translate(540,960);g.scale(z4,z4);g.translate(-540,-960+20+Math.sin(T*2.2)*7);phone(i==4?t:t+.4,i-4);g.restore()}
 if(i==7){g.fillStyle=`rgba(10,5,22,${.4*ease(t/.4)})`;g.fillRect(0,0,W,H);pill(APPNAME||'new training app',620,'#F9B8D6');T2('sing · dance · rap',540,730,56,'#fff');pill('+ follow',850,'#ffe14d')}
 subt(CAPS[i],t);if(ABC)T2('animated story',40,130,28,'rgba(255,255,255,.7)','left')}
function frame(T){draw(T);return out.toDataURL('image/jpeg',.93).split(',')[1]}

function poseFrame(name){list=[];glows=[];room(0);person([0,.12,0],0,POSE[name],{mic:1,mood:'sing',t:0});render([0,6,21],[0,4.75,0]);g.drawImage(gc,0,0);g.font='60px PB';g.fillStyle='#fff';g.textAlign='center';g.fillText(name,540,150);return out.toDataURL('image/jpeg',.8).split(',')[1]}
