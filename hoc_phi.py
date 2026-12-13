import argparse
from collections import defaultdict
from common import configure_utf8_stdio, run_consumer

DEFAULT_QUEUE = "hoc_phi_queue"
DEFAULT_EPHEMERAL_QUEUE = "hoc_phi_tam_queue"
DEFAULT_DON_GIA = 500_000


def main():
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Chương trình Học phí")
    parser.add_argument("--queue", help="Tên hàng đợi")
    parser.add_argument("--don-gia", type=int, default=DEFAULT_DON_GIA, help="Đơn giá mỗi tín chỉ (VND)")
    parser.add_argument(
        "--ephemeral",
        action="store_true",
        help="Dùng hàng đợi tạm (durable=False, exclusive=True, auto_delete=True) để kiểm chứng mất tin nhắn",
    )
    parser.add_argument(
        "--no-dedup",
        action="store_true",
        help="Tắt kiểm tra trùng ma_thong_bao để kiểm chứng lỗi cộng 2 lần",
    )
    args = parser.parse_args()

    queue_name = args.queue or (DEFAULT_EPHEMERAL_QUEUE if args.ephemeral else DEFAULT_QUEUE)
    durable = not args.ephemeral
    auto_delete = args.ephemeral
    exclusive = args.ephemeral

    tong_tien_sv = defaultdict(int)
    da_xu_ly = set()

    def handle(data):
        ma_tb = data["ma_thong_bao"]
        ma_sv = data["ma_sv"]
        ma_mon = data["ma_mon"]
        so_tin_chi = int(data["so_tin_chi"])

        if not args.no_dedup and ma_tb in da_xu_ly:
            print(
                f"[Học phí] Bỏ qua thông báo trùng ma_tb={ma_tb} | "
                f"Tổng tiền SV {ma_sv}: {tong_tien_sv[ma_sv]:,} VND",
                flush=True,
            )
            return

        da_xu_ly.add(ma_tb)
        tien_mon = so_tin_chi * args.don_gia
        tong_tien_sv[ma_sv] += tien_mon
        print(
            f"[Học phí] SV {ma_sv} + {so_tin_chi} TC ({ma_mon}) = {tien_mon:,} VND | "
            f"Tổng tiền SV {ma_sv}: {tong_tien_sv[ma_sv]:,} VND [ma_tb={ma_tb}]",
            flush=True,
        )

    run_consumer(
        queue_name=queue_name,
        startup_msg=(
            f"[Học phí] Đang lắng nghe queue '{queue_name}' "
            f"(durable={durable}, exclusive={exclusive}, dedup={not args.no_dedup}, đơn giá={args.don_gia:,} VND)..."
        ),
        shutdown_msg="Đã dừng Học phí.",
        on_message=handle,
        durable=durable,
        auto_delete=auto_delete,
        exclusive=exclusive,
    )


if __name__ == "__main__":
    main()
