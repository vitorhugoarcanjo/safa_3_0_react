// frontend/src/features/usuarios/pages/UsuariosPage.tsx
import React, { useEffect, useState } from "react";
import { Ban, History, Lock, Pencil, RotateCcw } from "lucide-react";
import { AcoesLinha } from "../../../components/ui/acoes-linha/AcoesLinha";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { Select } from "../../../components/ui/select/Select";
import { useToastContext } from "../../../contexts/ToastContext";
import { AuditoriaUsuariosModal } from "../components/AuditoriaUsuariosModal";
import { InativarUsuarioModal } from "../components/InativarUsuarioModal";
import { UsuarioFormModal } from "../components/UsuarioFormModal";
import { useUsuarios } from "../hooks";
import type { Usuario } from "../types";
import styles from "./UsuariosPage.module.css";

function tituloUltimoAcesso(usuario: Usuario): string {
  const partes: string[] = [];
  if (usuario.ultimo_acesso) {
    partes.push(`Último acesso: ${usuario.ultimo_acesso}`);
  }
  if (usuario.ultimo_login) {
    partes.push(`Último login: ${usuario.ultimo_login}`);
  }
  return partes.join(" · ") || "Nunca acessou";
}

interface UsuariosPageProps {
  usuarioLogadoTipo?: string;
  usuarioLogadoId?: number | string;
  usuarioLogadoLogin?: string;
}

export const UsuariosPage: React.FC<UsuariosPageProps> = ({
  usuarioLogadoTipo,
  usuarioLogadoId,
  usuarioLogadoLogin,
}) => {
  const { toastSuccess, toastError } = useToastContext();

  const {
    usuarios,
    filtroTipo,
    alterarFiltroTipo,
    busca,
    alterarBusca,
    buscarAgora,
    filtroCarAuto,
    alterarFiltroCarAuto,
    filtroStatus,
    alterarFiltroStatus,
    filtroPresenca,
    alterarFiltroPresenca,
    totalOnline,
    limparFiltros,
    atualizarAgora,
    carregandoInicial,
    atualizandoLista,
    salvando,
    erro,
    feedback,
    limparMensagens,
    podeCriar,
    podeExcluir,
    podeAlterarTipo,
    salvarNovo,
    salvarEdicao,
    remover,
    reativar,
  } = useUsuarios();

  const [modalAberto, setModalAberto] = useState<boolean>(false);
  const [editandoUsuario, setEditandoUsuario] = useState<Usuario | null>(null);
  const [usuarioParaInativar, setUsuarioParaInativar] =
    useState<Usuario | null>(null);
  const [auditoriaModalAberta, setAuditoriaModalAberta] =
    useState<boolean>(false);
  const [usuarioAuditoriaAlvo, setUsuarioAuditoriaAlvo] =
    useState<Usuario | null>(null);

  const isMasterUi = podeAlterarTipo || usuarioLogadoTipo === "master";
  const ocupado = carregandoInicial || salvando;

  useEffect(() => {
    if (erro) {
      toastError(erro);
      limparMensagens();
    }
  }, [erro, toastError, limparMensagens]);

  useEffect(() => {
    if (feedback) {
      toastSuccess(feedback);
      limparMensagens();
    }
  }, [feedback, toastSuccess, limparMensagens]);

  const abrirNovo = () => {
    limparMensagens();
    setEditandoUsuario(null);
    setModalAberto(true);
  };

  const abrirEditar = (u: Usuario) => {
    limparMensagens();
    setEditandoUsuario(u);
    setModalAberto(true);
  };

  const fecharModal = () => {
    if (salvando) return;
    setModalAberto(false);
    setEditandoUsuario(null);
  };

  const abrirUltimasAuditorias = () => {
    if (ocupado) return;
    setUsuarioAuditoriaAlvo(null);
    setAuditoriaModalAberta(true);
  };

  const abrirAuditoriaUsuario = (u: Usuario) => {
    if (ocupado) return;
    setUsuarioAuditoriaAlvo(u);
    setAuditoriaModalAberta(true);
  };

  const fecharAuditoriaModal = () => {
    setAuditoriaModalAberta(false);
    setUsuarioAuditoriaAlvo(null);
  };

  const ehUsuarioLogado = (u: Usuario) => {
    if (
      usuarioLogadoId !== undefined &&
      usuarioLogadoId !== null &&
      String(usuarioLogadoId) === String(u.id)
    ) {
      return true;
    }
    if (
      usuarioLogadoLogin &&
      usuarioLogadoLogin.trim().toLowerCase() === u.login_id.trim().toLowerCase()
    ) {
      return true;
    }
    return false;
  };

  const solicitarInativacao = (u: Usuario) => {
    if (ehUsuarioLogado(u)) {
      toastError("Você não pode inativar/excluir a sua própria conta.");
      return;
    }
    limparMensagens();
    setUsuarioParaInativar(u);
  };

  const fecharModalInativar = () => {
    if (salvando) return;
    setUsuarioParaInativar(null);
  };

  const handleReativar = async (u: Usuario) => {
    limparMensagens();
    await reativar(u.id);
  };

  const podeGerenciarLinha = (u: Usuario) => {
    if (isMasterUi) return true;
    return u.tipo === "usuario";
  };

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={carregandoInicial || salvando}
        title={salvando ? "Salvando alterações..." : "Carregando usuários..."}
        subtitle={
          salvando
            ? "Processando requisição no servidor."
            : "Buscando cadastros e permissões na base."
        }
      />

      <div className={styles.conteudoPrincipal}>
        <section className={styles.blocoBase}>
          <form
            className={styles.filtersRow}
            onSubmit={(e) => {
              e.preventDefault();
              buscarAgora(busca);
            }}
          >
            <Select
              id="filtro-tipo"
              label="Perfil"
              size="sm"
              groupClassName={styles.fieldGroup}
              value={filtroTipo}
              disabled={ocupado}
              onChange={(e) => alterarFiltroTipo(e.target.value)}
            >
              <option value="">Todos permitidos</option>
              {isMasterUi && <option value="master">Master</option>}
              <option value="gerente">Gerente</option>
              <option value="usuario">Usuário</option>
            </Select>

            <Select
              id="filtro-car"
              label="CAR Automático"
              size="sm"
              groupClassName={styles.fieldGroup}
              value={filtroCarAuto}
              disabled={ocupado}
              onChange={(e) => alterarFiltroCarAuto(e.target.value)}
            >
              <option value="">Todos</option>
              <option value="1">Sim</option>
              <option value="0">Não</option>
            </Select>

            <Select
              id="filtro-status"
              label="Situação"
              size="sm"
              groupClassName={styles.fieldGroup}
              value={filtroStatus}
              disabled={ocupado}
              onChange={(e) => alterarFiltroStatus(e.target.value)}
            >
              <option value="ativo">Ativo</option>
              <option value="inativo">Inativo</option>
              <option value="todos">Todos</option>
            </Select>

            <Select
              id="filtro-presenca"
              label="Presença"
              size="sm"
              groupClassName={styles.fieldGroup}
              value={filtroPresenca}
              disabled={ocupado}
              onChange={(e) => alterarFiltroPresenca(e.target.value)}
            >
              <option value="">Todos</option>
              <option value="online">Online agora</option>
              <option value="offline">Offline</option>
            </Select>

            <Input
              id="busca-usuario"
              name="usuarios_busca"
              label="Buscar usuário"
              type="text"
              autoComplete="on"
              size="sm"
              groupClassName={styles.grow}
              placeholder="Digite login, nome ou e-mail..."
              value={busca}
              disabled={ocupado}
              onChange={(e) => alterarBusca(e.target.value)}
              onClear={busca && !ocupado ? () => buscarAgora("") : undefined}
              clearLabel="Limpar busca"
            />
          </form>
        </section>

        <section className={`${styles.blocoBase} ${styles.blocoResultadoTabela}`}>
          {!carregandoInicial && usuarios.length === 0 ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhum usuário encontrado</strong>
              <span>Ajuste os filtros ou cadastre um novo usuário.</span>
            </div>
          ) : (
            <div
              className={`${styles.tabelaWrap} ${
                atualizandoLista ? styles.tabelaAtualizando : ""
              }`}
            >
              <table className={styles.tabela}>
                <thead>
                  <tr>
                    <th>Login</th>
                    <th>Nome</th>
                    <th>Perfil</th>
                    <th>Situação</th>
                    <th>Presença</th>
                    <th>Último acesso</th>
                    <th>E-mail</th>
                    <th>Telefone</th>
                    <th>CAR Auto</th>
                    <th className={styles.colActions}>Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {usuarios.map((u) => {
                    const permitidoEditar = podeGerenciarLinha(u);
                    const ehProprioUsuario = ehUsuarioLogado(u);

                    return (
                      <tr
                        key={u.id}
                        className={!u.ativo ? styles.linhaInativa : undefined}
                      >
                        <td className={styles.mono}>{u.login_id}</td>
                        <td>
                          <span className={styles.textoTruncado} title={u.name}>
                            {u.name}
                          </span>
                        </td>
                        <td>
                          <span
                            className={`${styles.badge} ${
                              u.tipo === "master"
                                ? styles.badgeMaster
                                : u.tipo === "gerente"
                                ? styles.badgeGerente
                                : styles.badgeUsuario
                            }`}
                          >
                            {u.tipo}
                          </span>
                        </td>
                        <td>
                          <span
                            className={`${styles.badge} ${styles.badgeComPonto} ${
                              u.ativo ? styles.badgeAtivo : styles.badgeInativo
                            }`}
                          >
                            {u.ativo ? "Ativo" : "Inativo"}
                          </span>
                        </td>
                        <td>
                          <span
                            className={`${styles.badge} ${styles.badgeComPonto} ${
                              u.esta_online
                                ? styles.badgeOnline
                                : styles.badgeOffline
                            }`}
                          >
                            {u.esta_online ? "Online" : "Offline"}
                          </span>
                        </td>
                        <td>
                          <span
                            className={styles.textoTruncado}
                            title={tituloUltimoAcesso(u)}
                          >
                            {u.tempo_offline_texto || "Nunca acessou"}
                          </span>
                        </td>
                        <td>
                          <span
                            className={`${styles.textoTruncado} ${styles.textoTruncadoLargo}`}
                            title={u.email || undefined}
                          >
                            {u.email || "—"}
                          </span>
                        </td>
                        <td>{u.telefone || "—"}</td>
                        <td title="Indica se o usuário possui acesso automático à consulta CAR">
                          {u.acesso_car_automatico ? "Sim" : "Não"}
                        </td>
                        <td className={styles.colActions}>
                          <AcoesLinha
                            rotulo={`Ações de ${u.login_id}`}
                            acoes={[
                              {
                                chave: "editar",
                                rotulo: "Editar usuário",
                                icone: <Pencil size={14} strokeWidth={1.75} />,
                                disabled: !permitidoEditar || ocupado,
                                title: permitidoEditar
                                  ? "Editar usuário"
                                  : "Gerente só pode editar usuários padrão",
                                ariaLabel: `Editar ${u.login_id}`,
                                onClick: () => abrirEditar(u),
                              },
                              {
                                chave: "auditoria",
                                rotulo: "Ver auditoria",
                                icone: <History size={14} strokeWidth={1.75} />,
                                disabled: ocupado,
                                title: "Ver auditoria deste usuário",
                                ariaLabel: `Ver auditoria de ${u.login_id}`,
                                onClick: () => abrirAuditoriaUsuario(u),
                              },
                              ...(podeExcluir && u.ativo && ehProprioUsuario
                                ? [
                                    {
                                      chave: "inativar-bloqueado",
                                      rotulo: "Inativar indisponível",
                                      icone: (
                                        <Lock size={14} strokeWidth={1.75} />
                                      ),
                                      bloqueado: true,
                                      title:
                                        "Você não pode inativar/excluir a sua própria conta",
                                      ariaLabel:
                                        "Você não pode inativar/excluir a sua própria conta",
                                      onClick: () => solicitarInativacao(u),
                                    },
                                  ]
                                : []),
                              ...(podeExcluir && u.ativo && !ehProprioUsuario
                                ? [
                                    {
                                      chave: "inativar",
                                      rotulo: "Inativar usuário",
                                      icone: (
                                        <Ban size={14} strokeWidth={1.75} />
                                      ),
                                      perigo: true,
                                      disabled: ocupado,
                                      title: "Inativar usuário",
                                      ariaLabel: `Inativar ${u.login_id}`,
                                      onClick: () => solicitarInativacao(u),
                                    },
                                  ]
                                : []),
                              ...(podeExcluir && !u.ativo
                                ? [
                                    {
                                      chave: "reativar",
                                      rotulo: "Reativar usuário",
                                      icone: (
                                        <RotateCcw size={14} strokeWidth={1.75} />
                                      ),
                                      disabled: ocupado,
                                      title: "Reativar usuário",
                                      ariaLabel: `Reativar ${u.login_id}`,
                                      onClick: () => void handleReativar(u),
                                    },
                                  ]
                                : []),
                            ]}
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <footer className={styles.barraAcoesTela}>
        <div className={styles.botoesAcao}>
          {podeCriar && (
            <Button
              type="button"
              variant="primary"
              size="sm"
              onClick={abrirNovo}
              disabled={ocupado}
            >
              <span className={styles.rotuloCompleto}>Novo usuário</span>
              <span className={styles.rotuloCurto}>Novo</span>
            </Button>
          )}
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={atualizarAgora}
            disabled={ocupado}
          >
            <span className={styles.rotuloCompleto}>Atualizar</span>
            <span className={styles.rotuloCurto}>Atualizar</span>
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={limparFiltros}
            disabled={ocupado || atualizandoLista}
          >
            <span className={styles.rotuloCompleto}>Limpar filtros</span>
            <span className={styles.rotuloCurto}>Limpar</span>
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={abrirUltimasAuditorias}
            disabled={ocupado}
          >
            <span className={styles.rotuloCompleto}>Últimas auditorias</span>
            <span className={styles.rotuloCurto}>Últimas</span>
          </Button>
        </div>
        <span
          className={styles.dicaBarraPilula}
          title="Presença considera atividade nos últimos 3 minutos. Inativar bloqueia o acesso sem apagar histórico do usuário"
        >
          {totalOnline} online · {usuarios.length}{" "}
          {usuarios.length === 1 ? "usuário exibido" : "usuários exibidos"}
        </span>
      </footer>

      <UsuarioFormModal
        isOpen={modalAberto}
        editandoUsuario={editandoUsuario}
        isMasterUi={isMasterUi}
        salvando={salvando}
        onFechar={fecharModal}
        onCriar={salvarNovo}
        onEditar={salvarEdicao}
      />

      <InativarUsuarioModal
        isOpen={Boolean(usuarioParaInativar)}
        usuario={usuarioParaInativar}
        salvando={salvando}
        onFechar={fecharModalInativar}
        onConfirmar={remover}
      />

      <AuditoriaUsuariosModal
        isOpen={auditoriaModalAberta}
        usuarioAlvo={usuarioAuditoriaAlvo}
        onFechar={fecharAuditoriaModal}
      />
    </div>
  );
};