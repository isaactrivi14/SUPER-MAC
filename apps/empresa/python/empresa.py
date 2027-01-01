"""Primera rebanada Empresa y Finanzas para LUCIUS.

Modelo local, coste cero, solo biblioteca estándar. Sin facturación
electrónica ni declaraciones DIAN: eso no se promete ni se simula.
Dinero en centavos enteros para evitar errores de coma flotante.
"""
from __future__ import annotations
import csv, io, sqlite3
from dataclasses import dataclass

SCHEMA = """
CREATE TABLE IF NOT EXISTS clientes(id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, contacto TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS proveedores(id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, contacto TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS productos(id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, precio_centavos INTEGER NOT NULL CHECK(precio_centavos>=0), stock INTEGER NOT NULL DEFAULT 0 CHECK(stock>=0));
CREATE TABLE IF NOT EXISTS cotizaciones(id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id), total_centavos INTEGER NOT NULL, convertida INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS cotizacion_lineas(cotizacion_id INTEGER NOT NULL, producto_id INTEGER NOT NULL, cantidad INTEGER NOT NULL CHECK(cantidad>0), precio_centavos INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS movimientos(id INTEGER PRIMARY KEY, producto_id INTEGER NOT NULL, delta INTEGER NOT NULL, motivo TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cuentas(id INTEGER PRIMARY KEY, tipo TEXT NOT NULL CHECK(tipo IN ('cobrar','pagar')), contraparte TEXT NOT NULL, concepto TEXT NOT NULL, monto_centavos INTEGER NOT NULL CHECK(monto_centavos>0), abonado_centavos INTEGER NOT NULL DEFAULT 0 CHECK(abonado_centavos>=0), vencimiento TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS caja(id INTEGER PRIMARY KEY, tipo TEXT NOT NULL CHECK(tipo IN ('ingreso','gasto')), concepto TEXT NOT NULL, monto_centavos INTEGER NOT NULL CHECK(monto_centavos>0), fecha TEXT NOT NULL DEFAULT (date('now')));
"""

@dataclass
class Empresa:
    db: sqlite3.Connection
    @classmethod
    def abrir(cls, ruta=":memory:"):
        db = sqlite3.connect(ruta); db.executescript(SCHEMA); return cls(db)
    def _add(self, sql, p):
        cur = self.db.execute(sql, p); self.db.commit(); return cur.lastrowid
    def cliente(self, nombre, contacto=""): return self._add("INSERT INTO clientes(nombre,contacto) VALUES(?,?)", (nombre, contacto))
    def proveedor(self, nombre, contacto=""): return self._add("INSERT INTO proveedores(nombre,contacto) VALUES(?,?)", (nombre, contacto))
    def producto(self, nombre, precio_centavos, stock=0): return self._add("INSERT INTO productos(nombre,precio_centavos,stock) VALUES(?,?,?)", (nombre, precio_centavos, stock))
    def cotizar(self, cliente_id, lineas):
        total = 0; detalle = []
        for producto_id, cantidad in lineas:
            if cantidad <= 0: raise ValueError("cantidad debe ser positiva")
            row = self.db.execute("SELECT precio_centavos FROM productos WHERE id=?", (producto_id,)).fetchone()
            if not row: raise ValueError(f"producto {producto_id} no existe")
            total += row[0] * cantidad; detalle.append((producto_id, cantidad, row[0]))
        cid = self._add("INSERT INTO cotizaciones(cliente_id,total_centavos) VALUES(?,?)", (cliente_id, total))
        self.db.executemany("INSERT INTO cotizacion_lineas VALUES(?,?,?,?)", [(cid, *d) for d in detalle]); self.db.commit()
        return cid, total
    def convertir_cotizacion(self, cotizacion_id, fecha=None, vencimiento=None):
        """Convierte una cotización en venta: sale inventario y nace cuenta por cobrar.
        Todo o nada: si falta stock o ya fue convertida, no cambia nada."""
        row = self.db.execute("SELECT cliente_id,total_centavos,convertida FROM cotizaciones WHERE id=?", (cotizacion_id,)).fetchone()
        if not row: raise ValueError(f"cotización {cotizacion_id} no existe")
        if row[2]: raise ValueError("cotización ya convertida")
        filas = self.db.execute("SELECT producto_id,cantidad FROM cotizacion_lineas WHERE cotizacion_id=?", (cotizacion_id,)).fetchall()
        # Atomicidad: agregar lineas duplicadas del mismo producto antes
        # de validar; validar linea a linea dejaba mutacion parcial
        # (stock 3 con lineas 2+2 pasaba cada una y fallaba la segunda).
        agregado = {}
        for producto_id, cantidad in filas:
            agregado[producto_id] = agregado.get(producto_id, 0) + cantidad
        lineas = sorted(agregado.items())
        for producto_id, cantidad in lineas:
            stock = self.db.execute("SELECT stock FROM productos WHERE id=?", (producto_id,)).fetchone()[0]
            if stock < cantidad: raise ValueError("stock insuficiente para convertir")
        from datetime import date as _d, timedelta
        fecha = fecha or _d.today().isoformat(); vencimiento = vencimiento or (_d.fromisoformat(fecha)+timedelta(days=30)).isoformat()
        cliente = self.db.execute("SELECT nombre FROM clientes WHERE id=?", (row[0],)).fetchone()[0]
        for producto_id, cantidad in lineas:
            self.mover_inventario(producto_id, -cantidad, f"venta cotización {cotizacion_id}")
        cuenta_id = self.cuenta("cobrar", cliente, f"cotización {cotizacion_id}", row[1], vencimiento)
        self.db.execute("UPDATE cotizaciones SET convertida=1 WHERE id=?", (cotizacion_id,)); self.db.commit()
        return cuenta_id
    def mover_inventario(self, producto_id, delta, motivo):
        row = self.db.execute("SELECT stock FROM productos WHERE id=?", (producto_id,)).fetchone()
        if not row: raise ValueError(f"producto {producto_id} no existe")
        nuevo = row[0] + delta
        if nuevo < 0: raise ValueError("stock insuficiente")
        self.db.execute("UPDATE productos SET stock=? WHERE id=?", (nuevo, producto_id))
        self._add("INSERT INTO movimientos(producto_id,delta,motivo) VALUES(?,?,?)", (producto_id, delta, motivo))
        return nuevo
    def registrar_caja(self, tipo, concepto, monto_centavos, fecha=None):
        if tipo not in ("ingreso", "gasto"): raise ValueError("tipo debe ser ingreso o gasto")
        if fecha is None:
            from datetime import date; fecha = date.today().isoformat()
        from datetime import date as _d
        try: _d.fromisoformat(fecha)
        except ValueError: raise ValueError("fecha debe ser AAAA-MM-DD")
        return self._add("INSERT INTO caja(tipo,concepto,monto_centavos,fecha) VALUES(?,?,?,?)", (tipo, concepto, monto_centavos, fecha))
    def informe_flujo(self, desde, hasta):
        """Ingresos, gastos y neto en centavos entre fechas ISO, inclusive."""
        from datetime import date as _d
        try: d, h = _d.fromisoformat(desde), _d.fromisoformat(hasta)
        except ValueError: raise ValueError("fechas deben ser AAAA-MM-DD")
        if d > h: raise ValueError("desde no puede ser posterior a hasta")
        q = "SELECT COALESCE(SUM(monto_centavos),0) FROM caja WHERE tipo=? AND fecha BETWEEN ? AND ?"
        ingresos = self.db.execute(q, ("ingreso", desde, hasta)).fetchone()[0]
        gastos = self.db.execute(q, ("gasto", desde, hasta)).fetchone()[0]
        return {"desde": desde, "hasta": hasta, "ingresos_centavos": ingresos, "gastos_centavos": gastos, "neto_centavos": ingresos - gastos}
    def cuenta(self, tipo, contraparte, concepto, monto_centavos, vencimiento):
        if tipo not in ("cobrar", "pagar"): raise ValueError("tipo debe ser cobrar o pagar")
        from datetime import date as _d
        try: _d.fromisoformat(vencimiento)
        except ValueError: raise ValueError("vencimiento debe ser AAAA-MM-DD")
        return self._add("INSERT INTO cuentas(tipo,contraparte,concepto,monto_centavos,vencimiento) VALUES(?,?,?,?,?)", (tipo, contraparte, concepto, monto_centavos, vencimiento))
    def abonar(self, cuenta_id, monto_centavos):
        row = self.db.execute("SELECT monto_centavos, abonado_centavos FROM cuentas WHERE id=?", (cuenta_id,)).fetchone()
        if not row: raise ValueError(f"cuenta {cuenta_id} no existe")
        if monto_centavos <= 0: raise ValueError("abono debe ser positivo")
        nuevo = row[1] + monto_centavos
        if nuevo > row[0]: raise ValueError("abono supera el saldo")
        self.db.execute("UPDATE cuentas SET abonado_centavos=? WHERE id=?", (nuevo, cuenta_id)); self.db.commit()
        return row[0] - nuevo
    def cartera(self, hoy=None):
        from datetime import date as _d
        hoy = hoy or _d.today().isoformat()
        filas = self.db.execute("SELECT id,tipo,contraparte,concepto,monto_centavos,abonado_centavos,vencimiento FROM cuentas WHERE abonado_centavos < monto_centavos ORDER BY vencimiento,id").fetchall()
        return [{"id": f[0], "tipo": f[1], "contraparte": f[2], "concepto": f[3], "saldo_centavos": f[4]-f[5], "vencimiento": f[6], "vencida": f[6] < hoy} for f in filas]
    def reposicion(self, ventas_por_producto, dias_cobertura=7):
        """Cantidad sugerida para cubrir dias_cobertura segun rotacion diaria."""
        salida = []
        for prod in self.db.execute("SELECT nombre, stock FROM productos ORDER BY nombre"):
            diarias = ventas_por_producto.get(prod[0], 0)
            sugerido = max(0, diarias * dias_cobertura - prod[1])
            if sugerido > 0:
                salida.append({"producto": prod[0], "stock": prod[1],
                               "sugerido": sugerido})
        return salida
    def plata_dormida(self, ventas_por_producto):
        """Productos con stock y cero rotacion, valor inmovilizado."""
        salida = []
        for nombre, precio, stock in self.db.execute(
                "SELECT nombre, precio_centavos, stock FROM productos ORDER BY nombre"):
            if stock > 0 and ventas_por_producto.get(nombre, 0) == 0:
                salida.append({"producto": nombre, "stock": stock,
                               "valor_centavos": precio * stock})
        return sorted(salida, key=lambda x: -x["valor_centavos"])
    def cierre_caja(self, fecha, contado_centavos):
        """Descuadre del dia: flujo neto contra lo contado."""
        esperado = self.informe_flujo(fecha, fecha)["neto_centavos"]
        descuadre = contado_centavos - esperado
        # Explicacion: movimientos del dia cuyo monto coincide con el
        # descuadre (posible omision o duplicado), con su evidencia.
        candidatos = []
        if descuadre != 0:
            for tipo, concepto, monto in self.db.execute(
                    "SELECT tipo, concepto, monto_centavos FROM caja WHERE fecha=?", (fecha,)):
                firmado = monto if tipo == "ingreso" else -monto
                if abs(firmado) == abs(descuadre):
                    candidatos.append({"tipo": tipo, "concepto": concepto,
                                       "monto_centavos": monto,
                                       "hipotesis": "omision_o_duplicado"})
        return {"fecha": fecha, "esperado_centavos": esperado,
                "contado_centavos": contado_centavos,
                "descuadre_centavos": descuadre,
                "explicaciones": candidatos[:3]}
    def lista_cobro(self, hoy=None):
        """Cuentas por cobrar abiertas ordenadas para cobrar hoy:
        primero vencidas con abonos previos (pagan), luego vencidas sin
        abonos, luego por vencer; dentro de cada grupo, mayor saldo."""
        abiertas = [c for c in self.cartera(hoy) if c["tipo"] == "cobrar"]
        def grupo(c):
            abonado = c["saldo_centavos"] < self.db.execute(
                "SELECT monto_centavos FROM cuentas WHERE id=?", (c["id"],)).fetchone()[0]
            if c["vencida"] and abonado: return 0
            if c["vencida"]: return 1
            return 2
        return sorted(abiertas, key=lambda c: (grupo(c), -c["saldo_centavos"], c["vencimiento"]))
    def resumen(self, hoy=None, umbral_stock=5):
        """Tablero de una mirada, solo desde datos guardados."""
        from datetime import date as _d
        hoy = hoy or _d.today().isoformat()
        cartera = self.cartera(hoy)
        cobrar = sum(c["saldo_centavos"] for c in cartera if c["tipo"]=="cobrar")
        pagar = sum(c["saldo_centavos"] for c in cartera if c["tipo"]=="pagar")
        vencidas = [c for c in cartera if c["vencida"]]
        bajo = self.db.execute("SELECT id,nombre,stock FROM productos WHERE stock<=? ORDER BY stock,id", (umbral_stock,)).fetchall()
        return {"hoy": hoy, "por_cobrar_centavos": cobrar, "por_pagar_centavos": pagar,
                "vencidas": len(vencidas), "balance_centavos": self.balance_centavos(),
                "stock_bajo": [{"id": b[0], "nombre": b[1], "stock": b[2]} for b in bajo]}
    def buscar(self, texto):
        """Busca clientes, proveedores y productos por nombre, sin distinguir mayúsculas."""
        patron = f"%{texto}%"
        out = {}
        for tabla in ("clientes", "proveedores", "productos"):
            out[tabla] = self.db.execute(f"SELECT id,nombre FROM {tabla} WHERE nombre LIKE ? COLLATE NOCASE ORDER BY nombre", (patron,)).fetchall()
        return out
    def balance_centavos(self):
        i = self.db.execute("SELECT COALESCE(SUM(monto_centavos),0) FROM caja WHERE tipo='ingreso'").fetchone()[0]
        g = self.db.execute("SELECT COALESCE(SUM(monto_centavos),0) FROM caja WHERE tipo='gasto'").fetchone()[0]
        return i - g
    def exportar_csv(self, tabla):
        if tabla not in ("clientes","proveedores","productos","cotizaciones","movimientos","caja","cuentas"): raise ValueError("tabla no exportable")
        cur = self.db.execute(f"SELECT * FROM {tabla} ORDER BY id")
        out = io.StringIO(); w = csv.writer(out)
        w.writerow([d[0] for d in cur.description]); w.writerows(cur.fetchall())
        return out.getvalue()

def respaldar(origen, destino):
    """Copia consistente de la base local; no sobrescribe un respaldo existente."""
    import os
    if os.path.exists(destino): raise ValueError("el destino ya existe; no sobrescribo respaldos")
    src = sqlite3.connect(origen); dst = sqlite3.connect(destino)
    try:
        src.backup(dst)
        ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
        if ok != "ok": raise ValueError(f"respaldo no íntegro: {ok}")
    finally:
        dst.close(); src.close()
    return destino

def restaurar(respaldo, destino):
    """Restaura tras verificar integridad; no sobrescribe la base destino."""
    import os
    if os.path.exists(destino): raise ValueError("el destino ya existe; no sobrescribo la base")
    src = sqlite3.connect(respaldo)
    try:
        ok = src.execute("PRAGMA integrity_check").fetchone()[0]
        if ok != "ok": raise ValueError(f"respaldo no íntegro: {ok}")
        dst = sqlite3.connect(destino)
        try: src.backup(dst)
        finally: dst.close()
    finally: src.close()
    return destino


def importar_productos_csv(empresa, texto):
    """Importa productos desde CSV con cabecera nombre,precio_centavos,stock.
    Valida todo antes de insertar: si una fila falla, no entra ninguna."""
    filas = list(csv.DictReader(io.StringIO(texto)))
    if not filas or set(filas[0]) < {"nombre", "precio_centavos", "stock"}:
        raise ValueError("CSV debe tener cabecera nombre,precio_centavos,stock")
    limpias = []
    for i, f in enumerate(filas, start=2):
        try:
            nombre = f["nombre"].strip(); precio = int(f["precio_centavos"]); stock = int(f["stock"] or 0)
        except (ValueError, AttributeError):
            raise ValueError(f"fila {i} inválida")
        if not nombre or precio < 0 or stock < 0: raise ValueError(f"fila {i} inválida")
        limpias.append((nombre, precio, stock))
    ids = [empresa.producto(*x) for x in limpias]
    return ids
