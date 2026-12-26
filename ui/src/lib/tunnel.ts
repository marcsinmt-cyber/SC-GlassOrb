// The hyperspace effect of a quantum jump (idea I-043): stars that stretch into streaks and a tunnel of
// light. One WebGL2 canvas and two draw calls: a full-screen triangle for the tunnel, one instanced quad
// per star. Own artwork, everything is computed. It knows nothing about the panel: Hyperspace.svelte
// passes the jump's phase and speed and calls `step` and `draw`.

export type Phase = 'off' | 'aligning' | 'travelling';
type Rgb = [number, number, number];

export interface Input {
  phase: Phase;
  /** 0 to 1: how fast the distance falls, compared with the fastest part of the jump. */
  speed: number;
  /** 0 to 1: the light at the end of the tunnel grows with it. */
  progress: number;
}

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as Rgb;

const STARS = 400;

const NOISE = `
float hash(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float noise(vec3 p){
  vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
    mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);
}`;

const TUNNEL_VS = `#version 300 es
const vec2 P[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));
void main(){gl_Position=vec4(P[gl_VertexID],0,1);}`;

const TUNNEL_FS = `#version 300 es
precision highp float;
uniform vec2 uCentre;uniform float uUnit,uScroll,uSpin,uOpen,uExit,uAmount,uEnergy,uFlash,uGoal;
uniform vec3 uSpace,uDeep,uMid,uHot;
out vec4 o;
${NOISE}
void main(){
  vec2 p=(gl_FragCoord.xy-uCentre)/uUnit;
  float r=length(p)+1e-3;
  vec2 d=p/r;
  float z=1./(r+.06);
  float a=uSpin+z*.22;
  d=mat2(cos(a),-sin(a),sin(a),cos(a))*d;
  // Fibres of light: fine around the wall, long towards the vanishing point.
  float n1=noise(vec3(d*3.2,z*.85+uScroll));
  float n2=noise(vec3(d*9.,z*.5+uScroll*1.45));
  float n3=noise(vec3(d*27.,z*.28+uScroll*2.1));
  float fibre=smoothstep(.5,.95,n1*.3+n2*.4+n3*.36);
  float cloud=noise(vec3(d*1.4,z*1.5+uScroll*.8));
  float wall=smoothstep(.05,.75,r);
  float open=1.-smoothstep(uOpen-.35,uOpen,r);
  float shut=smoothstep(uExit-.3,uExit+.02,r);
  float edge=exp(-pow((r-uExit)*5.,2.))*step(.01,uExit);
  vec3 c=uDeep*(.1+.85*cloud*cloud)*wall;
  c+=uMid*(fibre*.72+pow(cloud,4.)*.3)*wall;
  c+=uHot*pow(fibre,3.2)*.5*smoothstep(.1,1.,r);
  c*=open*shut*uEnergy;
  c+=uMid*edge*.7*uEnergy;
  // The light at the end: small, grows on the way to the destination.
  float g=mix(.045,.13,uGoal);
  c+=(uHot*exp(-r*r/(g*g*.2))*.8+uMid*exp(-r*r/(g*g*2.2))*.7+uMid*exp(-r/(g*2.6))*.4)*uEnergy*(1.-smoothstep(0.,.5,uExit));
  c+=uFlash*(uHot*exp(-r*4.5)*.6+uMid*(exp(-r*1.8)*.7+.14));
  c=uSpace+c*.94;
  c=c/(1.+max(c-.75,0.));
  o=vec4(c*uAmount,uAmount);
}`;

const STAR_VS = `#version 300 es
layout(location=0) in vec4 aStar;layout(location=1) in float aTone;
uniform vec2 uRes,uCentre;uniform float uUnit,uTravel,uStretch,uAmount,uWidth;
out vec2 vUv;out float vA;out float vTone;out float vRatio;
const vec2 Q[4]=vec2[4](vec2(0,-1),vec2(1,-1),vec2(0,1),vec2(1,1));
void main(){
  vec2 q=Q[gl_VertexID];
  float z=fract(aStar.z-uTravel)*.97+.03;
  vec2 dir=vec2(cos(aStar.x),sin(aStar.x));
  float head=aStar.y*.42/z,tail=aStar.y*.42/(z+uStretch*(.1+.5*z));
  float w=uWidth*mix(.75,2.4,pow(1.-z,2.))*mix(.7,1.2,aStar.w);
  float len=max((head-tail)*uUnit,w*2.);
  vec2 at=uCentre+dir*(head*uUnit-len*(1.-q.x))+vec2(-dir.y,dir.x)*q.y*w;
  vUv=vec2(q.x,q.y);vRatio=len/w;vTone=aTone;
  vA=smoothstep(1.,.7,z)*aStar.w*uAmount;
  gl_Position=vec4(at/uRes*2.-1.,0,1);
}`;

const STAR_FS = `#version 300 es
precision mediump float;
in vec2 vUv;in float vA;in float vTone;in float vRatio;uniform vec3 uMid,uHot;out vec4 o;
void main(){
  float across=1.-vUv.y*vUv.y;
  float dotShape=max(0.,1.-length(vec2((vUv.x-.5)*2.,vUv.y)));
  float line=pow(vUv.x,1.4)*smoothstep(1.,.93,vUv.x)*across;
  float s=mix(dotShape,line,smoothstep(2.5,7.,vRatio));
  vec3 c=mix(uHot,uMid,vTone*.55*(1.-vUv.x*.4));
  o=vec4(c*s*vA,0.);
}`;

function program(gl: WebGL2RenderingContext, vs: string, fs: string) {
  const p = gl.createProgram()!;
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]] as const) {
    const s = gl.createShader(type)!;
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? 'shader');
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  const at = new Map<string, WebGLUniformLocation | null>();
  return {
    p,
    u: (name: string) => (at.has(name) ? at.get(name)! : (at.set(name, gl.getUniformLocation(p, name)), at.get(name)!)),
  };
}

/** Moves `from` towards `to`; `tau` is the time in seconds for about two thirds of the way. */
const ease = (from: number, to: number, dt: number, tau: number) => to + (from - to) * Math.exp(-dt / tau);

export class Tunnel {
  /** How visible the whole effect is, 0 to 1. The panels turn to glass with it. */
  amount = 0;
  /** Vanishing point in canvas pixels, from the left and the top. */
  centre: [number, number] = [0, 0];
  /** Size of the tunnel in canvas pixels. */
  unit = 1;
  /** Canvas pixels per pixel of the 1920 × 720 layout. */
  scale = 1;
  private colors: Rgb[] = [];
  private gl: WebGL2RenderingContext;
  private tunnel;
  private stars;
  private phase: Phase = 'off';
  private v = { travel: 0, scroll: 0, spin: 0, stretch: 0, open: 0, exit: 0, energy: 0, flash: 0, speed: 0, goal: 0, leaving: 0 };

  /** Throws when the browser has no WebGL2. */
  constructor(private canvas: HTMLCanvasElement) {
    const gl = canvas.getContext('webgl2', { alpha: true, antialias: false, premultipliedAlpha: true });
    if (!gl) throw new Error('no WebGL2');
    this.gl = gl;
    this.tunnel = program(gl, TUNNEL_VS, TUNNEL_FS);
    this.stars = program(gl, STAR_VS, STAR_FS);
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
    const data = new Float32Array(STARS * 5);
    for (let i = 0; i < STARS; i++) {
      data.set([rnd() * Math.PI * 2, 0.12 + 1.25 * Math.pow(rnd(), 0.8), rnd(), 0.35 + 0.65 * rnd(), rnd()], i * 5);
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 20, 0);
    gl.vertexAttribDivisor(0, 1);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 20, 16);
    gl.vertexAttribDivisor(1, 1);
    gl.enable(gl.BLEND);
  }

  /** Space, tunnel, light, brightest light: `jump` in the list of themes. */
  setColors(colors: readonly string[]) {
    this.colors = colors.map(rgb);
  }

  /** The effect has faded out completely. */
  get over() {
    return this.phase === 'off' && this.v.leaving === 0 && this.amount < 0.004;
  }

  /** Gives the graphics memory back at once. The canvas cannot be used again. */
  dispose() {
    this.gl.getExtension('WEBGL_lose_context')?.loseContext();
  }

  /** Moves the effect on by `dt` seconds. */
  step(dt: number, input: Input) {
    const v = this.v;
    if (input.phase !== this.phase) {
      if (input.phase === 'travelling') Object.assign(v, { flash: 1, open: 0, exit: 0, energy: 0, leaving: 0 });
      if (this.phase === 'travelling' && input.phase === 'off') Object.assign(v, { flash: 0.55, leaving: 2.6 });
      this.phase = input.phase;
    }
    const jump = this.phase === 'travelling';
    const align = this.phase === 'aligning';
    v.leaving = Math.max(0, v.leaving - dt);
    // The root keeps the slow ends of a jump lively: the last 10 s of the recorded one hardly move.
    v.speed = ease(v.speed, jump ? 0.35 + 0.65 * Math.sqrt(input.speed) : 0, dt, jump ? 0.9 : 0.25);
    v.stretch = ease(v.stretch, jump ? 0.35 + 0.65 * v.speed : align ? 0.035 : 0, dt, jump ? 0.35 : align ? 1.6 : 0.28);
    v.energy = ease(v.energy, jump ? 0.6 + 0.4 * v.speed : 0, dt, jump ? 0.5 : 0.75);
    if (jump) v.open = Math.min(6, v.open + dt * (0.6 + v.open * 2.6));
    if (!jump && v.open > 0) v.exit = Math.min(6, v.exit + dt * (0.5 + v.exit * 3.2));
    v.flash = ease(v.flash, 0, dt, 0.38);
    v.goal = input.progress;
    v.travel = (v.travel + dt * (0.012 + 1.05 * v.speed)) % 1000;
    v.scroll += dt * (0.1 + 3.1 * v.speed);
    v.spin += dt * 0.11 * v.speed;
    this.amount = ease(this.amount, jump || align || v.leaving > 0 ? 1 : 0, dt, jump ? 0.15 : 0.55);
  }

  draw() {
    const { gl, v, canvas } = this;
    const { width: w, height: h } = canvas;
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (this.amount < 0.004) return;
    const { scale, unit } = this;
    const [space, deep, mid, hot] = this.colors;
    const centre: [number, number] = [this.centre[0], h - this.centre[1]];
    const { p, u } = this.tunnel;
    gl.useProgram(p);
    gl.uniform2f(u('uCentre'), ...centre);
    const set = (get: (n: string) => WebGLUniformLocation | null, values: Record<string, number>) => {
      for (const [name, value] of Object.entries(values)) gl.uniform1f(get(name), value);
    };
    set(u, { uUnit: unit, uScroll: v.scroll, uSpin: v.spin, uOpen: v.open, uExit: v.exit, uAmount: this.amount, uEnergy: v.energy, uFlash: v.flash, uGoal: v.goal });
    gl.uniform3f(u('uSpace'), ...space);
    gl.uniform3f(u('uDeep'), ...deep);
    gl.uniform3f(u('uMid'), ...mid);
    gl.uniform3f(u('uHot'), ...hot);
    gl.blendFunc(gl.ONE, gl.ZERO);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    const s = this.stars;
    gl.useProgram(s.p);
    gl.uniform2f(s.u('uRes'), w, h);
    gl.uniform2f(s.u('uCentre'), ...centre);
    set(s.u, { uUnit: unit, uTravel: v.travel, uStretch: v.stretch, uAmount: this.amount, uWidth: 1.25 * scale });
    gl.uniform3f(s.u('uMid'), ...mid);
    gl.uniform3f(s.u('uHot'), ...hot);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, STARS);
  }
}
