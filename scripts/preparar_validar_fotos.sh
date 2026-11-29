#!/bin/bash

#Script para agrupar la preparacion y validacion de las fotos a publicar en el sitio
#Previamente requiere haber colocado/modificado las fotos en la carepeta originales/danza|retrato|comercial-alimentos

#Inicializa entorno virtual de Python
source .venv/bin/activate

#V1
#Ejecuta el script de python preparar_fotos.py por cada carpeta de fotos originales, colocando el valor de autor.
python scripts/preparar_fotos.py originales/danza danza --autor "Gibran Cortes"
python scripts/preparar_fotos.py originales/retrato retrato --autor "Gibran Cortes"
python scripts/preparar_fotos.py originales/comercial-alimentos comercial-alimentos --autor "Gibran Cortes"

#Valida que las fotos se hayan procesado correctamente
python scripts/check_fotos.py

#Desactiva el entorno virtual
deactivate