"""Update only art inventories and delivery notes for 201–205."""
from pathlib import Path
from PIL import Image
import json, hashlib, datetime, csv, io, re

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def save(p,x):
    (ROOT/p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def absolute(p):return (ROOT/p).resolve().as_posix()
def controls():
    family={state:'assets/common/'+name+'.png' for state,name in [
        ('primary-normal','button_primary_normal'),('primary-pressed','button_primary_pressed'),
        ('primary-selected','button_primary_selected'),('secondary-normal','button_secondary_normal'),
        ('secondary-pressed','button_secondary_pressed'),('disabled','button_disabled')]}
    labels={'201-online-login':['账号登录','游客体验'],
            '202-match-lobby':['快速匹配','创建房间','准备就绪','开始对局','加入好友房'],
            '203-contract-race-hud':[], '204-mobile-build-confirm':[],
            '205-match-settlement':['再来一局','分享战绩','返回大厅']}
    common={a['file']:a for a in read('docs/asset-common-manifest.json')}
    result={}
    for screen,names in labels.items():
        result[screen]=[{'label':label,'textLayer':'independent Noto Sans SC 650, 26px at 1920px design canvas',
            'states':{k:{'file':v,'sha256':sha(v),'border':common[v]['border'],'pivot':common[v]['pivot']} for k,v in family.items()},
            'redrawn':False} for label in names]
    return result
def main():
    assets=read('docs/asset-online-mobile-manifest.json');screens=read('records/online-mobile/screen-entries.json')
    now=datetime.datetime.now(datetime.timezone.utc).isoformat();reuse=controls()
    checks=[]
    for a in assets:
        im=Image.open(ROOT/a['file']);alpha=im.getchannel('A')
        checks.append({'file':a['file'],'RGBA':im.mode=='RGBA','declaredSizeMatches':im.size==(a['width'],a['height']),
            'realTransparency':alpha.getextrema()==(0,255),'shaMatches':sha(a['file'])==a['sha256'],
            'validBorder':a['border'][0]+a['border'][2]<im.width and a['border'][1]+a['border'][3]<im.height,
            'cornerAlpha':[alpha.getpixel(pt) for pt in [(0,0),(im.width-1,0),(0,im.height-1),(im.width-1,im.height-1)]],
            'independentDynamicText':a['dynamicTextBaked'] is False})
    for s in screens:
        path=s['designPath'];checks.append({'file':path,'size1920x1080':Image.open(ROOT/path).size==(1920,1080),
            'independentLayoutExists':(ROOT/s['layoutPath']).exists()})
        m=read(f"assets/online-mobile/{s['id']}/manifest.json");m['reusedControls']=reuse[s['id']]
        m['dynamicTextPolicy']='玩家名、公司名、邀请码、金额、运量、倒计时、名次和积分变化均为文字层；正式PNG没有这些文字。'
        save(f"assets/online-mobile/{s['id']}/manifest.json",m)
        s['actions']=[x['label'] for x in reuse[s['id']]]
    flags=['RGBA','declaredSizeMatches','realTransparency','shaMatches','validBorder','independentDynamicText','size1920x1080','independentLayoutExists']
    failures=[{'file':c['file'],'field':k} for c in checks for k in flags if k in c and not c[k]]
    if failures:raise ValueError(f'Art resource issues: {failures}')
    save('docs/online-mobile-reuse-manifest.json',reuse)
    save('records/online-mobile/resource-review.json',{'checkedAt':now,'scope':'Only newly delivered art PNG dimensions/alpha/hash and metadata; no game execution or compilation',
        'formalPNGCount':len(assets),'previewCount':len(screens),'issues':failures,'checks':checks,
        'visualReview':'records/online-mobile/visual-review.json','userArtAccepted':False,'unityValidated':False})
    # Idempotent additive current inventories; historical audit snapshots are untouched.
    m=read('docs/ASSET_MASTER_MANIFEST.json');m['resources']=[a for a in m['resources'] if not a['file'].startswith('assets/online-mobile/')]+assets
    m['onlineMobileSupplement']={'manifest':'docs/asset-online-mobile-manifest.json','count':len(assets),'review':'records/online-mobile/resource-review.json'}
    save('docs/ASSET_MASTER_MANIFEST.json',m)
    m=read('docs/UI_MASTER_MANIFEST.json');m['screens']=[s for s in m['screens'] if not s['id'].startswith(('201-','202-','203-','204-','205-'))]+screens
    m['onlineMobileSupplement']={'screens':5,'delivery':'docs/ONLINE_MOBILE_DELIVERY.md','review':'records/online-mobile/resource-review.json'}
    save('docs/UI_MASTER_MANIFEST.json',m)
    # Keep the existing art viewer's embedded inventory in sync; its UI behavior is unchanged.
    p=ROOT/'index.html';html=p.read_text(encoding='utf-8')
    html=re.sub(r'const SCREENS=\[.*?\];const \$=',lambda _: 'const SCREENS='+json.dumps(m['screens'],ensure_ascii=False)+';const $=',html,flags=re.S)
    html=html.replace('149页','154页').replace('149 页','154 页').replace('149屏','154屏').replace('149 屏','154 屏')
    p.write_text(html,encoding='utf-8')
    index=read('docs/ART_RESOURCE_INDEX.json')
    index['assets']=[a for a in index['assets'] if not a['file'].startswith('assets/online-mobile/')]
    for a in assets:
        index['assets'].append({'id':a['id'],'file':a['file'],'sha256':a['sha256'],'canvasPx':[a['width'],a['height']],
            'anchorFromTopLeftPx':[a['width']/2,a['height']/2],'pivotUnity':a['pivot'],'borderLeftBottomRightTop':a['border'],
            'sourceManifest':'docs/asset-online-mobile-manifest.json','additionalManifestReferences':[
                f"assets/online-mobile/{a['screenId']}/manifest.json"], 'sourceRequirementIds':[a['screenId']],
            'category':'ui','state':a.get('state'),'nativeModelGeneration':False,
            'operation':a['operation'],'userArtAccepted':False,'unityValidated':False})
    index['formalPNGCount']=len(index['assets']);index['onlineMobileSupplement']={'formalPNGCount':len(assets),'screens':5,'date':'2026-11-30'}
    refs={a['file']:a for a in index['assetManifests']}
    for path in ['docs/ASSET_MASTER_MANIFEST.json','docs/asset-online-mobile-manifest.json','docs/online-mobile-reuse-manifest.json']+[
        f"assets/online-mobile/{s['id']}/manifest.json" for s in screens]:
        refs[path]={'file':path,'sha256':sha(path)}
    index['assetManifests']=list(refs.values());save('docs/ART_RESOURCE_INDEX.json',index)
    path=ROOT/'docs/UI功能与资源总清单.csv'
    rows=list(csv.reader(io.StringIO(path.read_text(encoding='utf-8-sig'))))
    rows=[row for row in rows if row and not row[0].startswith(('201-','202-','203-','204-','205-'))]
    rows.extend([[s['id'],s['system'],s['title'],'用户新增','用户美术需求',s['designPath'],'|'.join(s['resourceManifests']),0,
                  s['productionStatus'],s['acceptanceStatus'],'not-imported'] for s in screens])
    with path.open('w',encoding='utf-8-sig',newline='') as stream:csv.writer(stream).writerows(rows)
    d=read('DELIVERY.json');d['counts']['screens']=len(m['screens']);d['counts']['formalPNG']=len(index['assets'])
    d['counts']['uiFormalPNG']=657+len(assets)
    d['counts']['uiBuiltinGenerations']=10
    d['counts']['retainedBuiltinMasters']=93
    d['onlineMobileSupplement']={'date':'2026-11-30','screens':[s['id'] for s in screens],'newFormalPNG':len(assets),
        'delivery':'docs/ONLINE_MOBILE_DELIVERY.md','manifest':'docs/asset-online-mobile-manifest.json',
        'references':'docs/ONLINE_MOBILE_REFERENCES.md','review':'records/online-mobile/resource-review.json',
        'scope':'Art only; no protocol, server, Unity C#, game implementation or compile/test work.'}
    save('DELIVERY.json',d)
    # Every delivered image gets its own truthful absolute reference list.
    lines=['# 201–205 逐图参考记录','',
        '本批三张母图调用内置图像工具（两张图标图集、一张方形按钮底板图集）；其余为明确记录的裁切、透明补边、九宫格或字体排版。未使用参考拼图。',
        '正式动态文字未烘焙；预览中的文字来自独立布局。每件派生图列出实际即时位图输入；母图的实际AI输入另列如下。','']
    for master in ['mobile-glyphs','online-glyphs','square-plates']:
        rec=read(f'source-art/online-mobile/{master}.png.generation.json')
        lines += [f'## 母图：{absolute(f"source-art/online-mobile/{master}.png")}', '',
            f'- 调用记录：{absolute(f"source-art/online-mobile/{master}.png.generation.json")}',
            '- 参考拼图：未使用','- 实际输入顺序：']
        for i,p in enumerate(rec['referenced_image_paths'],1):
            rel=Path(p).relative_to(ROOT).as_posix()
            purpose='图标画法与材质' if 'system-icons' in p else '既有方形控件比例与边框' if 'checkbox' in p else 'UI玉绿、暖金、米白与边饰'
            lines.append(f'  {i}. `{p}` — 直接输入；'+purpose+f'；SHA256 `{sha(rel)}`')
        lines.append('')
    records=read('records/online-mobile/per-image-references.json')
    for item in records:
        lines += [f"## 成图：{item['output']}", '',f"- 操作：{item['operation']}",'- 参考拼图：未使用','- 参考图：']
        for a in item['references']:
            lines.append(f"  - `{a['absolutePath']}` — {a['purpose']}；直接位图输入；SHA256 `{a['sha256']}`")
        record=item.get('record') or absolute(item['file']+'.generation.json')
        lines += [f'- 来源母图／派生记录：`{record}`','']
    (ROOT/'docs/ONLINE_MOBILE_REFERENCES.md').write_text('\n'.join(lines),encoding='utf-8')
    notes=['# 201–205 联机与触控美术交付','',
        f'新增 **5 张 1920×1080 整屏预览、{len(assets)} 张正式透明 PNG**。原有149屏和公共控件原件保持原字节；当前UI清单共154屏。',
        '本批只制作美术与切图，未编写游戏协议、服务端或Unity C#，未进行编译或游戏测试。用户审美确认与客户端接入待后续开展。','',
        '[五屏总览](../previews/online-mobile-overview.jpg) · [正式资源清单](asset-online-mobile-manifest.json) · [逐图参考图](ONLINE_MOBILE_REFERENCES.md) · [按钮复用表](online-mobile-reuse-manifest.json)','',
        '| 界面 | 整屏预览 | 正式切图清单 |','|---|---|---|']
    for s in screens:
        notes.append(f"| {s['id']} · {s['title']} | [1920×1080](../{s['designPath']}) | [manifest](../assets/online-mobile/{s['id']}/manifest.json) |")
    notes += ['', '所有正式底板和按钮不含玩家名、邀请码、金额、倒计时、名次、积分等动态文字；按钮文字也独立排版。图章不含数字，名次通过文字层叠加。布局坐标与字体在 `docs/layouts/201…205.json`。',
        '', 'Border一律按 **Left / Bottom / Right / Top**，Pivot按Unity左下原点归一化坐标。固定图标/图标按钮为Simple、Border全0；面板和横条按清单Sliced。合约/赛季进度的Fill使用独立PNG，按填充宽度裁切或适当九宫格显示。',
        '', '## 复用关系','',
        '账号登录、游客体验；快速匹配、创建房间、准备就绪、开始对局、加入好友房；再来一局、分享战绩、返回大厅，全部复用 `assets/common/` 现有主/次按钮正常、按下、选中和禁用族；无重复重绘。具体路径、SHA、Border/Pivot见复用表及各屏manifest。',
        '', '模式卡、席位、排行榜、费用/选区条、进度槽及面板均由原公共手绘位图九宫格适配，来源逐件记录。方形按钮底板参照既有母图和方形控件独立补画，保留紧凑云纹；合成后的图标按钮使用Simple而不拉伸图标。席位状态小图标明确保留原生96px；用户要求的触控按钮、网络图标和荣誉勋章均交付256×256。',
        '', '预览中的公司、邀请码、数值与进度为排版样例。微信图标为与现有画风一致的双气泡入口图形。登录中/重连共用独立提示小底板，状态文字由客户端叠加。',
        '', '## 图审与来源','',
        '[本批资源检查](../records/online-mobile/resource-review.json)核对PNG尺寸、Alpha、哈希与Border；[视觉图审](../records/online-mobile/visual-review.json)记录人工看图依据。三次真实调用的提示词、输入顺序、SHA及回执在 `records/online-mobile/` 和 `source-art/online-mobile/`。工具未披露实际模型/质量，记录为null。',
        '', '历史整包验收报告保留原日期与范围，本批专项记录补充新增五屏，不回填历史调用或声称Unity已通过。']
    (ROOT/'docs/ONLINE_MOBILE_DELIVERY.md').write_text('\n'.join(notes)+'\n',encoding='utf-8')
    p=ROOT/'README.md';text=p.read_text(encoding='utf-8')
    line='- [201–205 联机与触控新增美术](docs/ONLINE_MOBILE_DELIVERY.md)：五张整屏、正式透明切图、Border/Pivot、按钮复用及逐图参考清单。'
    if line not in text:text=text.replace('## 查看交付','## 查看交付\n\n'+line)
    p.write_text(text,encoding='utf-8')
    print(json.dumps({'newPNG':len(assets),'screens':len(m['screens']),'formalTotal':len(index['assets']),'resourceIssues':len(failures)},ensure_ascii=False))
if __name__=='__main__':main()
