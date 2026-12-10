#!/data/data/com.termux/files/usr/bin/bash
# Instala Leo en Termux. Uso (dentro de Termux):  bash /sdcard/Download/leo-android/instalar.sh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive

echo "== 1/4 Paquetes (python y termux-api) =="
apt-get update -y
apt-get -y -o Dpkg::Options::=--force-confnew upgrade
apt-get -y install python termux-api

echo "== 2/4 Copiando Leo a ~/.leo =="
mkdir -p ~/.leo ~/.shortcuts
cp "$DIR/leo.py" ~/.leo/leo.py
chmod 700 ~/.leo

echo "== 3/4 Clave de Gemini =="
if [ -f /sdcard/Download/clave.txt ]; then
  head -n 1 /sdcard/Download/clave.txt | tr -d '\r' > ~/.leo/clave.txt
  chmod 600 ~/.leo/clave.txt
  echo "Clave copiada a ~/.leo/clave.txt (no se muestra)."
  read -r -p "¿Borro clave.txt de Descargas para que no quede a la vista? (s/n) " r
  if [ "$r" = "s" ]; then rm -f /sdcard/Download/clave.txt; echo "Borrada de Descargas."; fi
elif [ -f ~/.leo/clave.txt ]; then
  echo "Ya había clave en ~/.leo/clave.txt."
else
  echo "No hay /sdcard/Download/clave.txt: Leo funciona, pero sin IA. Puedes copiarla después y correr esto otra vez."
fi

echo "== 4/4 Botón del widget =="
cat > ~/.shortcuts/Leo <<'FIN'
#!/data/data/com.termux/files/usr/bin/bash
python ~/.leo/leo.py
FIN
chmod 700 ~/.shortcuts/Leo

echo
echo "Listo. Prueba escrita:"
python ~/.leo/leo.py "qué hora es" || true
echo
echo "Ahora pon el widget Termux:Widget en la pantalla de inicio y toca 'Leo'."
