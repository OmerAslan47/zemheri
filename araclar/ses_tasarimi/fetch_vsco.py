import json,re,os,urllib.request,urllib.parse,concurrent.futures as cf
w=[x['path'] for x in json.load(open('vsco.json'))['tree'] if x['path'].endswith('.wav')]
pats=[r'Strings/Cello Section/(susvib|trem)/',r'Strings/Violin Section/(susVib|Trem)/',r'Strings/Viola Section/(susvib|trem)/.*(rr1|_1)',
 r'Strings/Solo Contrabass/(SusNV|Trem)/.*rr1',r'Woodwinds/Flute/susNV/',r'varMetal/Gong/gong_(hit_(f|mf)|.*roll|.*scrape)',r'Cymbals/susp/susp_FX',
 r'drums/bass/bdrum[23]_(f|ff|mf|pp)_',r'ethnic/giant/(mallet|hand)/.*_hit_',r'Strings/Cello Section/spic/spic_.*v2_RR1',r'Percussion/Timpani/Rolls/']
sel=[p for p in w if any(re.search(x,p,re.I) for x in pats)]
os.makedirs('vsco',exist_ok=True)
def get(p):
    o='vsco/'+p.replace('VSCO 1 Percussion/','P1/').replace('/','__')
    if os.path.exists(o): return
    u='https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/'+urllib.parse.quote(p)
    try: open(o,'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'game-asset-fetch/1.0'}),timeout=120).read())
    except Exception as e: print(p,e)
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(get,sel))
print(len(sel),len(os.listdir('vsco')))
