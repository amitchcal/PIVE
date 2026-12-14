"""Disposable QA SMTP inbox; no external delivery; never use in production."""
import socketserver,threading,json,email
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from email.policy import default
messages=[];lock=threading.Lock()
class SMTP(socketserver.StreamRequestHandler):
 def handle(self):
  self.wfile.write(b'220 fictional QA SMTP\r\n');buf=[];data=False
  while line:=self.rfile.readline():
   if data:
    if line==b'.\r\n':
     msg=email.message_from_bytes(b''.join(buf),policy=default)
     with lock:messages.append({'to':str(msg.get('To','')),'subject':str(msg.get('Subject','')),'body':msg.get_body(preferencelist=('plain',)).get_content() if msg.is_multipart() else msg.get_content()})
     buf=[];data=False;self.wfile.write(b'250 accepted\r\n')
    else:buf.append(line)
   elif line.upper().startswith(b'DATA'):data=True;self.wfile.write(b'354 end with dot\r\n')
   elif line.upper().startswith(b'QUIT'):self.wfile.write(b'221 bye\r\n');break
   else:self.wfile.write(b'250 OK\r\n')
class HTTP(BaseHTTPRequestHandler):
 def do_GET(self):
  with lock:body=json.dumps(messages).encode()
  self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(body)
 def do_DELETE(self):
  with lock:messages.clear()
  self.send_response(204);self.end_headers()
 def log_message(self,*args):pass
threading.Thread(target=socketserver.ThreadingTCPServer(('0.0.0.0',1025),SMTP).serve_forever,daemon=True).start()
ThreadingHTTPServer(('0.0.0.0',8025),HTTP).serve_forever()
