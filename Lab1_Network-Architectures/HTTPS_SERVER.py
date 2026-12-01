import json
import ssl
import threading
import secrets

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie


HOST = "0.0.0.0"
PORT = 8443
MTLS_PORT = 8444
sessions = { }


class HTTPSHandler(BaseHTTPRequestHandler):
     def send_body(self, status, body, content_type="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

     def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_body(status, body, "application/json")

     def do_GET(self):

        # HTTPS
        if self.path == "/":
            self.send_body(200, b"HTTPS is working")
            return

          #Session authentication
        if self.path == "/me":
            cookies = SimpleCookie()
            cookies.load(self.headers.get("Cookie", ""))

            if "session" not in cookies:
                self.send_json(401, {"error": "Unauthorized"})
                return

            session_id = cookies["session"].value
            user = sessions.get(session_id)

            if user is None:
                self.send_json(401, {"error": "unauthorized"})
                return

            self.send_json(200, {"user": user})
            return

        self.send_json(404, {"error": "Not found"})


    
    
     def do_POST(self):
    
        if self.path != "/login":
            self.send_json(404, {"error": "Not found"})
            return

        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.send_json(415, {"error": "Expected JSON"})
            return

        try:
         length = int(self.headers.get("Content-Length", "0"))
         data = json.loads(self.rfile.read(length))
        
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Invalid JSON"})
            return


        if not isinstance(data, dict):
            self.send_json(400, {"error": "Invalid JSON"})
            return

        name = data.get("user")
        password = data.get("password")

        if not isinstance(name, str) or not isinstance(password, str):
            self.send_json(400, {"error": "Invalid credentials"})
            return

        if password != "netsec":
            self.send_json(401, {"error": "Unauthorized"})
            return

        session_id = secrets.token_urlsafe(32)
        sessions[session_id] = name
        body = b'{"message":"successfully Login"}'

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length",  str(len(body)))
        self.send_header("Set-Cookie", f"session={session_id}; Secure; HttpOnly; Path=/")
        self.end_headers()
        self.wfile.write(body)




class  MTLSHandler(BaseHTTPRequestHandler):
    def do_GET(self):

        if self.path != "/whoami":
            self.send_response(404)
            self.send_header("Content-Length", "0" )

            self.end_headers()
            return

        cert = self.connection.getpeercert()
        subject = cert.get("subject", ())
        name = None

        for group in subject:
            for key, value in group:
                 if key == "commonName":
                     name = value
 
        if name is None:
            self.send_response(400)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        body = name.encode( "utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def make_server(port, handler, mtls=False):
    server = ThreadingHTTPServer((HOST,  port), handler)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain("cert.pem", "key.pem")

    if mtls:
        context.verify_mode = ssl.CERT_REQUIRED
        context.load_verify_locations("ca.crt")

    server.socket = context.wrap_socket( server.socket,  server_side=True)

    return server


https_server = make_server(PORT, HTTPSHandler)
mtls_server = make_server(MTLS_PORT, MTLSHandler, mtls=True)

print("HTTPS Server Running on port 8443")
print("mTLS server running on port 8444")

thread = threading.Thread( target=mtls_server.serve_forever, daemon=True)
thread.start()

https_server.serve_forever( )