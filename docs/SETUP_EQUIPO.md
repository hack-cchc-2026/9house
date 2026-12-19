# Setup del equipo (Danilo, Gustavo, Paul)

## 1. Clonar e instalar

```bash
git clone https://github.com/hack-cchc-2026/9house.git && cd 9house
cp .env.example .env            # Sebastián te pasa las llaves por privado
make instalar                   # necesita python3.11 y Node 20+
make test && make validar       # todo verde = listo
```

`.env` nunca se sube al repo (está en `.gitignore`). Si no tienes llaves de Supabase, la API funciona en memoria con los ejemplos de `contrato/ejemplos/`.

## 2. API

```bash
make api                        # http://localhost:8000/docs
```

- `GET /health` dice si estás en `memoria` o en `supabase`.
- La API vive en `backend/app.py`; el acceso a datos, en `backend/db.py` (no llames a Supabase desde otro lado).
- Cada acción relevante se registra con `repo.registrar_evento(...)`: es la bitácora del producto.

## 3. Web

```bash
cp web/.env.example web/.env.local   # NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
make web                             # http://localhost:3000/app
```

Para apuntar a la API en línea: `NEXT_PUBLIC_API_BASE_URL=https://compatibiliza-api.vercel.app`.

## 4. Datos IFC

```bash
make datos                      # descarga ~1,5 GB a data/ifc/original (no se sube)
```

Usamos el edificio de **oficinas en hormigón, permiso de edificación**:

| Especialidad | Archivo |
| --- | --- |
| Arquitectura | `ARCH/ARK_NordicLCA_Office_Concrete_BuildingPermit_Revit.ifc` |
| Estructura | `STRUCTURAL/STRUC_NordicLCA_Office_Concrete_BuildingPermit.ifc` |
| Clima | `HVAC/HVAC_NordicLCA_Office_Concrete_BuildingPermit.ifc` |

## 5. Base de datos

- Proyecto Supabase `compatibiliza` (cuenta Wingsoft). Pide a Danilo que te invite.
- Migraciones en `supabase/migrations/`. Para cambiar el esquema: nueva migración, avisar en el canal y `supabase db push`.
- `make sembrar` vuelve los hallazgos de ejemplo a su estado original.

## 6. Despliegue

- La API y la web están en Vercel (`compatibiliza-api` y `compatibiliza-web`). Despliega Sebastián desde `main`.
- Trabaja en ramas `fN-<pieza>-<tema>` y abre PR a `main`; solo se mezcla si la demo de la fase corre.
