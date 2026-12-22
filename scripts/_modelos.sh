# Los modelos por omisión con NVIDIA, en UN lugar: `metodo` (conversación, planificador,
# ejecutor) y `escribir-tests.sh` (arquitecto) los leen de acá. Antes cada uno tenía el suyo, y
# el del arquitecto quedó apuntando a Nemotron 3 Ultra, que NVIDIA retiró (404, medido el
# 2026-12-21): la conversación andaba y el script directo no. NVIDIA cambia los modelos; cuando
# uno se retire, se cambia acá. Cada uno se puede pisar desde el entorno.
MODELO_NVIDIA_GRANDE="${MODELO_NVIDIA_GRANDE:-nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b}"
MODELO_NVIDIA_CHICO="${MODELO_NVIDIA_CHICO:-nvidia/nvidia/nemotron-3.5-lightning-30b-a3b}"
# La vuelta por mutantes: MiniMax resolvió 3 de 3 en el banco del 2026-12-15.
MODELO_NVIDIA_VUELTA="${MODELO_NVIDIA_VUELTA:-nvidia/minimaxai/minimax-m3.1-flash}"
