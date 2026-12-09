#!/bin/sh
# Instala o actualiza en el VPS. Se corre ahi como root, con los archivos ya en /opt/reloj-claude.
# No toca nada de otros proyectos (el Caddy se agrega aparte).
set -e
D=/opt/reloj-claude
id reloj >/dev/null 2>&1 || useradd --system --home-dir $D/home --shell /usr/sbin/nologin reloj
mkdir -p $D/sesiones $D/chat-vacio $D/home $D/modelos
[ -x $D/venv/bin/python ] || python3 -m venv $D/venv
$D/venv/bin/pip install --quiet --upgrade faster-whisper==1.2.1 av==17.1.0
# el modelo de voz se baja una sola vez
HF_HOME=$D/modelos $D/venv/bin/python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"
chown -R root:root $D
chown -R reloj:reloj $D/sesiones $D/chat-vacio $D/home
chmod 755 $D
chown root:reloj $D/clave.txt && chmod 640 $D/clave.txt
if [ -f $D/token.txt ]; then chown root:reloj $D/token.txt && chmod 640 $D/token.txt; fi
cp $D/vps/reloj-claude.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --quiet reloj-claude
systemctl restart reloj-claude
