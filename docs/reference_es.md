# Referencia de RegionCast

La referencia completa. Para saber qué hace el mod y cómo instalarlo, está el [README](../README_es.md).

## Cómo funciona

- Un tile del mapa mide 512 por 512 bloques. Un region file mide 512 por 512 bloques. Así que un
  tile **es** una región, sin conversión en ninguna parte, y el mapa se dibuja con los chunks que
  tu cliente ya tiene.
- Los colores salen de un **ledger**, no de comparar los dos archivos. Comparar no funciona: la
  copia se lleva una fecha nueva, y el mirror reescribe sus propios region files en cuanto alguien
  camina por ahí. El ledger anota la fecha que tenía el archivo del *origen* al copiarlo, y compara
  las fechas futuras del origen contra esa.
- La copia ocurre **durante el apagado**. Un mod vive dentro del proceso de Minecraft, así que no
  puede parar el servidor, copiar y arrancarlo de nuevo: se estaría matando a mitad del trabajo. Lo
  que sí puede es copiar en `SERVER_STOPPED`, cuando el mundo ya está guardado y todos los region
  files cerrados, pero la JVM sigue viva. Algo de fuera vuelve a arrancar el servidor (ver
  [reiniciar después](#reiniciar-después)).
- Antes de copiar se le manda `save-off` y `save-all flush` al servidor de origen por RCON, y
  `save-on` al terminar, con reintentos, porque dejar el servidor de otro sin guardar es peor que
  cualquier cosa que este mod intentara hacer.

## Chunks

Si te acercás lo suficiente, la rejilla pasa de regiones a chunks y el click elige un chunk suelto.
Sin botón de modo: a ese zoom una región es más ancha que la pantalla, y alejado un chunk es un
píxel, así que el gesto solo puede significar una cosa en cada momento.

Los chunks sueltos se copian distinto a las regiones enteras. Una región es una copia de archivo.
Un chunk se saca del region file del origen y se escribe dentro del nuestro, usando el `RegionFile`
del propio Minecraft, así que el resultado es byte por byte lo que habría escrito el juego. Lo que
ganás con eso es traerte una construcción sin los 512 bloques de terreno con los que comparte
archivo.

Lo que cuesta:

- **La luz y todo lo que cruza un borde de chunk** llega a medias hasta que el juego lo recalcula.
  Lo hace, pero se ve un momento, sobre todo en cuevas.
- **Más lento por bloque**: cada chunk se descomprime y se recomprime, y el region file del origen
  se copia antes a una carpeta de trabajo (`RegionFile` insiste en abrir su archivo en escritura, y
  el origen se supone montado en solo lectura). Siguen siendo segundos, no minutos.
- **El origen solo tiene fecha por region file entero**, así que un chunk solo se puede juzgar
  contra eso. Un cambio en cualquier parte de una región marca como desactualizados todos los
  chunks que sacaste de ella, hasta los que nadie tocó. Se equivoca hacia el lado que te dice que
  mires.

Los chunks copiados se pintan verdes, rojos cuando el origen sigue adelante, dorados mientras están
en cola.

## Backups

Cada actualización aparta los region files que va a reemplazar. Las últimas **3** se pueden
deshacer, y las más viejas se borran solas.

Un backup es una *actualización*, no una región: hacés click en unas cuantas regiones, le das a
Update, y más tarde decidís que esa tanda entera fue un error. Restaurar devuelve los archivos con
sus fechas originales y rebobina el ledger con ellos, así las regiones restauradas vuelven a
figurar como desactualizadas en vez de decir que coinciden con un origen con el que ya no
coinciden.

```
/rc backups          lista lo que se puede deshacer
/rc restore          devuelve la más reciente
/rc restore 2        devuelve la segunda más reciente
```

Restaurar toma el mismo camino que una actualización: se arma, el servidor reinicia, y los
archivos vuelven a su sitio con el mundo cerrado.

Dos cosas que conviene saber:

- **El disco.** Una tanda de 60 regiones cuesta más o menos lo que pesan esas 60 regiones, unos
  400 MB en un mundo con movimiento. Tres de esas pasan del giga. Mirá que tengas sitio, o bajá
  `backup_keep`.
- **Restaurar no hace backup de lo que sobreescribe.** Lo que tira una restauración es la copia que
  RegionCast trajo del origen, y es justo lo único de todo esto que siempre podés volver a traer
  dándole a Update.

## Instalación en detalle

Usá el jar correspondiente a **1.21 / 1.21.1** o **26.3**, junto con Fabric API para esa versión. Minecraft 26.3 necesita Java 25 y Fabric Loader 0.19.5 o superior; 1.21 necesita Java 21.

Conservá `config/regioncast.properties`, los datos de sincronización del mundo, los backups y la caché del mapa. La cola y los registros de copia se mantienen al reiniciar; la actualización no copia regiones automáticamente.

**Hacé visible el mundo de origen** para el servidor destino, en solo lectura. En Linux, un bind
mount al lado de la carpeta del mundo:

```bash
mount --bind -o ro /ruta/al/mundo/origen /ruta/al/mirror/smp_world
```

Metelo en `/etc/fstab` con `nofail` para que un origen ausente nunca impida arrancar el servidor.
RegionCast nunca escribe en el origen, pero montarlo en solo lectura significa que un bug de este
mod tampoco podría.

**Arrancá el servidor una vez.** Escribe `config/regioncast.properties`:

```properties
# ruta a la carpeta del mundo del que copiar, relativa a la del mundo o absoluta
source_world=../../smp_world

# el RCON del servidor de origen, para el save-off antes y el save-on después
rcon_host=
rcon_port=25575
rcon_password=

# nivel de operador necesario para abrir el mapa y encolar regiones
permission_level=3

# no dejar actualizar si hay otros jugadores conectados aquí
require_empty=false

# cuántas actualizaciones se pueden deshacer, 0 para no hacer backup nunca
backup_keep=3
backup_dir=../regioncast-backups
```

> El config va en la carpeta de config de **mods** del servidor destino. Si usás MCDReforged con
> `working_directory: server`, eso es `server/config/`, no el `config/` de MCDR que está al lado.

## Reiniciar después

El mod para el servidor para copiar, y escribe una última línea al salir:

```
[RegionCast] RESTART_REQUESTED
```

Cualquier cosa que vigile esa línea puede volver a arrancar el servidor. En [`mcdr/`](../mcdr/) hay un
plugin de [MCDReforged](https://github.com/MCDReforged/MCDReforged) listo: copiá
`regioncast_restart.py` a tu carpeta `plugins/` de MCDR.

> Si usás MCDReforged, lo necesitás. Cuando el proceso del servidor termina por su cuenta, MCDR se
> apaga con él, y dentro de un container eso se lleva el container entero por delante. El plugin
> cancela eso en cuanto ve el marcador, que es mientras el servidor todavía se está apagando: para
> cuando corre `on_server_stop` la decisión ya está tomada.

## Errores comunes

- **No verifiques una copia comparando md5 entre los dos mundos.** Es exactamente la comparación
  que el ledger existe para evitar, y te va a decir que fallaron regiones que no fallaron: en el
  origen se sigue jugando, y el mirror reescribe su propia copia en cuanto se cargan esos chunks.
  Verificá por la línea de log de cada región (`copied 3 deleted 0`) y con `/rc scan`.
- **No copies el jar encima del servidor corriendo.** Java carga las clases de forma perezosa, así
  que reemplazar el jar por debajo de un servidor vivo hace que cualquier clase que todavía no
  hiciera falta ya no se pueda leer nunca. Pará el servidor, reemplazá el jar, arrancá.
- **Los mapas del Nether se ven como un techo gris** si los dibujás de arriba abajo. RegionCast
  arranca el escaneo a tu propia Y en las dimensiones con techo, y redibuja cuando te movés más de
  8 bloques en vertical.
