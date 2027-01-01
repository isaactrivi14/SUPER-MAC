//! Núcleo de Empresa y Finanzas en Rust, misma especificación que la versión Python.
//! Dinero en centavos enteros. Sin facturación electrónica ni DIAN.
use std::collections::HashMap;

#[derive(Debug, Clone, PartialEq)]
pub struct Producto {
    pub nombre: String,
    pub precio_centavos: i64,
    pub stock: i64,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Cuenta {
    pub tercero: String,
    pub total_centavos: i64,
    pub abonado_centavos: i64,
    pub vence: String,
}
impl Cuenta {
    pub fn saldo(&self) -> i64 {
        self.total_centavos - self.abonado_centavos
    }
    pub fn vencida(&self, hoy: &str) -> bool {
        self.saldo() > 0 && self.vence.as_str() < hoy
    }
}

#[derive(Default)]
pub struct Empresa {
    pub clientes: Vec<String>,
    pub proveedores: Vec<String>,
    pub productos: HashMap<String, Producto>,
    pub balance_centavos: i64,
    pub por_cobrar: Vec<Cuenta>,
    pub por_pagar: Vec<Cuenta>,
    pub movimientos: Vec<(String, bool, i64)>,
    pub convertidas: Vec<usize>,
}

impl Empresa {
    pub fn new() -> Self {
        Self::default()
    }
    pub fn cliente(&mut self, nombre: &str) {
        self.clientes.push(nombre.to_string());
    }
    pub fn proveedor(&mut self, nombre: &str) {
        self.proveedores.push(nombre.to_string());
    }
    pub fn producto(
        &mut self,
        nombre: &str,
        precio_centavos: i64,
        stock: i64,
    ) -> Result<(), String> {
        if precio_centavos < 0 || stock < 0 {
            return Err("precio y stock no pueden ser negativos".into());
        }
        self.productos.insert(
            nombre.to_string(),
            Producto {
                nombre: nombre.to_string(),
                precio_centavos,
                stock,
            },
        );
        Ok(())
    }
    pub fn cotizacion_total(&self, lineas: &[(&str, i64)]) -> Result<i64, String> {
        let mut total = 0i64;
        for (nombre, cantidad) in lineas {
            if *cantidad <= 0 {
                return Err("cantidad debe ser positiva".into());
            }
            let p = self
                .productos
                .get(*nombre)
                .ok_or_else(|| format!("producto no existe: {nombre}"))?;
            total += p.precio_centavos * cantidad;
        }
        Ok(total)
    }
    pub fn mover_inventario(&mut self, nombre: &str, delta: i64) -> Result<i64, String> {
        let p = self
            .productos
            .get_mut(nombre)
            .ok_or_else(|| format!("producto no existe: {nombre}"))?;
        if p.stock + delta < 0 {
            return Err("stock no puede quedar negativo".into());
        }
        p.stock += delta;
        Ok(p.stock)
    }
    pub fn caja(&mut self, ingreso: bool, centavos: i64) -> Result<i64, String> {
        if centavos <= 0 {
            return Err("monto debe ser positivo".into());
        }
        self.balance_centavos += if ingreso { centavos } else { -centavos };
        Ok(self.balance_centavos)
    }
    pub fn cuenta(
        &mut self,
        cobrar: bool,
        tercero: &str,
        total_centavos: i64,
        vence: &str,
    ) -> Result<usize, String> {
        if total_centavos <= 0 {
            return Err("total debe ser positivo".into());
        }
        let lista = if cobrar {
            &mut self.por_cobrar
        } else {
            &mut self.por_pagar
        };
        lista.push(Cuenta {
            tercero: tercero.to_string(),
            total_centavos,
            abonado_centavos: 0,
            vence: vence.to_string(),
        });
        Ok(lista.len() - 1)
    }
    pub fn abonar(&mut self, cobrar: bool, indice: usize, centavos: i64) -> Result<i64, String> {
        let lista = if cobrar {
            &mut self.por_cobrar
        } else {
            &mut self.por_pagar
        };
        let c = lista.get_mut(indice).ok_or("cuenta no existe")?;
        if centavos <= 0 || centavos > c.saldo() {
            return Err("abono fuera del saldo".into());
        }
        c.abonado_centavos += centavos;
        Ok(c.saldo())
    }
    pub fn caja_fecha(&mut self, fecha: &str, ingreso: bool, centavos: i64) -> Result<i64, String> {
        let b = self.caja(ingreso, centavos)?;
        self.movimientos
            .push((fecha.to_string(), ingreso, centavos));
        Ok(b)
    }
    pub fn flujo(&self, desde: &str, hasta: &str) -> Result<(i64, i64, i64), String> {
        if desde > hasta {
            return Err("periodo invertido".into());
        }
        let mut ingresos = 0;
        let mut gastos = 0;
        for (fecha, ingreso, centavos) in &self.movimientos {
            if fecha.as_str() >= desde && fecha.as_str() <= hasta {
                if *ingreso {
                    ingresos += centavos;
                } else {
                    gastos += centavos;
                }
            }
        }
        Ok((ingresos, gastos, ingresos - gastos))
    }
    pub fn convertir_venta(
        &mut self,
        id_cotizacion: usize,
        cliente: &str,
        lineas: &[(&str, i64)],
        vence: &str,
    ) -> Result<i64, String> {
        if self.convertidas.contains(&id_cotizacion) {
            return Err("cotización ya convertida".into());
        }
        let total = self.cotizacion_total(lineas)?;
        // Atomicidad: agregar lineas duplicadas antes de validar/mover.
        let mut agregado: HashMap<&str, i64> = HashMap::new();
        for (nombre, cantidad) in lineas {
            *agregado.entry(*nombre).or_insert(0) += *cantidad;
        }
        for (nombre, cantidad) in &agregado {
            let p = self.productos.get(*nombre).ok_or("producto no existe")?;
            if p.stock < *cantidad {
                return Err("stock insuficiente".into());
            }
        }
        for (nombre, cantidad) in &agregado {
            self.mover_inventario(nombre, -*cantidad)?;
        }
        self.cuenta(true, cliente, total, vence)?;
        self.convertidas.push(id_cotizacion);
        Ok(total)
    }
    pub fn resumen(&self, hoy: &str) -> (i64, i64, usize, i64, usize) {
        let cobrar: i64 = self.por_cobrar.iter().map(|c| c.saldo()).sum();
        let pagar: i64 = self.por_pagar.iter().map(|c| c.saldo()).sum();
        let vencidas = self
            .por_cobrar
            .iter()
            .chain(self.por_pagar.iter())
            .filter(|c| c.vencida(hoy))
            .count();
        let bajo_stock = self.productos.values().filter(|p| p.stock <= 2).count();
        (cobrar, pagar, vencidas, self.balance_centavos, bajo_stock)
    }
    pub fn exportar_producto_csv(&self, nombre: &str) -> Result<String, String> {
        let p = self
            .productos
            .get(nombre)
            .ok_or_else(|| format!("producto no existe: {nombre}"))?;
        Ok(format!("{},{},{}", p.nombre, p.precio_centavos, p.stock))
    }
    pub fn importar_fila_csv(fila: &str) -> Result<Producto, String> {
        let partes: Vec<&str> = fila.split(',').collect();
        if partes.len() != 3 {
            return Err("fila CSV inválida".into());
        }
        let precio: i64 = partes[1].trim().parse().map_err(|_| "precio inválido")?;
        let stock: i64 = partes[2].trim().parse().map_err(|_| "stock inválido")?;
        if partes[0].trim().is_empty() || precio < 0 || stock < 0 {
            return Err("fila CSV inválida".into());
        }
        Ok(Producto {
            nombre: partes[0].trim().to_string(),
            precio_centavos: precio,
            stock,
        })
    }
    pub fn importar_productos_csv(texto: &str) -> Result<Vec<Producto>, String> {
        // CSV canonico en las tres vias: cabecera exacta obligatoria.
        let mut lineas = texto.lines().filter(|l| !l.trim().is_empty());
        match lineas.next() {
            Some(cabecera) if cabecera.trim() == "nombre,precio_centavos,stock" => {}
            _ => return Err("CSV debe tener cabecera nombre,precio_centavos,stock".into()),
        }
        lineas.map(Self::importar_fila_csv).collect()
    }
    pub fn stock_bajo(&self, umbral: i64) -> Vec<&str> {
        let mut v: Vec<&str> = self
            .productos
            .values()
            .filter(|p| p.stock <= umbral)
            .map(|p| p.nombre.as_str())
            .collect();
        v.sort();
        v
    }
    pub fn cartera_abierta(&self, cobrar: bool) -> Vec<&Cuenta> {
        let lista = if cobrar {
            &self.por_cobrar
        } else {
            &self.por_pagar
        };
        let mut v: Vec<&Cuenta> = lista.iter().filter(|c| c.saldo() > 0).collect();
        v.sort_by(|a, b| a.vence.cmp(&b.vence));
        v
    }
    pub fn sugerido_reposicion(stock: u64, ventas_diarias: u64, dias: u64) -> u64 {
        (ventas_diarias * dias).saturating_sub(stock)
    }
    pub fn valor_dormido(precio_centavos: u64, stock: u64, ventas_diarias: u64) -> u64 {
        if stock > 0 && ventas_diarias == 0 {
            precio_centavos * stock
        } else {
            0
        }
    }
    pub fn descuadre_caja(esperado_centavos: i64, contado_centavos: i64) -> i64 {
        contado_centavos - esperado_centavos
    }
    pub fn coincide_descuadre(monto_centavos: u64, descuadre_centavos: i64) -> bool {
        descuadre_centavos != 0 && monto_centavos as i64 == descuadre_centavos.abs()
    }
    pub fn lista_cobro(&self, hoy: &str) -> Vec<&Cuenta> {
        let mut v: Vec<&Cuenta> = self.por_cobrar.iter().filter(|c| c.saldo() > 0).collect();
        let grupo = |c: &Cuenta| {
            if c.vencida(hoy) && c.abonado_centavos > 0 {
                0
            } else if c.vencida(hoy) {
                1
            } else {
                2
            }
        };
        v.sort_by(|a, b| grupo(a).cmp(&grupo(b)).then(b.saldo().cmp(&a.saldo())));
        v
    }
    pub fn buscar<'a>(&'a self, texto: &str) -> (Vec<&'a str>, Vec<&'a str>, Vec<&'a str>) {
        let t = texto.to_lowercase();
        let filtra = |v: &'a Vec<String>| -> Vec<&'a str> {
            v.iter()
                .filter(|n| n.to_lowercase().contains(&t))
                .map(|n| n.as_str())
                .collect()
        };
        let mut productos: Vec<&str> = self
            .productos
            .keys()
            .filter(|n| n.to_lowercase().contains(&t))
            .map(|n| n.as_str())
            .collect();
        productos.sort();
        (filtra(&self.clientes), filtra(&self.proveedores), productos)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn cotizacion_e_inventario() {
        let mut e = Empresa::new();
        e.producto("Mesa", 150_000, 3).unwrap();
        assert_eq!(e.cotizacion_total(&[("Mesa", 2)]).unwrap(), 300_000);
        assert!(e.cotizacion_total(&[("Mesa", 0)]).is_err());
        assert!(e.mover_inventario("Mesa", -4).is_err());
        assert_eq!(e.mover_inventario("Mesa", -2).unwrap(), 1);
    }
    #[test]
    fn caja_y_cartera() {
        let mut e = Empresa::new();
        e.caja(true, 500_000).unwrap();
        assert_eq!(e.caja(false, 100_000).unwrap(), 400_000);
        let i = e.cuenta(true, "Tienda Sol", 300_000, "2026-12-01").unwrap();
        assert_eq!(e.abonar(true, i, 100_000).unwrap(), 200_000);
        assert!(e.abonar(true, i, 200_001).is_err());
        assert!(e.por_cobrar[i].vencida("2026-12-30"));
    }
    #[test]
    fn flujo_conversion_y_resumen() {
        let mut e = Empresa::new();
        e.producto("Mesa", 150_000, 3).unwrap();
        e.caja_fecha("2026-12-05", true, 500_000).unwrap();
        e.caja_fecha("2026-12-20", false, 100_000).unwrap();
        e.caja_fecha("2027-01-05", true, 900_000).unwrap();
        assert_eq!(
            e.flujo("2026-12-01", "2026-12-31").unwrap(),
            (500_000, 100_000, 400_000)
        );
        assert!(e.flujo("2026-12-31", "2026-12-01").is_err());
        assert_eq!(
            e.convertir_venta(1, "Tienda Sol", &[("Mesa", 2)], "2027-01-15")
                .unwrap(),
            300_000
        );
        assert!(e
            .convertir_venta(1, "Tienda Sol", &[("Mesa", 1)], "2027-01-15")
            .is_err());
        assert_eq!(e.productos["Mesa"].stock, 1);
        let (cobrar, _pagar, _vencidas, balance, bajo) = e.resumen("2026-12-30");
        assert_eq!(cobrar, 300_000);
        assert_eq!(balance, 1_300_000);
        assert_eq!(bajo, 1);
    }
    #[test]
    fn csv_importar_exportar() {
        let p = Empresa::importar_fila_csv("Mesa,150000,3").unwrap();
        assert_eq!(p.precio_centavos, 150_000);
        assert!(Empresa::importar_fila_csv("Mesa,abc,3").is_err());
        let mut e = Empresa::new();
        e.producto("Mesa", 150_000, 3).unwrap();
        assert_eq!(e.exportar_producto_csv("Mesa").unwrap(), "Mesa,150000,3");
    }
    #[test]
    fn stock_bajo_y_cartera_abierta() {
        let mut e = Empresa::new();
        e.producto("Mesa", 150_000, 1).unwrap();
        e.producto("Silla", 50_000, 9).unwrap();
        assert_eq!(e.stock_bajo(2), vec!["Mesa"]);
        e.cuenta(true, "B", 50_000, "2027-01-15").unwrap();
        e.cuenta(true, "A", 300_000, "2026-12-01").unwrap();
        let abiertas = e.cartera_abierta(true);
        assert_eq!(abiertas.len(), 2);
        assert_eq!(abiertas[0].tercero, "A");
    }
    #[test]
    fn explicacion_descuadre() {
        assert!(Empresa::coincide_descuadre(5_000, -5_000));
        assert!(!Empresa::coincide_descuadre(3_000, -5_000));
        assert!(!Empresa::coincide_descuadre(0, 0));
    }
    #[test]
    fn reposicion_dormida_y_cierre() {
        assert_eq!(Empresa::sugerido_reposicion(2, 3, 7), 19);
        assert_eq!(Empresa::sugerido_reposicion(50, 3, 7), 0);
        assert_eq!(Empresa::valor_dormido(150_000, 4, 0), 600_000);
        assert_eq!(Empresa::valor_dormido(150_000, 4, 2), 0);
        assert_eq!(Empresa::descuadre_caja(500_000, 495_000), -5_000);
    }
    #[test]
    fn lista_cobro_priorizada() {
        let mut e = Empresa::new();
        e.cuenta(true, "Sin abonos", 500_000, "2026-12-01").unwrap();
        let b = e.cuenta(true, "Abona", 300_000, "2026-12-01").unwrap();
        e.abonar(true, b, 100_000).unwrap();
        e.cuenta(true, "Por vencer", 900_000, "2027-01-15").unwrap();
        let lista = e.lista_cobro("2026-12-30");
        assert_eq!(lista[0].tercero, "Abona");
        assert_eq!(lista[1].tercero, "Sin abonos");
        assert_eq!(lista[2].tercero, "Por vencer");
    }
    #[test]
    fn buscar_tres_tablas() {
        let mut e = Empresa::new();
        e.cliente("Tienda Sol");
        e.proveedor("Soluciones SA");
        e.producto("Parasol", 5_000, 2).unwrap();
        let (c, p, pr) = e.buscar("sol");
        assert_eq!(c, vec!["Tienda Sol"]);
        assert_eq!(p, vec!["Soluciones SA"]);
        assert_eq!(pr, vec!["Parasol"]);
    }

    #[test]
    fn fixture_compartido_y_atomicidad() {
        let fixture = include_str!("../../fixtures/casos.txt");
        let valor = |clave: &str| -> &str {
            fixture
                .lines()
                .find_map(|l| l.strip_prefix(&format!("{clave}=")))
                .unwrap()
        };
        let precio: i64 = valor("precio_centavos").parse().unwrap();
        let mut e = Empresa::new();
        e.cliente("Tienda Sol");
        e.proveedor("Soluciones SA");
        e.producto("Mesa", precio, 3).unwrap();
        e.producto("Parasol", 5_000, 2).unwrap();
        assert_eq!(
            e.cotizacion_total(&[("Mesa", 2)]).unwrap(),
            valor("total_centavos").parse::<i64>().unwrap()
        );
        let (c, p, pr) = e.buscar(valor("busqueda_texto"));
        assert_eq!(
            c.len() + p.len() + pr.len(),
            valor("busqueda_esperados").parse::<usize>().unwrap()
        );
        let csv = format!("{}\n{}", valor("csv_cabecera"), valor("csv_fila"));
        assert_eq!(Empresa::importar_productos_csv(&csv).unwrap().len(), 1);
        assert!(Empresa::importar_productos_csv(valor("csv_fila")).is_err());
        // Atomicidad: stock 3, lineas duplicadas 2+2, sin mutacion parcial.
        assert!(e
            .convertir_venta(7, "Tienda Sol", &[("Mesa", 2), ("Mesa", 2)], "2027-01-15")
            .is_err());
        assert_eq!(e.productos["Mesa"].stock, 3);
        assert!(e.por_cobrar.is_empty());
        assert!(!e.convertidas.contains(&7));
    }
}
