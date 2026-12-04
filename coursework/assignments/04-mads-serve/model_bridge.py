import asyncio
import sys

async def transfer(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    finally:
        writer.close()

async def connect(reader, writer):
    upstream, sender = await asyncio.open_connection("127.0.0.1", 18309)
    await asyncio.gather(transfer(reader, sender), transfer(upstream, writer), return_exceptions=True)

async def main():
    server = await asyncio.start_server(connect, sys.argv[1], 18311)
    async with server:
        await server.serve_forever()

asyncio.run(main())
