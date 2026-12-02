# HTTP/3 over QUIC on UDP port 4433
# HTTPS over TCP on port 4433
# Server name in the certificate: server.netsec.lab

import asyncio
import threading

import hashlib

from aioquic.h3.events import DataReceived, HeadersReceived

from aioquic.asyncio import QuicConnectionProtocol, serve
from aioquic.h3.connection import H3_ALPN, H3Connection
from aioquic.h3.events import HeadersReceived
from aioquic.quic.configuration import QuicConfiguration

from http.server import BaseHTTPRequestHandler, HTTPSServer



class TCPHandler( BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        if self.path == "/":
            body = b"Hello"
            self.send_response(200)
            self.send_header("Alt-Svc", 'h3=":4433"')
        elif self.path == "/proto":
            body = self.request_version.encode()
            self.send_response(200)
        else:
            self.send_error(404)
            return

        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)




class HTTP3Handler(QuicConnectionProtocol):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.http = H3Connection(self._quic)
        self.bodies = {}

    def send_response(self, stream_id, status, body):
        self.http.send_headers(
            stream_id,
            [
                (b":status", status),
                (b"content-type", b"text/plain"),
                (b"content-length", str(len(body)).encode()),
            ],
        )
        self.http.send_data(stream_id, body, end_stream=True)
        self.transmit()

    def quic_event_received(self, event):
        for http_event in self.http.handle_event(event):
            if isinstance(http_event, HeadersReceived):
                headers = dict(http_event.headers)
                method = headers.get(b":method", b"").decode()
                path = headers.get(b":path", b"/").decode()
                stream_id = http_event.stream_id

                if method == "GET" and path == "/":
                    self.send_response(stream_id, b"200", b"")
                elif method == "GET" and path == "/proto":
                    self.send_response(stream_id, b"200", b"HTTP/3")
                elif method == "POST" and path == "/hash":
                    self.bodies[stream_id] = bytearray()

                    if http_event.stream_ended:
                        digest = hashlib.sha256(b"").hexdigest().encode()
                        del self.bodies[stream_id]
                        self.send_response(stream_id, b"200", digest)
                else:
                    self.send_response(stream_id, b"404", b"Not found")

            elif isinstance(http_event, DataReceived):
                stream_id = http_event.stream_id
                body = self.bodies.get(stream_id)

                if body is None:
                    continue

                body.extend(http_event.data)

                if http_event.stream_ended:
                    full_body = bytes(self.bodies.pop(stream_id))
                    digest = hashlib.sha256(full_body).hexdigest().encode()
                    self.send_response(stream_id, b"200", digest)



def run_tcp_server():
    server = HTTPSServer(
        ("0.0.0.0", 4433),
        TCPHandler,
        certfile="cert.pem",
        keyfile="key.pem",
    )
    print("Listening for HTTPS on TCP port 4433")
    server.serve_forever()


async def run_quic_server():
    config = QuicConfiguration(
        is_client=False,
        alpn_protocols=H3_ALPN,
    )
    config.load_cert_chain("cert.pem", "key.pem")

    server = await serve(
        "0.0.0.0",
        4433,
        configuration=config,
        create_protocol=HTTP3Handler,
    )
    print("Listening for HTTP/3 on UDP port 4433")
    await asyncio.Future()


def main():
    tcp_thread = threading.Thread(target=run_tcp_server, daemon=True)
    tcp_thread.start()
    asyncio.run(run_quic_server())






if __name__ == "__main__":
    main()


