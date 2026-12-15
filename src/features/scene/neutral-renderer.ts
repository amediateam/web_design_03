import { bufferSize, neutralPlane, perspective } from "./scene-math";
type Renderer = { draw: (width:number,height:number,ratio:number)=>void; dispose:()=>void };
// Independently authored WebGL2 shaders; no original code, shaders, media or 3D scene.
const vertex = `#version 300 es
in vec2 aPosition;
in vec2 aUV;
uniform mat4 uProjection;
out vec2 vUV;
void main(){vUV=aUV;gl_Position=uProjection*vec4(aPosition.x,aPosition.y,-3.5,1.0);}`;
const fragment = `#version 300 es
precision mediump float;
uniform sampler2D uTexture;
in vec2 vUV;
out vec4 color;
void main(){color=texture(uTexture,vUV);}`;
export function makeNeutralRenderer(canvas:HTMLCanvasElement,attrs:WebGLContextAttributes):Renderer|null {
  const gl=canvas.getContext("webgl2",attrs);
  if(!gl)return null;
  const shaders:WebGLShader[]=[],buffers:WebGLBuffer[]=[];
  let program:WebGLProgram|null=null,texture:WebGLTexture|null=null,disposed=false;
  const dispose=()=>{if(disposed)return;disposed=true;for(const s of shaders)gl.deleteShader(s);for(const b of buffers)gl.deleteBuffer(b);if(texture)gl.deleteTexture(texture);if(program)gl.deleteProgram(program);};
  const compile=(type:number,source:string)=>{const s=gl.createShader(type);if(!s)throw Error("shader unavailable");shaders.push(s);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error("shader compile failed");return s;};
  const buffer=()=>{const b=gl.createBuffer();if(!b)throw Error("buffer unavailable");buffers.push(b);return b;};
  try{
    program=gl.createProgram();if(!program)throw Error("program unavailable");
    gl.attachShader(program,compile(gl.VERTEX_SHADER,vertex));gl.attachShader(program,compile(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error("link failed");
    for(const s of shaders.splice(0))gl.deleteShader(s);
    const {vertices,indices}=neutralPlane(),v=buffer(),i=buffer();
    gl.bindBuffer(gl.ARRAY_BUFFER,v);gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,i);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
    texture=gl.createTexture();if(!texture)throw Error("texture unavailable");
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,2,2,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([208,208,208,255,232,232,232,255,232,232,232,255,208,208,208,255]));
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
    const pos=gl.getAttribLocation(program,"aPosition"),uv=gl.getAttribLocation(program,"aUV"),proj=gl.getUniformLocation(program,"uProjection"),sampler=gl.getUniformLocation(program,"uTexture");
    if(pos<0||uv<0||!proj||!sampler)throw Error("shader locations unavailable");
    return {dispose,draw(width,height,ratio){
      if(disposed||gl.isContextLost())return;
      const size=bufferSize(width,height,ratio);if(canvas.width!==size.width)canvas.width=size.width;if(canvas.height!==size.height)canvas.height=size.height;
      gl.viewport(0,0,size.width,size.height);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.disable(gl.CULL_FACE);gl.depthMask(false);gl.useProgram(program);gl.bindBuffer(gl.ARRAY_BUFFER,v);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,i);
      gl.enableVertexAttribArray(pos);gl.vertexAttribPointer(pos,2,gl.FLOAT,false,16,0);gl.enableVertexAttribArray(uv);gl.vertexAttribPointer(uv,2,gl.FLOAT,false,16,8);
      gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);gl.uniform1i(sampler,0);gl.uniformMatrix4fv(proj,false,perspective(width/height));gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0);
      if(gl.getError()!==gl.NO_ERROR)throw Error("draw failed");
    }};
  }catch{dispose();return null}
}
