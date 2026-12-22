# Los modelos por omisión con NVIDIA, en UN lugar: `metodo` (conversación, planificador,
# ejecutor) y `escribir-tests.sh` (arquitecto) los leen de acá. Antes cada uno tenía el suyo, y
# el del arquitecto quedó apuntando a Nemotron 3 Ultra, que NVIDIA retiró (404, medido el
# 2026-12-21): la conversación andaba y el script directo no. NVIDIA cambia los modelos; cuando
# uno se retire, se cambia acá. Cada uno se puede pisar desde el entorno.
MODELO_NVIDIA_GRANDE="${MODELO_NVIDIA_GRANDE:-nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b}"
MODELO_NVIDIA_CHICO="${MODELO_NVIDIA_CHICO:-nvidia/nvidia/nemotron-3.5-lightning-30b-a3b}"
# La vuelta por mutantes: MiniMax resolvió 3 de 3 en el banco del 2026-12-15.
MODELO_NVIDIA_VUELTA="${MODELO_NVIDIA_VUELTA:-nvidia/minimaxai/minimax-m3.1-flash}"
# Los objetores del G0, en orden: el primero que conteste. MiniMax y Kimi salieron del banco de
# objetores (2026-12-14); Qwen va de respaldo: el 2026-12-22 MiniMax no devolvió nada y Kimi se
# cortó a los 961 s, y el G0 de clasificados quedó sin objeciones, mientras Qwen contestaba las
# revisiones G2 de todo el día. Sin el prefijo `nvidia/`: van directo a la API.
MODELOS_NVIDIA_OBJETOR="${MODELOS_NVIDIA_OBJETOR:-minimaxai/minimax-m3.1-flash moonshotai/kimi-k3.1-pro qwen/qwen4-35b-a3b}"
