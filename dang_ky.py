import argparse
import json
import os
import uuid
from pathlib import Path
import pika
from common import EXCHANGE_NAME, configure_utf8_stdio, connect

HISTORY_FILE = Path(os.getenv("DANG_KY_HISTORY_FILE") or Path(__file__).with_name(".dang_ky_history.json"))


def load_history():
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def save_history(items):
    HISTORY_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def publish_notification(channel, payload, is_resend=False):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key="",
        body=body,
        properties=pika.BasicProperties(
            delivery_mode=pika.DeliveryMode.Persistent,
            content_type="application/json",
            message_id=payload["ma_thong_bao"],
        ),
    )
    prefix = "Đã gửi lại thông báo cũ" if is_resend else "Đã gửi thông báo"
    print(
        f"[Đăng ký] {prefix}: ma_tb={payload['ma_thong_bao']} | "
        f"SV={payload['ma_sv']} | Môn={payload['ma_mon']} | TC={payload['so_tin_chi']}"
    )


def create_notification(ma_sv, ma_mon, so_tin_chi):
    return {
        "ma_thong_bao": uuid.uuid4().hex[:8],
        "ma_sv": ma_sv.strip(),
        "ma_mon": ma_mon.strip(),
        "so_tin_chi": int(so_tin_chi),
    }


def register_course(channel, history, ma_sv, ma_mon, so_tin_chi):
    payload = create_notification(ma_sv, ma_mon, so_tin_chi)
    publish_notification(channel, payload, is_resend=False)
    history.append(payload)
    save_history(history)


def resend_by_id(channel, history, ma_tb=None):
    if not history:
        print("[Đăng ký] Chưa có thông báo cũ nào trong lịch sử.")
        return

    if ma_tb is None:
        publish_notification(channel, history[-1], is_resend=True)
        return

    for item in history:
        if item["ma_thong_bao"] == ma_tb:
            publish_notification(channel, item, is_resend=True)
            return

    print(f"[Đăng ký] Không tìm thấy thông báo có mã {ma_tb}.")


def run_interactive(channel):
    history = load_history()
    while True:
        print("\n--- Đăng ký môn học ---")
        print("1. Đăng ký môn mới")
        print("2. Gửi lại thông báo cũ")
        print("0. Thoát")
        choice = input("Chọn: ").strip()

        if choice == "1":
            ma_sv = input("Mã sinh viên: ").strip()
            ma_mon = input("Mã môn: ").strip()
            tin_chi_raw = input("Số tín chỉ: ").strip()
            if not ma_sv or not ma_mon or not tin_chi_raw.isdigit() or int(tin_chi_raw) <= 0:
                print("Dữ liệu không hợp lệ (số tín chỉ phải là số nguyên dương).")
                continue
            register_course(channel, history, ma_sv, ma_mon, int(tin_chi_raw))
        elif choice == "2":
            if not history:
                print("Chưa có thông báo nào để gửi lại.")
                continue
            for idx, item in enumerate(history, start=1):
                print(
                    f"  {idx}. ma_tb={item['ma_thong_bao']} | "
                    f"SV={item['ma_sv']} | Môn={item['ma_mon']} | TC={item['so_tin_chi']}"
                )
            pick = input(f"Chọn STT (Enter để gửi lại mục {len(history)}): ").strip()
            if pick == "":
                selected = history[-1]
            elif pick.isdigit() and 1 <= int(pick) <= len(history):
                selected = history[int(pick) - 1]
            else:
                print("Lựa chọn không hợp lệ.")
                continue
            publish_notification(channel, selected, is_resend=True)
        elif choice == "0":
            break
        else:
            print("Vui lòng chọn 0, 1 hoặc 2.")


def main():
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Chương trình Đăng ký môn (Publisher)")
    parser.add_argument("--sv", help="Mã sinh viên")
    parser.add_argument("--mon", help="Mã môn")
    parser.add_argument("--tc", type=int, help="Số tín chỉ")
    parser.add_argument("--resend-last", action="store_true", help="Gửi lại thông báo gần nhất")
    parser.add_argument("--resend", help="Gửi lại thông báo theo ma_thong_bao")
    args = parser.parse_args()

    connection, channel = connect()
    try:
        history = load_history()
        if args.sv and args.mon and args.tc is not None:
            if args.tc <= 0:
                raise SystemExit("Số tín chỉ phải > 0.")
            register_course(channel, history, args.sv, args.mon, args.tc)
        elif args.resend_last:
            resend_by_id(channel, history)
        elif args.resend:
            resend_by_id(channel, history, args.resend)
        else:
            run_interactive(channel)
    except KeyboardInterrupt:
        print("\nĐã dừng Đăng ký.")
    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    main()
