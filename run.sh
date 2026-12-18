#!/usr/bin/env bash
# Запуск веб-интерфейса Streamlit
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

if [ -f ".venv/bin/streamlit" ]; then
    echo "🚀 Запуск RecapVideo Web UI..."
    exec .venv/bin/streamlit run app.py
elif [ -d ".venv" ]; then
    source .venv/bin/activate
    exec streamlit run app.py
else
    echo "⚠️ Виртуальное окружение .venv не найдено!"
    echo "Создайте его командой: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi
