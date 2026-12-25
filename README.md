# PatchAOV – Security & Release Hardening Pack

Gói này **không sửa IPA, không patch binary, không thay đổi logic game và không triển khai anti-ban**.
Nó bổ sung kiểm tra nguồn gốc và tính toàn vẹn cho artifact do bạn có quyền phát hành.

## Nội dung
- `scripts/verify_ipa.sh`: kiểm tra SHA-256, cấu trúc IPA và chữ ký iOS bằng công cụ Apple.
- `.github/workflows/verify-ipa.yml`: chạy kiểm tra trên macOS GitHub Actions.
- `SECURITY_AUDIT_VI.md`: phát hiện rủi ro trong gói PatchAOV được cung cấp và khuyến nghị xử lý.

## Cách dùng
Đặt IPA hợp pháp mà bạn có quyền phát hành tại `ipa/BeruXBoss.ipa`.
Trong GitHub → Settings → Secrets and variables → Actions, tạo secret:
- `EXPECTED_IPA_SHA256`: SHA-256 mong đợi của IPA đã được phê duyệt.

Workflow sẽ thất bại nếu hash không khớp hoặc IPA không có chữ ký hợp lệ.
Nếu IPA hiện tại chưa ký, workflow sẽ báo lỗi — đây là hành vi có chủ đích.
Ký IPA bằng quy trình Apple hợp lệ trước khi phát hành.

## Chạy cục bộ trên macOS
```bash
chmod +x scripts/verify_ipa.sh
EXPECTED_IPA_SHA256="<sha256-da-phe-duyet>" scripts/verify_ipa.sh ipa/BeruXBoss.ipa
```

## Giới hạn
Kiểm tra hash và chữ ký giúp phát hiện thay đổi artifact / lỗi quy trình phát hành.
Chúng không chứng minh ứng dụng an toàn, không ngăn được mọi kiểu can thiệp runtime,
và không bảo đảm tài khoản game không bị khóa.
