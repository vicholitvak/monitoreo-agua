#!/usr/bin/env python3
"""
Script para ejecutar el proyecto localmente sin Docker
"""

import subprocess
import sys
import os
import time
from pathlib import Path

def check_python_version():
    """Verificar versión de Python"""
    if sys.version_info < (3, 8):
        print("❌ Se requiere Python 3.8 o superior")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}")
    return True

def install_requirements():
    """Instalar dependencias de Python"""
    print("📦 Instalando dependencias...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        print("✅ Dependencias instaladas")
        return True
    except subprocess.CalledProcessError:
        print("❌ Error instalando dependencias")
        return False

def setup_database():
    """Configurar base de datos (requiere PostgreSQL local)"""
    print("🗄️  Configurando base de datos...")
    
    # Verificar si PostgreSQL está disponible
    try:
        subprocess.run(["psql", "--version"], check=True, capture_output=True)
        print("✅ PostgreSQL encontrado")
        
        # Crear base de datos (opcional)
        db_commands = [
            "CREATE DATABASE salar_water_monitor;",
            "CREATE EXTENSION IF NOT EXISTS postgis;",
            "CREATE EXTENSION IF NOT EXISTS timescaledb;"
        ]
        
        for cmd in db_commands:
            try:
                subprocess.run([
                    "psql", "-U", "postgres", "-c", cmd
                ], check=False, capture_output=True)
            except:
                pass
                
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  PostgreSQL no encontrado - usando SQLite para pruebas")
        return False

def create_env_file():
    """Crear archivo .env para desarrollo local"""
    env_content = """
# Configuración local para desarrollo
DEBUG=true
SECRET_KEY=local-development-key-change-in-production

# Base de datos SQLite para pruebas locales
DATABASE_URL=sqlite:///./salar_monitor.db

# URLs base
API_V1_STR=/api/v1
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:8080","http://localhost"]

# Configuración mínima para pruebas
LOG_LEVEL=INFO
ENABLE_SATELLITE_PROCESSING=false
ENABLE_COMMUNITY_REPORTS=true
"""
    
    with open(".env", "w", encoding="utf-8") as f:
        f.write(env_content.strip())
    
    print("✅ Archivo .env creado")

def run_server():
    """Ejecutar el servidor FastAPI"""
    print("🚀 Iniciando servidor...")
    print("   URL: http://localhost:8000")
    print("   Documentación: http://localhost:8000/api/v1/docs")
    print("   Presiona Ctrl+C para detener\n")
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "backend.main:app", 
            "--host", "0.0.0.0", 
            "--port", "8000", 
            "--reload"
        ], check=True)
    except KeyboardInterrupt:
        print("\n👋 Servidor detenido")

def main():
    """Función principal"""
    print("🌊 Salar de Atacama Water Monitor - Ejecución Local")
    print("=" * 60)
    
    # Cambiar al directorio del proyecto
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    # Verificaciones
    if not check_python_version():
        return
    
    # Crear archivo de configuración
    create_env_file()
    
    # Instalar dependencias
    if not install_requirements():
        return
    
    # Configurar base de datos (opcional)
    setup_database()
    
    print("\n🎉 Configuración completada!")
    input("Presiona Enter para iniciar el servidor...")
    
    # Ejecutar servidor
    run_server()

if __name__ == "__main__":
    main()