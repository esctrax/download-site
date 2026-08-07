import pandas as pd
import sys
import csv
import zipfile
import datetime

def create_epub(csv_file, output_file="timetable_v2.epub"):
    try:
        # 1. CSVの行を読み込んで、ヘッダー「曲順」がある行を探す
        skip_rows = 0
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                if row and row[0] == '曲順':
                    skip_rows = i
                    break
                    
        # ヘッダー行以降を読み込む
        df = pd.read_csv(csv_file, skiprows=skip_rows)
        df = df.fillna("")
        
        # HTMLの表を生成 (ボーダーなどをリセット)
        html_table = df.to_html(index=False, classes='timetable', border=0)
        
        # 2. 必要なEPUBファイルの構成データを直接作成する（外部ライブラリのバグを回避）
        
        # 本文のXHTML
        html_content = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>Live Set Timetable</title>
    <style>
        body {{ font-family: sans-serif; text-align: center; margin: 0; padding: 20px; }}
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

        # コンテナXML
        container_xml = '''<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
    <rootfiles>
        <rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/>
    </rootfiles>
</container>'''

        # メタデータ (OPF)
        current_time = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        opf_content = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">
    <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:title>Live Set Timetable</dc:title>
        <dc:language>ja</dc:language>
        <dc:identifier id="pub-id">timetable-{current_time}</dc:identifier>
        <meta property="dcterms:modified">{current_time}</meta>
    </metadata>
    <manifest>
        <item id="content" href="content.xhtml" media-type="application/xhtml+xml"/>
        <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    </manifest>
    <spine>
        <itemref idref="content"/>
    </spine>
</package>'''

        # ナビゲーション (EPUB3規格で必須)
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

        # 3. EPUB(ZIP) ファイルの作成
        with zipfile.ZipFile(output_file, 'w') as zf:
            # mimetypeは必ず最初に、かつ無圧縮(STORED)で配置する必要がある
            zf.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
            zf.writestr('META-INF/container.xml', container_xml, compress_type=zipfile.ZIP_DEFLATED)
            zf.writestr('OEBPS/package.opf', opf_content, compress_type=zipfile.ZIP_DEFLATED)
            zf.writestr('OEBPS/nav.xhtml', nav_content, compress_type=zipfile.ZIP_DEFLATED)
            zf.writestr('OEBPS/content.xhtml', html_content, compress_type=zipfile.ZIP_DEFLATED)

        print(f"✅ {output_file} を作成しました。")

    except Exception as e:
        print(f"エラーが発生しました: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方: python generate_timetable_epub.py <timetable.csv>")
        sys.exit(1)
    
    csv_path = sys.argv[1]
    create_epub(csv_path)
