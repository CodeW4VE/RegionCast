# RegionCast

[![build](https://github.com/CodeW4VE/RegionCast/actions/workflows/build.yml/badge.svg)](https://github.com/CodeW4VE/RegionCast/actions/workflows/build.yml)
[![license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Minecraft](https://img.shields.io/badge/Minecraft-1.21%2B-brightgreen.svg)](https://fabricmc.net/)

Mantené al día un servidor espejo copiando solo las regiones que cambiaron, elegidas en un mapa.

*[Read in English](README.md)*

![Tres regiones cambiadas a la cola en el mapa y Update; el espejo se reinicia con el pueblo que faltaba](docs/regioncast.gif)

- Un mapa del mundo donde cada casilla es un region file: rojo si cambió desde la última copia,
  azul si nunca se copió, dorado si está en cola. Acercando, elegís chunks sueltos.
- Hacés click en lo que querés, tocás Actualizar, y el servidor reinicia con el terreno, los
  points of interest y las entidades nuevas.
- Las últimas 3 actualizaciones se pueden deshacer.
- Copia unos cientos de MB en vez del mundo entero: en un servidor real solo cambiaron 59 de 1812
  regiones (407 MB de 8 GB) en un día.

Sirve para copias en creativo, mundos de prueba, mundos para renderizar, o para enseñar una base
sin dejar entrar a nadie al servidor de verdad.

## Instalación

- Minecraft 1.21 / 1.21.1, 26.3, 26.4 o 26.4.1, Fabric y [Fabric API](https://modrinth.com/mod/fabric-api).
  Java 21 para 1.21; Java 25 y Fabric Loader 0.19.5+ para 26.3. Usa Loader 0.20.1+ para 26.4 y 26.4.1.
- El jar va en el servidor destino (el mirror). En tu cliente es opcional y agrega el mapa; sin
  él todo funciona por `/rc`.
- El servidor destino tiene que poder leer los archivos del mundo de origen (un VPS o una máquina
  dedicada; los hosts compartidos tipo Aternos no lo permiten). Montalo en solo lectura.
- Recomendado: RCON en el servidor de origen, y algo que reinicie el mirror cuando se pare (viene
  un [plugin de MCDReforged](mcdr/)).

Arrancá el servidor una vez para que se cree `config/regioncast.properties`, y poné `source_world`
y el RCON del origen. El paso a paso está en [Instalación en detalle](docs/reference_es.md#instalación-en-detalle).

## Uso

```
/rc                    abre el mapa, o escribe el estado si no podés abrirlo
/rc map                abre el mapa (necesita el mod cliente)
/rc status             qué está desactualizado, qué hay en cola, qué backups hay
/rc here               encola la región en la que estás parado
/rc here chunk         encola solo el chunk en el que estás parado
/rc add <dim> <x> <z>  encola una por índice, dimensión -1, 0 o 1
/rc scan               relee el origen
/rc list               qué hay en cola
/rc clear              vacía la cola
/rc run                copia todo, y reinicia
/rc backups            lista las actualizaciones que se pueden deshacer
/rc restore [n]        devuelve una, y reinicia
```

En el mapa: click izquierdo encola o desencola, click derecho arrastrando mueve, la rueda hace zoom.
La cola sobrevive a un reinicio.

## Referencia

Todos los comandos, opciones y detalles están en [docs/reference_es.md](docs/reference_es.md).

## Compilar

```bash
./gradlew build
```

Necesita JDK 21. El jar sale en `build/libs/`.

Los paquetes `model` y `sync` no tienen ni una clase de Minecraft, a propósito, así que la copia,
el ledger, la cola, los backups y el protocolo RCON se testean todos contra carpetas temporales en
vez de contra un mundo de 13 GB. La única excepción es `anvil`, que tiene que hablar con el código
de region files de Minecraft, y se testea contra region files de verdad. 125 tests, que corren en
CI en cada push.

## Licencia

MIT. Ver [LICENSE](LICENSE).

Parte de [W4VE](https://github.com/CodeW4VE), Ware 4 Vanilla Experience.
