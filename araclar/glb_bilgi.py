"""GLB dosyalarinin olcusunu (eksen basina min/max) ve dugumlerini yazar: python glb_bilgi.py dosya..."""
import json, struct, sys, pathlib
def mul(a,b): return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def trs(n):
    if "matrix" in n: m=n["matrix"]; return [[m[c*4+r] for c in range(4)] for r in range(4)]
    x,y,z,w=n.get("rotation",[0,0,0,1]); s=n.get("scale",[1,1,1]); t=n.get("translation",[0,0,0])
    R=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return [[R[i][j]*s[j] for j in range(3)]+[t[i]] for i in range(3)]+[[0,0,0,1]]
for f in sys.argv[1:]:
    b=pathlib.Path(f).read_bytes(); n=struct.unpack("<I",b[12:16])[0]; g=json.loads(b[20:20+n]); lo=[1e9]*3; hi=[-1e9]*3
    def gez(i,m):
        nd=g["nodes"][i]; m=mul(m,trs(nd))
        if "mesh" in nd:
            for p in g["meshes"][nd["mesh"]]["primitives"]:
                a=g["accessors"][p["attributes"]["POSITION"]]
                for c in range(8):
                    v=[(a["max"] if c>>k&1 else a["min"])[k] for k in range(3)]+[1]
                    for k in range(3): q=sum(m[k][j]*v[j] for j in range(4)); lo[k]=min(lo[k],q); hi[k]=max(hi[k],q)
        for c in nd.get("children",[]): gez(c,m)
    for r in g["scenes"][g.get("scene",0)]["nodes"]: gez(r,[[float(i==j) for j in range(4)] for i in range(4)])
    ad=[x.get("name","?") for x in g["nodes"]]
    print(pathlib.Path(f).stem, "x[%.2f %.2f] y[%.2f %.2f] z[%.2f %.2f]"%(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]), ",".join(ad[:9]) if len(ad)>1 else "", "ANIM:"+",".join(a["name"] for a in g["animations"]) if g.get("animations") else "")
