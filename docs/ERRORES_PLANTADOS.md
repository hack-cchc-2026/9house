# Errores plantados

Seis errores, uno de cada tipo, introducidos a propósito en `data/ifc/demo/` (copia derivada de BIM4LCA, CC BY-SA 4.0). El modelo real ya trae más de mil choques propios; estos seis tienen una historia clara para la demo.

- Declaración (la fuente): `data/errores_plantados.json`.
- Generar la copia: `python scripts/plantar_errores.py` (30 s). Los IFC de demo no van a git.
- Detectar: `python scripts/detectar.py` (unos 3 min; usa `data/ifc/demo/` si tiene IFC).
- Comprobar: `python scripts/verificar_plantados.py` (falla si el motor no encuentra alguno).

Clima no se toca: los seis errores están en arquitectura o estructura.

| # | Tipo | Piso | Elemento (GlobalId) | Qué se cambió | Qué detecta el motor |
| --- | --- | --- | --- | --- | --- |
| 1 | viga_ducto | N3 | `2_Jd4SomH6OAsbdW5OBhqA` (viga) | Se bajó 30 cm | 10 choques con ductos de clima; el mayor, 31,5 cm |
| 2 | losa_sin_pasada | N4 | `1zvGpGHrD39OKKFPhQYWR$` (losa) | Se bajó 15 cm | 10 ductos la cruzan sin pasada; el mayor, 32 cm. Es el primero de su tipo |
| 3 | cielo_bajo_altura | N3 | `1lYeBK2wXA8B6wRKVRIJyA` (cielo) | Se bajó 30 cm | Altura libre de 2,20 m contra el mínimo de 2,35 m. Es el único de su tipo |
| 4 | muro_sobre_pilar | N4 | `2Ps55StZr5yRhh62nE9qKg` (tabique) | Se corrió 2,7 m en planta | Queda sobre 3 pilares; el mayor cruce, 15,8 cm |
| 5 | vano_distinto | N3 | `2VX4BjpeH0owRIy70oVg0O` (ventana) | Ancho de 1,61 a 1,86 m | Arquitectura 1,86 m contra estructura 1,40 m (el proyecto usa 0,21 m de diferencia). Es el primero de su tipo |
| 6 | holgura_mantencion | N4 | `1YfgGcuGj0Au6KRNLwwSen` (viga) | Se bajó hasta quedar a ~5 cm del ducto más cercano | 4 ductos con menos de 10 cm libres; el más cercano, a 2,9 cm |

## Revisión B: el cambio en vivo (fase 5)

El calculista manda: "La viga del eje 3 entre D y E del tercer piso la subimos a 70 centímetros de alto".

- Viga `1LyXKJ$ujBbetSpJ2OYIQW`: eje 3, tramo D-E, piso N3, hoy de 33 cm de alto.
- Hoy no choca: solo tiene avisos de holgura (los ductos de clima pasan justo debajo).
- Con 70 cm, `POST /cambios` detecta 4 choques nuevos con clima (31 a 39 cm de cruce, uno de 4,6 cm) en unos 15 s.
- El cambio listo para enviar está en `data/cambio_demo.json` (valida contra `contrato/cambio.schema.json`).

El edificio no tiene vigas sobre ejes de letra: corren por los ejes 1 a 4 entre letras. Por eso el relato usa "eje 3 entre D y E" y no "eje C". El índice de todas las vigas por eje, tramo y piso está en `data/vigas_por_eje.json` (`python scripts/indexar_ejes.py`): es lo que usa el agente intérprete para pasar de palabras a un GlobalId.
