# Persistencia bsqlite — borrador listo para compilar

Estado el 2026-12-30: firmas verificadas en la skill oficial de Blood
0.0.28 (`pkg.sig`); sintaxis de llamada inferida, sin ejecutar, porque
`blood pkg add bsqlite` falla en el entorno local por certificado y
tiempo de clon. No es evidencia contra Blood.

Verificado: `bsqlite.Database.open_rw(path)`, `exec`, `exec_params`,
`query_params`, `OwnedVal.text/Int`, `RowSet.cell`, cierre con
`Database.close(move db)`, todo `needs { std.sys.Fs } fails { bsqlite.Error }`.
Fuera de ruta: variantes con clave y cripto sin auditar.

Ejemplo de ida y vuelta a compilar en cuanto el paquete entre:

```blood
pub fn guardar_y_leer_producto(ruta: str) -> i64 needs { std.sys.Fs } fails { bsqlite.Error } {
    let db = bsqlite.Database.open_rw(ruta)?
    db.exec("CREATE TABLE IF NOT EXISTS productos (nombre TEXT, precio_centavos INTEGER, stock INTEGER)")?
    db.exec_params(
        "INSERT INTO productos (nombre, precio_centavos, stock) VALUES (?, ?, ?)",
        [bsqlite.OwnedVal.text("Mesa"), bsqlite.OwnedVal.Int(150000), bsqlite.OwnedVal.Int(3)],
    )?
    let filas = db.query_params(
        "SELECT precio_centavos FROM productos WHERE nombre = ?",
        [bsqlite.OwnedVal.text("Mesa")],
    )?
    let precio = match filas.cell(0, 0) {
        .Some(celda) => celda.as_i64() ?? -1
        .None => -1
    }
    bsqlite.Database.close(move db)
    precio
}
```
