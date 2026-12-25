# Báo cáo rà soát PatchAOV_Release

## Phạm vi đã đọc
- `README.md`
- `ANTI_BAN.md`
- `docs/STEALTH_PLAYBOOK.md`
- `CHANGELOG.md`
- `tools/patch_config.json`
- `.github/workflows/release.yml`
- `reports/BAOCAO_PatchAOV_fix.txt`

## Phát hiện chính
1. README mô tả việc bỏ License Key 3105 và thay đổi mã ARM64 trong executable.
2. Báo cáo kỹ thuật mô tả điều chỉnh hằng số `__const` nhằm làm cho kiểm tra toàn vẹn nội bộ chấp nhận binary đã patch.
3. `patch_config.json` chứa địa chỉ ảo, byte gốc và byte thay thế cho các vị trí patch.
4. Tài liệu anti-ban/stealth đưa ra hướng dẫn giảm khả năng bị phát hiện và tránh tố cáo. Những nội dung đó không phải cơ chế bảo mật đáng tin cậy và không thể bảo đảm tránh khóa tài khoản.
5. Workflow release hiện tại kiểm tra sự tồn tại của IPA rồi upload/publish; nó không xác minh chữ ký Apple hoặc hash được phê duyệt trước khi phát hành.

## Khuyến nghị an toàn
- Không phát hành artifact chỉ dựa trên tên file hoặc việc file tồn tại.
- Ghim SHA-256 đã được phê duyệt trong GitHub Actions Secret hoặc quy trình ký phát hành được kiểm soát.
- Xác minh chữ ký bằng `codesign --verify --deep --strict` trên macOS.
- Chỉ phát hành IPA được ký bởi danh tính phát hành có thẩm quyền.
- Giữ log build, commit SHA, workflow run và checksum làm provenance.
- Không dùng hash nội bộ đã bị chỉnh sửa để tuyên bố binary là nguyên bản hoặc an toàn.
- Gỡ tài liệu hướng dẫn né anti-cheat/anti-report khỏi quy trình phát hành; không coi chúng là lớp bảo mật.

## Giới hạn
Báo cáo này là đánh giá cấu trúc và tài liệu. Nó không xác nhận tính an toàn của executable,
không chứng minh hành vi runtime và không đưa ra cam kết anti-ban.
