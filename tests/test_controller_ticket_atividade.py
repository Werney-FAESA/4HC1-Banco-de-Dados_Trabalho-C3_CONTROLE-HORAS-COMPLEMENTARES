"""Testes isolados do CRUD de tickets de atividades, sem depender de um servidor MongoDB."""

from __future__ import annotations

import builtins
import io
import sys
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from controller.controller_ticket_atividade import Controller_Ticket_Atividade
from model.administrador import Administrador
from model.aluno import Aluno
from model.categoria_atividade import CategoriaAtividade
from model.ticket_atividade import TicketAtividade


class _Cursor(list):
    def sort(self, campo, direcao):
        return _Cursor(sorted(self, key=lambda documento: documento[campo], reverse=direcao < 0))


class _Collection:
    def __init__(self, documentos=None):
        self.documentos = documentos or []
        self.pipeline = None

    def find(self, filtro, projecao=None):
        return _Cursor(deepcopy(self.documentos))

    def find_one(self, filtro, projecao=None):
        for documento in self.documentos:
            if all(documento.get(campo) == valor for campo, valor in filtro.items()):
                return deepcopy(documento)
        return None

    def aggregate(self, pipeline):
        self.pipeline = pipeline
        alunos = {a["matricula"]: a for a in self.db["alunos"].documentos}
        categorias = {c["id_categoria"]: c for c in self.db["categorias_atividade"].documentos}
        admins = {a["id_admin"]: a for a in self.db["administradores"].documentos}
        return [
            {
                **deepcopy(t),
                "nome_aluno": alunos.get(t["matricula_aluno"], {}).get("nome_aluno"),
                "nome_categoria": categorias.get(t["id_categoria"], {}).get("nome_categoria"),
                "nome_admin": admins.get(t["id_admin_avaliador"], {}).get("nome_admin"),
            }
            for t in sorted(self.documentos, key=lambda documento: documento["id_ticket"])
        ]

    def insert_one(self, documento):
        self.documentos.append(deepcopy(documento))

    def update_one(self, filtro, atualizacao):
        for documento in self.documentos:
            if all(documento.get(campo) == valor for campo, valor in filtro.items()):
                documento.update(atualizacao["$set"])
                return


class _FakeMongo:
    def __init__(self):
        self.db = {
            "alunos": _Collection(
                [{"matricula": 202601, "nome_aluno": "Ana", "email": "ana@faesa.br", "periodo": 4, "id_curso": 1}]
            ),
            "categorias_atividade": _Collection(
                [
                    {"id_categoria": 1, "nome_categoria": "CURSO", "limite_maximo_horas": 40, "descricao": "Cursos"},
                    {"id_categoria": 2, "nome_categoria": "EVENTO", "limite_maximo_horas": 15, "descricao": "Eventos"},
                ]
            ),
            "administradores": _Collection(
                [{"id_admin": 9001, "nome_admin": "Coordenador", "email": "adm@faesa.br", "cargo": "Coordenador"}]
            ),
            "tickets_atividades": _Collection(
                [
                    {
                        "id_ticket": 1,
                        "matricula_aluno": 202601,
                        "id_categoria": 1,
                        "id_admin_avaliador": None,
                        "titulo": "Curso de Java POO",
                        "horas_solicitadas": 20,
                        "horas_validadas": 0,
                        "status": "PENDENTE",
                        "observacao_admin": "",
                    }
                ]
            ),
        }
        for colecao in self.db.values():
            colecao.db = self.db

    def connect(self):
        pass

    def close(self):
        pass


class ControllerTicketAtividadeTest(unittest.TestCase):
    def setUp(self):
        self.controller = Controller_Ticket_Atividade()
        self.mongo = _FakeMongo()
        self.controller.mongo = self.mongo
        self.tickets = self.mongo.db["tickets_atividades"].documentos

    def _executar(self, entradas, funcao):
        with patch.object(builtins, "input", side_effect=entradas), redirect_stdout(io.StringIO()):
            return funcao()

    def test_model_mantem_associacoes(self):
        ticket = TicketAtividade(
            1, "Java", 20, 15, "APROVADO", "ok",
            Aluno(202601, "Ana"), CategoriaAtividade(1, "CURSO", 40), Administrador(9001, "Coord"),
        )
        self.assertEqual(ticket.get_aluno().get_nome_aluno(), "Ana")
        self.assertIn("Categoria: CURSO", ticket.to_string())
        self.assertIn("Avaliador: Coord", ticket.to_string())

    def test_listar_tickets_usa_lookup_e_preserva_pendentes(self):
        with redirect_stdout(io.StringIO()) as saida:
            resultado = self.controller.listar_tickets()

        pipeline = self.mongo.db["tickets_atividades"].pipeline
        origens = [etapa["$lookup"]["from"] for etapa in pipeline if "$lookup" in etapa]
        self.assertTrue(resultado)
        self.assertEqual(origens, ["alunos", "categorias_atividade", "administradores"])
        self.assertTrue(all(e["$unwind"]["preserveNullAndEmptyArrays"] for e in pipeline if "$unwind" in e))
        self.assertIn("Curso de Java POO", saida.getvalue())

    def test_verifica_existencia(self):
        self.assertTrue(self.controller.verifica_existencia(1))
        self.assertFalse(self.controller.verifica_existencia(99))

    def test_inserir_rejeita_id_duplicado(self):
        self.assertIsNone(self._executar(["1"], self.controller.inserir_ticket))
        self.assertEqual(len(self.tickets), 1)

    def test_inserir_rejeita_aluno_inexistente(self):
        self.assertIsNone(self._executar(["10", "999"], self.controller.inserir_ticket))
        self.assertEqual(len(self.tickets), 1)

    def test_inserir_rejeita_categoria_inexistente(self):
        self.assertIsNone(self._executar(["10", "202601", "999"], self.controller.inserir_ticket))
        self.assertEqual(len(self.tickets), 1)

    def test_inserir_rejeita_horas_acima_do_limite_da_categoria(self):
        # categoria 2 (EVENTO) tem limite de 15h
        entradas = ["10", "202601", "2", "Congresso", "20"]
        self.assertIsNone(self._executar(entradas, self.controller.inserir_ticket))
        self.assertEqual(len(self.tickets), 1)

    def test_inserir_ticket_pendente_sem_avaliador(self):
        entradas = ["10", "202601", "1", "Bootcamp", "30", "PENDENTE", "", ""]
        ticket = self._executar(entradas, self.controller.inserir_ticket)
        self.assertEqual(ticket.get_status(), "PENDENTE")
        self.assertIsNone(ticket.get_admin_avaliador())
        self.assertEqual(self.tickets[-1]["id_admin_avaliador"], None)
        self.assertEqual(self.tickets[-1]["horas_validadas"], 0)
        self.assertEqual(self.tickets[-1]["matricula_aluno"], 202601)

    def test_inserir_ticket_aprovado_com_avaliador(self):
        entradas = ["10", "202601", "1", "Bootcamp", "30", "aprovado", "9001", "25", "Certificado ok"]
        ticket = self._executar(entradas, self.controller.inserir_ticket)
        self.assertEqual(ticket.get_admin_avaliador().get_nome_admin(), "Coordenador")
        self.assertEqual(self.tickets[-1]["horas_validadas"], 25)
        self.assertEqual(self.tickets[-1]["status"], "APROVADO")

    def test_inserir_rejeita_admin_inexistente(self):
        entradas = ["10", "202601", "1", "Bootcamp", "30", "APROVADO", "555"]
        self.assertIsNone(self._executar(entradas, self.controller.inserir_ticket))
        self.assertEqual(len(self.tickets), 1)

    def test_inserir_rejeita_horas_validadas_maiores_que_solicitadas(self):
        entradas = ["10", "202601", "1", "Bootcamp", "30", "APROVADO", "9001", "31"]
        self.assertIsNone(self._executar(entradas, self.controller.inserir_ticket))
        self.assertEqual(len(self.tickets), 1)

    def test_inserir_recusado_zera_horas_validadas(self):
        entradas = ["10", "202601", "1", "Bootcamp", "30", "RECUSADO", "9001", "Sem certificado"]
        self._executar(entradas, self.controller.inserir_ticket)
        self.assertEqual(self.tickets[-1]["horas_validadas"], 0)
        self.assertEqual(self.tickets[-1]["observacao_admin"], "Sem certificado")

    def test_atualizar_avalia_ticket_e_mantem_valores_com_enter(self):
        # id, titulo(Enter), categoria(Enter), horas(Enter), status, admin, horas validadas, obs
        entradas = ["1", "", "", "", "APROVADO", "9001", "15", "Validado"]
        ticket = self._executar(entradas, self.controller.atualizar_ticket)
        documento = self.tickets[0]
        self.assertEqual(ticket.get_status(), "APROVADO")
        self.assertEqual(documento["titulo"], "Curso de Java POO")
        self.assertEqual(documento["horas_solicitadas"], 20)
        self.assertEqual(documento["horas_validadas"], 15)
        self.assertEqual(documento["id_admin_avaliador"], 9001)
        self.assertEqual(documento["observacao_admin"], "Validado")

    def test_atualizar_rejeita_limite_da_nova_categoria(self):
        # troca para EVENTO (15h) mantendo 20h solicitadas
        entradas = ["1", "", "2", ""]
        self.assertIsNone(self._executar(entradas, self.controller.atualizar_ticket))
        self.assertEqual(self.tickets[0]["id_categoria"], 1)

    def test_atualizar_ticket_inexistente(self):
        self.assertIsNone(self._executar(["99"], self.controller.atualizar_ticket))

    def test_excluir_ticket_delega_para_exclusao_segura(self):
        with patch(
            "controller.controller_ticket_atividade.excluir_registro_seguro", return_value=True
        ) as excluir:
            resultado = self._executar(["1"], self.controller.excluir_ticket)

        self.assertTrue(resultado)
        excluir.assert_called_once_with("tickets_atividades", 1, "o ticket 'Curso de Java POO'")

    def test_excluir_ticket_inexistente(self):
        with patch("controller.controller_ticket_atividade.excluir_registro_seguro") as excluir:
            resultado = self._executar(["99"], self.controller.excluir_ticket)
        self.assertFalse(resultado)
        excluir.assert_not_called()


if __name__ == "__main__":
    unittest.main()