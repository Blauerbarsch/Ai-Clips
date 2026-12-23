"""Bausteine fuer alle Blender-Stile: Materialien, Augen, Lider, Muender, Fell, Licht. Koordinaten wie in form.py."""
import os
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from form import Clay,ball,block,ring,roll,rot,tube,rgb
FONT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"luckiest.ttf")
def empty(loc=(0,0,0),R=(0,0,0),parent=None,s=1):
    e=bpy.data.objects.new("e",None);bpy.context.scene.collection.objects.link(e)
    e.location=loc;e.rotation_euler=np.radians(R);e.parent=parent;e.scale=(s,)*3;return e
def link(o,parent=None,loc=None,R=None):
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    o.parent=parent
    if loc is not None:o.location=loc
    if R is not None:o.rotation_euler=np.radians(R)
    return o
def mat(name="m",color=None,rough=.5,metal=0,sheen=0,coat=0,sss=0,trans=0,emit=0,noise=None,bump=0,vary=0,emitcol=None,coatr=.05):
    """color=None: Farbe vom Netz (Col). noise=(scale,detail) fuer Bump."""
    m=bpy.data.materials.new(name);m.use_nodes=True
    N,L=m.node_tree.nodes,m.node_tree.links;b=N["Principled BSDF"]
    co=N.new("ShaderNodeTexCoord").outputs["Object"]
    if color is None:
        c=N.new("ShaderNodeAttribute");c.attribute_name="Col";c=c.outputs["Color"]
    else:
        c=N.new("ShaderNodeRGB");c.outputs[0].default_value=(*rgb(color),1);c=c.outputs[0]
    if vary:
        n=N.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=vary[0];n.inputs["Detail"].default_value=5;L.new(co,n.inputs["Vector"])
        r=N.new("ShaderNodeMapRange");r.inputs[1].default_value=.3;r.inputs[2].default_value=.7;r.inputs[3].default_value=1-vary[1];r.inputs[4].default_value=1+vary[1];L.new(n.outputs[0],r.inputs[0])
        h=N.new("ShaderNodeHueSaturation");L.new(c,h.inputs["Color"]);L.new(r.outputs[0],h.inputs["Value"]);c=h.outputs[0]
    L.new(c,b.inputs["Base Color"])
    b.inputs["Roughness"].default_value=rough;b.inputs["Metallic"].default_value=metal
    b.inputs["Sheen Weight"].default_value=sheen;b.inputs["Sheen Roughness"].default_value=.4
    b.inputs["Coat Weight"].default_value=coat;b.inputs["Coat Roughness"].default_value=coatr
    b.inputs["Subsurface Weight"].default_value=sss;b.inputs["Subsurface Scale"].default_value=.05
    b.inputs["Transmission Weight"].default_value=trans
    if emit:
        b.inputs["Emission Strength"].default_value=emit
        if emitcol: b.inputs["Emission Color"].default_value=(*rgb(emitcol),1)
        else: L.new(c,b.inputs["Emission Color"])
    if noise:
        n=N.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=noise[0];n.inputs["Detail"].default_value=noise[1];L.new(co,n.inputs["Vector"])
        u=N.new("ShaderNodeBump");u.inputs["Strength"].default_value=bump;u.inputs["Distance"].default_value=.02
        L.new(n.outputs[0],u.inputs["Height"]);L.new(u.outputs[0],b.inputs["Normal"])
    return m
def eyemat(iris="#3f8f6b",pup=.945,ir=.846,white="#f8f5ee",toon=False):
    m=bpy.data.materials.new("Auge");m.use_nodes=True;N,L=m.node_tree.nodes,m.node_tree.links;b=N["Principled BSDF"]
    co=N.new("ShaderNodeTexCoord");nv=N.new("ShaderNodeVectorMath");nv.operation="NORMALIZE";L.new(co.outputs["Object"],nv.inputs[0])
    s=N.new("ShaderNodeSeparateXYZ");L.new(nv.outputs[0],s.inputs[0]);g=N.new("ShaderNodeMath");g.operation="MULTIPLY";g.inputs[1].default_value=-1;L.new(s.outputs["Y"],g.inputs[0])
    r=N.new("ShaderNodeValToRGB");e=r.color_ramp.elements;w=rgb(white);k=(.004,.003,.003)
    e[0].position=0;e[0].color=(*w,1);e[1].position=1;e[1].color=(*k,1)
    if iris:
        P=((ir-.006,w),(ir,rgb(iris)*.25),(ir+.022,rgb(iris)),(pup-.008,rgb(iris)*.7),(pup,k))
    else: P=((pup-.006,w),(pup,k))
    for p,c in P: x=e.new(p);x.color=(*c,1)
    L.new(g.outputs[0],r.inputs[0])
    if toon:
        em=N.new("ShaderNodeEmission");L.new(r.outputs[0],em.inputs[0]);L.new(em.outputs[0],N["Material Output"].inputs[0]);return m
    L.new(r.outputs[0],b.inputs["Base Color"]);b.inputs["Roughness"].default_value=.12;b.inputs["Coat Weight"].default_value=1;b.inputs["Coat Roughness"].default_value=.02
    return m
def meshob(name,bm,m,parent=None,loc=None,R=None,smooth=True):
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(m)
    if smooth: me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),bool))
    return link(bpy.data.objects.new(name,me),parent,loc,R)
def sphere(r,m,parent=None,loc=(0,0,0),R=(0,0,0),s=(1,1,1)):
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=32,radius=r)
    o=meshob("kugel",bm,m,parent,loc,R);o.scale=s;return o
def lid(r,close,m,parent,loc,tilt=0,lower=False,th=.02,turn=0):
    """Augenlid: Halbschale, close 0..1 wie weit ueber das Auge gezogen; tilt neigt (Wut/Trauer)."""
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=48,radius=r)
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
    o=meshob("lid",bm,m,parent,loc)
    a=np.radians(-62+close*100) if not lower else np.radians(180+62-close*100)
    o.rotation_euler=(Matrix.Rotation(np.radians(turn),3,'Z')@Matrix.Rotation(np.radians(tilt),3,'Y')@Matrix.Rotation(a,3,'X')).to_euler()
    q=o.modifiers.new("s","SOLIDIFY");q.thickness=th;q.offset=1
    return o
def box(half,m,parent=None,loc=(0,0,0),R=(0,0,0),bev=.03,seg=5):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=2);bmesh.ops.scale(bm,vec=half,verts=bm.verts)
    o=meshob("kasten",bm,m,parent,loc,R)
    if bev:
        q=o.modifiers.new("b","BEVEL");q.width=bev;q.segments=seg;q.limit_method='ANGLE';q.harden_normals=False
        o.modifiers.new("w","WEIGHTED_NORMAL")
    return o
def cyl(r,h,m,parent=None,loc=(0,0,0),R=(0,0,0),bev=.02,r2=None):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=72,radius1=r,radius2=r if r2 is None else r2,depth=2*h)
    o=meshob("zyl",bm,m,parent,loc,R)
    if bev: q=o.modifiers.new("b","BEVEL");q.width=bev;q.segments=4;q.limit_method='ANGLE'
    return o
def wire(pts,r,m,parent=None,cyc=False,taper=None):
    c=bpy.data.curves.new("draht","CURVE");c.dimensions="3D";c.bevel_depth=r;c.bevel_resolution=5;c.use_fill_caps=True
    s=c.splines.new("NURBS" if len(pts)>3 else "POLY");s.points.add(len(pts)-1)
    for i,p in enumerate(pts): s.points[i].co=(*p,1);s.points[i].radius=1 if taper is None else taper[i]
    s.use_endpoint_u=True;s.use_cyclic_u=cyc;s.order_u=min(4,len(pts));s.resolution_u=8;c.materials.append(m)
    return link(bpy.data.objects.new("draht",c),parent)
def text(t,size,m,parent=None,loc=(0,0,0),R=(90,0,0),ext=.01,bev=.0,font=FONT):
    c=bpy.data.curves.new("text","FONT");c.body=t;c.font=bpy.data.fonts.load(font,check_existing=True);c.size=size;c.extrude=ext;c.bevel_depth=bev
    c.align_x="CENTER";c.align_y="CENTER";c.materials.append(m);return link(bpy.data.objects.new("text",c),parent,loc,R)
def colorize(o,color):
    me=o.data;a=me.color_attributes.new("Col","FLOAT_COLOR","POINT");a.data.foreach_set("color",np.tile((*rgb(color),1),len(me.vertices)).astype(np.float32))
def fur(ob,n,length,radius,m,seed=0,lay=(0,0,-.6),jitter=.5,curl=.0,keep=None,pts=4,tone=.25,rootdark=.6,flip=False):
    """Haare auf ein Netz setzen (ein einziges Kurvenobjekt)."""
    rng=np.random.default_rng(seed);me=ob.data;me.calc_loop_triangles()
    V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get("co",V);V=V.reshape(-1,3)
    NN=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get("normal",NN);NN=NN.reshape(-1,3)
    if flip: NN=-NN
    C=np.empty(len(me.vertices)*4,np.float32);me.color_attributes["Col"].data.foreach_get("color",C);C=C.reshape(-1,4)
    T=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get("vertices",T);T=T.reshape(-1,3)
    ar=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)
    if keep is not None: ar=ar*keep(V[T].mean(1),C[T].mean(1))
    t=T[rng.choice(len(T),n,p=ar/ar.sum())];u=rng.random((n,2));f=u.sum(1)>1;u[f]=1-u[f];w=np.c_[1-u.sum(1),u]
    P=(V[t]*w[...,None]).sum(1);Q=(NN[t]*w[...,None]).sum(1);Q/=np.linalg.norm(Q,axis=1)[:,None]+1e-9;K=(C[t]*w[...,None]).sum(1)
    d=Q+np.array(lay)*.5+rng.normal(0,jitter,(n,3));d/=np.linalg.norm(d,axis=1)[:,None]
    L=length*rng.uniform(.6,1.15,n);s=np.linspace(0,1,pts)
    ph=rng.uniform(0,6.28,n);e1=np.cross(d,Q+.01);e1/=np.linalg.norm(e1,axis=1)[:,None]+1e-9;e2=np.cross(d,e1)
    X=P[:,None]+(Q*.35)[:,None]*(L[:,None]*s)[...,None]+(d*.7)[:,None]*(L[:,None]*s)[...,None]+(np.array(lay)*.35)[None,None]*(L[:,None]*s**2)[...,None]
    if curl: a=ph[:,None]+s*7;X+=curl*(np.cos(a)[...,None]*e1[:,None]+np.sin(a)[...,None]*e2[:,None])*s[None,:,None]
    h=bpy.data.hair_curves.new("haar");h.add_curves([pts]*n)
    h.attributes["position"].data.foreach_set("vector",X.astype(np.float32).ravel())
    r=h.attributes.get("radius") or h.attributes.new("radius","FLOAT","POINT");r.data.foreach_set("value",(radius*np.tile(1-.75*s**2,n)).astype(np.float32))
    k=K[:,None]*(1+rng.normal(0,tone,(n,1,1)).clip(-.6,.6))*(rootdark+(1-rootdark)*s)[None,:,None];k[...,3]=1
    a=h.attributes.new("Col","FLOAT_COLOR","POINT");a.data.foreach_set("color",k.clip(0,2).astype(np.float32).ravel())
    h.materials.append(m);o=bpy.data.objects.new("haar",h);link(o,ob.parent);o.matrix_local=ob.matrix_local.copy();return o
def area(loc,target,size,power,color="#ffffff"):
    l=bpy.data.lights.new("l","AREA");l.shape="DISK";l.size=size;l.energy=power;l.color=rgb(color);o=link(bpy.data.objects.new("l",l),None,loc)
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler();return o
def world(color,s=1):
    w=bpy.data.worlds.new("w");bpy.context.scene.world=w;w.use_nodes=True;b=w.node_tree.nodes["Background"];b.inputs[0].default_value=(*rgb(color),1);b.inputs[1].default_value=s
def outward(o):
    """Netz-Normalen sicher nach aussen drehen."""
    bm=bmesh.new();bm.from_mesh(o.data)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces);bm.to_mesh(o.data);o.data.update()
    bm.free();return o
_obj=Clay.object
Clay.object=lambda self,*a,**k:outward(_obj(self,*a,**k))
def mouth(parent,loc,w,h,bend,lip,R=(0,0,0),teeth=True,tongue="#e8607a",dark="#3a0a10",lipr=.022,depth=.05,smooth_n=48):
    """Mund als eigenes Teil: Lippenring, dunkle Hoehle, Zaehne, Zunge. bend>0 lacht."""
    e=empty(loc,R,parent);t=np.linspace(0,2*np.pi,smooth_n,endpoint=False)
    X=w*np.cos(t);Z=h*np.sin(t)*(1-.25*np.cos(t)**2)+bend*X**2
    wire([(x,0,z) for x,z in zip(X,Z)],lipr,lip,e,cyc=True)
    bm=bmesh.new();v=[bm.verts.new((x,.004,z)) for x,z in zip(X,Z)];bm.faces.new(v);meshob("hoehle",bm,mat("hoehle",dark,.7),e,smooth=False)
    def strip(z0,z1,wf,y,col,r):
        n=25;bm=bmesh.new();a=[];b=[]
        for x in np.linspace(-w*wf,w*wf,n):
            lim=h*np.sqrt(max(0,1-(x/w)**2))*(1-.25*(x/w)**2)
            a.append(bm.verts.new((x,y,min(z1*h,lim)+bend*x*x)));b.append(bm.verts.new((x,y,max(min(z0*h,lim),-lim)+bend*x*x)))
        for i in range(n-1): bm.faces.new((a[i],a[i+1],b[i+1],b[i]))
        o=meshob("st",bm,mat("zahn",col,r,coat=.5),e,smooth=False);q=o.modifiers.new("s","SOLIDIFY");q.thickness=.012;return o
    if teeth: strip(.45,1,.93,-.004,"#fffaf0",.25)
    if tongue: sphere(1,mat("zunge",tongue,.4,coat=.4,sss=.2),e,(0,.0,-h*.62),s=(w*.52,.02,h*.36))
    return e
def mix2(a,b,t): return "#%02x%02x%02x"%tuple(int(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))
