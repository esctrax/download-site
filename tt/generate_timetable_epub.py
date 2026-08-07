import pandas as pd
import sys
import csv
import zipfile
import datetime
import os
from PIL import Image, ImageDraw, ImageFont

def generate_cover_image(df, output_path):
    width, height = 1200, 1800
    img = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    try:
        # 小さな端末でも見やすいようにフォントサイズを大幅に大きく、太くする
        font_title = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", 70)
        font_header = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", 30)
        font_text = ImageFont.truetype("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", 36)
    except IOError:
        font_title = ImageFont.load_default()
        font_header = ImageFont.load_default()
        font_text = ImageFont.load_default()

    draw.text((width/2, 150), "Live Set Timetable", font=font_title, fill=(0, 0, 0), anchor="mm")
    
    row_height = 100
    # フォント拡大に合わせてカラム幅も拡大 (全体で1120px)
    col_widths = [90, 310, 110, 160, 190, 260] 
    start_x = (width - sum(col_widths)) / 2
    
    # 行数から表全体の高さを計算して、画面の中央付近に配置する
    total_rows = len(df) + 1 # ヘッダー含む
    total_table_height = total_rows * row_height
    start_y = 300 # 少し上寄りに配置
    
    headers = list(df.columns)
    curr_x = start_x
    for i, header in enumerate(headers):
        w = col_widths[i] if i < len(col_widths) else 150
        draw.rectangle([curr_x, start_y, curr_x + w, start_y + row_height], outline=(200, 200, 200), fill=(240, 240, 240))
        draw.text((curr_x + w/2, start_y + row_height/2), str(header), font=font_header, fill=(0, 0, 0), anchor="mm")
        curr_x += w
        
    start_y += row_height
    for index, row in df.iterrows():
        curr_x = start_x
        for i, val in enumerate(row):
            w = col_widths[i] if i < len(col_widths) else 150
            draw.rectangle([curr_x, start_y, curr_x + w, start_y + row_height], outline=(200, 200, 200))
            draw.text((curr_x + w/2, start_y + row_height/2), str(val), font=font_text, fill=(0, 0, 0), anchor="mm")
            curr_x += w
        start_y += row_height
        
    img.save(output_path, "JPEG")

def create_epub(csv_file, output_file="timetable_v3.epub"):
    try:
        skip_rows = 0
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                if row and row[0] == '曲順':
                    skip_rows = i
                    break
                    
        df = pd.read_csv(csv_file, skiprows=skip_rows)
        df = df.fillna("")
        
        html_table = df.to_html(index=False, classes='timetable', border=0)
        
        html_content = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>Live Set Timetable</title>
    <style>
        body {{ font-family: sans-serif; text-align: center; margin: 0; padding: 20px; background-color: white; }}
        h1 {{ font-size: 24px; padding-top: 20px; }}
        table.timetable {{ width: 100%; border-collapse: collapse; margin: 20px auto; }}
        table.timetable th, table.timetable td {{ border: 1px solid #ccc; padding: 8px; text-align: center; }}
        table.timetable th {{ background-color: #f0f0f0; }}
    </style>
</head>
<body>
    <h1>Live Set Timetable</h1>
    {html_table}
</body>
</html>'''

        print("表紙の画像を生成しています...")
        img_filename = 'cover.jpg'
        generate_cover_image(df, img_filename)

        container_xml = '''<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
    <rootfiles>
        <rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/>
    </rootfiles>
</container>'''

        current_time = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        opf_content = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">
    <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:title>Live Set Timetable</dc:title>
        <dc:language>ja</dc:language>
        <dc:identifier id="pub-id">timetable-{current_time}</dc:identifier>
        <meta property="dcterms:modified">{current_time}</meta>
        <meta name="cover" content="cover-image"/>
    </metadata>
    <manifest>
        <item id="cover-image" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>
        <item id="content" href="content.xhtml" media-type="application/xhtml+xml"/>
        <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    </manifest>
    <spine>
        <itemref idref="content"/>
    </spine>
</package>'''

        nav_content = '''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head>
    <title>Navigation</title>
</head>
<body>
    <nav epub:type="toc" id="toc">
        <h1>Table of Contents</h1>
        <ol>
            <li><a href="content.xhtml">Timetable</a></li>
        </ol>
    </nav>
</body>
</html>'''

        if not os.path.exists(img_filename):
            print("エラー: 表紙画像 (cover.jpg) の生成に失敗しました。")
            return
            
        with zipfile.ZipFile(output_file, 'w') as zf:
            zf.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
            zf.writestr('META-INF/container.xml', container_xml, compress_type=zipfile.ZIP_DEFLATED)
            zf.writestr('OEBPS/package.opf', opf_content, compress_type=zipfile.ZIP_DEFLATED)
            zf.writestr('OEBPS/nav.xhtml', nav_content, compress_type=zipfile.ZIP_DEFLATED)
            zf.writestr('OEBPS/content.xhtml', html_content, compress_type=zipfile.ZIP_DEFLATED)
            zf.write(img_filename, 'OEBPS/cover.jpg', compress_type=zipfile.ZIP_DEFLATED)
            os.remove(img_filename)

        print(f"✅ {output_file} を作成しました。（表紙画像つき）")

    except Exception as e:
        print(f"エラーが発生しました: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python generate_timetable_epub.py <timetable.csv>")
        sys.exit(1)
    
    csv_path = sys.argv[1]
    create_epub(csv_path)
