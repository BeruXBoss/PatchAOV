# Changelog

## 1.0 — no-key fix (2026-12-24)

- Bỏ gate nhập License Key 3105:
  - `_apiclient_is_activated` → `mov w0,#1 ; ret`
  - `isLicenseActive()` → `mov w0,#1 ; ret`
  - gate presenter → `ret`
- Sửa lỗi "Không thể cài đặt — Phát hiện sửa đổi mã nhị phân":
  - Bù 80 byte hằng số trong `__const` (0x101eb3341) bằng XOR delta đúng
    → hash `__text` mới khớp hằng số mong đợi
    → khóa AES sinh ra trùng khớp bản gốc → blob patch giải mã đúng.
- Thêm `tools/aov_patch.py` (info / patch / verify) + `patch_config.json`.
- Thêm trang tải `index.html` + workflow GitHub Pages.

Bản gốc: BeruXBoss 1.0 (build 1), `com.yong38icu.patchaov`,
binary sha256 `31540e36325b4461be82404d10a9be1b1ec2d4f77b21f140cfdb925b5204fb89`.
Bản sau patch: `b2e9488abdb6f44bd1e3a908a8c29847c221f258523d1500413cecc5920289d3`.
