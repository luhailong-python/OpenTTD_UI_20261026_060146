"""Build the short user art-review route from current, existing images only."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import html
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "previews/art-review/index.html"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    acceptance = json.loads((ROOT / "docs/FULL_GAME_ACCEPTANCE_STATUS.json").read_text(encoding="utf-8"))
    counts = acceptance["counts"]
    source_images = []

    def plate(file, title, focus, dark=False):
        path = ROOT / file
        if not path.is_file():
            raise FileNotFoundError(file)
        source_images.append({"file": file, "sha256": sha(path)})
        url = "../../" + file
        return ('<figure class="plate' + (' dark' if dark else '') + '">'
                '<a class="picture" href="' + url + '" target="_blank" rel="noopener">'
                '<img loading="lazy" src="' + url + '" alt="' + html.escape(title) + '"></a>'
                '<figcaption><h3>' + html.escape(title) + '</h3><p>' + html.escape(focus) + '</p>'
                '<a href="' + url + '" target="_blank" rel="noopener">打开原尺寸图 ↗</a></figcaption></figure>')

    overview = plate("previews/full-game-overview.jpg", "整款美术总览", "先看整体风格：名称与 Logo、界面、世界、建筑和车辆是否属于同一款游戏。")
    brand = plate("branding/yuntu-wanli/brand-preview.jpg", "主视觉与品牌", "确认“云途万里”四字、列车与云山意象、深浅底和小图标的辨识度。")
    ui = "".join([
        plate("designs/01-main-menu.png", "启动与主菜单", "确认第一印象、Logo 与背景的关系、按钮层级和文字可读性。"),
        plate("designs/09-main-hud.png", "经营主视窗", "确认游戏视角、交通工具栏、日期资金和操作区的视觉主次。"),
    ])
    world = plate("previews/world/assembled-transport-town.png", "正式透明资源的实际拼装", "检查地块、建筑、列车、道路和船舶的比例、接地与投影。此图为既有资源拼装预览。", True)
    vehicle = plate("previews/vehicles/family-overview.jpg", "车辆绘画家族", "确认铁路、公路、水运、航空的造型一致性。256型号由27绘画家族映射，八向和载货状态见完整图册。")
    states = "".join([
        plate("previews/world/bridge-joins-page1.jpg", "桥梁接缝样例", "看桥面连续性和端坡衔接；完整13型检查页已在世界图册保留。"),
        plate("previews/world/lock-states-contact.jpg", "船闸状态", "看高低水位与开闭状态的区别、门口透明开口和结构稳定性。"),
        plate("previews/world/foundation-terrain-assembly-1.jpg", "坡地与地基", "看地基与坡地接缝、支撑关系和装饰密度。"),
        plate("previews/world/industry-assembly/pumpjack-beam.gif", "产业动画安装样例", "看运动部件与整厂底图是否稳定衔接；完整8组见动画预览。"),
    ])
    page = '''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>云途万里 · 整款美术审阅</title><link rel="icon" href="../../branding/yuntu-wanli/logo-symbol-64.png">
<style>
@font-face{font-family:noto;src:url('../../assets/fonts/NotoSansSC-Variable.ttf')}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f0ebde;color:#253d35;font:16px noto,system-ui;line-height:1.8}a{color:#23634f;text-underline-offset:4px}a:focus-visible{outline:3px solid #b78f49;outline-offset:4px}header{background:#164f45;color:#fff2d1;padding:32px max(20px,5vw)}header a{color:#fff2d1}header img{display:block;width:min(580px,100%);height:auto}h1{font-size:clamp(24px,3vw,36px);margin:8px 0}h2{font-size:26px;margin:0 0 10px}h3{font-size:19px;margin:0 0 7px}p{margin:8px 0 14px}.intro{max-width:1000px}.badges,nav,.links{display:flex;flex-wrap:wrap;gap:10px 20px}.badges span{border:1px solid #c0ab72;padding:4px 13px;border-radius:20px;font-size:13px}nav{margin-top:24px}.stats{font-size:15px;color:#d4dfca}main{max-width:1560px;margin:auto;padding:30px 24px}section{scroll-margin-top:20px;margin:0 0 46px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}.plate{margin:0;border:1px solid #c5b58b;border-radius:12px;background:#fbf7eb;overflow:hidden;min-width:0}.picture{display:flex;background:#e5dfcc;align-items:center;justify-content:center}.plate.dark .picture{background:#234c40}.picture img{display:block;width:100%;height:auto}.grid .picture{height:330px}.grid .picture img{max-height:330px;object-fit:contain}figcaption{padding:18px 20px}figcaption p{font-size:14px;color:#566858}.notice{padding:20px 24px;border-left:4px solid #b78f49;background:#e8e1cd;border-radius:4px}.scope{color:#566858;font-size:14px}footer{background:#164f45;color:#fff2d1;padding:24px max(20px,5vw)}footer a{color:inherit}.links{margin:16px 0}code{overflow-wrap:anywhere}section>p{max-width:1100px}@media(max-width:800px){.grid{grid-template-columns:1fr}.grid .picture{height:auto}.grid .picture img{max-height:none}main{padding:24px 16px}header{padding:24px 20px}.notice{padding:16px}h2{font-size:23px}}
</style></head><body><header>
<img src="../../branding/yuntu-wanli/logo-main.png" alt="云途万里正式Logo" width="1860" height="845">
<h1>整款美术审阅</h1>
<p class="intro">按下面三步确认整体画面。点击任意图片可看原尺寸；需要追查某类资源时，再打开完整图册与逐图记录。</p>
<div class="badges"><span>制作与本地检查通过</span><span data-user-approval="pending">用户审美待确认</span><span>Unity 接入未开展</span></div>
<p class="stats">__COUNTS__ · 550项世界需求覆盖 · 256车辆型号映射</p>
<nav aria-label="审阅步骤"><a href="#overall">1 看主视觉</a><a href="#view">2 看游戏视角</a><a href="#states">3 看关键状态</a><a href="#evidence">参考与验收依据</a></nav>
</header><main>
<section id="overall"><h2>1 · 主视觉与整体风格</h2>__OVERVIEW__<details><summary>展开品牌在深浅背景及小尺寸下的表现</summary>__BRAND__</details></section>
<section id="view"><h2>2 · 现有游戏视角</h2><div class="grid">__UI__</div><div class="links"><a href="../../index.html">完整149界面与227状态</a><a href="../branding/index.html">品牌专页</a></div>__WORLD__<details><summary>展开交通载具家族</summary>__VEHICLE__</details><div class="links"><a href="../world/index.html">完整世界图册</a><a href="../vehicles/index.html">车辆、载货、公共效果与灾难图册</a><a href="../manager-customization/index.html">经理五官与脸码</a></div><p class="scope">这些是美术设计及正式资源的离线拼装，未进行Unity装配、交通仿真或业务运行验收。</p></section>
<section id="states"><h2>3 · 关键拼接、状态与运动</h2><p>重点判断接缝、门口开合、水位变化和运动部件是否自然。更多类型可在专项预览中查看。</p><div class="grid">__STATES__</div><div class="links"><a href="../world/industry-assembly/index.html">完整8组产业动画</a><a href="../world/bridge-railtypes/index.html">桥面轨制</a><a href="../world/shore-geometry/index.html">岸线与有效坡面</a><a href="../pointers/index.html">鼠标与建造选区</a><a href="../airport-ui/index.html">机场选择及九图</a></div></section>
<section id="evidence"><h2>参考与验收依据</h2><div class="notice"><strong>当前交付：整款美术本地检查包，保留用户审美待确认。</strong><p>既有正式资源覆盖完整；是否采用为最终视觉仍由你确认。确认后再统一核对整款正式发布和母库引用。原始生成记录及未披露的实际模型信息保持原貌。</p></div><div class="links"><a href="../../docs/IMAGE_REFERENCE_REVIEW.md">逐图参考：绝对路径、用途及检查结果</a><a href="../../docs/IMAGE_REFERENCE_REVIEW.json">参考核查数据</a><a href="../../docs/FULL_GAME_ACCEPTANCE_STATUS.json">全游戏验收状态</a><a href="../../docs/USER_ART_REVIEW.md">最短审阅路径与回复格式</a><a href="../../records/current-art-review.json">本轮实际检查记录</a></div><p class="scope">本页只展示既有成图，没有新生成或修改正式图片。每张母图的实际图像输入以逐图参考记录为准；当前候选参考库不代表历史已使用。</p></section>
<section><h2>给出审阅意见</h2><p>若三步画面都符合预期，可回复“《云途万里》本轮整款美术审阅通过”。若有返修，写出图片或界面名、位置和需要调整的内容即可。页面不会自动写入通过状态。</p></section>
</main><footer><a href="../../README.md">交付说明</a> · <a href="../../index.html">全部界面</a> · <a href="../../docs/GIT_DELIVERY.md">Git交付记录</a><p>核查基线：__AUDIT_TIME__。当前审阅页使用既有正式图片，生成时间不代表原图重新制作。</p></footer></body></html>'''
    substitutions = {"__COUNTS__": f'{counts["formalPNGs"]:,}正式PNG · {counts["screens"]}界面 · {counts["states"]}状态',
                     "__OVERVIEW__": overview, "__BRAND__": brand, "__UI__": ui,
                     "__WORLD__": world, "__VEHICLE__": vehicle, "__STATES__": states,
                     "__AUDIT_TIME__": html.escape(acceptance["checkedAt"])}
    for key, value in substitutions.items():
        page = page.replace(key, value)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    evidence = {"schema": "cloud-route.art-review-page-inputs.v1", "builtAt": datetime.now(timezone.utc).isoformat(),
                "page": OUT.relative_to(ROOT).as_posix(), "pageSHA256": sha(OUT),
                "acceptanceSnapshot": {"file": "docs/FULL_GAME_ACCEPTANCE_STATUS.json", "sha256": sha(ROOT / "docs/FULL_GAME_ACCEPTANCE_STATUS.json")},
                "sourceImages": source_images, "newFormalImages": 0, "userArtAccepted": False,
                "unityValidated": False, "purpose": "Short user art-review route. Existing images displayed without raster edits or new image generation."}
    (ROOT / "records/art-review-page-inputs.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"page": str(OUT), "existingImages": len(source_images), "newFormalImages": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
