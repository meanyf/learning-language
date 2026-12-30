#!/usr/bin/env bash
set -euo pipefail

usage() {
    cat <<'HELP'
Использование: scripts/deploy_vps.sh USER@HOST [--no-follow]
Вместо USER@HOST можно указать имя сервера из ~/.ssh/config.

На VPS нужны Docker Compose, rsync, flock и ~/learning-language/.env.
В .env укажите POSTGRES_PASSWORD, RABBITMQ_PASSWORD и ключ провайдера
перевода (по умолчанию GEMINI_API_KEY). Для RabbitMQ используйте пароль
из букв и цифр, например вывод openssl rand -hex 24, для адреса AMQP.

После обновления скрипт показывает логи API и Celery. Ctrl+C закрывает
просмотр логов. Опция --no-follow завершает скрипт сразу после обновления.
HELP
}

if [[ ${1:-} == --help || ${1:-} == -h ]]; then
    usage
    exit 0
fi
if [[ $# -lt 1 || $# -gt 2 || ! $1 =~ ^[[:alnum:]_][[:alnum:]_.@-]*$ || ${2:-} != "" && ${2:-} != --no-follow ]]; then
    usage >&2
    exit 2
fi

target=$1
project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
ssh_dir=$(mktemp -d /tmp/learning-language-ssh.XXXXXX)
ssh_socket=$ssh_dir/control

close_ssh() {
    if [[ -S $ssh_socket ]]; then
        ssh -S "$ssh_socket" -O exit "$target" >/dev/null 2>&1 || true
    fi
    rm -f -- "$ssh_socket"
    rmdir -- "$ssh_dir"
}
trap close_ssh EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

ssh -M -N -f -S "$ssh_socket" -o ControlPersist=no "$target"
ssh_transport="ssh -S $ssh_socket -o ControlMaster=no -o BatchMode=yes"
remote=(ssh -S "$ssh_socket" -o ControlMaster=no -o BatchMode=yes "$target")

"${remote[@]}" 'set -e
    umask 077
    mkdir -p "$HOME/learning-language"
    if ! docker compose version >/dev/null 2>&1; then
        echo "На VPS нужна команда docker compose. Установите плагин Docker Compose и повторите деплой." >&2
        exit 1
    fi'
rsync -rltz --delay-updates --delete-delay --itemize-changes \
    -e "$ssh_transport" \
    --rsync-path='flock "$HOME/learning-language/.deploy.lock" rsync' \
    --exclude='__pycache__/' --exclude='*.py[cod]' --exclude='.env*' \
    --include='/backend/***' --include='/requirements.txt' --include='/alembic.ini' \
    --include='/Dockerfile' --include='/.dockerignore' --include='/compose.yaml' \
    --include='/extension/' --include='/extension/study.html' \
    --include='/extension/study.css' --include='/extension/study.js' \
    --exclude='*' \
    "$project_dir/" "$target:learning-language/"

"${remote[@]}" 'cd "$HOME/learning-language" && flock .deploy.lock bash -se' <<'REMOTE'
if [[ ! -f .env ]]; then
    echo 'Создайте ~/learning-language/.env с POSTGRES_PASSWORD, RABBITMQ_PASSWORD и ключом провайдера (например GEMINI_API_KEY).' >&2
    exit 1
fi

docker compose build api
docker compose stop api worker
if ! docker compose up -d --no-build --wait; then
    docker compose logs --tail=80 api worker
    exit 1
fi
REMOTE

if [[ ${2:-} != --no-follow ]]; then
    "${remote[@]}" 'cd "$HOME/learning-language" && exec docker compose logs --follow --tail=100 api worker'
fi
