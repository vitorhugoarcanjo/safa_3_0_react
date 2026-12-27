#!/bin/bash
set -euo pipefail

# Atualiza somente o SAFA 3 em /var/www/safapf_3.
# Não altera /var/www/safapf, Nginx, bancos nem o .env.
# Não usa git clean nem reset --hard.

APP_DIR="/var/www/safapf_3"
OLD_DIR="/var/www/safapf"
SERVICE="safapf3"
BRANCH="main"
HEALTH_URL="http://127.0.0.1:5001/api/health"
NPM_CACHE="$APP_DIR/frontend/.npm-cache"
STATE_DIR="$APP_DIR/.deploy-state"

ROLLBACK_NECESSARIO=0
COMMIT_ANTERIOR=""

falhar() {
  echo "ERRO: $*" >&2
  echo "A atualização foi interrompida e não está concluída." >&2
  exit 1
}

ajustar_dono_codigo() {
  # Ajusta só arquivos versionados. Não percorre .git, node_modules, dist,
  # instance, .env, cache do npm nem .deploy-state.
  local relativo
  while IFS= read -r -d '' relativo; do
    case "$relativo" in
      backend/instance/*|backend/.env|frontend/node_modules/*|frontend/dist/*|frontend/.npm-cache/*|.deploy-state/*)
        continue
        ;;
    esac
    if [[ -e "$APP_DIR/$relativo" ]]; then
      sudo chown www-data:www-data "$APP_DIR/$relativo" || return 1
    fi
  done < <(sudo git -C "$APP_DIR" ls-files -z)
}

verificar_health() {
  local tentativa corpo
  for tentativa in 1 2 3 4 5 6 7 8 9 10; do
    if corpo="$(curl -fsS "$HEALTH_URL")"; then
      if printf '%s' "$corpo" | grep -Eq '"success"[[:space:]]*:[[:space:]]*true'; then
        echo "Health check ok: $HEALTH_URL"
        return 0
      fi
    fi
    sleep 1
  done
  echo "ERRO: O endpoint $HEALTH_URL não respondeu com success=true." >&2
  return 1
}

instalar_e_buildar() {
  echo "Atualizando dependências do backend a partir de requirements.txt..."
  sudo -u www-data "$APP_DIR/backend/venv/bin/pip" install -r "$APP_DIR/backend/requirements.txt" || return 1

  echo "Instalando frontend com cache isolado..."
  sudo -u www-data mkdir -p "$NPM_CACHE" || return 1
  sudo -u www-data npm --prefix "$APP_DIR/frontend" ci --cache "$NPM_CACHE" || return 1

  echo "Buildando frontend..."
  sudo -u www-data npm --prefix "$APP_DIR/frontend" run build || return 1

  [[ -f "$APP_DIR/frontend/dist/index.html" ]] || return 1
}

reiniciar_e_conferir() {
  echo "Reiniciando backend..."
  sudo systemctl restart "$SERVICE" || return 1
  sudo systemctl is-active --quiet "$SERVICE" || return 1
  echo "Conferindo /api/health..."
  verificar_health || return 1
}

restaurar_commit_anterior() {
  echo "Iniciando rollback para o commit $COMMIT_ANTERIOR..."
  # Mantém o branch main, apontando para o commit anterior.
  # Não usa reset --hard nem git clean. Arquivos locais ignorados permanecem.
  sudo git -C "$APP_DIR" checkout -B "$BRANCH" "$COMMIT_ANTERIOR" || return 1
  ajustar_dono_codigo || return 1
  instalar_e_buildar || return 1
  reiniciar_e_conferir || return 1
  echo "Rollback concluído. O branch $BRANCH voltou ao commit $COMMIT_ANTERIOR."
  echo "Bancos, .env e /var/www/safapf não foram alterados."
}

abortar() {
  echo "ERRO: $*" >&2
  if [[ "$ROLLBACK_NECESSARIO" -eq 1 ]]; then
    if restaurar_commit_anterior; then
      echo "A versão anterior voltou a responder. O deploy novo não foi mantido." >&2
    else
      echo "ERRO: o rollback também falhou. O serviço pode estar inconsistente e precisa de revisão manual." >&2
    fi
  fi
  echo "A atualização foi interrompida e não está concluída." >&2
  exit 1
}

[[ "$APP_DIR" == "/var/www/safapf_3" ]] || falhar "APP_DIR inesperado: $APP_DIR"
[[ "$APP_DIR" != "$OLD_DIR" ]] || falhar "Este script não pode apontar para a versão antiga."
[[ -d "$APP_DIR" ]] || falhar "Pasta $APP_DIR não encontrada."
[[ -d "$APP_DIR/.git" ]] || falhar "Repositório Git não encontrado em $APP_DIR."
[[ -x "$APP_DIR/backend/venv/bin/pip" ]] || falhar "venv do backend não encontrado."
[[ -f "$APP_DIR/backend/.env" ]] || falhar "backend/.env ausente. O deploy não cria nem substitui esse arquivo."
[[ -d "$APP_DIR/backend/instance" ]] || falhar "backend/instance ausente. O deploy não cria nem substitui os bancos."

BRANCH_ATUAL="$(sudo git -C "$APP_DIR" rev-parse --abbrev-ref HEAD)"
[[ "$BRANCH_ATUAL" == "$BRANCH" ]] || falhar "O repositório não está no branch $BRANCH. Nada foi alterado."

SUJO="$(sudo git -C "$APP_DIR" status --porcelain)"
if [[ -n "$SUJO" ]]; then
  echo "$SUJO" >&2
  falhar "Há alterações locais não commitadas. Nada foi sobrescrito."
fi

COMMIT_ANTERIOR="$(sudo git -C "$APP_DIR" rev-parse HEAD)"
sudo mkdir -p "$STATE_DIR"
printf '%s\n' "$COMMIT_ANTERIOR" | sudo tee "$STATE_DIR/commit-anterior" >/dev/null
sudo chown www-data:www-data "$STATE_DIR" "$STATE_DIR/commit-anterior"

echo "Commit atual antes do pull: $COMMIT_ANTERIOR"
echo "Puxando código do Git..."
sudo git -C "$APP_DIR" pull --ff-only origin "$BRANCH" || falhar "git pull falhou."
ROLLBACK_NECESSARIO=1

echo "Ajustando dono só dos arquivos versionados..."
if ! ajustar_dono_codigo; then
  abortar "Falha ao ajustar o dono dos arquivos versionados."
fi

if ! instalar_e_buildar; then
  abortar "A instalação ou o build falhou."
fi

if ! reiniciar_e_conferir; then
  abortar "O restart ou o health check falhou."
fi

ROLLBACK_NECESSARIO=0

echo ""
echo "Deploy do SAFA 3 concluído."
echo "Pasta: $APP_DIR"
echo "Commit anterior: $COMMIT_ANTERIOR"
echo "A versão antiga em $OLD_DIR, os bancos e o .env não foram alterados."
