#!/usr/bin/env bash
# 发布到 PyPI：先在 https://pypi.org/manage/account/token/ 创建 API Token，
# 然后执行：  PYPI_API_TOKEN=pypi-xxxx bash scripts/publish.sh
set -e
cd "$(dirname "$0")/.."

python -m pip install -U build twine
rm -rf dist build ./*.egg-info
python -m build
python -m twine check dist/*

if [ -z "${PYPI_API_TOKEN}" ]; then
  echo "缺少 PYPI_API_TOKEN。请设置后再运行，例如：PYPI_API_TOKEN=pypi-xxxx bash scripts/publish.sh" >&2
  exit 1
fi

TWINE_USERNAME=__token__ TWINE_PASSWORD="${PYPI_API_TOKEN}" python -m twine upload dist/*
