"""Art-only raster slicing/composition for the 201–205 supplement.

Uses existing painted PNGs and newly generated glyph crops. No game logic,
network protocol, Unity source, or compilation is part of this exporter.
"""
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
import json, hashlib, csv, io, datetime
import render_screens as r

ROOT = Path(__file__).resolve().parents[1]
BASE = 'assets/online-mobile'
REC = 'records/online-mobile'
IDS = ['201-online-login', '202-match-lobby', '203-contract-race-hud',
       '204-mobile-build-confirm', '205-match-settlement']
TITLE = ['联机登录', '联机大厅', '限时竞运合约', '触控建造确认', '联机竞运结算']
OUT = []
DERIVATIONS = []
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def read(p): return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def save(p, v):
    q=ROOT/p; q.parent.mkdir(parents=True,exist_ok=True)
    q.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def absname(p): return (ROOT/p).resolve().as_posix()
def ref(p, purpose='实际位图输入；裁切/九宫格/等比合成'):
    return {'absolutePath':absname(p),'sha256':sha(p),'purpose':purpose,'inputType':'direct-raster-input'}
def register(p, border, sources, operation, **extra):
    im=Image.open(ROOT/p).convert('RGBA')
    e={'id':'om_'+Path(p).parent.name.split('-')[0]+'_'+Path(p).stem.replace('-','_'),
       'file':p,'width':im.width,'height':im.height,'border':border,'pivot':[.5,.5],
       'sha256':sha(p),'alphaMin':im.getchannel('A').getextrema()[0],
       'alphaMax':im.getchannel('A').getextrema()[1], 'spriteType':'Sliced' if any(border) else 'Simple',
       'textureType':'Sprite (2D and UI)','spriteMode':'Single','pixelsPerUnit':100,
       'mipMaps':False,'filterMode':'Bilinear','alphaIsTransparency':True,
       'dynamicTextBaked':False,'operation':operation,'references':[ref(x) for x in sources],
       'referenceCollage':None,'source':sources[0],
       'sourceSha256':sha(sources[0]),'userArtAccepted':False,'unityValidated':False,**extra}
    OUT.append(e); r.CM[p] = e
    save(p+'.derivation.json',e)
    DERIVATIONS.append({'output':absname(p),'operation':operation,'references':e['references'],
                        'referenceCollage':None,'record':absname(p+'.derivation.json')})
    return p
def export(screen,name,im,border,sources,operation='既有手绘位图九宫格重排；保留原始Alpha；无新增AI调用',**extra):
    p=f'{BASE}/{screen}/{name}.png'; (ROOT/p).parent.mkdir(parents=True,exist_ok=True)
    im.save(ROOT/p)
    return register(p,border,sources,operation,screenId=screen,**extra)
def plate(screen,name,common,w,h,border):
    original=r.CM[common]['border'];l,b,rr,t=original
    scale=min(1,w/max(1,l+rr+2),h/r.CM[common]['height'])
    actual=[max(1,int(v*scale)) if v else 0 for v in original]
    return export(screen,name,r.nine(common,w,h),actual,[r.CM[common]['file']],
                  reuses=common,sourceBorder=original,sourceCornerScale=scale)
def glyph(screen,name): return f'{BASE}/{screen}/{name}.png'
def srcpic(p): return Image.open(ROOT/p).convert('RGBA')
def contain_on(base,p,rect):
    x,y,w,h=rect; pic=srcpic(p); pic.thumbnail((w,h),Image.Resampling.LANCZOS)
    base.alpha_composite(pic,(x+(w-pic.width)//2,y+(h-pic.height)//2))
def compose_button(screen,name,icon,state,size=(256,256)):
    common=glyph('204-mobile-build-confirm','plate-square-'+state)
    im=srcpic(common).resize(size,Image.Resampling.LANCZOS)
    # Glyph stays readable on disabled plate; distinction also comes from plate color.
    contain_on(im,icon,(58,58,size[0]-116,size[1]-116))
    return export(screen,f'button-{name}-{state}',im,[0,0,0,0],
                  [common,icon],stateFamily=name,state=state,
                  borderNote='Icon baked as fixed glyph; display square as Simple. Backplate source has its own sliced metadata.',
                  spriteType='Simple')
def assets():
    # Register cut glyphs created by the two real built-in generation calls.
    for rec in ['mobile-glyphs-crops.json','online-glyphs-crops.json','square-plates-crops.json']:
        data=read(f'{REC}/{rec}')
        for item in data['crops']:
            p=item['file']; register(p,[0,0,0,0],[item['source']],
                item['operation'],sourceCropRecord=f'{REC}/{rec}',cropXYXY=item.get('cropXYXY'),
                sourceGenerationRecord=item.get('sourceGenerationRecord'),screenId=Path(p).parent.name)
    a,b,c,d,e=IDS
    plate(a,'login-card','panel_main',760,650,[112,116,112,90])
    plate(a,'region-strip','reference-input',620,80,[12,12,12,12])
    plate(a,'connection-toast','reference-row',560,88,[21,21,21,21])
    for state,common in [('normal','button_primary_normal'),('pressed','button_primary_pressed'),('disabled','button_disabled')]:
        im=r.nine(common,620,128); icon=glyph(a,'icon-wechat'); contain_on(im,icon,(88,30,68,68))
        export(a,'button-wechat-'+state,im,[176,34,84,34],[r.CM[common]['file'],icon],
            stateFamily='wechat-login',state=state,stretchAxis='horizontal-only',fixedHeight=128,
            borderNote='Left176 protects the WeChat glyph from horizontal stretch; keep native128px height or scale uniformly.')
    # Exact copies preserve existing state symbol artwork, and explicitly record native dimensions.
    for state,path in [('smooth',glyph(c,'network-excellent')),('busy',glyph(c,'network-medium')),
                       ('maintenance','assets/icons/settings.png')]:
        im=Image.new('RGBA',(128,128)); contain_on(im,path,(12,12,104,104))
        export(a,'region-'+state,im,[0,0,0,0],[path],'等比缩小、透明补边；不新增绘画',state=state)
    compose_button(a,'notice','assets/icons/news.png','normal',(256,256))
    compose_button(a,'notice','assets/icons/news.png','pressed',(256,256))
    plate(b,'mode-unselected','reference-row',460,170,[21,21,21,21])
    plate(b,'mode-selected','reference-row-selected',460,170,[21,21,21,21])
    plate(b,'invite-code-input','reference-input',660,94,[12,12,12,12])
    plate(b,'invite-code-display','reference-row',660,94,[21,21,21,21])
    plate(b,'seat-empty','reference-row',238,170,[21,21,21,21])
    plate(b,'seat-occupied','reference-row',238,170,[21,21,21,21])
    plate(b,'seat-ready','reference-row-selected',238,170,[21,21,21,21])
    for name,path in [('seat-empty','assets/common/micro-ui/SPR_JOIN.png'),
                      ('seat-occupied','assets/common/micro-ui/SPR_CHAT.png'),
                      ('seat-ready','assets/common/micro-ui/SPR_PLAYER_SELF.png')]:
        export(b,'icon-'+name,srcpic(path),[0,0,0,0],[path],'逐字节画面复用；PNG重编码，原生96px不升采样')
    compose_button(b,'copy',glyph(b,'icon-copy'),'normal',(256,256))
    compose_button(b,'copy',glyph(b,'icon-copy'),'pressed',(256,256))
    plate(c,'contract-banner','reference-row',1280,148,[21,21,21,21])
    plate(c,'cargo-slot','reference-input',100,100,[12,12,12,12])
    plate(c,'progress-slot','reference-slider-track',520,28,[11,0,11,0])
    plate(c,'progress-fill','reference-slider-fill',520,28,[11,0,11,0])
    plate(c,'mini-ranking-row','reference-row',570,64,[21,21,21,21])
    plate(c,'network-health-plate','reference-row',265,130,[21,21,21,21])
    for name,path in [('expand','assets/common/micro-ui/SPR_ARROW_DOWN.png'),('collapse','assets/common/micro-ui/SPR_ARROW_UP.png')]:
        export(c,'arrow-'+name,srcpic(path),[0,0,0,0],[path],'原尺寸透明位图复用')
    plate(d,'build-floating-bar','reference-row',1280,256,[21,21,21,21])
    plate(d,'estimated-cost-label','reference-input',500,80,[12,12,12,12])
    for name in ['confirm','cancel','rotate','demolish','camera-reset']:
        for state in ['normal','pressed','disabled']+(['selected'] if name=='demolish' else []):
            compose_button(d,name,glyph(d,'icon-'+name),state)
    plate(e,'winner-banner','button_primary_normal',1000,152,[84,34,84,34])
    plate(e,'settlement-panel','panel_main',1720,880,[112,116,112,90])
    plate(e,'ranking-row-champion','reference-row-selected',1470,112,[21,21,21,21])
    plate(e,'ranking-row-normal','reference-row',1470,102,[21,21,21,21])
    plate(e,'season-progress-slot','reference-slider-track',560,30,[11,0,11,0])
    plate(e,'season-progress-fill','reference-slider-fill',560,30,[11,0,11,0])
    # Text and portraits are independent layers; all frames remain blank.
    save('docs/asset-online-mobile-manifest.json',OUT)
    for s in IDS: save(f'{BASE}/{s}/manifest.json',{'screenId':s,'borderOrder':'Left, Bottom, Right, Top','pivotCoordinateSystem':'Unity bottom-left normalized','assets':[x for x in OUT if x['screenId']==s]})

def reset(s):
    r.regions=[];r.placements=[];r.CURRENT=s
def txt(im,text,x,y,sz=26,color=r.TEXT,**kw):r.txt(im,text,x,y,sz,color,**kw)
def pic(im,p,x,y,w=None,h=None):
    if p.startswith(BASE): r.paste(im,r.nine(p,w,h) if w and h and any(r.CM[p]['border']) and r.CM[p]['spriteType']=='Sliced' else p,x,y,w if not(any(r.CM[p]['border']) and r.CM[p]['spriteType']=='Sliced') else None,h if not(any(r.CM[p]['border']) and r.CM[p]['spriteType']=='Sliced') else None)
    else:r.contain(im,p,x,y,w,h)
def p(im,s,name,x,y,w=None,h=None):pic(im,glyph(s,name),x,y,w,h)
def textbutton(im,label,x,y,w=300,h=84,primary=False): r.btn(im,label,x,y,w,h,'primary' if primary else 'secondary',26)
def footer(im,s):
    txt(im,'云途万里 · 静态排版示例',100,1025,18,r.IVORY)
    txt(im,s+' · 1920 × 1080',1820,1025,18,r.IVORY,align='right')
def heading(im,title):
    r.paste(im,r.nine('title_plate',620,152),650,25)
    txt(im,title,960,64,46,r.IVORY,title=True,align='center')
def screen201():
    s=IDS[0];im=r.bg(menu=True,dim=48)
    r.contain(im,'branding/yuntu-wanli/logo-main-1024w.png',590,5,740,310)
    p(im,s,'login-card',580,325)
    txt(im,'同赴万里',960,370,44,r.JADE,title=True,align='center')
    txt(im,'连接山海，与好友共营云途',960,432,24,r.MUTED,align='center')
    p(im,s,'region-strip',650,490)
    p(im,s,'region-smooth',675,509,44,44)
    txt(im,'当前选区',735,509,22,r.MUTED)
    txt(im,'云海一区',896,507,26,r.JADE,bold=True)
    txt(im,'流畅',1115,512,22,r.GREEN)
    r.contain(im,'assets/common/reference-dropdown.png',1205,519,32,28)
    p(im,s,'button-wechat-normal',650,590)
    txt(im,'微信一键登录',1005,631,32,r.IVORY,bold=True,align='center')
    textbutton(im,'账号登录',662,744,276,82)
    textbutton(im,'游客体验',980,744,276,82)
    txt(im,'通山海，达万里',960,850,30,r.JADE,title=True,align='center')
    p(im,s,'button-notice-normal',1650,110,116,116)
    txt(im,'公告',1708,237,24,r.IVORY,bold=True,align='center')
    footer(im,s);return im
def screen202():
    s=IDS[1];im=r.bg(menu=True,dim=65);r.panel(im,80,150,1760,875);heading(im,'联机大厅')
    txt(im,'同路共营',160,215,30,r.JADE,title=True)
    txt(im,'云海一区 · 好友房',1728,217,24,r.MUTED,align='right')
    for k,(name,sub,icon) in enumerate([('限时竞运赛','争运官府大单 · 限时见分晓','timetable'),('经典长局','从容铺路建站 · 共营万里','rail')]):
        y=292+k*194;p(im,s,'mode-selected' if k==0 else 'mode-unselected',160,y)
        r.icon(im,icon,180,y+28,95)
        txt(im,name,295,y+30,32,r.IVORY if k==0 else r.JADE,title=True)
        txt(im,sub,192,y+116,23,r.IVORY if k==0 else r.MUTED)
    txt(im,'好友席位',700,245,28,r.JADE,title=True)
    txt(im,'4 / 8 人',1705,246,23,r.MUTED,align='right')
    for i in range(8):
        x=700+(i%4)*252;y=292+(i//4)*194;occupied=i<4
        p(im,s,'seat-ready' if i in (0,2) else 'seat-occupied' if occupied else 'seat-empty',x,y)
        if occupied:
            r.contain(im,f'assets/portraits/manager-{i+1:02}.png',x+20,y+17,80,80)
            txt(im,['云途掌柜','青岚行者','松风先生','听雨掌柜'][i],x+106,y+34,23,r.IVORY if i in(0,2) else r.JADE)
            if i==0:p(im,s,'icon-host',x+181,y+80,38,38)
            p(im,s,'icon-seat-ready' if i in(0,2) else 'icon-seat-occupied',x+35,y+110,36,36)
            txt(im,'已准备' if i in(0,2) else '已入座',x+90,y+117,20,r.IVORY if i in(0,2) else r.MUTED)
        else:
            p(im,s,'icon-seat-empty',x+90,y+20,58,58)
            txt(im,'待君入座',x+119,y+111,23,r.MUTED,align='center')
    txt(im,'房间邀请码',166,724,27,r.JADE,bold=True)
    p(im,s,'invite-code-display',355,700)
    txt(im,'6  8  2  4  1  9',685,723,34,r.JADE,bold=True,align='center')
    p(im,s,'button-copy-normal',1040,696,102,102)
    txt(im,'复制邀请码',1152,734,23,r.JADE)
    textbutton(im,'加入好友房',1440,708,310,80)
    for i,label in enumerate(['快速匹配','创建房间','准备就绪','开始对局']):
        textbutton(im,label,180+i*400,849,350,86,i in(0,3))
    footer(im,s);return im
def contract_overlay(im):
    s=IDS[2];p(im,s,'contract-banner',255,55)
    p(im,s,'cargo-slot',279,78);r.contain(im,'assets/cargo/wood.png',287,84,84,84)
    txt(im,'官府大单',400,72,28,r.JADE,title=True)
    txt(im,'运送木材至云海城',400,116,24,r.TEXT)
    p(im,s,'progress-slot',730,116)
    p(im,s,'progress-fill',730,116,344,28)
    txt(im,'680 / 1,000 吨',990,75,24,r.JADE,bold=True,align='center')
    txt(im,'剩余 08:42',1350,105,27,r.JADE,bold=True,align='center')
    p(im,s,'arrow-collapse',1458,105,44,44)
    p(im,s,'network-health-plate',1555,64)
    p(im,s,'network-excellent',1570,83,85,85);txt(im,'42 ms',1680,113,25,r.JADE,bold=True)
def screen203():
    s=IDS[2];im=r.bg(dim=0);contract_overlay(im)
    for i in range(3):
        y=229+i*80;p(im,s,'mini-ranking-row',1230,y)
        p(im,s,'rank-'+str(i+1),1241,y+5,52,52)
        txt(im,['云途运输','青岚商行','松风联运'][i],1310,y+16,23,r.JADE)
        txt(im,['680 吨','520 吨','410 吨'][i],1762,y+16,23,r.JADE,bold=True,align='right')
    # Readable small-size swatches for all requested network states, with separate labels.
    r.row(im,105,775,620,175)
    for i,(n,t) in enumerate([('excellent','信号优'),('medium','信号中'),('high-latency','延迟高'),('reconnecting','重连中')]):
        p(im,s,'network-'+n,126+i*150,790,80,80)
        txt(im,t,166+i*150,882,21,r.JADE,align='center')
    footer(im,s);return im
def screen204():
    s=IDS[3];im=r.bg(dim=0)
    # Existing painted interaction marker remains an independent overlay.
    r.contain(im,'assets/common/pointers/components/diamond-frame.png',780,410,360,190)
    r.contain(im,'assets/common/pointers/components/map-pin.png',890,325,140,150)
    p(im,s,'estimated-cost-label',710,625)
    txt(im,'预计费用',746,645,24,r.MUTED)
    txt(im,'£12,480',1158,643,28,r.JADE,bold=True,align='right')
    p(im,s,'build-floating-bar',320,727)
    labels=['确认建造','取消','旋转方向','拆除模式','镜头复位']
    for i,name in enumerate(['confirm','cancel','rotate','demolish','camera-reset']):
        x=381+i*240;p(im,s,'button-'+name+'-normal',x,738,190,190)
        txt(im,labels[i],x+95,927,24,r.JADE,bold=True,align='center')
    r.row(im,104,96,490,95);txt(im,'点选落点，确认后建造',349,125,29,r.JADE,title=True,align='center')
    footer(im,s);return im
def screen205():
    s=IDS[4];im=r.bg(menu=True,dim=76)
    p(im,s,'settlement-panel',100,150)
    p(im,s,'winner-banner',460,24)
    txt(im,'万里竞运，荣登榜首',960,68,47,r.IVORY,title=True,align='center')
    txt(im,'云途运输',270,205,34,r.JADE,title=True)
    txt(im,'限时竞运赛 · 云海一区',1710,215,24,r.MUTED,align='right')
    for j,(n,t) in enumerate([('transport','运量第一'),('revenue','收益第一'),('contract','合约赢家')]):
        x=705+j*220;p(im,s,'honor-'+n,x,195,100,100)
        txt(im,t,x+50,295,22,r.JADE,align='center')
    for text,x in [('名次',235),('经理 / 公司',420),('公司市值',945),('累计运量',1230),('积分变动',1535)]:
        txt(im,text,x,358,23,r.MUTED,bold=True)
    for i in range(4):
        y=404+i*107;p(im,s,'ranking-row-champion' if i==0 else 'ranking-row-normal',225,y,1470,102)
        color=r.IVORY if i==0 else r.JADE
        if i<3:p(im,IDS[2],'rank-'+str(i+1),240,y+19,64,64)
        else:txt(im,'4',272,y+28,30,color,bold=True,align='center')
        r.contain(im,f'assets/portraits/manager-{i+1:02}.png',342,y+9,84,84)
        txt(im,['云途运输','青岚商行','松风联运','听雨货栈'][i],460,y+28,27,color,bold=True)
        txt(im,['£2,845,600','£2,104,200','£1,982,400','£1,640,800'][i],1140,y+31,26,color,align='right')
        txt(im,['12,480 吨','10,760 吨','9,620 吨','8,140 吨'][i],1410,y+31,26,color,align='right')
        txt(im,['+128','+86','+52','+24'][i],1640,y+31,27,color,bold=True,align='right')
    txt(im,'赛季积分',245,866,26,r.JADE,title=True)
    p(im,s,'season-progress-slot',417,870)
    p(im,s,'season-progress-fill',417,870,370,30)
    txt(im,'1,280 / 1,600',697,826,21,r.MUTED,align='center')
    for i,label in enumerate(['再来一局','分享战绩','返回大厅']):
        textbutton(im,label,1020+i*230,839,215,79,i==0)
    footer(im,s);return im
def screens():
    manifests=['docs/asset-online-mobile-manifest.json','docs/asset-common-manifest.json',
               'docs/asset-icons-manifest.json','docs/asset-cargo-manifest.json','docs/asset-portraits-manifest.json',
               'docs/asset-fonts-manifest.json','docs/asset-branding-manifest.json']
    entries=[]
    for s,title,fn in zip(IDS,TITLE,[screen201,screen202,screen203,screen204,screen205]):
        reset(s);im=fn();p=f'designs/{s}.png';im.convert('RGB').save(ROOT/p,optimize=True)
        layout={'screenId':s,'referenceResolution':[1920,1080],'textRegions':r.regions,
            'spritePlacements':r.placements,'notes':['所有数值、名称、房间码、倒计时、名次和按钮文字均为独立文字层；仅整屏预览显示样例。',
            'Border顺序 Left, Bottom, Right, Top；Pivot为Unity归一化坐标；未进行Unity接入。',
            '移动横屏建议安全区 [96,54,1728,972]；图标按钮视觉1920设计像素，实际触控尺寸随设备接入验证。']}
        save(f'docs/layouts/{s}.json',layout)
        used=list(dict.fromkeys([('assets/transport-valley.png' if s in (IDS[0],IDS[1],IDS[4]) else 'assets/world-viewport.png')]+[
            r.CM[z['asset']]['file'] if z['asset'] in r.CM else z['asset'] for z in r.placements]))
        used=[str(Path(x).relative_to(ROOT)) if Path(x).is_absolute() else x for x in used]
        used=[x.replace('\\','/') for x in used if (ROOT/x).is_file()]
        # Placement records for raw source contain() calls are retained as source paths.
        record={'file':p,'sha256':sha(p),'operation':'既有及新绘手绘位图九宫格/等比合成；项目字体独立排版；非整屏新AI生成',
            'references':[ref(x,'实际直接合成输入；风格沿用原手绘位图') for x in used],
            'referenceCollage':None,'layout':f'docs/layouts/{s}.json','actualModel':None,'actualQuality':None}
        save(p+'.generation.json',record)
        DERIVATIONS.append({'output':absname(p),**record})
        thumb=im.convert('RGB');thumb.thumbnail((480,270));thumb.save(ROOT/f'previews/thumbs/{s}.webp',quality=88)
        DERIVATIONS.append({'output':absname(f'previews/thumbs/{s}.webp'),'file':f'previews/thumbs/{s}.webp',
            'operation':'整屏预览等比缩小为480×270 WebP缩略图','references':[ref(p,'直接输入；整屏预览源图')],
            'record':absname(p+'.generation.json'),'referenceCollage':None})
        entries.append({'id':s,'system':'联机与触控新增','title':title,'subtitle':title,'layout':'online-mobile-supplement',
            'icon':'network','source':[],'tabs':[],'actions':[], 'states':[], 'flowTo':[IDS[1]] if s!=IDS[1] else [IDS[2]],
            'origin':'user-requested-extension','upstreamFeatureIds':[], 'sampleData':True,
            'scopeNote':'用户新增美术范围；仅静态美术，未实现联机或客户端交互。','productionManifest':'docs/UI_MASTER_MANIFEST.json',
            'designPath':p,'thumbnailPath':f'previews/thumbs/{s}.webp','layoutPath':f'docs/layouts/{s}.json',
            'resourceManifests':manifests,'productionStatus':'art-produced','acceptanceStatus':'local-art-reviewed; user-art-review-pending',
            'unityStatus':'not-imported','missingArtItems':[],'pendingIntegrationItems':['客户端接入另行开展']})
    save(f'{REC}/screen-entries.json',entries)
    # Contact sheet is a derivative of the five actual full previews.
    sheet=Image.new('RGB',(1440,810),'#153D35')
    for i,s in enumerate(IDS):
        small=Image.open(ROOT/f'designs/{s}.png');small.thumbnail((480,270))
        sheet.paste(small,((i%3)*480,(i//3)*270))
    sheet.save(ROOT/'previews/online-mobile-overview.jpg',quality=94)
    DERIVATIONS.append({'output':absname('previews/online-mobile-overview.jpg'),
        'operation':'五屏预览等比缩小合成总览；未作为AI参考拼图输入',
        'references':[ref(f'designs/{s}.png','直接输入；五屏审阅总览排版') for s in IDS],
        'record':absname(f'{REC}/per-image-references.json'),'referenceCollage':None})
    for name,record in [('mobile-glyphs-crops-review.jpg','mobile-glyphs-crops.json'),
                        ('online-glyphs-crops-contact.png','online-glyphs-crops.json'),
                        ('square-plates-crops-review.jpg','square-plates-crops.json')]:
        inputs=[x['file'] for x in read(f'{REC}/{record}')['crops']]
        DERIVATIONS.append({'output':absname(f'{REC}/{name}'),
            'operation':'实际切图等比排版于浅色底用于Alpha与轮廓图审；未作为AI参考拼图',
            'references':[ref(x,'直接输入；已导出的正式透明切图') for x in inputs],
            'record':absname(f'{REC}/{record}'),'referenceCollage':None})
    save(f'{REC}/per-image-references.json',DERIVATIONS)
    return entries

def main():
    assets();screens()
    print(json.dumps({'newFormalPNG':len(OUT),'screens':len(IDS),'textIssues':r.issues},ensure_ascii=False))
if __name__=='__main__':main()
