# BeruXBoss 1.0 — bản no-key (PatchAOV)

Bản IPA đã patch: bỏ kiểm tra License Key 3105 + bù hằng số __const để qua
kiểm tra toàn vẹn "Binary integrity verification failed".

> **IPA chưa được ký.** Cài bằng TrollStore (iOS 15.0–17.0) hoặc ký lại bằng
> Sideloadly / AltStore / E-sign rồi cài.

---

## Nội dung

```
PatchAOV_Release/
├── README.md                     ← file này
├── index.html                    ← trang tải (dùng cho GitHub Pages)
├── CHANGELOG.md
├── ipa/
│   └── BeruXBoss.ipa             ← IPA đã patch (chưa ký)
├── docs/
│   ├── HUONG_DAN_CAP_NHAT.md     ← khi game / app có bản mới thì làm gì
│   └── ANTI_BAN.md               ← giảm rủi ro bị ban
├── tools/
│   ├── aov_patch.py              ← script patch IPA (tái sử dụng)
│   ├── patch_config.json         ← offset/byte cho build hiện tại
│   └── requirements.txt
├── reports/
│   └── BAOCAO_PatchAOV_fix.txt   ← báo cáo phân tích kỹ thuật
└── .github/workflows/pages.yml   ← tự deploy GitHub Pages
```

## Thông tin bản này

| | |
|---|---|
| Bundle ID | `com.yong38icu.patchaov` |
| App | BeruXBoss 1.0 (build 1) |
| Min iOS | 14.0 |
| Kiến trúc | arm64 |
| SHA256 IPA | xem `ipa/SHA256SUMS.txt` |
| SHA256 binary sau patch | `b2e9488abdb6f44bd1e3a908a8c29847c221f258523d1500413cecc5920289d3` |

## Cài nhanh

1. Tải `ipa/BeruXBoss.ipa`.
2. **Có TrollStore**: mở IPA bằng TrollStore → Install.
   **Không có**: dùng Sideloadly / AltStore / E-sign ký bằng Apple ID / cert của bạn
   (bundle id giữ nguyên `com.yong38icu.patchaov` nếu muốn cài đè lên bản cũ), rồi cài.
3. Mở app → không còn màn hình nhập Key → bấm "Cài đặt ngay".

## Patch gồm những gì?

Chỉ sửa 1 file: `Payload/PatchAOV.app/PatchAOV`

- `0x100b9baf0` `_apiclient_is_activated` → `mov w0,#1 ; ret`
- `0x100051578` `isLicenseActive()` → `mov w0,#1 ; ret`
- `0x1000513bc` gate mở UI nhập Key → `ret`
- `0x101eb3341` 80 byte hằng số __const → XOR đúng delta để hash __text mới
  khớp với bản gốc (qua check toàn vẹn, khóa AES giải mã blob chuẩn)

Chi tiết: `reports/BAOCAO_PatchAOV_fix.txt`.

## Đưa lên GitHub (lấy link tải)

```bash
cd PatchAOV_Release
git init
git add .
git commit -m "BeruXBoss 1.0 no-key"
git branch -M main
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

Sau đó vào **Settings → Pages → Source: GitHub Actions** (workflow có sẵn) hoặc
**Deploy from a branch → main / (root)**.

- Trang tải: `https://<user>.github.io/<repo>/`
- Link tải trực tiếp: `https://<user>.github.io/<repo>/ipa/BeruXBoss.ipa`

Muốn dùng GitHub Releases thì chỉ cần upload file IPA vào Release (≤ 2GB).

## Khi game / app cập nhật

Xem `docs/HUONG_DAN_CAP_NHAT.md`. Tóm tắt: tải IPA gốc bản mới → chạy

```bash
python3 tools/aov_patch.py info  BeruXBoss_new.ipa
python3 tools/aov_patch.py patch BeruXBoss_new.ipa BeruXBoss_new_nokey.ipa
python3 tools/aov_patch.py verify BeruXBoss_new_nokey.ipa
```

Build mới (hash khác) sẽ báo `BUILD_CHUA_HO_TRO` — khi đó gửi IPA cho Zaka để
cập nhật `patch_config.json`.
