import html
class Polygon:
 def __init__(self,xy,**k):self.xy=xy;self.k=k
class Ax:
 def __init__(self,f,x):self.f=f;self.x=x
 def xy(self,x,y):return self.x+(x+130)*3,150+(205-y)*3
 def set_facecolor(self,*a,**k):pass
 def set_aspect(self,*a,**k):pass
 def set_xlim(self,*a,**k):pass
 def set_ylim(self,*a,**k):pass
 def grid(self,*a,**k):pass
 def set_xlabel(self,*a,**k):pass
 def set_ylabel(self,*a,**k):pass
 def set_title(self,t,**k):self.f.t(self.x,117,t,20)
 def add_patch(self,p):
  pts=' '.join('%.2f,%.2f'%self.xy(*v) for v in p.xy);c=p.k['facecolor']
  self.f.s.append(f'<polygon points="{pts}" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-width="1.4"/>')
 def plot(self,x,y,*a,**k):
  c=k.get('c',k.get('color','#333'));w=k.get('lw',1.5);pts=' '.join('%.2f,%.2f'%self.xy(*q) for q in zip(x if isinstance(x,list) else [x], y if isinstance(y,list) else [y]))
  if a and a[0]=='o':
   xx,yy=self.xy(x,y);self.f.s.append(f'<circle cx="{xx}" cy="{yy}" r="4" fill="{c}"/>')
  else:self.f.s.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="'+('5 4' if k.get('ls','-')!='-' else '')+'"/>')
 def text(self,x,y,t,**k):xx,yy=self.xy(x,y);self.f.t(xx,yy,t,k.get('fontsize',10)*1.45,k.get('color','#333'))
class Fig:
 def __init__(self):self.s=['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="950"><rect width="1800" height="950" fill="#f7f8fa"/><g font-family="Arial,sans-serif">'];self.patch=self
 def set_facecolor(self,*a,**k):pass
 def t(self,x,y,t,size=15,c='#263248'):self.s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{html.escape(t)}</text>')
 def text(self,x,y,t,**k):self.t(x*1800,(1-y)*950,t,k.get('fontsize',10)*1.45,k.get('color','#333'))
 def suptitle(self,t,**k):self.t(50,50,t,26)
 def subplots_adjust(self,**k):pass
 def savefig(self,p):p.write_text(''.join(self.s)+'</g></svg>')
class plt:
 @staticmethod
 def subplots(*a,**k):f=Fig();return f,[Ax(f,40),Ax(f,950)]
 @staticmethod
 def close(*a):pass
