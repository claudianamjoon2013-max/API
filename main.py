import requests
from fastapi import FastAPI, HTTPException
from database import crear_tabla, get_connection
from models import Producto

app = FastAPI()

crear_tabla()


def obtener_tasa_dolar():
    try:
        respuesta = requests.get("https://open.er-api.com/v6/latest/USD")
        datos = respuesta.json()
        return datos["rates"]["COP"]
    except Exception:
        return 4000.0  # valor de respaldo si no hay internet


@app.get("/")
def inicio():
    return {"mensaje": "API funcionando correctamente"}


@app.post("/productos")
def crear_producto(producto: Producto):
    tasa = obtener_tasa_dolar()
    producto.precio_usd = round(producto.precio_cop / tasa, 2)

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO productos(referencia, nombre, precio_cop, precio_usd, estado) 
            VALUES (?, ?, ?, ?, ?)
            """,
            (producto.referencia, producto.nombre, producto.precio_cop, producto.precio_usd, producto.estado)
        )
        conn.commit()
        return {"mensaje": "Producto guardado con éxito", "producto": producto}
    finally:
        conn.close()


@app.get("/productos")
def listar():
    conn = get_connection()
    productos = conn.execute("SELECT * FROM productos").fetchall()
    conn.close()
    return [dict(x) for x in productos]


@app.get("/productos/{referencia}")
def obtener_producto(referencia: str):
    conn = get_connection()
    producto = conn.execute("SELECT * FROM productos WHERE referencia = ?", (referencia,)).fetchone()
    conn.close()

    if producto:
        return dict(producto)
    raise HTTPException(status_code=404, detail="El producto no existe")


@app.put("/productos/{referencia}")
def actualizar_producto(referencia: str, producto: Producto):
    conn = get_connection()

    producto_existente = conn.execute("SELECT * FROM productos WHERE referencia = ?", (referencia,)).fetchone()
    if not producto_existente:
        conn.close()
        raise HTTPException(status_code=404, detail="El producto a actualizar no existe")

    tasa = obtener_tasa_dolar()
    producto.precio_usd = round(producto.precio_cop / tasa, 2)

    conn.execute(
        """
        UPDATE productos 
        SET nombre = ?, precio_cop = ?, precio_usd = ?, estado = ?
        WHERE referencia = ?
        """,
        (producto.nombre, producto.precio_cop, producto.precio_usd, producto.estado, referencia)
    )
    conn.commit()
    conn.close()

    return {"mensaje": f"Producto '{referencia}' actualizado correctamente", "producto_actualizado": producto}


@app.delete("/productos/{referencia}")
def eliminar_producto(referencia: str):
    conn = get_connection()
    cursor = conn.execute("DELETE FROM productos WHERE referencia = ?", (referencia,))
    conn.commit()
    filas_eliminadas = cursor.rowcount
    conn.close()

    if filas_eliminadas == 0:
        raise HTTPException(status_code=404, detail="No se encontró el producto para eliminar")

    return {"mensaje": f"Producto '{referencia}' eliminado correctamente"}