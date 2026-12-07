"""
cau_hinh.py – thông tin kết nối MySQL.
Mật khẩu KHÔNG ghi trong mã nguồn. Thứ tự ưu tiên:
  1. biến môi trường của hệ điều hành (MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD)
  2. tệp .env ở thư mục gốc dự án (sao chép từ .env.example; .env KHÔNG đưa lên GitHub)
"""
import os
from pathlib import Path

TEP_ENV = Path(__file__).resolve().parent.parent / ".env"
if TEP_ENV.exists():
    for dong in TEP_ENV.read_text(encoding="utf-8").splitlines():
        dong = dong.strip()
        if dong and not dong.startswith("#") and "=" in dong:
            khoa, gia_tri = dong.split("=", 1)
            os.environ.setdefault(khoa.strip(), gia_tri.strip())

MYSQL = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "etl"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "charset": "utf8mb4",
}
