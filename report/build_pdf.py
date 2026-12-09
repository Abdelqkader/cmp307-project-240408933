import markdown, pathlib
md = pathlib.Path("report.md").read_text()
body = markdown.markdown(md, extensions=["tables", "fenced_code"])
css = """body{font-family:'Times New Roman',serif;font-size:12pt;line-height:1.45;max-width:780px;margin:auto}
h1{font-size:20pt;text-align:center;margin-top:120px}h1+p{text-align:center;font-size:13pt;line-height:2;margin-top:60px}h2{font-size:15pt;margin-top:28px;border-bottom:1px solid #999}
h3{font-size:13pt}table{border-collapse:collapse;margin:10px 0}th,td{border:1px solid #777;padding:4px 8px;font-size:11pt}
th{background:#eee}img{max-width:100%;border:1px solid #ccc;display:block;margin:10px auto}
pre{background:#f4f4f4;padding:8px;font-size:9.5pt;overflow-x:auto}code{font-family:Menlo,monospace;font-size:10pt}
hr{border:none;page-break-after:always}"""
pathlib.Path("report.html").write_text(f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>")
