"""
Crea usuarios de FADE desde la terminal.

Uso:
    python crear_usuario.py                          # crea el usuario de muestra
    python crear_usuario.py correo@dominio.cl clave  # crea uno personalizado

Correr siempre con el venv activo y parado en la carpeta backend/.
"""
import sys
import auth

# Usuario de muestra por defecto (para empezar a trabajar sin pensar)
EMAIL_MUESTRA = "test@fade.cl"
CLAVE_MUESTRA = "clave123"


def main():
    # Lee email y contraseña de los argumentos, o usa el de muestra
    email = sys.argv[1] if len(sys.argv) > 1 else EMAIL_MUESTRA
    clave = sys.argv[2] if len(sys.argv) > 2 else CLAVE_MUESTRA

    auth.init_db()  # asegura que la tabla exista (crea fade.db si no está)

    try:
        usuario = auth.registrar(email, clave)
        print("\n✅ Usuario creado:")
        print(f"   Correo:     {usuario['email']}")
        print(f"   Contraseña: {clave}")
        print(f"   Voz:        {usuario['voice_id']}")
        print("\nYa puedes iniciar sesión con esas credenciales en la app.\n")
    except ValueError as e:
        # Caso típico: el correo ya existía, o la clave es muy corta
        print(f"\n⚠️  No se creó: {e}")
        if "registrado" in str(e):
            print(f"   El usuario '{email}' ya existe, puedes iniciar sesión directamente.\n")
        else:
            print()


if __name__ == "__main__":
    main()
