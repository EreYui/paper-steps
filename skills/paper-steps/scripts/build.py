#!/usr/bin/env python3
"""Build exactly the requested file from a paper-steps storyboard. HTML needs only stdlib."""
import argparse, base64, json, math, os, shutil, struct, subprocess, sys, tempfile, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()
INK, GRAY, GREEN, BROWN, BLUE = '#1d211f','#555d5b','#18766a','#a65e24','#236987'
RULE, PAPER, WHITE, YELLOW, STEEL = '#d2d6d2','#faf8f2','#ffffff','#f6d769','#becad4'
ACCENTS = [BROWN,GREEN,BLUE]
L, R = 56,1224

def require(cond, msg):
    if not cond:
        raise ValueError(msg)

def string(value, name='text'):
    require(isinstance(value,str) and value.strip(), '缺少或无效的 '+name)
    return value.strip()

def number(v):
    return type(v) in (int,float) and math.isfinite(v)

def units(t):
    return sum(1 if unicodedata.east_asian_width(c) in ('F','W') else
               .32 if c in ' ilI.,:/[]()' else .66 if c.isupper() else .57 for c in t)

def lines(s, width, sz):
    out=[]
    for row in s.splitlines():
        while units(row)*sz > width*.98:
            i=1
            while i<len(row) and units(row[:i+1])*sz <= width*.98:
                i+=1
            if i<len(row) and row[i].isascii() and row[i].isalnum():
                while i>1 and row[i-1].isascii() and row[i-1].isalnum(): i-=1
            while i>1 and row[i] in '、。！？，；：）】”》': i-=1
            if row[i-1] in '（《【“': i-=1
            require(i>0,'文字无法断行，请缩短内容')
            out.append(row[:i].strip())
            row=row[i:].strip()
        if row: out.append(row)
    return out

def pic_info(path):
    raw=path.read_bytes()
    if raw.startswith(b'\x89PNG\r\n\x1a\n'):
        w,h=struct.unpack('>II',raw[16:24])
        mime='image/png'
    elif raw.startswith(b'\xff\xd8'):
        i=2
        while i<len(raw)-8 and raw[i]==255:
            m=raw[i+1]
            if m==255:
                i+=1
                continue
            if m in (192,193,194,195,197,198,199,201,202,203,205,206,207):
                h,w=struct.unpack('>HH',raw[i+5:i+9])
                break
            n=int.from_bytes(raw[i+2:i+4],'big')
            require(n>=2,'JPEG 数据无效')
            i+=n+2
        else: raise ValueError('请导出为标准 RGB PNG 或 JPEG')
        mime='image/jpeg'
    else: raise ValueError(f'{path.name} 请使用 PNG 或 JPEG 原图')
    require(w>0 and h>0,'图片尺寸无效')
    return dict(w=w,h=h,mime=mime,data=base64.b64encode(raw).decode())

def draw(s,idx,total,base,images,common):
    kind=s['kind']
    require(kind in ('open','focus','pair','bars','scale','wide','argument'),'未知版式 '+kind)
    ops=[]
    def op(t,x,y,w,h,**kw):
        require(w>0 and h>0 and x>=0 and y>=0 and x+w<=1280.1 and y+h<=720.1,'元素越出画布')
        ops.append(dict(type=t,rect=[round(a,3) for a in (x,y,w,h)],**kw))
    def tx(t,x,y,w,h,size=24,face='sans',color=INK,bold=False,align='left',role='',rows=1,**kw):
        t=string(t,role or '文字')
        if role in ('Title','Panel heading'): require(not t.endswith(('。','.')),'标题不留句号')
        if rows>1:
            parts=lines(t,w,size)
            require(len(parts)<=rows,f'文字超过 {rows} 行，请精简或拆页「{t}」')
            t='\n'.join(parts)
        else: require('\n' not in t and units(t)*size<=w*1.015, f'单行内容过宽「{t}」，请缩短或拆分')
        op('text',x,y,w,h,text=t,size=size,face=face,color=color,bold=bold,align=align,role=role,**kw)
    def rule(x,y,w,color=RULE,**kw):
        op('rule',x,y,w,1,color=color,**kw)
    def figure(item,x,y,w,h,**kw):
        path=(base/string(item.get('image'),'image')).resolve()
        require(path.is_relative_to(base),'图片应在分镜文件同目录或其子目录')
        key=str(path.relative_to(base))
        if key not in images: images[key]=pic_info(path)
        im=images[key]
        ratio=min(w/im['w'],h/im['h'])
        a,b=im['w']*ratio,im['h']*ratio
        r=(x+(w-a)/2,y+(h-b)/2,a,b)
        op('image',*r,key=key,alt=string(item.get('alt'),'alt'),**kw)
        return r
    section=string(s.get('section'),'section')
    ref=string(s.get('ref'),'ref')
    title=string(s.get('title'),'title')
    last=string(s.get('takeaway'),'takeaway')
    source=string(s.get('source') or common or ref,'source')
    bg=PAPER if kind in ('open','bars','scale') else WHITE
    tx(f'{idx:02d} / {total:02d}',L,17,96,35,18,'mono',bold=True,role='Section index')
    op('rule',156,25,1,19,color='#838984')
    tx(section,176,14,425,40,18,bold=True,role='Section')
    tx(ref,612,14,612,40,18,'serif',GRAY,True,'right',role='Source')
    rule(L,60,1168,'#828884')
    rule(L,632,1168)
    if kind!='open':
        tw=856 if s.get('tag') else 1168
        tx(title,L,69,tw,71,38,'serif',bold=True,role='Title')
        if s.get('tag'): tx(s['tag'],920,77,304,55,21,'sans',GREEN,True,'right',role='Topic')
    cues=list(s.get('notes',[]))
    require(isinstance(s.get('notes',[]),list) and all(isinstance(c,str) and c.strip() for c in cues),'notes 需为字符串数组')
    captions=[]
    if kind=='open':
        tx(title,L,94,752,183,56,'serif',bold=True,role='Title',rows=2)
        op('wave',826,107,388,152)
        stops=s.get('stops',[])
        require(2<=len(stops)<=5,'开篇需要 2 至 5 个定位点')
        rule(L,372,1168,'#66756e',track=True)
        width=1168/len(stops)
        for k,(label,msg) in enumerate(stops):
            x=L+k*width
            op('node',x+width/2-7,365,14,14,color=GREEN,index=k)
            tx(label,x+5,405,width-10,54,28,'serif',GREEN,True,'center',index=k)
            tx(msg,x+6,464,width-12,66,24,'serif',INK,True,'center',rows=2,index=k)
    if kind in ('focus','argument'):
        steps=s['steps']
        require(1<=len(steps)<=3,'逐图讲解每页 1 至 3 步')
        if kind=='focus':
            x,y,w,h=figure(s,66,153,474,451,focus=True)
        else:
            tx(s['lead'],L,188,480,180,41,'serif',GREEN,True,rows=3)
            tx(s['detail'],L,391,472,153,24,'sans',GRAY,rows=4)
        op('rule',563,160,1,436,color=RULE)
        dy=min(146,429/len(steps))
        start=378-dy*len(steps)/2
        for k,st in enumerate(steps):
            color=ACCENTS[k]
            if kind=='focus':
                a,b,c,d=st['box']
                require(all(number(v) and 0<=v<=1 for v in [a,b,c,d]) and a+c<=1.000001 and b+d<=1.000001 and c*d>0,'高亮框不是图内的归一化矩形')
                op('box',x+w*a,y+h*b,w*c,h*d,color=color,index=k,base=[x,y,w,h])
            yy=start+k*dy
            rule(609,yy,615)
            tx(f'{k+1:02}',609,yy+12,62,48,20,'mono',color,True,reveal=k)
            tx(st['label'],673,yy+8,551,55,28,'serif',color,True,role='Panel heading',reveal=k)
            tx(st['text'],673,yy+60,551,70,23,'sans',INK,rows=2,reveal=k)
            captions.append(st.get('say') or st['text'])
        rule(609,start+len(steps)*dy,615)
    if kind=='pair':
        require(len(s['panels'])==2,'双图对照需两项')
        op('rule',640,162,1,434,color=RULE)
        for k,panel in enumerate(s['panels']):
            x=L+604*k
            figure(panel,x,156,564,307,pair=k)
            rule(x,483,564)
            tx(panel['label'],x,489,564,46,25,'serif',[BLUE,GREEN][k],True,role='Panel heading',reveal=k)
            tx(panel['text'],x,538,564,77,23,rows=2,reveal=k)
            captions.append(panel.get('say') or panel['text'])
    if kind=='wide':
        x,y,w,h=figure(s,L,154,1168,445,focus=True)
        for k,st in enumerate(s.get('steps',[])):
            a,b,c,d=st['box']
            require(all(number(v) and 0<=v<=1 for v in [a,b,c,d]) and a+c<=1 and b+d<=1 and c*d>0,'高亮框越界')
            op('box',x+w*a,y+h*b,w*c,h*d,color=ACCENTS[k%3],index=k,base=[x,y,w,h])
            captions.append(st['say'])
    if kind=='scale':
        pts=s['points']
        require(2<=len(pts)<=7 and type(s['select']) is int and 0<=s['select']<len(pts),'请给出 2 至 7 个刻度和有效的 select')
        for k,(label,val) in enumerate(pts):
            for j,t in enumerate((label,val)):
                tx(t,56+586*j,218,582,104,62,'serif',[GREEN,BROWN][j],True,'center',point=k)
        for k,key in enumerate(('left','right')):
            tx(s[key],56+586*k,164,582,50,24,'sans',GRAY,True,'center')
        op('rule',640,172,1,146,color=RULE)
        tx(s['legend'],L,335,1168,58,24,'serif',INK,False,'center')
        sw=1168/len(pts)
        rule(L+sw/2,486,1168-sw,'#77827d')
        for k,(label,val) in enumerate(pts):
            cx=L+sw*(k+.5)
            op('node',cx-7,479,14,14,color=GREEN,select=k)
            tx(label,cx-sw/2,415,sw,52,24,'sans',INK,True,'center',select=k)
            tx(val,cx-sw/2,507,sw,54,24,'serif',GREEN,True,'center',select=k)
    if kind=='bars':
        v=s['values']
        require(2<=len(v)<=6 and all(isinstance(n,str) and n.strip() and number(x) and x>=0 for n,x in v),'横条图需要 2 至 6 个非负数据')
        require(all(units(n)*24<=146 for n,x in v),'比较项过长，请使用能区分各组的短名称')
        require(len(set(n for n,x in v))==len(v),'比较项名称重复')
        mx=s['max']
        require(number(mx) and mx>0 and max(x for n,x in v)<=mx,'刻度范围未覆盖数据')
        dig=s.get('digits',1)
        require(type(dig) is int and 0<=dig<=4,'digits 必须是 0 至 4')
        focus=s['highlight']
        require(all(type(k) is int and 0<=k<len(v) for k in focus),'highlight 索引错误')
        require(all(units(f'{x:.{dig}f}')*28<=111 for n,x in v),'数字过宽，请统一换算单位')
        views=[a.get('highlight',focus) for a in s.get('steps',[])]
        require(all(type(k) is int and 0<=k<len(v) for view in views for k in view),'分步高亮索引错误')
        tx(s['measure'],L,151,1168,45,22,'sans',GREEN,True,role='Panel heading')
        op('bars',L,201,1168,333,values=v,measure=s['measure'],max=mx,digits=dig,
            colors=[YELLOW if i in focus else STEEL for i in range(len(v))],highlight=focus,views=views)
        rule(L,552,1168)
        tx(s['context'],L,561,1168,52,22,'sans',GRAY)
        captions=[st['say'] for st in s.get('steps',[])]
    for cap in [last]+captions:
        require(units(string(cap,'say'))*28<=1168 and '\n' not in cap,'底部句子过长，请改成一句短话')
    tx(last,L,642,1168,64,28,'sans',INK,False,'center',role='Conclusion')
    return dict(kind=kind,bg=bg,title=title,ops=ops,captions=captions or [last],source=source,
                notes=list(dict.fromkeys(cues+captions)) or [last],select=s.get('select',0))

def read_board(file):
    data=json.loads(file.read_text(encoding='utf-8'))
    require(isinstance(data['slides'],list) and data['slides'],'slides 列表为空')
    images={}
    slides=[]
    for idx,s in enumerate(data['slides'],1):
        try: slides.append(draw(s,idx,len(data['slides']),file.parent,images,data.get('source')))
        except (KeyError,IndexError,TypeError,ValueError,AttributeError) as e: raise ValueError(f'第 {idx} 页，{e}') from e
    return dict(title=string(data.get('title'),'title'),slides=slides,images=images)

def make_ppt(board,out,work):
    dep=Path(os.getenv('PAPER_STEPS_RUNTIME',HOME/'.cache/codex-runtimes/codex-primary-runtime/dependencies'))
    node=str(dep/'node/bin/node')
    py=str(dep/'python/bin/python3')
    modules=str(dep/'node/node_modules')
    base=Path(os.getenv('CODEX_HOME') or HOME/'.codex')/'plugins/cache/openai-primary-runtime/presentations'
    candidates=sorted(base.glob('*/skills/presentations/container_tools'),key=lambda x:x.stat().st_mtime,reverse=True)
    helper=os.getenv('PAPER_STEPS_TOOLS') or (str(candidates[0]) if candidates else '')
    require(Path(node).is_file() and Path(py).is_file() and helper and (Path(helper)/'artifact_tool_utils.mjs').is_file(),
            'PPT 需要 Codex 的 Node、Python 运行时及 Presentations 工具目录，详见 references/authoring.md')
    work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='paper-steps-',dir=work) as tmp:
        tmp=Path(tmp)
        (tmp/'draft').mkdir()
        (tmp/'checked').mkdir()
        (tmp/'draft/board.json').write_text(json.dumps(board,ensure_ascii=False),encoding='utf-8')
        env=dict(os.environ,RUNTIME_NODE_MODULES=modules, RUNTIME_PYTHON=py,
                 RUNTIME_NODE=node, RUNTIME_BIN_DIR=str(dep/'bin/override'))
        p=subprocess.run([node,str(ROOT/'scripts/pptx.mjs'),helper,str(tmp)],env=env)
        require(p.returncode==0,'PPT 构建或检查未通过，请查看上方报错')
        with (tmp/'checked/deck.pptx').open('rb') as a,out.open('xb') as b:
            shutil.copyfileobj(a,b)

def main():
    parser=argparse.ArgumentParser(description='按一个目标文件的扩展名选择输出。')
    parser.add_argument('board',type=Path)
    parser.add_argument('output',type=Path,help='唯一输出，.html 或 .pptx')
    parser.add_argument('--work',type=Path,default=Path('work'))
    args=parser.parse_args()
    out=args.output.resolve()
    ext=out.suffix.lower()
    require(ext in ('.html','.pptx'),'仅指定一个 .html 或 .pptx 文件')
    require(not out.exists(),'目标已存在，请选择新文件名')
    board=read_board(args.board.resolve())
    out.parent.mkdir(parents=True,exist_ok=True)
    if ext=='.html':
        data=json.dumps(board,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
        template=(ROOT/'assets/player.html').read_text(encoding='utf-8')
        with out.open('x',encoding='utf-8') as f:f.write(template.replace('/*BOARD*/',data))
    else:
        make_ppt(board,out,args.work.resolve())
    print(f'{len(board["slides"])} 页  {out}')

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError) as err:sys.exit(str(err))
