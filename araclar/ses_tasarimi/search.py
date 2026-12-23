import json,csv,re,sys
M={}
for s in ('dev','eval'):
    d=json.load(open('meta/%s_clips_info_FSD50K.json'%s,encoding='utf-8'))
    lab={r['fname']:r['labels'] for r in csv.DictReader(open('meta/%s.csv'%s,encoding='utf-8'))}
    for k,v in d.items():
        if 'publicdomain/zero' in v['license']:
            M[k]=(s,v,lab.get(k,''))
def find(rx,lab=None,n=25):
    out=[]
    for k,(s,v,l) in M.items():
        t=v['title']+' | '+' '.join(v['tags'])
        if re.search(rx,t,re.I) and (not lab or re.search(lab,l)):
            out.append((k,s,v['title'][:70],l[:40]))
    return out[:n],len(out)
if __name__=='__main__':
    for q in sys.argv[1:]:
        rx,_,lab=q.partition('@')
        o,n=find(rx,lab or None,int(__import__('os').environ.get('N','25')))
        print('##',q,n)
        for r in o: print(' ',r[0],r[1],r[2])
