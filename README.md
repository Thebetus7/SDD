# SDD Universal — Grupo 17 SW2-26-2

Miniframework de **Spec-Driven Development** para convertir una intención en
requisitos verificables, diseño, tareas e implementación integrada. Incluye
inferencia proactiva, revisión funcional, dirección visual y un verificador de
progreso. Las instrucciones guían al agente; las pruebas y controles del entorno
aportan comprobaciones reales.

## IDEs Disponibles

- **Antigravity**
- **Cursor**
- **VS Code / Copilot**
- **OpenCode / Continue**
- **Codex CLI (OpenAI)**
- **Claude Code**

## Instalación

Requiere **Python 3.9+**, Git Bash/Bash con curl o PowerShell. No usa paquetes Python
externos. Ejecutar desde la raíz del proyecto donde quieras habilitar la metodología SDD.

### Linux / macOS / Windows Git Bash:

```bash
curl -fsSL https://raw.githubusercontent.com/Thebetus7/SW2-G17-SDD-26-2/main/install.sh | bash
```

### Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/Thebetus7/SW2-G17-SDD-26-2/main/install.ps1 | iex
```

Al ejecutar, aparece un **menú interactivo**: muévete con ↑/↓, confirma con Enter y
usa `q` para cancelar. En terminales sin soporte de cursor se muestra una lista
numerada. Los clientes disponibles son:
`antigravity`, `cursor`, `opencode`, `continue`, `vscode` (o `copilot`),
`codex` (o `codex-cli`), `claude` o `all` (instala para todos). OpenCode y Continue tienen
adaptadores separados. La instalación genera archivos; la compatibilidad del
cliente debe comprobarse con la versión que uses.

Para especificar el IDE directamente sin menú interactivo:

```bash
curl -fsSL https://raw.githubusercontent.com/Thebetus7/SW2-G17-SDD-26-2/main/install.sh | bash -s -- cursor
```

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/Thebetus7/SW2-G17-SDD-26-2/main/install.ps1))) -Target cursor
```


## Qué se instala

```text
MI-PROYECTO/
├── AGENTS.md                   # Mapa breve; se conserva el contenido propio
├── .sdd/
│   ├── core.md                 # Reglas compartidas y matriz de autonomía
│   ├── catalog.json            # Comandos disponibles
│   ├── workflows/              # Procedimientos leídos bajo demanda
│   ├── tools/sdd_validate.py    # Validador sin dependencias externas
│   └── backups/                # Copias previas, si hubo cambios
└── docs/                       # Creado durante los workflows, no por instalar
    ├── constitution.md
    └── specs/01-feature/
        ├── spec.md
        ├── plan.md
        └── tasks.md
```

Cada cliente recibe adaptadores breves que apuntan a `.sdd/workflows/`. Las reglas
persistentes no contienen el manual entero ni activan todos los workflows por un
glob universal. Versionar `.sdd/core.md`, `.sdd/catalog.json`, `.sdd/workflows/` y
`.sdd/tools/` en el proyecto destino para compartir la misma versión. Excluir
`.sdd/backups/`, que puede contener configuración previa del equipo. hola

## Flujo de trabajo

Solo `/sdd-execution` modifica código de producto. El resto de comandos inspeccionan
el proyecto y escriben documentos de gobernanza, diseño o evidencia. La ruta es
secuencial: cada comando indica qué debe estar escrito antes de ejecutarlo y qué
produce. Los pasos marcados **opcional** no bloquean la siguiente fase.

```mermaid
flowchart LR
    A[1 sdd-init] --> C[3 constitution-trial]
    B[2 sdd-adopt] --> S[4 spec-assisted]
    C --> S
    S --> Q[5 spec-clarify]
    Q --> P[6 plan-tecnico]
    P --> T[7 task]
    T --> E[8 execution]
    E --> I[9 spec-anchored]
    I --> Q
```

**Orden:**

- Proyecto nuevo: 1 → 3 → 4 → 5 → 6 → 7 → 8.
- Proyecto existente: 2 → 4 → 5 → 6 → 7 → 8.
- Cambio de contrato tras implementar: 9 → 5 → 6 → 7 → 8.
- Pasos 10 y 11: apoyo opcional, en cualquier momento.

### Fase 1 · Preparación

#### 1. `/sdd-init` — Gobernanza y mapa del proyecto

Habilita SDD en un proyecto nuevo y deja un mapa breve con los comandos reales de
desarrollo.

- **Requiere escrito:** nada de SDD. Solo el repositorio (README, `AGENTS.md`,
  scripts y stack).
- **Escribe:** una sección SDD en `AGENTS.md`. No genera código de producto.
- **Siguiente:** `/sdd-constitution-trial`.

#### 2. `/sdd-adopt` — Alternativa para código existente

Documenta el sistema heredado sin reescribirlo y deja una baseline verificable.

- **Requiere escrito:** código, configuración y scripts existentes.
- **Escribe:** `AGENTS.md`, `docs/constitution.md` y `docs/specs/00-baseline/`
  (arquitectura, datos, contratos, flujos y deuda técnica).
- **No escribe:** código ni ejecuta migraciones.
- **Siguiente:** `/sdd-spec-assisted` para módulos nuevos o `/sdd-spec-anchored`
  para evoluciones.

#### 3. `/sdd-constitution-trial` — Visión e invariantes globales

Fija misión, actores, reglas transversales y decisiones que ningún módulo puede
contradecir.

- **Requiere escrito:** contexto del producto y la constitución previa, si existe.
- **Escribe:** `docs/constitution.md` (`DRAFT`, `NEEDS_CLARIFICATION` o
  `APPROVED`); puede ajustar el mapa de `AGENTS.md`.
- **No escribe:** código ni módulos vacíos.
- **Siguiente:** `/sdd-spec-assisted`.

### Fase 2 · Definición

#### 4. `/sdd-spec-assisted` — Especificar el módulo

Convierte una intención en requisitos verificables con inferencia proactiva.

- **Requiere escrito:** misión del módulo y constitución. No exige un spec previo.
- **Escribe:** `docs/specs/XX-feature/spec.md` con `Status: IN_REVIEW`. Un borrador
  con pendientes es válido.
- **No escribe:** plan, tareas ni código.
- **Siguiente:** `/sdd-spec-clarify`.

#### 5. `/sdd-spec-clarify` — Aprobar la especificación

Audita ambigüedades y es el único comando que aprueba la spec.

- **Requiere escrito:** `spec.md` existente (idealmente `IN_REVIEW`).
- **Escribe:** hallazgos en `spec.md` y el cambio a `Status: APPROVED` o
  `NEEDS_CLARIFICATION` si hay bloqueos.
- **No escribe:** arquitectura, tareas ni código.
- **Siguiente:** `/sdd-plan-tecnico`.

### Fase 3 · Diseño

#### 6. `/sdd-plan-tecnico` — Diseño técnico y visual

Define arquitectura, contratos, persistencia, integración y dirección visual del
módulo. `/sdd-planning` es un alias; no es un paso adicional.

- **Requiere escrito:** spec `APPROVED` y constitución.
- **Escribe:** `plan.md` con `Status: APPROVED` y registra los hashes con
  `bind --artifact plan`.
- **No escribe:** código de producción.
- **Siguiente:** `/sdd-task`.

### Fase 4 · Ejecución

#### 7. `/sdd-task` — Backlog y tablero

Descompone el plan aprobado en tareas por flujo, con dependencias y verificación.

- **Requiere escrito:** `plan.md` aprobado y vinculado con sus entradas actuales.
- **Escribe:** `tasks.md`; después ejecuta `bind --artifact tasks`, `progress` y
  `check`.
- **No escribe:** código de producto.
- **Siguiente:** `/sdd-execution`.

#### 8. `/sdd-execution` — Implementar y evidenciar

Único comando que modifica código. Implementa tarea por tarea, verifica y registra
evidencia.

- **Requiere escrito:** `spec.md`, `plan.md` y `tasks.md` aprobados, vinculados y
  con `check` en verde.
- **Escribe:** código, configuración y pruebas del alcance, más el estado y la
  evidencia en `tasks.md`.
- **Si cambia el contrato:** detente y usa `/sdd-spec-anchored`.

### Fase 5 · Evolución

#### 9. `/sdd-spec-anchored` — Cambios con análisis de impacto

Evoluciona un módulo existente sin romper contratos ni evidencia previa.

- **Requiere escrito:** constitución y tríada del módulo (`spec.md`, `plan.md`,
  `tasks.md`).
- **Escribe:** `spec.md` en `IN_REVIEW`, actualiza `plan.md` y añade tareas o
  requisitos afectados.
- **No implementa:** devuelve a `/sdd-execution` cuando el usuario ya autorizó.
- **Vuelve a:** `/sdd-spec-clarify` antes de rediseñar el contrato modificado.

### Fase 6 · Apoyo

#### 10. `/extended` — Dirección visual y experiencia · **opcional**

Guía para definir diseño, accesibilidad y validación visual cuando hay interfaz.

- **Requiere escrito:** constitución y el módulo en definición o diseño.
- **No escribe:** requisitos ni código. Aplica sus criterios dentro de
  `/sdd-spec-assisted` y `/sdd-plan-tecnico`.
- **Puede escribir:** `docs/operations-guide.md` si cambia una operación de usuario.

#### 11. `/doc-deploy` — Documentación de despliegue · **opcional**

Genera la guía operativa de la infraestructura real.

- **Requiere escrito:** plan, configuración, scripts y empaquetado existentes.
- **Escribe:** la suite de documentos de despliegue (`00_RESUMEN_GENERAL.md` a
  `06_APAGAR_Y_REACTIVAR.md`, más `07_FLUJO_VISUAL_DESPLIEGUE.html` opcional).
- **Alcance:** no despliega, firma ni publica; solo documenta.

Los cambios pequeños usan documentos compactos y pueden recorrer fases en una
misma sesión. Los críticos agregan análisis de seguridad, compatibilidad,
concurrencia y recuperación. Los gates no obligan a pedir permiso por acciones ya
autorizadas.

Ejemplo de inicio:

```text
/sdd-spec-assisted Necesito registrar ventas y descontar stock de forma consistente.
Inspecciona el proyecto, deduce consecuencias necesarias y propón las decisiones
de negocio que aún falten. La pantalla debe usar datos reales del backend.
```

## Autonomía con límites claros

| Clase | Acción del agente |
| --- | --- |
| HECHO | Recuperar contexto verificado y aplicarlo |
| DERIVADO | Incorporar consecuencia necesaria con origen y razonamiento |
| TÉCNICO | Resolver detalles reversibles dentro del alcance |
| PROPUESTA | Presentar ampliación o política de negocio para aceptación |
| BLOQUEO | Preguntar solo una decisión de impacto que falte |

La selección asistida conserva las siete dimensiones de inferencia (incluyendo modelo
de dominio, relaciones y ciclo de vida/CRUD). Las propuestas recomendadas no se
aceptan por defecto. Sin controles interactivos se usan listas numeradas. Los
borradores pueden guardarse con pendientes explícitos.

## Tareas: tablero y registro siempre al principio

Los bloques detallados de `tasks.md` son la única fuente de estado. El script
genera métricas, registro resumido de tareas/evidencia y checklist después del
título. No depende de mantener cuatro listas manuales sincronizadas.

```bash
# Tras revisar/aprobar el plan:
python3 .sdd/tools/sdd_validate.py bind docs/specs/01-feature --artifact plan
# Tras revisar las tareas contra las entradas aprobadas:
python3 .sdd/tools/sdd_validate.py bind docs/specs/01-feature --artifact tasks
# Tras cada cambio de estado o evidencia:
python3 .sdd/tools/sdd_validate.py progress docs/specs/01-feature/tasks.md
# Antes de implementar y cerrar:
python3 .sdd/tools/sdd_validate.py check docs/specs/01-feature
# Verificación estricta (exige RB-* cubiertas y TEST/VERIFY por cada SC):
python3 .sdd/tools/sdd_validate.py check docs/specs/01-feature --strict
```

En Windows puede usarse `py -3` o `python` según la instalación. `progress --check`
comprueba sin escribir. `bind` registra hashes de entradas **después de una revisión**;
no aprueba automáticamente su contenido. `check` detecta cambios posteriores (incluidos
módulos declarados en `Depends-Modules`), referencias desconocidas, `PLAN`/`RF`/`SC`
sin tareas asignadas, IDs duplicados, dependencias inválidas, evidencia incompleta y
tableros desactualizados. Ver [contrato de tareas](templates/sdd-task.md).

COMPLETED requiere PASS, comando, salida 0 y evidencia específica. El verificador
no ejecuta comandos escritos en Markdown, no autentica logs y no sustituye CI ni
revisión humana. El porcentaje cuenta tareas, no calidad ni valor entregado.

## Calidad de interfaz e integración

`/extended` y el plan técnico exigen dirección visual, referencias o criterio de
diseño, tokens, composición, contenido representativo, adaptación a pantalla/DPI y
accesibilidad (web o nativa). Tema oscuro, tablas y modales son opciones, no
obligaciones universales.

La ejecución conecta interfaz o salida (web, nativa o CLI), contrato real, permisos,
dominio y persistencia. Revisa la aplicación en su plataforma destino (navegador
móvil/escritorio o ventana/dispositivo nativo) y sus estados relevantes, con capturas
cuando haya herramientas. Sin navegador, entorno gráfico o dispositivo disponible,
registra NOT_RUN y mantiene pendiente la verificación afectada. Un prompt no garantiza
calidad estética; conviene medirla con las [evaluaciones de uso](docs/EVALUATION.md).

## Actualización desde la versión anterior

`/sdd-spec-assisted` conserva el generador con selección asistida. El generador high se retira.
Los instaladores migran artefactos reconocidos de los clientes seleccionados y
conservan copias; archivos ajenos con esos nombres se mantienen y se avisa. Los
`tasks.md` existentes necesitan una migración revisada al nuevo contrato; no se
reescriben automáticamente. Ver [MIGRATION.md](docs/MIGRATION.md).

## Mantenimiento y fuentes

```bash
python3 -m unittest discover -s tests -v
bash -n install.sh
```

CI configura pruebas en Linux, Windows y macOS. Las pruebas comprueban instalación
y consistencia documental; no ejecutan agentes ni demuestran mejoras estéticas.
[Fuentes y decisiones](docs/DESIGN.md), [evaluación del framework](docs/EVALUATION.md)
y [publicación de un fork](DEPLOY.md).
