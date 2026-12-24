# Cập nhật khi game / BeruXBoss ra bản mới

## 1. Trước tiên: phân biệt 2 kiểu cập nhật

### A. Game (AOV) có bản mới
BeruXBoss bên trong có "blob patch" nhúng sẵn cho đúng phiên bản game.
Game lên bản mới → blob cũ không khớp → phải chờ BeruXBoss ra bản mới
(hoặc bản có blob mới. Khi đó tải IPA BeruXBoss mới → làm bước 2).

**Nên làm:**
- Tắt tự động cập nhật game: iOS → Cài đặt → App Store → tắt "Tự động tải
  ứng dụng" / "Cập nhật ứng dụng" (hoặc dùng app Ẩn danh / AppStore++ để giữ
  bản cũ).
- Khi game mới ra: **không vào xếp hạng / đấu giải ngay** — chờ bản BeruXBoss mới,
  patch xong rồi hãng chơi.

### B. BeruXBoss (app) có bản mới
Tải IPA gốc bản mới → chạy script patch (mục 2) → ký lại → cài đè.
Cài đè giữ bundle id cũ thì dữ liệu app vẫn còn (không cần nhập lại gì).

---

## 2. Quy trình patch bản mới (3 lệnh)

Yêu cầu: Python 3.8+ (không cần cài thêm gì).

```bash
# 1) Xem build có được script hỗ trợ không
python3 tools/aov_patch.py info BeruXBoss_new.ipa

# 2) Patch
python3 tools/aov_patch.py patch BeruXBoss_new.ipa BeruXBoss_new_nokey.ipa

# 3) Kiểm tra
python3 tools/aov_patch.py verify BeruXBoss_new_nokey.ipa
```

Kết quả đúng:
```
PATCH OK
  binary sha256: <hash>
  - patched: gate_presenter ... 
  - patched: isLicenseActive() ...
  - patched: _apiclient_is_activated ...
  - patched: const block ...
```

### Nếu báo `BUILD_CHUA_HO_TRO`
Nghĩa là binary build mới đã đổi offsets/hằng số. Script cố tình dừng,
không patch bừa. Khi đó:

1. Gửi file `BeruXBoss_new.ipa` qua cho Zaka kèm câu "patch bản mới".
2. Mình phân tích lại (tìm `_apiclient_is_activated`, `isLicenseActive`,
   gate presenter, tính lại delta khối __const bằng mô phỏng), cập nhật
   `tools/patch_config.json` + hash trong `source`.
3. Chạy lại lệnh trên → ra IPA mới.

> Ghi chú: phần khó nhất mỗi lần build mới là **khối 80 byte __const** — phải
> tính lại delta (XOR) sao cho hash __text mới khớp hằng số mong đợi và khóa
> AES sinh ra giống bản gốc. Delta bản 1.0 lưu trong `patch_config.json`
> (`const_block.xor_hex`), chỉ dùng đúng cho build 1.0.

---

## 3. Ký + cài

- **TrollStore** (iOS 15.0–17.0): quăng IPA vào TrollStore → Install. Không cần ký.
- **Sideloadly / AltStore / E-sign**: ký bằng Apple ID/cert của bạn, bundle id
  giữ nguyên `com.yong38icu.patchaov` để cài đè (ghi chú: 7 ngày phải ký lại
  nếu dùng Apple ID free; dùng cert trả phí thì 1 năm).
- Sau khi cài, mở app → trạng thái Activated → "Cài đặt ngay".

---

## 4. Checklist mỗi lần cập nhật

- [ ] Tải IPA gốc (chưa patch) bản mới
- [ ] `aov_patch.py info` → xem có hỗ trợ chưa
- [ ] `aov_patch.py patch` → `PATCH OK`
- [ ] `aov_patch.py verify` → `PASS`
- [ ] Ký lại / TrollStore → cài đè
- [ ] Mở app, xác nhận không đòi Key, bấm cài patch chạy được
- [ ] Kiểm tra `ipa/SHA256SUMS.txt` cập nhật hash IPA mới (nếu đưa lên git)
