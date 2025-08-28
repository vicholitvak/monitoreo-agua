#!/usr/bin/env python3
"""
Script para verificar que todas las dependencias están instaladas correctamente
"""

import sys
import importlib

def test_import(module_name, display_name=None):
    """Probar importar un módulo"""
    if display_name is None:
        display_name = module_name
    
    try:
        importlib.import_module(module_name)
        print(f"✅ {display_name}")
        return True
    except ImportError as e:
        print(f"❌ {display_name} - Error: {e}")
        return False

def main():
    print("🔍 Verificando dependencias instaladas...")
    print("=" * 50)
    
    # Dependencias críticas
    critical_modules = [
        ("fastapi", "FastAPI"),
        ("uvicorn", "Uvicorn"),
        ("sqlalchemy", "SQLAlchemy"),
        ("pydantic", "Pydantic"),
        ("pandas", "Pandas"),
        ("numpy", "NumPy"),
        ("plotly", "Plotly"),
        ("httpx", "HTTPX"),
    ]
    
    print("📦 Dependencias críticas:")
    critical_success = 0
    for module, name in critical_modules:
        if test_import(module, name):
            critical_success += 1
    
    print(f"\n📊 Críticas: {critical_success}/{len(critical_modules)}")
    
    # Dependencias opcionales
    optional_modules = [
        ("jose", "Python-JOSE"),
        ("passlib", "Passlib"),
        ("folium", "Folium"),
        ("bs4", "BeautifulSoup4"),
        ("pytest", "Pytest"),
        ("structlog", "Structlog"),
    ]
    
    print("\n🔧 Dependencias opcionales:")
    optional_success = 0
    for module, name in optional_modules:
        if test_import(module, name):
            optional_success += 1
    
    print(f"\n📊 Opcionales: {optional_success}/{len(optional_modules)}")
    
    # Resultado final
    total_success = critical_success + optional_success
    total_modules = len(critical_modules) + len(optional_modules)
    
    print("\n" + "=" * 50)
    if critical_success == len(critical_modules):
        print("🎉 ¡Todas las dependencias críticas están instaladas!")
        print("✅ El servidor debería funcionar correctamente")
        
        if total_success == total_modules:
            print("🌟 ¡Instalación perfecta! Todas las funciones disponibles")
        else:
            print(f"⚠️  {total_modules - total_success} dependencias opcionales faltantes")
            print("   Funcionalidad básica disponible")
    else:
        missing = len(critical_modules) - critical_success
        print(f"❌ Faltan {missing} dependencias críticas")
        print("🔧 Instalar con: python -m pip install <paquete_faltante>")
    
    print(f"\n📈 Progreso total: {total_success}/{total_modules} ({total_success/total_modules*100:.1f}%)")

if __name__ == "__main__":
    main()