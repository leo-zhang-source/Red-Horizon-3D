from common import *
right=[(0,600),(28,555),(55,485),(84,390),(122,300),(184,225),(245,178),(330,110),(455,5),(594,-140),(714,-275),(808,-420),(870,-455),(811,-357),(718,-305),(611,-290),(503,-308),(396,-346),(311,-404),(252,-492),(192,-527),(143,-551),(100,-583),(48,-600),(0,-600)]
outline=right+[(-x,y) for x,y in right[-2:0:-1]]
center=Vector((0,-35,0));N=len(outline)
# Piecewise radial closed shells, kept separate for cutaway/editing.
def surface_xy(r,i):
 x,y=outline[i];return (x*r,center.y+(y-center.y)*r)
def skin(id,rings,module,material,thickness):
 verts=[]
 for offset in [0,-thickness]:
  for r,z in rings:
   for i in range(N):
    x,y=surface_xy(r,i);verts.append((x,y,z+offset))
 nring=len(rings);side=nring*N;faces=[]
 for k in range(nring-1):
  for i in range(N):
   j=(i+1)%N;a=k*N+i;b=k*N+j;c=(k+1)*N+j;d=(k+1)*N+i
   faces.extend([(a,d,c,b),(side+b,side+c,side+d,side+a)])
 for k in [0,nring-1]:
  for i in range(N):
   j=(i+1)%N;a=k*N+i;b=k*N+j
   faces.append((a,b,side+b,side+a) if k==0 else (b,a,side+a,side+b))
 return mesh(id,verts,faces,material,module)
def split_polygon(poly,axis,bound,keep_less):
 inside=[];outside=[]
 for p,q in zip(poly,poly[1:]+poly[:1]):
  dp=(p[axis]-bound)*(1 if keep_less else -1);dq=(q[axis]-bound)*(1 if keep_less else -1)
  (inside if dp<=1e-7 else outside).append(p)
  if (dp< -1e-7 and dq>1e-7) or (dp>1e-7 and dq< -1e-7):
   point=p+(q-p)*(dp/(dp-dq));inside.append(point);outside.append(point)
 return inside,outside
def cut_surface(ob,lo,hi):
 result=[]
 for face in ob.data.polygons:
  pending=[ob.data.vertices[i].co.copy() for i in face.vertices]
  for axis,bound,less in [(0,hi[0],True),(0,lo[0],False),(1,hi[1],True),(1,lo[1],False),(2,hi[2],True),(2,lo[2],False)]:
   if len(pending)<3:break
   pending,out=split_polygon(pending,axis,bound,less)
   if len(out)>=3:result.append(out)
 verts=[];faces=[]
 for poly in result:
  start=len(verts);verts.extend(poly);faces.append(tuple(range(start,len(verts))))
 old=ob.data;data=bpy.data.meshes.new(ob.name+'.cut');data.from_pydata(verts,[],faces);data.update()
 for m in old.materials:data.materials.append(m)
 ob.data=data
