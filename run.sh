#!/usr/bin/env bash
set -e

trap 'exit 130' INT

if [ ! -d "venv-basicpitch" ]; then
  echo "Erro: venv-basicpitch não encontrado. Crie/instale o Basic Pitch nele primeiro." >&2
  echo "Exemplo (com Python compatível 3.7-3.11):" >&2
  echo "  python3.11 -m venv venv-basicpitch" >&2
  echo "  source venv-basicpitch/bin/activate" >&2
  echo "  pip install -U pip basic-pitch" >&2
  exit 1
fi

# Ativar o ambiente onde o 'basic-pitch' foi instalado
source venv-basicpitch/bin/activate

python3 -c "import pretty_midi" >/dev/null 2>&1 || pip install pretty_midi

# Checagens rápidas
if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "Erro: ffmpeg não encontrado. Instale com: sudo apt install ffmpeg" >&2
  exit 1
fi

if ! command -v basic-pitch >/dev/null 2>&1; then
  echo "Erro: comando 'basic-pitch' não encontrado no venv-basicpitch." >&2
  echo "Dentro do venv-basicpitch, rode: pip install -U basic-pitch" >&2
  exit 1
fi

exec python3 basic-pitch.py "$@"
