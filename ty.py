import asyncio
from concurrent.futures import ThreadPoolExecutor
from queue import Queue


HOST = "127.0.0.1"


def produce_messages(messages: Queue[str | None], worker_id: int) -> None:
    for number in range(1, 4):
        messages.put(f"worker {worker_id}: message {number}")


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while line := await reader.readline():
            message = line.decode("utf-8").rstrip("\r\n")
            writer.write(f"server received: {message}\n".encode("utf-8"))
            await writer.drain()
    finally:
        writer.close()
        await writer.wait_closed()


async def run_client(messages: Queue[str | None], port: int) -> None:
    reader, writer = await asyncio.open_connection(HOST, port)
    try:
        while (message := await asyncio.to_thread(messages.get)) is not None:
            writer.write(f"{message}\n".encode("utf-8"))
            await writer.drain()

            response = await reader.readline()
            if not response:
                raise ConnectionError("Server closed the connection before replying")
            print(response.decode("utf-8").rstrip("\r\n"))
    finally:
        writer.close()
        await writer.wait_closed()


async def main() -> None:
    messages: Queue[str | None] = Queue()
    server = await asyncio.start_server(handle_client, HOST, 0)
    port = server.sockets[0].getsockname()[1]

    try:
        loop = asyncio.get_running_loop()
        with ThreadPoolExecutor(max_workers=2) as pool:
            producers = [
                loop.run_in_executor(pool, produce_messages, messages, worker_id)
                for worker_id in range(1, 3)
            ]
            await asyncio.gather(*producers)

        messages.put(None)
        await run_client(messages, port)
    finally:
        server.close()
        await server.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
