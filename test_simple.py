#!/usr/bin/env python3
"""
Test simple del proyecto sin dependencias externas
"""

import sys
import os
import json
from datetime import datetime

def test_python_environment():
    """Verificar entorno de Python"""
    print("🐍 Verificando Python")
    print(f"   Versión: {sys.version}")
    print(f"   Executable: {sys.executable}")
    print(f"   Path: {sys.path[0]}")

def test_imports():
    """Probar imports básicos"""
    print("\n📦 Probando imports básicos...")
    
    # Imports estándar
    try:
        import json, datetime, os, sys
        print("✅ Módulos estándar: OK")
    except ImportError as e:
        print(f"❌ Error módulos estándar: {e}")
    
    # FastAPI (si está instalado)
    try:
        import fastapi
        print("✅ FastAPI: Disponible")
    except ImportError:
        print("⚠️  FastAPI: No instalado (instalar con: python -m pip install fastapi)")
    
    # Uvicorn (si está instalado)
    try:
        import uvicorn
        print("✅ Uvicorn: Disponible")
    except ImportError:
        print("⚠️  Uvicorn: No instalado (instalar con: python -m pip install uvicorn)")

def test_project_structure():
    """Verificar estructura del proyecto"""
    print("\n📁 Verificando estructura del proyecto...")
    
    expected_files = [
        "backend/main.py",
        "backend/core/config.py", 
        "backend/core/security.py",
        "requirements.txt",
        "docker-compose.yml"
    ]
    
    for file_path in expected_files:
        if os.path.exists(file_path):
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} (faltante)")

def create_minimal_server():
    """Crear servidor mínimo para probar"""
    print("\n🚀 Creando servidor mínimo...")
    
    minimal_code = '''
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
        print("\\n👋 Servidor detenido")
        server.server_close()
'''
    
    with open("minimal_server.py", "w", encoding="utf-8") as f:
        f.write(minimal_code)
    
    print("✅ Servidor mínimo creado: minimal_server.py")
    print("   Ejecutar con: python minimal_server.py")

def main():
    """Función principal de diagnóstico"""
    print("🌊 Salar de Atacama - Diagnóstico del Sistema")
    print("=" * 50)
    
    test_python_environment()
    test_imports()
    test_project_structure()
    create_minimal_server()
    
    print("\n" + "=" * 50)
    print("🎯 Próximos pasos:")
    print("1. Para servidor mínimo: python minimal_server.py")
    print("2. Para instalar dependencias: python -m pip install fastapi uvicorn")
    print("3. Para servidor completo: python run_local.py")

if __name__ == "__main__":
    main()