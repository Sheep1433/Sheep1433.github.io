import asyncio
import pathlib
import shlex
import socket
import tempfile
import threading
from noesis_agent.tools.builtins import BashTool

async def main():
    with tempfile.TemporaryDirectory(prefix='noesis-lab-') as tmp, tempfile.TemporaryDirectory(prefix='.noesis-lab-', dir=pathlib.Path.home()) as outer:
        work = pathlib.Path(tmp) / 'workspace'
        work.mkdir()
        outside = pathlib.Path(outer) / 'outside.txt'
        server = socket.socket()
        server.bind(('127.0.0.1', 0))
        server.listen(4)
        server.settimeout(5)
        port = server.getsockname()[1]
        def serve():
            try:
                while True:
                    client, _ = server.accept()
                    client.sendall(b'OK\n')
                    client.close()
            except (OSError, TimeoutError):
                pass
        threading.Thread(target=serve, daemon=True).start()
        for network in (False, True):
            tool = BashTool(str(work), sandbox='seatbelt', sandbox_network=network)
            tests = [('inside', 'printf inside > inside.txt && cat inside.txt'), ('outside', f'printf outside > {shlex.quote(str(outside))}'), ('loopback', f'curl -sS --max-time 2 telnet://127.0.0.1:{port}')]
            for name, command in tests:
                result = await tool.execute('lab', {'description': 'sandbox experiment', 'command': command}, None, None)
                print(f'network={network} case={name} error={result.is_error} content={result.content!r}')
        server.close()

asyncio.run(main())
