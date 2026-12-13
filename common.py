import json
import os
import sys
import pika

EXCHANGE_NAME = "dang_ky_mon"


def configure_utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def connect():
    host = os.getenv("RABBITMQ_HOST", "localhost")
    port = int(os.getenv("RABBITMQ_PORT", "5672"))
    params = pika.ConnectionParameters(host=host, port=port)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.exchange_declare(
        exchange=EXCHANGE_NAME,
        exchange_type="fanout",
        durable=True,
    )
    return connection, channel


def run_consumer(
    queue_name,
    startup_msg,
    shutdown_msg,
    on_message,
    durable=True,
    auto_delete=False,
    exclusive=False,
):
    connection, channel = connect()
    channel.queue_declare(
        queue=queue_name,
        durable=durable,
        auto_delete=auto_delete,
        exclusive=exclusive,
    )
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)
    channel.basic_qos(prefetch_count=1)
    print(startup_msg, flush=True)

    def callback(ch, method, _properties, body):
        try:
            data = json.loads(body.decode("utf-8"))
            on_message(data)
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=False)
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"\n{shutdown_msg}")
    finally:
        if connection.is_open:
            connection.close()
