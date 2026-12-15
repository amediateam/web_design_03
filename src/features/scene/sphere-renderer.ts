import {bufferSize,perspective} from "./scene-math";
import {meshData,type Tile} from "./sphere-engine-math";
type Renderer={draw:(width:number,height:number,ratio:number,tiles:Tile[],selected:number|null,hovered:number|null)=>void;dispose:()=>void};
// Independent neutral checker texture, no original assets or shaders.
const vertex=`#version 300 es
in vec3 aPosition;in vec2 aUV;in float aShade;
uniform mat4 uProjection;out vec2 vUV;out float vShade;
void main(){vUV=aUV;vShade=aShade;gl_Position=uProjection*vec4(aPosition-vec3(0.,0.,520.),1.);}`;
const fragment=`#version 300 es
precision mediump float;uniform sampler2D uTexture;in vec2 vUV;in float vShade;out vec4 color;
void main(){vec3 tex=texture(uTexture,vUV).rgb;float border=step(.025,vUV.x)*step(.025,vUV.y)*step(vUV.x,.975)*step(vUV.y,.975);color=vec4(mix(vec3(.20),tex*vShade,border),1.);}`;
export function makeSphereRenderer(canvas:HTMLCanvasElement,attrs:WebGLContextAttributes):Renderer|null{
  const gl=canvas.getContext("webgl2",attrs);if(!gl)return null;
  const shaders:WebGLShader[]=[],buffers:WebGLBuffer[]=[];
  let program:WebGLProgram|null=null,texture:WebGLTexture|null=null,disposed=false;
  const dispose=()=>{if(disposed)return;disposed=true;for(const s of shaders)gl.deleteShader(s);for(const b of buffers)gl.deleteBuffer(b);if(texture)gl.deleteTexture(texture);if(program)gl.deleteProgram(program);};
  function compile(type:number,source:string){const s=gl!.createShader(type);if(!s)throw Error("shader unavailable");shaders.push(s);gl!.shaderSource(s,source);gl!.compileShader(s);if(!gl!.getShaderParameter(s,gl!.COMPILE_STATUS))throw Error("compile failed");return s;}
  function buffer(){const b=gl!.createBuffer();if(!b)throw Error("buffer unavailable");buffers.push(b);return b;}
  try{
    program=gl.createProgram();if(!program)throw Error("program unavailable");
    gl.attachShader(program,compile(gl.VERTEX_SHADER,vertex));gl.attachShader(program,compile(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error("link failed");
    for(const s of shaders.splice(0))gl.deleteShader(s);
    const v=buffer(),i=buffer();texture=gl.createTexture();if(!texture)throw Error("texture unavailable");
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,2,2,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([224,224,224,255,246,246,246,255,246,246,246,255,224,224,224,255]));
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
    const pos=gl.getAttribLocation(program,"aPosition"),uv=gl.getAttribLocation(program,"aUV"),shade=gl.getAttribLocation(program,"aShade"),proj=gl.getUniformLocation(program,"uProjection"),sampler=gl.getUniformLocation(program,"uTexture");
    if(pos<0||uv<0||shade<0||!proj||!sampler)throw Error("shader locations unavailable");
    return {dispose,draw(width,height,ratio,tiles,selected,hovered){
      if(disposed||gl.isContextLost())return;
      const size=bufferSize(width,height,ratio);if(canvas.width!==size.width)canvas.width=size.width;if(canvas.height!==size.height)canvas.height=size.height;
      const data=meshData(tiles,selected,hovered);
      gl.viewport(0,0,size.width,size.height);gl.clearColor(0,0,0,0);gl.depthMask(true);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);gl.useProgram(program);
      gl.bindBuffer(gl.ARRAY_BUFFER,v);gl.bufferData(gl.ARRAY_BUFFER,data.vertices,gl.DYNAMIC_DRAW);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,i);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,data.indices,gl.STATIC_DRAW);
      gl.enableVertexAttribArray(pos);gl.vertexAttribPointer(pos,3,gl.FLOAT,false,24,0);gl.enableVertexAttribArray(uv);gl.vertexAttribPointer(uv,2,gl.FLOAT,false,24,12);gl.enableVertexAttribArray(shade);gl.vertexAttribPointer(shade,1,gl.FLOAT,false,24,20);
      gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);gl.uniform1i(sampler,0);gl.uniformMatrix4fv(proj,false,perspective(width/height));gl.drawElements(gl.TRIANGLES,data.indices.length,gl.UNSIGNED_SHORT,0);
      if(gl.getError()!==gl.NO_ERROR)throw Error("draw failed");
    }};
  }catch{dispose();return null}
}
