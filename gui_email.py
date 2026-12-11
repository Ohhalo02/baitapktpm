import argparse
from common import configure_utf8_stdio, run_consumer

DEFAULT_QUEUE = "email_queue"


def main():
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Chương trình Email")
    parser.add_argument("--queue", default=DEFAULT_QUEUE, help="Tên hàng đợi")
    args = parser.parse_args()

    def handle(data):
        print(
            f"Đã gửi email cho SV {data['ma_sv']} xác nhận đăng ký "
            f"môn {data['ma_mon']} ({data['so_tin_chi']} tín chỉ) "
            f"[ma_tb={data['ma_thong_bao']}]",
            flush=True,
        )

    run_consumer(
        queue_name=args.queue,
        startup_msg=f"[Email] Đang lắng nghe queue '{args.queue}'...",
        shutdown_msg="Đã dừng Email.",
        on_message=handle,
    )


if __name__ == "__main__":
    main()
