#!/bin/sh
# Arranque del servidor del motor (Railway o cualquier contenedor).
# Baja los IFC de demo (con errores plantados) del bucket de Supabase si no
# están, los descomprime y levanta la API. Necesita SUPABASE_URL y
# SUPABASE_SERVICE_KEY en el entorno.
set -e

DESTINO="data/ifc/demo"
BUCKET="$SUPABASE_URL/storage/v1/object/modelos/ifc_demo"
MODELOS="ARK_NordicLCA_Office_Concrete_BuildingPermit_Revit.ifc
HVAC_NordicLCA_Office_Concrete_BuildingPermit.ifc
STRUC_NordicLCA_Office_Concrete_BuildingPermit.ifc"

mkdir -p "$DESTINO"
for m in $MODELOS; do
  if [ ! -s "$DESTINO/$m" ]; then
    echo "Bajando $m del bucket..."
    curl -fsS -m 300 -H "Authorization: Bearer $SUPABASE_SERVICE_KEY" \
      "$BUCKET/$m.gz" | gunzip > "$DESTINO/$m"
  fi
done
echo "Modelos listos: $(ls "$DESTINO" | wc -l) archivos"

# ponytail: un solo worker a propósito — el cache de modelos (~1 GB) y el
# lock de verificación son por proceso; más workers lo duplican y lo rompen.
exec uvicorn backend.app:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
