# Fichas ampliadas del directorio

Revisión de fuentes: 30 de noviembre de 2026. Se incorporan seis lugares reconocidos para ampliar las páginas individuales, búsquedas, favoritos y destinos del planificador. La selección no es un ranking de afluencia: las fuentes no ofrecen una medición comparable y actual de todos los lugares.

| Ficha | Fuente principal del nombre, descripción y dirección |
| --- | --- |
| Catedral de Huancayo | [Inventario turístico MINCETUR, ficha 321](https://consultasenlinea.mincetur.gob.pe/fichaInventario/index.aspx?cod_Ficha=321) |
| Capilla de La Merced | [Inventario turístico MINCETUR, ficha 704](https://consultasenlinea.mincetur.gob.pe/fichaInventario/index.aspx?cod_Ficha=704) |
| Torre Torre | [Inventario turístico MINCETUR, ficha 795](https://consultasenlinea.mincetur.gob.pe/fichaInventario/index.aspx?cod_Ficha=795) |
| Feria Dominical de Huancayo | [Inventario turístico MINCETUR, ficha 793](https://consultasenlinea.mincetur.gob.pe/fichaInventario/index.aspx?cod_Ficha=793) |
| Mercado Modelo de Huancayo | [Asociación de comerciantes del Mercado Modelo](https://mmh.org.pe/) |
| Universidad Nacional del Centro del Perú | [Sitio institucional UNCP](https://uncp.edu.pe/) |

Las coordenadas son referencias del lugar o del área, **no puntos de acceso accesible levantados en campo**. El Mercado Modelo usa la referencia publicada en el [texto de Matemática 4 de MINEDU, p. 197](https://repositorio.minedu.gob.pe/bitstream/handle/20.500.12799/12634/Texto%20de%20Matem%C3%A1tica%204.pdf?isAllowed=y&sequence=1). Las restantes referencias cartográficas se contrastaron con las coordenadas públicas de [Catedral](https://es.wikipedia.org/wiki/Catedral_de_Huancayo), [La Merced](https://es.wikipedia.org/wiki/Iglesia_de_La_Merced_de_Huancayo), [Torre Torre](https://es.wikipedia.org/wiki/Torre_Torre), [Feria Dominical](https://es.wikipedia.org/wiki/Feria_Dominical_de_Huancayo) y [UNCP](https://es.wikipedia.org/wiki/Universidad_Nacional_del_Centro_del_Per%C3%BA). Estas referencias secundarias no sustituyen una inspección de accesibilidad.

Las fichas se guardan como lugares reales (`is_demo=false`) con `verified_at` vacío y sin asignar facilidades. No se publican horarios ni niveles de accesibilidad sin confirmación. Se conservan las nueve fichas anteriores, incluidas las dos identificadas como ficticias, para mantener sus favoritos, reseñas y referencias.

La ampliación se aplica durante el inicio dentro de la transacción de inicialización, tanto en SQL Server como en las pruebas SQLite. La marca `public-places-2026-11` evita repeticiones; una ficha con el mismo nombre normalizado y distrito se respeta aunque esté archivada. Los reinicios no sobrescriben cambios del administrador ni recrean fichas borradas después de aplicar esta ampliación.
