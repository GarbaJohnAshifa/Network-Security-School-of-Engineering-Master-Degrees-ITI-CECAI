
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer, HTTPSServer
from urllib.parse import urlparse

HOST = "127.0.0.1"
PORT = 9000
VPN_HOST = "10.8.0.46"

VPN_PORT = 8090

token = ""

class OnionHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)

        match url.path:
            case "/" :
                self.send_response(200)
                self.end_headers()
        
            case "/claim":
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()

                self.wfile.write( token.encode("utf-8"))
            case _:
                self.send_error(404, "Not  Found")

   
   
   
    def do_POST(self):
        global token

        url = urlparse(self.path)

        match url.path:

            case "/claim":
                length = int(self.headers.get("Content-Length", 0))
                content = self.rfile.read(length)

                token = content.decode("utf-8")

                self.send_response(200)
                self.end_headers()

            case _:
                self.send_error(404, "Not found")




def run_server(host, port):
    server = HTTPServer((host, port), OnionHandler)
    print(f"Server Listening on {host}:{port}")
    server.serve_forever()



if __name__ == "__main__":

  onion_thread = threading.Thread(target=run_server, args=(HOST, PORT),daemon=True)
  onion_thread.start()
 
  run_server(VPN_HOST,  VPN_PORT)