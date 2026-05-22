import os
from PIL import Image, ImageDraw, ImageFont

def generate_ico():
    # 创建一个 64x64 的图片，背景为深蓝色
    img = Image.new('RGBA', (64, 64), color=(41, 128, 185, 255))
    draw = ImageDraw.Draw(img)
    
    # 尝试加载默认字体，如果失败则使用内置默认字体
    try:
        font = ImageFont.truetype("arial.ttf", 40)
    except IOError:
        font = ImageFont.load_default()

    # 在图片上绘制白色的字母 "Q" (代表 QuickReverse)
    text = "QR"
    
    # 获取文字边界以居中
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    
    x = (64 - text_w) / 2
    y = (64 - text_h) / 2 - 5 # 稍微向上偏移一点以视觉居中

    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)
    
    # 保存为 ICO 格式
    ico_path = os.path.join(os.path.dirname(__file__), "logo.ico")
    img.save(ico_path, format="ICO", sizes=[(64, 64)])
    print(f"成功生成图标: {ico_path}")

if __name__ == "__main__":
    generate_ico()
