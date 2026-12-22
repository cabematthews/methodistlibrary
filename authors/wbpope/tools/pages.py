"""Usage: pages.py VOL PAGE [PAGE2]  -> prints London + NY OCR per printed page and saves image halves.
VOL in 1,2,3 (London 2nd ed + NY 1881) or 75 (1875 first edition, single volume)."""
import gzip, json, sys, os, subprocess
SRC='/mnt/project-files/pope-compendium/sources'
ITEMS={l.split('\t')[0]:l.strip().split('\t')[1:] for l in open(f'{SRC}/items.tsv')}
VOLS={'1':('compendiumofchri01pope','compendiumofchri01pope_0'),'2':('compendiumofchri02pope','compendiumofchri02pope_0'),
      '3':('compendiumofchri03pope','compendiumofchri03pope_0'),'75':('compendiumofchri0000wbpo',None)}
_cache={}
def load(i):
    if i not in _cache:
        pi=json.loads(gzip.open(f'{SRC}/{i}_hocr_pageindex.json.gz').read())
        st=gzip.open(f'{SRC}/{i}_hocr_searchtext.txt.gz').read().decode()
        pn=json.load(open(f'{SRC}/{i}_page_numbers.json'))['pages']
        _cache[i]=(pi,st,pn)
    return _cache[i]
def leaf_for(i,page):
    pi,st,pn=load(i)
    for p in pn:
        if p['pageNumber']==str(page): return p['leafNum']
    # interpolate from nearest numbered page
    nums=[(int(p['pageNumber']),p['leafNum']) for p in pn if p['pageNumber'].isdigit()]
    best=min(nums,key=lambda x:abs(x[0]-page)); return best[1]+(page-best[0])
def text(i,leaf):
    pi,st,pn=load(i); s,e=pi[leaf][0],pi[leaf][1]; return st[s:e]
def image(i,leaf,out):
    host,d=ITEMS[i]
    url=f'https://{host}/BookReader/BookReaderImages.php?zip={d}/{i}_jp2.zip&file={i}_jp2/{i}_{leaf:04d}.jp2&id={i}&scale=1&rotate=0'
    if not os.path.exists(out): subprocess.run(['curl','-sS','--fail','-o',out,url],check=True)
if __name__=='__main__':
    vol=sys.argv[1]; a=int(sys.argv[2]); b=int(sys.argv[3]) if len(sys.argv)>3 else a
    lon,ny=VOLS[vol]
    for page in range(a,b+1):
        lf=leaf_for(lon,page)
        print(f'=== PAGE {page} | London leaf {lf} ===\n{text(lon,lf)}')
        if ny:
            nl=leaf_for(ny,page); print(f'--- NY leaf {nl} ---\n{text(ny,nl)}')

def prep_image(vol,page,which='lon'):
    """Download and crop the page image; return path."""
    from PIL import Image, ImageOps
    lon,ny=VOLS[vol]; i=lon if which=='lon' else ny
    lf=leaf_for(i,page); raw=f'/tmp/img/{i}_{lf:04d}.jpg'; os.makedirs('/tmp/img',exist_ok=True)
    image(i,lf,raw)
    im=Image.open(raw).convert('L'); w,h=im.size
    # crop to content: threshold dark pixels
    bw=im.point(lambda x:0 if x<140 else 255); inv=ImageOps.invert(bw); box=inv.getbbox()
    if box:
        x0,y0,x1,y1=box; pad=20; box=(max(0,x0-pad),max(0,y0-pad),min(w,x1+pad),min(h,y1+pad))
        im=im.crop(box)
    im.thumbnail((1100,1700)); out=f'/tmp/img/v{vol}{which}_p{page}.jpg'; im.save(out,quality=85); return out

import re, difflib
def norm_words(t):
    t=re.sub(r'-\s+','',t)
    return re.findall(r"[A-Za-zÀ-ÿͰ-Ͽἀ-῿]+|\d+",t)
def diff(vol,page):
    lon,ny=VOLS[vol]
    a=norm_words(text(lon,leaf_for(lon,page))); b=norm_words(text(ny,leaf_for(ny,page)))
    out=[]
    sm=difflib.SequenceMatcher(None,[w.lower() for w in a],[w.lower() for w in b],autojunk=False)
    for op,i1,i2,j1,j2 in sm.get_opcodes():
        if op!='equal':
            out.append(f"{op}: L[{' '.join(a[max(0,i1-3):i2+3])}] | NY[{' '.join(b[max(0,j1-3):j2+3])}]")
    return out
def batch(vol,a,b,imgs=True):
    lon,ny=VOLS[vol]
    for page in range(a,b+1):
        lf=leaf_for(lon,page)
        print(f'=== PAGE {page} | London leaf {lf} ===\n{text(lon,lf)}')
        if ny:
            print('--- London/NY OCR differences ---')
            for d in diff(vol,page): print('  ',d)
        if imgs: print('IMG', prep_image(vol,page))
