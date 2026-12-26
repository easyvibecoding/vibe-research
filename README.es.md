# Vibe Research

[English](README.md) · [繁體中文](README.zh-TW.md) · **Español**

![Vibe Research convierte preguntas en resultados comprobables. El cuaderno conecta una afirmación, su evidencia y la revisión.](docs/assets/cover.svg)

Vibe Research es una herramienta de código abierto en Python para investigar con personas y agentes de programación. Convierte una pregunta en una afirmación acotada, evidencia ligada a una versión y un procedimiento que otra persona puede seguir sin leer la conversación original. Un contraejemplo, un experimento pequeño o una nota pueden ser resultados completos.

## Investigación local primero (beta)

Usa `research.py focus TOPIC` para obtener un contexto acotado y `--query` para localizar intentos previos. `research.py source-cache TOPIC` reutiliza referencias versionadas locales, sin red por defecto. `--fetch` activa explícitamente la descarga de versiones compatibles. No cambia la revisión independiente, la continuación ni la validación de las afirmaciones. [Guía de uso y alcance](docs/local-lookup.md).

## Comprueba un contraejemplo

¿Puede una caché FIFO vacía de dos entradas tener menos fallos que una LRU vacía de la misma capacidad? Con la secuencia **ABACB**, FIFO registra 3 fallos y LRU, 4. Es un contraejemplo dentro del dominio indicado, no una recomendación general de usar FIFO. [Consulta el ejemplo y su alcance.](research/fifo-vs-lru/README.md)

~~~sh
git clone https://github.com/easyvibecoding/vibe-research.git
cd vibe-research
python3 research.py --lang es check fifo-vs-lru
python3 research.py --lang es replay fifo-vs-lru
~~~

El núcleo solo necesita Python 3.10 o posterior. `check` comprueba la estructura, las huellas y las dependencias, no la validez de la conclusión. `replay` muestra el plan sin ejecutarlo. Para código de confianza, sigue [las instrucciones del ejemplo Python](research/fifo-vs-lru/REPLAY.md). O prueba la comprobación de datos que no ejecuta el código del tema: `python3 research.py --lang es replay fifo-lru-shortest --safe`. [Límites de los ejecutores](docs/runners.md).

Crea un tema con `python3 research.py --lang es scaffold mi-tema "¿Qué evidencia cambiaría mi conclusión?"`. Tanto las personas como los agentes siguen [el mismo contrato](AGENTS.md). No se necesita una cuenta de IA ni una clave de API para usar la CLI.

## De la evidencia a un borrador

![Cuatro pasos: delimitar la afirmación, fijar la evidencia, revisarla de forma independiente y preparar un borrador local solo si supera el control.](docs/assets/workflow.svg)

`registry` localiza afirmaciones e `impact` muestra las dependencias. Solo los artículos requieren [una revisión antes del resumen y otra del PDF exacto](docs/paper-review.md), además de la verificación de las afirmaciones. Las notas no añaden estos controles. Lean es opcional y distingue un teorema completo de un lema auxiliar. No se publica ni se envía nada automáticamente.

Después de una interrupción, [`resume`](docs/resume.md) comprueba un punto de reanudación vinculado al contexto. Sin el acuse original de confianza, el efecto externo sigue siendo desconocido.

Esta es la guía inicial en español. Los principales mensajes de la CLI están traducidos. El contrato técnico, los estudios de ejemplo y los diagnósticos detallados siguen en inglés. Los campos JSON, identificadores, huellas y datos no se traducen. [Cobertura y selección de idioma](docs/localization.md)

[Mapa de evidencia](docs/evidence-map.md) · [Revisión y borradores](docs/review-and-release.md) · [Pruebas realizadas](docs/validation-v03.md) · [Cómo contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md) · [MIT](LICENSE)
