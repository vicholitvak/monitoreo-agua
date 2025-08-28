#!/usr/bin/env python3
"""
Script para encontrar Python y agregarlo al PATH automáticamente
Ejecutar con: py fix_python_path.py
"""

import os
import sys
import subprocess
import winreg

def find_python_installations():
    """Buscar todas las instalaciones de Python"""
    python_paths = []
    
    # Rutas comunes donde puede estar Python
    common_paths = [
        f"C:\\Users\\{os.getenv('USERNAME')}\\AppData\\Local\\Programs\\Python",
        "C:\\Python*",
        f"C:\\Users\\{os.getenv('USERNAME')}\\AppData\\Local\\Microsoft\\WindowsApps",
        "C:\\Program Files\\Python*",
        "C:\\Program Files (x86)\\Python*"
    ]
    
    # Buscar en el registro de Windows
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Python\PythonCore")
        i = 0
        while True:
            try:
                version = winreg.EnumKey(key, i)
                version_key = winreg.OpenKey(key, f"{version}\\InstallPath")
                install_path = winreg.QueryValue(version_key, "")
                if install_path and os.path.exists(install_path):
                    python_paths.append(install_path)
                winreg.CloseKey(version_key)
                i += 1
            except WindowsError:
                break
        winreg.CloseKey(key)
    except:
        pass
    
    # Buscar por archivos python.exe
    for drive in ['C:', 'D:']:
        if os.path.exists(drive):
            for root, dirs, files in os.walk(drive + '\\'):
                if 'python.exe' in files and 'Python' in root:
                    python_paths.append(root)
                    break  # Solo el primer nivel para evitar muchos resultados
    
    return list(set(python_paths))  # Eliminar duplicados

def add_to_path(python_path):
    """Agregar Python al PATH del usuario"""
    scripts_path = os.path.join(python_path, 'Scripts')
    
    # Obtener PATH actual
    current_path = os.getenv('PATH', '')
    
    # Verificar si ya está en PATH
    if python_path in current_path and scripts_path in current_path:
        print(f"✅ Python ya está en PATH: {python_path}")
        return True
    
    # Agregar al PATH
    new_path = f"{current_path};{python_path};{scripts_path}"
    
    try:
        # Método 1: Variable de entorno temporal
        os.environ['PATH'] = new_path
        
        # Método 2: Registro de Windows (permanente)
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, 
            'Environment', 
            0, 
            winreg.KEY_SET_VALUE
        )
        winreg.SetValueEx(key, 'PATH', 0, winreg.REG_EXPAND_SZ, new_path)
        winreg.CloseKey(key)
        
        print(f"✅ Python agregado al PATH: {python_path}")
        print(f"✅ Scripts agregado al PATH: {scripts_path}")
        return True
        
    except Exception as e:
        print(f"❌ Error agregando al PATH: {e}")
        return False

def test_python():
    """Probar que Python funciona"""
    try:
        result = subprocess.run(['python', '--version'], 
                               capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Python funciona: {result.stdout.strip()}")
            return True
    except:
        pass
    
    try:
        result = subprocess.run(['py', '--version'], 
                               capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Python Launcher funciona: {result.stdout.strip()}")
            return True
    except:
        pass
    
    print("❌ Python no responde")
    return False

def main():
    print("🔍 Buscando instalaciones de Python...")
    
    # Buscar Python
    python_paths = find_python_installations()
    
    if not python_paths:
        print("❌ No se encontraron instalaciones de Python")
        print("   Descarga Python desde: https://python.org/downloads/")
        return
    
    print(f"🐍 Encontradas {len(python_paths)} instalación(es):")
    for i, path in enumerate(python_paths):
        print(f"   {i+1}. {path}")
    
    # Usar la instalación más reciente (última en la lista)
    selected_path = python_paths[-1]
    print(f"\n🎯 Usando: {selected_path}")
    
    # Agregar al PATH
    success = add_to_path(selected_path)
    
    if success:
        print("\n🎉 PATH actualizado correctamente!")
        print("   Reinicia PowerShell y prueba: python --version")
        
        # Crear script de prueba
        test_script = '''
import sys
print(f"Python {sys.version}")
print(f"Ejecutable: {sys.executable}")
print("✅ Python está funcionando correctamente!")
'''
        with open('test_python.py', 'w') as f:
            f.write(test_script)
        
        print(f"   Script de prueba creado: test_python.py")
    else:
        print("\n❌ No se pudo actualizar el PATH automáticamente")
        print(f"   Agrega manualmente estas rutas al PATH:")
        print(f"   - {selected_path}")
        print(f"   - {os.path.join(selected_path, 'Scripts')}")

if __name__ == "__main__":
    main()