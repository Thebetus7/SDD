# Extended: Dirección visual y experiencia de producto

Lee `.sdd/core.md`. Esta guía complementa especificación y planificación cuando
hay interfaz. No añade roles, autenticación, notificaciones ni funciones sin
necesidad aceptada. Las decisiones del proyecto prevalecen sobre los perfiles.

## 1. Reconocimiento y dirección visual

Inspeccionar diseño existente, marca, audiencia, plataforma, assets y referencias.
Elegir o proponer una dirección concreta: por ejemplo, herramienta operativa de
alta densidad, producto editorial o experiencia de consumo. Registrar por qué
sirve a la tarea del usuario. Evitar plantillas genéricas aplicadas por defecto.

Definir jerarquía tipográfica, escala de espaciado, ancho/composición, paleta
semántica, bordes, estados de controles e iconografía. Reutilizar componentes y
tokens existentes. Tema claro/oscuro, modales, tablas y barras de navegación son
opciones de diseño, no obligaciones universales.

## 2. Criterios de interacción

- Formularios breves pueden usar modal/diálogo; flujos largos o con navegación propia
  pueden usar página, ventana, panel o pasos. Justificar la elección.
- Listados necesitan acciones descubribles, filtros útiles y adaptación de tamaño:
  responsive en web, redimensionado/DPI en escritorio o disposición móvil nativa.
- Estados de carga, vacío, error, éxito, permisos (incluyendo permisos del SO) y
  offline cuando aplique deben ser legibles y coherentes.
- Teclado, atajos de plataforma, orden de foco, foco visible, etiquetas, contraste y
  avisos accesibles (ARIA en web; UIA/VoiceOver/TalkBack en nativo). No depender
  solo del color ni de iconos sin nombre accesible.
- Recuperación de fallos, reintento seguro y conservación de datos cuando aplique.
- Texto breve y útil, datos realistas y formatos coherentes con el dominio.

## 3. Integración de punta a punta

Por acción visible, enlazar RF/SC, operación/endpoint/IPC o comando de dominio,
permisos efectivos, validación, respuesta/DTO, persistencia y estado de UI. Ocultar
un botón no implementa seguridad. No dar por finalizada una vista con arrays ficticios
si requiere datos reales. Fixtures y mocks pertenecen a desarrollo/pruebas y deben
identificarse.

Usuarios/seeders solo si hacen falta; usar credenciales locales configurables,
entornos desechables y guardas que impidan habilitar cuentas de prueba en
producción. Nunca incluir contraseñas compartidas como configuración de despliegue.

## 4. Validación visual durante ejecución

Abrir la aplicación renderizada en su plataforma destino con datos representativos y
estados críticos del flujo:
- **Web**: revisar al menos un viewport móvil y uno de escritorio definidos en el plan.
- **Nativo (Desktop/Móvil)**: revisar en ventana/emulador/dispositivo real con
  redimensionado, escala/DPI y orientación aplicables.

Capturar evidencia visual cuando la herramienta esté disponible. Comprobar jerarquía,
alineación, legibilidad, overflow/recortes, navegación, teclado y consistencia contra
la dirección acordada; corregir y repetir los casos afectados. Una captura bonita no
demuestra integración.

Si no hay navegador, entorno gráfico ni dispositivo/emulador disponible, registrar
NOT_RUN y la revisión pendiente; no afirmar que la UI está validada. La verificación
visual requiere juicio además de tests.

## 5. Documentación de uso

Actualizar `docs/operations-guide.md` cuando cambie una operación de usuario:
propósito, actores, flujo, resultados, errores y recuperación. Enlazar a las
especificaciones sin duplicarlas. No incluir detalles internos que no ayuden al
usuario a completar su tarea.
