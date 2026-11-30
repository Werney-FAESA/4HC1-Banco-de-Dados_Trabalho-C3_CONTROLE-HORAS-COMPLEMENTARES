"""Operações CRUD da coleção ``tickets_atividades`` no MongoDB.

Responsável: Membro 6 (Gabriel Antônio Galdino dos Santos)
"""

from __future__ import annotations
from typing import Optional

import pandas as pd
from pymongo import ASCENDING

from conexion.mongo_queries import MongoQueries
from model.administrador import Administrador
from model.aluno import Aluno
from model.categoria_atividade import CategoriaAtividade
from model.ticket_atividade import TicketAtividade
from utils.exclusao_segura import excluir_registro_seguro


class Controller_Ticket_Atividade:
    """Controla a inclusão, listagem, alteração/avaliação e exclusão de Tickets de Atividades Complementares."""

    COLLECTION_NAME = "tickets_atividades"
    COLLECTION_ALUNOS = "alunos"
    COLLECTION_CATEGORIAS = "categorias_atividade"
    COLLECTION_ADMINS = "administradores"
    STATUS_VALIDOS = ("PENDENTE", "APROVADO", "RECUSADO")

    def __init__(self):
        self.mongo = MongoQueries()

    # ------------------------------------------------------------------
    # Leitura de dados no console
    # ------------------------------------------------------------------
    @staticmethod
    def _ler_inteiro(
        mensagem: str,
        minimo: int = 1,
        valor_atual: Optional[int] = None,
    ) -> int:
        """Lê um inteiro ``>= minimo``; Enter mantém ``valor_atual`` (se informado)."""
        while True:
            entrada = input(mensagem).strip()
            if not entrada and valor_atual is not None:
                return valor_atual
            try:
                valor = int(entrada)
            except ValueError:
                print("Valor inválido. Informe um número inteiro.")
                continue
            if valor < minimo:
                print(f"Valor inválido. Informe um número inteiro maior ou igual a {minimo}.")
                continue
            return valor

    @staticmethod
    def _ler_texto(mensagem: str, valor_atual: Optional[str] = None) -> str:
        """Lê um texto obrigatório, mantendo ``valor_atual`` com Enter na edição."""
        while True:
            entrada = input(mensagem).strip()
            if not entrada and valor_atual is not None:
                return valor_atual
            if entrada:
                return entrada
            print("Entrada inválida. O campo não pode ficar em branco.")

    def _ler_status(self, valor_atual: Optional[str] = None) -> str:
        """Lê o status (PENDENTE, APROVADO ou RECUSADO); Enter mantém o atual na edição."""
        sufixo = f" [{valor_atual}]" if valor_atual else ""
        while True:
            entrada = input(f"Status (PENDENTE/APROVADO/RECUSADO){sufixo}: ").strip().upper()
            if not entrada and valor_atual:
                return valor_atual
            if entrada in self.STATUS_VALIDOS:
                return entrada
            print("Status inválido. Use PENDENTE, APROVADO ou RECUSADO.")

    # ------------------------------------------------------------------
    # Consultas auxiliares
    # ------------------------------------------------------------------
    def _buscar(self, colecao: str, campo: str, valor) -> Optional[dict]:
        self.mongo.connect()
        try:
            return self.mongo.db[colecao].find_one({campo: valor}, {"_id": 0})
        finally:
            self.mongo.close()

    def _buscar_documento(self, id_ticket: int) -> Optional[dict]:
        return self._buscar(self.COLLECTION_NAME, "id_ticket", id_ticket)

    def _listar_colecao(self, colecao: str, campo_ordem: str, titulo: str, vazio: str) -> bool:
        """Exibe uma coleção de apoio para o usuário escolher uma FK válida."""
        self.mongo.connect()
        try:
            documentos = list(
                self.mongo.db[colecao].find({}, {"_id": 0}).sort(campo_ordem, ASCENDING)
            )
        finally:
            self.mongo.close()

        if not documentos:
            print(vazio)
            return False

        print(f"\n=== {titulo} ===")
        print(pd.DataFrame(documentos).to_string(index=False))
        return True

    def _listar_alunos_disponiveis(self) -> bool:
        return self._listar_colecao(
            self.COLLECTION_ALUNOS, "matricula", "Alunos Disponíveis",
            "Nenhum aluno cadastrado. Cadastre um aluno antes de cadastrar tickets.",
        )

    def _listar_categorias_disponiveis(self) -> bool:
        return self._listar_colecao(
            self.COLLECTION_CATEGORIAS, "id_categoria", "Categorias Disponíveis",
            "Nenhuma categoria cadastrada. Cadastre uma categoria antes de cadastrar tickets.",
        )

    def _listar_admins_disponiveis(self) -> bool:
        return self._listar_colecao(
            self.COLLECTION_ADMINS, "id_admin", "Administradores Disponíveis",
            "Nenhum administrador cadastrado.",
        )

    # ------------------------------------------------------------------
    # Montagem dos objetos de domínio (Etapa 2 do edital)
    # ------------------------------------------------------------------
    @staticmethod
    def _instanciar_aluno(documento: Optional[dict]) -> Optional[Aluno]:
        if not documento:
            return None
        return Aluno(
            matricula=documento.get("matricula"),
            nome_aluno=documento.get("nome_aluno"),
            email=documento.get("email"),
            periodo=documento.get("periodo"),
        )

    @staticmethod
    def _instanciar_categoria(documento: Optional[dict]) -> Optional[CategoriaAtividade]:
        if not documento:
            return None
        return CategoriaAtividade(
            id_categoria=documento.get("id_categoria"),
            nome_categoria=documento.get("nome_categoria"),
            limite_maximo_horas=documento.get("limite_maximo_horas"),
            descricao=documento.get("descricao"),
        )

    @staticmethod
    def _instanciar_admin(documento: Optional[dict]) -> Optional[Administrador]:
        if not documento:
            return None
        return Administrador(
            id_admin=documento.get("id_admin"),
            nome_admin=documento.get("nome_admin"),
            email=documento.get("email"),
            cargo=documento.get("cargo"),
        )

    @classmethod
    def _instanciar_ticket(
        cls,
        documento: dict,
        doc_aluno: Optional[dict],
        doc_categoria: Optional[dict],
        doc_admin: Optional[dict],
    ) -> TicketAtividade:
        """Monta o objeto de domínio sem gravar os objetos associados dentro de ``tickets_atividades``."""
        return TicketAtividade(
            id_ticket=documento.get("id_ticket"),
            titulo=documento.get("titulo"),
            horas_solicitadas=documento.get("horas_solicitadas"),
            horas_validadas=documento.get("horas_validadas"),
            status=documento.get("status"),
            observacao_admin=documento.get("observacao_admin"),
            aluno=cls._instanciar_aluno(doc_aluno),
            categoria=cls._instanciar_categoria(doc_categoria),
            admin_avaliador=cls._instanciar_admin(doc_admin),
        )

    # ------------------------------------------------------------------
    # Regras de negócio
    # ------------------------------------------------------------------
    def _ler_horas_solicitadas(self, categoria: dict, valor_atual: Optional[int] = None) -> Optional[int]:
        """Lê ``horas_solicitadas`` e valida (> 0 e dentro do limite da categoria)."""
        sufixo = f" [{valor_atual}]" if valor_atual is not None else ""
        horas = self._ler_inteiro(
            f"Horas solicitadas{sufixo}: ", minimo=1, valor_atual=valor_atual
        )
        limite = categoria.get("limite_maximo_horas")
        if limite is not None and horas > limite:
            print(
                f"As {horas}h solicitadas ultrapassam o limite de {limite}h "
                f"da categoria '{categoria.get('nome_categoria')}'."
            )
            return None
        return horas

    def _ler_avaliacao(
        self, status: str, horas_solicitadas: int, doc_atual: Optional[dict] = None
    ) -> Optional[tuple[Optional[int], int, str]]:
        """Lê administrador, horas validadas e observação conforme o ``status``.

        Retorna ``(id_admin_avaliador, horas_validadas, observacao_admin)`` ou ``None``
        se algum dado for inválido.
        """
        atual = doc_atual or {}
        admin_atual = atual.get("id_admin_avaliador")
        obs_atual = atual.get("observacao_admin") or ""
        horas_atuais = atual.get("horas_validadas")

        # Administrador avaliador: opcional se PENDENTE, obrigatório nos demais status
        self._listar_admins_disponiveis()
        if status == "PENDENTE":
            entrada = input(
                "ID do Administrador avaliador (Enter para "
                f"{'manter' if doc_atual else 'deixar sem avaliador'}): "
            ).strip()
            if not entrada:
                id_admin = admin_atual
            else:
                try:
                    id_admin = int(entrada)
                except ValueError:
                    print("ID de administrador inválido.")
                    return None
        else:
            sufixo = f" [{admin_atual}]" if admin_atual is not None else ""
            id_admin = self._ler_inteiro(
                f"ID do Administrador avaliador{sufixo}: ", minimo=1, valor_atual=admin_atual
            )

        if id_admin is not None and not self._buscar(self.COLLECTION_ADMINS, "id_admin", id_admin):
            print(f"O administrador com ID {id_admin} não existe.")
            return None

        # Horas validadas
        if status == "APROVADO":
            sufixo = f" [{horas_atuais}]" if horas_atuais else ""
            horas_validadas = self._ler_inteiro(
                f"Horas validadas (1 a {horas_solicitadas}){sufixo}: ",
                minimo=1,
                valor_atual=horas_atuais or None,
            )
            if horas_validadas > horas_solicitadas:
                print(
                    f"As horas validadas ({horas_validadas}h) não podem ser maiores "
                    f"que as solicitadas ({horas_solicitadas}h)."
                )
                return None
        else:
            horas_validadas = 0

        # Observação do administrador (opcional)
        sufixo = f" [{obs_atual}]" if obs_atual else ""
        observacao = input(f"Observação do administrador{sufixo}: ").strip() or obs_atual

        return id_admin, horas_validadas, observacao

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def listar_tickets(self) -> bool:
        """Lista os tickets da coleção ``tickets_atividades`` com dados do aluno, da categoria e do avaliador ($lookup)."""
        pipeline = [
            {
                "$lookup": {
                    "from": self.COLLECTION_ALUNOS,
                    "localField": "matricula_aluno",
                    "foreignField": "matricula",
                    "as": "aluno",
                }
            },
            {"$unwind": {"path": "$aluno", "preserveNullAndEmptyArrays": True}},
            {
                "$lookup": {
                    "from": self.COLLECTION_CATEGORIAS,
                    "localField": "id_categoria",
                    "foreignField": "id_categoria",
                    "as": "categoria",
                }
            },
            {"$unwind": {"path": "$categoria", "preserveNullAndEmptyArrays": True}},
            {
                "$lookup": {
                    "from": self.COLLECTION_ADMINS,
                    "localField": "id_admin_avaliador",
                    "foreignField": "id_admin",
                    "as": "admin",
                }
            },
            # Tickets PENDENTES podem não ter avaliador
            {"$unwind": {"path": "$admin", "preserveNullAndEmptyArrays": True}},
            {
                "$project": {
                    "_id": 0,
                    "id_ticket": 1,
                    "matricula_aluno": 1,
                    "nome_aluno": "$aluno.nome_aluno",
                    "nome_categoria": "$categoria.nome_categoria",
                    "titulo": 1,
                    "horas_solicitadas": 1,
                    "horas_validadas": 1,
                    "status": 1,
                    "nome_admin": "$admin.nome_admin",
                    "observacao_admin": 1,
                }
            },
            {"$sort": {"id_ticket": ASCENDING}},
        ]

        self.mongo.connect()
        try:
            tickets = list(self.mongo.db[self.COLLECTION_NAME].aggregate(pipeline))
        finally:
            self.mongo.close()

        if not tickets:
            print("Nenhum ticket cadastrado na coleção 'tickets_atividades'.")
            return False

        print("\n=== Tickets de Atividades Cadastrados ===")
        print(pd.DataFrame(tickets).to_string(index=False))
        return True

    def verifica_existencia(self, id_ticket: int) -> bool:
        """Retorna True se já existir um ticket com ``id_ticket``."""
        return self._buscar_documento(id_ticket) is not None

    def inserir_ticket(self) -> Optional[TicketAtividade]:
        """Coleta os dados no console, valida referências e teto de horas da categoria e insere o ticket."""
        id_ticket = self._ler_inteiro("ID do Ticket (número inteiro positivo): ")
        if self.verifica_existencia(id_ticket):
            print(f"Já existe um ticket cadastrado com o ID {id_ticket}.")
            return None

        if not self._listar_alunos_disponiveis():
            return None
        matricula = self._ler_inteiro("Matrícula do Aluno: ")
        aluno = self._buscar(self.COLLECTION_ALUNOS, "matricula", matricula)
        if not aluno:
            print(f"O aluno com matrícula {matricula} não existe.")
            return None

        if not self._listar_categorias_disponiveis():
            return None
        id_categoria = self._ler_inteiro("ID da Categoria: ")
        categoria = self._buscar(self.COLLECTION_CATEGORIAS, "id_categoria", id_categoria)
        if not categoria:
            print(f"A categoria com ID {id_categoria} não existe.")
            return None

        titulo = self._ler_texto("Título da atividade: ")
        horas_solicitadas = self._ler_horas_solicitadas(categoria)
        if horas_solicitadas is None:
            return None

        status = self._ler_status()
        avaliacao = self._ler_avaliacao(status, horas_solicitadas)
        if avaliacao is None:
            return None
        id_admin, horas_validadas, observacao = avaliacao

        novo_documento = {
            "id_ticket": id_ticket,
            "matricula_aluno": matricula,
            "id_categoria": id_categoria,
            "id_admin_avaliador": id_admin,
            "titulo": titulo,
            "horas_solicitadas": horas_solicitadas,
            "horas_validadas": horas_validadas,
            "status": status,
            "observacao_admin": observacao,
        }

        self.mongo.connect()
        try:
            self.mongo.db[self.COLLECTION_NAME].insert_one(dict(novo_documento))
        finally:
            self.mongo.close()

        doc_admin = (
            self._buscar(self.COLLECTION_ADMINS, "id_admin", id_admin) if id_admin is not None else None
        )
        ticket = self._instanciar_ticket(novo_documento, aluno, categoria, doc_admin)
        print("\nTicket cadastrado com sucesso!")
        print(ticket.to_string())
        return ticket

    def atualizar_ticket(self) -> Optional[TicketAtividade]:
        """Permite atualizar os dados ou avaliar (aprovar/recusar) um ticket existente via ``update_one``."""
        if not self.listar_tickets():
            return None

        id_ticket = self._ler_inteiro("\nInforme o ID do ticket que deseja alterar: ")
        doc_atual = self._buscar_documento(id_ticket)
        if not doc_atual:
            print(f"O ticket com ID {id_ticket} não existe.")
            return None

        print("\nPressione Enter para manter o valor atual.")
        titulo = self._ler_texto(
            f"Título [{doc_atual['titulo']}]: ", valor_atual=doc_atual["titulo"]
        )

        if not self._listar_categorias_disponiveis():
            return None
        id_categoria = self._ler_inteiro(
            f"ID da Categoria [{doc_atual['id_categoria']}]: ",
            valor_atual=doc_atual["id_categoria"],
        )
        categoria = self._buscar(self.COLLECTION_CATEGORIAS, "id_categoria", id_categoria)
        if not categoria:
            print(f"A categoria com ID {id_categoria} não existe.")
            return None

        horas_solicitadas = self._ler_horas_solicitadas(
            categoria, valor_atual=doc_atual["horas_solicitadas"]
        )
        if horas_solicitadas is None:
            return None

        status = self._ler_status(valor_atual=doc_atual["status"])
        avaliacao = self._ler_avaliacao(status, horas_solicitadas, doc_atual)
        if avaliacao is None:
            return None
        id_admin, horas_validadas, observacao = avaliacao

        novos_dados = {
            "id_categoria": id_categoria,
            "id_admin_avaliador": id_admin,
            "titulo": titulo,
            "horas_solicitadas": horas_solicitadas,
            "horas_validadas": horas_validadas,
            "status": status,
            "observacao_admin": observacao,
        }

        self.mongo.connect()
        try:
            self.mongo.db[self.COLLECTION_NAME].update_one(
                {"id_ticket": id_ticket},
                {"$set": novos_dados},
            )
        finally:
            self.mongo.close()

        aluno = self._buscar(self.COLLECTION_ALUNOS, "matricula", doc_atual["matricula_aluno"])
        doc_admin = (
            self._buscar(self.COLLECTION_ADMINS, "id_admin", id_admin) if id_admin is not None else None
        )
        ticket = self._instanciar_ticket(
            {**doc_atual, **novos_dados}, aluno, categoria, doc_admin
        )
        print("\nTicket atualizado com sucesso!")
        print(ticket.to_string())
        return ticket

    def excluir_ticket(self) -> bool:
        """Lista os tickets e exclui o documento selecionado usando ``excluir_registro_seguro``."""
        if not self.listar_tickets():
            return False

        id_ticket = self._ler_inteiro("\nInforme o ID do ticket que deseja excluir: ")
        doc_atual = self._buscar_documento(id_ticket)
        if not doc_atual:
            print(f"O ticket com ID {id_ticket} não existe.")
            return False

        return excluir_registro_seguro(
            self.COLLECTION_NAME,
            id_ticket,
            f"o ticket '{doc_atual['titulo']}'",
        )