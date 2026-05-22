import os
import sys
from PIL import Image

def convert_to_ico(input_path):
    output_path = os.path.join(os.path.dirname(input_path), "logo.ico")
    
    # 1. 打开图片
    img = Image.open(input_path).convert("RGBA")
    
    # 2. 确保图片是正方形（以较长边为准填充透明背景）
    max_dim = max(img.width, img.height)
    square_img = Image.new('RGBA', (max_dim, max_dim), (0, 0, 0, 0))
    x = (max_dim - img.width) // 2
    y = (max_dim - img.height) // 2
    square_img.paste(img, (x, y))

    # 3. 按照 Windows 推荐的多尺寸标准保存
    sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    square_img.save(output_path, format="ICO", sizes=sizes)
    
    print(f"成功将图片转换为: {output_path}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = sys.argv[1]
    else:
        target = "ChatGPT Image May 21, 2026, 03_47_37 PM.png"
    
    if os.path.exists(target):
        convert_to_ico(target)
    else:
        print(f"找不到文件: {target}")
