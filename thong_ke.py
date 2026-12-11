import argparse
from collections import defaultdict
from common import configure_utf8_stdio, run_consumer

DEFAULT_QUEUE = "thong_ke_queue"


def main():
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Chương trình Thống kê sĩ số từng môn")
    parser.add_argument("--queue", default=DEFAULT_QUEUE, help="Tên hàng đợi")
    args = parser.parse_args()

    si_so_theo_mon = defaultdict(set)
    da_xu_ly = set()

    def handle(data):
        ma_tb = data["ma_thong_bao"]
        ma_sv = data["ma_sv"]
        ma_mon = data["ma_mon"]

        if ma_tb not in da_xu_ly:
            da_xu_ly.add(ma_tb)
            si_so_theo_mon[ma_mon].add(ma_sv)

        ds_sv = sorted(si_so_theo_mon[ma_mon])
        print(
            f"[Thống kê] Môn {ma_mon}: sĩ số = {len(ds_sv)} ({', '.join(ds_sv)}) "
            f"[ma_tb={ma_tb}]",
            flush=True,
        )

    run_consumer(
        queue_name=args.queue,
        startup_msg=f"[Thống kê] Đang lắng nghe queue '{args.queue}'...",
        shutdown_msg="Đã dừng Thống kê.",
        on_message=handle,
    )


if __name__ == "__main__":
    main()
