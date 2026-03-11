from http.server import HTTPServer, SimpleHTTPRequestHandler
import os

PORT = 8000

class MyHandler(SimpleHTTPRequestHandler):
    
    def end_headers(self):
        # Enable CORS
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    # Handle favicon request to avoid 404
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()


if __name__ == "__main__":
    # Change directory to app folder
    os.chdir("app")

    server = HTTPServer(("localhost", PORT), MyHandler)

    print(f"\nServer running at:")
    print(f"http://localhost:{PORT}/templates/index.html\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
        server.server_close()