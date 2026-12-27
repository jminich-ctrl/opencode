# Corredores ya resueltos

Cada carpeta es un corredor de tests que cumple el contrato de `correr-suite.sh`, con sus tres muestras.
`scripts/declarar-corredor.sh` le muestra al arquitecto los `cuando.txt`; si elige uno, copia su `arbol/`
al proyecto y **lo verifica igual que a uno escrito en el momento**. Si ninguno corresponde, o el elegido
no pasa, el arquitecto escribe el suyo: esto es un atajo, no la lista de lo que el método soporta.

Por qué existe: medido el 2026-12-27, escribir de cero el de Python, el stack más común, salió 4 de 7
veces y llevó entre 9 y 18 minutos.

Para agregar uno: `<nombre>/cuando.txt` (una línea: para qué stack sirve y para cuál no) y
`<nombre>/arbol/` con las rutas que tendría en el proyecto. `pruebas/test_declarar_corredor.py` lo
verifica solo, sin tocar nada más.
