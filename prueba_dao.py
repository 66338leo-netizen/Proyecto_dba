"""Prueba de ProductoDAO / UsuarioDAO fuera de Flask (Fase 2C).
Uso:  python prueba_dao.py"""
from modelo.dao.producto_dao import ProductoDAO
from modelo.dao.usuario_dao import UsuarioDAO

dao = ProductoDAO()

print("\n== Lista inicial ==")
for p in dao.consultar():
    print(p)

print("\n== Insertar ==")
print(dao.insertar("TST001", "Producto de prueba", "pieza", 10.50, 5))
print("\n== Insertar clave repetida (no debe guardar) ==")
print(dao.insertar("TST001", "Duplicado", "pieza", 1, 1))
print("\n== Insertar con campo vacío (no debe guardar) ==")
print(dao.insertar("", "Sin clave", "pieza", 1, 1))
print("\n== Modificar ==")
print(dao.modificar("TST001", "Producto modificado", "caja", 99.99, 7))
print("\n== Buscar ==")
print(dao.buscar("TST001"))
print("\n== Eliminar ==")
print(dao.eliminar("TST001"))
print("\n== Buscar eliminado ==")
print(dao.buscar("TST001"))

print("\n== Login ==")
u = UsuarioDAO()
print("Correcto:  ", u.validar("alumno", "clave123"))   # usuario creado en pgAdmin (guía)
print("Incorrecto:", u.validar("alumno", "incorrecta"))  # debe imprimir None
