"""
使用 Pillow 绘制并生成专属超清多尺寸 Windows 应用图标 app.ico
设计语言: 现代 Fluent 科技黑曜石底板 + 沉静蓝紫微光安全盾牌 + 高亮锁芯
"""

import os
from PIL import Image, ImageDraw

def create_shield_icon():
    # 基础大画布 512x512，便于高倍抗锯齿平滑下采样
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. 现代沉浸式外层圆角矩形底板 (深邃科技黑曜石带微妙深蓝微光)
    margin = 32
    rect_box = [margin, margin, size - margin, size - margin]
    radius = 96
    
    # 底板微渐变仿真 (多层绘制增加深度)
    draw.rounded_rectangle(rect_box, radius=radius, fill=(14, 21, 38, 255))
    # 极细外层发光边缘 (1.5px)
    draw.rounded_rectangle(rect_box, radius=radius, outline=(56, 85, 140, 220), width=6)

    # 2. 中心绘制现代立体安全盾牌 (蓝紫渐变微光)
    # 盾牌多边形点位
    # 顶部横向 (160, 140) -> (352, 140)
    # 两侧向下直段 (160, 240) -> (352, 240)
    # 底部汇聚圆弧尖角 (256, 384)
    shield_pts = [
        (160, 150),
        (352, 150),
        (352, 250),
        (256, 375),
        (160, 250)
    ]
    # 盾牌主体填充 (沉静蓝紫微光 #4f46e5)
    draw.polygon(shield_pts, fill=(79, 70, 229, 255))

    # 盾牌右半边加上微妙的暗部阴影，营造立体金属质感
    half_shield_pts = [
        (256, 150),
        (352, 150),
        (352, 250),
        (256, 375)
    ]
    draw.polygon(half_shield_pts, fill=(67, 56, 202, 255))

    # 盾牌外轮廓高光线
    draw.line(shield_pts + [shield_pts[0]], fill=(129, 140, 248, 255), width=8)

    # 3. 盾牌内部中心雕刻高亮锁芯 (环形锁梁 + 梯形锁孔)
    cx, cy = 256, 240
    # 锁孔上方圆形
    draw.ellipse([cx - 24, cy - 30, cx + 24, cy + 18], fill=(255, 255, 255, 255))
    # 锁孔下方梯形
    keyhole_pts = [
        (cx - 14, cy),
        (cx + 14, cy),
        (cx + 20, cy + 45),
        (cx - 20, cy + 45)
    ]
    draw.polygon(keyhole_pts, fill=(255, 255, 255, 255))

    # 4. 导出为 Windows 标准完整尺寸列表: 256, 128, 64, 48, 32, 16
    assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    ico_path = os.path.join(assets_dir, "app.ico")
    png_path = os.path.join(assets_dir, "app.png")

    # 保存超清 PNG 预览
    img.save(png_path, format="PNG")

    # 生成专业 Windows ICO 文件
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    img.save(ico_path, format="ICO", sizes=sizes)
    print(f"[SUCCESS] 图标已成功生成至: {ico_path}")

if __name__ == "__main__":
    create_shield_icon()
