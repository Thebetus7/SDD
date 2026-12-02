# Doc-Deploy: Documentación operativa de despliegue o distribución

Leer `.sdd/core.md`, planes, configuración, scripts, empaquetado e infraestructura
existentes. Este comando genera documentación; no despliega, firma ni publica por sí mismo.

## Descubrimiento y decisiones

Identificar plataforma (Web/servidor o Nativo/CLI/SDK), runtime/SO destino,
build/compilación cruzada, servicios, puertos, almacenamiento remoto o local,
migraciones, variables requeridas, firma de código/notarización, proveedor o canal de
distribución y CI/CD. Citar archivos y comandos verificados. Preguntar solo decisiones
de proveedor, tienda, firma, presupuesto, región o dominio que falten y condicionen la
guía. No inventar precios, IPs, certificados, servicios ni comandos exitosos. Se
permite una guía DRAFT con pendientes identificados.

Adaptar pasos al modelo de entrega real:
- **Web / Servicios**: hosting estático, PaaS, serverless, contenedores o VPS (Docker,
  SSH, proxy, certificados TLS y firewall solo cuando apliquen).
- **Software Nativo / CLI / SDK**: toolchain, firma y notarización, instaladores o
  paquetes (`MSIX`, `DMG`, `AppImage`/`deb`, `APK`/`IPA`, registro de paquetes),
  auto-actualización y migración/respaldo de datos locales entre versiones instaladas.

No introducir infraestructura ni pasos ajenos al proyecto para completar una plantilla.

## Suite documental

Generar en una carpeta acordada y enlazar sus pasos:

1. 00_RESUMEN_GENERAL.md: arquitectura real, plataforma destino, prerrequisitos, riesgos y estado.
2. 01_CONFIGURAR_PROYECTO.md: build/compilación, configuración y variables sin secretos.
3. 02_CREAR_INFRAESTRUCTURA.md: recursos en la nube o canales de distribución/tiendas; N/A justificado si ya existen.
4. 03_INSTALAR_HERRAMIENTAS.md: toolchains, SDKs, firma o CLI necesarias y versiones verificables.
5. 04_DESPLEGAR_Y_VERIFICAR.md: procedimiento de despliegue o empaquetado/firma/distribución, salud, integración y persistencia.
6. 05_ACTUALIZAR_PRODUCCION.md: actualización o nueva versión, backup, migración remota o local incremental y rollback.
7. 06_APAGAR_Y_REACTIVAR.md: ciclo de vida, retirada de versión/servicio, recuperación y costes residuales documentados; si no aplican o no se verifican precios, indicarlo.
8. 07_FLUJO_VISUAL_DESPLIEGUE.html: opcional, solicitado o útil para el equipo.
   Autocontenido, accesible, con navegación, copiado de comandos y progreso local.

Por paso: propósito, entorno de ejecución, ruta, comando exacto, resultado esperado,
comprobación observable y recuperación. Distinguir «salida esperada» de «resultado
observado». No presentar zero-downtime como garantía sin arquitectura que lo soporte.

No copiar valores de secretos. Usar placeholders inequívocos como <TU_DOMINIO> y
explicar dónde obtener/configurar cada uno. Las cuentas y fixtures de prueba no se
habilitan en producción. Los ejemplos no deben conceder accesos administrativos
públicos por defecto. Si hay HTML, derivarlo del mismo contenido estructurado o
verificar su correspondencia para evitar guías divergentes.

## Cierre

Registrar qué pasos se verificaron y cuáles requieren un entorno externo. Cambios
de código/infraestructura necesarios se llevan a plan/tareas y ejecución. Publicar
solo según la autorización del usuario y la política del proyecto.
