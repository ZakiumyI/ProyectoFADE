"""
Gestión del diccionario desde la terminal (a mano).

El diccionario vive en la base (fade.db). Con esto cargas tus conceptos reales
con el estado que corresponda, sin depender de la UI.

Uso (con el venv activo, en backend/):
    python gestionar_diccionario.py listar                 # ver todo
    python gestionar_diccionario.py listar listo           # filtrar por estado
    python gestionar_diccionario.py agregar casa listo      # agregar con estado
    python gestionar_diccionario.py agregar perro           # agregar (queda 'pendiente')
    python gestionar_diccionario.py estado casa en_proceso  # cambiar estado
    python gestionar_diccionario.py eliminar casa           # borrar uno
    python gestionar_diccionario.py vaciar                  # borrar TODO (pide confirmar)

Estados válidos: pendiente | en_proceso | listo

Flujo típico para cargar tus reales desde cero:
    python gestionar_diccionario.py vaciar
    python gestionar_diccionario.py agregar hola listo
    python gestionar_diccionario.py agregar gracias en_proceso
    ...
"""
import sys
import auth
import diccionario

AYUDA = __doc__


def main():
    auth.init_db()
    diccionario.init_db()

    args = sys.argv[1:]
    if not args:
        print(AYUDA)
        return

    cmd = args[0].lower()
    try:
        if cmd == "listar":
            estado = args[1] if len(args) > 1 else None
            conceptos = diccionario.listar(estado)
            print(f"\n{len(conceptos)} concepto(s){' en estado ' + estado if estado else ''}:")
            for c in conceptos:
                print(f"  [{c['estado']:11s}] {c['glosa']}")
            print()

        elif cmd == "agregar":
            if len(args) < 2:
                print("Falta la glosa. Ej: agregar casa listo")
                return
            glosa = args[1]
            estado = args[2] if len(args) > 2 else "pendiente"
            r = diccionario.agregar(glosa, estado=estado)
            print(f"✅ Agregado: '{r['glosa']}' [{r['estado']}]")

        elif cmd == "estado":
            if len(args) < 3:
                print("Uso: estado <glosa> <nuevo_estado>")
                return
            r = diccionario.cambiar_estado_por_glosa(args[1], args[2])
            print(f"✅ '{r['glosa']}' -> [{r['estado']}]")

        elif cmd == "eliminar":
            if len(args) < 2:
                print("Uso: eliminar <glosa>")
                return
            diccionario.eliminar(args[1])
            print(f"🗑️  Eliminado: '{args[1].lower()}'")

        elif cmd == "vaciar":
            confirm = input("⚠️  Esto borra TODOS los conceptos. ¿Seguro? (escribe 'si'): ")
            if confirm.strip().lower() == "si":
                n = diccionario.vaciar()
                print(f"🗑️  {n} concepto(s) borrado(s). La tabla quedó vacía (no se resembrará).")
            else:
                print("Cancelado.")

        else:
            print(f"Comando '{cmd}' no reconocido.\n")
            print(AYUDA)

    except ValueError as e:
        print(f"⚠️  {e}")


if __name__ == "__main__":
    main()
