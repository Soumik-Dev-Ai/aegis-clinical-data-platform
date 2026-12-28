import {
  Scene, PerspectiveCamera, WebGLRenderer, Group, Shape, ExtrudeGeometry,
  Mesh, ShaderMaterial, Vector2
} from 'three'

// The curved inner corners and the bevel catch light as the stack rotates.
function profile() {
  const corners:Vector2[]=[]
  for(let i=0;i<8;i++){
    const a=i*Math.PI/4, half=.35
    for (const [x,y] of [[2,-half],[2,half],[half/Math.tan(Math.PI/8),half]]) {
      corners.push(new Vector2(x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a)))
    }
  }
  const shape=new Shape()
  corners.forEach((c,i)=>{
    const cut=(k:number)=>c.clone().addScaledVector(corners[(i+k+24)%24].clone().sub(c).normalize(), i%3===2?.065:.105)
    const from=cut(-1),to=cut(1)
    if(!i)shape.moveTo(from.x,from.y)
    else shape.lineTo(from.x,from.y)
    shape.quadraticCurveTo(c.x,c.y,to.x,to.y)
  })
  shape.closePath()
  return shape
}

const vertexShader=`
varying vec3 p;
varying vec3 n;
varying vec3 eye;
void main(){
  vec4 mv=modelViewMatrix*vec4(position,1.);
  p=position;
  eye=-mv.xyz;
  n=normalMatrix*normal;
  gl_Position=projectionMatrix*mv;
}`

// A compact studio-light model for tinted polished resin. No external environment map.
const fragmentShader=`
varying vec3 p;
varying vec3 n;
varying vec3 eye;
uniform float level;
uniform float blue;
float strip(float d, float width) {return exp(-abs(d)/width);}
void main() {
  vec3 N=normalize(n), V=normalize(eye), R=reflect(-V,N);
  float facing=max(0.,dot(N,V));
  float fresnel=pow(1.-facing,3.);
  float sky=dot(N,normalize(vec3(-.4,.75,.62)));
  float bands = 0.35*sin(p.x*2. + p.y*1.3 + R.y*2.)+.3*cos(p.y*2. - p.x*.6 + R.x*3.);
  float side=1.-smoothstep(.035,.095,abs(p.z-.055));
  float intensity=clamp(.38+.3*sky+.24*bands+.095*p.y-.08*p.x+.15*level,0.,1.);
  vec3 wine=mix(vec3(.16,.002,.029),vec3(.012,.036,.19),blue);
  vec3 ruby=mix(vec3(.68,.018,.145),vec3(.055,.24,.76),blue);
  vec3 glow=mix(vec3(1.,.31,.29),vec3(.28,.69,1.),blue);
  vec3 color=mix(wine,ruby,smoothstep(.0,.78,intensity));
  color=mix(color,glow,smoothstep(.67,1.16,intensity));
  color*=1.-side*.34;
  float glint=strip(R.y*.9+R.x*.36-.48,.04)+.75*strip(R.x+.56,.065)+.46*strip(R.y+.83,.04);
  float edge=strip(abs(p.z-.055)-.075,.006);
  color+=glow*(.32*edge+.28*side*strip(p.z-.065,.024));
  color+=vec3(.96,.97,1.)*(glint*.65+fresnel*.42+.14*pow(max(0.,R.y),3.)+.1*edge);
  color+=.018*(fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))))-.5);
  gl_FragColor=vec4(color,1.);
}`

export type View = {x:number,y:number,spin:number,spread:boolean,play:boolean,dark:boolean}
export function createScene(canvas:HTMLCanvasElement, state:View) {
  const renderer=new WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'low-power'})
  const camera=new PerspectiveCamera(31,1,.1,50)
  const scene=new Scene(),group=new Group()
  scene.add(group)
  const geometry=new ExtrudeGeometry(profile(),{depth:.11,bevelThickness:.035,bevelSize:.035,bevelSegments:5,curveSegments:4})
  const plates=Array.from({length:5},(_,i)=>{
    const material=new ShaderMaterial({vertexShader,fragmentShader,uniforms:{level:{value:i/4},blue:{value:0}}})
    const plate=new Mesh(geometry,material)
    group.add(plate)
    return plate
  })
  let frame=0, last=0, visible=true, distance=9, x=state.x,y=state.y,z=state.spin, separation=0
  function paint(now:number) {
    frame=0
    const dt=Math.min((now-last)/1000,.06)
    if (state.play && dt<.031) {wake();return}
    last=now
    if(state.play) state.spin+=dt*.115
    const t=1-Math.exp(-dt*13)
    x+=(state.x-x)*t;y+=(state.y-y)*t;z+=(state.spin-z)*t
    separation+=(Number(state.spread)-separation)*t
    group.rotation.set(x,y,z,'YXZ')
    camera.position.z=distance+separation*1.35
    plates.forEach((plate,i)=>{
      plate.position.z=(i-2)*(.191+separation*.52)-.055
      plate.material.uniforms.blue.value=Number(state.dark)
    })
    renderer.render(scene,camera)
    if(state.play||Math.abs(x-state.x)+Math.abs(y-state.y)+Math.abs(z-state.spin)+Math.abs(Number(state.spread)-separation)>.0005)wake()
  }
  function wake(){ if(!frame && visible && !document.hidden) frame=requestAnimationFrame(paint) }
  const resize=new ResizeObserver(()=>{
    const w=Math.max(canvas.clientWidth,1),h=Math.max(canvas.clientHeight,1)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.7,1200/Math.max(w,h)))
    renderer.setSize(w,h,false)
    camera.aspect=w/h;camera.updateProjectionMatrix()
    distance=8.55/Math.min(1,camera.aspect)
    wake()
  })
  resize.observe(canvas)
  const observer=new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;wake()})
  observer.observe(canvas)
  document.addEventListener('visibilitychange',wake)
  wake()
  return {wake,dispose(){
    visible=false;cancelAnimationFrame(frame);observer.disconnect();resize.disconnect()
    document.removeEventListener('visibilitychange',wake)
    geometry.dispose();plates.forEach(p=>p.material.dispose());renderer.dispose()
  }}
}
