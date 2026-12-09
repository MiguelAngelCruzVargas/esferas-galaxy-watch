#!/bin/sh
# Guarda la llave de "claude setup-token" sin mostrarla ni dejarla en el historial, y la prueba.
echo "Pega la llave y presiona Enter DOS veces (no se va a ver):"
stty -echo
llave=""
while read -r linea && [ -n "$linea" ]; do llave="$llave$linea"; done  # puede venir partida en renglones
stty echo
llave=$(printf %s "$llave" | tr -d " \t\r\n")
case "$llave" in
  sk-ant-oat*) ;;
  *) echo "Eso no parece una llave de claude setup-token. No se guardo nada."; exit 1 ;;
esac
umask 027
printf %s "$llave" > /opt/reloj-claude/token.txt
chown root:reloj /opt/reloj-claude/token.txt
chmod 640 /opt/reloj-claude/token.txt
systemctl restart reloj-claude
sleep 3
echo "Guardada. Probando..."
curl -s -m 100 -H "X-Clave: $(cat /opt/reloj-claude/clave.txt)" -H "Content-Type: application/json" \
  -d '{"texto":"saluda en cuatro palabras"}' http://127.0.0.1:8795/preguntar
echo
