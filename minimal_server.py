
from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
from datetime import datetime

class SalarHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {
                "name": "Salar de Atacama Water Monitor",
                "version": "1.0.0",
                "status": "operational",
                "timestamp": datetime.now().isoformat(),
                "message": "Sistema funcionando sin Docker!"
            }
            
            self.wfile.write(json.dumps(response, indent=2).encode())
        
        elif self.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            health = {
                "status": "healthy",
                "checks": {"python": "ok", "server": "running"}
            }
            
            self.wfile.write(json.dumps(health).encode())
        
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == "__main__":
    server = HTTPServer(('localhost', 8000), SalarHandler)
    print("🌊 Servidor iniciado en http://localhost:8000")
    print("   Endpoints disponibles:")
    print("   - http://localhost:8000/")  
    print("   - http://localhost:8000/health")
    print("   Presiona Ctrl+C para detener")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Servidor detenido")
        server.server_close()
