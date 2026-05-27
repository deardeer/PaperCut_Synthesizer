
import os
import subprocess
import svgwrite

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def svg_to_png(svg_path: str, png_path: str, output_size: tuple[int, int] = (512, 512)):
    """用 Chrome 无头模式渲染 SVG → PNG，完整支持 SVG filter 阴影效果。
    cairosvg 不支持 feGaussianBlur 等 filter 原语，改用浏览器引擎渲染。

    Args:
        svg_path:    输入 SVG 路径
        png_path:    输出 PNG 路径
        output_size: 最终 PNG 像素尺寸，默认 (512, 512)
    """
    import re
    from PIL import Image

    # 读取 SVG 原始尺寸
    with open(svg_path, "r") as f:
        content = f.read()
    w = h = 600
    m = re.search(r'width="(\d+)', content)
    if m: w = int(m.group(1))
    m = re.search(r'height="(\d+)', content)
    if m: h = int(m.group(1))

    # 以 2× 分辨率渲染，保证缩小到 output_size 时有足够细节
    render_w, render_h = w * 2, h * 2
    abs_svg = os.path.abspath(svg_path)
    tmp_path = png_path + ".tmp.png"

    subprocess.run([
        CHROME,
        "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={render_w},{render_h}",
        f"--screenshot={os.path.abspath(tmp_path)}",
        f"file://{abs_svg}",
    ], check=True, capture_output=True)

    # Pillow 高质量缩放到目标尺寸
    img = Image.open(tmp_path)
    img = img.resize(output_size, Image.LANCZOS)
    img.save(png_path)
    os.remove(tmp_path)


def create_papercut_svg(filename="papercut_output.svg"):
    # 1. 创建 SVG 画布 (宽 600, 高 600)
    dwg = svgwrite.Drawing(filename, size=("600px", "600px"))

    # 2. 定义 SVG 阴影滤镜 (这是形成纸雕效果的灵魂)
    # 我们创建一个名为 'drop-shadow' 的滤镜
    defs = dwg.defs
    shadow_filter = defs.add(dwg.filter(id="drop-shadow", x="-20%", y="-20%", width="140%", height="140%"))
    
    # 模糊处理 (模拟阴影羽化)
    shadow_filter.feGaussianBlur(in_="SourceAlpha", stdDeviation=7, result="blur")
    # 阴影偏移 (dx, dy 表示光线方向，这里向右下角偏移)
    shadow_filter.feOffset(in_="blur", dx=5, dy=8, result="offset-blur")
    # 阴影颜色与透明度 (模拟真实阴影，使用黑色带透明度)
    shadow_filter.feColorMatrix(
        in_="offset-blur",
        type="matrix",
        values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0.4 0",
        result="color-blur"
    )
    # 将阴影与原图层复合
    shadow_filter.feMerge(["color-blur", "SourceGraphic"])

    # 3. 准备复用滤镜的属性字典
    shadow_style = {"filter": "url(#drop-shadow)"}

    # ==================== 开始堆叠图层 ====================

    # 图层 1：底层的绿色不规则多边形
    # 可以通过修改坐标使其具有手风琴或者手剪的不规则感
    green_bg = dwg.polygon(
        points=[(120, 280), (210, 150), (450, 190), (430, 420), (190, 420)],
        fill="#5EA26E",
        **shadow_style
    )
    dwg.add(green_bg)

    # 图层 2：中间的橙色太阳 (圆形)
    sun = dwg.circle(
        center=(320, 240),
        r=70,
        fill="#F6A348",
        **shadow_style
    )
    dwg.add(sun)

    # 图层 3：顶层的粉色不规则植物
    # 使用 SVG Path (贝塞尔曲线) 来画出圆润、手剪感的平滑不规则形状
    # M=起点, C=三次贝塞尔曲线
    plant_path = (
        "M 210,400 "
        "C 210,350 200,250 180,220 "
        "C 160,200 150,150 170,140 "
        "C 190,130 200,160 210,180 "
        "C 210,120 190,90 210,90 "
        "C 230,90 230,120 230,170 "
        "C 240,140 270,140 280,150 "
        "C 290,160 280,180 250,190 "
        "C 270,190 310,190 320,210 "
        "C 330,230 290,240 240,240 "
        "C 230,280 230,350 230,400 "
        "Z"  # 闭合路径
    )
    plant = dwg.path(
        d=plant_path,
        fill="#EE7279",
        **shadow_style
    )
    dwg.add(plant)

    # 图层 4：与 plant 相同轮廓，scale=0.7，围绕 plant 中心对齐，黄色
    # plant 路径端点包围盒：x∈[170,320] y∈[90,400]，中心 (245, 245)
    # 围绕中心 (cx,cy) 缩放 S 的 SVG transform：
    #   translate(cx*(1-S), cy*(1-S)) scale(S)
    cx, cy, S = 245, 245, 0.7
    plant_inner = dwg.path(
        d=plant_path,
        fill="#F6E048",
        transform=f"translate({cx*(1-S):.1f},{cy*(1-S):.1f}) scale({S})",
        **shadow_style
    )
    dwg.add(plant_inner)

    # 4. 保存 SVG
    dwg.save()
    print(f"成功生成纸雕效果 SVG: {filename}")

    # 5. 同步导出 PNG（Chrome 无头渲染，保留 SVG filter 阴影）
    png_filename = os.path.splitext(filename)[0] + ".png"
    svg_to_png(filename, png_filename, output_size=(512, 512))
    print(f"成功导出 PNG: {png_filename}")

if __name__ == "__main__":
    create_papercut_svg()