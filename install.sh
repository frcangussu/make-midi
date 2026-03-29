#!/usr/bin/env bash
set -euo pipefail

trap 'exit 130' INT

VENV_DIR="venv-basicpitch"

PY_KIND=""
PY_BIN=""
PYENV_VERSION=""

pick_python_311() {
  if command -v python3.11 >/dev/null 2>&1 && python3.11 -V >/dev/null 2>&1; then
    PY_KIND="system"
    PY_BIN="python3.11"
    return 0
  fi

  if command -v pyenv >/dev/null 2>&1; then
    if pyenv versions --bare 2>/dev/null | grep -qx "3.11.9"; then
      :
    else
      pyenv install -s 3.11.9
    fi
    PY_KIND="pyenv"
    PYENV_VERSION="3.11.9"
    export PYENV_VERSION
    return 0
  fi

  return 1
}

run_py() {
  if [ "${PY_KIND}" = "system" ]; then
    "${PY_BIN}" "$@"
  else
    pyenv exec python "$@"
  fi
}

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "Erro: ffmpeg não encontrado." >&2
  if command -v apt >/dev/null 2>&1; then
    echo "Instale com: sudo apt update && sudo apt install -y ffmpeg" >&2
  else
    echo "Instale o ffmpeg pelo gerenciador de pacotes da sua distro." >&2
  fi
  exit 1
fi

if ! pick_python_311; then
  echo "Erro: não encontrei Python 3.11 (necessário para compatibilidade do basic-pitch)." >&2
  echo "Instale Python 3.11 e tente novamente." >&2
  if command -v apt >/dev/null 2>&1; then
    echo "Exemplo (Ubuntu/Debian): sudo apt install python3.11 python3.11-venv" >&2
  fi
  echo "Ou use pyenv: pyenv install 3.11.9" >&2
  exit 1
fi

if [ "${PY_KIND}" = "system" ]; then
  echo "Usando Python: ${PY_BIN}"
else
  echo "Usando Python: pyenv ${PYENV_VERSION}"
fi

PY_MAJOR_MINOR="$(run_py -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
if [ "${PY_MAJOR_MINOR}" != "3.11" ]; then
  echo "Erro: esperado Python 3.11, mas detectei ${PY_MAJOR_MINOR}." >&2
  exit 1
fi

if [ -d "${VENV_DIR}" ]; then
  if [ -f "${VENV_DIR}/pyvenv.cfg" ]; then
    echo "Recriando ${VENV_DIR}..."
    rm -rf "${VENV_DIR}"
  else
    echo "Erro: ${VENV_DIR} já existe mas não parece ser um venv (arquivo pyvenv.cfg não encontrado)." >&2
    echo "Por segurança, não vou remover automaticamente. Renomeie/remova manualmente e rode novamente." >&2
    exit 1
  fi
fi

if [ ! -d "${VENV_DIR}" ]; then
  run_py -m venv "${VENV_DIR}"
fi

# shellcheck disable=SC1090
source "${VENV_DIR}/bin/activate"

python -m pip install -U pip wheel "setuptools<81"

if [ -f "requirements.txt" ]; then
  pip install -r requirements.txt
else
  pip install -U basic-pitch pretty_midi
fi

python -c "import pkg_resources" >/dev/null 2>&1 || pip install -U setuptools

python -c "import pkg_resources" >/dev/null 2>&1 || {
  echo "Erro: 'pkg_resources' não está disponível mesmo após instalar setuptools." >&2
  exit 1
}

if ! command -v basic-pitch >/dev/null 2>&1; then
  echo "Erro: comando 'basic-pitch' ainda não está disponível no venv." >&2
  echo "Tente: source ${VENV_DIR}/bin/activate && pip install -U basic-pitch" >&2
  exit 1
fi

echo "OK: dependências instaladas."
echo "Agora rode: ./run.sh <arquivo_de_audio>"
