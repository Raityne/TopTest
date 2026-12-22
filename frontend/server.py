"""Static frontend and same-origin gateway for the local TopTest API."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection, HTTPException
from pathlib import Path
import os

host = os.getenv('API_HOST', '127.0.0.1')
files = {'/': ('index.html','text/html'), '/app.js': ('app.js','text/javascript'),
         '/favicon.svg': ('favicon.svg','image/svg+xml'), '/favicon.ico': ('favicon.svg','image/svg+xml'),
         '/style.css': ('style.css','text/css'), '/tram.svg': ('tram.svg','image/svg+xml')}

class Web(BaseHTTPRequestHandler):
    def reply(self, status, mime, data):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def serve(self):
        path = self.path.split('?')[0]
        if path in files and self.command == 'GET':
            name, mime = files[path]
            return self.reply(200, mime+'; charset=utf-8', Path(__file__).with_name(name).read_bytes())
        if not path.startswith(('/api/', '/media/')):
            return self.send_error(404)
        size = self.headers.get('Content-Length','0')
        if not size.isdecimal() or int(size)>2300000:
            return self.send_error(413)
        conn = HTTPConnection(host,8000,timeout=20)
        try:
            headers = {k:self.headers[k] for k in ('Content-Type','X-Auth-Token') if k in self.headers}
            conn.request(self.command,self.path,self.rfile.read(int(size)),headers)
            r = conn.getresponse()
            self.reply(r.status,r.getheader('Content-Type','application/json'),r.read())
        except (OSError,HTTPException):
            self.send_error(502)
        finally:
            conn.close()

    do_GET = do_POST = do_PUT = do_DELETE = serve

if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0' if host=='api' else '127.0.0.1',8080),Web).serve_forever()
