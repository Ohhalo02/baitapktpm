import argparse
from collections import defaultdict
from common import configure_utf8_stdio, run_consumer

DEFAULT_QUEUE = "tkb_queue"


def main():
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Chương trình Thời khóa biểu")
    parser.add_argument("--queue", default=DEFAULT_QUEUE, help="Tên hàng đợi")
    args = parser.parse_args()

    tkb_theo_sv = defaultdict(list)
    da_xu_ly = set()

    def handle(data):
        ma_tb = data["ma_thong_bao"]
        ma_sv = data["ma_sv"]
        ma_mon = data["ma_mon"]

        if ma_tb in da_xu_ly:
            print(
                f"[Thời khóa biểu] Bỏ qua thông báo trùng ma_tb={ma_tb} | "
                f"Danh sách môn SV {ma_sv}: {tkb_theo_sv[ma_sv]}",
                flush=True,
            )
            return

        da_xu_ly.add(ma_tb)
        if ma_mon not in tkb_theo_sv[ma_sv]:
            tkb_theo_sv[ma_sv].append(ma_mon)

        print(
            f"[Thời khóa biểu] Đã thêm môn {ma_mon} cho SV {ma_sv} | "
            f"Danh sách môn: {tkb_theo_sv[ma_sv]} [ma_tb={ma_tb}]",
            flush=True,
        )

    run_consumer(
        queue_name=args.queue,
        startup_msg=f"[Thời khóa biểu] Đang lắng nghe queue '{args.queue}'...",
        shutdown_msg="Đã dừng Thời khóa biểu.",
        on_message=handle,
    )


if __name__ == "__main__":
    main()
