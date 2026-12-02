# SDD-Plan-Tecnico: Diseño técnico y de producto integrado

Alias: `/sdd-planning`. Leer `.sdd/core.md`, constitución, spec APPROVED, baseline,
ADRs y código relacionado. Si una entrada es ambigua, registrar el problema y
resolverlo en su origen. No escribir código de producción en esta fase.

## Razonamiento técnico autónomo

Diseñar contratos, integridad referencial, transacciones, concurrencia, idempotencia,
validación en límites, errores tipados, timeouts y liberación de recursos según el
riesgo y el perfil de plataforma (Web, Nativo Desktop/Móvil, CLI/Servicio, Librería
o Híbrido). En software nativo o concurrente, contemplar hilos/*event loop*, IPC/FFI,
permisos del SO, ciclo de vida del proceso, almacenamiento seguro local y migración
incremental de datos entre versiones instaladas.

Reutilizar la arquitectura existente cuando satisfaga los requisitos. Elegir detalles
reversibles sin preguntar; consultar cambios materiales de stack, contratos, costes
o arquitectura que no estén autorizados. No imponer capas, repositorios o componentes
diminutos que el proyecto no necesita.

## Modelado visual (criterio de diagramas)

No incluir diagramas de clases en `spec.md`. En `plan.md`, usar diagramas Mermaid
únicamente cuando aclaren estructura o flujo mejor que una lista de archivos o tabla:

- **Diagrama de clases (`classDiagram`)**: incluir en `## 1` solo cuando exista un
  modelo OOP rico (más de 3 clases con herencia, composición, interfaces o patrones
  como Strategy/Adapter/State) o exigencia explícita del proyecto/ADR; omitirlo en
  CRUD simples, scripts o UI funcional por componentes/hooks.
- **Diagrama ER (`erDiagram`)**: preferible en `## 3` cuando haya varias entidades o
  tablas con claves foráneas y cardinalidades no triviales.
- **Secuencia o flujo (`sequenceDiagram`/`flowchart`)**: en `## 5` cuando haya IPC,
  concurrencia, integraciones externas o transiciones complejas.

## Diseño visual cuando exista UI

Inspeccionar el sistema de diseño, pantallas existentes, assets y referencias del
usuario. Aplicar `/extended` como guía de diseño; sus perfiles estéticos son
opcionales. Definir una dirección visual concreta antes de planificar componentes:
jerarquía, tipografía, espaciado, paleta/tokens, composición y densidad. Si no hay
referencias, proponer una dirección coherente con el producto; solo consultar
preferencias que cambien materialmente el resultado.

No considerar «tabla + modal + tema oscuro» un diseño terminado. Elegir patrones
según longitud y complejidad del flujo, plataforma (web o nativa), dispositivo,
accesibilidad y contexto. Planificar contenido y datos realistas, navegación,
foco/teclado (o atajos/permisos del SO y DPI en nativo), responsive/redimensionado y
estados de carga, vacío, error, éxito, offline y cambios no guardados. Las
ilustraciones o animaciones deben servir al producto, no encubrir flujos incompletos.

## Contrato de docs/specs/XX-feature/plan.md

```markdown
# Plan: Nombre
Status: DRAFT
Version: 1
Spec-SHA256: pendiente
Constitution-SHA256: pendiente
Depends-Modules: —

## 1. Arquitectura y decisiones
PLAN-01..., alternativas, razones, compatibilidad, ADRs y `classDiagram` solo si cumple el criterio OOP.
## 2. Alcance físico de cambios
Rutas previstas CREATE/MODIFY/DELETE, componentes reutilizados y dependencias.
Helpers/tests internos pueden añadirse con justificación sin rediseñar el sistema.
## 3. Persistencia, concurrencia e integraciones
Esquema real (o ER si aplica), migraciones remotas o locales entre versiones, transacciones, hilos/ciclo de vida, recursos y rollback.
## 4. Contratos e interfaces
Por operación o frontera (HTTP/RPC, IPC/FFI, comando CLI o API pública): entrada/salida tipada, validación, permisos, resultado, error observable, consumidor (UI web/nativa, CLI o módulo) y efecto persistente. Sin interfaz visual: indicarlo.
## 5. Flujos y estados
Secuencia de punta a punta y errores; rutas/pantallas, historial, retorno, ciclo de vida del SO y enlaces directos.
## 6. Diseño visual e interacción
Referencias, dirección visual, tokens, composición, responsive o redimensionado/DPI, accesibilidad (web o nativa), contenido representativo y matriz de estados. Sin UI: No aplica.
## 7. Vertical slices
Cada slice entrega un resultado verificable integrado (dominio, persistencia/efectos e interfaz o salida cuando apliquen). Evitar implementar primero todas las capas aisladas.
## 8. Verificación
Comandos reales, escenarios RF/RB/SC, contratos/integración, fixtures, timeouts, verificación en plataforma destino (navegador por viewports en Web; ventana/emulador/dispositivo/DPI o CLI en Nativo) y criterios de aceptación.
## 9. Trazabilidad y riesgos
RF/RB/SC → PLAN. Decisiones pendientes, límites y observabilidad.
```

## Aprobación y vinculación

Verificar trazabilidad, viabilidad y contratos de integración contra el repositorio.
Aprobar solo sin decisiones de impacto pendientes. Marcar APPROVED y ejecutar:

```bash
python3 .sdd/tools/sdd_validate.py bind docs/specs/XX-feature --artifact plan
```

El comando registra hashes de las entradas actuales (incluyendo módulos declarados en
`Depends-Modules`); ejecutarlo solo después de la revisión. Una entrada modificada
exige nueva revisión y vinculación. Continuar con `/sdd-task` si procede según la
autorización existente.
