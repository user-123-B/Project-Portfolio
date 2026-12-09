"""把 SQL Server 的 01、02 腳本轉成 SQLite 版本（一次性工具）：python tools_convert.py 原始目錄"""
import re, sys
from pathlib import Path
src = Path(sys.argv[1]); out = Path(__file__).parent / "sql" / "sqlite"
def common(t):
    t = t.lstrip("﻿").replace("\r\n", "\n")
    t = re.sub(r"^\s*GO\s*$", "", t, flags=re.M)
    t = re.sub(r"^USE .*$", "", t, flags=re.M)
    t = re.sub(r"\bN'", "'", t)
    return t
s = common((src / "01_建立資料庫與資料表.sql").read_text(encoding="utf-8-sig"))
s = re.sub(r"IF DB_ID.*?\n.*?CREATE DATABASE.*?;\n", "", s)
s = re.sub(r"IF OBJECT_ID\(N?'(\w+)', N?'V'\) IS NOT NULL DROP VIEW \w+;", r"DROP VIEW IF EXISTS \1;", s)
s = re.sub(r"IF OBJECT_ID\(N?'(\w+)', N?'U'\) IS NOT NULL DROP TABLE \w+;", r"DROP TABLE IF EXISTS \1;", s)
s = s.replace("（Microsoft SQL Server / T-SQL）", "（SQLite 版，由 tools_convert.py 自動轉換）")
s = "PRAGMA foreign_keys = ON;\n" + re.sub(r"\n{3,}", "\n\n", s)
(out / "01_schema.sql").write_text(s, encoding="utf-8")
d = common((src / "02_匯入測試資料.sql").read_text(encoding="utf-8-sig"))
(out / "02_data.sql").write_text(re.sub(r"\n{3,}", "\n\n", d), encoding="utf-8")
print("ok")
